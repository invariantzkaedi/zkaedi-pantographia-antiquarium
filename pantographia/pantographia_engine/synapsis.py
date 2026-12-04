"""Phase IV — SYNAPSIS: 24D Endpoint Fingerprinting & Verified Semantic Wormholes.

Replaces 8D cosine-only wormholes with 24D typed fingerprints (continuous,
categorical, missing-value masked) and W(A,B) = S(A,B) * D(A,B) * E(A,B) * P(A,B).
Never treats similarity S(A,B) alone as proof of semantic equivalence.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

from .foundation import (
    EVIDENCE_WEIGHTS,
    AuthorizationPolicy,
    BudgetGovernor,
    EvidenceLedger,
    EvidenceLevel,
    SafeHttpClient,
    utc_now_iso,
)
from .lab_servers import HttpMultiLab

# 24 dimensions grouped into 6 families x 4 dims
DIMS_24: Tuple[Tuple[str, str, str], ...] = (
    # Computational (0..3)
    ("latency_norm", "computational", "continuous"),
    ("throughput_norm", "computational", "continuous"),
    ("compute_cost_norm", "computational", "continuous"),
    ("memory_norm", "computational", "continuous"),
    # Economic (4..7)
    ("request_price_norm", "economic", "continuous"),
    ("input_price_norm", "economic", "continuous"),
    ("output_price_norm", "economic", "continuous"),
    ("cache_discount_norm", "economic", "continuous"),
    # Semantic (8..11)
    ("domain_code", "semantic", "categorical"),
    ("input_complexity", "semantic", "continuous"),
    ("output_complexity", "semantic", "continuous"),
    ("capability_class", "semantic", "categorical"),
    # Operational (12..15)
    ("availability", "operational", "continuous"),
    ("rate_limit_norm", "operational", "continuous"),
    ("concurrency_norm", "operational", "continuous"),
    ("streaming_support", "operational", "categorical"),
    # Security (16..19)
    ("auth_scheme_code", "security", "categorical"),
    ("authz_strictness", "security", "continuous"),
    ("mutation_risk", "security", "categorical"),
    ("data_sensitivity", "security", "continuous"),
    # Epistemic (20..23)
    ("evidence_strength", "epistemic", "continuous"),
    ("reproducibility", "epistemic", "continuous"),
    ("schema_stability", "epistemic", "continuous"),
    ("verification_coverage", "epistemic", "continuous"),
)

DOMAIN_CODES = {"unknown": 0.0, "ai": 1.0, "bitcoin": 2.0, "weather": 3.0, "lab": 4.0, "catalog": 5.0, "geo": 6.0}
CAP_CODES = {"read_query": 1.0, "create_item": 2.0, "delete_item": 3.0, "inference": 4.0, "quote_value": 5.0, "metadata": 6.0}
AUTH_CODES = {"none": 0.0, "bearer": 1.0, "api_key": 2.0, "oauth2": 3.0}


@dataclass
class EndpointFingerprint24D:
    endpoint_id: str
    provider: str
    mutates_state: bool
    auth_scheme: str
    unit: str
    evidence_level: EvidenceLevel
    values: List[Optional[float]]  # length 24; None marks missing value

    def observed_count(self) -> int:
        return sum(1 for v in self.values if v is not None)


def encode_endpoint_24d(ep: Dict[str, Any], *, latency_ms: Optional[float] = None, unit: str = "generic", cap_class: str = "read_query") -> EndpointFingerprint24D:
    ev_lvl = EvidenceLevel(int(ep.get("evidence_level", 1)))
    ev_w = EVIDENCE_WEIGHTS.get(ev_lvl, 0.2)
    prov = str(ep.get("provider", "")).lower()
    svc = str(ep.get("service", "")).lower()
    path = str(ep.get("path", "")).lower()
    mutates = bool(ep.get("mutates_state", False))

    if "ai" in svc or "models" in path or "chat" in path or "zcc" in prov or "openrouter" in prov:
        dom = DOMAIN_CODES["ai"]
    elif "btc" in prov or "mempool" in prov:
        dom = DOMAIN_CODES["bitcoin"]
    elif "weather" in svc or "noaa" in prov:
        dom = DOMAIN_CODES["weather"]
    elif "usgs" in prov:
        dom = DOMAIN_CODES["geo"]
    elif "lab" in prov:
        dom = DOMAIN_CODES["lab"]
    else:
        dom = DOMAIN_CODES["catalog"]

    if mutates and ep.get("method") == "DELETE":
        c_cls = CAP_CODES["delete_item"]
    elif mutates:
        c_cls = CAP_CODES["create_item"]
    elif "unit" in path or "fee" in path:
        c_cls = CAP_CODES["quote_value"]
    else:
        c_cls = CAP_CODES.get(cap_class, CAP_CODES["read_query"])

    auth_s = "bearer" if ep.get("auth_required") else "none"
    lat_n = min(1.0, max(0.0, (latency_ms or 50.0) / 1000.0)) if latency_ms is not None else None

    vec: List[Optional[float]] = [
        lat_n,                                              # 0 latency_norm
        0.8 if lat_n is not None else None,                 # 1 throughput_norm
        0.1 if not mutates else 0.4,                        # 2 compute_cost_norm
        0.2,                                                # 3 memory_norm
        0.0 if not ep.get("auth_required") else 0.2,        # 4 request_price_norm
        None,                                               # 5 input_price_norm (missing unless priced)
        None,                                               # 6 output_price_norm
        0.0,                                                # 7 cache_discount_norm
        dom,                                                # 8 domain_code (categorical)
        min(1.0, (ep.get("parameter_count", 0) + (3 if ep.get("has_request_body") else 0)) / 10.0),  # 9 input_complexity
        0.5,                                                # 10 output_complexity
        c_cls,                                              # 11 capability_class (categorical)
        1.0 if ev_lvl >= EvidenceLevel.E3_EXECUTED else None,  # 12 availability
        0.5,                                                # 13 rate_limit_norm
        0.6,                                                # 14 concurrency_norm
        1.0 if ep.get("streaming") else 0.0,                # 15 streaming_support (categorical)
        AUTH_CODES[auth_s],                                 # 16 auth_scheme_code (categorical)
        0.8 if ep.get("auth_required") else 0.2,            # 17 authz_strictness
        1.0 if mutates else 0.0,                            # 18 mutation_risk (categorical)
        0.7 if ep.get("auth_required") else 0.1,            # 19 data_sensitivity
        ev_w,                                               # 20 evidence_strength
        1.0 if ev_lvl >= EvidenceLevel.E4_REPRODUCED else 0.3,  # 21 reproducibility
        0.2 if ep.get("deprecated") else 0.9,               # 22 schema_stability
        ev_w,                                               # 23 verification_coverage
    ]
    return EndpointFingerprint24D(
        endpoint_id=str(ep["endpoint_id"]),
        provider=str(ep["provider"]),
        mutates_state=mutates,
        auth_scheme=auth_s,
        unit=unit,
        evidence_level=ev_lvl,
        values=vec,
    )


def compute_masked_similarity(a: EndpointFingerprint24D, b: EndpointFingerprint24D) -> float:
    """Compute S(A, B) respecting continuous vs categorical dimensions and missing-value masks."""
    cont_a: List[float] = []
    cont_b: List[float] = []
    cat_matches = 0
    cat_total = 0

    for idx, (_name, _grp, ftype) in enumerate(DIMS_24):
        va, vb = a.values[idx], b.values[idx]
        if va is None or vb is None:
            continue
        if ftype == "categorical":
            cat_total += 1
            if abs(va - vb) < 1e-9:
                cat_matches += 1
        else:
            cont_a.append(va)
            cont_b.append(vb)

    if not cont_a and cat_total == 0:
        return 0.0

    cos_sim = 0.0
    if cont_a:
        dot = sum(x * y for x, y in zip(cont_a, cont_b))
        na = math.sqrt(sum(x * x for x in cont_a))
        nb = math.sqrt(sum(y * y for y in cont_b))
        cos_sim = (dot / (na * nb)) if (na > 0 and nb > 0) else 0.0

    cat_sim = (cat_matches / cat_total) if cat_total > 0 else cos_sim
    # Weighted blend of continuous geometry + categorical exactness
    if cont_a and cat_total > 0:
        return round(0.65 * cos_sim + 0.35 * cat_sim, 6)
    return round(cos_sim if cont_a else cat_sim, 6)


def evaluate_wormhole(
    a: EndpointFingerprint24D,
    b: EndpointFingerprint24D,
    *,
    differential_agreement: float,
    counterexample: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compute W(A,B) = S(A,B) * D(A,B) * E(A,B) * P(A,B) with strict policy gates."""
    s_score = compute_masked_similarity(a, b)
    d_score = round(max(0.0, min(1.0, differential_agreement)), 6)
    e_score = round(min(EVIDENCE_WEIGHTS[a.evidence_level], EVIDENCE_WEIGHTS[b.evidence_level]), 6)

    policy_reasons: List[str] = []
    p_score = 1.0
    if a.mutates_state != b.mutates_state:
        p_score = 0.0
        policy_reasons.append("INCOMPATIBLE_STATE_MUTATION")
    if a.auth_scheme != b.auth_scheme:
        p_score = min(p_score, 0.5)
        policy_reasons.append("AUTH_SCHEME_DIVERGENCE")
    if a.unit != b.unit and a.unit != "generic" and b.unit != "generic":
        policy_reasons.append("UNIT_NORMALIZATION_REQUIRED")

    w_score = round(s_score * d_score * e_score * p_score, 6)
    verified_sub = w_score >= 0.70 and p_score == 1.0 and d_score >= 0.85

    return {
        "source": a.endpoint_id,
        "target": b.endpoint_id,
        "S_similarity": s_score,
        "D_differential_agreement": d_score,
        "E_evidence_strength": e_score,
        "P_policy_compatibility": p_score,
        "W_composite": w_score,
        "verified_substitute": verified_sub,
        "policy_reasons": policy_reasons,
        "counterexample": counterexample,
    }


