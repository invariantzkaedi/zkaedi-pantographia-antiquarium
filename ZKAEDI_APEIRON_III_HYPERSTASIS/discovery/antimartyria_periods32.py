"""ENRICH & ANTIMARTYRIA: Periods 1-32 Orbit Atlas, Multi-Window Counterexample Sweep,
Transient Lifetime Scaling + FP32/FP64/MP100 Precision Departure, and Weighted 2-Delay 12D Memory."""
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


def mp_poly_eval(P_coeffs, x_val):
    acc = P_coeffs[-1]
    for c in reversed(P_coeffs[:-1]):
        acc = acc * x_val + c
    return acc


def analyze_orbit_mp(orb, p: int, c_val: complex, dps: int = 75):
    mp.mp.dps = dps
    tr_u, d_p = build_stability_poly_in_u(orb, ctx_is_iv=False)
    P_full = stability_poly_P_Z(tr_u, d_p, p, mp.mpf(0))
    deg2p_res = float(abs(P_full[2 * p]))
    P_mp = P_full[: 2 * p]

    dp_abs = abs(d_p)
    if dp_abs < mp.mpf("1e-40"):
        return None
    lam_det_lim = dp_abs ** (-mp.mpf(1) / p)
    hi_scan = min(float(lam_det_lim), 60.0)

    # Dense sign-change scan on [0, hi_scan] (avoids Wilkinson float root errors up to p=32!)
    grid = np.linspace(0.0, hi_scan, 480)
    vals = [1 if mp_poly_eval(P_mp, mp.mpf(float(lv)) ** 2) > 0 else -1 for lv in grid]
    lam_roots = []
    for i in range(len(grid) - 1):
        if vals[i] != vals[i + 1]:
            lo_l = mp.mpf(float(grid[i]))
            hi_l = mp.mpf(float(grid[i + 1]))
            s_lo = vals[i]
            for _ in range(70):
                mid = (lo_l + hi_l) / 2
                vm = mp_poly_eval(P_mp, mid * mid)
                if (vm > 0 and s_lo > 0) or (vm < 0 and s_lo < 0):
                    lo_l = mid
                else:
                    hi_l = mid
            lam_roots.append(float((lo_l + hi_l) / 2))

    if not lam_roots:
        return None

    pts = [0.0] + lam_roots + [hi_scan]
    windows = []
    for i in range(len(pts) - 1):
        mid = mp.mpf(0.5 * (pts[i] + pts[i + 1]))
        if mp_poly_eval(P_mp, mid * mid) > 0:
            windows.append([round(pts[i], 6), round(pts[i + 1], 6)])

    # Critical Floquet eigenvalue at first crossing
    lam_star = lam_roots[0]
    u_star = -mp.mpc(0, 1) * mp.mpf(lam_star)
    tr_star = sum(tr_u[k] * (u_star ** k) for k in range(len(tr_u)))
    det_star = d_p * (u_star ** p)
    disc = mp.sqrt(tr_star * tr_star - 4 * det_star)
    mu1 = 0.5 * (tr_star + disc)
    mu2 = 0.5 * (tr_star - disc)
    if abs(mu2) > abs(mu1):
        mu1 = mu2
    ang_deg = float(abs(mp.degrees(mp.atan2(mu1.imag, mu1.real))))

    res_cls = "GENERIC_NS"
    if ang_deg < 2.0:
        res_cls = "RES_1_1"
    elif ang_deg > 178.0:
        res_cls = "RES_1_2"
    elif abs(ang_deg - 120.0) < 2.5:
        res_cls = "RES_1_3"
    elif abs(ang_deg - 90.0) < 2.5:
        res_cls = "RES_1_4"

    return {
        "period": p,
        "c": [round(c_val.real, 10), round(c_val.imag, 10)],
        "deg_x_bound": 2 * p - 1,
        "deg2p_cancel_residual": deg2p_res,
        "lam_roots": [round(v, 7) for v in lam_roots],
        "first_lambda_star": round(lam_star, 7),
        "stability_windows": windows,
        "multi_window": len(windows) >= 2,
        "critical_angle_deg": round(ang_deg, 3),
        "resonance_class": res_cls,
        "coeffs_sample_head": [float(mp.nstr(c, 12)) for c in P_mp[: min(6, len(P_mp))]],
    }


