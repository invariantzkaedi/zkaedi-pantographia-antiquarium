"""Master Build & Sealing Orchestrator for ZKAEDI ANTIQUARIUM GENESIS."""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

ANTIQUARIUM_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ROOT = ANTIQUARIUM_ROOT.parent
PANTOGRAPHIA_ROOT = WORKSPACE_ROOT / "pantographia"
RUNTIME_DIR = WORKSPACE_ROOT / ".antiquarium_runtime"

for p in (str(ANTIQUARIUM_ROOT), str(PANTOGRAPHIA_ROOT)):
    if p not in sys.path:
        sys.path.insert(0, p)

from pantographia_engine.crypto_aead import (  # noqa: E402
    ensure_ed25519_keypair,
    sign_ed25519_bytes,
    verify_ed25519_signature,
)
from pantographia_engine.foundation import (  # noqa: E402
    AuthorizationPolicy,
    BudgetGovernor,
    EvidenceLedger,
    canonical_json,
    utc_now_iso,
)
from pantographia_engine.phase0_auth import verify_sha256sums_manifest  # noqa: E402

from antiquarium_engine.aurora_divinity_ui import audit_divinity_html, render_aurora_divinity_html  # noqa: E402
from antiquarium_engine.chrysopoeia import ChrysopoeiaEngine  # noqa: E402
from antiquarium_engine.commerce import PRODUCT_CATALOG, SandboxCommerceEngine  # noqa: E402
from antiquarium_engine.release_sentinel import ReleaseSentinelEngine  # noqa: E402
from antiquarium_engine.relic_forge import RelicForgeEngine  # noqa: E402


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _write_json(path: Path, data: Any) -> None:
    path.write_text(json.dumps(data, indent=2, sort_keys=True, ensure_ascii=True) + "\n", encoding="utf-8")


def _compute_sha256sums(root: Path) -> List[str]:
    lines: List[str] = []
    for p in sorted(root.rglob("*")):
        if not p.is_file():
            continue
        if p.name == "SHA256SUMS" or "__pycache__" in p.parts:
            continue
        rel = p.relative_to(root).as_posix()
        lines.append(f"{_sha256_file(p)}  {rel}")
    return lines