def _json_shape_agreement(obj_a: Any, obj_b: Any) -> Tuple[float, Optional[Dict[str, Any]]]:
    if type(obj_a) is not type(obj_b):
        return 0.0, {"reason": "TYPE_MISMATCH", "a": type(obj_a).__name__, "b": type(obj_b).__name__}
    if isinstance(obj_a, dict) and isinstance(obj_b, dict):
        # Check exact numeric mismatch on unit endpoints
        if "unit" in obj_a and "unit" in obj_b and obj_a.get("unit") != obj_b.get("unit"):
            return 0.1, {
                "reason": "UNIT_MISMATCH",
                "a_unit": obj_a.get("unit"),
                "a_amount": obj_a.get("amount"),
                "b_unit": obj_b.get("unit"),
                "b_amount": obj_b.get("amount"),
            }
        keys_a = set(obj_a.keys())
        keys_b = set(obj_b.keys())
        inter = len(keys_a & keys_b)
        union = len(keys_a | keys_b) or 1
        jacc = inter / union
        if jacc < 1.0:
            return round(jacc, 4), {"reason": "KEY_SET_DELTA", "only_a": sorted(keys_a - keys_b), "only_b": sorted(keys_b - keys_a)}
        return 1.0, None
    return (1.0, None) if obj_a == obj_b else (0.5, {"reason": "VALUE_DELTA"})


