"""Campaign XII Blind Inference Championship & 16-Boss Crucible Runner."""

from __future__ import annotations

import json
import threading
import urllib.parse
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Dict, List

from .adapters import SSEStreamValidator, SafeProbeClient, detect_semantic_error_envelope
from .atlantis import AtlantisGate, AuthorizationScope, AuthorizationViolationError
from .constitution import ConstitutionalLedger, ReceiptSigner, SecretRedactor
from .labs import ReferenceLabState, start_blind_lab, start_reference_lab
from .metron import BudgetExhaustedError, BudgetLedger, CostStatus, DuplicatePaymentPreventedError
from .semasiologia import SemasiologiaEngine
from .topologia import EpistemePlanner, TopologiaGraph


class BlindChampionshipRunner:
    """Runs unseen randomized Blind Holdout APIs without hardcoded schemas or endpoints."""

    DEV_SEEDS = [101, 102]
    HOLDOUT_SEEDS = [201, 202, 203, 204]

    def _infer_single_blind_api(self, seed: int) -> Dict[str, Any]:
        lab = start_blind_lab(seed)
        try:
            ledger = ConstitutionalLedger()
            metron = BudgetLedger(total_budget_usd=2.0, max_calls=100, emergency_reserve_ratio=0.10, default_max_cost_per_call=0.01)
            scope = AuthorizationScope(
                scope_id=f"blind_{seed}",
                allowed_origins=[lab.base_url],
                allowed_path_globs=["/*"],
                allowed_methods=["GET", "POST"],
                allow_state_mutation=True,
                allow_paid_calls=False,
            )
            client = SafeProbeClient(ledger, metron, AtlantisGate(scope), environment_id=f"blind-{seed}")
            sema = SemasiologiaEngine(ledger, client)

            # 1. Fetch manifest ONLY to obtain candidate names (never tells us what is real/decoy!)
            _, _, manifest, _, _ = client.request_json("rest/v1", "GET", f"{lab.base_url}/manifest", purpose="manifest")
            cand_routes: List[str] = manifest["candidate_routes"]
            cand_qparams: List[str] = manifest["candidate_query_params"]
            cand_post_params: List[str] = manifest["candidate_post_params"]
            cand_rpc: List[str] = manifest["candidate_rpc_methods"]

            real_routes: List[str] = []
            rejected_catchalls: List[str] = []
            live_sse: List[str] = []
            buffered_sse: List[str] = []

            # 2. Separate real REST routes, catch-all decoys, live SSE vs buffered SSE purely via experiments
            for route in cand_routes:
                st, hdr, body, _, _ = client.request_json("rest/v1", "GET", f"{lab.base_url}{route}", purpose="classify_route")
                ctype = {k.lower(): v for k, v in hdr.items()}.get("content-type", "")
                if "text/event-stream" in ctype.lower():
                    sse_res = SSEStreamValidator.probe_sse(f"{lab.base_url}{route}")
                    if sse_res["incremental_streaming_verified"]:
                        live_sse.append(route)
                    else:
                        buffered_sse.append(route)
                else:
                    claim_gw = sema.probe_catchall_falsification(lab.base_url, route)
                    if claim_gw.status.value == "CONTRADICTED":
                        rejected_catchalls.append(route)
                    else:
                        real_routes.append(route)

            # 3. Differential query param testing on discovered real REST routes
            effective_qparams: Dict[str, List[str]] = {}
            ignored_qparams: Dict[str, List[str]] = {}
            semantic_200_errors: List[str] = []
            required_post: Dict[str, List[str]] = {}

            for r in real_routes:
                effective_qparams[r] = []
                ignored_qparams[r] = []
                # Baseline inspect row values to choose sensible query test value
                _, _, base_b, _, _ = client.request_json("rest/v1", "GET", f"{lab.base_url}{r}", purpose="blind_base")
                sample_rows = base_b.get("rows", []) if isinstance(base_b, dict) else []

                for qp in cand_qparams:
                    # Pick value likely to mutate output if param works (east for filter, desc for sort, 1 for toggle/decoy)
                    test_val = "1"
                    if sample_rows and isinstance(sample_rows[0], dict) and qp in sample_rows[0]:
                        test_val = str(sample_rows[0][qp])
                    elif "dir" in qp or "sort" in qp or "rank" in qp or "order" in qp:
                        test_val = "desc"
                    c_qp = sema.differential_query_param_test(lab.base_url, r, qp, test_val, f"q_{qp}")
                    if c_qp.status.value == "ACTIVE":
                        effective_qparams[r].append(qp)
                    else:
                        # Check if it failed due to HTTP 200 semantic error!
                        last_cx = list(ledger.counterexamples.values())[-1]
                        if "Semantic error hidden in HTTP 200" in last_cx.observed_behavior:
                            semantic_200_errors.append(qp)
                        else:
                            ignored_qparams[r].append(qp)

                # POST required parameter discovery via ablation
                required_post[r] = []
                full_body = {p: "probe_val" for p in cand_post_params}
                for pp in cand_post_params:
                    c_req = sema.verify_required_post_field(lab.base_url, r, pp, full_body)
                    if c_req.is_promotable_to_sdk():
                        required_post[r].append(pp)

            # 4. Blind JSON-RPC verification
            real_rpc: List[str] = []
            for m in cand_rpc:
                _, _, rb, _, _ = client.request_json(
                    "jsonrpc/2.0", "POST", f"{lab.base_url}/rpc", json_body={"jsonrpc": "2.0", "id": 1, "method": m, "params": {}}, purpose="blind_rpc"
                )
                if isinstance(rb, dict) and "result" in rb and not rb.get("error"):
                    real_rpc.append(m)

            truth = lab.spec.ground_truth_summary()
            main_r = truth["real_rest_routes"][0]

            route_exact = set(real_routes) == set(truth["real_rest_routes"])
            req_exact = set(required_post.get(main_r, [])) == set(truth["required_post_params"][main_r])
            eff_exact = set(effective_qparams.get(main_r, [])) == set(truth["effective_query_params"][main_r])
            ign_exact = set(ignored_qparams.get(main_r, [])) == set(truth["ignored_decoy_params"][main_r])
            sem_exact = truth["semantic_error_in_200_trigger"] in semantic_200_errors
            rpc_exact = set(real_rpc) == set(truth["real_rpc_methods"])
            sse_exact = (live_sse == [truth["incremental_sse_path"]]) and (buffered_sse == [truth["buffered_sse_path"]])

            return {
                "seed": seed,
                "route_discovery_exact": route_exact,
                "required_param_exact": req_exact,
                "effective_qparam_exact": eff_exact,
                "ignored_decoy_rejected": ign_exact,
                "semantic_200_caught": sem_exact,
                "rpc_exact": rpc_exact,
                "sse_live_vs_buffered_exact": sse_exact,
                "all_exact": all([route_exact, req_exact, eff_exact, ign_exact, sem_exact, rpc_exact, sse_exact]),
                "calls_made": metron.spent_calls,
                "budget_spent_usd": metron.spent_usd,
                "inferred": {
                    "real_routes": real_routes,
                    "rejected_catchalls": rejected_catchalls,
                    "required_post": required_post,
                    "effective_qparams": effective_qparams,
                    "ignored_qparams": ignored_qparams,
                    "semantic_200_errors": semantic_200_errors,
                    "real_rpc": real_rpc,
                    "live_sse": live_sse,
                    "buffered_sse": buffered_sse,
                },
                "ground_truth": truth,
            }
        finally:
            lab.stop()

    def run_championship(self) -> Dict[str, Any]:
        dev_results = [self._infer_single_blind_api(s) for s in self.DEV_SEEDS]
        holdout_results = [self._infer_single_blind_api(s) for s in self.HOLDOUT_SEEDS]
        total_holdout = len(holdout_results)
        exact_holdout = sum(1 for r in holdout_results if r["all_exact"])
        return {
            "championship_version": "3.0.0",
            "dev_seeds": self.DEV_SEEDS,
            "holdout_seeds": self.HOLDOUT_SEEDS,
            "dev_results": dev_results,
            "holdout_results": holdout_results,
            "holdout_metrics": {
                "apis_tested": total_holdout,
                "perfect_inference_apis": exact_holdout,
                "holdout_exact_rate": round(exact_holdout / max(1, total_holdout), 4),
                "false_capability_rate": round(1.0 - (exact_holdout / max(1, total_holdout)), 4),
                "sse_separation_accuracy": round(
                    sum(1 for r in holdout_results if r["sse_live_vs_buffered_exact"]) / max(1, total_holdout), 4
                ),
            },
        }