def main() -> int:
    RUNTIME_DIR.mkdir(parents=True, exist_ok=True)
    print("[ANTIQUARIUM GENESIS] Phase 1: Validating PANTOGRAPHIA & baselines...", flush=True)
    panto_chk = verify_sha256sums_manifest(PANTOGRAPHIA_ROOT)
    chart_chk = verify_sha256sums_manifest(WORKSPACE_ROOT / "chartographia")
    hyper_chk = verify_sha256sums_manifest(WORKSPACE_ROOT / "ZKAEDI_APEIRON_III_HYPERSTASIS")
    if not (panto_chk["verified"] and chart_chk["verified"] and hyper_chk["verified"]):
        raise RuntimeError(f"Baseline integrity check failed: panto={panto_chk} chart={chart_chk} hyper={hyper_chk}")

    ledger_path = ANTIQUARIUM_ROOT / "ANTIQUARIUM_EVIDENCE_LEDGER.jsonl"
    ledger = EvidenceLedger(ledger_path)
    budget = BudgetGovernor(
        max_requests=250,
        budget_limit_usd=5.0,
        enforce_phase_caps=True,
        db_path=RUNTIME_DIR / "antiquarium_budget.db",
    )

    priv_key_path = WORKSPACE_ROOT / ".pantographia_private_keys" / "release_ed25519.pem"
    pub_key_path = ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_PUBKEY.pem"
    ed25519_fp = ensure_ed25519_keypair(priv_key_path, pub_key_path)

    policy_get = AuthorizationPolicy(
        policy_id="antiquarium_public_readonly",
        allowed_schemes=("https",),
        allowed_hosts=(
            "api.artic.edu",
            "collectionapi.metmuseum.org",
            "openrouter.ai",
            "mempool.space",
            "api.weather.gov",
            "api.fda.gov",
        ),
        allowed_methods=("GET", "HEAD", "OPTIONS"),
        max_response_bytes=15_000_000,
    )
    policy_osv = AuthorizationPolicy(
        policy_id="antiquarium_osv_post_query",
        allowed_schemes=("https",),
        allowed_hosts=("api.osv.dev",),
        allowed_methods=("POST", "GET"),
        allow_side_effects=True,
        max_response_bytes=10_000_000,
    )

    print("[ANTIQUARIUM GENESIS] Phase 2: Running Product 1 (ANTIQUARIUM Relic Forge)...", flush=True)
    relic_out = RelicForgeEngine(ANTIQUARIUM_ROOT, policy_get, budget, ledger).run_forge()
    _write_json(ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELIC_CATALOG.json", relic_out)

    print("[ANTIQUARIUM GENESIS] Phase 3: Running Product 2 (CHRYSOPOEIA API Arbitrage)...", flush=True)
    chry_out = ChrysopoeiaEngine(ANTIQUARIUM_ROOT, PANTOGRAPHIA_ROOT, policy_get, budget, ledger).run_arbitrage()
    _write_json(ANTIQUARIUM_ROOT / "CHRYSOPOEIA_ARBITRAGE_REPORT.json", chry_out)

    print("[ANTIQUARIUM GENESIS] Phase 4: Running Product 3 (EXOMARTYRIA Release Sentinel)...", flush=True)
    sent_out = ReleaseSentinelEngine(ANTIQUARIUM_ROOT, PANTOGRAPHIA_ROOT, policy_osv, budget, ledger).run_sentinel()
    _write_json(ANTIQUARIUM_ROOT / "EXOMARTYRIA_SENTINEL_REPORT.json", sent_out)

    print("[ANTIQUARIUM GENESIS] Phase 5: Running Sandbox Commerce, Commercial Pack Unlock & Edge Payment Verification...", flush=True)
    commerce_eng = SandboxCommerceEngine(ANTIQUARIUM_ROOT, priv_key_path, pub_key_path, ledger, runtime_dir=RUNTIME_DIR)
    comm_out = commerce_eng.run_commerce_tests_and_economics(budget.snapshot(), relic_out)
    unlock_out = commerce_eng.unlock_all_commercial_packs(relic_out, chry_out, sent_out)
    edge_chk = subprocess.run(
        ["node", str(ANTIQUARIUM_ROOT / "edge_deploy" / "test_edge_and_payments.mjs")],
        capture_output=True, text=True, timeout=15,
    )
    if edge_chk.returncode != 0 or "EDGE_AND_PAYMENTS_TEST_PASSED" not in edge_chk.stdout:
        raise RuntimeError(f"Edge payment rails test failed: {edge_chk.stderr} {edge_chk.stdout}")
    comm_out["workflow_tests"]["edge_worker_and_payment_rails_ok"] = True
    comm_out["workflow_tests"]["unlocked_skus_count"] = unlock_out["unlocked_skus"]
    _write_json(ANTIQUARIUM_ROOT / "PRODUCT_CATALOG.json", {"schema": "zkaedi.antiquarium.catalog.v1", "products": PRODUCT_CATALOG})
    _write_json(ANTIQUARIUM_ROOT / "UNIT_ECONOMICS_REPORT.json", comm_out["unit_economics"])
    _write_json(ANTIQUARIUM_ROOT / "COMMERCE_WORKFLOW_TESTS.json", comm_out["workflow_tests"])

    print("[ANTIQUARIUM GENESIS] Phase 6: Rendering AURORA DIVINITY Studio HTML...", flush=True)
    panto_univ = json.loads((PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_API_UNIVERSE.json").read_text(encoding="utf-8"))
    divinity_html = render_aurora_divinity_html({
        "ed25519_pubkey_fingerprint": ed25519_fp,
        "relic_forge": relic_out,
        "chrysopoeia": chry_out,
        "release_sentinel": sent_out,
        "commerce": comm_out,
        "pantographia_universe": panto_univ,
        "ledger_tail": ledger.entries(),
    })
    audit_ui = audit_divinity_html(divinity_html)
    if not audit_ui["zcc_ef7_compliant"]:
        raise RuntimeError(f"Aurora Divinity UI failed ZCC-EF-7 audit: {audit_ui}")
    studio_path = ANTIQUARIUM_ROOT / "AURORA_DIVINITY_STUDIO.html"
    studio_path.write_text(divinity_html, encoding="utf-8")

    # Verify Studio JS syntax via node --check
    script_body = divinity_html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    tmp_js = RUNTIME_DIR / "_divinity_check.mjs"
    tmp_js.write_text(script_body, encoding="utf-8")
    js_chk = subprocess.run(["node", "--check", str(tmp_js)], capture_output=True, text=True, timeout=10)
    tmp_js.unlink(missing_ok=True)
    if js_chk.returncode != 0:
        raise RuntimeError(f"Aurora Divinity UI JS syntax error: {js_chk.stderr}")

    print("[ANTIQUARIUM GENESIS] Phase 7: Sealing Manifest, Ed25519 Signature & SHA256SUMS...", flush=True)
    ledger_check = EvidenceLedger.verify_jsonl(ledger_path)
    manifest = {
        "schema": "zkaedi.antiquarium.release_manifest.v1",
        "generated_at": utc_now_iso(),
        "platform": "ZKAEDI PANTOGRAPHIA OMEGA — ANTIQUARIUM GENESIS",
        "version": "1.0.0",
        "commercial_mode": "SANDBOX_MODE_NO_REAL_CUSTOMERS_OR_REVENUE",
        "realized_customers": 0,
        "realized_revenue_usd": 0.0,
        "ed25519_pubkey_fingerprint": ed25519_fp,
        "museum_cc0_artifacts": len(relic_out.get("museum_cc0_artifacts") or []),
        "synthesized_svg_relics": len(relic_out.get("synthesized_relics") or []),
        "openrouter_models": (chry_out.get("openrouter_summary") or {}).get("total_models", 0),
        "arbitrage_pairs": len(chry_out.get("verified_arbitrage_pairs") or []),
        "osv_packages_checked": len(sent_out.get("osv_dependency_intelligence") or []),
        "commerce_workflow_passed": comm_out["workflow_tests"]["all_commerce_workflow_tests_passed"],
        "ledger_entries": ledger_check["count"],
        "ledger_tail_sha256": ledger_check["tail_hash"],
    }
    _write_json(ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_MANIFEST.json", manifest)

    signed_payload = {
        "catalog_sha256": _sha256_file(ANTIQUARIUM_ROOT / "PRODUCT_CATALOG.json"),
        "ledger_sha256": _sha256_file(ledger_path),
        "manifest_sha256": _sha256_file(ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_MANIFEST.json"),
        "provenance_sha256": _sha256_file(ANTIQUARIUM_ROOT / "exports" / "relic_packs" / "LICENSE_PROVENANCE.json"),
        "pubkey_fingerprint": ed25519_fp,
        "studio_sha256": _sha256_file(studio_path),
    }
    payload_bytes = canonical_json(signed_payload).encode("utf-8")
    sig_b64 = sign_ed25519_bytes(priv_key_path, payload_bytes)
    if not verify_ed25519_signature(pub_key_path, payload_bytes, sig_b64):
        raise RuntimeError("Ed25519 self-verification failed on Antiquarium release")

    _write_json(
        ANTIQUARIUM_ROOT / "ANTIQUARIUM_RELEASE_SIGNATURE.json",
        {
            "schema": "zkaedi.antiquarium.ed25519_signature.v1",
            "algorithm": "Ed25519",
            "signed_at": utc_now_iso(),
            "pubkey_file": "ANTIQUARIUM_RELEASE_PUBKEY.pem",
            "signed_payload": signed_payload,
            "signature_b64": sig_b64,
        },
    )

    sums_lines = _compute_sha256sums(ANTIQUARIUM_ROOT)
    (ANTIQUARIUM_ROOT / "SHA256SUMS").write_text("\n".join(sums_lines) + "\n", encoding="utf-8")

    print(json.dumps({
        "status": "ANTIQUARIUM_GENESIS_VERIFIED",
        "sha256sums_entries": len(sums_lines),
        "manifest": manifest,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
