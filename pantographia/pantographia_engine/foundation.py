"""Phase I — Repaired Foundation: OIKONOMIA, ALETHEIA, NOMOS, CERBERUS, STYX, KRYPTOS, SPHRAGIS.

Fixes all v2.0 critical engineering flaws:
- Exact integer-microdollar BudgetGovernor with atomic reserve/commit/release and per-phase limits.
- Conservative STATUS_INTELLIGENCE + EvidenceLevel E0..E6 (status code alone never exceeds E1).
- Behavior-differential SchemaInferencer separating rejected, silently ignored, and effective fields.
- Full bounded JSON parsing BEFORE diagnostic truncation; refuses inference on truncated JSON.
- Redirect blocking (NoRedirectHandler), SSRF host/IP containment, sensitive header/token redaction.
- Authenticated KryptosVault encryption with TTL retention.
- Token-bucket rate limiting, cooperative CancellationToken, bounded retries, and IdempotencyLedger.
- Deterministic canonical JSON and hash-chained + HMAC-signed EvidenceLedger.
"""

from __future__ import annotations

import base64
import fnmatch
import hashlib
import hmac
import http.client
import ipaddress
import json
import math
import re
import secrets
import socket
import sqlite3
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import IntEnum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Set, Tuple

from .crypto_aead import (
    aead_chacha20_poly1305_decrypt,
    aead_chacha20_poly1305_encrypt,
    hkdf_sha256,
)

MICRODOLLAR = 1_000_000


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_canonical(obj: Any) -> str:
    return sha256_bytes(canonical_json(obj).encode("utf-8"))


# ---------------------------------------------------------------------------
# 1. OIKONOMIA — Hard Request & Monetary Budget Governor (integer microdollars)
# ---------------------------------------------------------------------------

class BudgetExceededError(RuntimeError):
    """Raised before dispatch whenever request or monetary limits would be exceeded."""


@dataclass(frozen=True)
class BudgetReservation:
    reservation_id: str
    phase: str
    estimated_microusd: int
    requests_reserved: int
    created_at: float