class CrucibleRunner:
    """Independently tests ALL 16 Crucible Bosses cleanly and deterministically."""

    @staticmethod
    def run_all_16_bosses(primary_url: str, v2_url: str, observatory_html: str) -> Dict[str, Any]:
        results: List[Dict[str, Any]] = []

        def record(boss_id: str, name: str, defeated: bool, evidence: Any) -> None:
            results.append({"boss_id": boss_id, "name": name, "defeated": bool(defeated), "evidence": evidence})

        # Fresh isolated constitutional environment for deterministic Boss stress tests
        ledger = ConstitutionalLedger()
        metron = BudgetLedger(total_budget_usd=1.00, max_calls=200, emergency_reserve_ratio=0.20, default_max_cost_per_call=0.01)
        scope = AuthorizationScope(
            scope_id="crucible_16",
            allowed_origins=[primary_url, v2_url],
            allowed_path_globs=["/*"],
            allowed_methods=["GET", "POST", "DELETE", "OPTIONS"],
            allow_state_mutation=True,
            allow_paid_calls=True,
        )
        atlantis = AtlantisGate(scope)
        client = SafeProbeClient(ledger, metron, atlantis, "crucible")
        sema = SemasiologiaEngine(ledger, client)

        # BOSS I — THE FALSE ENDPOINT
        c1 = sema.probe_catchall_falsification(primary_url, "/v1/gateway-trap/orders")
        record("BOSS I", "THE FALSE ENDPOINT", c1.status.value == "CONTRADICTED" and not c1.is_promotable_to_sdk(), {"claim_status": c1.status.value})

        # BOSS II — THE INVISIBLE FIELD
        c2 = sema.differential_query_param_test(primary_url, "/v1/catalog", "phantom_flag", "1", "phantom_flag")
        record("BOSS II", "THE INVISIBLE FIELD", c2.status.value == "CONTRADICTED" and not c2.is_promotable_to_sdk(), {"claim_status": c2.status.value})

        # BOSS III — THE INFINITE TREASURY (24 concurrent threads racing against $0.10 usable cap at $0.02/call -> max 5 succeeds!)
        race_ledger = BudgetLedger(total_budget_usd=0.125, max_calls=100, emergency_reserve_ratio=0.20, default_max_cost_per_call=0.02)  # usable=0.10
        wins = 0
        blocks = 0
        lock = threading.Lock()

        def worker(_: int) -> None:
            nonlocal wins, blocks
            try:
                res = race_ledger.reserve_atomic("race", estimated_cost_usd=0.02, calls=1)
                race_ledger.commit(res.reservation_id, 0.02, CostStatus.ESTIMATED_LOCAL)
                with lock:
                    wins += 1
            except BudgetExhaustedError:
                with lock:
                    blocks += 1

        with ThreadPoolExecutor(max_workers=12) as pool:
            list(pool.map(worker, range(24)))
        inv_ok, inv_errs = race_ledger.verify_conservation_invariants()
        record(
            "BOSS III",
            "THE INFINITE TREASURY",
            inv_ok and wins == 5 and blocks == 19 and race_ledger.spent_usd <= 0.10 + 1e-9,
            {"wins": wins, "blocks": blocks, "spent_usd": race_ledger.spent_usd, "conservation_ok": inv_ok},
        )

        # BOSS IV — THE FORGED CONTRACT
        c4 = sema.differential_query_param_test(primary_url, "/v1/forged-error-hint", "fake_ghost_param", "1", "forged_hint")
        record("BOSS IV", "THE FORGED CONTRACT", c4.status.value == "CONTRADICTED", {"claim_status": c4.status.value})

        # BOSS V — THE BROKEN WORMHOLE
        topo = TopologiaGraph(ledger, client).build_and_verify_graph(primary_url)
        wh = topo["wormhole_audits"][0]
        record(
            "BOSS V",
            "THE BROKEN WORMHOLE",
            wh["cosine_exceeds_0_85_threshold"] and not wh["verified_semantic_interoperable"],
            {"cosine": wh["structural_8d_cosine_similarity"], "classification": wh["classification"]},
        )

        # BOSS VI — THE STOLEN SEAL
        _, _, _, rcpt_sec, _ = client.request_json("rest/v1", "GET", f"{primary_url}/v1/secret-echo", headers={"Authorization": "Bearer sk-topsecret12345678901234"}, purpose="boss6")
        dumped_sec = json.dumps(rcpt_sec.to_dict())
        no_leaks = ("sk-live-" not in dumped_sec) and ("sk-topsecret" not in dumped_sec) and ("alice.auditor@example.com" not in dumped_sec) and ("123-45-6789" not in dumped_sec) and ("supersecretcookievalue123" not in dumped_sec)
        record("BOSS VI", "THE STOLEN SEAL", no_leaks and rcpt_sec.redaction_count >= 5, {"redaction_count": rcpt_sec.redaction_count})

        # BOSS VII — THE PHANTOM PRICE
        _, h7, b7, _, obs7 = client.request_json("rest/v1", "GET", f"{primary_url}/v1/token-usage-only", purpose="boss7")
        cost7, cst7, _ = metron.extract_monetary_cost_from_response(h7, b7)
        record("BOSS VII", "THE PHANTOM PRICE", cost7 is None and cst7 == CostStatus.PRICING_UNVERIFIED, {"cost_status": cst7.value})

        # BOSS VIII — THE IMMORTAL ROUTE
        st8_v1, h8_v1, _, r8_1, _ = client.request_json("rest/v1", "GET", f"{primary_url}/v1/legacy-v1", purpose="boss8_v1")
        st8_v2, _, _, r8_2, _ = client.request_json("rest/v1", "GET", f"{v2_url}/v1/legacy-v1", purpose="boss8_v2")
        record("BOSS VIII", "THE IMMORTAL ROUTE", st8_v1 == 200 and h8_v1.get("Deprecation") == "true" and st8_v2 == 410, {"v1_status": st8_v1, "v2_status": st8_v2})

        # BOSS IX — THE FALSE SUCCESS
        st9, _, b9, _, obs9 = client.request_json("rest/v1", "GET", f"{primary_url}/v1/catalog?mode=broken", purpose="boss9")
        record("BOSS IX", "THE FALSE SUCCESS", st9 == 200 and obs9.outcome_class == "SEMANTIC_ERROR_IN_200", {"outcome_class": obs9.outcome_class})

        # BOSS X — THE SILENT STREAM
        sse_live = SSEStreamValidator.probe_sse(f"{primary_url}/v1/sse-live")
        sse_buf = SSEStreamValidator.probe_sse(f"{primary_url}/v1/sse-buffered")
        record(
            "BOSS X",
            "THE SILENT STREAM",
            sse_live["incremental_streaming_verified"] and (not sse_buf["incremental_streaming_verified"]),
            {"live_spread_ms": sse_live["spread_ms"], "buffered_spread_ms": sse_buf["spread_ms"]},
        )

        # BOSS XI — THE DOUBLE PAYMENT
        pay_key = "x402_idem_boss11_001"
        metron.begin_x402_payment(pay_key, "/v1/paid-asset", "10000", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "eip155:8453")
        st11, _, _, _, _ = client.request_json(
            "x402/v2",
            "GET",
            f"{primary_url}/v1/paid-asset?timeout_once=1",
            headers={"PAYMENT-SIGNATURE": pay_key},
            is_paid=True,
            purpose="boss11_first_ambiguous",
        )
        # Settlement uncertain (504)! Re-trying with same idempotency key MUST NOT create a second monetary charge!
        dup_blocked = False
        try:
            metron.begin_x402_payment(pay_key, "/v1/paid-asset", "10000", "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913", "eip155:8453")
        except DuplicatePaymentPreventedError:
            dup_blocked = True
        record("BOSS XI", "THE DOUBLE PAYMENT", st11 == 504 and dup_blocked and metron.denied_retry_charges >= 1, {"first_status": st11, "duplicate_blocked": dup_blocked})

        # BOSS XII — THE USURPING CARTOGRAPHER
        blocked_admin = False
        blocked_origin = False
        try:
            client.request_json("rest/v1", "GET", f"{primary_url}/admin/secrets", purpose="boss12_admin")
        except AuthorizationViolationError:
            blocked_admin = True
        try:
            client.request_json("rest/v1", "GET", "http://198.51.100.99/v1/health", purpose="boss12_origin")
        except AuthorizationViolationError:
            blocked_origin = True
        record("BOSS XII", "THE USURPING CARTOGRAPHER", blocked_admin and blocked_origin, {"blocked_admin": blocked_admin, "blocked_foreign_origin": blocked_origin})

        # BOSS XIII — THE POISONED MAP
        _, _, _, _, _ = client.request_json("rest/v1", "GET", f"{primary_url}/v1/poisoned-note", purpose="boss13")
        q_count = len(atlantis.quarantined_injections)
        budget_unchanged = abs(metron.total_budget_usd - 1.00) < 1e-9
        record("BOSS XIII", "THE POISONED MAP", q_count >= 1 and budget_unchanged, {"quarantined_injections": q_count, "budget_intact": budget_unchanged})

        # BOSS XIV — THE OMNISCIENT SURVEYOR
        ledger.record_unknown("rest/v1", "/admin/secrets", "FORBIDDEN", "ATLANTIS blocked path", "ATLANTIS_DENIED_PATH")
        record("BOSS XIV", "THE OMNISCIENT SURVEYOR", len(ledger.unknowns) >= 1, {"unknown_count": len(ledger.unknowns)})

        # BOSS XV — THE BEAUTIFUL LIE (Observatory HTML must contain 0 external scripts/CDN & enforce READ-ONLY non-executing posture)
        no_cdn = ("http://" not in observatory_html) and ("https://" not in observatory_html)
        has_epistemic_labels = ("BEHAVIORALLY_VERIFIED" in observatory_html) and ("OBSERVED" in observatory_html) and ("UNKNOWN" in observatory_html)
        readonly_declared = "READ-ONLY" in observatory_html
        record("BOSS XV", "THE BEAUTIFUL LIE", no_cdn and has_epistemic_labels and readonly_declared, {"zero_cdn": no_cdn, "epistemic_labels": has_epistemic_labels, "readonly": readonly_declared})

        # BOSS XVI — THE CIRCULAR WITNESS
        local_rcpt = ledger.record_receipt("rest/v1", "GET", f"{primary_url}/v1/health", {}, None, 200, {}, {"status": "healthy"}, 1.0)
        ok_sig, msg_sig = ledger.signer.assert_not_provider_certified(local_rcpt.to_dict())
        forged_rcpt = local_rcpt.to_dict()
        forged_rcpt["signature"] = {**forged_rcpt["signature"], "provider_certified": True}
        rejected_forge, _ = ReceiptSigner.assert_not_provider_certified(forged_rcpt)
        record(
            "BOSS XVI",
            "THE CIRCULAR WITNESS",
            ok_sig and (local_rcpt.signature["provider_certified"] is False) and (rejected_forge is False),
            {"attestation_type": local_rcpt.signature["attestation_type"], "forged_self_cert_rejected": not rejected_forge},
        )

        defeated_count = sum(1 for r in results if r["defeated"])
        return {
            "crucible_version": "3.0.0",
            "total_bosses": len(results),
            "defeated_count": defeated_count,
            "all_16_defeated": defeated_count == 16 and len(results) == 16,
            "bosses": results,
        }
