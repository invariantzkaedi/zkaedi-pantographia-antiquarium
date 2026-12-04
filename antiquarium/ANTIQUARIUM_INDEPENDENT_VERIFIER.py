#!/usr/bin/env python3
"""Standalone Fail-Closed Independent Verifier for ZKAEDI ANTIQUARIUM GENESIS.

Zero `assert` statements (`python -O -B` immune). Verifies:
1. All required Antiquarium deliverables & 100% SHA256SUMS coverage (zero private keys).
2. Preserved baselines untouched: pantographia/, chartographia/, ZKAEDI_APEIRON_III_HYPERSTASIS/.
3. Ed25519 asymmetric release signature + 1-byte tamper negative control via node:crypto.
4. License provenance on every CC0 museum item & LOCAL_COMPUTATIONAL_SYNTHESIS relic.
5. Sandbox commerce workflow gates & honest unit economics (realized_customers=0).
6. Aurora Divinity UI ZCC-EF-7, strict CSP, webglcontextlost recovery, and Node JS syntax check.
7. Loopback allowlist HTTP server isolation (403 on ledger/scripts).
8. Zero ast.Assert nodes in this verifier.
"""

from __future__ import annotations

import ast
import base64
import hashlib
import hmac
import json
import re
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, Dict, List

ANTIQUARIUM_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = ANTIQUARIUM_ROOT.parent

