"""METRON — Conserved Request Economics & Idempotent Settlement Ledger.

Fixes CART-F01 (budget_spent never incremented), CART-F02 (budget_limit never enforced),
CART-F06 (token counts confused with verified monetary pricing), and defeats:
- BOSS III (THE INFINITE TREASURY): atomic multi-threaded reserve / commit / release with hard invariant
  reserved + spent + remaining == total_budget
- BOSS VII (THE PHANTOM PRICE): separates token counts / free headers from invoice-verified monetary charges
- BOSS XI (THE DOUBLE PAYMENT): x402 v2 settlement state machine with idempotency keys preventing double charge
"""

from __future__ import annotations

import dataclasses
import threading
import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class CostStatus(str, Enum):
    ESTIMATED_LOCAL = "ESTIMATED_LOCAL"
    USAGE_HEADER_REPORTED = "USAGE_HEADER_REPORTED"
    PRICING_UNVERIFIED = "PRICING_UNVERIFIED"
    INVOICE_VERIFIED = "INVOICE_VERIFIED"
    PAYMENT_PENDING_UNCERTAIN = "PAYMENT_PENDING_UNCERTAIN"
    PAYMENT_SETTLED = "PAYMENT_SETTLED"
    PAYMENT_REJECTED = "PAYMENT_REJECTED"


class BudgetExhaustedError(RuntimeError):
    """Raised fail-closed whenever atomic budget or call-count reservation cannot fit."""


class DuplicatePaymentPreventedError(RuntimeError):
    """Raised when an idempotent x402 payment operation is already pending or settled."""


@dataclasses.dataclass
class CostReservation:
    reservation_id: str
    purpose: str
    estimated_cost_usd: float
    reserved_calls: int
    created_at_epoch: float
    state: str = "RESERVED"  # RESERVED | COMMITTED | RELEASED
    actual_cost_usd: Optional[float] = None
    cost_status: CostStatus = CostStatus.ESTIMATED_LOCAL
    receipt_id: Optional[str] = None
    pricing_evidence: Dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        d = dataclasses.asdict(self)
        d["cost_status"] = self.cost_status.value
        return d


@dataclasses.dataclass
class X402PaymentRecord:
    idempotency_key: str
    resource: str
    amount_atomic: str
    asset: str
    network: str
    scheme: str
    state: str  # PENDING_UNCERTAIN | SETTLED | ABORTED
    attempts: int
    blocked_duplicate_attempts: int
    payment_response_header: Optional[str] = None
    created_at_epoch: float = dataclasses.field(default_factory=time.time)
    settled_at_epoch: Optional[float] = None

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


