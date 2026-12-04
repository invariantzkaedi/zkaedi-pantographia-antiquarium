"""ANAGNORISIS II: 100 Unseen Holdout Parameters Predicted Strictly from Polynomial P_Z(x)=0 & Tested on RTX 5070."""
import hashlib
import json
import math
import os
import time
import numpy as np
import torch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    t0 = time.perf_counter()
    with open(os.path.join(ROOT, "discovery", "polynomia_1000.json"), "r", encoding="utf-8") as f:
        poly_db = json.load(f)

    # Phase A: Pick 100 genuinely unseen orbits (stride across periods 1..6) using ONLY polynomial-root predictions
    pool = [o for o in poly_db["orbits"] if 1 <= o["period"] <= 6 and o["first_lambda_star"] > 0.05]
    stride = max(1, len(pool) // 100)
    selected = pool[::stride][:100]

    rng = np.random.default_rng(20261204100)
    predictions = []
    for o in selected:
        u = rng.normal(size=3)
        u /= np.linalg.norm(u)
        c_c = complex(o["c"][0], o["c"][1])
        predictions.append({
            "id": o["id"],
            "period": o["period"],
            "c_complex": o["c"],
            "c_quaternion": [round(float(v), 12) for v in [c_c.real, *(c_c.imag * u)]],
            "unit_axis": [round(float(v), 12) for v in u],
            "z0": o["orbit_z0"],
            "predicted_lambda_star_poly": o["first_lambda_star"],
            "resonance_class": o["resonance_class"],
        })

    frozen_path = os.path.join(ROOT, "discovery", "anagnorisis_100_frozen.json")
    raw = json.dumps({"phase": "FROZEN_100_POLY_PREDICTIONS", "predictions": predictions}, indent=2).encode("utf-8")
    with open(frozen_path, "wb") as f:
        f.write(raw)
    sha = hashlib.sha256(raw).hexdigest()
    print(f"PHASE A FROZEN 100 HOLDOUTS: sha256={sha}")

    # Phase B: Blinded RTX 5070 CUDA FP64 Verification
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA not available")

    confirmed = 0
    post_rotors = 0
    results = []
    N_pts = 2048

    for item in predictions:
        c_c = complex(*item["c_complex"])
        c_q = item["c_quaternion"]
        u = np.array(item["unit_axis"], dtype=np.float64)
        lam_star = item["predicted_lambda_star_poly"]
        p = item["period"]

        # Recover exact FP64 periodic orbit from refined z0 seed
        z = complex(*item["z0"])
        cur = z
        for _ in range(p - 1):
            cur = cur * cur + c_c
        zp = cur  # z_{p-1} = predecessor of z0!

        ref = np.array([1.0, 0.0, 0.0]) if abs(u[0]) < 0.8 else np.array([0.0, 1.0, 0.0])
        v1 = np.cross(u, ref)
        v1 /= np.linalg.norm(v1)
        v2 = np.cross(u, v1)

        th = rng.uniform(0, 2 * math.pi, size=N_pts)
        rad = rng.uniform(0.5e-4, 1.5e-4, size=N_pts)
        eta = rad[:, None] * (np.cos(th)[:, None] * v1[None, :] + np.sin(th)[:, None] * v2[None, :])

        q0_base = np.array([z.real, *(z.imag * u)], dtype=np.float64)
        qp_base = np.array([zp.real, *(zp.imag * u)], dtype=np.float64)
        q0_init = np.repeat(q0_base[None, :], N_pts, axis=0)
        q0_init[:, 1:] += eta
        qp_init = np.repeat(qp_base[None, :], N_pts, axis=0)

        t_u = torch.tensor(u, dtype=torch.float64, device="cuda")
        t_c = torch.tensor(c_q, dtype=torch.float64, device="cuda")
        r_esc = 0.5 * (1.0 + 2.0 * lam_star + math.sqrt((1.0 + 2.0 * lam_star) ** 2 + 4.0 * abs(c_c)))
        r_esc_sq = r_esc * r_esc

        mult_res = {}
        for mult in (0.88, 0.97, 1.03, 1.12):
            lam = lam_star * mult
            q = torch.tensor(q0_init, dtype=torch.float64, device="cuda")
            qp = torch.tensor(qp_init, dtype=torch.float64, device="cuda")
            escaped = torch.zeros(N_pts, dtype=torch.bool, device="cuda")
            max_perp = torch.zeros(N_pts, dtype=torch.float64, device="cuda")

            for _ in range(1024):
                n2 = torch.sum(q * q, dim=1)
                escaped |= (n2 > r_esc_sq)
                active = ~escaped
                if not torch.any(active):
                    break

                im = q[:, 1:]
                proj = torch.sum(im * t_u[None, :], dim=1, keepdim=True) * t_u[None, :]
                pnorm = torch.linalg.norm(im - proj, dim=1)
                max_perp = torch.where(active, torch.maximum(max_perp, pnorm), max_perp)

                cr = 2.0 * torch.linalg.cross(q[:, 1:], qp[:, 1:], dim=1)
                inv = lam / (1.0 + torch.sum(qp * qp, dim=1, keepdim=True))
                qw = q[:, 0:1]
                qim = q[:, 1:]
                nw = qw * qw - torch.sum(qim * qim, dim=1, keepdim=True) + t_c[0]
                nim = 2.0 * qw * qim + t_c[1:][None, :] + inv * cr
                qn = torch.cat([nw, nim], dim=1)
                qp = torch.where(active[:, None], q, qp)
                q = torch.where(active[:, None], qn, q)

            non_esc = ~escaped
            n_non = int(torch.sum(non_esc).item())
            fin_perp = None
            if n_non > 0:
                im = q[non_esc, 1:]
                proj = torch.sum(im * t_u[None, :], dim=1, keepdim=True) * t_u[None, :]
                fin_perp = float(torch.mean(torch.linalg.norm(im - proj, dim=1)).item())

            mult_res[str(mult)] = {
                "non_escaped": n_non,
                "max_perp": float(torch.mean(max_perp).item()),
                "final_perp": fin_perp,
            }

        sub_ok = (
            mult_res["0.88"]["non_escaped"] == N_pts
            and (mult_res["0.88"]["final_perp"] or 1.0) < 1e-5
            and mult_res["0.97"]["non_escaped"] == N_pts
            and (mult_res["0.97"]["final_perp"] or 1.0) < 1e-4
        )
        sup_ok = (
            mult_res["1.03"]["max_perp"] > 5e-3
            and mult_res["1.12"]["max_perp"] > 5e-3
        )
        is_rotor = (
            mult_res["1.03"]["non_escaped"] > 0
            and (mult_res["1.03"]["final_perp"] or 0.0) > 1e-4
        )
        verdict = "CONFIRMED" if (sub_ok and sup_ok) else "MISS"
        if verdict == "CONFIRMED":
            confirmed += 1
        if is_rotor:
            post_rotors += 1

        results.append({
            "id": item["id"],
            "period": p,
            "predicted_lambda_star": lam_star,
            "verdict": verdict,
            "post_threshold_rotor": is_rotor,
        })

    out = {
        "campaign": "ANAGNORISIS_II_100_HOLDOUT",
        "frozen_sha256": sha,
        "total": len(results),
        "confirmed": confirmed,
        "accuracy_pct": round(100.0 * confirmed / len(results), 2),
        "post_threshold_rotor_count": post_rotors,
        "elapsed_seconds": round(time.perf_counter() - t0, 2),
        "results": results,
    }
    out_path = os.path.join(ROOT, "discovery", "anagnorisis_100_results.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)
    print(f"ANAGNORISIS II 100 DONE in {out['elapsed_seconds']}s: {confirmed}/{len(results)} confirmed, {post_rotors} rotors")


if __name__ == "__main__":
    main()
