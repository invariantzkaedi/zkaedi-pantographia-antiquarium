"""LYAPUNOVIA & ROTATORIA: Nonlinear Bifurcation Classification (Supercritical Rotors vs Subcritical Collapse)."""
import json
import math
import os
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def eval_off_plane(c_c: complex, orb_z, lam: float, eps0: float, steps: int = 4096):
    """Evolve 8D orbit initialized with transverse perturbation eps0 along j-axis, tracking i and (j,k) amplitude."""
    u = np.array([1.0, 0.0, 0.0])  # Embed C inside (w, x), making (y, z) purely transverse!
    # Notice SO(3) equivariance proven in APEIRON OMEGA guarantees (w, x) vs (y, z) is exact conjugate representation
    qw, qx = orb_z[0][0], orb_z[0][1]
    qy, qz = eps0, 0.0
    pw, px, py, pz = orb_z[-1][0], orb_z[-1][1], 0.0, 0.0

    cw, cx_c = c_c.real, c_c.imag
    r_esc_sq = (0.5 * (1.0 + abs(lam) + math.sqrt((1.0 + abs(lam)) ** 2 + 4.0 * abs(c_c)))) ** 2 + 4.0

    perp_hist = np.empty(steps, dtype=np.float64)
    traj_3d = []
    for it in range(steps):
        n2 = qw * qw + qx * qx + qy * qy + qz * qz
        if n2 > r_esc_sq:
            return False, it, None, traj_3d

        perp_amp = math.hypot(qy, qz)
        perp_hist[it] = perp_amp
        if steps - it <= 384:
            traj_3d.append([round(qw, 5), round(qx, 5), round(qy, 5), round(qz, 5)])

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

    tail = perp_hist[-1024:]
    rms_tail = float(np.sqrt(np.mean(tail * tail)))
    # Dominant FFT frequency on transverse projection y_n (using stored tail if supercritical)
    fft_freq = None
    if len(traj_3d) >= 128 and rms_tail > 1e-4:
        ys = np.array([row[2] for row in traj_3d], dtype=np.float64)
        ys = ys - np.mean(ys)
        spec = np.abs(np.fft.rfft(ys))
        spec[0] = 0.0
        k_pk = int(np.argmax(spec))
        fft_freq = round(float(k_pk) / float(len(ys)), 5)

    return True, -1, {"rms_tail": rms_tail, "winding_freq": fft_freq}, traj_3d


def analyze_subject(label: str, c_c: complex, p: int, lam_star: float, critical_ang: float):
    # Locate exact orbit in FP64
    z = 0j
    for _ in range(1500):
        z = z * z + c_c
    for _ in range(25):
        w = z
        dw = 1 + 0j
        for _ in range(p):
            dw = 2 * w * dw
            w = w * w + c_c
        z -= (w - z) / (dw - 1)
    orb = []
    cur = z
    for _ in range(p):
        orb.append((cur.real, cur.imag))
        cur = cur * cur + c_c

    deltas = [0.002, 0.005, 0.01, 0.02, 0.04]
    scaling = []
    saved_rotor = None

    for d in deltas:
        lam = lam_star + d
        ok, esc, stats, traj = eval_off_plane(c_c, orb, lam, eps0=1e-4, steps=4096)
        scaling.append({
            "delta_lam": d,
            "lam": round(lam, 6),
            "bounded_4096": ok,
            "esc_step": esc,
            "rms_transverse_amp": round(stats["rms_tail"], 6) if stats else None,
            "fft_winding_freq": stats["winding_freq"] if stats else None,
        })
        if ok and stats and stats["rms_tail"] > 1e-4 and saved_rotor is None:
            saved_rotor = {"lam": round(lam, 6), "trajectory_384": traj}

    bounded_above = [s for s in scaling if s["bounded_4096"] and (s["rms_transverse_amp"] or 0) > 1e-4]
    alpha_fit = None
    if len(bounded_above) >= 2:
        xs = np.log([s["delta_lam"] for s in bounded_above])
        ys = np.log([s["rms_transverse_amp"] for s in bounded_above])
        alpha_fit = round(float(np.polyfit(xs, ys, 1)[0]), 3)

    # Probe subcritical basin boundary below lambda_star if immediate escape above
    subcrit_esc_amp = None
    for eps_try in (1e-3, 1e-2, 5e-2, 1e-1):
        ok_b, esc_b, _, _ = eval_off_plane(c_c, orb, lam_star - 0.01, eps0=eps_try, steps=1024)
        if not ok_b:
            subcrit_esc_amp = eps_try
            break

    bif_type = "SUPERCRITICAL_ROTOR_TORUS" if len(bounded_above) >= 2 else "SUBCRITICAL_COLLAPSE"
    return {
        "label": label,
        "c_complex": [c_c.real, c_c.imag],
        "period": p,
        "lambda_star": round(lam_star, 8),
        "linear_theta_over_360": round(critical_ang / 360.0, 5),
        "bifurcation_class": bif_type,
        "amplitude_scaling_exponent_alpha": alpha_fit,
        "subcritical_instability_kick": subcrit_esc_amp,
        "post_threshold_sweep": scaling,
        "sample_rotor_orbit": saved_rotor,
    }


def main():
    t0 = time.perf_counter()
    with open(os.path.join(ROOT, "discovery", "polynomia_1000.json"), "r", encoding="utf-8") as f:
        poly_db = json.load(f)

    # Analyze Pilot Period-3 + P2-05 (-0.98+0.12j) + 6 diverse Generic Neimark-Sacker systems across p=1..4
    subjects = [
        ("PILOT_P3", -0.2 + math.sqrt(0.5225) * 1j, 3, 0.4144026833, 61.1808),
        ("ANASTASIS_P2_05", -0.98 + 0.12j, 2, 2.3354620003, 108.5),
    ]
    picked_p = set()
    for o in poly_db["orbits"]:
        if o["period"] in (1, 2, 3, 4) and o["resonance_class"] == "GENERIC_NS" and (o["period"], round(o["c"][0], 1)) not in picked_p:
            picked_p.add((o["period"], round(o["c"][0], 1)))
            subjects.append((o["id"], complex(o["c"][0], o["c"][1]), o["period"], o["first_lambda_star"], o["critical_angle_deg"]))
            if len(subjects) >= 8:
                break

    analyses = [analyze_subject(*s) for s in subjects]
    sup_cnt = sum(1 for a in analyses if a["bifurcation_class"] == "SUPERCRITICAL_ROTOR_TORUS")

    out = {
        "campaign": "LYAPUNOVIA_ROTATORIA",
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "subjects_tested": len(analyses),
        "supercritical_rotor_count": sup_cnt,
        "subcritical_collapse_count": len(analyses) - sup_cnt,
        "analyses": analyses,
    }
    out_path = os.path.join(ROOT, "discovery", "lyapunovia_rotors.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"LYAPUNOVIA DONE in {out['elapsed_seconds']}s: {sup_cnt} supercritical rotors, {len(analyses)-sup_cnt} subcritical collapses")
    for a in analyses:
        print(f"  {a['label']} (p={a['period']}, lam*={a['lambda_star']}): {a['bifurcation_class']} alpha={a['amplitude_scaling_exponent_alpha']}")


if __name__ == "__main__":
    main()
