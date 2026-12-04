"""POLYSILICON Stage 2: ZCC WASM32 Horner 1,024-pt Parity + Triton 3.6 Blackwell sm_120 PTX Horner vs Complex Eigensolver + Joules/Eval."""
import json
import math
import os
import subprocess
import sys
import threading
import time
import numpy as np
import torch
import triton
import triton.language as tl

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WASM_SRC = os.path.join(ROOT, "kernels", "horner_wasm_kernel.c")
WASM_BIN = os.path.join(ROOT, "kernels", "horner_wasm_v3.wasm")
PTX_OUT = os.path.join(ROOT, "kernels", "zkaedi_horner_sm120.ptx")

sys.path.insert(0, os.path.join(ROOT, "analysis"))
import mpmath as mp
from hyperstasis_polynomial import build_stability_poly_in_u, stability_poly_P_Z

def _derive_pilot_constants():
    mp.mp.dps = 60
    c = mp.mpc("-0.2", mp.sqrt(mp.mpf("209") / 400))
    z = mp.mpc("0.1301425841", "0.0933541360")
    for _ in range(30):
        z1 = z * z + c; z2 = z1 * z1 + c
        z -= (z2 * z2 + c - z) / (8 * z * z1 * z2 - 1)
    orb = [z, z * z + c, (z * z + c) ** 2 + c]
    tr_u, dp_mp = build_stability_poly_in_u(orb)
    P_mp = stability_poly_P_Z(tr_u, dp_mp, 3, mp.mpf(0))[:6]
    abg = []
    for k in range(3):
        zn, zp = orb[k], orb[(k - 1) % 3]
        den = 1 + zp.real * zp.real + zp.imag * zp.imag
        abg.append((float(zn.real), float(2 * zp.imag / den), float(2 * zn.imag / den)))
    return [float(v) for v in P_mp], float(dp_mp), abg

(C0, C1, C2, C3, C4, C5), DP_VAL, ((A0, B0, G0), (A1, B1, G1), (A2, B2, G2)) = _derive_pilot_constants()


@triton.jit
def horner_stability_kernel(
    lam_ptr, out_ptr, N,
    c0: tl.constexpr, c1: tl.constexpr, c2: tl.constexpr,
    c3: tl.constexpr, c4: tl.constexpr, c5: tl.constexpr,
    dp: tl.constexpr, BLOCK: tl.constexpr,
):
    pid = tl.program_id(0)
    offs = pid * BLOCK + tl.arange(0, BLOCK)
    mask = offs < N
    lam = tl.load(lam_ptr + offs, mask=mask, other=0.0)
    x = lam * lam
    p = c5
    p = p * x + c4
    p = p * x + c3
    p = p * x + c2
    p = p * x + c1
    p = p * x + c0
    al = tl.abs(lam)
    det_abs = dp * al * al * al
    stable = (p > 0.0) & (det_abs < 1.0)
    tl.store(out_ptr + offs, stable.to(tl.int8), mask=mask)


@triton.jit
def complex_monodromy_eig_kernel(
    lam_ptr, out_ptr, N,
    a0: tl.constexpr, b0: tl.constexpr, g0: tl.constexpr,
    a1: tl.constexpr, b1: tl.constexpr, g1: tl.constexpr,
    a2: tl.constexpr, b2: tl.constexpr, g2: tl.constexpr,
    dp: tl.constexpr, BLOCK: tl.constexpr,
):
    """Exact 2x2 complex monodromy product T_2 * T_1 * T_0 in u = -i*lam + complex quadratic root modulus check."""
    pid = tl.program_id(0)
    offs = pid * BLOCK + tl.arange(0, BLOCK)
    mask = offs < N
    lam = tl.load(lam_ptr + offs, mask=mask, other=0.0)
    ui = -lam

    # T0(u) = [[2*a0 + i*b0*ui, -i*g0*ui], [1, 0]]
    m00r = 2.0 * a0
    m00i = b0 * ui
    m01r = 0.0
    m01i = -g0 * ui
    m10r = 1.0; m10i = 0.0
    m11r = 0.0; m11i = 0.0

    # T1 * M
    t00r = 2.0 * a1; t00i = b1 * ui
    t01i = -g1 * ui
    n00r = t00r * m00r - t00i * m00i - t01i * m10i
    n00i = t00r * m00i + t00i * m00r + t01i * m10r
    n01r = t00r * m01r - t00i * m01i - t01i * m11i
    n01i = t00r * m01i + t00i * m01r + t01i * m11r
    m10r, m10i, m11r, m11i = m00r, m00i, m01r, m01i
    m00r, m00i, m01r, m01i = n00r, n00i, n01r, n01i

    # T2 * M
    t2_00r = 2.0 * a2; t2_00i = b2 * ui
    t2_01i = -g2 * ui
    n00r = t2_00r * m00r - t2_00i * m00i - t2_01i * m10i
    n00i = t2_00r * m00i + t2_00i * m00r + t2_01i * m10r
    n11r = m01r; n11i = m01i

    tr_r = n00r + n11r
    tr_i = n00i + n11i
    det_r = 0.0
    det_i = dp * (lam * lam * lam)

    dr = tr_r * tr_r - tr_i * tr_i - 4.0 * det_r
    di = 2.0 * tr_r * tr_i - 4.0 * det_i
    mag = tl.sqrt(dr * dr + di * di)
    sr = tl.sqrt(tl.maximum(0.0, 0.5 * (mag + dr)))
    si_abs = tl.sqrt(tl.maximum(0.0, 0.5 * (mag - dr)))
    si = tl.where(di >= 0.0, si_abs, -si_abs)

    mu1r = 0.5 * (tr_r + sr); mu1i = 0.5 * (tr_i + si)
    mu2r = 0.5 * (tr_r - sr); mu2i = 0.5 * (tr_i - si)
    r1_sq = mu1r * mu1r + mu1i * mu1i
    r2_sq = mu2r * mu2r + mu2i * mu2i
    stable = (r1_sq < 1.0) & (r2_sq < 1.0)
    tl.store(out_ptr + offs, stable.to(tl.int8), mask=mask)