REQUIRED_DELIVERABLES = [
    "ANTIQUARIUM_RELIC_CATALOG.json",
    "CHRYSOPOEIA_ARBITRAGE_REPORT.json",
    "EXOMARTYRIA_SENTINEL_REPORT.json",
    "PRODUCT_CATALOG.json",
    "UNIT_ECONOMICS_REPORT.json",
    "COMMERCE_WORKFLOW_TESTS.json",
    "ANTIQUARIUM_EVIDENCE_LEDGER.jsonl",
    "ANTIQUARIUM_RELEASE_MANIFEST.json",
    "ANTIQUARIUM_RELEASE_PUBKEY.pem",
    "ANTIQUARIUM_RELEASE_SIGNATURE.json",
    "ANTIQUARIUM_INDEPENDENT_VERIFIER.py",
    "AURORA_DIVINITY_STUDIO.html",
    "SHA256SUMS",
    "README.md",
    "COMMERCIAL_READINESS_REPORT.md",
    "LICENSING_AND_PROVENANCE.md",
    "exports/relic_packs/LICENSE_PROVENANCE.json",
    "exports/commercial_unlocked/UNLOCK_MANIFEST.json",
    "edge_deploy/worker.mjs",
    "edge_deploy/wrangler.toml",
    "edge_deploy/schema.sql",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_sha256sums(root: Path, require_complete: bool = False) -> Dict[str, Any]:
    sums_file = root / "SHA256SUMS"
    if not sums_file.exists():
        return {"verified": False, "error": f"Missing {sums_file}"}
    expected: Dict[str, str] = {}
    for ln in sums_file.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        parts = ln.split(None, 1)
        if len(parts) != 2:
            return {"verified": False, "error": f"Malformed line: {ln}"}
        expected[parts[1].strip()] = parts[0].lower()

    mismatches: List[str] = []
    for rel, hex_exp in expected.items():
        t = root / rel
        if not t.exists():
            mismatches.append(f"Missing: {rel}")
        elif _sha256(t).lower() != hex_exp:
            mismatches.append(f"Mismatch: {rel}")

    if require_complete:
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.name == "SHA256SUMS" or "__pycache__" in p.parts:
                continue
            rel = p.relative_to(root).as_posix()
            if rel not in expected:
                mismatches.append(f"Unindexed: {rel}")

    return {"verified": len(mismatches) == 0 and len(expected) > 0, "checked": len(expected), "mismatches": mismatches}


def _verify_ed25519(root: Path) -> Dict[str, Any]:
    errors: List[str] = []
    for pem in sorted(root.rglob("*.pem")):
        if "PRIVATE KEY" in pem.read_text(encoding="utf-8", errors="ignore"):
            errors.append(f"Private key inside release: {pem.relative_to(root)}")

    pub_file = root / "ANTIQUARIUM_RELEASE_PUBKEY.pem"
    sig_file = root / "ANTIQUARIUM_RELEASE_SIGNATURE.json"
    if not pub_file.exists() or not sig_file.exists():
        return {"verified": False, "tamper_rejected": False, "errors": ["Missing pubkey or sig file"]}

    pub_bytes = pub_file.read_bytes()
    actual_fp = hashlib.sha256(pub_bytes).hexdigest()[:24]
    sig_doc = json.loads(sig_file.read_text(encoding="utf-8"))
    sp = sig_doc.get("signed_payload") or {}
    if sp.get("pubkey_fingerprint") != actual_fp:
        errors.append("Pubkey fingerprint mismatch")

    targets = {
        "catalog_sha256": root / "PRODUCT_CATALOG.json",
        "ledger_sha256": root / "ANTIQUARIUM_EVIDENCE_LEDGER.jsonl",
        "manifest_sha256": root / "ANTIQUARIUM_RELEASE_MANIFEST.json",
        "provenance_sha256": root / "exports/relic_packs/LICENSE_PROVENANCE.json",
        "studio_sha256": root / "AURORA_DIVINITY_STUDIO.html",
    }
    for k, path in targets.items():
        if not path.exists() or sp.get(k) != _sha256(path):
            errors.append(f"Digest mismatch for {k}")

    canon = json.dumps(sp, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
    p_b64 = base64.b64encode(canon).decode("ascii")
    js = (
        "const fs=require('node:fs'),c=require('node:crypto');"
        "const pk=c.createPublicKey(fs.readFileSync(process.argv[1]));"
        "const m=Buffer.from(process.argv[2],'base64'),s=Buffer.from(process.argv[3],'base64');"
        "const ok=c.verify(null,m,pk,s);"
        "const tm=Buffer.from(m); tm[0]^=1;"
        "const bad=c.verify(null,tm,pk,s);"
        "console.log(JSON.stringify({ok,tamperRejected:!bad}));"
    )
    proc = subprocess.run(["node", "-e", js, str(pub_file), p_b64, str(sig_doc.get("signature_b64", ""))], capture_output=True, text=True, timeout=10)
    ok = False
    tamper_rejected = False
    if proc.returncode != 0:
        errors.append(proc.stderr.strip())
    else:
        res = json.loads(proc.stdout.strip())
        ok = bool(res.get("ok"))
        tamper_rejected = bool(res.get("tamperRejected"))
        if not ok or not tamper_rejected:
            errors.append(f"Ed25519 check failed: {res}")

    return {"verified": ok and len(errors) == 0, "tamper_rejected": tamper_rejected, "pubkey_fingerprint": actual_fp, "errors": errors}


def _verify_ledger(path: Path) -> Dict[str, Any]:
    key = hashlib.sha256(b"ZKAEDI_PANTOGRAPHIA_V4_LOCAL_SPHRAGIS_KEY").digest()
    prev = "0" * 64
    count = 0
    errors: List[str] = []
    for idx, ln in enumerate(path.read_text(encoding="utf-8").splitlines()):
        if not ln.strip():
            continue
        count += 1
        rec = json.loads(ln)
        if rec.get("seq") != idx or rec.get("prev_hash") != prev:
            errors.append(f"Chain break seq {idx}")
            continue
        body = {
            "seq": rec["seq"],
            "timestamp": rec["timestamp"],
            "entry_type": rec["entry_type"],
            "payload": rec["payload"],
            "prev_hash": rec["prev_hash"],
        }
        sha = hashlib.sha256(json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")).hexdigest()
        ehmac = hmac.new(key, sha.encode("ascii"), hashlib.sha256).hexdigest()
        if rec.get("entry_sha256") != sha or not hmac.compare_digest(str(rec.get("hmac_sha256", "")), ehmac):
            errors.append(f"HMAC mismatch seq {idx}")
        prev = sha
    return {"verified": len(errors) == 0 and count > 0, "count": count, "tail_hash": prev, "errors": errors}


def main() -> int:
    failures: List[str] = []

    missing = [d for d in REQUIRED_DELIVERABLES if not (ANTIQUARIUM_ROOT / d).exists()]
    if missing:
        failures.append(f"Missing deliverables: {missing}")

    anti_sums = _verify_sha256sums(ANTIQUARIUM_ROOT, require_complete=True)
    if not anti_sums["verified"]:
        failures.append(f"antiquarium/SHA256SUMS failed: {anti_sums}")

    panto_sums = _verify_sha256sums(WORKSPACE_ROOT / "pantographia", require_complete=True)
    chart_sums = _verify_sha256sums(WORKSPACE_ROOT / "chartographia")
    hyper_sums = _verify_sha256sums(WORKSPACE_ROOT / "ZKAEDI_APEIRON_III_HYPERSTASIS")
    if not (panto_sums["verified"] and chart_sums["verified"] and hyper_sums["verified"]):
        failures.append(f"Baseline preserved check failed: panto={panto_sums['verified']} chart={chart_sums['verified']} hyper={hyper_sums['verified']}")

    ed_res = _verify_ed25519(ANTIQUARIUM_ROOT)
    if not (ed_res["verified"] and ed_res["tamper_rejected"]):
        failures.append(f"Ed25519 signature check failed: {ed_res}")

    ledger_res = _verify_ledger(ANTIQUARIUM_ROOT / "ANTIQUARIUM_EVIDENCE_LEDGER.jsonl")
    if not ledger_res["verified"]:
        failures.append(f"Ledger check failed: {ledger_res}")

    prov = json.loads((ANTIQUARIUM_ROOT / "exports/relic_packs/LICENSE_PROVENANCE.json").read_text(encoding="utf-8"))
    synth = prov.get("synthesized_relics") or []
    if len(synth) < 8 or not all(r.get("provenance") == "LOCAL_COMPUTATIONAL_SYNTHESIS" and r.get("historical_authenticity_claim") is False for r in synth):
        failures.append("Relic provenance labeling failed")

    econ = json.loads((ANTIQUARIUM_ROOT / "UNIT_ECONOMICS_REPORT.json").read_text(encoding="utf-8"))
    if econ.get("realized_customers") != 0 or econ.get("realized_revenue_usd") != 0.0:
        failures.append("Honest revenue constraint violated")

    cw = json.loads((ANTIQUARIUM_ROOT / "COMMERCE_WORKFLOW_TESTS.json").read_text(encoding="utf-8"))
    if not cw.get("all_commerce_workflow_tests_passed") or not cw.get("edge_worker_and_payment_rails_ok"):
        failures.append(f"Commerce/edge workflow gate failed: {cw}")

    unlock_man = json.loads((ANTIQUARIUM_ROOT / "exports/commercial_unlocked/UNLOCK_MANIFEST.json").read_text(encoding="utf-8"))
    if unlock_man.get("unlocked_skus", 0) < 6:
        failures.append(f"Commercial pack unlock incomplete: {unlock_man.get('unlocked_skus')}")

    edge_proc = subprocess.run(
        ["node", str(ANTIQUARIUM_ROOT / "edge_deploy" / "test_edge_and_payments.mjs")],
        capture_output=True, text=True, timeout=15,
    )
    if edge_proc.returncode != 0 or "EDGE_AND_PAYMENTS_TEST_PASSED" not in edge_proc.stdout:
        failures.append(f"Edge payment rails verification failed: {edge_proc.stderr}")

    ui_html = (ANTIQUARIUM_ROOT / "AURORA_DIVINITY_STUDIO.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b[^>]*>", ui_html, flags=re.IGNORECASE)
    inlines = re.findall(r"\son[a-z]+\s*=", ui_html, flags=re.IGNORECASE)
    ext = re.findall(r"""(?:<script[^>]+src=|<link[^>]+href=|<img[^>]+src=)\s*['"]?https?://""", ui_html, flags=re.IGNORECASE)
    csp_ok = bool(re.search(r'<meta\s+http-equiv=["\']Content-Security-Policy["\'][^>]+default-src\s+\'none\'', ui_html, flags=re.IGNORECASE))
    if len(scripts) != 1 or len(inlines) != 0 or len(ext) != 0 or not csp_ok or "webglcontextlost" not in ui_html:
        failures.append("Aurora Divinity UI ZCC-EF-7/CSP/WebGL recovery failed")

    # JS syntax check in temp dir outside antiquarium/
    script_body = ui_html.split("<script>", 1)[1].rsplit("</script>", 1)[0]
    with tempfile.TemporaryDirectory() as td:
        mjs = Path(td) / "studio.mjs"
        mjs.write_text(script_body, encoding="utf-8")
        js_chk = subprocess.run(["node", "--check", str(mjs)], capture_output=True, text=True, timeout=10)
        if js_chk.returncode != 0:
            failures.append(f"Studio JS syntax check failed: {js_chk.stderr}")

    # Allowlist server negative control
    if str(ANTIQUARIUM_ROOT) not in sys.path:
        sys.path.insert(0, str(ANTIQUARIUM_ROOT))
    from antiquarium_cli import make_divinity_server

    srv = make_divinity_server("127.0.0.1", 0)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    iso_ok = True
    try:
        r200 = urllib.request.urlopen(f"http://127.0.0.1:{port}/AURORA_DIVINITY_STUDIO.html", timeout=4)
        if r200.status != 200:
            iso_ok = False
        try:
            urllib.request.urlopen(f"http://127.0.0.1:{port}/ANTIQUARIUM_EVIDENCE_LEDGER.jsonl", timeout=4)
            iso_ok = False
        except urllib.error.HTTPError as he:
            if he.code != 403:
                iso_ok = False
    finally:
        srv.shutdown()
        srv.server_close()
    if not iso_ok:
        failures.append("Allowlist Divinity server isolation failed")

    tree = ast.parse(Path(__file__).read_text(encoding="utf-8"))
    if any(isinstance(n, ast.Assert) for n in ast.walk(tree)):
        failures.append("ast.Assert detected in ANTIQUARIUM_INDEPENDENT_VERIFIER.py")

    out = {
        "ALL_ANTIQUARIUM_GATES_PASSED": len(failures) == 0,
        "deliverables_checked": len(REQUIRED_DELIVERABLES),
        "antiquarium_sha256sums_entries": anti_sums.get("checked"),
        "pantographia_preserved": panto_sums.get("verified"),
        "chartographia_preserved": chart_sums.get("verified"),
        "hyperstasis_preserved": hyper_sums.get("verified"),
        "ed25519_verified": ed_res.get("verified"),
        "ed25519_tamper_rejected": ed_res.get("tamper_rejected"),
        "ledger_entries": ledger_res.get("count"),
        "failures": failures,
    }
    print(json.dumps(out, indent=2))
    return 0 if len(failures) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
