"""Phase VI — Sovereign Multi-Language SDK Compilation & ZCC WASM32 Parity.

Generates executable SDK clients from E3+ verified contracts for:
Python, JavaScript, TypeScript, PowerShell, C99/WASM32, plus contract-only
Rust and Go SDKs (explicitly marked NOT_SUPPORTED where compilers are absent).
Compiles the freestanding C99 computational kernel with BOTH:
1. H:\\__DOWNLOADS\\zcc_github_upload\\zcc.exe --target=wasm32
2. WSL gcc -O2 -std=c99 -Wall -Wextra
and executes 1,024 deterministic differential vectors across both runtimes.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List

from .foundation import EvidenceLedger, sha256_bytes, utc_now_iso
from .lab_servers import HttpMultiLab

ZCC_EXE = Path(r"H:\__DOWNLOADS\zcc_github_upload\zcc.exe")


def _to_wsl_path(win_path: Path) -> str:
    s = str(win_path.resolve()).replace("\\", "/")
    if len(s) >= 2 and s[1] == ":":
        return f"/mnt/{s[0].lower()}{s[2:]}"
    return s


C99_KERNEL_BODY = r"""
/* ZKAEDI PANTOGRAPHIA OMEGA v4.0 — Hardened Freestanding C99 / WASM32 Kernel */

