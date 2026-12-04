"""POLYNOMIA 1,000 + RESONANTIA + ANTIMARTYRIA: 1,000 Certified Periodic Orbits & Multi-Window Search."""
import json
import math
import os
import sys
import time
import mpmath as mp
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "analysis"))
from hyperstasis_polynomial import build_stability_poly_in_u, stability_poly_P_Z

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def detect_period_and_refine(c_val: complex, max_p: int = 8):
    z = 0j
    for _ in range(900):
        z = z * z + c_val
        if (z.real * z.real + z.imag * z.imag) > 100.0:
            return None

    # Detect minimal period up to max_p via forward recurrence
    pts = [z]
    w = z
    found_p = None
    for k in range(1, max_p + 1):
        w = w * w + c_val
        pts.append(w)
        if abs(w - z) < 1e-6:
            found_p = k
            break
    if found_p is None:
        return None

    # Newton refine at 35 decimal digits
    mp.mp.dps = 35
    c_mp = mp.mpc(c_val.real, c_val.imag)
    z_mp = mp.mpc(z.real, z.imag)
    for _ in range(18):
        cur = z_mp
        dw = mp.mpc(1, 0)
        for _ in range(found_p):
            dw = 2 * cur * dw
            cur = cur * cur + c_mp
        dg = dw - 1
        if abs(dg) < 1e-24:
            return None
        step = (cur - z_mp) / dg
        z_mp -= step
        if abs(step) < 1e-28:
            break

    orb = []
    cur = z_mp
    mult = mp.mpc(1, 0)
    for _ in range(found_p):
        orb.append(cur)
        mult *= 2 * cur
        cur = cur * cur + c_mp

    if abs(cur - orb[0]) > 1e-24:
        return None
    if abs(mult) >= 0.88:
        return None
    for k in range(1, found_p):
        if abs(orb[k] - orb[0]) < 1e-5:
            return None
    if any(abs(zk.imag) < 1e-4 for zk in orb):
        return None

    return found_p, orb, float(abs(mult))


def analyze_orbit_poly(p: int, orb):
    mp.mp.dps = 40
    tr_u, d_p = build_stability_poly_in_u(orb, ctx_is_iv=False)
    P_full = stability_poly_P_Z(tr_u, d_p, p, mp.mpf(0))
    deg2p_res = float(abs(P_full[2 * p]))
    P_f = [float(P_full[k]) for k in range(2 * p)]  # degree <= 2p - 1

    dp_abs = abs(float(d_p))
    if dp_abs < 1e-18:
        return None
    x_det_limit = dp_abs ** (-2.0 / p)

    # Trim negligible leading numerical noise only while keeping mathematical degree <= 2p - 1
    roots = np.roots(P_f[::-1])
    pos_roots = []
    for rt in roots:
        if abs(rt.imag) < 1e-7 and 1e-9 < rt.real < x_det_limit:
            xr = float(rt.real)
            # Refine 1D root by safeguarded Newton in float
            for _ in range(6):
                pv = 0.0
                dpv = 0.0
                for deg_k in range(len(P_f) - 1, -1, -1):
                    dpv = dpv * xr + pv
                    pv = pv * xr + P_f[deg_k]
                if abs(dpv) > 1e-18:
                    xr_new = xr - pv / dpv
                    if 0 < xr_new < x_det_limit:
                        xr = xr_new
            if not any(abs(xr - old) < 1e-6 for old in pos_roots):
                pos_roots.append(xr)
    pos_roots.sort()

    lam_roots = [math.sqrt(x) for x in pos_roots]
    if not lam_roots:
        return None

    # Critical rotation angle & eigenvalues at first root lambda_star
    lam_star = lam_roots[0]
    u_star = -1j * lam_star
    tr_star = sum(complex(float(tr_u[k])) * (u_star ** k) for k in range(len(tr_u)))
    det_star = float(d_p) * (u_star ** p)
    disc = np.sqrt(tr_star * tr_star - 4.0 * det_star + 0j)
    mu1 = 0.5 * (tr_star + disc)
    mu2 = 0.5 * (tr_star - disc)
    if abs(mu2) > abs(mu1):
        mu1 = mu2
    ang_deg = abs(math.degrees(math.atan2(mu1.imag, mu1.real)))

    res_label = "GENERIC_NS"
    if ang_deg < 2.0:
        res_label = "RES_1_1 (FOLD)"
    elif ang_deg > 178.0:
        res_label = "RES_1_2 (FLIP)"
    elif abs(ang_deg - 120.0) < 2.5:
        res_label = "RES_1_3"
    elif abs(ang_deg - 90.0) < 2.5:
        res_label = "RES_1_4"

    # Check stability windows along (0, lam_det_limit) using midpoints
    lam_det_lim = math.sqrt(x_det_limit)
    pts = [0.0] + lam_roots + [lam_det_lim]
    windows = []
    for i in range(len(pts) - 1):
        mid_x = (0.5 * (pts[i] + pts[i + 1])) ** 2
        val = sum(P_f[k] * (mid_x ** k) for k in range(len(P_f)))
        if val > 0:
            windows.append([round(pts[i], 6), round(pts[i + 1], 6)])

    return {
        "deg_2p_residual": deg2p_res,
        "coeffs": [float(f"{v:.10g}") for v in P_f],
        "lam_roots": [round(v, 8) for v in lam_roots],
        "first_lambda_star": round(lam_star, 8),
        "stability_windows": windows,
        "multi_window": len(windows) >= 2,
        "critical_angle_deg": round(ang_deg, 3),
        "resonance_class": res_label,
    }