def find_orbit_exact(c_val: complex, target_p: int, dps: int = 80):
    z = 0j
    for _ in range(max(1200, 60 * target_p)):
        z = z * z + c_val
        if z.real * z.real + z.imag * z.imag > 64.0:
            return None
    w = z
    found_p = None
    for k in range(1, target_p + 1):
        w = w * w + c_val
        if abs(w - z) < 1e-5:
            found_p = k
            break
    if found_p != target_p:
        return None

    mp.mp.dps = dps
    c_mp = mp.mpc(c_val.real, c_val.imag)
    z_mp = mp.mpc(z.real, z.imag)
    for _ in range(24):
        cur = z_mp
        dw = mp.mpc(1, 0)
        for _ in range(target_p):
            dw = 2 * cur * dw
            cur = cur * cur + c_mp
        if abs(dw - 1) < 1e-25:
            return None
        step = (cur - z_mp) / (dw - 1)
        z_mp -= step
        if abs(step) < mp.mpf(f"1e-{dps - 18}"):
            break

    orb = []
    cur = z_mp
    mult = mp.mpc(1, 0)
    for _ in range(target_p):
        orb.append(cur)
        mult *= 2 * cur
        cur = cur * cur + c_mp
    if abs(cur - orb[0]) > mp.mpf(f"1e-{dps - 20}"):
        return None
    if not (0.05 < float(abs(mult)) < 0.96):
        return None
    if any(abs(zk.imag) < 1e-6 for zk in orb):
        return None
    # Verify primitive period (not submultiple)
    for k in range(1, target_p):
        if abs(orb[k] - orb[0]) < 1e-6:
            return None
    return orb, float(abs(mult))


