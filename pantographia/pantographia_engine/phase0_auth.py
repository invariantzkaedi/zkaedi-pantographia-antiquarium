"""Phase 0 — Authenticate Baselines, Runtime Inventory & Preregistration."""

from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

PREREGISTERED_THRESHOLDS: Dict[str, Any] = {
    "version": "4.0.0",
    "campaign_limits": {
        "max_total_requests": 2500,
        "max_budget_usd": 50.0,
        "max_probes_per_service": 25,
        "max_recursion_depth": 4,
        "global_rpm": 30,
        "phase_allocations": {
            "recon": 0.05,
            "discovery": 0.20,
            "schema": 0.30,
            "models": 0.20,
            "capabilities": 0.25,
        },
    },
    "verification_gates": {
        "min_catalog_services": 100,
        "nemesis_cases": 1000000,
        "boss_battles": 10,
        "max_critical_surviving_mutants": 0,
        "z3_required_invariants": 6,
        "wasm_differential_vectors": 1024,
        "wasm_max_mismatches": 0,
        "observatory_external_urls": 0,
    },
}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def verify_sha256sums_manifest(base_dir: Path, sums_file: str = "SHA256SUMS") -> Dict[str, Any]:
    """Verify every entry in a SHA256SUMS manifest without modifying anything."""
    manifest_path = base_dir / sums_file
    if not manifest_path.exists():
        return {
            "base_dir": str(base_dir),
            "status": "MISSING_MANIFEST",
            "verified": False,
            "checked": 0,
            "mismatches": ["SHA256SUMS not found"],
        }
    lines = [
        ln.strip()
        for ln in manifest_path.read_text(encoding="utf-8").splitlines()
        if ln.strip()
    ]
    checked = 0
    mismatches: List[str] = []
    for ln in lines:
        parts = ln.split(None, 1)
        if len(parts) != 2:
            mismatches.append(f"Malformed line: {ln}")
            continue
        expected_hex, rel_path = parts[0].lower(), parts[1].strip()
        target = base_dir / rel_path
        checked += 1
        if not target.exists():
            mismatches.append(f"Missing file: {rel_path}")
            continue
        actual_hex = sha256_file(target).lower()
        if actual_hex != expected_hex:
            mismatches.append(f"Digest mismatch: {rel_path} ({actual_hex} != {expected_hex})")
    return {
        "base_dir": str(base_dir),
        "manifest": str(manifest_path),
        "manifest_sha256": sha256_file(manifest_path),
        "checked": checked,
        "mismatches": mismatches,
        "verified": len(mismatches) == 0 and checked > 0,
        "status": "VERIFIED" if (len(mismatches) == 0 and checked > 0) else "FAILED",
    }


def _probe_cmd(cmd: List[str], timeout: float = 5.0) -> Dict[str, Any]:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return {
            "available": proc.returncode == 0,
            "returncode": proc.returncode,
            "summary": out[0] if out else "",
        }
    except FileNotFoundError:
        return {"available": False, "returncode": None, "summary": "NOT_INSTALLED"}
    except Exception as exc:
        return {"available": False, "returncode": None, "summary": f"ERR:{exc}"}