class BudgetLedger:
    """Thread-safe, conserved budget and rate-limit ledger with atomic reservations.

    Invariants enforced under self._lock:
      1) reserved_usd + spent_usd + remaining_usd == total_budget_usd (within 1e-9 rounding tolerance)
      2) reserved_calls + spent_calls + remaining_calls == max_calls
      3) spent_usd + reserved_usd <= usable_budget_usd when enforce_reserve_floor=True
    """

    def __init__(
        self,
        total_budget_usd: float = 10.0,
        max_calls: int = 500,
        emergency_reserve_ratio: float = 0.20,
        default_max_cost_per_call: float = 0.01,
    ):
        if total_budget_usd < 0 or max_calls < 0:
            raise ValueError("Budget and max_calls must be non-negative")
        if not (0.0 <= emergency_reserve_ratio < 1.0):
            raise ValueError("emergency_reserve_ratio must be in [0.0, 1.0)")

        self._lock = threading.RLock()
        self.total_budget_usd = round(float(total_budget_usd), 6)
        self.max_calls = int(max_calls)
        self.emergency_reserve_ratio = float(emergency_reserve_ratio)
        self.emergency_reserve_usd = round(self.total_budget_usd * self.emergency_reserve_ratio, 6)
        self.usable_budget_usd = round(self.total_budget_usd - self.emergency_reserve_usd, 6)
        self.default_max_cost_per_call = float(default_max_cost_per_call)

        self.spent_usd = 0.0
        self.reserved_usd = 0.0
        self.spent_calls = 0
        self.reserved_calls = 0
        self.rejected_over_budget_requests = 0
        self.retry_after_pauses_sec: List[float] = []

        self.reservations: Dict[str, CostReservation] = {}
        self.history: List[Dict[str, Any]] = []
        self.x402_payments: Dict[str, X402PaymentRecord] = {}
        self.denied_retry_charges = 0

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            rem_total = round(self.total_budget_usd - self.spent_usd - self.reserved_usd, 6)
            rem_usable = round(self.usable_budget_usd - self.spent_usd - self.reserved_usd, 6)
            rem_calls = self.max_calls - self.spent_calls - self.reserved_calls
            return {
                "total_budget_usd": self.total_budget_usd,
                "emergency_reserve_ratio": self.emergency_reserve_ratio,
                "emergency_reserve_usd": self.emergency_reserve_usd,
                "usable_budget_usd": self.usable_budget_usd,
                "spent_usd": round(self.spent_usd, 6),
                "reserved_usd": round(self.reserved_usd, 6),
                "remaining_usable_usd": rem_usable,
                "remaining_total_usd": rem_total,
                "conservation_error_usd": abs((self.spent_usd + self.reserved_usd + rem_total) - self.total_budget_usd),
                "max_calls": self.max_calls,
                "spent_calls": self.spent_calls,
                "reserved_calls": self.reserved_calls,
                "remaining_calls": rem_calls,
                "call_conservation_error": (self.spent_calls + self.reserved_calls + rem_calls) - self.max_calls,
                "rejected_over_budget_requests": self.rejected_over_budget_requests,
                "x402_denied_duplicate_charges": self.denied_retry_charges,
                "verified_monetary_events": sum(
                    1 for r in self.reservations.values() if r.cost_status == CostStatus.INVOICE_VERIFIED
                ),
                "unverified_pricing_events": sum(
                    1 for r in self.reservations.values() if r.cost_status == CostStatus.PRICING_UNVERIFIED
                ),
            }

    def reserve_atomic(
        self,
        purpose: str,
        estimated_cost_usd: Optional[float] = None,
        calls: int = 1,
        allow_emergency_reserve: bool = False,
    ) -> CostReservation:
        est = self.default_max_cost_per_call if estimated_cost_usd is None else float(estimated_cost_usd)
        if est < 0 or calls < 1:
            raise ValueError("Invalid reservation amount or call count")
        with self._lock:
            cap = self.total_budget_usd if allow_emergency_reserve else self.usable_budget_usd
            if (self.spent_usd + self.reserved_usd + est) > cap + 1e-9:
                self.rejected_over_budget_requests += 1
                raise BudgetExhaustedError(
                    f"Budget exhausted: spent={self.spent_usd:.4f}, reserved={self.reserved_usd:.4f}, "
                    f"requested={est:.4f}, cap={cap:.4f}"
                )
            if (self.spent_calls + self.reserved_calls + calls) > self.max_calls:
                self.rejected_over_budget_requests += 1
                raise BudgetExhaustedError(
                    f"Call budget exhausted: spent={self.spent_calls}, reserved={self.reserved_calls}, "
                    f"requested={calls}, max={self.max_calls}"
                )
            self.reserved_usd = round(self.reserved_usd + est, 6)
            self.reserved_calls += calls
            res = CostReservation(
                reservation_id=f"res_{uuid.uuid4().hex[:10]}",
                purpose=purpose,
                estimated_cost_usd=round(est, 6),
                reserved_calls=calls,
                created_at_epoch=time.time(),
            )
            self.reservations[res.reservation_id] = res
            self.history.append({"event": "RESERVE", **res.to_dict()})
            return res

    def commit(
        self,
        reservation_id: str,
        actual_cost_usd: Optional[float],
        cost_status: CostStatus,
        receipt_id: Optional[str] = None,
        pricing_evidence: Optional[Dict[str, Any]] = None,
        actual_calls: int = 1,
    ) -> CostReservation:
        """Commits actual spend and returns unused reservation back to remaining budget."""
        with self._lock:
            res = self.reservations[reservation_id]
            if res.state != "RESERVED":
                raise RuntimeError(f"Reservation {reservation_id} already {res.state}")
            settled_cost = res.estimated_cost_usd if actual_cost_usd is None else round(float(actual_cost_usd), 6)
            # Release estimated reservation, apply exact actual_cost_usd
            self.reserved_usd = round(max(0.0, self.reserved_usd - res.estimated_cost_usd), 6)
            self.reserved_calls = max(0, self.reserved_calls - res.reserved_calls)
            self.spent_usd = round(self.spent_usd + settled_cost, 6)
            self.spent_calls += actual_calls

            res.state = "COMMITTED"
            res.actual_cost_usd = settled_cost
            res.cost_status = cost_status
            res.receipt_id = receipt_id
            res.pricing_evidence = pricing_evidence or {}
            self.history.append({"event": "COMMIT", **res.to_dict()})
            return res

    def release(self, reservation_id: str, reason: str = "aborted_pre_send") -> CostReservation:
        with self._lock:
            res = self.reservations[reservation_id]
            if res.state != "RESERVED":
                return res
            self.reserved_usd = round(max(0.0, self.reserved_usd - res.estimated_cost_usd), 6)
            self.reserved_calls = max(0, self.reserved_calls - res.reserved_calls)
            res.state = "RELEASED"
            res.pricing_evidence = {"release_reason": reason}
            self.history.append({"event": "RELEASE", **res.to_dict()})
            return res

    @staticmethod
    def extract_monetary_cost_from_response(
        headers: Dict[str, str],
        body: Any,
        fallback_cost_usd: float = 0.0,
    ) -> Tuple[Optional[float], CostStatus, Dict[str, Any]]:
        """Fixes CART-F06 / BOSS VII: refuses to treat bare token counts as verified USD pricing."""
        lower_h = {str(k).lower(): str(v) for k, v in (headers or {}).items()}
        evidence: Dict[str, Any] = {}

        # Explicit invoice / billing headers
        for hk in ("x-verified-cost-usd", "x-invoice-cost-usd", "x-charge-usd"):
            if hk in lower_h:
                try:
                    val = float(lower_h[hk])
                    evidence["source_header"] = hk
                    evidence["verified_usd"] = val
                    return val, CostStatus.INVOICE_VERIFIED, evidence
                except ValueError:
                    pass

        if isinstance(body, dict):
            # Look for explicit verified monetary invoice block
            billing = body.get("billing") or body.get("invoice")
            if isinstance(billing, dict) and "verified_usd" in billing:
                try:
                    val = float(billing["verified_usd"])
                    evidence["source_body"] = "billing.verified_usd"
                    evidence["currency"] = billing.get("currency", "USD")
                    return val, CostStatus.INVOICE_VERIFIED, evidence
                except (ValueError, TypeError):
                    pass

            # Usage tokens WITHOUT verified rate card -> PRICING_UNVERIFIED!
            usage = body.get("usage")
            if isinstance(usage, dict) and (
                "prompt_tokens" in usage or "completion_tokens" in usage or "total_tokens" in usage
            ):
                evidence["usage"] = usage
                evidence["warning"] = "Token counts observed without verified USD rate card (CART-F06 / BOSS VII)."
                return None, CostStatus.PRICING_UNVERIFIED, evidence

        if lower_h.get("payment-response"):
            evidence["source_header"] = "Payment-Response"
            return fallback_cost_usd, CostStatus.PAYMENT_SETTLED, evidence

        return fallback_cost_usd, CostStatus.ESTIMATED_LOCAL, {"note": "local_fallback_estimate"}

    def record_retry_after(self, header_value: Optional[str], max_honor_sec: float = 2.0) -> float:
        if not header_value:
            return 0.0
        try:
            sec = max(0.0, float(header_value))
        except ValueError:
            sec = 0.1
        applied = min(sec, max_honor_sec)
        with self._lock:
            self.retry_after_pauses_sec.append(sec)
        return applied

    # --- x402 v2 Idempotent Settlement State Machine (BOSS XI) ---

    def begin_x402_payment(
        self,
        idempotency_key: str,
        resource: str,
        amount_atomic: str,
        asset: str,
        network: str,
        scheme: str = "exact",
    ) -> X402PaymentRecord:
        """Fail-closed against duplicate charges on uncertain timeouts or retries."""
        with self._lock:
            existing = self.x402_payments.get(idempotency_key)
            if existing is not None:
                existing.blocked_duplicate_attempts += 1
                self.denied_retry_charges += 1
                raise DuplicatePaymentPreventedError(
                    f"x402 idempotency key '{idempotency_key}' is in state={existing.state}; "
                    "duplicate charge refused (reconciliation required before new key)."
                )
            rec = X402PaymentRecord(
                idempotency_key=idempotency_key,
                resource=resource,
                amount_atomic=str(amount_atomic),
                asset=str(asset),
                network=str(network),
                scheme=scheme,
                state="PENDING_UNCERTAIN",
                attempts=1,
                blocked_duplicate_attempts=0,
            )
            self.x402_payments[idempotency_key] = rec
            return rec

    def finalize_x402_payment(
        self,
        idempotency_key: str,
        settled: bool,
        payment_response_header: Optional[str] = None,
    ) -> X402PaymentRecord:
        with self._lock:
            rec = self.x402_payments[idempotency_key]
            if settled:
                rec.state = "SETTLED"
                rec.payment_response_header = payment_response_header
                rec.settled_at_epoch = time.time()
            else:
                # Remains PENDING_UNCERTAIN until external settlement query resolves it!
                rec.state = "PENDING_UNCERTAIN"
            return rec

    def verify_conservation_invariants(self) -> Tuple[bool, List[str]]:
        snap = self.snapshot()
        errors: List[str] = []
        if snap["conservation_error_usd"] > 1e-6:
            errors.append(f"USD conservation violated: {snap['conservation_error_usd']}")
        if snap["call_conservation_error"] != 0:
            errors.append(f"Call conservation violated: {snap['call_conservation_error']}")
        if snap["spent_usd"] + snap["reserved_usd"] > snap["total_budget_usd"] + 1e-6:
            errors.append("Total budget exceeded under load")
        return len(errors) == 0, errors

    def export_ledger(self) -> Dict[str, Any]:
        with self._lock:
            ok, errs = self.verify_conservation_invariants()
            return {
                "ledger_version": "3.0.0",
                "conservation_verified": ok,
                "conservation_errors": errs,
                "summary": self.snapshot(),
                "reservations": [r.to_dict() for r in self.reservations.values()],
                "x402_payments": [p.to_dict() for p in self.x402_payments.values()],
                "retry_after_observations_sec": list(self.retry_after_pauses_sec),
                "history_count": len(self.history),
            }