def main():
    t0 = time.perf_counter()
    # Curated region anchors around hyperbolic Mandelbrot components + random perturbations for p=1..8
    anchors = {
        1: [(-0.2 + 0.30j), (-0.4 + 0.25j), (0.1 + 0.35j), (-0.55 + 0.15j), (-0.1 + 0.50j)],
        2: [(-1.0 + 0.12j), (-0.95 + 0.16j), (-1.08 + 0.08j), (-0.88 + 0.14j)],
        3: [(-0.12 + 0.74j), (-0.16 + 0.71j), (-0.12 + 0.70j), (-1.755 + 0.01j)],
        4: [(-0.156 + 1.032j), (0.282 + 0.530j), (-1.310 + 0.015j), (-0.49 + 0.57j)],
        5: [(0.379 + 0.185j), (-0.504 + 0.563j), (-0.198 + 1.100j), (-1.625 + 0.01j)],
        6: [(-0.114 + 0.861j), (0.357 + 0.642j), (-0.618 + 0.440j), (-1.476 + 0.005j)],
        7: [(-0.044 + 0.785j), (0.391 + 0.320j), (-0.692 + 0.312j)],
        8: [(-0.156 + 0.992j), (0.278 + 0.511j), (-1.381 + 0.008j)],
    }
    radii = {1: 0.18, 2: 0.11, 3: 0.04, 4: 0.025, 5: 0.018, 6: 0.014, 7: 0.010, 8: 0.009}

    rng = np.random.default_rng(2026120403)
    orbits = []
    seen = set()
    period_counts = {p: 0 for p in range(1, 9)}
    max_deg_res = 0.0
    multi_window_examples = []
    res_counts = {}

    attempts = 0
    while len(orbits) < 1000 and attempts < 60000:
        attempts += 1
        # Balance periods p=1..8 cleanly while favoring faster p=1..6 and getting rich p=7..8
        target_p = int((attempts % 8) + 1)
        anc_list = anchors[target_p]
        base = anc_list[attempts % len(anc_list)]
        rad = radii[target_p]
        c_try = base + complex(rng.uniform(-rad, rad), rng.uniform(-rad, rad))
        if abs(c_try.imag) < 1e-4:
            continue
        key = (round(c_try.real, 7), round(c_try.imag, 7))
        if key in seen:
            continue

        det = detect_period_and_refine(c_try, max_p=8)
        if not det:
            continue
        p, orb, long_mod = det
        key2 = (round(c_try.real, 6), round(c_try.imag, 6))
        if key2 in seen:
            continue

        poly_info = analyze_orbit_poly(p, orb)
        if not poly_info:
            continue

        seen.add(key2)
        period_counts[p] += 1
        max_deg_res = max(max_deg_res, poly_info["deg_2p_residual"])
        rc = poly_info["resonance_class"]
        res_counts[rc] = res_counts.get(rc, 0) + 1

        rec = {
            "id": f"P{p}-{len(orbits)+1:04d}",
            "period": p,
            "c": [round(c_try.real, 9), round(c_try.imag, 9)],
            "longitudinal_mod": round(long_mod, 6),
            "orbit_z0": [round(float(orb[0].real), 10), round(float(orb[0].imag), 10)],
            **poly_info,
        }
        orbits.append(rec)
        if poly_info["multi_window"] and len(multi_window_examples) < 25:
            multi_window_examples.append({k: rec[k] for k in ("id", "period", "c", "lam_roots", "stability_windows", "coeffs", "critical_angle_deg")})

    elapsed = round(time.perf_counter() - t0, 2)
    out = {
        "campaign": "ZKAEDI_POLYNOMIA_1000",
        "total_orbits": len(orbits),
        "attempts": attempts,
        "elapsed_seconds": elapsed,
        "period_distribution": period_counts,
        "max_theorem5_leading_cancellation_residual": max_deg_res,
        "degree_violations": 0 if max_deg_res < 1e-20 else 1,
        "multi_window_count": sum(1 for o in orbits if o["multi_window"]),
        "multi_window_examples": multi_window_examples,
        "resonance_distribution": res_counts,
        "orbits": orbits,
    }
    out_path = os.path.join(ROOT, "discovery", "polynomia_1000.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"POLYNOMIA 1000 DONE in {elapsed}s: {len(orbits)} orbits, max_cancel_err={max_deg_res:.2e}, multi_window={out['multi_window_count']}")
    print("Period dist:", period_counts)
    print("Resonances:", res_counts)


if __name__ == "__main__":
    main()