def collect_runtime_inventory() -> Dict[str, Any]:
    """Probe exact installed compilers, runtimes, and libraries without installing anything."""
    zcc_path = Path(r"H:\__DOWNLOADS\zcc_github_upload\zcc.exe")
    win_tools = {
        "python": {"available": True, "version": sys.version.split()[0], "executable": sys.executable},
        "node": _probe_cmd(["node", "--version"]),
        "powershell": _probe_cmd(["powershell", "-NoProfile", "-Command", "$PSVersionTable.PSVersion.ToString()"]),
        "zcc": {"available": zcc_path.exists(), "path": str(zcc_path)},
        "rustc": _probe_cmd(["rustc", "--version"]),
        "go": _probe_cmd(["go", "version"]),
        "gcc": _probe_cmd(["gcc", "--version"]),
        "clang": _probe_cmd(["clang", "--version"]),
        "grpcurl": _probe_cmd(["grpcurl", "--version"]),
        "node_http2_grpc": _probe_cmd(["node", "-e", "const h=require('node:http2'); console.log('http2:' + typeof h.createServer);"]),
    }

    wsl_info: Dict[str, Any] = {"available": False}
    wsl_probe_py = (
        "import json, os, shutil, sys\n"
        "extra_paths = ['/home/ZKAEDI/.cargo/bin', '/home/ZKAEDI/.local/go/bin']\n"
        "bins = {}\n"
        "for c in ['gcc', 'clang', 'rustc', 'go', 'node', 'git', 'grpcurl']:\n"
        "    found = shutil.which(c)\n"
        "    if not found:\n"
        "        for d in extra_paths:\n"
        "            cand = os.path.join(d, c)\n"
        "            if os.path.isfile(cand) and os.access(cand, os.X_OK):\n"
        "                found = cand\n"
        "                break\n"
        "    bins[c] = found\n"
        "mods = {}\n"
        "for m in ['z3', 'jsonschema', 'pytest', 'yaml', 'numpy', 'websockets', 'httpx', 'cryptography', 'grpc']:\n"
        "    try:\n"
        "        __import__(m)\n"
        "        mods[m] = 'installed'\n"
        "    except Exception:\n"
        "        mods[m] = 'NOT_INSTALLED'\n"
        "print(json.dumps({'python': sys.version.split()[0], 'bins': bins, 'mods': mods}))\n"
    )
    try:
        proc = subprocess.run(
            ["wsl", "/home/ZKAEDI/.venv/bin/python", "-"],
            input=wsl_probe_py,
            capture_output=True,
            text=True,
            timeout=10,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            last_line = proc.stdout.strip().splitlines()[-1]
            wsl_info = {"available": True, **json.loads(last_line)}
        else:
            wsl_info = {"available": False, "stderr": proc.stderr.strip()[:400]}
    except Exception as exc:
        wsl_info = {"available": False, "error": str(exc)}

    return {
        "captured_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_count": os.cpu_count(),
        "windows_tools": win_tools,
        "wsl_toolchain": wsl_info,
    }


def authenticate_and_preregister(workspace_root: Path, pantographia_root: Path) -> Dict[str, Any]:
    """Authenticate preserved baselines and write PANTOGRAPHIA_PREREGISTRATION.json."""
    chartographia_auth = verify_sha256sums_manifest(workspace_root / "chartographia")
    hyperstasis_auth = verify_sha256sums_manifest(workspace_root / "ZKAEDI_APEIRON_III_HYPERSTASIS")

    baseline_paths = [
        workspace_root / "bitcoin_cartographer_core.py",
        workspace_root / "bitcoin_targets.py",
        workspace_root / "bitcoin_sdk_generator.py",
        workspace_root / "out" / "bitcoin_api_openapi_3_1.json",
        Path(r"C:\Users\zkaed\.gemini\config\skills\zkaedi-api-cartographer\SKILL.md"),
        Path(r"C:\Users\zkaed\.gemini\config\skills\zkaedi-api-cartographer\test_negative_controls.py"),
        Path(r"H:\__DOWNLOADS\zcc_github_upload\docs\openapi.json"),
        Path(r"H:\__DOWNLOADS\zcc_github_upload\sdk\zcc_client.py"),
        Path(r"H:\__DOWNLOADS\zcc_github_upload\sdk\zcc_client.mjs"),
    ]
    frozen_baselines: List[Dict[str, Any]] = []
    for p in baseline_paths:
        if p.exists() and p.is_file():
            frozen_baselines.append({
                "path": str(p),
                "exists": True,
                "size_bytes": p.stat().st_size,
                "sha256": sha256_file(p),
            })
        else:
            frozen_baselines.append({
                "path": str(p),
                "exists": False,
                "size_bytes": 0,
                "sha256": None,
            })

    if not chartographia_auth["verified"]:
        raise RuntimeError(f"Baseline chartographia/SHA256SUMS failed verification: {chartographia_auth['mismatches']}")
    if not hyperstasis_auth["verified"]:
        raise RuntimeError(f"Baseline ZKAEDI_APEIRON_III_HYPERSTASIS/SHA256SUMS failed verification: {hyperstasis_auth['mismatches']}")

    inventory = collect_runtime_inventory()
    prereg = {
        "schema": "zkaedi.pantographia.preregistration.v4",
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "preserved_release_manifests": {
            "chartographia": chartographia_auth,
            "hyperstasis": hyperstasis_auth,
        },
        "frozen_baselines": frozen_baselines,
        "runtime_inventory": inventory,
        "preregistered_thresholds": PREREGISTERED_THRESHOLDS,
        "unavailable_toolchains_declared": {
            "external_ca_sigstore_rekor": "NOT_UPLOADED_THIRD_PARTY",
            "live_paying_customers": "0_SANDBOX_ONLY",
        },
    }
    pantographia_root.mkdir(parents=True, exist_ok=True)
    out_path = pantographia_root / "PANTOGRAPHIA_PREREGISTRATION.json"
    out_path.write_text(json.dumps(prereg, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return prereg