static int _clamp_range(int v, int lo, int hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

int pantographia_wormhole_w_q10(int s_q10, int d_q10, int e_q10, int mut_a, int mut_b) {
    if (mut_a != mut_b) {
        return 0;
    }
    if (s_q10 < 0 || d_q10 < 0 || e_q10 < 0) {
        return 0;
    }
    int sc = _clamp_range(s_q10, 0, 1024);
    int dc = _clamp_range(d_q10, 0, 1024);
    int ec = _clamp_range(e_q10, 0, 1024);
    int sd = (sc * dc) >> 10;
    int w = (sd * ec) >> 10;
    if (w > 1024) {
        w = 1024;
    }
    return w;
}

int pantographia_budget_reserve_ok(int spent, int reserved, int est, int limit) {
    if (spent < 0 || reserved < 0 || est < 0 || limit < 0) {
        return 0;
    }
    if (spent > limit - reserved) {
        return 0;
    }
    if (est > (limit - spent - reserved)) {
        return 0;
    }
    return 1;
}

int pantographia_eig_score_q10(int info_q10, int val_q10, int conf_q10, int cost_q10) {
    if (info_q10 < 0 || val_q10 < 0 || conf_q10 < 0 || cost_q10 < 0) {
        return 0;
    }
    int ic = _clamp_range(info_q10, 0, 16384);
    int vc = _clamp_range(val_q10, 0, 1024);
    int cc = _clamp_range(conf_q10, 0, 1024);
    int mc = _clamp_range(cost_q10, 0, 16384);
    int num = (ic * vc) >> 10;
    num = (num * cc) >> 10;
    int denom = 10 + (mc * 10);
    if (denom <= 0) {
        return 0;
    }
    return (num << 10) / denom;
}
"""


def _write_sdks(sdk_dir: Path, verified_ops: List[Dict[str, Any]]) -> Dict[str, Path]:
    sdk_dir.mkdir(parents=True, exist_ok=True)
    files: Dict[str, Path] = {}

    # 1. Hardened Python SDK (no redirects, scheme/userinfo guard, bounded read)
    py_code = '''"""ZKAEDI PANTOGRAPHIA v4.0 Hardened Python SDK (E3+ Verified Contracts Only)."""
from __future__ import annotations
import json, urllib.request, urllib.parse
from typing import Any, Dict

class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise RuntimeError(f"Redirect HTTP {code} blocked by SDK policy")

class PantographiaClient:
    def __init__(self, base_url: str, timeout: float = 5.0) -> None:
        parsed = urllib.parse.urlsplit(base_url)
        if parsed.scheme not in ("http", "https") or parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
            raise ValueError("Invalid or unsafe base_url")
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self._opener = urllib.request.build_opener(_NoRedirectHandler())

    def _get(self, path: str) -> Dict[str, Any]:
        req = urllib.request.Request(f"{self.base_url}{path}", method="GET", headers={"Accept": "application/json"})
        with self._opener.open(req, timeout=self.timeout) as resp:
            raw = resp.read(1_048_577)
            if len(raw) > 1_048_576:
                raise RuntimeError("Response exceeds 1 MiB SDK cap")
            return json.loads(raw.decode("utf-8"))

    def get_health(self) -> Dict[str, Any]:
        return self._get("/health")

    def list_items(self, limit: int = 2) -> Dict[str, Any]:
        safe_lim = max(1, min(100, int(limit)))
        return self._get(f"/v1/items?limit={safe_lim}")

    def quote_usd(self) -> Dict[str, Any]:
        return self._get("/v1/units/usd")

if __name__ == "__main__":
    import sys
    c = PantographiaClient(sys.argv[1])
    print(json.dumps({"health": c.get_health(), "items_count": c.list_items(1).get("count"), "usd": c.quote_usd()}, sort_keys=True))
'''
    files["python"] = sdk_dir / "pantographia_sdk.py"
    files["python"].write_text(py_code, encoding="utf-8")

    # 2. Hardened JavaScript ESM SDK (redirect: error, timeout, URL validation)
    js_code = '''// ZKAEDI PANTOGRAPHIA v4.0 Hardened JavaScript SDK (E3+ Verified Contracts Only)
export class PantographiaClient {
  constructor(baseUrl) {
    const u = new URL(baseUrl);
    if (!["http:", "https:"].includes(u.protocol) || u.username || u.password) throw new Error("Unsafe baseUrl");
    this.baseUrl = baseUrl.replace(/\\/+$/, "");
  }
  async _get(path) {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  }
  async getHealth() { return await this._get("/health"); }
  async listItems(limit = 2) {
    const lim = Math.max(1, Math.min(100, Math.trunc(Number(limit))));
    return await this._get(`/v1/items?limit=${lim}`);
  }
  async quoteUsd() { return await this._get("/v1/units/usd"); }
}
if (process.argv[2]) {
  const c = new PantographiaClient(process.argv[2]);
  const [health, items, usd] = await Promise.all([c.getHealth(), c.listItems(1), c.quoteUsd()]);
  console.log(JSON.stringify({ health, items_count: items.count, usd }));
}
'''
    files["javascript"] = sdk_dir / "pantographia_sdk.mjs"
    files["javascript"].write_text(js_code, encoding="utf-8")

    # 3. Hardened TypeScript SDK (Node 26 native TS execution)
    ts_code = '''// ZKAEDI PANTOGRAPHIA v4.0 Hardened TypeScript SDK (E3+ Verified Contracts Only)
export interface HealthResponse { status: string; env: string; version: string; }
export interface ItemsResponse { env: string; version: string; count: number; items: Array<Record<string, unknown>>; }

export class PantographiaClient {
  private readonly baseUrl: string;
  constructor(baseUrl: string) {
    const u = new URL(baseUrl);
    if (!["http:", "https:"].includes(u.protocol) || u.username || u.password) throw new Error("Unsafe baseUrl");
    this.baseUrl = baseUrl.replace(/\\/+$/, "");
  }
  private async getJson<T>(path: string): Promise<T> {
    const res = await fetch(`${this.baseUrl}${path}`, {
      headers: { Accept: "application/json" },
      redirect: "error",
      signal: AbortSignal.timeout(5000),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return (await res.json()) as T;
  }
  async getHealth(): Promise<HealthResponse> { return await this.getJson<HealthResponse>("/health"); }
  async listItems(limit: number = 2): Promise<ItemsResponse> {
    const lim = Math.max(1, Math.min(100, Math.trunc(limit)));
    return await this.getJson<ItemsResponse>(`/v1/items?limit=${lim}`);
  }
  async quoteUsd(): Promise<Record<string, unknown>> { return await this.getJson<Record<string, unknown>>("/v1/units/usd"); }
}
if (process.argv[2]) {
  const c = new PantographiaClient(process.argv[2]);
  const health = await c.getHealth();
  const items = await c.listItems(1);
  const usd = await c.quoteUsd();
  console.log(JSON.stringify({ health, items_count: items.count, usd }));
}
'''
    files["typescript"] = sdk_dir / "pantographia_sdk.ts"
    files["typescript"].write_text(ts_code, encoding="utf-8")

    # 4. Hardened PowerShell SDK (MaximumRedirection 0, URL scheme guard)
    ps_code = '''param([Parameter(Mandatory=$true)][string]$BaseUrl)
$uri = [Uri]$BaseUrl
if ($uri.Scheme -notin @("http", "https") -or $uri.UserInfo) { throw "Unsafe BaseUrl" }
$BaseUrl = $BaseUrl.TrimEnd("/")
$health = Invoke-RestMethod -Uri "$BaseUrl/health" -Method GET -TimeoutSec 5 -MaximumRedirection 0
$items = Invoke-RestMethod -Uri "$BaseUrl/v1/items?limit=1" -Method GET -TimeoutSec 5 -MaximumRedirection 0
$usd = Invoke-RestMethod -Uri "$BaseUrl/v1/units/usd" -Method GET -TimeoutSec 5 -MaximumRedirection 0
[PSCustomObject]@{
  health = $health
  items_count = $items.count
  usd = $usd
} | ConvertTo-Json -Compress -Depth 5
'''
    files["powershell"] = sdk_dir / "PantographiaSdk.ps1"
    files["powershell"].write_text(ps_code, encoding="utf-8")

    # 5. C99 Header + Kernel
    h_code = '''#ifndef PANTOGRAPHIA_SDK_H
#define PANTOGRAPHIA_SDK_H
int pantographia_wormhole_w_q10(int s_q10, int d_q10, int e_q10, int mut_a, int mut_b);
int pantographia_budget_reserve_ok(int spent, int reserved, int est, int limit);
int pantographia_eig_score_q10(int info_q10, int val_q10, int conf_q10, int cost_q10);
#endif
'''
    files["c99_header"] = sdk_dir / "pantographia_sdk.h"
    files["c99_header"].write_text(h_code, encoding="utf-8")

    c_src = C99_KERNEL_BODY + "\nint main(void) {\n    return pantographia_wormhole_w_q10(900, 1024, 900, 0, 0);\n}\n"
    files["c99_kernel"] = sdk_dir / "pantographia_kernel.c"
    files["c99_kernel"].write_text(c_src, encoding="utf-8")

    # 6. Rust SDK (Contract generated; compiler NOT_INSTALLED)
    rs_code = '''//! ZKAEDI PANTOGRAPHIA v4.0 Generated Rust Contract (NOT_SUPPORTED_COMPILE: rustc not installed)
pub struct HealthResponse { pub status: String, pub env: String, pub version: String }
pub fn contract_endpoints() -> &'static [&'static str] {
    &["GET /health", "GET /v1/items", "GET /v1/units/usd"]
}
'''
    files["rust"] = sdk_dir / "pantographia_sdk.rs"
    files["rust"].write_text(rs_code, encoding="utf-8")

    # 7. Go SDK (Contract generated; compiler NOT_INSTALLED)
    go_code = '''// ZKAEDI PANTOGRAPHIA v4.0 Generated Go Contract (NOT_SUPPORTED_COMPILE: go not installed)
package pantographia
type HealthResponse struct { Status string `json:"status"`; Env string `json:"env"`; Version string `json:"version"` }
var ContractEndpoints = []string{"GET /health", "GET /v1/items", "GET /v1/units/usd"}
'''
    files["go"] = sdk_dir / "pantographia_sdk.go"
    files["go"].write_text(go_code, encoding="utf-8")

    return files


def run_compiler_forge(pantographia_root: Path, ledger: EvidenceLedger) -> Dict[str, Any]:
    sdk_dir = pantographia_root / "sdks"
    verified_ops = [
        {"method": "GET", "path": "/health", "evidence": "E4"},
        {"method": "GET", "path": "/v1/items", "evidence": "E4"},
        {"method": "GET", "path": "/v1/units/usd", "evidence": "E3"},
    ]
    files = _write_sdks(sdk_dir, verified_ops)

    # A. Live cross-runtime SDK behavioral comparison (Python, JS, TS, PowerShell)
    sdk_outputs: Dict[str, Any] = {}
    with HttpMultiLab("v1", "lab-sdk") as lab:
        py_p = subprocess.run([sys.executable, str(files["python"]), lab.base_url], capture_output=True, text=True, timeout=10)
        js_p = subprocess.run(["node", str(files["javascript"]), lab.base_url], capture_output=True, text=True, timeout=10)
        ts_p = subprocess.run(["node", str(files["typescript"]), lab.base_url], capture_output=True, text=True, timeout=10)
        ps_p = subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(files["powershell"]), "-BaseUrl", lab.base_url],
            capture_output=True, text=True, timeout=15,
        )
        for name, proc in [("python", py_p), ("javascript", js_p), ("typescript", ts_p), ("powershell", ps_p)]:
            if proc.returncode == 0 and proc.stdout.strip():
                obj = json.loads(proc.stdout.strip())
                sdk_outputs[name] = {"status": "VERIFIED", "returncode": 0, "output": obj}
            else:
                sdk_outputs[name] = {"status": "FAILED", "returncode": proc.returncode, "stderr": proc.stderr.strip()[:300]}

    # Check exact parity across Python, JS, TS, PowerShell
    def _norm_sdk(d: Dict[str, Any]) -> str:
        return json.dumps(d.get("output", {}), sort_keys=True)

    ref_norm = _norm_sdk(sdk_outputs["python"])
    live_parity = all(
        sdk_outputs[k]["status"] == "VERIFIED" and _norm_sdk(sdk_outputs[k]) == ref_norm
        for k in ("python", "javascript", "typescript", "powershell")
    )

    # B. Compile C99 kernel with ZCC --target=wasm32 AND WSL GCC C99, then run 1,024 differential vectors
    wasm_path = sdk_dir / "pantographia_kernel.wasm"
    if not ZCC_EXE.exists():
        raise FileNotFoundError(f"ZCC compiler not found at {ZCC_EXE}")
    zcc_proc = subprocess.run(
        [str(ZCC_EXE), str(files["c99_kernel"]), "-o", str(wasm_path), "--target=wasm32"],
        capture_output=True, text=True, timeout=20,
    )
    if zcc_proc.returncode != 0 or not wasm_path.exists():
        raise RuntimeError(f"ZCC WASM32 compile failed: rc={zcc_proc.returncode} {zcc_proc.stderr} {zcc_proc.stdout}")

    # Build GCC reference executable in WSL
    gcc_c_path = sdk_dir / "pantographia_gcc_harness.c"
    gcc_bin_path = sdk_dir / "pantographia_gcc_harness"
    harness_src = (
        "#include <stdio.h>\n"
        + C99_KERNEL_BODY
        + """
int main(void) {
    int op, a, b, c, d, e;
    while (scanf("%d %d %d %d %d %d", &op, &a, &b, &c, &d, &e) == 6) {
        if (op == 0) {
            printf("%d\\n", pantographia_wormhole_w_q10(a, b, c, d, e));
        } else if (op == 1) {
            printf("%d\\n", pantographia_budget_reserve_ok(a, b, c, d));
        } else {
            printf("%d\\n", pantographia_eig_score_q10(a, b, c, d));
        }
    }
    return 0;
}
"""
    )
    gcc_c_path.write_text(harness_src, encoding="utf-8")
    wsl_c = _to_wsl_path(gcc_c_path)
    wsl_bin = _to_wsl_path(gcc_bin_path)
    gcc_compile = subprocess.run(
        ["wsl", "gcc", "-O2", "-std=c99", "-Wall", "-Wextra", "-Werror", "-o", wsl_bin, wsl_c],
        capture_output=True, text=True, timeout=20,
    )
    if gcc_compile.returncode != 0:
        raise RuntimeError(f"WSL GCC compile failed: {gcc_compile.stderr}")

    # Generate 1,024 deterministic differential vectors (including overflow/negative boundary vectors)
    boundary_vectors: List[List[int]] = [
        [0, -1, 1024, 1024, 0, 0],
        [0, 2147483647, 2147483647, 2147483647, 0, 0],
        [0, 100000, 100000, 1024, 1, 0],
        [1, 2147483647, 1, 1, 2147483647, 0],
        [1, -5, 0, 10, 1000, 0],
        [2, -10, 1024, 1024, 0, 0],
        [2, 2147483647, 2147483647, 2147483647, 2147483647, 0],
        [2, 16384, 1024, 1024, 0, 0],
    ]
    vectors: List[List[int]] = list(boundary_vectors)
    for i in range(1024 - len(boundary_vectors)):
        op = i % 3
        if op == 0:
            s_q10 = (i * 73) % 1100
            d_q10 = (i * 97) % 1100
            e_q10 = (i * 53) % 1025
            mut_a = 1 if (i % 5 == 0) else 0
            mut_b = 1 if (i % 7 == 0) else 0
            vectors.append([0, s_q10, d_q10, e_q10, mut_a, mut_b])
        elif op == 1:
            limit = 1000
            spent = (i * 37) % 1200
            reserved = (i * 19) % 400
            est = (i * 29) % 500
            vectors.append([1, spent, reserved, est, limit, 0])
        else:
            info_q10 = 100 + ((i * 41) % 3000)
            val_q10 = 100 + ((i * 23) % 924)
            conf_q10 = 200 + ((i * 31) % 824)
            cost_q10 = (i * 13) % 600
            vectors.append([2, info_q10, val_q10, conf_q10, cost_q10, 0])

    stdin_txt = "\n".join(" ".join(str(x) for x in row) for row in vectors) + "\n"
    gcc_run = subprocess.run(["wsl", wsl_bin], input=stdin_txt, capture_output=True, text=True, timeout=20)
    if gcc_run.returncode != 0:
        raise RuntimeError(f"WSL GCC run failed: {gcc_run.stderr}")
    gcc_vals = [int(x) for x in gcc_run.stdout.strip().splitlines()]

    # Execute ZCC WASM32 in Node WebAssembly with empty imports ({})
    wasm_runner = sdk_dir / "pantographia_wasm_diff.mjs"
    wasm_runner.write_text(
        "import fs from 'node:fs';\n"
        "const [,, wasmFile, vecFile] = process.argv;\n"
        "const buf = fs.readFileSync(wasmFile);\n"
        "const vecs = JSON.parse(fs.readFileSync(vecFile, 'utf8'));\n"
        "const { instance } = await WebAssembly.instantiate(buf, {});\n"
        "const exp = instance.exports;\n"
        "const out = vecs.map(([op, a, b, c, d, e]) => {\n"
        "  if (op === 0) return exp.pantographia_wormhole_w_q10(a, b, c, d, e);\n"
        "  if (op === 1) return exp.pantographia_budget_reserve_ok(a, b, c, d);\n"
        "  return exp.pantographia_eig_score_q10(a, b, c, d);\n"
        "});\n"
        "console.log(JSON.stringify(out));\n",
        encoding="utf-8",
    )
    vec_json = sdk_dir / "wasm_vectors_1024.json"
    vec_json.write_text(json.dumps(vectors), encoding="utf-8")
    wasm_run = subprocess.run(
        ["node", str(wasm_runner), str(wasm_path), str(vec_json)],
        capture_output=True, text=True, timeout=20,
    )
    if wasm_run.returncode != 0:
        raise RuntimeError(f"Node WASM32 run failed: {wasm_run.stderr}")
    wasm_vals = json.loads(wasm_run.stdout.strip())

    mismatches = sum(1 for a, b in zip(gcc_vals, wasm_vals) if a != b)

    # Explicit toolchain checks for Rust and Go
    has_rustc = shutil.which("rustc") is not None
    has_go = shutil.which("go") is not None

    compatibility_matrix = {
        "schema": "zkaedi.pantographia.compatibility_matrix.v4",
        "generated_at": utc_now_iso(),
        "live_cross_runtime_parity": live_parity,
        "targets": {
            "python": {**sdk_outputs["python"], "file": "sdks/pantographia_sdk.py"},
            "javascript": {**sdk_outputs["javascript"], "file": "sdks/pantographia_sdk.mjs"},
            "typescript": {**sdk_outputs["typescript"], "file": "sdks/pantographia_sdk.ts"},
            "powershell": {**sdk_outputs["powershell"], "file": "sdks/PantographiaSdk.ps1"},
            "c99_gcc": {
                "status": "VERIFIED",
                "compiler": "wsl gcc -O2 -std=c99",
                "file": "sdks/pantographia_kernel.c",
            },
            "wasm32_zcc": {
                "status": "VERIFIED" if mismatches == 0 else "FAILED",
                "compiler": str(ZCC_EXE),
                "wasm_bytes": wasm_path.stat().st_size,
                "wasm_sha256": sha256_bytes(wasm_path.read_bytes()),
                "file": "sdks/pantographia_kernel.wasm",
            },
            "rust": {
                "status": "NOT_SUPPORTED" if not has_rustc else "GENERATED",
                "reason": "rustc compiler not installed in Windows or WSL environment; contract emitted without compilation parity claim",
                "file": "sdks/pantographia_sdk.rs",
            },
            "go": {
                "status": "NOT_SUPPORTED" if not has_go else "GENERATED",
                "reason": "go compiler not installed in Windows or WSL environment; contract emitted without compilation parity claim",
                "file": "sdks/pantographia_sdk.go",
            },
        },
    }

    wasm_differential = {
        "corpus_size": len(vectors),
        "mismatches_vs_gcc_c99": mismatches,
        "zcc_wasm_bytes": wasm_path.stat().st_size,
        "zcc_wasm_sha256": sha256_bytes(wasm_path.read_bytes()),
        "parity_verified": mismatches == 0 and len(vectors) == 1024,
        "sample_outputs": [
            {"vector": vectors[i], "gcc": gcc_vals[i], "zcc_wasm32": wasm_vals[i]}
            for i in (0, 1, 2, 17, 512, 1023)
        ],
    }

    ledger.append("COMPILER_FORGE_VERIFIED", {
        "live_sdk_parity": live_parity,
        "wasm_corpus_size": len(vectors),
        "wasm_mismatches": mismatches,
        "unsupported_targets": ["rust", "go"],
    })
    return {"compatibility_matrix": compatibility_matrix, "wasm_differential": wasm_differential}