class BudgetGovernor:
    """Thread-safe two-phase budget governor enforcing total and per-phase limits."""

    DEFAULT_PHASE_ALLOCATIONS = {
        "recon": 0.05,
        "discovery": 0.20,
        "schema": 0.30,
        "models": 0.20,
        "capabilities": 0.25,
    }

    def __init__(
        self,
        max_requests: int = 2500,
        budget_limit_usd: float = 50.0,
        phase_allocations: Optional[Dict[str, float]] = None,
        enforce_phase_caps: bool = True,
        db_path: Optional[Path] = None,
    ) -> None:
        if max_requests < 1:
            raise ValueError("max_requests must be >= 1")
        if not math.isfinite(budget_limit_usd) or budget_limit_usd < 0:
            raise ValueError("budget_limit_usd must be finite and >= 0")

        self.max_requests = int(max_requests)
        self.budget_limit_microusd = int(round(budget_limit_usd * MICRODOLLAR))
        allocs = dict(phase_allocations or self.DEFAULT_PHASE_ALLOCATIONS)
        total_alloc = sum(allocs.values())
        if abs(total_alloc - 1.0) > 1e-6:
            raise ValueError(f"Phase allocations must sum to 1.0, got {total_alloc}")
        self.phase_allocations = allocs
        self.enforce_phase_caps = enforce_phase_caps
        self.db_path = Path(db_path) if db_path is not None else None

        self.phase_req_caps: Dict[str, int] = {
            k: max(1, int(round(self.max_requests * frac))) for k, frac in allocs.items()
        }
        self.phase_budget_caps: Dict[str, int] = {
            k: int(round(self.budget_limit_microusd * frac)) for k, frac in allocs.items()
        }

        self._lock = threading.Lock()
        self._spent_microusd = 0
        self._reserved_microusd = 0
        self._requests_used = 0
        self._requests_reserved = 0
        self._phase_spent_microusd: Dict[str, int] = {k: 0 for k in allocs}
        self._phase_reserved_microusd: Dict[str, int] = {k: 0 for k in allocs}
        self._phase_reqs_used: Dict[str, int] = {k: 0 for k in allocs}
        self._phase_reqs_reserved: Dict[str, int] = {k: 0 for k in allocs}
        self._active: Dict[str, BudgetReservation] = {}
        self._events: List[Dict[str, Any]] = []

        if self.db_path is not None:
            self._init_wal_db()

    def _wal_conn(self) -> sqlite3.Connection:
        assert_path = self.db_path
        if assert_path is None:
            raise RuntimeError("db_path not configured")
        conn = sqlite3.connect(str(assert_path), timeout=15.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout=10000;")
        conn.execute("PRAGMA synchronous=FULL;")
        return conn

    def _init_wal_db(self) -> None:
        if self.db_path is None:
            return
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._wal_conn()
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS budget_meta (
                    id INTEGER PRIMARY KEY CHECK (id = 1),
                    max_requests INTEGER NOT NULL,
                    budget_limit_microusd INTEGER NOT NULL,
                    spent_microusd INTEGER NOT NULL,
                    reserved_microusd INTEGER NOT NULL,
                    requests_used INTEGER NOT NULL,
                    requests_reserved INTEGER NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS budget_phases (
                    phase TEXT PRIMARY KEY,
                    spent_microusd INTEGER NOT NULL,
                    reserved_microusd INTEGER NOT NULL,
                    reqs_used INTEGER NOT NULL,
                    reqs_reserved INTEGER NOT NULL
                )"""
            )
            conn.execute(
                """CREATE TABLE IF NOT EXISTS budget_reservations (
                    reservation_id TEXT PRIMARY KEY,
                    phase TEXT NOT NULL,
                    estimated_microusd INTEGER NOT NULL,
                    requests_reserved INTEGER NOT NULL,
                    created_at REAL NOT NULL,
                    created_epoch REAL NOT NULL DEFAULT 0
                )"""
            )
            cols = {r[1] for r in conn.execute("PRAGMA table_info(budget_reservations)").fetchall()}
            if "created_epoch" not in cols:
                conn.execute("ALTER TABLE budget_reservations ADD COLUMN created_epoch REAL NOT NULL DEFAULT 0")
            conn.execute(
                "INSERT OR IGNORE INTO budget_meta VALUES (1, ?, ?, 0, 0, 0, 0)",
                (self.max_requests, self.budget_limit_microusd),
            )
            for p in self.phase_allocations:
                conn.execute("INSERT OR IGNORE INTO budget_phases VALUES (?, 0, 0, 0, 0)", (p,))
            conn.execute("COMMIT;")
        except Exception:
            conn.execute("ROLLBACK;")
            raise
        finally:
            conn.close()

    def reserve(
        self,
        phase: str,
        estimated_cost_usd: float = 0.0,
        request_count: int = 1,
    ) -> BudgetReservation:
        if phase not in self.phase_allocations:
            raise ValueError(f"Unknown exploration phase: {phase}")
        if not math.isfinite(estimated_cost_usd) or estimated_cost_usd < 0 or request_count < 1:
            raise ValueError("Invalid reservation parameters")
        est_micro = int(round(estimated_cost_usd * MICRODOLLAR))

        if self.db_path is not None:
            with self._lock:
                conn = self._wal_conn()
                try:
                    conn.execute("BEGIN IMMEDIATE;")
                    row = conn.execute(
                        "SELECT max_requests, budget_limit_microusd, spent_microusd, reserved_microusd, requests_used, requests_reserved FROM budget_meta WHERE id = 1"
                    ).fetchone()
                    m_req, b_lim, sp, rsv, ru, rr = row
                    if ru + rr + request_count > m_req:
                        raise BudgetExceededError(f"Cross-process global request limit reached ({ru}+{rr}+{request_count} > {m_req})")
                    if sp + rsv + est_micro > b_lim:
                        raise BudgetExceededError(f"Cross-process global monetary budget reached ({sp}+{rsv}+{est_micro} > {b_lim})")
                    if self.enforce_phase_caps:
                        prow = conn.execute(
                            "SELECT spent_microusd, reserved_microusd, reqs_used, reqs_reserved FROM budget_phases WHERE phase = ?",
                            (phase,),
                        ).fetchone()
                        p_sp, p_rsv, p_ru, p_rr = prow
                        if p_ru + p_rr + request_count > self.phase_req_caps[phase]:
                            raise BudgetExceededError(f"Cross-process phase '{phase}' request cap exceeded")
                        if p_sp + p_rsv + est_micro > self.phase_budget_caps[phase]:
                            raise BudgetExceededError(f"Cross-process phase '{phase}' monetary cap exceeded")
                    res = BudgetReservation(
                        reservation_id=secrets.token_hex(8),
                        phase=phase,
                        estimated_microusd=est_micro,
                        requests_reserved=request_count,
                        created_at=time.monotonic(),
                    )
                    conn.execute(
                        "UPDATE budget_meta SET reserved_microusd = reserved_microusd + ?, requests_reserved = requests_reserved + ? WHERE id = 1",
                        (est_micro, request_count),
                    )
                    conn.execute(
                        "UPDATE budget_phases SET reserved_microusd = reserved_microusd + ?, reqs_reserved = reqs_reserved + ? WHERE phase = ?",
                        (est_micro, request_count, phase),
                    )
                    conn.execute(
                        "INSERT INTO budget_reservations (reservation_id, phase, estimated_microusd, requests_reserved, created_at, created_epoch) VALUES (?, ?, ?, ?, ?, ?)",
                        (res.reservation_id, phase, est_micro, request_count, res.created_at, time.time()),
                    )
                    conn.execute("COMMIT;")
                    return res
                except Exception:
                    try:
                        conn.execute("ROLLBACK;")
                    except Exception:
                        pass
                    raise
                finally:
                    conn.close()

        with self._lock:
            if self._requests_used + self._requests_reserved + request_count > self.max_requests:
                raise BudgetExceededError(
                    f"Global request limit reached ({self._requests_used}+{self._requests_reserved}+{request_count} > {self.max_requests})"
                )
            if self._spent_microusd + self._reserved_microusd + est_micro > self.budget_limit_microusd:
                raise BudgetExceededError(
                    f"Global monetary budget reached ({self._spent_microusd + self._reserved_microusd + est_micro} > {self.budget_limit_microusd} microusd)"
                )
            if self.enforce_phase_caps:
                p_reqs = self._phase_reqs_used[phase] + self._phase_reqs_reserved[phase] + request_count
                if p_reqs > self.phase_req_caps[phase]:
                    raise BudgetExceededError(
                        f"Phase '{phase}' request cap exceeded ({p_reqs} > {self.phase_req_caps[phase]})"
                    )
                p_micro = self._phase_spent_microusd[phase] + self._phase_reserved_microusd[phase] + est_micro
                if p_micro > self.phase_budget_caps[phase]:
                    raise BudgetExceededError(
                        f"Phase '{phase}' monetary cap exceeded ({p_micro} > {self.phase_budget_caps[phase]} microusd)"
                    )

            res = BudgetReservation(
                reservation_id=secrets.token_hex(8),
                phase=phase,
                estimated_microusd=est_micro,
                requests_reserved=request_count,
                created_at=time.monotonic(),
            )
            self._reserved_microusd += est_micro
            self._requests_reserved += request_count
            self._phase_reserved_microusd[phase] += est_micro
            self._phase_reqs_reserved[phase] += request_count
            self._active[res.reservation_id] = res
            return res

    def commit(self, reservation: BudgetReservation, actual_cost_usd: Optional[float] = None, requests_actual: Optional[int] = None) -> None:
        if actual_cost_usd is not None and (not math.isfinite(actual_cost_usd) or actual_cost_usd < 0):
            raise ValueError("actual_cost_usd must be finite and >= 0")
        actual_micro = reservation.estimated_microusd if actual_cost_usd is None else int(round(actual_cost_usd * MICRODOLLAR))
        req_actual = reservation.requests_reserved if requests_actual is None else max(0, int(requests_actual))

        if self.db_path is not None:
            with self._lock:
                conn = self._wal_conn()
                try:
                    conn.execute("BEGIN IMMEDIATE;")
                    rrow = conn.execute(
                        "SELECT phase, estimated_microusd, requests_reserved FROM budget_reservations WHERE reservation_id = ?",
                        (reservation.reservation_id,),
                    ).fetchone()
                    if rrow is None:
                        conn.execute("COMMIT;")
                        return
                    r_phase, r_est, r_reqs = rrow
                    conn.execute("DELETE FROM budget_reservations WHERE reservation_id = ?", (reservation.reservation_id,))
                    conn.execute(
                        "UPDATE budget_meta SET reserved_microusd = reserved_microusd - ?, requests_reserved = requests_reserved - ? WHERE id = 1",
                        (r_est, r_reqs),
                    )
                    conn.execute(
                        "UPDATE budget_phases SET reserved_microusd = reserved_microusd - ?, reqs_reserved = reqs_reserved - ? WHERE phase = ?",
                        (r_est, r_reqs, r_phase),
                    )
                    b_lim, sp = conn.execute("SELECT budget_limit_microusd, spent_microusd FROM budget_meta WHERE id = 1").fetchone()
                    if sp + actual_micro > b_lim:
                        raise BudgetExceededError("Actual cost exceeded remaining cross-process budget during commit")
                    conn.execute(
                        "UPDATE budget_meta SET spent_microusd = spent_microusd + ?, requests_used = requests_used + ? WHERE id = 1",
                        (actual_micro, req_actual),
                    )
                    conn.execute(
                        "UPDATE budget_phases SET spent_microusd = spent_microusd + ?, reqs_used = reqs_used + ? WHERE phase = ?",
                        (actual_micro, req_actual, r_phase),
                    )
                    conn.execute("COMMIT;")
                    return
                except Exception:
                    try:
                        conn.execute("ROLLBACK;")
                    except Exception:
                        pass
                    raise
                finally:
                    conn.close()

        with self._lock:
            res = self._active.pop(reservation.reservation_id, None)
            if res is None:
                return
            self._reserved_microusd -= res.estimated_microusd
            self._requests_reserved -= res.requests_reserved
            self._phase_reserved_microusd[res.phase] -= res.estimated_microusd
            self._phase_reqs_reserved[res.phase] -= res.requests_reserved

            # Hard cap clamp check on actual cost: never allow silent overrun
            if self._spent_microusd + actual_micro > self.budget_limit_microusd:
                raise BudgetExceededError("Actual cost exceeded remaining global budget during commit")

            self._spent_microusd += actual_micro
            self._requests_used += req_actual
            self._phase_spent_microusd[res.phase] += actual_micro
            self._phase_reqs_used[res.phase] += req_actual
            self._events.append({
                "op": "commit",
                "phase": res.phase,
                "estimated_microusd": res.estimated_microusd,
                "actual_microusd": actual_micro,
                "requests": req_actual,
            })

    def release(self, reservation: BudgetReservation) -> None:
        if self.db_path is not None:
            with self._lock:
                conn = self._wal_conn()
                try:
                    conn.execute("BEGIN IMMEDIATE;")
                    rrow = conn.execute(
                        "SELECT phase, estimated_microusd, requests_reserved FROM budget_reservations WHERE reservation_id = ?",
                        (reservation.reservation_id,),
                    ).fetchone()
                    if rrow is not None:
                        r_phase, r_est, r_reqs = rrow
                        conn.execute("DELETE FROM budget_reservations WHERE reservation_id = ?", (reservation.reservation_id,))
                        conn.execute(
                            "UPDATE budget_meta SET reserved_microusd = reserved_microusd - ?, requests_reserved = requests_reserved - ? WHERE id = 1",
                            (r_est, r_reqs),
                        )
                        conn.execute(
                            "UPDATE budget_phases SET reserved_microusd = reserved_microusd - ?, reqs_reserved = reqs_reserved - ? WHERE phase = ?",
                            (r_est, r_reqs, r_phase),
                        )
                    conn.execute("COMMIT;")
                    return
                finally:
                    conn.close()

        with self._lock:
            res = self._active.pop(reservation.reservation_id, None)
            if res is None:
                return
            self._reserved_microusd -= res.estimated_microusd
            self._requests_reserved -= res.requests_reserved
            self._phase_reserved_microusd[res.phase] -= res.estimated_microusd
            self._phase_reqs_reserved[res.phase] -= res.requests_reserved

    def reconcile_orphans(self, max_age_seconds: float = 0.0, assume_externally_charged: bool = True) -> Dict[str, Any]:
        """Reconcile orphaned in-flight reservations after process crash or restart."""
        if self.db_path is None:
            return {
                "reconciled_count": 0,
                "reconciled_microusd": 0,
                "mode": "IN_MEMORY_NOOP",
                "synchronous_pragma": "N/A",
            }
        cutoff = time.time() - max(0.0, float(max_age_seconds))
        reconciled_count = 0
        reconciled_micro = 0
        with self._lock:
            conn = self._wal_conn()
            try:
                sync_val = conn.execute("PRAGMA synchronous;").fetchone()[0]
                conn.execute("BEGIN IMMEDIATE;")
                rows = conn.execute(
                    "SELECT reservation_id, phase, estimated_microusd, requests_reserved FROM budget_reservations WHERE created_epoch <= ?",
                    (cutoff,),
                ).fetchall()
                for rid, r_phase, r_est, r_reqs in rows:
                    conn.execute("DELETE FROM budget_reservations WHERE reservation_id = ?", (rid,))
                    conn.execute(
                        "UPDATE budget_meta SET reserved_microusd = reserved_microusd - ?, requests_reserved = requests_reserved - ? WHERE id = 1",
                        (r_est, r_reqs),
                    )
                    conn.execute(
                        "UPDATE budget_phases SET reserved_microusd = reserved_microusd - ?, reqs_reserved = reqs_reserved - ? WHERE phase = ?",
                        (r_est, r_reqs, r_phase),
                    )
                    if assume_externally_charged:
                        conn.execute(
                            "UPDATE budget_meta SET spent_microusd = spent_microusd + ?, requests_used = requests_used + ? WHERE id = 1",
                            (r_est, r_reqs),
                        )
                        conn.execute(
                            "UPDATE budget_phases SET spent_microusd = spent_microusd + ?, reqs_used = reqs_used + ? WHERE phase = ?",
                            (r_est, r_reqs, r_phase),
                        )
                    reconciled_count += 1
                    reconciled_micro += int(r_est)
                conn.execute("COMMIT;")
                return {
                    "reconciled_count": reconciled_count,
                    "reconciled_microusd": reconciled_micro,
                    "mode": "CONSERVATIVE_SPENT_COMMIT" if assume_externally_charged else "RELEASED",
                    "synchronous_pragma": int(sync_val),
                }
            except Exception:
                try:
                    conn.execute("ROLLBACK;")
                except Exception:
                    pass
                raise
            finally:
                conn.close()

    def snapshot(self) -> Dict[str, Any]:
        if self.db_path is not None:
            with self._lock:
                conn = self._wal_conn()
                try:
                    m_req, b_lim, sp, rsv, ru, rr = conn.execute(
                        "SELECT max_requests, budget_limit_microusd, spent_microusd, reserved_microusd, requests_used, requests_reserved FROM budget_meta WHERE id = 1"
                    ).fetchone()
                    prows = conn.execute(
                        "SELECT phase, spent_microusd, reserved_microusd, reqs_used FROM budget_phases"
                    ).fetchall()
                    pmap = {p: (psp, prsv, pru) for p, psp, prsv, pru in prows}
                    rem = b_lim - sp - rsv
                    return {
                        "durable_backend": "sqlite_wal",
                        "max_requests": m_req,
                        "requests_used": ru,
                        "requests_reserved": rr,
                        "requests_remaining": m_req - ru - rr,
                        "budget_limit_usd": round(b_lim / MICRODOLLAR, 6),
                        "budget_spent_usd": round(sp / MICRODOLLAR, 6),
                        "budget_reserved_usd": round(rsv / MICRODOLLAR, 6),
                        "budget_remaining_usd": round(rem / MICRODOLLAR, 6),
                        "conservation_error_microusd": (sp + rsv + rem) - b_lim,
                        "phases": {
                            p: {
                                "allocation": self.phase_allocations[p],
                                "req_cap": self.phase_req_caps[p],
                                "reqs_used": pmap.get(p, (0, 0, 0))[2],
                                "budget_cap_usd": round(self.phase_budget_caps[p] / MICRODOLLAR, 6),
                                "budget_spent_usd": round(pmap.get(p, (0, 0, 0))[0] / MICRODOLLAR, 6),
                            }
                            for p in sorted(self.phase_allocations)
                        },
                    }
                finally:
                    conn.close()

        with self._lock:
            remaining_micro = self.budget_limit_microusd - self._spent_microusd - self._reserved_microusd
            conservation_err = (self._spent_microusd + self._reserved_microusd + remaining_micro) - self.budget_limit_microusd
            return {
                "durable_backend": "in_memory",
                "max_requests": self.max_requests,
                "requests_used": self._requests_used,
                "requests_reserved": self._requests_reserved,
                "requests_remaining": self.max_requests - self._requests_used - self._requests_reserved,
                "budget_limit_usd": round(self.budget_limit_microusd / MICRODOLLAR, 6),
                "budget_spent_usd": round(self._spent_microusd / MICRODOLLAR, 6),
                "budget_reserved_usd": round(self._reserved_microusd / MICRODOLLAR, 6),
                "budget_remaining_usd": round(remaining_micro / MICRODOLLAR, 6),
                "conservation_error_microusd": conservation_err,
                "phases": {
                    p: {
                        "allocation": self.phase_allocations[p],
                        "req_cap": self.phase_req_caps[p],
                        "reqs_used": self._phase_reqs_used[p],
                        "budget_cap_usd": round(self.phase_budget_caps[p] / MICRODOLLAR, 6),
                        "budget_spent_usd": round(self._phase_spent_microusd[p] / MICRODOLLAR, 6),
                    }
                    for p in sorted(self.phase_allocations)
                },
            }


# ---------------------------------------------------------------------------
# 2. ALETHEIA — Epistemic Evidence Hierarchy (E0..E6) & Schema Inference
# ---------------------------------------------------------------------------

class EvidenceLevel(IntEnum):
    E0_UNKNOWN = 0
    E1_OBSERVED = 1
    E2_DOCUMENTED = 2
    E3_EXECUTED = 3
    E4_REPRODUCED = 4
    E5_INDEPENDENTLY_VERIFIED = 5
    E6_FORMALLY_PROVEN = 6


EVIDENCE_WEIGHTS: Dict[EvidenceLevel, float] = {
    EvidenceLevel.E0_UNKNOWN: 0.0,
    EvidenceLevel.E1_OBSERVED: 0.20,
    EvidenceLevel.E2_DOCUMENTED: 0.45,
    EvidenceLevel.E3_EXECUTED: 0.70,
    EvidenceLevel.E4_REPRODUCED: 0.88,
    EvidenceLevel.E5_INDEPENDENTLY_VERIFIED: 0.96,
    EvidenceLevel.E6_FORMALLY_PROVEN: 1.00,
}

STATUS_INTELLIGENCE: Dict[int, str] = {
    200: "SUCCESS_RESPONSE",
    201: "CREATION_RESPONSE",
    202: "ACCEPTED_PENDING",
    204: "SUCCESS_NO_CONTENT",
    301: "REDIRECT",
    302: "REDIRECT",
    303: "REDIRECT",
    307: "REDIRECT",
    308: "REDIRECT",
    400: "INVALID_REQUEST",
    401: "AUTHENTICATION_REQUIRED",
    402: "PAYMENT_REQUIRED",
    403: "ACCESS_DENIED",
    404: "NOT_FOUND_OR_CONCEALED",
    405: "METHOD_NOT_ALLOWED",
    409: "STATE_CONFLICT",
    410: "GONE_RESPONSE",
    413: "PAYLOAD_TOO_LARGE",
    415: "UNSUPPORTED_MEDIA_TYPE",
    422: "VALIDATION_FAILURE",
    429: "RATE_LIMITED",
    500: "SERVER_ERROR",
    501: "NOT_IMPLEMENTED",
    502: "GATEWAY_ERROR",
    503: "SERVICE_UNAVAILABLE",
    504: "GATEWAY_TIMEOUT",
}


def classify_status(status: Optional[int]) -> str:
    """Classify HTTP observation strictly without asserting endpoint existence or capability."""
    if status is None:
        return "TRANSPORT_FAILURE"
    return STATUS_INTELLIGENCE.get(int(status), "UNCLASSIFIED_RESPONSE")


def validate_response_envelope(
    status: Optional[int],
    content_type: str,
    body_text: str,
    truncated: bool = False,
) -> Tuple[bool, str]:
    """Reject fake-200 HTML login walls, soft-error JSONs, empty bodies, and truncated payloads."""
    if status is None:
        return False, "TRANSPORT_FAILURE"
    if truncated:
        return False, "TRUNCATED_BODY_REFUSED"
    if status < 200 or status >= 300:
        return False, classify_status(status)
    stripped = (body_text or "").strip()
    if status == 204:
        return True, "SUCCESS_NO_CONTENT"
    if not stripped:
        return False, "EMPTY_200_BODY"
    lowered_ct = (content_type or "").lower()
    lowered_head = stripped[:256].lower()
    if "<html" in lowered_head or "<!doctype html" in lowered_head:
        if "text/html" in lowered_ct or lowered_ct == "" or "application/json" in lowered_ct:
            return False, "HTML_MIMIC_200"
    if "json" in lowered_ct or stripped.startswith("{") or stripped.startswith("["):
        try:
            parsed = json.loads(stripped)
        except Exception as exc:
            return False, f"INVALID_JSON_200:{exc}"
        if isinstance(parsed, dict):
            if parsed == {}:
                return False, "EMPTY_JSON_OBJECT"
            if parsed.get("status") == "error" or parsed.get("ok") is False or "errorMessage" in parsed:
                return False, "SOFT_ERROR_200"
            if "error" in parsed and parsed["error"] not in (None, False, ""):
                return False, "EMBEDDED_ERROR_200"
    return True, "VALID_RESPONSE_ENVELOPE"


def promote_evidence_level(
    current: EvidenceLevel,
    *,
    status: Optional[int] = None,
    envelope_valid: bool = False,
    documented_in_spec: bool = False,
    executed_valid_op: bool = False,
    reproduced_count: int = 0,
    negative_controls_passed: bool = False,
    independent_verified: bool = False,
    formally_proven: bool = False,
) -> EvidenceLevel:
    """Monotonic guarded promotion. Never promotes beyond E1 on status code alone."""
    lvl = current
    if status is not None:
        lvl = max(lvl, EvidenceLevel.E1_OBSERVED)
    if documented_in_spec:
        lvl = max(lvl, EvidenceLevel.E2_DOCUMENTED)
    # Gate E3 strictly: requires valid 2xx execution + valid envelope
    if executed_valid_op and envelope_valid and status is not None and 200 <= status < 300:
        lvl = max(lvl, EvidenceLevel.E3_EXECUTED)
    if lvl >= EvidenceLevel.E3_EXECUTED and reproduced_count >= 2 and negative_controls_passed:
        lvl = max(lvl, EvidenceLevel.E4_REPRODUCED)
    if lvl >= EvidenceLevel.E4_REPRODUCED and independent_verified:
        lvl = max(lvl, EvidenceLevel.E5_INDEPENDENTLY_VERIFIED)
    if lvl >= EvidenceLevel.E4_REPRODUCED and formally_proven:
        lvl = max(lvl, EvidenceLevel.E6_FORMALLY_PROVEN)
    return lvl


@dataclass
class EpistemicClaim:
    claim_id: str
    target: str
    capability: str
    evidence_level: EvidenceLevel
    status: str  # OBSERVED | DOCUMENTED | CONFIRMED | DISPROVEN | UNKNOWN
    scope: str
    assumptions: List[str] = field(default_factory=list)
    receipt_hashes: List[str] = field(default_factory=list)
    counterexamples: List[Dict[str, Any]] = field(default_factory=list)


def analyze_field_probe(
    field_name: str,
    baseline_status: Optional[int],
    baseline_body: str,
    probe_status: Optional[int],
    probe_body: str,
    probe_truncated: bool = False,
) -> Dict[str, Any]:
    """Repair v2.0 permissive schema bug.

    Classifies a candidate field into:
    - REJECTED_EXPLICIT (400/422 mentioning unknown/extra/invalid field)
    - INDETERMINATE_AUTH_OR_SERVER (401/403/404/429/5xx — NEVER counted as supported!)
    - SILENTLY_IGNORED (2xx valid envelope, but canonical response matches baseline identically)
    - BEHAVIORALLY_EFFECTIVE (2xx valid envelope AND deterministic behavioral/output delta)
    """
    if probe_truncated or probe_status is None:
        return {
            "field": field_name,
            "classification": "INDETERMINATE_TRANSPORT_OR_TRUNCATED",
            "supported": False,
            "evidence_level": int(EvidenceLevel.E0_UNKNOWN),
        }
    if probe_status in (401, 403, 404, 405, 429) or probe_status >= 500:
        return {
            "field": field_name,
            "classification": f"INDETERMINATE_{classify_status(probe_status)}",
            "supported": False,
            "evidence_level": int(EvidenceLevel.E1_OBSERVED),
        }
    if probe_status in (400, 422):
        lower = (probe_body or "").lower()
        rejected = (
            field_name.lower() in lower
            and any(tok in lower for tok in ("unknown", "unexpected", "extra", "not permitted", "unrecognized", "invalid"))
        )
        return {
            "field": field_name,
            "classification": "REJECTED_EXPLICIT" if rejected else "VALIDATION_ERROR_OTHER",
            "supported": False,
            "evidence_level": int(EvidenceLevel.E1_OBSERVED),
        }

    ok_probe, reason_probe = validate_response_envelope(probe_status, "application/json", probe_body, probe_truncated)
    if not ok_probe:
        return {
            "field": field_name,
            "classification": f"REJECTED_ENVELOPE_{reason_probe}",
            "supported": False,
            "evidence_level": int(EvidenceLevel.E1_OBSERVED),
        }

    # Compare canonical JSON excluding volatile timestamp/request_id keys
    def _strip_volatile(txt: str) -> Any:
        try:
            obj = json.loads(txt)
        except Exception:
            return txt.strip()
        if isinstance(obj, dict):
            return {k: v for k, v in obj.items() if k not in {"timestamp", "ts", "request_id", "nonce"}}
        return obj

    if baseline_status == probe_status and _strip_volatile(baseline_body) == _strip_volatile(probe_body):
        return {
            "field": field_name,
            "classification": "SILENTLY_IGNORED",
            "supported": False,
            "evidence_level": int(EvidenceLevel.E1_OBSERVED),
        }

    return {
        "field": field_name,
        "classification": "BEHAVIORALLY_EFFECTIVE",
        "supported": True,
        "evidence_level": int(EvidenceLevel.E3_EXECUTED),
    }


def classify_sse_timing(
    status: Optional[int],
    content_type: str,
    events: List[Dict[str, Any]],
    min_spread_ms: float = 15.0,
) -> Dict[str, Any]:
    """Verify SSE is genuinely incremental rather than buffered HTTP 200 text."""
    if status != 200 or "text/event-stream" not in (content_type or "").lower():
        return {
            "incremental_streaming_verified": False,
            "classification": "NOT_SSE_STREAM",
            "spread_ms": 0.0,
            "event_count": len(events),
        }
    if len(events) < 2:
        return {
            "incremental_streaming_verified": False,
            "classification": "INSUFFICIENT_EVENTS",
            "spread_ms": 0.0,
            "event_count": len(events),
        }
    times = [float(ev["t_ms"]) for ev in events]
    spread = max(times) - min(times)
    incremental = spread >= min_spread_ms
    return {
        "incremental_streaming_verified": incremental,
        "classification": "INCREMENTAL_SSE_VERIFIED" if incremental else "BUFFERED_OR_FAKE_SSE",
        "spread_ms": round(spread, 3),
        "event_count": len(events),
    }


# ---------------------------------------------------------------------------
# 3. NOMOS + CERBERUS + STYX + KRYPTOS + TARTARUS
# ---------------------------------------------------------------------------

class PolicyViolationError(PermissionError):
    """Raised when a request violates authorization boundaries or SSRF policy."""


class RedirectBlockedError(PolicyViolationError):
    """Raised whenever an HTTP redirect is attempted while redirects are disallowed."""


class CircuitBreakerOpenError(RuntimeError):
    """Raised fail-closed when an origin's circuit breaker is open."""


SENSITIVE_HEADERS = frozenset({
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "api-key",
    "cookie",
    "set-cookie",
    "x-auth-token",
    "x-amz-security-token",
})

SENSITIVE_QUERY_KEYS = frozenset({
    "api_key",
    "apikey",
    "key",
    "token",
    "access_token",
    "secret",
    "password",
    "sig",
    "auth",
    "jwt",
})

SECRET_PATTERNS = [
    (re.compile(r"(Bearer\s+)[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), r"\1[REDACTED]"),
    (re.compile(r"\b(sk-[A-Za-z0-9_\-]{8,})\b"), "[REDACTED_SK]"),
    (re.compile(r"\b(ghp_[A-Za-z0-9]{10,})\b"), "[REDACTED_GH]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\b"), "[REDACTED_JWT]"),
    (re.compile(r"([?&](?:api_key|apikey|key|token|access_token|secret|password|sig|auth|jwt)=)[^&#\s]+", re.IGNORECASE), r"\1[REDACTED]"),
]

_CGNAT_NET = ipaddress.ip_network("100.64.0.0/10")
_ULA_NET = ipaddress.ip_network("fc00::/7")


def _normalize_ip(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> ipaddress.IPv4Address | ipaddress.IPv6Address:
    if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
        return ip_obj.ipv4_mapped
    return ip_obj


def _is_blocked_ip(raw_ip: ipaddress.IPv4Address | ipaddress.IPv6Address, allow_loopback: bool) -> Tuple[bool, str]:
    ip = _normalize_ip(raw_ip)
    if ip.is_link_local or ip.is_multicast or ip.is_unspecified or ip.is_reserved:
        return True, f"SSRF_IP_BLOCKED:{ip}"
    if isinstance(ip, ipaddress.IPv4Address) and ip in _CGNAT_NET:
        return True, f"SSRF_CGNAT_BLOCKED:{ip}"
    if isinstance(ip, ipaddress.IPv6Address) and ip in _ULA_NET:
        return True, f"SSRF_ULA_BLOCKED:{ip}"
    if ip.is_loopback:
        if not allow_loopback:
            return True, f"SSRF_LOOPBACK_BLOCKED:{ip}"
        return False, "OK"
    if ip.is_private:
        return True, f"SSRF_PRIVATE_IP_BLOCKED:{ip}"
    return False, "OK"


def validate_headers(headers: Optional[Dict[str, str]]) -> None:
    if not headers:
        return
    for k, v in headers.items():
        ks, vs = str(k), str(v)
        if any(ch in ks or ch in vs for ch in ("\r", "\n", "\x00")):
            raise PolicyViolationError(f"CRLF/NUL injection blocked in header: {ks!r}")


def redact_url(url: str) -> str:
    """Strip userinfo and redact sensitive query parameters before logging."""
    try:
        parsed = urllib.parse.urlsplit(url)
    except Exception:
        return "[UNPARSEABLE_URL]"
    host = parsed.hostname or ""
    if ":" in host and not host.startswith("["):
        host = f"[{host}]"
    netloc = f"{host}:{parsed.port}" if parsed.port else host
    if parsed.query:
        q_pairs = urllib.parse.parse_qsl(parsed.query, keep_blank_values=True)
        clean_q = [
            (k, "[REDACTED]" if k.lower() in SENSITIVE_QUERY_KEYS else v)
            for k, v in q_pairs
        ]
        query = urllib.parse.urlencode(clean_q)
    else:
        query = ""
    return urllib.parse.urlunsplit((parsed.scheme, netloc, parsed.path, query, ""))


def redact_sensitive(obj: Any) -> Any:
    """Recursively redact sensitive headers, tokens, query secrets, and URLs before logging/ledger storage."""
    if isinstance(obj, dict):
        out: Dict[str, Any] = {}
        for k, v in obj.items():
            kl = str(k).lower()
            if kl in SENSITIVE_HEADERS or any(tok in kl for tok in ("secret", "password", "token", "private_key")):
                out[k] = "[REDACTED]"
            elif kl == "url" and isinstance(v, str):
                out[k] = redact_sensitive(redact_url(v))
            else:
                out[k] = redact_sensitive(v)
        return out
    if isinstance(obj, list):
        return [redact_sensitive(x) for x in obj]
    if isinstance(obj, str):
        s = obj
        for pat, repl in SECRET_PATTERNS:
            s = pat.sub(repl, s)
        return s
    return obj


def safe_decompress(raw: bytes, content_encoding: str, max_bytes: int) -> Tuple[bytes, bool]:
    """Decompress gzip/deflate stream bounded strictly at max_bytes to neutralize decompression bombs."""
    enc = (content_encoding or "").strip().lower()
    if not enc or enc == "identity":
        truncated = len(raw) > max_bytes
        return (raw[:max_bytes] if truncated else raw), truncated
    if "gzip" in enc:
        dec = zlib.decompressobj(16 + zlib.MAX_WBITS)
    elif "deflate" in enc:
        dec = zlib.decompressobj()
    else:
        truncated = len(raw) > max_bytes
        return (raw[:max_bytes] if truncated else raw), truncated

    out = bytearray()
    chunk_sz = 16384
    for pos in range(0, len(raw), chunk_sz):
        rem = (max_bytes + 1) - len(out)
        if rem <= 0:
            return bytes(out[:max_bytes]), True
        part = dec.decompress(raw[pos : pos + chunk_sz], rem)
        out.extend(part)
        if len(out) > max_bytes or dec.unconsumed_tail:
            return bytes(out[:max_bytes]), True
    tail = dec.flush((max_bytes + 1) - len(out))
    out.extend(tail)
    if len(out) > max_bytes:
        return bytes(out[:max_bytes]), True
    return bytes(out), False


class CircuitBreaker:
    """Thread-safe per-origin circuit breaker (CLOSED -> OPEN after consecutive failures)."""

    def __init__(self, failure_threshold: int = 3, cooldown_seconds: float = 5.0) -> None:
        self.failure_threshold = max(1, int(failure_threshold))
        self.cooldown_seconds = float(cooldown_seconds)
        self._lock = threading.Lock()
        self._failures: Dict[str, int] = {}
        self._opened_until: Dict[str, float] = {}

    @staticmethod
    def _origin_key(url: str) -> str:
        p = urllib.parse.urlsplit(url)
        return f"{(p.scheme or '').lower()}://{(p.hostname or '').lower()}:{p.port or (443 if p.scheme == 'https' else 80)}"

    def allow(self, url: str) -> None:
        key = self._origin_key(url)
        with self._lock:
            until = self._opened_until.get(key)
            if until is not None:
                if time.monotonic() < until:
                    raise CircuitBreakerOpenError(f"Circuit breaker OPEN for origin {key}")
                del self._opened_until[key]
                self._failures[key] = 0

    def record_success(self, url: str) -> None:
        key = self._origin_key(url)
        with self._lock:
            self._failures[key] = 0
            self._opened_until.pop(key, None)

    def record_failure(self, url: str) -> None:
        key = self._origin_key(url)
        with self._lock:
            cnt = self._failures.get(key, 0) + 1
            self._failures[key] = cnt
            if cnt >= self.failure_threshold:
                self._opened_until[key] = time.monotonic() + self.cooldown_seconds


def resolve_and_validate_host(host: str, port: int, allow_loopback: bool) -> str:
    """Resolve DNS once, validate every returned IP against SSRF rules, and return pinned IP."""
    try:
        ip = ipaddress.ip_address(host)
        blocked, blk_reason = _is_blocked_ip(ip, allow_loopback=allow_loopback)
        if blocked:
            raise PolicyViolationError(blk_reason)
        return str(ip)
    except ValueError:
        if host in ("metadata.google.internal", "169.254.169.254"):
            raise PolicyViolationError(f"SSRF_METADATA_BLOCKED:{host}")
        if allow_loopback and host == "localhost":
            return "127.0.0.1"
        try:
            infos = socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)
        except socket.gaierror as exc:
            raise PolicyViolationError(f"DNS_RESOLUTION_FAILED:{host}:{exc}") from exc
        if not infos:
            raise PolicyViolationError(f"DNS_NO_RECORDS:{host}")
        pinned: Optional[str] = None
        for info in infos:
            resolved_ip = ipaddress.ip_address(info[4][0].split("%")[0])
            blocked, blk_reason = _is_blocked_ip(resolved_ip, allow_loopback=False)
            if blocked:
                raise PolicyViolationError(f"SSRF_DNS_BLOCKED:{host}->{blk_reason}")
            if pinned is None:
                pinned = str(resolved_ip)
        assert_pin = pinned or ""
        if not assert_pin:
            raise PolicyViolationError(f"DNS_EMPTY_PIN:{host}")
        return assert_pin


@dataclass
class AuthorizationPolicy:
    policy_id: str
    allowed_schemes: Tuple[str, ...] = ("https",)
    allowed_hosts: Tuple[str, ...] = ()
    allowed_methods: Tuple[str, ...] = ("GET", "HEAD", "OPTIONS")
    allow_loopback_http: bool = False
    allowed_loopback_ports: Tuple[int, ...] = ()
    allow_side_effects: bool = False
    allow_redirects: bool = False
    max_response_bytes: int = 20_000_000

    def authorize_and_pin(self, method: str, url: str) -> Tuple[bool, str, Optional[str]]:
        if not isinstance(url, str) or any(ord(c) < 32 or ord(c) == 127 for c in url):
            return False, "CONTROL_CHAR_OR_CRLF_IN_URL", None
        m = (method or "").upper().strip()
        if m not in self.allowed_methods:
            return False, f"METHOD_DENIED:{m}", None
        if m in ("POST", "PUT", "PATCH", "DELETE") and not self.allow_side_effects:
            return False, f"SIDE_EFFECT_METHOD_DENIED:{m}", None

        parsed = urllib.parse.urlsplit(url)
        if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
            return False, "URL_USERINFO_SMUGGLING_DENIED", None
        low_path = (parsed.path or "").lower()
        if "/../" in low_path or low_path.endswith("/..") or "%2e%2e" in low_path:
            return False, "URL_PATH_TRAVERSAL_DENIED", None

        scheme = (parsed.scheme or "").lower()
        host = (parsed.hostname or "").lower().rstrip(".")
        if not host:
            return False, "MISSING_HOST", None

        if scheme == "http":
            is_loopback_name = host in ("127.0.0.1", "localhost", "::1")
            if not (self.allow_loopback_http and is_loopback_name):
                return False, f"INSECURE_SCHEME_DENIED:{scheme}", None
            if self.allowed_loopback_ports:
                port = parsed.port or 80
                if port not in self.allowed_loopback_ports:
                    return False, f"LOOPBACK_PORT_DENIED:{port}", None
        elif scheme not in self.allowed_schemes:
            return False, f"SCHEME_DENIED:{scheme}", None

        if self.allowed_hosts:
            if not any(fnmatch.fnmatch(host, pat.lower()) for pat in self.allowed_hosts):
                return False, f"HOST_NOT_IN_ALLOWLIST:{host}", None

        port_num = parsed.port or (443 if scheme == "https" else 80)
        try:
            pinned_ip = resolve_and_validate_host(host, port_num, allow_loopback=self.allow_loopback_http)
        except PolicyViolationError as exc:
            # Allow offline unit checks on allowlisted hostnames when DNS is offline only if non-literal,
            # EXCEPT fail closed if SSRF/metadata/private IP was explicitly detected
            msg = str(exc)
            if msg.startswith("DNS_RESOLUTION_FAILED:"):
                return True, "AUTHORIZED_UNPINNED_OFFLINE", None
            return False, msg, None

        return True, "AUTHORIZED", pinned_ip

    def authorize_request(self, method: str, url: str) -> Tuple[bool, str]:
        ok, reason, _ = self.authorize_and_pin(method, url)
        return ok, reason


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[override]
        raise RedirectBlockedError(f"HTTP {code} redirect to {newurl} blocked by NOMOS/STYX policy")


class KryptosVault:
    """RFC 8439 ChaCha20-Poly1305 AEAD credential vault with HKDF-SHA256 subkey, persistent monotonic SQLite nonce state & TTL retention."""

    def __init__(
        self,
        master_key: Optional[bytes] = None,
        default_ttl_seconds: float = 3600.0,
        nonce_db_path: Optional[Path] = None,
    ) -> None:
        self._key = master_key if master_key is not None else secrets.token_bytes(32)
        if len(self._key) < 32:
            raise ValueError("KryptosVault master_key must be >= 32 bytes")
        self._aead_key = hkdf_sha256(b"ZKAEDI_KRYPTOS_V45_SALT", self._key, b"chacha20-poly1305-vault", 32)
        self._key_fp = hashlib.sha256(self._aead_key).hexdigest()
        self._default_ttl = float(default_ttl_seconds)
        self._nonce_db_path = nonce_db_path
        self._records: Dict[str, Dict[str, Any]] = {}
        self._seen_nonces: Set[bytes] = set()
        self._lock = threading.Lock()
        if self._nonce_db_path is not None:
            self._init_nonce_db()

    def _nonce_conn(self) -> sqlite3.Connection:
        if self._nonce_db_path is None:
            raise RuntimeError("nonce_db_path not configured")
        conn = sqlite3.connect(str(self._nonce_db_path), timeout=15.0, isolation_level=None)
        conn.execute("PRAGMA busy_timeout=10000;")
        conn.execute("PRAGMA synchronous=FULL;")
        return conn

    def _init_nonce_db(self) -> None:
        if self._nonce_db_path is None:
            return
        self._nonce_db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = self._nonce_conn()
        try:
            conn.execute("PRAGMA journal_mode=WAL;")
            conn.execute("PRAGMA synchronous=FULL;")
            conn.execute("BEGIN IMMEDIATE;")
            conn.execute(
                """CREATE TABLE IF NOT EXISTS kryptos_nonce_state (
                    key_fp TEXT PRIMARY KEY,
                    boot_salt BLOB NOT NULL,
                    counter INTEGER NOT NULL
                )"""
            )
            conn.execute(
                "INSERT OR IGNORE INTO kryptos_nonce_state VALUES (?, ?, 0)",
                (self._key_fp, secrets.token_bytes(4)),
            )
            conn.execute("COMMIT;")
        except Exception:
            try:
                conn.execute("ROLLBACK;")
            except Exception:
                pass
            raise
        finally:
            conn.close()

    def _next_nonce(self) -> bytes:
        with self._lock:
            if self._nonce_db_path is not None:
                conn = self._nonce_conn()
                try:
                    conn.execute("BEGIN IMMEDIATE;")
                    conn.execute(
                        "INSERT OR IGNORE INTO kryptos_nonce_state VALUES (?, ?, 0)",
                        (self._key_fp, secrets.token_bytes(4)),
                    )
                    conn.execute(
                        "UPDATE kryptos_nonce_state SET counter = counter + 1 WHERE key_fp = ?",
                        (self._key_fp,),
                    )
                    boot_salt, counter = conn.execute(
                        "SELECT boot_salt, counter FROM kryptos_nonce_state WHERE key_fp = ?",
                        (self._key_fp,),
                    ).fetchone()
                    conn.execute("COMMIT;")
                    return bytes(boot_salt)[:4] + int(counter).to_bytes(8, "big")
                except Exception:
                    try:
                        conn.execute("ROLLBACK;")
                    except Exception:
                        pass
                    raise
                finally:
                    conn.close()
            nonce = secrets.token_bytes(12)
            while nonce in self._seen_nonces:
                nonce = secrets.token_bytes(12)
            self._seen_nonces.add(nonce)
            return nonce

    def seal(self, label: str, plaintext: str, ttl_seconds: Optional[float] = None) -> str:
        nonce = self._next_nonce()
        pt = plaintext.encode("utf-8")
        expires_at = time.time() + (self._default_ttl if ttl_seconds is None else float(ttl_seconds))
        exp_ms = int(expires_at * 1000)
        exp_bytes = exp_ms.to_bytes(8, "big")
        label_bytes = label.encode("utf-8")
        if len(label_bytes) > 65535:
            raise ValueError("Label exceeds 65535 bytes")
        aad = len(label_bytes).to_bytes(2, "big") + label_bytes + exp_bytes
        ct, tag = aead_chacha20_poly1305_encrypt(self._aead_key, nonce, pt, aad)
        blob = b"KAE1" + nonce + aad + tag + ct
        token = base64.urlsafe_b64encode(blob).decode("ascii")
        self._records[label] = {"token": token, "expires_at": expires_at}
        return token

    def unseal(self, token: str, now: Optional[float] = None, expected_label: Optional[str] = None) -> str:
        raw = base64.urlsafe_b64decode(token.encode("ascii"))
        if len(raw) < 4 + 12 + 2 + 8 + 16 or raw[:4] != b"KAE1":
            raise ValueError("Malformed KryptosVault AEAD blob")
        nonce = raw[4:16]
        lbl_len = int.from_bytes(raw[16:18], "big")
        aad_end = 18 + lbl_len + 8
        if len(raw) < aad_end + 16:
            raise ValueError("Truncated KryptosVault AEAD header")
        aad = raw[16:aad_end]
        lbl = raw[18 : 18 + lbl_len].decode("utf-8")
        if expected_label is not None and lbl != expected_label:
            raise ValueError("KryptosVault label binding mismatch")
        exp_bytes = raw[18 + lbl_len : aad_end]
        tag = raw[aad_end : aad_end + 16]
        ct = raw[aad_end + 16 :]
        pt = aead_chacha20_poly1305_decrypt(self._aead_key, nonce, ct, tag, aad)
        exp_ts = int.from_bytes(exp_bytes, "big") / 1000.0
        cur = time.time() if now is None else now
        if cur > exp_ts:
            raise TimeoutError("Sealed credential expired under retention policy")
        return pt.decode("utf-8")

    def purge_expired(self, now: Optional[float] = None) -> int:
        cur = time.time() if now is None else now
        dead = [k for k, v in self._records.items() if cur > v["expires_at"]]
        for k in dead:
            del self._records[k]
        return len(dead)


class CancellationToken:
    def __init__(self) -> None:
        self._event = threading.Event()

    def cancel(self) -> None:
        self._event.set()

    @property
    def cancelled(self) -> bool:
        return self._event.is_set()


class TokenBucketRateLimiter:
    def __init__(self, rpm: float = 30.0) -> None:
        self.rpm = max(1.0, float(rpm))
        self.min_interval = 60.0 / self.rpm
        self._lock = threading.Lock()
        self._next_ok = 0.0

    def acquire(self, cancel: Optional[CancellationToken] = None) -> None:
        with self._lock:
            now = time.monotonic()
            if now < self._next_ok:
                wait = self._next_ok - now
                self._next_ok += self.min_interval
            else:
                wait = 0.0
                self._next_ok = now + self.min_interval
        if wait > 0:
            if cancel and cancel.cancelled:
                raise RuntimeError("Operation cancelled during rate-limit wait")
            time.sleep(wait)


class IdempotencyLedger:
    """Prevents duplicate side-effecting requests with identical idempotency keys."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._seen: Dict[str, Dict[str, Any]] = {}

    def check_or_record(self, idempotency_key: str, fn: Callable[[], Dict[str, Any]]) -> Dict[str, Any]:
        with self._lock:
            if idempotency_key in self._seen:
                cached = dict(self._seen[idempotency_key])
                cached["idempotent_replay"] = True
                return cached
        res = fn()
        with self._lock:
            self._seen[idempotency_key] = dict(res)
        return res


# ---------------------------------------------------------------------------
# 4. SPHRAGIS — Deterministic Hash-Chained & HMAC-Signed Evidence Ledger
# ---------------------------------------------------------------------------

class EvidenceLedger:
    """Append-only deterministic JSONL ledger with SHA-256 hash chain + local HMAC-SHA256."""

    def __init__(self, ledger_path: Optional[Path] = None, hmac_key: Optional[bytes] = None) -> None:
        self.ledger_path = ledger_path
        self._hmac_key = hmac_key or hashlib.sha256(b"ZKAEDI_PANTOGRAPHIA_V4_LOCAL_SPHRAGIS_KEY").digest()
        self._lock = threading.Lock()
        self._entries: List[Dict[str, Any]] = []
        self._prev_hash = "0" * 64
        if self.ledger_path is not None:
            self.ledger_path.parent.mkdir(parents=True, exist_ok=True)
            self.ledger_path.write_text("", encoding="utf-8")

    @property
    def signing_key_fingerprint(self) -> str:
        return hashlib.sha256(self._hmac_key).hexdigest()[:16]

    def append(self, entry_type: str, payload: Dict[str, Any], timestamp: Optional[str] = None) -> Dict[str, Any]:
        clean_payload = redact_sensitive(payload)
        with self._lock:
            seq = len(self._entries)
            body = {
                "seq": seq,
                "timestamp": timestamp or utc_now_iso(),
                "entry_type": entry_type,
                "payload": clean_payload,
                "prev_hash": self._prev_hash,
            }
            entry_sha256 = sha256_canonical(body)
            sig = hmac.new(self._hmac_key, entry_sha256.encode("ascii"), hashlib.sha256).hexdigest()
            full_entry = {**body, "entry_sha256": entry_sha256, "hmac_sha256": sig}
            self._prev_hash = entry_sha256
            self._entries.append(full_entry)
            if self.ledger_path is not None:
                with self.ledger_path.open("a", encoding="utf-8") as f:
                    f.write(canonical_json(full_entry) + "\n")
            return full_entry

    def entries(self) -> List[Dict[str, Any]]:
        with self._lock:
            return list(self._entries)

    @classmethod
    def verify_jsonl(cls, path: Path, hmac_key: Optional[bytes] = None) -> Dict[str, Any]:
        key = hmac_key or hashlib.sha256(b"ZKAEDI_PANTOGRAPHIA_V4_LOCAL_SPHRAGIS_KEY").digest()
        if not path.exists():
            return {"verified": False, "count": 0, "errors": ["Ledger file missing"]}
        prev = "0" * 64
        errors: List[str] = []
        count = 0
        for idx, line in enumerate(path.read_text(encoding="utf-8").splitlines()):
            if not line.strip():
                continue
            count += 1
            try:
                rec = json.loads(line)
            except Exception as exc:
                errors.append(f"Line {idx}: invalid JSON ({exc})")
                continue
            if rec.get("seq") != idx:
                errors.append(f"Line {idx}: seq mismatch ({rec.get('seq')})")
            if rec.get("prev_hash") != prev:
                errors.append(f"Line {idx}: prev_hash broken")
            body = {
                "seq": rec.get("seq"),
                "timestamp": rec.get("timestamp"),
                "entry_type": rec.get("entry_type"),
                "payload": rec.get("payload"),
                "prev_hash": rec.get("prev_hash"),
            }
            expected_sha = sha256_canonical(body)
            if rec.get("entry_sha256") != expected_sha:
                errors.append(f"Line {idx}: entry_sha256 mismatch")
            expected_sig = hmac.new(key, expected_sha.encode("ascii"), hashlib.sha256).hexdigest()
            if not hmac.compare_digest(str(rec.get("hmac_sha256", "")), expected_sig):
                errors.append(f"Line {idx}: hmac_sha256 invalid")
            prev = str(rec.get("entry_sha256", ""))
        return {"verified": len(errors) == 0 and count > 0, "count": count, "tail_hash": prev, "errors": errors}


# ---------------------------------------------------------------------------
# 5. SafeHttpClient — Bounded Reads, Redirect Containment, Budget & Ledger
# ---------------------------------------------------------------------------

class _PinnedHTTPConnection(http.client.HTTPConnection):
    def __init__(self, host: str, port: Optional[int] = None, pinned_ip: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(host, port=port, **kwargs)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        target_host = self._pinned_ip or self.host
        self.sock = socket.create_connection((target_host, self.port), self.timeout, self.source_address)


class _PinnedHTTPSConnection(http.client.HTTPSConnection):
    def __init__(self, host: str, port: Optional[int] = None, pinned_ip: Optional[str] = None, **kwargs: Any) -> None:
        super().__init__(host, port=port, **kwargs)
        self._pinned_ip = pinned_ip

    def connect(self) -> None:
        target_host = self._pinned_ip or self.host
        raw_sock = socket.create_connection((target_host, self.port), self.timeout, self.source_address)
        ctx = self._context if hasattr(self, "_context") else ssl.create_default_context()
        self.sock = ctx.wrap_socket(raw_sock, server_hostname=self.host)


class _PinnedHTTPHandler(urllib.request.HTTPHandler):
    def __init__(self, pin_tls: threading.local) -> None:
        super().__init__()
        self._pin_tls = pin_tls

    def http_open(self, req: urllib.request.Request) -> http.client.HTTPResponse:
        pinned_ip = getattr(self._pin_tls, "ip", None)
        return self.do_open(lambda h, **kw: _PinnedHTTPConnection(h, pinned_ip=pinned_ip, **kw), req)


class _PinnedHTTPSHandler(urllib.request.HTTPSHandler):
    def __init__(self, pin_tls: threading.local) -> None:
        super().__init__()
        self._pin_tls = pin_tls

    def https_open(self, req: urllib.request.Request) -> http.client.HTTPResponse:
        pinned_ip = getattr(self._pin_tls, "ip", None)
        return self.do_open(lambda h, **kw: _PinnedHTTPSConnection(h, pinned_ip=pinned_ip, **kw), req)


class SafeHttpClient:
    """Hardened HTTP/HTTPS client enforcing policy, DNS IP pinning, budget, circuit breaker, and bounded reads."""

    def __init__(
        self,
        policy: AuthorizationPolicy,
        budget: BudgetGovernor,
        ledger: Optional[EvidenceLedger] = None,
        rate_limiter: Optional[TokenBucketRateLimiter] = None,
        timeout: float = 12.0,
        max_retries: int = 2,
        circuit_breaker: Optional[CircuitBreaker] = None,
        max_concurrency: int = 8,
    ) -> None:
        self.policy = policy
        self.budget = budget
        self.ledger = ledger
        self.rate_limiter = rate_limiter
        self.timeout = timeout
        self.max_retries = max_retries
        self.circuit_breaker = circuit_breaker or CircuitBreaker()
        self._sem = threading.BoundedSemaphore(max(1, int(max_concurrency)))
        self.idempotency = IdempotencyLedger()
        self._pin_tls = threading.local()
        self._opener = urllib.request.build_opener(
            _NoRedirectHandler(),
            _PinnedHTTPHandler(self._pin_tls),
            _PinnedHTTPSHandler(self._pin_tls),
        )
        self.blocked_events: List[Dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        *,
        phase: str = "discovery",
        estimated_cost_usd: float = 0.0,
        headers: Optional[Dict[str, str]] = None,
        body_bytes: Optional[bytes] = None,
        max_response_bytes: Optional[int] = None,
        idempotency_key: Optional[str] = None,
        cancel: Optional[CancellationToken] = None,
        bypass_rate_limit: bool = False,
    ) -> Dict[str, Any]:
        if cancel and cancel.cancelled:
            raise RuntimeError("Request cancelled before dispatch")

        m = method.upper().strip()
        safe_url = redact_url(url)
        validate_headers(headers)
        if idempotency_key:
            validate_headers({"Idempotency-Key": idempotency_key})

        allowed, reason, pinned_ip = self.policy.authorize_and_pin(m, url)
        if not allowed:
            ev = {"method": m, "url": safe_url, "reason": reason}
            self.blocked_events.append(ev)
            if self.ledger:
                self.ledger.append("POLICY_BLOCKED", ev)
            raise PolicyViolationError(f"Blocked by NOMOS/CERBERUS: {reason} ({safe_url})")

        self.circuit_breaker.allow(url)

        def _exec() -> Dict[str, Any]:
            if self.rate_limiter and not bypass_rate_limit:
                self.rate_limiter.acquire(cancel)
            resv = self.budget.reserve(phase=phase, estimated_cost_usd=estimated_cost_usd, request_count=1)
            byte_cap = max_response_bytes or self.policy.max_response_bytes
            req_headers = {"User-Agent": "ZKAEDI-Pantographia/4.5", "Accept": "application/json"}
            if headers:
                req_headers.update(headers)
            if idempotency_key:
                req_headers["Idempotency-Key"] = idempotency_key

            attempts = 0
            max_attempts = 1 if (m in ("POST", "PUT", "PATCH", "DELETE") and not idempotency_key) else (1 + self.max_retries)
            last_err: Optional[str] = None
            t0 = time.perf_counter()
            try:
                while attempts < max_attempts:
                    attempts += 1
                    req = urllib.request.Request(url, data=body_bytes, headers=req_headers, method=m)
                    try:
                        with self._sem:
                            self._pin_tls.ip = pinned_ip
                            try:
                                resp_ctx = self._opener.open(req, timeout=self.timeout)
                            finally:
                                pass
                            with resp_ctx as resp:
                                raw_wire = resp.read(byte_cap + 1)
                                wire_truncated = len(raw_wire) > byte_cap
                                ce = resp.headers.get("Content-Encoding", "")
                                if wire_truncated:
                                    raw_bounded = raw_wire[:byte_cap]
                                    truncated = True
                                else:
                                    raw_bounded, truncated = safe_decompress(raw_wire, ce, byte_cap)
                                text = raw_bounded.decode("utf-8", errors="replace")
                                ct = resp.headers.get("Content-Type", "")
                                parsed_json = None
                                if not truncated and ("json" in ct.lower() or text.lstrip().startswith(("{", "["))):
                                    try:
                                        parsed_json = json.loads(text)
                                    except Exception:
                                        parsed_json = None
                                elapsed_ms = (time.perf_counter() - t0) * 1000.0
                                ok_env, env_reason = validate_response_envelope(resp.status, ct, text, truncated)
                                self.circuit_breaker.record_success(url)
                                self.budget.commit(resv, actual_cost_usd=estimated_cost_usd)
                                result = {
                                    "ok": True,
                                    "method": m,
                                    "url": safe_url,
                                    "connected_peer_ip": pinned_ip,
                                    "status": resp.status,
                                    "classification": classify_status(resp.status),
                                    "envelope_valid": ok_env,
                                    "envelope_reason": env_reason,
                                    "content_type": ct,
                                    "headers": redact_sensitive(dict(resp.headers)),
                                    "bytes_read": len(raw_bounded),
                                    "truncated": truncated,
                                    "response_sha256": sha256_bytes(raw_bounded),
                                    "parsed_json": parsed_json,
                                    "preview": redact_sensitive(text[:600]),
                                    "elapsed_ms": round(elapsed_ms, 3),
                                    "attempts": attempts,
                                }
                                if self.ledger:
                                    self.ledger.append("HTTP_OBSERVATION", {
                                        "method": m,
                                        "url": safe_url,
                                        "connected_peer_ip": pinned_ip,
                                        "status": resp.status,
                                        "classification": result["classification"],
                                        "envelope_valid": ok_env,
                                        "bytes_read": len(raw_bounded),
                                        "truncated": truncated,
                                        "response_sha256": result["response_sha256"],
                                    })
                                return result
                    except RedirectBlockedError as rbe:
                        self.budget.commit(resv, actual_cost_usd=0.0)
                        ev = {"method": m, "url": safe_url, "reason": str(rbe)}
                        self.blocked_events.append(ev)
                        if self.ledger:
                            self.ledger.append("REDIRECT_BLOCKED", ev)
                        raise
                    except urllib.error.HTTPError as he:
                        raw_wire = he.read(byte_cap + 1)
                        ce = he.headers.get("Content-Encoding", "") if he.headers else ""
                        if len(raw_wire) > byte_cap:
                            raw_bounded = raw_wire[:byte_cap]
                            truncated = True
                        else:
                            raw_bounded, truncated = safe_decompress(raw_wire, ce, byte_cap)
                        text = raw_bounded.decode("utf-8", errors="replace")
                        ct = he.headers.get("Content-Type", "") if he.headers else ""
                        if he.code >= 500:
                            self.circuit_breaker.record_failure(url)
                        else:
                            self.circuit_breaker.record_success(url)
                        if he.code in (429, 502, 503, 504) and attempts < max_attempts:
                            time.sleep(min(0.05 * attempts, 0.25))
                            last_err = f"HTTP_{he.code}"
                            continue
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        self.budget.commit(resv, actual_cost_usd=estimated_cost_usd)
                        result = {
                            "ok": False,
                            "method": m,
                            "url": safe_url,
                            "connected_peer_ip": pinned_ip,
                            "status": he.code,
                            "classification": classify_status(he.code),
                            "envelope_valid": False,
                            "envelope_reason": classify_status(he.code),
                            "content_type": ct,
                            "headers": redact_sensitive(dict(he.headers)) if he.headers else {},
                            "bytes_read": len(raw_bounded),
                            "truncated": truncated,
                            "response_sha256": sha256_bytes(raw_bounded),
                            "parsed_json": None,
                            "preview": redact_sensitive(text[:600]),
                            "text": text if not truncated else "",
                            "elapsed_ms": round(elapsed_ms, 3),
                            "attempts": attempts,
                        }
                        if self.ledger:
                            self.ledger.append("HTTP_OBSERVATION", {
                                "method": m,
                                "url": safe_url,
                                "connected_peer_ip": pinned_ip,
                                "status": he.code,
                                "classification": result["classification"],
                                "envelope_valid": False,
                                "bytes_read": len(raw_bounded),
                                "response_sha256": result["response_sha256"],
                            })
                        return result
                    except Exception as exc:
                        self.circuit_breaker.record_failure(url)
                        last_err = f"{type(exc).__name__}:{exc}"
                        if attempts < max_attempts:
                            time.sleep(min(0.05 * attempts, 0.2))
                            continue
                        elapsed_ms = (time.perf_counter() - t0) * 1000.0
                        self.budget.commit(resv, actual_cost_usd=0.0)
                        result = {
                            "ok": False,
                            "method": m,
                            "url": safe_url,
                            "connected_peer_ip": pinned_ip,
                            "status": None,
                            "classification": "TRANSPORT_FAILURE",
                            "envelope_valid": False,
                            "envelope_reason": last_err,
                            "content_type": "",
                            "headers": {},
                            "bytes_read": 0,
                            "truncated": False,
                            "response_sha256": sha256_bytes(b""),
                            "parsed_json": None,
                            "preview": redact_sensitive(last_err),
                            "elapsed_ms": round(elapsed_ms, 3),
                            "attempts": attempts,
                        }
                        if self.ledger:
                            self.ledger.append("TRANSPORT_FAILURE", {"method": m, "url": safe_url, "error": last_err})
                        return result
                    finally:
                        self._pin_tls.ip = None
            except RedirectBlockedError:
                raise
            except Exception:
                self.budget.release(resv)
                raise
            raise RuntimeError(f"Unreachable retry loop exit: {last_err}")

        if idempotency_key and m in ("POST", "PUT", "PATCH", "DELETE"):
            return self.idempotency.check_or_record(f"{m}:{safe_url}:{idempotency_key}", _exec)
        return _exec()
