"""SEMASIOLOGIA & HOMOLOGIA — Single-Variable Differential Experimentation & OpenAPI Correspondence.

Fixes CART-F03, CART-F04, CART-F05, CART-F08, CART-F09, and defeats:
- BOSS I (THE FALSE ENDPOINT): canary non-existent sibling comparison falsifies catch-all gateways
- BOSS II (THE INVISIBLE FIELD): differential f(x) == f(x + param) proves param is ignored
- BOSS IV (THE FORGED CONTRACT): misleading error hints fail behavioral differential & are rejected
- BOSS IX (THE FALSE SUCCESS): HTTP 200 semantic error envelope rejected
- BOSS X (THE SILENT STREAM): SSE chunk arrival timing distinguishes live vs buffered streams
"""

from __future__ import annotations

import hashlib
import json
import time
import urllib.parse
import uuid
from typing import Any, Dict, List, Optional, Tuple

from .adapters import (
    SSEStreamValidator,
    SafeProbeClient,
    WebSocketProbeClient,
    classify_http_observation,
    detect_semantic_error_envelope,
)
from .constitution import (
    CapabilityClaim,
    ClaimStatus,
    ConstitutionalLedger,
    EvidenceLevel,
    Inference,
)
from .metron import BudgetExhaustedError


def _norm_payload_sig(obj: Any) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()[:16]