def run_wasm_horner_1024():
    """Verify 1,024/1,024 exact parity between ZCC WASM32 horner_wasm_v3.wasm and GCC C99."""
    if not os.path.exists(WASM_BIN):
        raise FileNotFoundError(f"Missing ZCC compiled {WASM_BIN}")
    c_ref = os.path.join(ROOT, "kernels", "horner_wasm_c99_ref")
    c_harness = os.path.join(ROOT, "kernels", "horner_wasm_c99_ref.c")
    with open(WASM_SRC, "r", encoding="utf-8") as f:
        src = f.read()
    body = src[: src.index("int main(void)")]
    with open(c_harness, "w", encoding="utf-8") as f:
        f.write("#include <stdio.h>\n" + body + "\nint main(void){int x;while(scanf(\"%d\",&x)==1)printf(\"%d\\n\",zkaedi_poly_stable_q10(x));return 0;}\n")
    subprocess.run(["gcc", "-O3", "-std=c99", "-Wall", "-Wextra", "-o", c_ref, c_harness], check=True)

    inputs = [int(round((-1.2 + (2.4 * i) / 1023.0) * 1024)) for i in range(1024)]
    c_out = [int(x) for x in subprocess.check_output([c_ref], input="\n".join(map(str, inputs)) + "\n", text=True).strip().splitlines()]
    node_js = (
        f"const fs=require('fs');const buf=fs.readFileSync({json.dumps(WASM_BIN)});"
        f"const ins={json.dumps(inputs)};"
        f"WebAssembly.instantiate(buf,{{}}).then(({{instance}})=>{{const f=instance.exports.zkaedi_poly_stable_q10;"
        f"console.log(JSON.stringify(ins.map(v=>f(v))));}});"
    )
    w_out = json.loads(subprocess.check_output(["/home/ZKAEDI/.local/bin/node", "-e", node_js], text=True))
    mismatches = sum(1 for a, b in zip(c_out, w_out) if a != b)
    # Also check agreement with FP64 Horner away from exact threshold +/- 5e-4
    fp64_mismatches = 0
    for qv, wv in zip(inputs, w_out):
        lv = qv / 1024.0
        if abs(abs(lv) - 0.4144026833) > 5e-4:
            x = lv * lv
            pv = ((((C5 * x + C4) * x + C3) * x + C2) * x + C1) * x + C0
            exp = 1 if (pv > 0 and (DP_VAL * abs(lv) ** 3) < 1.0) else 0
            if wv != exp:
                fp64_mismatches += 1
    return {
        "corpus_size": len(inputs),
        "wasm_bytes": os.path.getsize(WASM_BIN),
        "mismatches_vs_gcc_c99": mismatches,
        "mismatches_vs_fp64_away_from_5e4_band": fp64_mismatches,
        "stable_count": sum(w_out),
    }


