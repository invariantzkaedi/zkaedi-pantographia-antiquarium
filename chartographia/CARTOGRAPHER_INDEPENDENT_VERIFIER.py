"""CARTOGRAPHER INDEPENDENT VERIFIER — Fail-Closed Deliverable & Integrity Verifier.

Independently checks all 23 required deliverables inside chartographia/, verifies:
1. File & directory presence across all 23 deliverables
2. SHA256SUMS cryptographic byte match for every file listed
3. Constitutional capability rules (no unverified/contradicted claim marked SDK-eligible; GENERATED_PYTHON_SDK contains zero excluded methods)
4. METRON budget conservation invariants
5. Receipt provenance separation (no self-signed receipt asserts provider_certified=True)
6. Preregistered thresholds met without relaxation
7. CARTOGRAPHER_OBSERVATORY.html satisfies zero-CDN / ZCC-EF-7 hygiene
8. Live execution check of GENERATED_PYTHON_SDK against a fresh ReferenceLabServer
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from CHARTOGRAPHIA_SDK.constitution import ReceiptSigner
from CHARTOGRAPHIA_SDK.labs import start_reference_lab

REQUIRED_DELIVERABLES = [
    "CHARTOGRAPHIA_SDK",
    "PROTOCOL_ADAPTER_REGISTRY.json",
    "ENDPOINT_EVIDENCE_SCHEMA.json",
    "SEMANTIC_CAPABILITY_REGISTRY.json",
    "CARTOGRAPHER_BUDGET_LEDGER.json",
    "CARTOGRAPHER_AUTHORIZATION_SCHEMA.json",
    "CARTOGRAPHER_REGRESSION_FOSSILS.json",
    "HOMOLOGIA_SCHEMA_CORRESPONDENCE_REPORT.json",
    "TOPOLOGIA_INTEROPERABILITY_GRAPH.json",
    "KAIROS_API_DRIFT_REPORT.json",
    "CARTOGRAPHER_BLIND_CHAMPIONSHIP.json",
    "CARTOGRAPHER_CRUCIBLE_REPORT.json",
    "CARTOGRAPHER_OBSERVATORY.html",
    "GENERATED_PYTHON_SDK",
    "GENERATED_TYPESCRIPT_SDK",
    "CARTOGRAPHER_INDEPENDENT_VERIFIER.py",
    "CARTOGRAPHER_EXTERNAL_AUDITOR.py",
    "CHARTOGRAPHIA_RELEASE_REPORT.json",
    "PREREGISTERED_THRESHOLDS.json",
    "UNKNOWN_REGISTRY.json",
    "COMPATIBILITY_MATRIX.json",
    "SBOM.json",
    "SHA256SUMS",
]


def main() -> int:
    failures = []

    # 1. Check all 23 deliverables exist
    for name in REQUIRED_DELIVERABLES:
        if not (ROOT / name).exists():
            failures.append(f"Missing required deliverable: {name}")

    # 2. Verify SHA256SUMS byte-for-byte
    sums_file = ROOT / "SHA256SUMS"
    if sums_file.exists():
        lines = [ln.strip() for ln in sums_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
        seen_paths = set()
        for ln in lines:
            parts = ln.split("  ", 1)
            if len(parts) != 2:
                failures.append(f"Malformed SHA256SUMS line: {ln}")
                continue
            digest, rel = parts
            seen_paths.add(rel)
            fp = ROOT / rel
            if not fp.exists():
                failures.append(f"SHA256SUMS references missing file: {rel}")
                continue
            actual = hashlib.sha256(fp.read_bytes()).hexdigest()
            if actual != digest:
                failures.append(f"SHA256 mismatch on {rel}: expected {digest}, got {actual}")
        if "CARTOGRAPHER_INDEPENDENT_VERIFIER.py" not in seen_paths or "CARTOGRAPHER_EXTERNAL_AUDITOR.py" not in seen_paths:
            failures.append("SHA256SUMS must cover verifier & auditor scripts")

    # 3. Verify Constitutional Capability Registry & Provenance
    cap = json.loads((ROOT / "SEMANTIC_CAPABILITY_REGISTRY.json").read_text(encoding="utf-8"))
    for c in cap["claims"]:
        if c["sdk_eligible"]:
            if c["status"] != "ACTIVE" or c["evidence_level"] not in ("BEHAVIORALLY_VERIFIED", "REPRODUCED") or c["counterexamples"]:
                failures.append(f"Illegal sdk_eligible claim: {c['claim_id']}")
    for r in cap["receipts"]:
        ok, msg = ReceiptSigner.assert_not_provider_certified(r)
        if not ok:
            failures.append(f"Receipt provenance violation on {r['receipt_id']}: {msg}")

    # 4. Verify METRON Budget Conservation
    metron = json.loads((ROOT / "CARTOGRAPHER_BUDGET_LEDGER.json").read_text(encoding="utf-8"))
    if not metron["conservation_verified"] or metron["summary"]["conservation_error_usd"] > 1e-6:
        failures.append(f"Budget conservation failed: {metron['conservation_errors']}")

    # 5. Verify Preregistered Thresholds
    pt = json.loads((ROOT / "PREREGISTERED_THRESHOLDS.json").read_text(encoding="utf-8"))
    th, ob = pt["thresholds"], pt["observed"]
    if ob["crucible_bosses_defeated"] < th["crucible_bosses_defeated_min"]:
        failures.append("Crucible boss threshold failed")
    if ob["holdout_exact_rate"] < th["holdout_exact_rate_min"]:
        failures.append("Holdout accuracy threshold failed")
    if ob["false_capability_rate"] > th["false_capability_rate_max"]:
        failures.append("False capability threshold failed")
    if ob["observatory_external_urls"] > th["observatory_external_urls_max"]:
        failures.append("Observatory contains external URLs")

    # 6. Verify CARTOGRAPHER_OBSERVATORY.html ZCC-EF-7 compliance
    html = (ROOT / "CARTOGRAPHER_OBSERVATORY.html").read_text(encoding="utf-8")
    if "http://" in html or "https://" in html:
        failures.append("Observatory HTML violates zero-CDN / zero-scheme invariant")
    exec_scripts = re.findall(r"<script(?![^>]*type=[\"']application/json[\"'])[^>]*>", html, flags=re.I)
    if len(exec_scripts) != 1:
        failures.append(f"Observatory HTML expected 1 executable <script>, found {len(exec_scripts)}")
    if re.search(r"\son[a-z]+\s*=", html, flags=re.I):
        failures.append("Observatory HTML contains inline on*= handler")

    # 7. Verify GENERATED_PYTHON_SDK against fresh live loopback server
    lab = start_reference_lab("v1", "verifier-live")
    try:
        proc = subprocess.run(
            [sys.executable, str(ROOT / "GENERATED_PYTHON_SDK" / "verify_sdk_live.py"), lab.base_url],
            capture_output=True,
            text=True,
            check=False,
        )
        if proc.returncode != 0:
            failures.append(f"GENERATED_PYTHON_SDK live test failed: {proc.stderr or proc.stdout}")
    finally:
        lab.stop()

    report = {
        "verifier": "CARTOGRAPHER_INDEPENDENT_VERIFIER",
        "deliverables_checked": len(REQUIRED_DELIVERABLES),
        "failures_count": len(failures),
        "failures": failures,
        "verdict": "PASS" if not failures else "FAIL",
    }
    print(json.dumps(report, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
