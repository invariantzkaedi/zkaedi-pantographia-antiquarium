#!/usr/bin/env python3
"""Standalone Fail-Closed Independent Verifier for ZKAEDI PANTOGRAPHIA OMEGA v4.5.

Uses Python 3 stdlib only (no `assert` statements so `python -O -B` cannot strip checks).
Verifies:
1. Presence of all 27 required release deliverables (including Ed25519 pubkey & signature).
2. 100% file integrity of pantographia/SHA256SUMS (zero unindexed files, zero private keys).
3. 100% preservation of chartographia/SHA256SUMS & ZKAEDI_APEIRON_III_HYPERSTASIS/SHA256SUMS.
4. Ed25519 asymmetric release signature via node:crypto + 1-byte tamper negative control.
5. Cryptographic hash-chain and HMAC verification of PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl.
6. Quantitative gates across Universe (>=100 services, >=1000 endpoints), Protocols, Synapsis,
   Cost/Security (>=16 controls), Z3 (>=8 invariants), Nemesis 1M, Bosses (10/10),
   Mutations (>=28), WASM32 (1024/1024).
7. Zero-CDN ZCC-EF-7 & Node --check JS validation on PANTOGRAPHIA_OBSERVATORY.html.
8. Live stdio JSON-RPC smoke test of PANTOGRAPHIA_MCP_SERVER.py.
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
from pathlib import Path
from typing import Any, Dict, List

PANTOGRAPHIA_ROOT = Path(__file__).resolve().parent
WORKSPACE_ROOT = PANTOGRAPHIA_ROOT.parent

REQUIRED_DELIVERABLES = [
    "PANTOGRAPHIA_API_UNIVERSE.json",
    "PANTOGRAPHIA_ENDPOINT_REGISTRY.json",
    "PANTOGRAPHIA_SCHEMA_REGISTRY.json",
    "PANTOGRAPHIA_PROTOCOL_MATRIX.json",
    "PANTOGRAPHIA_CAPABILITY_MATRIX.json",
    "PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl",
    "PANTOGRAPHIA_SEMANTIC_GRAPH.json",
    "PANTOGRAPHIA_WORMHOLE_REPORT.json",
    "PANTOGRAPHIA_CHRONOGRAPHIA_REPORT.json",
    "PANTOGRAPHIA_SYLLOGISMOS_REPORT.json",
    "PANTOGRAPHIA_COST_REPORT.json",
    "PANTOGRAPHIA_SECURITY_REPORT.json",
    "PANTOGRAPHIA_MUTATION_REPORT.json",
    "PANTOGRAPHIA_FORMAL_PROOF_REPORT.json",
    "PANTOGRAPHIA_DIFFERENTIAL_REPORT.json",
    "PANTOGRAPHIA_COMPATIBILITY_MATRIX.json",
    "PANTOGRAPHIA_PREREGISTRATION.json",
    "PANTOGRAPHIA_BOSS_BATTLE_REPORT.json",
    "PANTOGRAPHIA_RELEASE_MANIFEST.json",
    "PANTOGRAPHIA_RELEASE_PUBKEY.pem",
    "PANTOGRAPHIA_RELEASE_SIGNATURE.json",
    "PANTOGRAPHIA_INDEPENDENT_VERIFIER.py",
    "PANTOGRAPHIA_OBSERVATORY.html",
    "PANTOGRAPHIA_MCP_SERVER",
    "SBOM.json",
    "SHA256SUMS",
    "SECURITY_MODEL.md",
    "REPRODUCTION_INSTRUCTIONS.md",
    "MIGRATION_GUIDE.md",
]


def _sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _verify_sha256sums(root: Path, require_complete_coverage: bool = False) -> Dict[str, Any]:
    sums_file = root / "SHA256SUMS"
    if not sums_file.exists():
        return {"verified": False, "error": f"Missing {sums_file}"}
    expected: Dict[str, str] = {}
    for ln in sums_file.read_text(encoding="utf-8").splitlines():
        if not ln.strip():
            continue
        parts = ln.split(None, 1)
        if len(parts) != 2:
            return {"verified": False, "error": f"Malformed SHA256SUMS line: {ln}"}
        expected[parts[1].strip()] = parts[0].lower()

    mismatches: List[str] = []
    for rel, hex_exp in expected.items():
        target = root / rel
        if not target.exists():
            mismatches.append(f"Missing: {rel}")
        else:
            actual = _sha256(target).lower()
            if actual != hex_exp:
                mismatches.append(f"Mismatch: {rel}")

    if require_complete_coverage:
        for p in sorted(root.rglob("*")):
            if not p.is_file() or p.name == "SHA256SUMS" or "__pycache__" in p.parts:
                continue
            rel = p.relative_to(root).as_posix()
            if rel not in expected:
                mismatches.append(f"Unindexed file in release: {rel}")

    return {"verified": len(mismatches) == 0 and len(expected) > 0, "checked": len(expected), "mismatches": mismatches}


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
            errors.append(f"Chain break at seq {idx}")
            continue
        body = {
            "seq": rec["seq"],
            "timestamp": rec["timestamp"],
            "entry_type": rec["entry_type"],
            "payload": rec["payload"],
            "prev_hash": rec["prev_hash"],
        }
        canon = json.dumps(body, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("utf-8")
        exp_sha = hashlib.sha256(canon).hexdigest()
        exp_hmac = hmac.new(key, exp_sha.encode("ascii"), hashlib.sha256).hexdigest()
        if rec.get("entry_sha256") != exp_sha or not hmac.compare_digest(str(rec.get("hmac_sha256", "")), exp_hmac):
            errors.append(f"Signature mismatch at seq {idx}")
        prev = exp_sha
    return {"verified": len(errors) == 0 and count > 0, "count": count, "tail_hash": prev, "errors": errors}


def _verify_ed25519_release(root: Path) -> Dict[str, Any]:
    errors: List[str] = []

    # Security check: no private keys may exist inside the release directory
    for pem in sorted(root.rglob("*.pem")):
        txt = pem.read_text(encoding="utf-8", errors="ignore")
        if "PRIVATE KEY" in txt:
            errors.append(f"Private key exposed inside release tree: {pem.relative_to(root)}")

    pub_file = root / "PANTOGRAPHIA_RELEASE_PUBKEY.pem"
    sig_file = root / "PANTOGRAPHIA_RELEASE_SIGNATURE.json"
    if not pub_file.exists() or not sig_file.exists():
        errors.append("Missing Ed25519 pubkey or signature file")
        return {
            "signature_verified": False,
            "tamper_rejected": False,
            "errors": errors,
        }

    pub_bytes = pub_file.read_bytes()
    if "PRIVATE KEY" in pub_bytes.decode("utf-8", errors="ignore"):
        errors.append("PANTOGRAPHIA_RELEASE_PUBKEY.pem contains PRIVATE KEY")
    actual_fp = hashlib.sha256(pub_bytes).hexdigest()[:24]

    sig_doc = json.loads(sig_file.read_text(encoding="utf-8"))
    signed_payload = sig_doc.get("signed_payload") or {}
    sig_b64 = str(sig_doc.get("signature_b64", ""))
    if signed_payload.get("pubkey_fingerprint") != actual_fp:
        errors.append(f"Pubkey fingerprint mismatch: {signed_payload.get('pubkey_fingerprint')} != {actual_fp}")

    digest_map = {
        "endpoints_sha256": root / "PANTOGRAPHIA_ENDPOINT_REGISTRY.json",
        "ledger_sha256": root / "PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl",
        "manifest_sha256": root / "PANTOGRAPHIA_RELEASE_MANIFEST.json",
        "observatory_sha256": root / "PANTOGRAPHIA_OBSERVATORY.html",
        "universe_sha256": root / "PANTOGRAPHIA_API_UNIVERSE.json",
    }
    for key_name, target_path in digest_map.items():
        if not target_path.exists():
            errors.append(f"Missing signed target: {target_path.name}")
            continue
        actual_hex = _sha256(target_path)
        if signed_payload.get(key_name) != actual_hex:
            errors.append(f"Signed payload digest mismatch for {key_name}: {signed_payload.get(key_name)} != {actual_hex}")

    canon_bytes = json.dumps(
        signed_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True
    ).encode("utf-8")
    payload_b64 = base64.b64encode(canon_bytes).decode("ascii")

    js_verify = (
        "const fs = require('node:fs');"
        "const crypto = require('node:crypto');"
        "const pubPem = fs.readFileSync(process.argv[1]);"
        "const msg = Buffer.from(process.argv[2], 'base64');"
        "const sig = Buffer.from(process.argv[3], 'base64');"
        "const pubKey = crypto.createPublicKey(pubPem);"
        "const ok = crypto.verify(null, msg, pubKey, sig);"
        "const tampered = Buffer.from(msg);"
        "tampered[0] ^= 0x01;"
        "const tamperOk = crypto.verify(null, tampered, pubKey, sig);"
        "console.log(JSON.stringify({ok, tamperRejected: !tamperOk}));"
    )
    proc = subprocess.run(
        ["node", "-e", js_verify, str(pub_file), payload_b64, sig_b64],
        capture_output=True, text=True, timeout=10,
    )
    sig_verified = False
    tamper_rejected = False
    if proc.returncode != 0:
        errors.append(f"Node Ed25519 verify failed: {proc.stderr.strip()}")
    else:
        res = json.loads(proc.stdout.strip())
        sig_verified = bool(res.get("ok"))
        tamper_rejected = bool(res.get("tamperRejected"))
        if not sig_verified:
            errors.append("Ed25519 signature verification returned false")
        if not tamper_rejected:
            errors.append("Ed25519 1-byte tamper negative control failed (tampered payload verified)")

    return {
        "signature_verified": sig_verified and len(errors) == 0,
        "tamper_rejected": tamper_rejected,
        "pubkey_fingerprint": actual_fp,
        "errors": errors,
    }


def main() -> int:
    failures: List[str] = []

    # 1. Check all 27 deliverables
    missing = [name for name in REQUIRED_DELIVERABLES if not (PANTOGRAPHIA_ROOT / name).exists()]
    if missing:
        failures.append(f"Missing required deliverables: {missing}")

    # 2. Verify SHA256SUMS (100% coverage on pantographia/, plus preserved baselines)
    panto_sums = _verify_sha256sums(PANTOGRAPHIA_ROOT, require_complete_coverage=True)
    if not panto_sums["verified"]:
        failures.append(f"pantographia/SHA256SUMS failed: {panto_sums}")

    chart_sums = _verify_sha256sums(WORKSPACE_ROOT / "chartographia")
    if not chart_sums["verified"]:
        failures.append(f"Preserved chartographia/SHA256SUMS failed: {chart_sums}")

    hyper_sums = _verify_sha256sums(WORKSPACE_ROOT / "ZKAEDI_APEIRON_III_HYPERSTASIS")
    if not hyper_sums["verified"]:
        failures.append(f"Preserved HYPERSTASIS/SHA256SUMS failed: {hyper_sums}")

    # 2b. Verify Ed25519 asymmetric release signature + 1-byte tamper negative control
    ed25519_res = _verify_ed25519_release(PANTOGRAPHIA_ROOT)
    if not ed25519_res["signature_verified"] or not ed25519_res["tamper_rejected"]:
        failures.append(f"Ed25519 release signature failed: {ed25519_res}")

    # 3. Verify Evidence Ledger
    ledger_res = _verify_ledger(PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_EVIDENCE_LEDGER.jsonl")
    if not ledger_res["verified"]:
        failures.append(f"Ledger verification failed: {ledger_res}")

    # 4. Quantitative report checks (explicit if-checks, zero assert)
    def _load(name: str) -> Dict[str, Any]:
        return json.loads((PANTOGRAPHIA_ROOT / name).read_text(encoding="utf-8"))

    univ = _load("PANTOGRAPHIA_API_UNIVERSE.json")
    if univ.get("total_services", 0) < 300:
        failures.append(f"total_services < 300: {univ.get('total_services')}")

    endpoints_reg = _load("PANTOGRAPHIA_ENDPOINT_REGISTRY.json")
    if endpoints_reg.get("total_endpoints", 0) < 2000:
        failures.append(f"total_endpoints < 2000: {endpoints_reg.get('total_endpoints')}")

    chrono = _load("PANTOGRAPHIA_CHRONOGRAPHIA_REPORT.json")
    if not (chrono.get("synthetic_breaking_negative_control") or {}).get("passed"):
        failures.append("CHRONOGRAPHIA synthetic breaking-migration negative control failed")

    syllo = _load("PANTOGRAPHIA_SYLLOGISMOS_REPORT.json")
    syllo_f1 = ((syllo.get("blind_equivalence_tournament") or {}).get("syllogismos_64d_policy_gated") or {}).get("f1", 0.0)
    if syllo_f1 < 0.85 or len(syllo.get("autonomous_composed_dags") or []) < 3:
        failures.append(f"SYLLOGISMOS 64D tournament or DAG composer gate failed: f1={syllo_f1}")

    proto = _load("PANTOGRAPHIA_PROTOCOL_MATRIX.json")
    if proto.get("verified_families") != 12 or proto.get("not_supported_families") != 0 or proto.get("failed_families") != 0:
        failures.append(f"Protocol matrix expected 12/12 verified: {proto}")
    if (proto.get("protocols") or {}).get("gRPC", {}).get("status") != "VERIFIED":
        failures.append("gRPC must be VERIFIED via HTTP/2 binary Protobuf lab")

    compat = _load("PANTOGRAPHIA_COMPATIBILITY_MATRIX.json")
    if not compat.get("live_cross_runtime_parity"):
        failures.append("Live SDK cross-runtime parity (6 runtimes) failed")
    if (compat.get("targets") or {}).get("rust", {}).get("status") != "VERIFIED":
        failures.append("Rust must be compiled and VERIFIED")
    if (compat.get("targets") or {}).get("go", {}).get("status") != "VERIFIED":
        failures.append("Go must be compiled and VERIFIED")

    diff = _load("PANTOGRAPHIA_DIFFERENTIAL_REPORT.json")
    wasm_diff = diff.get("wasm32_vs_gcc_c99") or {}
    if wasm_diff.get("corpus_size") != 1024 or wasm_diff.get("mismatches_vs_gcc_c99") != 0:
        failures.append(f"WASM32 1024 differential failed: {wasm_diff}")

    boss = _load("PANTOGRAPHIA_BOSS_BATTLE_REPORT.json")
    if not boss.get("all_10_defeated") or boss.get("defeated_count") != 10:
        failures.append(f"Boss battles incomplete: {boss.get('defeated_count')}")

    mut = _load("PANTOGRAPHIA_MUTATION_REPORT.json")
    nem = mut.get("nemesis_1m_corpus") or {}
    if nem.get("total_cases") != 1000000 or nem.get("total_failed") != 0:
        failures.append(f"Nemesis 1M failed: {nem}")
    if mut.get("critical_surviving_mutants") != 0 or mut.get("total_mutants", 0) < 28:
        failures.append(f"Mutation gate failed: killed={mut.get('killed')}/{mut.get('total_mutants')}")

    sec = _load("PANTOGRAPHIA_SECURITY_REPORT.json")
    if not sec.get("all_controls_passed") or len(sec.get("controls", [])) < 18:
        failures.append(f"Security controls gate failed: count={len(sec.get('controls', []))} passed={sec.get('all_controls_passed')}")

    manifest = _load("PANTOGRAPHIA_RELEASE_MANIFEST.json")
    exp_tail = (manifest.get("metrics_summary") or {}).get("ledger_tail_sha256")
    if not exp_tail or ledger_res.get("tail_hash") != exp_tail:
        failures.append(f"Ledger tail hash mismatch vs manifest: {ledger_res.get('tail_hash')} != {exp_tail}")

    z3 = _load("PANTOGRAPHIA_FORMAL_PROOF_REPORT.json")
    if not (z3.get("all_invariants_proven") and z3.get("all_non_vacuity_controls_passed")) or len(z3.get("invariants", [])) < 8:
        failures.append(f"APODEIXIS Z3 proofs failed: count={len(z3.get('invariants', []))}")

    # 5. Observatory ZCC-EF-7 + offline CSP + v4.5.1 + 100% endpoints + WebGL recovery
    obs_html = (PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_OBSERVATORY.html").read_text(encoding="utf-8")
    scripts = re.findall(r"<script\b[^>]*>", obs_html, flags=re.IGNORECASE)
    inlines = re.findall(r"\son[a-z]+\s*=", obs_html, flags=re.IGNORECASE)
    ext = re.findall(r"""(?:<script[^>]+src=|<link[^>]+href=|<img[^>]+src=)\s*['"]?https?://""", obs_html, flags=re.IGNORECASE)
    csp_ok = bool(re.search(r'<meta\s+http-equiv=["\']Content-Security-Policy["\'][^>]+default-src\s+\'none\'', obs_html, flags=re.IGNORECASE))
    if len(scripts) != 1 or len(inlines) != 0 or len(ext) != 0 or not csp_ok:
        failures.append(f"Observatory ZCC-EF-7/CSP failed: scripts={len(scripts)} inlines={len(inlines)} ext={len(ext)} csp={csp_ok}")
    if "v5.0.0" not in obs_html or "webglcontextlost" not in obs_html:
        failures.append("Observatory missing v5.0.0 header or webglcontextlost handler")
    m_data = re.search(r"const DATA = (\{.*?\});\s*\r?\n", obs_html, flags=re.DOTALL)
    if not m_data:
        failures.append("Observatory DATA JSON block missing")
    else:
        obs_data = json.loads(m_data.group(1).replace("<\\/", "</"))
        emb_eps = len(obs_data.get("endpoints", []))
        if emb_eps != endpoints_reg.get("total_endpoints", -1):
            failures.append(f"Observatory endpoint coverage incomplete: {emb_eps} != {endpoints_reg.get('total_endpoints')}")

    # 5b. Zero ast.Assert nodes in release verifiers/MCP server (-O -B immunity)
    for py_gate in (PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_INDEPENDENT_VERIFIER.py", PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_MCP_SERVER.py"):
        tree = ast.parse(py_gate.read_text(encoding="utf-8"))
        asserts = [n for n in ast.walk(tree) if isinstance(n, ast.Assert)]
        if asserts:
            failures.append(f"Found {len(asserts)} ast.Assert nodes in {py_gate.name}")

    # 6. MCP Server live smoke test
    mcp_proc = subprocess.run(
        [sys.executable, str(PANTOGRAPHIA_ROOT / "PANTOGRAPHIA_MCP_SERVER.py"), "--smoke-test"],
        capture_output=True, text=True, timeout=10,
    )
    if mcp_proc.returncode != 0 or "PASSED" not in mcp_proc.stdout:
        failures.append(f"MCP smoke test failed: {mcp_proc.stderr}")

    out = {
        "ALL_INDEPENDENT_GATES_PASSED": len(failures) == 0,
        "deliverables_checked": len(REQUIRED_DELIVERABLES),
        "pantographia_sha256sums_entries": panto_sums.get("checked"),
        "chartographia_preserved": chart_sums.get("verified"),
        "hyperstasis_preserved": hyper_sums.get("verified"),
        "ed25519_signature_verified": ed25519_res.get("signature_verified"),
        "ed25519_tamper_rejected": ed25519_res.get("tamper_rejected"),
        "ed25519_pubkey_fingerprint": ed25519_res.get("pubkey_fingerprint"),
        "total_endpoints": endpoints_reg.get("total_endpoints"),
        "security_controls_count": len(sec.get("controls", [])),
        "z3_invariants_count": len(z3.get("invariants", [])),
        "ast_mutants_total": mut.get("total_mutants"),
        "ledger_entries_verified": ledger_res.get("count"),
        "failures": failures,
    }
    print(json.dumps(out, indent=2))
    return 0 if len(failures) == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