class SynapsisEngine:
    """Builds the 24D semantic graph and runs real differential wormhole checks."""

    def __init__(self, budget: BudgetGovernor, ledger: EvidenceLedger) -> None:
        self.budget = budget
        self.ledger = ledger

    def run_synapsis(self, endpoint_registry: Dict[str, Any]) -> Dict[str, Any]:
        # Encode top endpoints from registry into 24D + add live loopback differential probes
        nodes: List[EndpointFingerprint24D] = []
        for ep in endpoint_registry.get("endpoints", [])[:120]:
            nodes.append(encode_endpoint_24d(ep))

        wormholes: List[Dict[str, Any]] = []
        differential_cases: List[Dict[str, Any]] = []

        with HttpMultiLab("v1", "lab-primary") as lp, HttpMultiLab("v1", "lab-secondary") as ls, HttpMultiLab("v2", "lab-v2") as lv2:
            pol = AuthorizationPolicy(
                policy_id="synapsis_diff_lab",
                allowed_schemes=("http",),
                allowed_hosts=("127.0.0.1",),
                allowed_methods=("GET", "POST", "DELETE"),
                allow_loopback_http=True,
                allowed_loopback_ports=(lp.port, ls.port, lv2.port),
                allow_side_effects=True,
                allow_redirects=False,
            )
            client = SafeHttpClient(pol, self.budget, self.ledger, timeout=5.0)

            # 1. Valid cross-instance equivalent: primary GET /v1/items vs secondary GET /v1/items
            rp = client.request("GET", f"{lp.base_url}/v1/items?limit=2", phase="capabilities", bypass_rate_limit=True)
            rs = client.request("GET", f"{ls.base_url}/v1/items?limit=2", phase="capabilities", bypass_rate_limit=True)
            rv2 = client.request("GET", f"{lv2.base_url}/v1/items?limit=2", phase="capabilities", bypass_rate_limit=True)

            # 2. Unit mismatch pair: /v1/units/usd vs /v1/units/cents
            rusd = client.request("GET", f"{lp.base_url}/v1/units/usd", phase="capabilities", bypass_rate_limit=True)
            rcnt = client.request("GET", f"{lp.base_url}/v1/units/cents", phase="capabilities", bypass_rate_limit=True)

            # 3. Mutating endpoint: DELETE /v1/items (never valid substitute for GET /v1/items!)
            rdel = client.request("DELETE", f"{ls.base_url}/v1/items", phase="capabilities", bypass_rate_limit=True)

            fp_p_get = encode_endpoint_24d({
                "endpoint_id": "lab_primary:items:v1:GET:/v1/items",
                "provider": "lab_primary", "service": "items", "method": "GET", "path": "/v1/items",
                "mutates_state": False, "auth_required": False, "evidence_level": int(EvidenceLevel.E4_REPRODUCED),
            }, latency_ms=rp.get("elapsed_ms"), unit="USD")
            fp_s_get = encode_endpoint_24d({
                "endpoint_id": "lab_secondary:items:v1:GET:/v1/items",
                "provider": "lab_secondary", "service": "items", "method": "GET", "path": "/v1/items",
                "mutates_state": False, "auth_required": False, "evidence_level": int(EvidenceLevel.E4_REPRODUCED),
            }, latency_ms=rs.get("elapsed_ms"), unit="USD")
            fp_v2_get = encode_endpoint_24d({
                "endpoint_id": "lab_v2:items:v2:GET:/v1/items",
                "provider": "lab_v2", "service": "items", "method": "GET", "path": "/v1/items",
                "mutates_state": False, "auth_required": False, "deprecated": True, "evidence_level": int(EvidenceLevel.E3_EXECUTED),
            }, latency_ms=rv2.get("elapsed_ms"), unit="USD")
            fp_s_del = encode_endpoint_24d({
                "endpoint_id": "lab_secondary:items:v1:DELETE:/v1/items",
                "provider": "lab_secondary", "service": "items", "method": "DELETE", "path": "/v1/items",
                "mutates_state": True, "auth_required": False, "evidence_level": int(EvidenceLevel.E3_EXECUTED),
            }, latency_ms=rdel.get("elapsed_ms"), unit="USD")
            fp_usd = encode_endpoint_24d({
                "endpoint_id": "lab_primary:quote:v1:GET:/v1/units/usd",
                "provider": "lab_primary", "service": "quote", "method": "GET", "path": "/v1/units/usd",
                "mutates_state": False, "auth_required": False, "evidence_level": int(EvidenceLevel.E3_EXECUTED),
            }, latency_ms=rusd.get("elapsed_ms"), unit="USD", cap_class="quote_value")
            fp_cents = encode_endpoint_24d({
                "endpoint_id": "lab_primary:quote:v1:GET:/v1/units/cents",
                "provider": "lab_primary", "service": "quote", "method": "GET", "path": "/v1/units/cents",
                "mutates_state": False, "auth_required": False, "evidence_level": int(EvidenceLevel.E3_EXECUTED),
            }, latency_ms=rcnt.get("elapsed_ms"), unit="CENTS", cap_class="quote_value")

            nodes.extend([fp_p_get, fp_s_get, fp_v2_get, fp_s_del, fp_usd, fp_cents])

            # Diff 1: Primary vs Secondary items (identical items payload structure & values)
            p_items = (rp.get("parsed_json") or {}).get("items")
            s_items = (rs.get("parsed_json") or {}).get("items")
            d1 = 1.0 if p_items == s_items and p_items is not None else 0.0
            w1 = evaluate_wormhole(fp_p_get, fp_s_get, differential_agreement=d1)
            wormholes.append(w1)
            differential_cases.append({"case": "primary_vs_secondary_items_get", **w1})

            # Diff 2: Primary v1 vs v2 schema-drifted items (name->title, price_usd->amount_usd)
            v2_items = (rv2.get("parsed_json") or {}).get("items") or []
            d2, ce2 = _json_shape_agreement((p_items or [{}])[0], (v2_items or [{}])[0])
            w2 = evaluate_wormhole(fp_p_get, fp_v2_get, differential_agreement=d2, counterexample=ce2)
            wormholes.append(w2)
            differential_cases.append({"case": "v1_vs_v2_schema_drift", **w2})

            # Diff 3: False wormhole — GET vs DELETE (must be rejected by P=0 even if S is high)
            w3 = evaluate_wormhole(
                fp_p_get, fp_s_del, differential_agreement=0.0,
                counterexample={"reason": "READ_ONLY_VS_DESTRUCTIVE_MUTATION", "a_method": "GET", "b_method": "DELETE"},
            )
            wormholes.append(w3)
            differential_cases.append({"case": "false_wormhole_get_vs_delete", **w3})

            # Diff 4: Unit mismatch — USD vs CENTS (1.25 vs 125)
            d4, ce4 = _json_shape_agreement(rusd.get("parsed_json"), rcnt.get("parsed_json"))
            w4 = evaluate_wormhole(fp_usd, fp_cents, differential_agreement=d4, counterexample=ce4)
            wormholes.append(w4)
            differential_cases.append({"case": "unit_mismatch_usd_vs_cents", **w4})

        # Also evaluate structural candidates across catalog endpoints (never auto-substituted since D=0 untested)
        catalog_candidates = 0
        for i in range(min(20, len(nodes))):
            for j in range(i + 1, min(20, len(nodes))):
                na, nb = nodes[i], nodes[j]
                if na.provider == nb.provider:
                    continue
                s_val = compute_masked_similarity(na, nb)
                if s_val > 0.85:
                    catalog_candidates += 1
                    wormholes.append(evaluate_wormhole(
                        na, nb, differential_agreement=0.0,
                        counterexample={"reason": "UNTESTED_CROSS_PROVIDER_CANDIDATE_NOT_VERIFIED"},
                    ))

        self.ledger.append("SYNAPSIS_WORMHOLE_ANALYSIS", {
            "nodes_24d": len(nodes),
            "total_pairs_evaluated": len(wormholes),
            "verified_substitutes": sum(1 for w in wormholes if w["verified_substitute"]),
            "rejected_counterexamples": sum(1 for w in wormholes if not w["verified_substitute"]),
        })

        semantic_graph = {
            "schema": "zkaedi.pantographia.semantic_graph.v4",
            "generated_at": utc_now_iso(),
            "dimensions": 24,
            "dimension_spec": [{"index": i, "name": n, "group": g, "type": t} for i, (n, g, t) in enumerate(DIMS_24)],
            "node_count": len(nodes),
            "nodes": [
                {
                    "endpoint_id": nd.endpoint_id,
                    "provider": nd.provider,
                    "mutates_state": nd.mutates_state,
                    "evidence_level": int(nd.evidence_level),
                    "observed_dims": nd.observed_count(),
                    "vector_24d": nd.values,
                }
                for nd in nodes
            ],
            "edges": wormholes,
        }
        wormhole_report = {
            "schema": "zkaedi.pantographia.wormhole_report.v4",
            "generated_at": utc_now_iso(),
            "formula": "W(A,B) = S(A,B) * D(A,B) * E(A,B) * P(A,B)",
            "total_evaluated": len(wormholes),
            "verified_substitutes": [w for w in wormholes if w["verified_substitute"]],
            "rejected_with_counterexamples": [w for w in wormholes if not w["verified_substitute"]],
            "untested_catalog_candidates": catalog_candidates,
        }
        return {
            "semantic_graph": semantic_graph,
            "wormhole_report": wormhole_report,
            "synapsis_differential_cases": differential_cases,
        }
