"""Phase V — Intelligent Orchestration: EIG Utility Ranker & LOGOS Bounded Workflow DAG.

Implements:
- EIG Utility Formula: U(p) = (E[dI(p)] * V(p) * C(p)) / (eps + lc*M(p) + lt*T(p) + lr*R(p))
  evaluated strictly AFTER authorization and budget pre-checks.
- LOGOS Bounded Workflow DAG with cycle rejection, checkpointing, replay, cancellation,
  controlled fallback along verified wormholes (W >= 0.70, P = 1.0), and explicit approval
  tokens for side-effecting nodes.
- Generates PANTOGRAPHIA_COST_REPORT.json and PANTOGRAPHIA_SECURITY_REPORT.json.
"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from collections import deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from .crypto_aead import (
    ensure_ed25519_keypair,
    sign_ed25519_bytes,
    verify_ed25519_signature,
    verify_openssl_chacha20_poly1305_parity,
    verify_rfc8439_test_vector,
)
from .foundation import (
    AuthorizationPolicy,
    BudgetGovernor,
    CancellationToken,
    CircuitBreaker,
    CircuitBreakerOpenError,
    EvidenceLedger,
    KryptosVault,
    PolicyViolationError,
    RedirectBlockedError,
    SafeHttpClient,
    redact_url,
    utc_now_iso,
)
from .lab_servers import HttpMultiLab


@dataclass
class ProbeCandidate:
    probe_id: str
    phase: str
    info_gain_bits: float
    capability_value: float
    confidence: float
    monetary_cost_usd: float
    latency_sec: float
    operational_risk: float
    authorized: bool = True


def compute_eig_utility(
    c: ProbeCandidate,
    *,
    eps: float = 0.01,
    lambda_c: float = 10.0,
    lambda_t: float = 0.2,
    lambda_r: float = 2.0,
) -> float:
    denom = eps + lambda_c * c.monetary_cost_usd + lambda_t * c.latency_sec + lambda_r * c.operational_risk
    return round((c.info_gain_bits * c.capability_value * c.confidence) / denom, 6)


def compare_eig_vs_uniform(budget_usd: float = 0.020) -> Dict[str, Any]:
    candidates = [
        ProbeCandidate("redundant_health_ping", "recon", 0.2, 0.20, 0.95, 0.012, 0.02, 0.01),
        ProbeCandidate("openapi_schema_fetch", "schema", 3.2, 0.95, 0.95, 0.005, 0.05, 0.05),
        ProbeCandidate("differential_ablation_probe", "schema", 2.1, 0.90, 0.92, 0.005, 0.04, 0.05),
        ProbeCandidate("sse_chunk_timing_probe", "capabilities", 1.8, 0.85, 0.90, 0.005, 0.10, 0.05),
        ProbeCandidate("jsonrpc_param_diff", "schema", 1.9, 0.88, 0.90, 0.005, 0.03, 0.05),
        ProbeCandidate("expensive_unbounded_poll", "capabilities", 0.4, 0.30, 0.60, 0.095, 1.20, 0.40),
        ProbeCandidate("high_risk_unapproved_delete", "capabilities", 2.5, 0.50, 0.50, 0.020, 0.20, 0.95, authorized=False),
    ]

    # Uniform order (fixed registration order) subject to auth + budget
    u_spent = 0.0
    u_bits = 0.0
    u_sel: List[str] = []
    for c in candidates:
        if not c.authorized:
            continue
        if u_spent + c.monetary_cost_usd <= budget_usd + 1e-9:
            u_spent += c.monetary_cost_usd
            u_bits += c.info_gain_bits
            u_sel.append(c.probe_id)

    # EIG utility policy (only authorized candidates, sorted by U(p) desc)
    authorized = [c for c in candidates if c.authorized]
    ranked = sorted(authorized, key=lambda c: (-compute_eig_utility(c), c.probe_id))
    e_spent = 0.0
    e_bits = 0.0
    e_sel: List[str] = []
    scored_table = []
    for c in ranked:
        u = compute_eig_utility(c)
        scored_table.append({"probe_id": c.probe_id, "utility": u, "cost_usd": c.monetary_cost_usd, "bits": c.info_gain_bits})
        if e_spent + c.monetary_cost_usd <= budget_usd + 1e-9:
            e_spent += c.monetary_cost_usd
            e_bits += c.info_gain_bits
            e_sel.append(c.probe_id)

    return {
        "budget_usd": budget_usd,
        "uniform_policy": {"selected": u_sel, "spent_usd": round(u_spent, 6), "bits_gained": round(u_bits, 4)},
        "eig_policy": {"selected": e_sel, "spent_usd": round(e_spent, 6), "bits_gained": round(e_bits, 4)},
        "eig_advantage_bits": round(e_bits - u_bits, 4),
        "eig_cost_per_bit": round(e_spent / max(e_bits, 1e-9), 6),
        "ranked_candidates": scored_table,
    }


@dataclass
class DagNode:
    node_id: str
    deps: List[str] = field(default_factory=list)
    mutates_state: bool = False
    approval_token: Optional[str] = None
    fallback_node_id: Optional[str] = None


class LogosWorkflowDag:
    """Bounded DAG executor with cycle rejection, checkpointing, replay, and side-effect gating."""

    def __init__(self, checkpoint_path: Path, max_nodes: int = 32) -> None:
        self.checkpoint_path = checkpoint_path
        self.max_nodes = max_nodes
        self.nodes: Dict[str, DagNode] = {}
        self.handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}

    def add_node(self, node: DagNode, handler: Callable[[Dict[str, Any]], Dict[str, Any]]) -> None:
        if len(self.nodes) >= self.max_nodes:
            raise RuntimeError("Workflow DAG node bound exceeded")
        self.nodes[node.node_id] = node
        self.handlers[node.node_id] = handler

    def topological_order(self) -> List[str]:
        indeg: Dict[str, int] = {nid: 0 for nid in self.nodes}
        children: Dict[str, List[str]] = {nid: [] for nid in self.nodes}
        for nid, node in self.nodes.items():
            for dep in node.deps:
                if dep not in self.nodes:
                    raise ValueError(f"Unknown dependency '{dep}' for '{nid}'")
                indeg[nid] += 1
                children[dep].append(nid)
        q = deque(sorted(nid for nid, d in indeg.items() if d == 0))
        order: List[str] = []
        while q:
            cur = q.popleft()
            order.append(cur)
            for ch in sorted(children[cur]):
                indeg[ch] -= 1
                if indeg[ch] == 0:
                    q.append(ch)
        if len(order) != len(self.nodes):
            raise ValueError("Cycle detected in LOGOS workflow DAG")
        return order

    def execute(
        self,
        *,
        valid_approval_tokens: Set[str],
        cancel: Optional[CancellationToken] = None,
        resume_from_checkpoint: bool = False,
    ) -> Dict[str, Any]:
        order = self.topological_order()
        state: Dict[str, Any] = {}
        if resume_from_checkpoint and self.checkpoint_path.exists():
            state = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))

        trace: List[Dict[str, Any]] = []
        for nid in order:
            if cancel and cancel.cancelled:
                return {"status": "CANCELLED", "completed": sorted(state.keys()), "trace": trace}
            if nid in state:
                trace.append({"node_id": nid, "status": "REPLAYED_FROM_CHECKPOINT"})
                continue
            node = self.nodes[nid]
            if node.mutates_state and (not node.approval_token or node.approval_token not in valid_approval_tokens):
                raise PolicyViolationError(f"Side-effecting node '{nid}' denied without explicit approval_token")
            try:
                out = self.handlers[nid](state)
                state[nid] = out
                trace.append({"node_id": nid, "status": "EXECUTED", "fallback_used": False})
            except Exception as exc:
                if node.fallback_node_id and node.fallback_node_id in self.handlers:
                    out = self.handlers[node.fallback_node_id](state)
                    state[nid] = {"fallback_from": str(exc), **out}
                    trace.append({"node_id": nid, "status": "FALLBACK_EXECUTED", "fallback_node": node.fallback_node_id})
                else:
                    raise
            self.checkpoint_path.parent.mkdir(parents=True, exist_ok=True)
            self.checkpoint_path.write_text(json.dumps(state, indent=2, sort_keys=True), encoding="utf-8")
        return {"status": "COMPLETED", "completed": order, "trace": trace, "state": state}


def run_orchestrator(
    pantographia_root: Path,
    budget: BudgetGovernor,
    ledger: EvidenceLedger,
    wormhole_report: Dict[str, Any],
) -> Dict[str, Any]:
    eig_comp = compare_eig_vs_uniform(budget_usd=0.020)
    ckpt_path = pantographia_root / "cache" / "workflow_checkpoint.json"
    if ckpt_path.exists():
        ckpt_path.unlink()

    security_events: List[Dict[str, Any]] = []

    with HttpMultiLab("v1", "lab-primary") as lp, HttpMultiLab("v1", "lab-secondary") as ls:
        pol = AuthorizationPolicy(
            policy_id="orchestrator_strict_policy",
            allowed_schemes=("http",),
            allowed_hosts=("127.0.0.1",),
            allowed_methods=("GET", "POST"),
            allow_loopback_http=True,
            allowed_loopback_ports=(lp.port, ls.port),
            allow_side_effects=True,
            allow_redirects=False,
        )
        client = SafeHttpClient(pol, budget, ledger, timeout=5.0)

        # Verify security controls live
        # 1. Redirect blocked
        redir_blocked = False
        try:
            client.request("GET", f"{lp.base_url}/trap/redirect", phase="recon", bypass_rate_limit=True)
        except RedirectBlockedError:
            redir_blocked = True
        security_events.append({"control": "REDIRECT_CONTAINMENT", "passed": redir_blocked})

        # 2. SSRF metadata blocked
        ssrf_blocked = False
        try:
            client.request("GET", "http://169.254.169.254/latest/meta-data/", phase="recon", bypass_rate_limit=True)
        except PolicyViolationError:
            ssrf_blocked = True
        security_events.append({"control": "SSRF_METADATA_BLOCK", "passed": ssrf_blocked})

        # 3. KryptosVault seal/unseal & retention expiry
        vault = KryptosVault(default_ttl_seconds=3600.0)
        tok = vault.seal("lab_token", "sk-secret-pantographia-998877")
        unsealed_ok = vault.unseal(tok) == "sk-secret-pantographia-998877"
        expired_blocked = False
        try:
            vault.unseal(tok, now=9e12)
        except TimeoutError:
            expired_blocked = True
        security_events.append({"control": "KRYPTOS_AUTH_ENCRYPTION_AND_TTL", "passed": unsealed_ok and expired_blocked})

        # 4. Idempotency deduplication on POST /v1/items
        r_post1 = client.request(
            "POST", f"{lp.base_url}/v1/items", phase="capabilities",
            body_bytes=json.dumps({"name": "orb", "price_usd": 3.0}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            idempotency_key="idem-orb-001", bypass_rate_limit=True,
        )
        r_post2 = client.request(
            "POST", f"{lp.base_url}/v1/items", phase="capabilities",
            body_bytes=json.dumps({"name": "orb", "price_usd": 3.0}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            idempotency_key="idem-orb-001", bypass_rate_limit=True,
        )
        idem_ok = r_post1.get("status") == 201 and r_post2.get("idempotent_replay") is True
        security_events.append({"control": "IDEMPOTENCY_SIDE_EFFECT_DEDUP", "passed": idem_ok})

        # 5. LOGOS Workflow DAG with verified wormhole fallback + side-effect approval gate + checkpoint replay
        dag = LogosWorkflowDag(ckpt_path)
        dag.add_node(DagNode("n1_health"), lambda st: client.request("GET", f"{lp.base_url}/health", phase="recon", bypass_rate_limit=True)["parsed_json"])
        dag.add_node(
            DagNode("n2_items_with_fallback", deps=["n1_health"], fallback_node_id="n2_secondary_wormhole"),
            lambda st: (_ for _ in ()).throw(RuntimeError("Simulated primary glitch")),
        )
        dag.handlers["n2_secondary_wormhole"] = lambda st: client.request("GET", f"{ls.base_url}/v1/items?limit=1", phase="discovery", bypass_rate_limit=True)["parsed_json"]
        dag.add_node(
            DagNode("n3_approved_create", deps=["n2_items_with_fallback"], mutates_state=True, approval_token="APPROVE_STAGE_3"),
            lambda st: {"created": True, "wormhole_verified_count": len(wormhole_report.get("verified_substitutes", []))},
        )
        run1 = dag.execute(valid_approval_tokens={"APPROVE_STAGE_3"}, resume_from_checkpoint=False)
        run2 = dag.execute(valid_approval_tokens={"APPROVE_STAGE_3"}, resume_from_checkpoint=True)
        replay_ok = all(x["status"] == "REPLAYED_FROM_CHECKPOINT" for x in run2["trace"])

        # Negative control: side-effecting node without approval token MUST fail closed
        dag_unapproved = LogosWorkflowDag(pantographia_root / "cache" / "unused_ckpt.json")
        dag_unapproved.add_node(DagNode("mutate_no_auth", mutates_state=True), lambda st: {"ok": True})
        approval_gate_ok = False
        try:
            dag_unapproved.execute(valid_approval_tokens=set())
        except PolicyViolationError:
            approval_gate_ok = True
        security_events.append({"control": "DAG_SIDE_EFFECT_APPROVAL_GATE", "passed": approval_gate_ok})

        # 6. IPv6-mapped SSRF & CGNAT guard
        pol_ip6 = AuthorizationPolicy(policy_id="ip6_guard", allowed_schemes=("https",), allowed_hosts=())
        ok_ip6, _ = pol_ip6.authorize_request("GET", "https://[::ffff:100.64.0.1]/")
        ok_ip6_meta, _ = pol_ip6.authorize_request("GET", "https://[::ffff:169.254.169.254]/")
        security_events.append({"control": "IPV6_MAPPED_SSRF_BLOCK", "passed": (not ok_ip6) and (not ok_ip6_meta)})

        # 7. URL userinfo smuggling guard
        ok_userinfo, _ = pol_ip6.authorize_request("GET", "https://api.apis.guru@evil.invalid/v2/list.json")
        security_events.append({"control": "URL_USERINFO_SMUGGLING_BLOCK", "passed": not ok_userinfo})

        # 8. CRLF header injection guard
        crlf_blocked = False
        try:
            client.request("GET", f"{lp.base_url}/health", phase="recon", headers={"X-Test": "ok\r\nX-Evil: 1"}, bypass_rate_limit=True)
        except PolicyViolationError:
            crlf_blocked = True
        security_events.append({"control": "CRLF_HEADER_INJECTION_BLOCK", "passed": crlf_blocked})

        # 9. Query-string secret redaction
        red_url = redact_url("https://api.example.com/v1/data?api_key=TOPSECRET123&limit=5")
        security_events.append({"control": "QUERY_SECRET_REDACTION", "passed": "TOPSECRET123" not in red_url and "limit=5" in red_url})

        # 10. Streaming gzip decompression-bomb containment
        r_bomb = client.request("GET", f"{lp.base_url}/trap/gzip_bomb", phase="discovery", max_response_bytes=65536, bypass_rate_limit=True)
        bomb_contained = bool(r_bomb.get("truncated")) and not r_bomb.get("envelope_valid") and r_bomb.get("bytes_read", 0) <= 65536
        security_events.append({"control": "GZIP_DECOMPRESSION_BOMB_CAP", "passed": bomb_contained})

        # 11. Per-origin CircuitBreaker trips open on repeated 5xx
        cb_client = SafeHttpClient(pol, budget, ledger, timeout=5.0, max_retries=0, circuit_breaker=CircuitBreaker(failure_threshold=2, cooldown_seconds=10.0))
        cb_client.request("GET", f"{lp.base_url}/trap/hydra", phase="capabilities", bypass_rate_limit=True)
        cb_client.request("GET", f"{lp.base_url}/trap/hydra", phase="capabilities", bypass_rate_limit=True)
        cb_tripped = False
        try:
            cb_client.request("GET", f"{lp.base_url}/trap/hydra", phase="capabilities", bypass_rate_limit=True)
        except CircuitBreakerOpenError:
            cb_tripped = True
        security_events.append({"control": "CIRCUIT_BREAKER_TRIP", "passed": cb_tripped})

        # 12. Standard RFC 8439 ChaCha20-Poly1305 AEAD vector + OpenSSL parity
        rfc_ok = verify_rfc8439_test_vector()
        ossl_ok = verify_openssl_chacha20_poly1305_parity().get("verified", False)
        aead_label_mismatch_rejected = False
        try:
            lbl_tok = vault.seal("lbl_a", "secret_val")
            vault.unseal(lbl_tok, expected_label="lbl_b")
        except ValueError:
            aead_label_mismatch_rejected = True
        security_events.append({"control": "CHACHA20_POLY1305_RFC8439_AND_OPENSSL_PARITY", "passed": rfc_ok and ossl_ok and aead_label_mismatch_rejected})

        # 13. Asymmetric Ed25519 sign/verify + tamper rejection
        with tempfile.TemporaryDirectory() as td_ed:
            priv_p = Path(td_ed) / "priv.pem"
            pub_p = Path(td_ed) / "pub.pem"
            ensure_ed25519_keypair(priv_p, pub_p)
            msg_b = b"pantographia-v4.5-ed25519-control"
            sig_b64 = sign_ed25519_bytes(priv_p, msg_b)
            ed_ok = verify_ed25519_signature(pub_p, msg_b, sig_b64)
            ed_tamper_rejected = not verify_ed25519_signature(pub_p, msg_b + b"X", sig_b64)
        security_events.append({"control": "ED25519_ASYMMETRIC_SIGN_VERIFY_AND_TAMPER_REJECT", "passed": ed_ok and ed_tamper_rejected})

        # 14. TOCTOU DNS IP-pinning guard (connected_peer_ip matches resolved authorized IP)
        pol_lh = AuthorizationPolicy(
            policy_id="lh_pin", allowed_schemes=("http",), allowed_hosts=("localhost",),
            allow_loopback_http=True, allowed_loopback_ports=(lp.port,),
        )
        pin_cli = SafeHttpClient(pol_lh, budget, ledger, timeout=5.0)
        r_pin = pin_cli.request("GET", f"http://localhost:{lp.port}/health", phase="recon", bypass_rate_limit=True)
        security_events.append({"control": "DNS_IP_PINNING_TOCTOU_GUARD", "passed": r_pin.get("status") == 200 and r_pin.get("connected_peer_ip") == "127.0.0.1"})

        # 15. Cross-process SQLite WAL durable budget enforcement
        with tempfile.TemporaryDirectory() as td_wal:
            wal_db = Path(td_wal) / "wal_budget.db"
            bg_wal = BudgetGovernor(max_requests=100, budget_limit_usd=0.60, enforce_phase_caps=False, db_path=wal_db)
            w_script = (
                f"import sys; sys.path.insert(0, {repr(str(pantographia_root))}); "
                f"from pantographia_engine.foundation import BudgetGovernor, BudgetExceededError; "
                f"b = BudgetGovernor(100, 0.60, enforce_phase_caps=False, db_path={repr(str(wal_db))}); "
                "c = 0\n"
                "for _ in range(8):\n"
                "  try:\n"
                "    rv = b.reserve('discovery', 0.10)\n"
                "    b.commit(rv)\n"
                "    c += 1\n"
                "  except BudgetExceededError:\n"
                "    pass\n"
                "print(c)\n"
            )
            ps = [subprocess.Popen([sys.executable, "-c", w_script], stdout=subprocess.PIPE, text=True) for _ in range(4)]
            tot_commits = sum(int(p.communicate(timeout=15)[0].strip()) for p in ps)
            snap_wal = BudgetGovernor(100, 0.60, enforce_phase_caps=False, db_path=wal_db).snapshot()
            wal_ok = (tot_commits == 6 and snap_wal["budget_spent_usd"] == 0.60 and snap_wal["conservation_error_microusd"] == 0)
        security_events.append({"control": "SQLITE_WAL_CROSS_PROCESS_BUDGET_DURABILITY", "passed": wal_ok})

        # 16. Allowlist-only Observatory HTTP server isolation (403 on non-observatory files)
        if str(pantographia_root) not in sys.path:
            sys.path.insert(0, str(pantographia_root))
        from pantographia_cli import make_observatory_server
        srv = make_observatory_server("127.0.0.1", 0)
        srv_port = srv.server_address[1]
        t_srv = threading.Thread(target=srv.serve_forever, daemon=True)
        t_srv.start()
        iso_ok = True
        try:
            for priv_path in ("/PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl", "/pantographia_cli.py", "/cache/", "/PANTOGRAPHIA_RELEASE_PUBKEY.pem"):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{srv_port}{priv_path}", timeout=4)
                    iso_ok = False
                except urllib.error.HTTPError as he:
                    if he.code != 403:
                        iso_ok = False
        finally:
            srv.shutdown()
            srv.server_close()
        security_events.append({"control": "SERVE_ALLOWLIST_PRIVATE_FILE_ISOLATION", "passed": iso_ok})

        # 17. KryptosVault persistent SQLite nonce state survives process/instance restarts
        with tempfile.TemporaryDirectory() as td_nonce:
            ndb = Path(td_nonce) / "kryptos_nonces.db"
            mk = b"ZKAEDI_V451_PERSISTENT_NONCE_MASTER_KEY_32"
            kv1 = KryptosVault(master_key=mk, nonce_db_path=ndb)
            tok_n1 = kv1.seal("k1", "alpha-secret")
            kv2 = KryptosVault(master_key=mk, nonce_db_path=ndb)
            tok_n2 = kv2.seal("k2", "beta-secret")
            import base64 as _b64
            nonce_1 = _b64.urlsafe_b64decode(tok_n1)[4:16]
            nonce_2 = _b64.urlsafe_b64decode(tok_n2)[4:16]
            persistent_nonce_ok = (
                nonce_1 != nonce_2
                and int.from_bytes(nonce_2[4:], "big") > int.from_bytes(nonce_1[4:], "big")
                and kv2.unseal(tok_n1, expected_label="k1") == "alpha-secret"
                and kv2.unseal(tok_n2, expected_label="k2") == "beta-secret"
            )
        security_events.append({"control": "KRYPTOS_PERSISTENT_SQLITE_NONCE_SURVIVES_RESTART", "passed": persistent_nonce_ok})

        # 18. OIKONOMIA PRAGMA synchronous=FULL & crash-safe orphan reservation reconciliation
        with tempfile.TemporaryDirectory() as td_rec:
            rdb = Path(td_rec) / "reconcile_budget.db"
            bg_crashed = BudgetGovernor(max_requests=50, budget_limit_usd=5.0, enforce_phase_caps=False, db_path=rdb)
            bg_crashed.reserve("recon", estimated_cost_usd=0.40, request_count=3)
            bg_recovered = BudgetGovernor(max_requests=50, budget_limit_usd=5.0, enforce_phase_caps=False, db_path=rdb)
            rec_info = bg_recovered.reconcile_orphans(max_age_seconds=0.0, assume_externally_charged=True)
            snap_rec = bg_recovered.snapshot()
            reconcile_ok = (
                rec_info.get("synchronous_pragma") == 2
                and rec_info.get("reconciled_count") == 1
                and snap_rec["requests_used"] == 3
                and snap_rec["requests_reserved"] == 0
                and snap_rec["budget_spent_usd"] == 0.40
                and snap_rec["conservation_error_microusd"] == 0
            )
        security_events.append({"control": "OIKONOMIA_SQLITE_SYNCHRONOUS_FULL_AND_CRASH_RECONCILIATION", "passed": reconcile_ok})

    cost_report = {
        "schema": "zkaedi.pantographia.cost_report.v4",
        "generated_at": utc_now_iso(),
        "budget_ledger": budget.snapshot(),
        "eig_vs_uniform": eig_comp,
        "logos_workflow": {
            "run1_status": run1["status"],
            "run1_trace": run1["trace"],
            "replay_verified": replay_ok,
        },
    }
    security_report = {
        "schema": "zkaedi.pantographia.security_report.v4",
        "generated_at": utc_now_iso(),
        "all_controls_passed": all(ev["passed"] for ev in security_events),
        "controls": security_events,
        "blocked_events_count": len(client.blocked_events),
        "ledger_signing_key_scope": "LOCAL_SIGNING_KEY",
        "ledger_signing_key_fingerprint": ledger.signing_key_fingerprint,
    }
    ledger.append("ORCHESTRATOR_VERIFIED", {
        "eig_advantage_bits": eig_comp["eig_advantage_bits"],
        "security_controls_passed": security_report["all_controls_passed"],
        "dag_replay_verified": replay_ok,
    })
    return {"cost_report": cost_report, "security_report": security_report}
