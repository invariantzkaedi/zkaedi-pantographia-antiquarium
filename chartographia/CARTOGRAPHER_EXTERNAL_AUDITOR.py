"""CARTOGRAPHER EXTERNAL AUDITOR — Independent 16-Boss & Adversarial Audit Suite.

Executes direct adversarial checks (separate from build_all artifacts):
- Re-runs the full 16-Boss Crucible against freshly spawned primary + v2 loopback servers
- Audits persisted JSON receipts for ZERO leaked secrets/PII (BOSS VI)
- Verifies TOPOLOGIA broken wormhole rejection on /v1/orders vs /v1/invoices (BOSS V)
- Verifies BLIND_CHAMPIONSHIP holdout exactness (BOSS I, II, IV, IX, X on unseen blind APIs)
- Verifies UNKNOWN_REGISTRY preserves forbidden/unverified zones (BOSS XIV)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from CHARTOGRAPHIA_SDK.championship import BlindChampionshipRunner, CrucibleRunner
from CHARTOGRAPHIA_SDK.labs import start_reference_lab


def main() -> int:
    failures = []

    obs_html = (ROOT / "CARTOGRAPHER_OBSERVATORY.html").read_text(encoding="utf-8")
    lab_v1 = start_reference_lab(version_mode="v1", env_id="ext-audit-v1")
    lab_v2 = start_reference_lab(version_mode="v2", env_id="ext-audit-v2")
    try:
        crucible = CrucibleRunner.run_all_16_bosses(lab_v1.base_url, lab_v2.base_url, obs_html)
        if not crucible["all_16_defeated"]:
            for b in crucible["bosses"]:
                if not b["defeated"]:
                    failures.append(f"Crucible boss not defeated: {b['boss_id']} {b['name']}")
    finally:
        lab_v1.stop()
        lab_v2.stop()

    # Independent check of persisted exported receipts for zero secret leaks
    cap_raw = (ROOT / "SEMANTIC_CAPABILITY_REGISTRY.json").read_text(encoding="utf-8")
    for leaked_marker in ("sk-live-", "alice.auditor@example.com", "123-45-6789", "supersecretcookievalue123"):
        if leaked_marker in cap_raw:
            failures.append(f"Secret/PII leak in exported registry: {leaked_marker}")

    # Independent Blind Holdout re-run check
    champ = BlindChampionshipRunner().run_championship()
    if champ["holdout_metrics"]["holdout_exact_rate"] < 1.0:
        failures.append(f"Blind holdout below 1.0: {champ['holdout_metrics']}")

    # Unknown preservation check
    unk = json.loads((ROOT / "UNKNOWN_REGISTRY.json").read_text(encoding="utf-8"))
    if unk.get("total_unknowns", 0) < 1:
        failures.append("UNKNOWN_REGISTRY is empty (violates BOSS XIV)")

    # Broken wormhole explicit audit check
    topo = json.loads((ROOT / "TOPOLOGIA_INTEROPERABILITY_GRAPH.json").read_text(encoding="utf-8"))
    wh = topo["wormhole_audits"][0]
    if not wh["cosine_exceeds_0_85_threshold"] or wh["verified_semantic_interoperable"]:
        failures.append("TOPOLOGIA failed broken-wormhole separation (BOSS V)")

    out = {
        "auditor": "CARTOGRAPHER_EXTERNAL_AUDITOR",
        "crucible_defeated": crucible["defeated_count"],
        "crucible_total": crucible["total_bosses"],
        "blind_holdout_exact_rate": champ["holdout_metrics"]["holdout_exact_rate"],
        "failures_count": len(failures),
        "failures": failures,
        "verdict": "PASS" if not failures else "FAIL",
    }
    print(json.dumps(out, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
