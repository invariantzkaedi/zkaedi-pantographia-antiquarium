"""Constitutional Truth Engine for ZKAEDI API CARTOGRAPHER v3.0 (CHARTOGRAPHIA).

Every response is an observation. Every interpretation is a hypothesis.
Every confirmed capability requires evidence.

Enforces:
- Strict 5-tier epistemic ladder: OBSERVED -> INFERRED -> CORROBORATED -> BEHAVIORALLY_VERIFIED -> REPRODUCED
- Unknown / Unverified / Contradicted / Deprecated classification
- Cryptographic receipt chaining with explicit provenance boundary (self-signed local HMAC vs external provider attestation; never conflates self-signing with provider certification)
- Mandatory pre-persistence & pre-export secret / PII redaction (CART-F07 / BOSS VI)
"""

from __future__ import annotations

import dataclasses
import hashlib
import hmac
import json
import os
import re
import secrets
import time
import uuid
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class EvidenceLevel(str, Enum):
    OBSERVED = "OBSERVED"
    INFERRED = "INFERRED"
    CORROBORATED = "CORROBORATED"
    BEHAVIORALLY_VERIFIED = "BEHAVIORALLY_VERIFIED"
    REPRODUCED = "REPRODUCED"


class ClaimStatus(str, Enum):
    ACTIVE = "ACTIVE"
    UNKNOWN = "UNKNOWN"
    UNVERIFIED = "UNVERIFIED"
    CONTRADICTED = "CONTRADICTED"
    DEPRECATED = "DEPRECATED"


EVIDENCE_RANK: Dict[EvidenceLevel, int] = {
    EvidenceLevel.OBSERVED: 1,
    EvidenceLevel.INFERRED: 2,
    EvidenceLevel.CORROBORATED: 3,
    EvidenceLevel.BEHAVIORALLY_VERIFIED: 4,
    EvidenceLevel.REPRODUCED: 5,
}


