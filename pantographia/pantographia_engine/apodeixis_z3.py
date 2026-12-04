"""Phase VIII — APODEIXIS Bridge: Execute Z3 Formal Proofs in WSL venv."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any, Dict

from .foundation import EvidenceLedger, utc_now_iso


def _to_wsl_path(win_path: Path) -> str:
    s = str(win_path.resolve()).replace("\\", "/")
    if len(s) >= 2 and s[1] == ":":
        return f"/mnt/{s[0].lower()}{s[2:]}"
    return s


def run_apodeixis_z3(engine_dir: Path, ledger: EvidenceLedger) -> Dict[str, Any]:
    z3_script = engine_dir / "z3_proofs.py"
    wsl_script = _to_wsl_path(z3_script)
    proc = subprocess.run(
        ["wsl", "/home/ZKAEDI/.venv/bin/python", wsl_script],
        capture_output=True, text=True, timeout=30,
    )
    if proc.returncode != 0 or not proc.stdout.strip():
        raise RuntimeError(f"Z3 proof execution failed (rc={proc.returncode}): {proc.stderr}")
    report = json.loads(proc.stdout)
    report["generated_at"] = utc_now_iso()
    ledger.append("APODEIXIS_Z3_PROOFS", {
        "solver": report.get("solver"),
        "all_invariants_proven": report.get("all_invariants_proven"),
        "all_non_vacuity_controls_passed": report.get("all_non_vacuity_controls_passed"),
        "invariant_count": len(report.get("invariants", [])),
    })
    return report