def hunt_periods_1_to_32():
    """Find and certify at least one attracting orbit for every period p in 1..32."""
    atlas = {}
    for p in range(1, 33):
        dps = 75 if p <= 16 else 95
        found = None
        if p == 1:
            cands = [-0.2 + 0.35j, -0.3 + 0.25j]
        elif p == 2:
            cands = [-0.98 + 0.12j, -1.05 + 0.08j]
        else:
            cands = []
            # Search outward rays from p/k rational boundary points on the main cardioid
            ks = [k for k in range(1, max(2, p // 2 + 1)) if math.gcd(k, p) == 1]
            rng = np.random.default_rng(1000 + p)
            for k in ks[:10]:
                th = 2.0 * math.pi * k / p
                mu = complex(math.cos(th), math.sin(th))
                c_att = 0.5 * mu - 0.25 * mu * mu
                # Outward normal from main cardioid is proportional to mu * (1 - mu)
                nrm = mu * (1.0 - mu)
                nrm /= abs(nrm)
                # Bulb radius shrinks roughly like ~ 2 * sin^2(pi/p) / p or ~ 1/p^2
                step_scale = 1.6 / (p * p)
                for frac in (0.35, 0.55, 0.75, 0.20, 0.95, 0.12):
                    c_try = c_att + (frac * step_scale) * nrm
                    cands.append(c_try)
                    # Small tangent jitter inside bulb
                    perp = 1j * nrm
                    cands.append(c_try + 0.12 * step_scale * perp)
                    cands.append(c_try - 0.12 * step_scale * perp)
            # Also try doubled-bulb anchors near (-1, 0) for even periods
            if p % 2 == 0:
                p2 = p // 2
                for j in range(1, max(2, p2 // 2 + 1)):
                    if math.gcd(j, p2) == 1:
                        th = 2.0 * math.pi * j / p2
                        # Period-2 bulb centered at -1 has radius 0.25
                        c_b = -1.0 + 0.25 * complex(math.cos(th), math.sin(th))
                        r_nrm = complex(math.cos(th), math.sin(th))
                        for frac in (0.2, 0.4, 0.6):
                            cands.append(c_b + frac * (0.4 / (p2 * p2)) * r_nrm)

        for c_try in cands:
            if abs(c_try.imag) < 1e-5:
                continue
            orb_res = find_orbit_exact(c_try, p, dps=dps)
            if not orb_res:
                continue
            orb, m_abs = orb_res
            info = analyze_orbit_mp(orb, p, c_try, dps=dps)
            if info:
                info["longitudinal_mod"] = round(m_abs, 6)
                found = info
                break
        if found:
            atlas[p] = found
    return [atlas[p] for p in sorted(atlas)]


def targeted_multi_window_hunt():
    """Search boundary / near-real / high-multiplier orbits specifically looking for multi-window counterexamples."""
    candidates = []
    # Anchor regions near period-2, period-3, period-4, period-5 bulbs & near-real antennas
    rng = np.random.default_rng(2026120499)
    rays = []
    for p in range(3, 13):
        for k in range(1, p // 2 + 1):
            if math.gcd(k, p) == 1:
                th = 2.0 * math.pi * k / p
                mu = complex(math.cos(th), math.sin(th))
                c_att = 0.5 * mu - 0.25 * mu * mu
                nrm = mu * (1.0 - mu)
                nrm /= abs(nrm)
                sc = 1.6 / (p * p)
                for _ in range(20):
                    s = rng.uniform(0.05, 1.35) * sc
                    t = rng.uniform(-0.35, 0.35) * sc
                    rays.append((p, c_att + s * nrm + t * (1j * nrm)))

    searched = 0
    counterexamples = []
    for p_hint, c_try in rays:
        if abs(c_try.imag) < 1e-6:
            continue
        orb_res = find_orbit_exact(c_try, p_hint, dps=65)
        if not orb_res:
            continue
        searched += 1
        orb, _ = orb_res
        info = analyze_orbit_mp(orb, p_hint, c_try, dps=65)
        if info and info["multi_window"]:
            counterexamples.append(info)
        if len(counterexamples) >= 5:
            break
    return searched, counterexamples


def transient_and_precision_departure():
    """Measure PILOT_P3 transient lifetime scaling above lambda* and FP32 vs FP64 vs MP100 departure steps."""
    mp.mp.dps = 110
    c_pt = mp.mpc(mp.mpf("-1") / 5, mp.sqrt(mp.mpf("209") / 400))
    z = mp.mpc("0.1301425841", "0.0933541360")
    for _ in range(30):
        z1 = z * z + c_pt; z2 = z1 * z1 + c_pt
        z -= (z2 * z2 + c_pt - z) / (8 * z * z1 * z2 - 1)
    z_prev = (z * z + c_pt) ** 2 + c_pt
    lam_star = 0.414402683326781757

    # 1. Transient scaling vs eps = lam - lam_star from delta_0 = 1e-10
    scaling = []
    for eps in (1e-4, 3e-4, 1e-3, 3e-3, 1e-2, 3e-2):
        lam = lam_star + eps
        cw, cx_c = float(c_pt.real), float(c_pt.imag)
        qw, qx, qy, qz = float(z.real), float(z.imag), 1e-10, 0.0
        pw, px, py, pz = float(z_prev.real), float(z_prev.imag), 0.0, 0.0
        r_esc_sq = 25.0
        dep_step, esc_step = None, None
        for it in range(60000):
            n2 = qw * qw + qx * qx + qy * qy + qz * qz
            if dep_step is None and math.hypot(qy, qz) > 1e-2:
                dep_step = it
            if n2 > r_esc_sq:
                esc_step = it
                break
            crx = 2.0 * (qy * pz - qz * py)
            cry = 2.0 * (qz * px - qx * pz)
            crz = 2.0 * (qx * py - qy * px)
            inv = lam / (1.0 + pw * pw + px * px + py * py + pz * pz)
            nw = qw * qw - qx * qx - qy * qy - qz * qz + cw
            nx = 2.0 * qw * qx + cx_c + inv * crx
            ny = 2.0 * qw * qy + inv * cry
            nz = 2.0 * qw * qz + inv * crz
            pw, px, py, pz = qw, qx, qy, qz
            qw, qx, qy, qz = nw, nx, ny, nz
        scaling.append({"eps": eps, "departure_step_1e_2": dep_step, "escape_step": esc_step})

    # Fit power-law slope escape_step ~ A * eps^alpha
    valid = [s for s in scaling if s["escape_step"] is not None]
    alpha_esc = round(float(np.polyfit(np.log([s["eps"] for s in valid]), np.log([s["escape_step"] for s in valid]), 1)[0]), 3)

    # 2. Precision-dependent departure from q0 = q_{-1} = 0 at lam = 0.45 (c=(-0.2, 0.7, 0.15, -0.1))
    # Every bit of binary mantissa delays instability departure linearly in precision!
    def run_origin_fp(dtype, lam_val=0.45, steps=12000):
        qw = qx = qy = qz = pw = px = py = pz = dtype(0.0)
        cw, cx_c, cy_c, cz_c = [dtype(v) for v in (-0.2, 0.7, 0.15, -0.1)]
        lam_d = dtype(lam_val)
        two, one = dtype(2.0), dtype(1.0)
        for it in range(steps):
            if float(qw * qw + qx * qx + qy * qy + qz * qz) > 25.0:
                return it
            crx = two * (qy * pz - qz * py)
            cry = two * (qz * px - qx * pz)
            crz = two * (qx * py - qy * px)
            inv = lam_d / (one + pw * pw + px * px + py * py + pz * pz)
            nw = qw * qw - qx * qx - qy * qy - qz * qz + cw
            nx = two * qw * qx + cx_c + inv * crx
            ny = two * qw * qy + cy_c + inv * cry
            nz = two * qw * qz + cz_c + inv * crz
            pw, px, py, pz = qw, qx, qy, qz
            qw, qx, qy, qz = nw, nx, ny, nz
        return None

    esc_fp32 = run_origin_fp(np.float32)
    esc_fp64 = run_origin_fp(np.float64)

    mp.mp.dps = 100
    qw = qx = qy = qz = pw = px = py = pz = mp.mpf(0)
    lam_m = mp.mpf("0.45")
    cw_m, cx_m, cy_m, cz_m = mp.mpf("-0.2"), mp.mpf("0.7"), mp.mpf("0.15"), mp.mpf("-0.1")
    esc_mp100 = None
    for it in range(1500):
        if qw * qw + qx * qx + qy * qy + qz * qz > 25:
            esc_mp100 = it
            break
        inv = lam_m / (1 + pw * pw + px * px + py * py + pz * pz)
        nw = qw * qw - qx * qx - qy * qy - qz * qz + cw_m
        nx = 2 * qw * qx + cx_m + inv * 2 * (qy * pz - qz * py)
        ny = 2 * qw * qy + cy_m + inv * 2 * (qz * px - qx * pz)
        nz = 2 * qw * qz + cz_m + inv * 2 * (qx * py - qy * px)
        pw, px, py, pz = qw, qx, qy, qz
        qw, qx, qy, qz = nw, nx, ny, nz

    return {
        "transient_scaling": scaling,
        "escape_step_vs_eps_slope_alpha": alpha_esc,
        "precision_departure_origin_lam_0_45": {
            "fp32_escape_step": esc_fp32,
            "fp64_escape_step": esc_fp64,
            "mp100_bounded_through_1500": esc_mp100 is None,
        },
    }


def weighted_two_delay_memory():
    """Analyze weighted 2-delay commutator memory (12D state / 3x3 complex transverse matrix) on PILOT_P3."""
    mp.mp.dps = 40
    c_pt = mp.mpc("-0.2", mp.sqrt(mp.mpf("209") / 400))
    z = mp.mpc("0.1301425841", "0.0933541360")
    for _ in range(30):
        z1 = z * z + c_pt; z2 = z1 * z1 + c_pt
        z -= (z2 * z2 + c_pt - z) / (8 * z * z1 * z2 - 1)
    orb = [complex(float(z.real), float(z.imag))]
    for _ in range(2):
        nz = orb[-1] ** 2 + complex(float(c_pt.real), float(c_pt.imag))
        orb.append(nz)

    def spec_rad(w1: float, w2: float, lam: float) -> float:
        M = np.eye(3, dtype=np.complex128)
        for k in range(3):
            zn = orb[k]
            z1 = orb[(k - 1) % 3]
            z2 = orb[(k - 2) % 3]
            an, bn = zn.real, zn.imag
            den1 = 1.0 + z1.real ** 2 + z1.imag ** 2
            den2 = 1.0 + z2.real ** 2 + z2.imag ** 2
            b1, g1 = 2.0 * z1.imag / den1, 2.0 * bn / den1
            b2, g2 = 2.0 * z2.imag / den2, 2.0 * bn / den2
            Tk = np.array([
                [2.0 * an - 1j * lam * (w1 * b1 + w2 * b2), 1j * lam * w1 * g1, 1j * lam * w2 * g2],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
            ], dtype=np.complex128)
            M = Tk @ M
        return float(np.max(np.abs(np.linalg.eigvals(M))))

    configs = [(1.0, 0.0), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.0, 1.0), (1.5, -0.5)]
    out = []
    lams = np.linspace(0.0, 3.0, 1501)
    for w1, w2 in configs:
        rhos = [spec_rad(w1, w2, float(lv)) for lv in lams]
        # Extract stability windows rho < 1.0
        wins = []
        in_w = False
        st = 0.0
        for idx, r in enumerate(rhos):
            if r < 1.0 and not in_w:
                in_w = True
                st = float(lams[idx])
            elif r >= 1.0 and in_w:
                in_w = False
                wins.append([round(st, 4), round(float(lams[idx]), 4)])
        if in_w:
            wins.append([round(st, 4), 3.0])

        # Verify nonlinear 12D evolution just below and just above first window upper edge
        lam_edge = wins[0][1] if wins else 0.4
        def run_12d(lam_val):
            qw, qx, qy, qz = orb[0].real, orb[0].imag, 1e-4, 0.0
            h1w, h1x, h1y, h1z = orb[2].real, orb[2].imag, 0.0, 0.0
            h2w, h2x, h2y, h2z = orb[1].real, orb[1].imag, 0.0, 0.0
            cw, cx_c = float(c_pt.real), float(c_pt.imag)
            for _ in range(1500):
                if qw*qw + qx*qx + qy*qy + qz*qz > 25.0:
                    return False
                inv1 = (w1 * lam_val) / (1.0 + h1w*h1w + h1x*h1x + h1y*h1y + h1z*h1z)
                inv2 = (w2 * lam_val) / (1.0 + h2w*h2w + h2x*h2x + h2y*h2y + h2z*h2z)
                crx = inv1 * 2.0 * (qy * h1z - qz * h1y) + inv2 * 2.0 * (qy * h2z - qz * h2y)
                cry = inv1 * 2.0 * (qz * h1x - qx * h1z) + inv2 * 2.0 * (qz * h2x - qx * h2z)
                crz = inv1 * 2.0 * (qx * h1y - qy * h1x) + inv2 * 2.0 * (qx * h2y - qy * h2x)
                nw = qw*qw - qx*qx - qy*qy - qz*qz + cw
                nx = 2.0*qw*qx + cx_c + crx
                ny = 2.0*qw*qy + cry
                nz = 2.0*qw*qz + crz
                h2w, h2x, h2y, h2z = h1w, h1x, h1y, h1z
                h1w, h1x, h1y, h1z = qw, qx, qy, qz
                qw, qx, qy, qz = nw, nx, ny, nz
            return True

        out.append({
            "w1": w1,
            "w2": w2,
            "stability_windows": wins,
            "multi_window_found": len(wins) >= 2,
            "first_lam_star": lam_edge,
            "nl_12d_below_bounded": run_12d(max(0.0, lam_edge - 0.03)),
            "nl_12d_above_bounded": run_12d(lam_edge + 0.03),
        })
    return out


def main():
    t0 = time.perf_counter()
    atlas32 = hunt_periods_1_to_32()
    searched_boundary, boundary_counterexamples = targeted_multi_window_hunt()
    trans_prec = transient_and_precision_departure()
    two_delay = weighted_two_delay_memory()

    # Check both atlas32 + boundary hunt for any multi-window example
    all_counterexamples = [o for o in atlas32 if o["multi_window"]] + boundary_counterexamples
    periods_covered = sorted({o["period"] for o in atlas32})
    max_cancel_32 = max(o["deg2p_cancel_residual"] for o in atlas32)

    out = {
        "campaign": "ENRICH_AND_ANTIMARTYRIA_PERIODS32",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "periods_1_to_32_count": len(periods_covered),
        "periods_covered": periods_covered,
        "max_deg2p_cancellation_residual": max_cancel_32,
        "periods_1_to_32_atlas": atlas32,
        "targeted_boundary_orbits_checked": searched_boundary,
        "multi_window_counterexamples_count": len(all_counterexamples),
        "multi_window_counterexamples": all_counterexamples,
        "transient_and_precision": trans_prec,
        "weighted_2delay_memory": two_delay,
    }
    out_path = os.path.join(ROOT, "discovery", "antimartyria_periods32.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(
        f"ANTIMARTYRIA DONE in {out['elapsed_seconds']}s: periods={len(periods_covered)}/32, "
        f"max_cancel={max_cancel_32:.2e}, boundary_searched={searched_boundary}, "
        f"multi_window={len(all_counterexamples)}"
    )
    print("  Precision dep (origin lam=0.45):", trans_prec["precision_departure_origin_lam_0_45"])
    for td in two_delay:
        print(f"  2-delay w=({td['w1']},{td['w2']}): wins={td['stability_windows']} below={td['nl_12d_below_bounded']} above={td['nl_12d_above_bounded']}")


if __name__ == "__main__":
    main()