def utc_now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def canonical_json(obj: Any) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha256_hex(data: Any) -> str:
    if isinstance(data, str):
        raw = data.encode("utf-8")
    elif isinstance(data, (bytes, bytearray)):
        raw = bytes(data)
    else:
        raw = canonical_json(data).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class SecretRedactor:
    """Deterministic pre-persistence redactor for headers, URLs, query params, and JSON/text bodies.

    Addresses CART-F07 and defeats BOSS VI (THE STOLEN SEAL).
    """

    SENSITIVE_HEADER_NAMES = {
        "authorization",
        "proxy-authorization",
        "x-api-key",
        "api-key",
        "x-auth-token",
        "cookie",
        "set-cookie",
        "payment-signature",
        "x-payment",
        "x-secret",
        "x-session-token",
        "x-csrf-token",
    }

    SENSITIVE_KEY_PATTERNS = re.compile(
        r"(token|secret|password|passwd|api_?key|bearer|private_?key|mnemonic|"
        r"seed_?phrase|authorization|cookie|session_?id|ssn|credit_?card|cvv|signature)",
        re.IGNORECASE,
    )

    VALUE_PATTERNS: List[Tuple[re.Pattern[str], str]] = [
        (re.compile(r"Bearer\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), "Bearer [REDACTED_TOKEN]"),
        (re.compile(r"Basic\s+[A-Za-z0-9+/=]{6,}", re.IGNORECASE), "Basic [REDACTED_CREDENTIALS]"),
        (re.compile(r"\bsk-[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_API_KEY]"),
        (re.compile(r"\bpk_[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_PK_KEY]"),
        (re.compile(r"\brk_[A-Za-z0-9_\-]{12,}\b"), "[REDACTED_RK_KEY]"),
        (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{16,}\b"), "[REDACTED_GH_TOKEN]"),
        (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
        (re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{5,}\b"), "[REDACTED_JWT]"),
        (re.compile(r"\b(?:0x)?[a-fA-F0-9]{64}\b"), "[REDACTED_HEX_SECRET]"),
        (re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"), "[REDACTED_EMAIL]"),
        (re.compile(r"\b\d{3}-\d{2}-\d{4}\b"), "[REDACTED_SSN]"),
        (re.compile(r"(?i)(token|api_key|apikey|secret|sig|auth)=([^&\s\"']+)"), r"\1=[REDACTED_PARAM]"),
    ]

    def redact_text(self, text: str) -> Tuple[str, int]:
        if not text:
            return text, 0
        count = 0
        out = text
        for pat, repl in self.VALUE_PATTERNS:
            out, n = pat.subn(repl, out)
            count += n
        return out, count

    def redact_headers(self, headers: Dict[str, Any]) -> Tuple[Dict[str, str], int]:
        cleaned: Dict[str, str] = {}
        count = 0
        for k, v in (headers or {}).items():
            key_s = str(k)
            if key_s.lower() in self.SENSITIVE_HEADER_NAMES or self.SENSITIVE_KEY_PATTERNS.search(key_s):
                cleaned[key_s] = "[REDACTED_HEADER]"
                count += 1
            else:
                val_s, n = self.redact_text(str(v))
                cleaned[key_s] = val_s
                count += n
        return cleaned, count

    def redact_obj(self, obj: Any) -> Tuple[Any, int]:
        if isinstance(obj, dict):
            out: Dict[str, Any] = {}
            total = 0
            for k, v in obj.items():
                ks = str(k)
                if self.SENSITIVE_KEY_PATTERNS.search(ks):
                    out[ks] = "[REDACTED_FIELD]"
                    total += 1
                else:
                    rv, n = self.redact_obj(v)
                    out[ks] = rv
                    total += n
            return out, total
        if isinstance(obj, list):
            out_list = []
            total = 0
            for item in obj:
                ri, n = self.redact_obj(item)
                out_list.append(ri)
                total += n
            return out_list, total
        if isinstance(obj, str):
            return self.redact_text(obj)
        return obj, 0


class ReceiptSigner:
    """Chained HMAC-SHA256 evidence receipt signer with explicit provenance semantics.

    Addresses BOSS XVI (THE CIRCULAR WITNESS): local HMAC signatures attest ONLY that
    a receipt has not been tampered with since local capture; they are explicitly labeled
    `SELF_SIGNED_LOCAL_HMAC` and `provider_certified = False` unless a genuine third-party
    provider signature / external trust root is attached and verified.
    """

    def __init__(self, key_bytes: Optional[bytes] = None, signer_id: str = "chartographia-local-recorder"):
        self._key = key_bytes if key_bytes is not None else secrets.token_bytes(32)
        self.signer_id = signer_id
        self.key_fingerprint = hashlib.sha256(self._key).hexdigest()[:16]
        self._prev_chain_hash = "GENESIS"

    def sign_payload(self, payload: Dict[str, Any], external_provider_cert: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload_hash = sha256_hex(payload)
        chain_input = f"{self._prev_chain_hash}|{payload_hash}|{self.key_fingerprint}"
        mac = hmac.new(self._key, chain_input.encode("utf-8"), hashlib.sha256).hexdigest()
        chain_hash = sha256_hex({"prev": self._prev_chain_hash, "payload_hash": payload_hash, "hmac": mac})
        envelope = {
            "signer_id": self.signer_id,
            "key_fingerprint": self.key_fingerprint,
            "attestation_type": "SELF_SIGNED_LOCAL_HMAC",
            "provider_certified": False,
            "provider_cert_reason": "Local HMAC confirms capture integrity only; NOT provider certification.",
            "prev_chain_hash": self._prev_chain_hash,
            "payload_hash": payload_hash,
            "hmac_sha256": mac,
            "chain_hash": chain_hash,
            "external_provider_cert": external_provider_cert,
        }
        self._prev_chain_hash = chain_hash
        return envelope

    def verify_envelope(self, payload: Dict[str, Any], envelope: Dict[str, Any]) -> Tuple[bool, str]:
        if envelope.get("key_fingerprint") != self.key_fingerprint:
            return False, "key_fingerprint_mismatch"
        expected_payload_hash = sha256_hex(payload)
        if envelope.get("payload_hash") != expected_payload_hash:
            return False, "payload_hash_mismatch"
        chain_input = f"{envelope.get('prev_chain_hash')}|{expected_payload_hash}|{self.key_fingerprint}"
        expected_mac = hmac.new(self._key, chain_input.encode("utf-8"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(expected_mac, str(envelope.get("hmac_sha256", ""))):
            return False, "hmac_mismatch"
        if envelope.get("provider_certified") is True and not envelope.get("external_provider_cert"):
            return False, "circular_witness_rejected"
        return True, "local_integrity_verified_not_provider_certified"

    @staticmethod
    def assert_not_provider_certified(receipt_dict: Dict[str, Any]) -> Tuple[bool, str]:
        """Rejects any claim of provider certification backed solely by self-signed local HMAC."""
        sig = receipt_dict.get("signature", {})
        if sig.get("attestation_type") == "SELF_SIGNED_LOCAL_HMAC" and sig.get("provider_certified") is True:
            return False, "FORBIDDEN: Self-signed local HMAC cannot assert provider_certified=True (BOSS XVI)"
        if sig.get("provider_certified") is True and not sig.get("external_provider_cert"):
            return False, "FORBIDDEN: provider_certified=True requires external_provider_cert (BOSS XVI)"
        return True, "provenance_honest"


@dataclasses.dataclass
class RedactedReceipt:
    receipt_id: str
    captured_at: str
    protocol: str
    method: str
    target: str
    request_headers: Dict[str, str]
    request_body: Any
    status_code: int
    response_headers: Dict[str, str]
    response_body: Any
    latency_ms: float
    redaction_count: int
    signature: Dict[str, Any]
    environment_id: str = "lab-primary"

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class Observation:
    observation_id: str
    receipt_id: str
    protocol: str
    method: str
    endpoint: str
    status_code: int
    outcome_class: str  # e.g. HTTP_2XX_OK, SEMANTIC_ERROR_IN_200, RFC9110_404_CONCEALMENT, RFC9110_405_WITH_ALLOW, TRANSPORT_FAILURE, RATE_LIMITED
    evidence_level: EvidenceLevel = EvidenceLevel.OBSERVED
    observed_at: str = dataclasses.field(default_factory=utc_now_iso)
    details: Dict[str, Any] = dataclasses.field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        d = dataclasses.asdict(self)
        d["evidence_level"] = self.evidence_level.value
        return d


@dataclasses.dataclass
class Inference:
    inference_id: str
    claim_type: str  # e.g. endpoint_exists, accepted_param, required_param, pricing_model, semantic_capability
    subject: str
    hypothesis: str
    supporting_observation_ids: List[str]
    confidence: float
    evidence_level: EvidenceLevel = EvidenceLevel.INFERRED
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = dataclasses.asdict(self)
        d["evidence_level"] = self.evidence_level.value
        return d


@dataclasses.dataclass
class Counterexample:
    counterexample_id: str
    claim_id: str
    description: str
    receipt_id: str
    violated_expectation: str
    observed_behavior: str
    detected_at: str = dataclasses.field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class UnknownEntry:
    unknown_id: str
    protocol: str
    endpoint: str
    category: str
    reason: str
    blocking_constraint: str  # e.g. BUDGET_CAP, ATLANTIS_DENIED_METHOD, INSUFFICIENT_CONTROLS, RATE_LIMIT
    detected_at: str = dataclasses.field(default_factory=utc_now_iso)

    def to_dict(self) -> Dict[str, Any]:
        return dataclasses.asdict(self)


@dataclasses.dataclass
class CapabilityClaim:
    claim_id: str
    protocol: str
    endpoint: str
    method: str
    capability_name: str
    evidence_level: EvidenceLevel
    status: ClaimStatus
    supporting_receipts: List[str]
    independent_observations: int
    environment_ids: List[str]
    counterexamples: List[str] = dataclasses.field(default_factory=list)
    deprecated_reason: Optional[str] = None
    verified_at: str = dataclasses.field(default_factory=utc_now_iso)
    ttl_seconds: int = 86400
    behavioral_diff_summary: str = ""

    def is_promotable_to_sdk(self) -> bool:
        return (
            self.status == ClaimStatus.ACTIVE
            and self.evidence_level in (EvidenceLevel.BEHAVIORALLY_VERIFIED, EvidenceLevel.REPRODUCED)
            and len(self.counterexamples) == 0
        )

    def to_dict(self) -> Dict[str, Any]:
        d = dataclasses.asdict(self)
        d["evidence_level"] = self.evidence_level.value
        d["status"] = self.status.value
        d["sdk_eligible"] = self.is_promotable_to_sdk()
        return d


class ConstitutionalLedger:
    """Single source of truth enforcing the CHARTOGRAPHIA epistemic constitution."""

    def __init__(self, redactor: Optional[SecretRedactor] = None, signer: Optional[ReceiptSigner] = None):
        self.redactor = redactor or SecretRedactor()
        self.signer = signer or ReceiptSigner()
        self.receipts: Dict[str, RedactedReceipt] = {}
        self.observations: Dict[str, Observation] = {}
        self.inferences: Dict[str, Inference] = {}
        self.claims: Dict[str, CapabilityClaim] = {}
        self.counterexamples: Dict[str, Counterexample] = {}
        self.unknowns: Dict[str, UnknownEntry] = {}

    def record_receipt(
        self,
        protocol: str,
        method: str,
        target: str,
        request_headers: Dict[str, Any],
        request_body: Any,
        status_code: int,
        response_headers: Dict[str, Any],
        response_body: Any,
        latency_ms: float,
        environment_id: str = "lab-primary",
    ) -> RedactedReceipt:
        clean_req_h, c1 = self.redactor.redact_headers(request_headers)
        clean_req_b, c2 = self.redactor.redact_obj(request_body)
        clean_res_h, c3 = self.redactor.redact_headers(response_headers)
        clean_res_b, c4 = self.redactor.redact_obj(response_body)
        clean_target, c5 = self.redactor.redact_text(target)
        redactions = c1 + c2 + c3 + c4 + c5

        rid = f"rcpt_{uuid.uuid4().hex[:12]}"
        captured_at = utc_now_iso()
        payload = {
            "receipt_id": rid,
            "captured_at": captured_at,
            "protocol": protocol,
            "method": method.upper(),
            "target": clean_target,
            "request_headers": clean_req_h,
            "request_body": clean_req_b,
            "status_code": status_code,
            "response_headers": clean_res_h,
            "response_body": clean_res_b,
            "latency_ms": round(latency_ms, 3),
            "environment_id": environment_id,
        }
        sig = self.signer.sign_payload(payload)
        receipt = RedactedReceipt(
            receipt_id=rid,
            captured_at=captured_at,
            protocol=protocol,
            method=method.upper(),
            target=clean_target,
            request_headers=clean_req_h,
            request_body=clean_req_b,
            status_code=status_code,
            response_headers=clean_res_h,
            response_body=clean_res_b,
            latency_ms=round(latency_ms, 3),
            redaction_count=redactions,
            signature=sig,
            environment_id=environment_id,
        )
        self.receipts[rid] = receipt
        return receipt

    def add_observation(self, obs: Observation) -> Observation:
        self.observations[obs.observation_id] = obs
        return obs

    def add_inference(self, inf: Inference) -> Inference:
        self.inferences[inf.inference_id] = inf
        return inf

    def register_claim(self, claim: CapabilityClaim) -> CapabilityClaim:
        # Constitutional check: cannot mark BEHAVIORALLY_VERIFIED without differential evidence or verified behavior
        if claim.evidence_level == EvidenceLevel.BEHAVIORALLY_VERIFIED and not claim.behavioral_diff_summary:
            claim.evidence_level = EvidenceLevel.INFERRED
            claim.status = ClaimStatus.UNVERIFIED
        # Constitutional check: REPRODUCED requires >= 2 distinct environments
        if claim.evidence_level == EvidenceLevel.REPRODUCED and len(set(claim.environment_ids)) < 2:
            claim.evidence_level = EvidenceLevel.BEHAVIORALLY_VERIFIED
        # Counterexamples invalidate active truth
        if claim.counterexamples and claim.status == ClaimStatus.ACTIVE:
            claim.status = ClaimStatus.CONTRADICTED
        self.claims[claim.claim_id] = claim
        return claim

    def record_counterexample(self, claim_id: str, description: str, receipt_id: str, violated: str, observed: str) -> Counterexample:
        cx = Counterexample(
            counterexample_id=f"cx_{uuid.uuid4().hex[:10]}",
            claim_id=claim_id,
            description=description,
            receipt_id=receipt_id,
            violated_expectation=violated,
            observed_behavior=observed,
        )
        self.counterexamples[cx.counterexample_id] = cx
        if claim_id in self.claims:
            claim = self.claims[claim_id]
            claim.counterexamples.append(cx.counterexample_id)
            claim.status = ClaimStatus.CONTRADICTED
        return cx

    def record_unknown(self, protocol: str, endpoint: str, category: str, reason: str, blocking_constraint: str) -> UnknownEntry:
        unk = UnknownEntry(
            unknown_id=f"unk_{uuid.uuid4().hex[:10]}",
            protocol=protocol,
            endpoint=endpoint,
            category=category,
            reason=reason,
            blocking_constraint=blocking_constraint,
        )
        self.unknowns[unk.unknown_id] = unk
        return unk

    def mark_deprecated(self, claim_id: str, reason: str) -> None:
        if claim_id in self.claims:
            self.claims[claim_id].status = ClaimStatus.DEPRECATED
            self.claims[claim_id].deprecated_reason = reason

    def verify_all_receipts(self) -> Tuple[bool, List[str]]:
        errors: List[str] = []
        for rid, rcpt in self.receipts.items():
            payload = {
                "receipt_id": rcpt.receipt_id,
                "captured_at": rcpt.captured_at,
                "protocol": rcpt.protocol,
                "method": rcpt.method,
                "target": rcpt.target,
                "request_headers": rcpt.request_headers,
                "request_body": rcpt.request_body,
                "status_code": rcpt.status_code,
                "response_headers": rcpt.response_headers,
                "response_body": rcpt.response_body,
                "latency_ms": rcpt.latency_ms,
                "environment_id": rcpt.environment_id,
            }
            ok, msg = self.signer.verify_envelope(payload, rcpt.signature)
            if not ok:
                errors.append(f"{rid}: {msg}")
            ok_p, msg_p = self.signer.assert_not_provider_certified(rcpt.to_dict())
            if not ok_p:
                errors.append(f"{rid}: {msg_p}")
        return len(errors) == 0, errors

    def export_endpoint_evidence_schema(self) -> Dict[str, Any]:
        return {
            "$schema": "https://json-schema.org/draft/2020-12/schema",
            "title": "CHARTOGRAPHIA Constitutional Endpoint Evidence Schema v3.0",
            "type": "object",
            "required": [
                "schema_version",
                "evidence_levels",
                "claim_statuses",
                "constitutional_principles",
                "provenance_policy",
            ],
            "schema_version": "3.0.0",
            "evidence_levels": [lvl.value for lvl in EvidenceLevel],
            "claim_statuses": [st.value for st in ClaimStatus],
            "constitutional_principles": [
                "Every response is an observation.",
                "Every interpretation is a hypothesis.",
                "Every confirmed capability requires evidence.",
                "HTTP status codes never substitute for behavioral verification.",
                "Unexplored or budget-blocked paths are emitted as UNKNOWN, never guessed.",
            ],
            "provenance_policy": {
                "local_hmac_means": "capture_integrity_only",
                "provider_certified_requires": "external_provider_cert",
                "redaction_enforced_pre_persistence": True,
            },
        }

    def export_capability_registry(self) -> Dict[str, Any]:
        claims_list = [c.to_dict() for c in self.claims.values()]
        by_level: Dict[str, int] = {lvl.value: 0 for lvl in EvidenceLevel}
        by_status: Dict[str, int] = {st.value: 0 for st in ClaimStatus}
        for c in self.claims.values():
            by_level[c.evidence_level.value] += 1
            by_status[c.status.value] += 1
        return {
            "registry_version": "3.0.0",
            "generated_at": utc_now_iso(),
            "summary": {
                "total_claims": len(claims_list),
                "sdk_eligible_claims": sum(1 for c in self.claims.values() if c.is_promotable_to_sdk()),
                "by_evidence_level": by_level,
                "by_status": by_status,
                "total_receipts": len(self.receipts),
                "total_observations": len(self.observations),
                "total_inferences": len(self.inferences),
                "total_counterexamples": len(self.counterexamples),
                "total_unknowns": len(self.unknowns),
            },
            "claims": claims_list,
            "counterexamples": [cx.to_dict() for cx in self.counterexamples.values()],
            "observations": [o.to_dict() for o in self.observations.values()],
            "inferences": [i.to_dict() for i in self.inferences.values()],
            "receipts": [r.to_dict() for r in self.receipts.values()],
        }

    def export_unknown_registry(self) -> Dict[str, Any]:
        return {
            "registry_version": "3.0.0",
            "generated_at": utc_now_iso(),
            "total_unknowns": len(self.unknowns),
            "unknowns": [u.to_dict() for u in self.unknowns.values()],
        }