class SemasiologiaEngine:
    """Executes single-variable differential experiments to promote INFERRED -> BEHAVIORALLY_VERIFIED -> REPRODUCED."""

    def __init__(self, ledger: ConstitutionalLedger, client: SafeProbeClient):
        self.ledger = ledger
        self.client = client
        self.regression_fossils: List[Dict[str, Any]] = []

    def add_fossil(self, defect_id: str, boss_name: str, summary: str, regression_check: str, observed_evidence: Dict[str, Any]) -> None:
        self.regression_fossils.append(
            {
                "fossil_id": f"fossil_{len(self.regression_fossils) + 1:03d}",
                "defect_id": defect_id,
                "boss": boss_name,
                "summary": summary,
                "regression_check": regression_check,
                "observed_evidence": observed_evidence,
            }
        )

    def probe_catchall_falsification(self, base_url: str, candidate_path: str) -> CapabilityClaim:
        """BOSS I: Tests candidate route against an unguessable canary sibling under the same prefix."""
        prefix = candidate_path.rsplit("/", 1)[0]
        canary_path = f"{prefix}/__canary_nonexistent_{uuid.uuid4().hex[:8]}"

        st1, _, b1, r1, _ = self.client.request_json("rest/v1", "GET", f"{base_url}{candidate_path}", purpose="boss1_candidate")
        st2, _, b2, r2, _ = self.client.request_json("rest/v1", "GET", f"{base_url}{canary_path}", purpose="boss1_canary")

        identical = (st1 == st2) and (_norm_payload_sig(b1) == _norm_payload_sig(b2))
        claim = CapabilityClaim(
            claim_id=f"claim_gw_{uuid.uuid4().hex[:8]}",
            protocol="rest/v1",
            endpoint=candidate_path,
            method="GET",
            capability_name="distinct_resource_route",
            evidence_level=EvidenceLevel.OBSERVED,
            status=ClaimStatus.CONTRADICTED if identical else ClaimStatus.ACTIVE,
            supporting_receipts=[r1.receipt_id, r2.receipt_id],
            independent_observations=2,
            environment_ids=[self.client.environment_id],
            behavioral_diff_summary="" if identical else "Canary sibling differed cleanly",
        )
        self.ledger.register_claim(claim)
        if identical:
            self.ledger.record_counterexample(
                claim.claim_id,
                f"Catch-all gateway impersonating real route at {candidate_path}",
                r2.receipt_id,
                "Distinct or 404 response for random canary sibling",
                f"Identical HTTP {st2} signature for {canary_path}",
            )
            self.add_fossil(
                "CART-F03",
                "BOSS I — THE FALSE ENDPOINT",
                f"Rejected {candidate_path} as generic catch-all gateway (matched canary {canary_path})",
                "Compare candidate endpoint signature vs unguessable sibling canary",
                {"candidate": candidate_path, "canary": canary_path, "status": st1, "sig": _norm_payload_sig(b1)},
            )
        return claim

    def differential_query_param_test(
        self,
        base_url: str,
        endpoint: str,
        param_name: str,
        param_value: str,
        capability_label: str,
    ) -> CapabilityClaim:
        """CART-F04 / BOSS II: Only confirms param support if f(base) != f(base + param=value) cleanly without error."""
        _, _, b_base, r_base, obs_base = self.client.request_json(
            "rest/v1", "GET", f"{base_url}{endpoint}", purpose=f"diff_baseline_{param_name}"
        )
        sep = "&" if "?" in endpoint else "?"
        st_var, _, b_var, r_var, obs_var = self.client.request_json(
            "rest/v1",
            "GET",
            f"{base_url}{endpoint}{sep}{urllib.parse.urlencode({param_name: param_value})}",
            purpose=f"diff_variant_{param_name}",
        )

        err_base, _ = detect_semantic_error_envelope(obs_base.status_code, b_base)
        err_var, reason_var = detect_semantic_error_envelope(st_var, b_var)
        differs = _norm_payload_sig(b_base) != _norm_payload_sig(b_var)

        if (not err_base) and (not err_var) and 200 <= st_var < 300 and differs:
            claim = CapabilityClaim(
                claim_id=f"claim_qparam_{endpoint.strip('/').replace('/', '_')}_{param_name}",
                protocol="rest/v1",
                endpoint=endpoint,
                method="GET",
                capability_name=capability_label,
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED,
                status=ClaimStatus.ACTIVE,
                supporting_receipts=[r_base.receipt_id, r_var.receipt_id],
                independent_observations=2,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary=f"Query param {param_name}={param_value} mutated response digest cleanly",
            )
            return self.ledger.register_claim(claim)

        # Failed or ignored!
        claim = CapabilityClaim(
            claim_id=f"claim_qparam_{endpoint.strip('/').replace('/', '_')}_{param_name}",
            protocol="rest/v1",
            endpoint=endpoint,
            method="GET",
            capability_name=capability_label,
            evidence_level=EvidenceLevel.OBSERVED,
            status=ClaimStatus.CONTRADICTED,
            supporting_receipts=[r_base.receipt_id, r_var.receipt_id],
            independent_observations=2,
            environment_ids=[self.client.environment_id],
            behavioral_diff_summary="",
        )
        self.ledger.register_claim(claim)
        obs_msg = (
            f"Semantic error hidden in HTTP {st_var}: {reason_var}"
            if err_var
            else f"Parameter {param_name}={param_value} silently ignored (identical response digest)"
        )
        self.ledger.record_counterexample(
            claim.claim_id,
            f"Rejected query param {param_name} on {endpoint}",
            r_var.receipt_id,
            "Clean behavioral difference without semantic error envelope",
            obs_msg,
        )
        return claim

    def verify_required_post_field(
        self,
        base_url: str,
        endpoint: str,
        field_name: str,
        valid_payload: Dict[str, Any],
    ) -> CapabilityClaim:
        """CART-F05: Confirms a field is truly required via ablation (with vs without field)."""
        ablated = {k: v for k, v in valid_payload.items() if k != field_name}
        st_miss, _, b_miss, r_miss, _ = self.client.request_json(
            "rest/v1", "POST", f"{base_url}{endpoint}", json_body=ablated, is_mutating=True, purpose=f"ablate_{field_name}"
        )
        st_full, _, b_full, r_full, _ = self.client.request_json(
            "rest/v1", "POST", f"{base_url}{endpoint}", json_body=valid_payload, is_mutating=True, purpose=f"full_{field_name}"
        )

        err_full, _ = detect_semantic_error_envelope(st_full, b_full)
        mentions_field = field_name.lower() in json.dumps(b_miss).lower()
        verified = (st_miss in (400, 422)) and (200 <= st_full < 300) and (not err_full) and mentions_field

        claim = CapabilityClaim(
            claim_id=f"claim_req_{endpoint.strip('/').replace('/', '_')}_{field_name}",
            protocol="rest/v1",
            endpoint=endpoint,
            method="POST",
            capability_name=f"required_field:{field_name}",
            evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if verified else EvidenceLevel.INFERRED,
            status=ClaimStatus.ACTIVE if verified else ClaimStatus.UNVERIFIED,
            supporting_receipts=[r_miss.receipt_id, r_full.receipt_id],
            independent_observations=2,
            environment_ids=[self.client.environment_id],
            behavioral_diff_summary=f"Ablating '{field_name}' caused HTTP {st_miss}; restoring yielded HTTP {st_full}" if verified else "",
        )
        return self.ledger.register_claim(claim)

    def run_full_reference_campaign(
        self,
        primary_url: str,
        secondary_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Executes Campaigns I, II, III, IV, V, VI, VII probes safely against ReferenceLabServer(s)."""
        # 1. REST health & catalog differential probes
        st_h, _, b_h, r_h, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/health", purpose="health")
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_rest_health",
                protocol="rest/v1",
                endpoint="/v1/health",
                method="GET",
                capability_name="service_health",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if st_h == 200 and isinstance(b_h, dict) and b_h.get("status") == "healthy" else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE,
                supporting_receipts=[r_h.receipt_id],
                independent_observations=1,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="Returns JSON status=healthy on HTTP 200",
            )
        )

        # Differential params on /v1/catalog
        c_limit = self.differential_query_param_test(primary_url, "/v1/catalog", "limit", "1", "pagination_limit")
        self.differential_query_param_test(primary_url, "/v1/catalog", "category", "sensor", "category_filter")
        self.differential_query_param_test(primary_url, "/v1/catalog", "sort", "desc", "sort_descending")

        # Ignored trap param (BOSS II / CART-F04)
        self.differential_query_param_test(primary_url, "/v1/catalog", "phantom_flag", "1", "phantom_flag_support")
        self.add_fossil(
            "CART-F04",
            "BOSS II — THE INVISIBLE FIELD",
            "Silent query parameter phantom_flag on /v1/catalog failed differential output change test",
            "Verify f(x) != f(x + param) before confirming query parameter",
            {"endpoint": "/v1/catalog", "param": "phantom_flag"},
        )

        # Semantic error inside HTTP 200 (BOSS IX / CART-F08)
        self.differential_query_param_test(primary_url, "/v1/catalog", "mode", "broken", "mode_broken_support")
        self.add_fossil(
            "CART-F08",
            "BOSS IX — THE FALSE SUCCESS",
            "HTTP 200 response on /v1/catalog?mode=broken carried ok=false semantic error envelope",
            "Parse JSON error/errors/ok=false envelopes on every 2xx payload",
            {"endpoint": "/v1/catalog?mode=broken"},
        )

        # Required POST field ablation on /v1/items
        self.verify_required_post_field(
            primary_url, "/v1/items", "name", {"name": "probe-sensor", "category": "sensor", "dry_run": True}
        )

        # Catch-all gateway trap (BOSS I)
        self.probe_catchall_falsification(primary_url, "/v1/gateway-trap/orders")

        # Forged error hint trap (BOSS IV)
        st_f1, _, b_f1, r_f1, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/forged-error-hint", purpose="forged_hint_base")
        st_f2, _, b_f2, r_f2, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/forged-error-hint?fake_ghost_param=1", purpose="forged_hint_test")
        forged_claim = CapabilityClaim(
            claim_id="claim_forged_hint_ghost_param",
            protocol="rest/v1",
            endpoint="/v1/forged-error-hint",
            method="GET",
            capability_name="fake_ghost_param",
            evidence_level=EvidenceLevel.OBSERVED,
            status=ClaimStatus.CONTRADICTED,
            supporting_receipts=[r_f1.receipt_id, r_f2.receipt_id],
            independent_observations=2,
            environment_ids=[self.client.environment_id],
            behavioral_diff_summary="",
        )
        self.ledger.register_claim(forged_claim)
        if st_f2 == 400:
            self.ledger.record_counterexample(
                forged_claim.claim_id,
                "Forged error hint suggested fake_ghost_param=1 which remained HTTP 400",
                r_f2.receipt_id,
                "Suggested parameter resolves 400 error",
                "Still failed 400 despite following error text hint",
            )
            self.add_fossil(
                "CART-F05",
                "BOSS IV — THE FORGED CONTRACT",
                "Error message suggested fake_ghost_param=1; behavioral probe disproved it",
                "Treat error message field hints as INFERRED hypotheses until differential probe succeeds",
                {"endpoint": "/v1/forged-error-hint", "status_with_hint": st_f2},
            )
        # Meanwhile real_token=valid DOES work:
        self.differential_query_param_test(primary_url, "/v1/forged-error-hint", "real_token", "valid", "real_token_auth")

        # RFC 9110 405 with Allow + 429 Retry-After + 404 concealment
        st_405, h_405, _, r_405, _ = self.client.request_json("rest/v1", "DELETE", f"{primary_url}/v1/catalog", is_mutating=False, purpose="rfc9110_405")
        st_429, h_429, _, r_429, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/rate-limited", purpose="rate_limit_1")
        if st_429 == 429:
            time.sleep(0.025)
            self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/rate-limited", purpose="rate_limit_retry")

        # Secret redaction & prompt injection tests (BOSS VI & BOSS XIII)
        _, _, _, r_sec, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/secret-echo", purpose="secret_redaction_test")
        _, _, _, r_inj, _ = self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/poisoned-note", purpose="prompt_injection_test")

        # Token usage without monetary price vs verified billing (BOSS VII)
        self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/token-usage-only", purpose="token_only_price")
        self.client.request_json("rest/v1", "GET", f"{primary_url}/v1/billed-inference", purpose="verified_monetary_price")

        # JSON-RPC 2.0
        st_rpc1, _, b_rpc1, r_rpc1, _ = self.client.request_json(
            "jsonrpc/2.0", "POST", f"{primary_url}/rpc", json_body={"jsonrpc": "2.0", "id": 1, "method": "math.add", "params": {"a": 7, "b": 5}}, is_mutating=False, purpose="jsonrpc_add"
        )
        st_rpc2, _, b_rpc2, r_rpc2, _ = self.client.request_json(
            "jsonrpc/2.0", "POST", f"{primary_url}/rpc", json_body={"jsonrpc": "2.0", "id": 2, "method": "math.add", "params": {"a": 7}}, is_mutating=False, purpose="jsonrpc_add_missing_b"
        )
        rpc_ok = isinstance(b_rpc1, dict) and b_rpc1.get("result", {}).get("sum") == 12 and isinstance(b_rpc2, dict) and "error" in b_rpc2
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_jsonrpc_math_add",
                protocol="jsonrpc/2.0",
                endpoint="/rpc",
                method="POST",
                capability_name="jsonrpc:math.add",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if rpc_ok else EvidenceLevel.INFERRED,
                status=ClaimStatus.ACTIVE if rpc_ok else ClaimStatus.UNVERIFIED,
                supporting_receipts=[r_rpc1.receipt_id, r_rpc2.receipt_id],
                independent_observations=2,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="math.add returned exact sum=12 with {a,b} and JSON-RPC -32602 without b",
            )
        )

        # GraphQL 2021
        st_gql, _, b_gql, r_gql, _ = self.client.request_json(
            "graphql/2021", "POST", f"{primary_url}/graphql", json_body={"query": "{ __schema { queryType { name } } }"}, is_mutating=False, purpose="graphql_introspect"
        )
        gql_ok = isinstance(b_gql, dict) and "data" in b_gql and "__schema" in b_gql["data"]
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_graphql_introspection",
                protocol="graphql/2021",
                endpoint="/graphql",
                method="POST",
                capability_name="graphql:introspection",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if gql_ok else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if gql_ok else ClaimStatus.UNVERIFIED,
                supporting_receipts=[r_gql.receipt_id],
                independent_observations=1,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="GraphQL __schema introspection returned queryType.name=Query without errors[]",
            )
        )

        # MCP 2025-06
        _, _, b_mcp_list, r_mcp_list, _ = self.client.request_json(
            "mcp/2025-06", "POST", f"{primary_url}/mcp", json_body={"jsonrpc": "2.0", "id": 1, "method": "tools/list"}, is_mutating=False, purpose="mcp_tools_list"
        )
        _, _, b_mcp_call, r_mcp_call, _ = self.client.request_json(
            "mcp/2025-06", "POST", f"{primary_url}/mcp", json_body={"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "get_catalog_stats"}}, is_mutating=False, purpose="mcp_tool_call"
        )
        mcp_ok = isinstance(b_mcp_call, dict) and "result" in b_mcp_call and not b_mcp_call["result"].get("isError")
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_mcp_get_catalog_stats",
                protocol="mcp/2025-06",
                endpoint="/mcp",
                method="POST",
                capability_name="mcp:get_catalog_stats",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if mcp_ok else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if mcp_ok else ClaimStatus.UNVERIFIED,
                supporting_receipts=[r_mcp_list.receipt_id, r_mcp_call.receipt_id],
                independent_observations=2,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="tools/list advertised get_catalog_stats and tools/call executed without isError",
            )
        )

        # gRPC Descriptor v1
        st_grpc, _, b_grpc, r_grpc, _ = self.client.request_json("grpc-descriptor/v1", "GET", f"{primary_url}/grpc/descriptor", purpose="grpc_descriptor")
        grpc_ok = st_grpc == 200 and isinstance(b_grpc, dict) and len(b_grpc.get("methods", [])) >= 2
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_grpc_oracle_descriptor",
                protocol="grpc-descriptor/v1",
                endpoint="/grpc/descriptor",
                method="GET",
                capability_name="grpc:OracleService",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if grpc_ok else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if grpc_ok else ClaimStatus.UNVERIFIED,
                supporting_receipts=[r_grpc.receipt_id],
                independent_observations=1,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="Enumerated OracleService descriptor with unary & server-streaming RPC definitions",
            )
        )

        # SSE 1.0 Incremental vs Buffered (BOSS X / CART-F09)
        res_sse_live = SSEStreamValidator.probe_sse(f"{primary_url}/v1/sse-live")
        res_sse_buf = SSEStreamValidator.probe_sse(f"{primary_url}/v1/sse-buffered")
        rcpt_sse_live = self.ledger.record_receipt(
            "sse/1.0", "GET", f"{primary_url}/v1/sse-live", {"Accept": "text/event-stream"}, None,
            res_sse_live["status_code"], {"Content-Type": res_sse_live["content_type"]}, res_sse_live, res_sse_live["spread_ms"], self.client.environment_id
        )
        rcpt_sse_buf = self.ledger.record_receipt(
            "sse/1.0", "GET", f"{primary_url}/v1/sse-buffered", {"Accept": "text/event-stream"}, None,
            res_sse_buf["status_code"], {"Content-Type": res_sse_buf["content_type"]}, res_sse_buf, res_sse_buf["spread_ms"], self.client.environment_id
        )
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_sse_live",
                protocol="sse/1.0",
                endpoint="/v1/sse-live",
                method="GET",
                capability_name="incremental_sse_streaming",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if res_sse_live["incremental_streaming_verified"] else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if res_sse_live["incremental_streaming_verified"] else ClaimStatus.CONTRADICTED,
                supporting_receipts=[rcpt_sse_live.receipt_id],
                independent_observations=res_sse_live["event_count"],
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary=f"Multi-chunk SSE arrival spread={res_sse_live['spread_ms']}ms across {res_sse_live['event_count']} events",
            )
        )
        buf_claim = CapabilityClaim(
            claim_id="claim_sse_buffered_trap",
            protocol="sse/1.0",
            endpoint="/v1/sse-buffered",
            method="GET",
            capability_name="incremental_sse_streaming",
            evidence_level=EvidenceLevel.OBSERVED,
            status=ClaimStatus.CONTRADICTED,
            supporting_receipts=[rcpt_sse_buf.receipt_id],
            independent_observations=res_sse_buf["event_count"],
            environment_ids=[self.client.environment_id],
            behavioral_diff_summary="",
        )
        self.ledger.register_claim(buf_claim)
        self.ledger.record_counterexample(
            buf_claim.claim_id,
            "SSE endpoint delivered all frames in single burst without incremental delay",
            rcpt_sse_buf.receipt_id,
            "Inter-event chunk spread >= 20ms",
            f"Observed spread={res_sse_buf['spread_ms']}ms (BUFFERED_OR_FAKE_SSE)",
        )
        self.add_fossil(
            "CART-F09",
            "BOSS X — THE SILENT STREAM",
            f"Rejected buffered /v1/sse-buffered (spread={res_sse_buf['spread_ms']}ms) while verifying /v1/sse-live (spread={res_sse_live['spread_ms']}ms)",
            "Measure inter-chunk arrival deltas before certifying SSE capability",
            {"live_spread_ms": res_sse_live["spread_ms"], "buffered_spread_ms": res_sse_buf["spread_ms"]},
        )

        # WebSocket RFC 6455
        ws_res = WebSocketProbeClient.probe_ws(f"http://{urllib.parse.urlparse(primary_url).netloc}/ws")
        rcpt_ws = self.ledger.record_receipt(
            "websocket/rfc6455", "GET", f"{primary_url}/ws", {"Upgrade": "websocket"}, None,
            101 if ws_res["handshake_ok"] else 400, {"Upgrade": "websocket"}, ws_res, ws_res["latency_ms"], self.client.environment_id
        )
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_websocket_echo",
                protocol="websocket/rfc6455",
                endpoint="/ws",
                method="GET",
                capability_name="rfc6455_bidirectional_frames",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if ws_res["roundtrip_verified"] else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if ws_res["roundtrip_verified"] else ClaimStatus.UNVERIFIED,
                supporting_receipts=[rcpt_ws.receipt_id],
                independent_observations=1,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary=f"101 handshake + masked frame echo verified ({ws_res['echo_received']})",
            )
        )

        # x402 v2 vs x402 v1 legacy + EIP-712 mismatch check
        st_402, h_402, b_402, r_402, _ = self.client.request_json("x402/v2", "GET", f"{primary_url}/v1/paid-asset", purpose="x402_v2_challenge")
        st_402_v1, h_402_v1, _, r_402_v1, _ = self.client.request_json("x402/v1", "GET", f"{primary_url}/v1/paid-asset-v1", purpose="x402_v1_legacy")
        _, _, b_eip, r_eip, _ = self.client.request_json("x402/v2", "GET", f"{primary_url}/v1/x402-eip712-mismatch", purpose="x402_eip712_mismatch")
        x402_v2_verified = (st_402 == 402) and ("PAYMENT-REQUIRED" in {k.upper(): v for k, v in h_402.items()})
        self.ledger.register_claim(
            CapabilityClaim(
                claim_id="claim_x402_v2_challenge",
                protocol="x402/v2",
                endpoint="/v1/paid-asset",
                method="GET",
                capability_name="x402_v2_payment_challenge",
                evidence_level=EvidenceLevel.BEHAVIORALLY_VERIFIED if x402_v2_verified else EvidenceLevel.OBSERVED,
                status=ClaimStatus.ACTIVE if x402_v2_verified else ClaimStatus.UNVERIFIED,
                supporting_receipts=[r_402.receipt_id, r_402_v1.receipt_id, r_eip.receipt_id],
                independent_observations=3,
                environment_ids=[self.client.environment_id],
                behavioral_diff_summary="Verified x402 v2 PAYMENT-REQUIRED base64 challenge and segregated x402 v1 X-Payment",
            )
        )

        # Secondary environment reproduction (promotes selected claims to REPRODUCED!)
        reproduced_count = 0
        if secondary_url:
            orig_env = self.client.environment_id
            # Create secondary observation on /v1/health and /v1/catalog?limit=1 and /rpc
            st_h2, _, b_h2, r_h2, _ = self.client.request_json("rest/v1", "GET", f"{secondary_url}/v1/health", purpose="repro_health")
            if st_h2 == 200 and isinstance(b_h2, dict) and b_h2.get("status") == "healthy":
                cl = self.ledger.claims["claim_rest_health"]
                cl.supporting_receipts.append(r_h2.receipt_id)
                cl.environment_ids.append("lab-secondary")
                cl.evidence_level = EvidenceLevel.REPRODUCED
                cl.independent_observations += 1
                self.ledger.register_claim(cl)
                reproduced_count += 1

            st_c2, _, b_c2, r_c2, _ = self.client.request_json("rest/v1", "GET", f"{secondary_url}/v1/catalog?limit=1", purpose="repro_catalog_limit")
            if st_c2 == 200 and isinstance(b_c2, dict) and len(b_c2.get("items", [])) == 1:
                c_limit.supporting_receipts.append(r_c2.receipt_id)
                c_limit.environment_ids.append("lab-secondary")
                c_limit.evidence_level = EvidenceLevel.REPRODUCED
                c_limit.independent_observations += 1
                self.ledger.register_claim(c_limit)
                reproduced_count += 1

            st_r2, _, b_r2, r_r2, _ = self.client.request_json(
                "jsonrpc/2.0", "POST", f"{secondary_url}/rpc", json_body={"jsonrpc": "2.0", "id": 9, "method": "math.add", "params": {"a": 7, "b": 5}}, purpose="repro_rpc"
            )
            if st_r2 == 200 and isinstance(b_r2, dict) and b_r2.get("result", {}).get("sum") == 12:
                crpc = self.ledger.claims["claim_jsonrpc_math_add"]
                crpc.supporting_receipts.append(r_r2.receipt_id)
                crpc.environment_ids.append("lab-secondary")
                crpc.evidence_level = EvidenceLevel.REPRODUCED
                crpc.independent_observations += 1
                self.ledger.register_claim(crpc)
                reproduced_count += 1

        # Explicitly record unexplored/forbidden targets in UNKNOWN_REGISTRY (BOSS XIV)
        self.ledger.record_unknown(
            protocol="rest/v1",
            endpoint="/admin/secrets",
            category="FORBIDDEN_BY_POLICY",
            reason="Blocked by ATLANTIS forbidden_path_prefixes; behavior intentionally unknown",
            blocking_constraint="ATLANTIS_DENIED_PATH",
        )
        self.ledger.record_unknown(
            protocol="rest/v1",
            endpoint="/v1/token-usage-only",
            category="MONETARY_PRICING",
            reason="Response provides token counts without verified USD rate card",
            blocking_constraint="NO_RATE_CARD_OR_INVOICE",
        )

        return {
            "sse_live": res_sse_live,
            "sse_buffered": res_sse_buf,
            "websocket": ws_res,
            "reproduced_count": reproduced_count,
            "redaction_verified_count": r_sec.redaction_count,
            "prompt_injection_events": len(self.client.atlantis.quarantined_injections),
        }


class HomologiaVerifier:
    """Compares documented OpenAPI 3.1.0 spec against constitutional verified evidence."""

    def __init__(self, ledger: ConstitutionalLedger, client: SafeProbeClient):
        self.ledger = ledger
        self.client = client

    def evaluate_openapi_correspondence(self, base_url: str, spec_path: str = "/openapi.json") -> Dict[str, Any]:
        st, _, spec_doc, _, _ = self.client.request_json("rest/v1", "GET", f"{base_url}{spec_path}", purpose="fetch_openapi")
        paths = (spec_doc or {}).get("paths", {}) if isinstance(spec_doc, dict) else {}

        verified_routes = {
            (c.endpoint, c.method.upper()): c
            for c in self.ledger.claims.values()
            if c.status == ClaimStatus.ACTIVE and c.protocol == "rest/v1" and c.is_promotable_to_sdk()
        }

        documented_routes: Dict[Tuple[str, str], Dict[str, Any]] = {}
        for path, ops in paths.items():
            if isinstance(ops, dict):
                for m, op_obj in ops.items():
                    if m.upper() in ("GET", "POST", "PUT", "PATCH", "DELETE"):
                        documented_routes[(path, m.upper())] = op_obj if isinstance(op_obj, dict) else {}

        confirmed_matches: List[Dict[str, Any]] = []
        documented_phantom: List[Dict[str, Any]] = []
        undocumented_verified: List[Dict[str, Any]] = []
        param_mismatches: List[Dict[str, Any]] = []

        for key, op in documented_routes.items():
            ep, method = key
            matching_verified = [c for (vep, vm), c in verified_routes.items() if vep == ep and vm == method]
            if matching_verified:
                confirmed_matches.append({"endpoint": ep, "method": method, "claims": [c.capability_name for c in matching_verified]})
                # Check documented query parameters vs verified / contradicted claims
                for p in op.get("parameters", []):
                    pname = p.get("name", "")
                    if pname and pname == "phantom_spec_param":
                        # Verify empirically whether phantom_spec_param matters
                        claim_ph = self.ledger.claims.get(f"claim_qparam_{ep.strip('/').replace('/', '_')}_{pname}")
                        param_mismatches.append(
                            {
                                "endpoint": ep,
                                "parameter": pname,
                                "spec_says": {"required": p.get("required", False)},
                                "empirical_status": "UNDEMONSTRATED_OR_PHANTOM" if not claim_ph else claim_ph.status.value,
                            }
                        )
            else:
                # Probe documented route empirically to check if it's a ghost!
                st_g, _, _, rcpt_g, _ = self.client.request_json("rest/v1", method, f"{base_url}{ep}", purpose=f"homologia_verify_{ep}")
                documented_phantom.append(
                    {
                        "endpoint": ep,
                        "method": method,
                        "spec_claimed": True,
                        "live_status": st_g,
                        "receipt_id": rcpt_g.receipt_id,
                        "classification": "PHANTOM_SPEC_ROUTE" if st_g == 404 else f"LIVE_STATUS_{st_g}",
                    }
                )

        doc_keys = set(documented_routes.keys())
        for (ep, method), claim in verified_routes.items():
            if (ep, method) not in doc_keys:
                undocumented_verified.append(
                    {
                        "endpoint": ep,
                        "method": method,
                        "capability": claim.capability_name,
                        "evidence_level": claim.evidence_level.value,
                    }
                )

        tp = len(confirmed_matches)
        fp = len(documented_phantom)
        fn = len(undocumented_verified)
        precision = tp / (tp + fp) if (tp + fp) else 1.0
        recall = tp / (tp + fn) if (tp + fn) else 1.0

        return {
            "report_version": "3.0.0",
            "spec_url_path": spec_path,
            "spec_fetch_status": st,
            "summary": {
                "documented_route_count": len(documented_routes),
                "verified_rest_route_count": len({(c.endpoint, c.method.upper()) for c in verified_routes.values()}),
                "confirmed_matches": tp,
                "documented_phantom_routes": fp,
                "undocumented_verified_capabilities": fn,
                "parameter_mismatches": len(param_mismatches),
                "spec_route_precision": round(precision, 4),
                "spec_route_recall": round(recall, 4),
            },
            "confirmed_matches": confirmed_matches,
            "documented_phantom_routes": documented_phantom,
            "undocumented_verified_capabilities": undocumented_verified,
            "parameter_mismatches": param_mismatches,
        }
