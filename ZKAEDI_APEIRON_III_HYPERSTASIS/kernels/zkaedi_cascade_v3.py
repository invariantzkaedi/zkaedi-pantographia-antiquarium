"""Cascade III Multi-Backend Honest Benchmark: NumPy FP64 vs Compiled C99 Dense vs Compiled C99 Cascade III vs RTX 5070 CUDA."""
import json
import math
import os
import subprocess
import sys
import time
import numpy as np
import torch

ANASTASIS_KERNELS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "ZKAEDI_APEIRON_II_ANASTASIS", "kernels"
)
OMEGA_KERNELS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "ZKAEDI_APEIRON_OMEGA", "kernels"
)
sys.path.insert(0, OMEGA_KERNELS)
sys.path.insert(0, ANASTASIS_KERNELS)
from zkaedi_cascade import dense_zkaedi_fp64
from zkaedi_cascade_v2 import build_jacobian_evaluator, certify_lyapunov_trapping_radius

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
C_SRC = os.path.join(ROOT, "kernels", "zkaedi_cascade_v3.c")
C_BIN = os.path.join(ROOT, "kernels", "zkaedi_cascade_v3")


def cuda_dense_bench(N: int, lam: float, max_iter: int):
    lin = torch.linspace(-1.5, 1.5, N, dtype=torch.float64, device="cuda")
    gy, gx = torch.meshgrid(lin, lin, indexing="ij")
    qw, qx = gx.reshape(-1).clone(), gy.reshape(-1).clone()
    qy, qz = torch.full_like(qw, 0.15), torch.full_like(qw, -0.1)
    pw, px, py, pz = qw.clone(), qx.clone(), qy.clone(), qz.clone()
    r_esc_sq = float(((3.0 + math.sqrt(12.0)) * 0.5) ** 2)
    escaped = torch.zeros_like(qw, dtype=torch.bool)
    torch.cuda.synchronize()
    t0 = time.perf_counter()
    for _ in range(max_iter):
        escaped |= ((qw*qw + qx*qx + qy*qy + qz*qz) > r_esc_sq)
        active = ~escaped
        if not torch.any(active):
            break
        crx = 2.0 * (qy * pz - qz * py)
        cry = 2.0 * (qz * px - qx * pz)
        crz = 2.0 * (qx * py - qy * px)
        inv = lam / (1.0 + pw * pw + px * px + py * py + pz * pz)
        nw = qw * qw - qx * qx - qy * qy - qz * qz - 0.2
        nx = 2.0 * qw * qx + 0.7 + inv * crx
        ny = 2.0 * qw * qy + 0.15 + inv * cry
        nz = 2.0 * qw * qz - 0.1 + inv * crz
        pw = torch.where(active, qw, pw); px = torch.where(active, qx, px)
        py = torch.where(active, qy, py); pz = torch.where(active, qz, pz)
        qw = torch.where(active, nw, qw); qx = torch.where(active, nx, qx)
        qy = torch.where(active, ny, qy); qz = torch.where(active, nz, qz)
    torch.cuda.synchronize()
    return time.perf_counter() - t0, int(torch.sum(~escaped).item())


def main():
    subprocess.run(["gcc", "-O3", "-std=c99", "-Wall", "-Wextra", "-o", C_BIN, C_SRC, "-lm"], check=True)
    J_func = build_jacobian_evaluator()
    certs = {lam: certify_lyapunov_trapping_radius(lam, J_func) for lam in (0.0, 0.25, 0.35)}

    N = 512
    lin = np.linspace(-1.5, 1.5, N, dtype=np.float64)
    gx, gy = np.meshgrid(lin, lin)
    xs_all, ys_all = gx.ravel(), gy.ravel()
    r_esc_sq = float(((3.0 + math.sqrt(12.0)) * 0.5) ** 2)

    # Warm up CUDA
    if torch.cuda.is_available():
        _ = cuda_dense_bench(128, 0.25, 32)

    runs = []
    for max_iter in (512, 2048):
        for lam in (0.0, 0.25, 0.35):
            r_euclid = certs[lam]["certified_euclidean_radius"]
            t0 = time.perf_counter()
            dense_np = dense_zkaedi_fp64(xs_all, ys_all, 0.15, -0.1, (-0.2, 0.7, 0.15, -0.1), lam, r_esc_sq, max_iter)
            t_np = time.perf_counter() - t0
            non_np = int(np.sum(dense_np < 0))

            c_res = json.loads(subprocess.check_output([C_BIN, str(N), str(lam), str(max_iter), repr(r_euclid)], text=True))
            t_cuda, non_cuda = cuda_dense_bench(N, lam, max_iter) if torch.cuda.is_available() else (None, None)

            runs.append({
                "grid": f"{N}x{N}",
                "max_iter": max_iter,
                "lambda": lam,
                "certified_euclidean_radius": r_euclid,
                "numpy_shrinking_sec": round(t_np, 6),
                "c99_dense_sec": c_res["c99_dense_sec"],
                "c99_cascade_iii_sec": c_res["c99_cascade_sec"],
                "cuda_dense_sec": round(t_cuda, 6) if t_cuda else None,
                "speedup_cascade_vs_numpy": round(t_np / max(c_res["c99_cascade_sec"], 1e-9), 2),
                "speedup_cascade_vs_c99_dense": c_res["speedup_vs_c99_dense"],
                "culled_ext": c_res["culled_ext"],
                "trapped_int": c_res["trapped_int"],
                "total_non_escaped": c_res["total_non_escaped"],
                "all_backends_match_non_escaped": (non_np == c_res["total_non_escaped"] == non_cuda),
                "false_escapes": c_res["false_escapes"],
                "false_bounded": c_res["false_bounded"],
            })

    max_vs_c99 = max(r["speedup_cascade_vs_c99_dense"] for r in runs)
    max_vs_np = max(r["speedup_cascade_vs_numpy"] for r in runs)
    out = {
        "campaign": "CASCADE_III_MULTI_BACKEND",
        "max_speedup_vs_numpy_dense": max_vs_np,
        "max_speedup_vs_c99_dense": max_vs_c99,
        "target_10x_vs_c99_dense_verdict": "VERIFIED" if max_vs_c99 >= 10.0 else "FALSIFIED",
        "target_10x_vs_numpy_dense_verdict": "VERIFIED" if max_vs_np >= 10.0 else "FALSIFIED",
        "runs": runs,
    }
    out_path = os.path.join(ROOT, "verification", "cascade_v3_benchmark.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