def measure_power_and_time(fn_launch, num_evals_per_call: int, duration_target: float = 2.2):
    samples = []
    stop_evt = threading.Event()

    def poller():
        while not stop_evt.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=power.draw", "--format=csv,noheader,nounits"],
                    text=True,
                    timeout=1.0,
                ).strip()
                if out:
                    samples.append(float(out.splitlines()[0]))
            except Exception:
                pass
            time.sleep(0.05)

    # Warmup
    for _ in range(5):
        fn_launch()
    torch.cuda.synchronize()

    t_pol = threading.Thread(target=poller, daemon=True)
    t_pol.start()
    iters = 0
    t0 = time.perf_counter()
    while True:
        fn_launch()
        iters += 1
        if iters % 20 == 0:
            torch.cuda.synchronize()
            if (time.perf_counter() - t0) >= duration_target:
                break
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - t0
    stop_evt.set()
    t_pol.join(timeout=1.0)

    mean_watts = float(np.mean(samples)) if samples else 0.0
    total_joules = mean_watts * elapsed
    total_evals = iters * num_evals_per_call
    evals_per_joule = total_evals / total_joules if total_joules > 0 else 0.0
    us_per_call = (elapsed / iters) * 1e6
    return {
        "iterations": iters,
        "total_evals": total_evals,
        "elapsed_sec": round(elapsed, 4),
        "us_per_8M_batch": round(us_per_call, 2),
        "mean_gpu_watts": round(mean_watts, 2),
        "power_samples": len(samples),
        "total_joules": round(total_joules, 3),
        "evals_per_sec": round(total_evals / elapsed, 1),
        "evals_per_joule": round(evals_per_joule, 1),
    }


def main():
    wasm_res = run_wasm_horner_1024()

    N = 8_388_608  # 2^23 points across [0, 1.5]
    lam = torch.linspace(0.0, 1.5, N, dtype=torch.float64, device="cuda")
    out_h = torch.empty(N, dtype=torch.int8, device="cuda")
    out_e = torch.empty(N, dtype=torch.int8, device="cuda")
    grid = (triton.cdiv(N, 256),)

    # Single correctness check & export compiled sm_120 PTX
    compiled_h = horner_stability_kernel[grid](lam, out_h, N, C0, C1, C2, C3, C4, C5, DP_VAL, BLOCK=256)
    complex_monodromy_eig_kernel[grid](lam, out_e, N, A0, B0, G0, A1, B1, G1, A2, B2, G2, DP_VAL, BLOCK=256)
    torch.cuda.synchronize()
    disagreements = int(torch.sum(out_h != out_e).item())
    if hasattr(compiled_h, "asm") and "ptx" in compiled_h.asm:
        with open(PTX_OUT, "w", encoding="utf-8") as f:
            f.write(compiled_h.asm["ptx"])
        ptx_lines = len(compiled_h.asm["ptx"].splitlines())
    else:
        ptx_lines = 0

    bench_h = measure_power_and_time(lambda: horner_stability_kernel[grid](lam, out_h, N, C0, C1, C2, C3, C4, C5, DP_VAL, BLOCK=256), N, 2.2)
    time.sleep(0.3)
    bench_e = measure_power_and_time(lambda: complex_monodromy_eig_kernel[grid](lam, out_e, N, A0, B0, G0, A1, B1, G1, A2, B2, G2, DP_VAL, BLOCK=256), N, 2.2)

    speedup_gpu = round(bench_e["us_per_8M_batch"] / max(bench_h["us_per_8M_batch"], 1e-6), 3)
    joule_gain = round(bench_h["evals_per_joule"] / max(bench_e["evals_per_joule"], 1e-6), 3)

    report = {
        "campaign": "POLYSILICON_WASM_TRITON_PTX_JOULES",
        "device_name": torch.cuda.get_device_name(0),
        "triton_version": triton.__version__,
        "wasm32_horner": wasm_res,
        "triton_sm120_ptx": {
            "N_points": N,
            "ptx_file": "kernels/zkaedi_horner_sm120.ptx",
            "ptx_lines": ptx_lines,
            "disagreements_horner_vs_eig": disagreements,
            "horner_kernel": bench_h,
            "complex_eigensolver_kernel": bench_e,
            "gpu_time_speedup": speedup_gpu,
            "evals_per_joule_gain": joule_gain,
        },
        "spirv_status": "NOT_SUPPORTED",
        "spirv_note": "Toolchain zcc.exe targets wasm32 and win64 PE32+ only; SPIR-V shader emission is not supported on this host.",
    }
    out_path = os.path.join(ROOT, "verification", "polysilicon_gpu_ptx_report.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2)

    print(json.dumps(report, indent=2))
    if wasm_res["mismatches_vs_gcc_c99"] != 0 or wasm_res["mismatches_vs_fp64_away_from_5e4_band"] != 0 or ptx_lines == 0 or disagreements != 0:
        sys.exit(1)


if __name__ == "__main__":
    main()
