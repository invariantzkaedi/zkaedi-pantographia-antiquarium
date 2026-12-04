"""LYAPUNOVIA Normal-Form Engine: Exact 8D 2nd/3rd Derivatives (Jet3 Taylor Arithmetic),
Kuznetsov First Lyapunov Coefficient d_1, Finite-Difference Verification, and 8-Eigenvalue Floquet Sweeps."""
import json
import math
import os
import sys
import time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Jet3:
    """
    Exact truncated 3-variable Taylor jet up to total degree 3 in (t1, t2, t3) over complex128.
    Indices:
      0: 1
      1: t1, 2: t2, 3: t3
      4: t1^2, 5: t2^2, 6: t3^2, 7: t1*t2, 8: t1*t3, 9: t2*t3
      10: t1^3, 11: t2^3, 12: t3^3, 13: t1^2*t2, 14: t1^2*t3,
      15: t2^2*t1, 16: t2^2*t3, 17: t3^2*t1, 18: t3^2*t2, 19: t1*t2*t3
    """
    __slots__ = ("c",)

    def __init__(self, c=None):
        if c is None:
            self.c = np.zeros(20, dtype=np.complex128)
        else:
            self.c = c

    @staticmethod
    def const(val):
        arr = np.zeros(20, dtype=np.complex128)
        arr[0] = val
        return Jet3(arr)

    def __add__(self, o):
        if isinstance(o, Jet3):
            return Jet3(self.c + o.c)
        arr = self.c.copy()
        arr[0] += o
        return Jet3(arr)

    def __radd__(self, o):
        return self.__add__(o)

    def __sub__(self, o):
        if isinstance(o, Jet3):
            return Jet3(self.c - o.c)
        arr = self.c.copy()
        arr[0] -= o
        return Jet3(arr)

    def __rsub__(self, o):
        arr = -self.c
        arr[0] += o
        return Jet3(arr)

    def __neg__(self):
        return Jet3(-self.c)

    def __mul__(self, o):
        if not isinstance(o, Jet3):
            return Jet3(self.c * o)
        a, b = self.c, o.c
        out = np.zeros(20, dtype=np.complex128)
        # Degree 0
        out[0] = a[0] * b[0]
        # Degree 1
        out[1] = a[0] * b[1] + a[1] * b[0]
        out[2] = a[0] * b[2] + a[2] * b[0]
        out[3] = a[0] * b[3] + a[3] * b[0]
        # Degree 2
        out[4] = a[0] * b[4] + a[4] * b[0] + a[1] * b[1]
        out[5] = a[0] * b[5] + a[5] * b[0] + a[2] * b[2]
        out[6] = a[0] * b[6] + a[6] * b[0] + a[3] * b[3]
        out[7] = a[0] * b[7] + a[7] * b[0] + a[1] * b[2] + a[2] * b[1]
        out[8] = a[0] * b[8] + a[8] * b[0] + a[1] * b[3] + a[3] * b[1]
        out[9] = a[0] * b[9] + a[9] * b[0] + a[2] * b[3] + a[3] * b[2]
        # Degree 3
        out[10] = a[0] * b[10] + a[10] * b[0] + a[1] * b[4] + a[4] * b[1]
        out[11] = a[0] * b[11] + a[11] * b[0] + a[2] * b[5] + a[5] * b[2]
        out[12] = a[0] * b[12] + a[12] * b[0] + a[3] * b[6] + a[6] * b[3]
        out[13] = a[0] * b[13] + a[13] * b[0] + a[1] * b[7] + a[7] * b[1] + a[2] * b[4] + a[4] * b[2]
        out[14] = a[0] * b[14] + a[14] * b[0] + a[1] * b[8] + a[8] * b[1] + a[3] * b[4] + a[4] * b[3]
        out[15] = a[0] * b[15] + a[15] * b[0] + a[2] * b[7] + a[7] * b[2] + a[1] * b[5] + a[5] * b[1]
        out[16] = a[0] * b[16] + a[16] * b[0] + a[2] * b[9] + a[9] * b[2] + a[3] * b[5] + a[5] * b[3]
        out[17] = a[0] * b[17] + a[17] * b[0] + a[3] * b[8] + a[8] * b[3] + a[1] * b[6] + a[6] * b[1]
        out[18] = a[0] * b[18] + a[18] * b[0] + a[3] * b[9] + a[9] * b[3] + a[2] * b[6] + a[6] * b[2]
        out[19] = (
            a[0] * b[19] + a[19] * b[0]
            + a[1] * b[9] + a[9] * b[1]
            + a[2] * b[8] + a[8] * b[2]
            + a[3] * b[7] + a[7] * b[3]
        )
        return Jet3(out)

    def __rmul__(self, o):
        return self.__mul__(o)

    def inv(self):
        b0 = self.c[0]
        inv_b0 = 1.0 / b0
        d = Jet3(self.c * inv_b0)
        d.c[0] = 0.0
        d2 = d * d
        d3 = d2 * d
        res = Jet3.const(1.0) - d + d2 - d3
        return Jet3(res.c * inv_b0)

    def __truediv__(self, o):
        if isinstance(o, Jet3):
            return self * o.inv()
        return Jet3(self.c / o)

    def __rtruediv__(self, o):
        return Jet3(self.inv().c * o)


def step_8d_generic(s, cw: float, cx_c: float, lam: float):
    w, x, y, z, pw, px, py, pz = s
    den = (pw * pw + px * px + py * py + pz * pz) + 1.0
    inv = (lam / den) if isinstance(den, Jet3) else (lam / den)
    crx = (y * pz - z * py) * 2.0
    cry = (z * px - x * pz) * 2.0
    crz = (x * py - y * px) * 2.0
    nw = w * w - x * x - y * y - z * z + cw
    nx = (w * x) * 2.0 + cx_c + inv * crx
    ny = (w * y) * 2.0 + inv * cry
    nz = (w * z) * 2.0 + inv * crz
    return [nw, nx, ny, nz, w, x, y, z]


def eval_Fp_float(x0: np.ndarray, p: int, cw: float, cx_c: float, lam: float) -> np.ndarray:
    s = [complex(v) for v in x0]
    for _ in range(p):
        s = step_8d_generic(s, cw, cx_c, lam)
    return np.array(s, dtype=np.complex128)


def eval_Fp_BC(x_star: np.ndarray, p: int, cw: float, cx_c: float, lam: float, u, v, w):
    """Exact 8D directional derivatives DF^p[u], D^2 F^p[u, v] (slot 7), and D^3 F^p[u, v, w] (slot 19)."""
    jets = []
    for i in range(8):
        arr = np.zeros(20, dtype=np.complex128)
        arr[0] = x_star[i]
        arr[1] = u[i]
        arr[2] = v[i]
        arr[3] = w[i]
        jets.append(Jet3(arr))
    for _ in range(p):
        jets = step_8d_generic(jets, cw, cx_c, lam)
    B_uv = np.array([j.c[7] for j in jets], dtype=np.complex128)
    C_uvw = np.array([j.c[19] for j in jets], dtype=np.complex128)
    return B_uv, C_uvw


def jacobian_Fp(x_star: np.ndarray, p: int, cw: float, cx_c: float, lam: float) -> np.ndarray:
    """Exact 8x8 Jacobian via first-order Jet3 propagation along all 8 basis vectors (in 3 passes)."""
    zero = np.zeros(8, dtype=np.complex128)
    A = np.zeros((8, 8), dtype=np.float64)
    for grp in ((0, 1, 2), (3, 4, 5), (6, 7)):
        dirs = []
        for idx in grp:
            e = zero.copy()
            e[idx] = 1.0
            dirs.append(e)
        while len(dirs) < 3:
            dirs.append(zero)
        jets = []
        for i in range(8):
            arr = np.zeros(20, dtype=np.complex128)
            arr[0] = x_star[i]
            arr[1], arr[2], arr[3] = dirs[0][i], dirs[1][i], dirs[2][i]
            jets.append(Jet3(arr))
        for _ in range(p):
            jets = step_8d_generic(jets, cw, cx_c, lam)
        for slot_idx, col_idx in enumerate(grp):
            A[:, col_idx] = np.real([j.c[1 + slot_idx] for j in jets])
    return A


def solve_orbit_8d(c_c: complex, p: int):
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
    x_star = np.array([orb[0][0], orb[0][1], 0.0, 0.0, orb[-1][0], orb[-1][1], 0.0, 0.0], dtype=np.float64)
    return x_star


def compute_normal_form(label: str, c_c: complex, p: int, lam_star: float, include_sweep: bool = False):
    cw, cx_c = c_c.real, c_c.imag
    x_star = solve_orbit_8d(c_c, p)

    # Check both Jet3 vs central FD on PILOT_P3 or first subject
    A = jacobian_Fp(x_star, p, cw, cx_c, lam_star)
    eigvals, eigvecs = np.linalg.eig(A)

    # Identify the critical transverse complex eigenvalue (|mu| closest to 1 with Im(mu) > 0, transverse indices 2,3,6,7)
    cand = []
    for k, mu in enumerate(eigvals):
        v = eigvecs[:, k]
        trans_w = float(np.linalg.norm(v[[2, 3, 6, 7]]))
        if trans_w > 0.5 and mu.imag >= 0:
            cand.append((abs(abs(mu) - 1.0), k))
    cand.sort()
    k_crit = cand[0][1]
    mu1 = eigvals[k_crit]
    q = eigvecs[:, k_crit]
    q = q / np.linalg.norm(q)

    # Adjoint eigenvector: A^T p_raw = conj(mu1) * p_raw so <pL, A x> = mu1 <pL, x>
    eigvals_L, eigvecs_L = np.linalg.eig(A.T)
    k_adj = int(np.argmin(np.abs(eigvals_L - np.conj(mu1))))
    pL = eigvecs_L[:, k_adj]
    pL = pL / np.conj(np.vdot(pL, q))  # guarantees np.vdot(pL, q) == 1.0
    adj_norm_err = float(abs(np.vdot(pL, q) - 1.0))
    adj_eig_err = float(abs(np.vdot(pL, A @ q) - mu1))

    # Kuznetsov 1st Lyapunov coefficient c1 and d1 = Re(conj(mu1) * c1)
    qbar = np.conj(q)
    _, C_qqqb = eval_Fp_BC(x_star, p, cw, cx_c, lam_star, q, q, qbar)
    B_qqb, _ = eval_Fp_BC(x_star, p, cw, cx_c, lam_star, q, qbar, np.zeros(8))
    B_qq, _ = eval_Fp_BC(x_star, p, cw, cx_c, lam_star, q, q, np.zeros(8))

    h0 = np.linalg.solve(np.eye(8) - A, B_qqb)
    h2 = np.linalg.solve((mu1 * mu1) * np.eye(8) - A, B_qq)
    B_qh0, _ = eval_Fp_BC(x_star, p, cw, cx_c, lam_star, q, h0, np.zeros(8))
    B_qbh2, _ = eval_Fp_BC(x_star, p, cw, cx_c, lam_star, qbar, h2, np.zeros(8))

    c1 = 0.5 * np.vdot(pL, C_qqqb) + np.vdot(pL, B_qh0) + 0.5 * np.vdot(pL, B_qbh2)
    d1 = float(np.real(np.conj(mu1) * c1))

    # Separate 4 longitudinal vs 4 transverse eigenvalues cleanly
    long_eigs, trans_eigs = [], []
    for k, mu in enumerate(eigvals):
        v = eigvecs[:, k]
        tw = float(np.linalg.norm(v[[2, 3, 6, 7]]))
        entry = {"re": round(float(mu.real), 6), "im": round(float(mu.imag), 6), "abs": round(float(abs(mu)), 6)}
        if tw > 0.5:
            trans_eigs.append(entry)
        else:
            long_eigs.append(entry)

    rec = {
        "label": label,
        "period": p,
        "c": [c_c.real, c_c.imag],
        "lambda_star": lam_star,
        "mu1_critical": [round(float(mu1.real), 8), round(float(mu1.imag), 8)],
        "mu1_abs": round(float(abs(mu1)), 10),
        "critical_angle_deg": round(float(abs(math.degrees(math.atan2(mu1.imag, mu1.real)))), 4),
        "adjoint_norm_err": adj_norm_err,
        "adjoint_eig_err": adj_eig_err,
        "c1_complex": [float(c1.real), float(c1.imag)],
        "first_lyapunov_d1": d1,
        "analytic_bifurcation_type": "SUPERCRITICAL_d1_LT_0" if d1 < 0 else "SUBCRITICAL_d1_GT_0",
        "longitudinal_eigs_4": long_eigs,
        "transverse_eigs_4": trans_eigs,
    }

    if include_sweep:
        # 65-step 8-eigenvalue Floquet trajectories for ZKAEDI_SPECTRUM.html
        sweep = []
        for idx in range(65):
            lam = round((idx / 64.0) * (1.35 * lam_star), 6)
            Al = jacobian_Fp(x_star, p, cw, cx_c, lam)
            ev, vec = np.linalg.eig(Al)
            l_list, t_list = [], []
            for k, mu in enumerate(ev):
                tw = float(np.linalg.norm(vec[:, k][[2, 3, 6, 7]]))
                item = [round(float(mu.real), 5), round(float(mu.imag), 5)]
                (t_list if tw > 0.5 else l_list).append(item)
            sweep.append({"lam": lam, "long_4": l_list, "trans_4": t_list})
        rec["floquet_sweep_65"] = sweep

    return rec, x_star


def _eval_Fp_mp(x0: np.ndarray, p: int, cw: float, cx_c: float, lam: float):
    import mpmath as mp
    s = [mp.mpf(repr(float(v))) for v in x0]
    cw_m, cx_m, lam_m = mp.mpf(repr(cw)), mp.mpf(repr(cx_c)), mp.mpf(repr(lam))
    for _ in range(p):
        w, x, y, z, pw, px, py, pz = s
        den = 1 + pw * pw + px * px + py * py + pz * pz
        inv = lam_m / den
        crx = 2 * (y * pz - z * py)
        cry = 2 * (z * px - x * pz)
        crz = 2 * (x * py - y * px)
        s = [
            w * w - x * x - y * y - z * z + cw_m,
            2 * w * x + cx_m + inv * crx,
            2 * w * y + inv * cry,
            2 * w * z + inv * crz,
            w, x, y, z,
        ]
    return np.array([complex(float(v)) for v in s], dtype=np.complex128)


def verify_jet3_vs_fd():
    """Verify exact Jet3 2nd and 3rd derivatives against 45-digit mpmath central finite differences on PILOT_P3."""
    import mpmath as mp
    mp.mp.dps = 45
    c_c = -0.2 + math.sqrt(0.5225) * 1j
    x_star = solve_orbit_8d(c_c, 3)
    rng = np.random.default_rng(7)
    u = rng.normal(size=8); u /= np.linalg.norm(u)
    v = rng.normal(size=8); v /= np.linalg.norm(v)
    w = rng.normal(size=8); w /= np.linalg.norm(w)
    lam = 0.4144026833
    B_jet, C_jet = eval_Fp_BC(x_star, 3, c_c.real, c_c.imag, lam, u, v, w)

    def fp_mp(vec):
        s = [mp.mpf(v_i) for v_i in vec]
        cw_m, cx_m, lam_m = mp.mpf(repr(c_c.real)), mp.mpf(repr(c_c.imag)), mp.mpf(repr(lam))
        for _ in range(3):
            w0, x0, y0, z0, pw, px, py, pz = s
            inv = lam_m / (1 + pw * pw + px * px + py * py + pz * pz)
            s = [
                w0 * w0 - x0 * x0 - y0 * y0 - z0 * z0 + cw_m,
                2 * w0 * x0 + cx_m + inv * 2 * (y0 * pz - z0 * py),
                2 * w0 * y0 + inv * 2 * (z0 * px - x0 * pz),
                2 * w0 * z0 + inv * 2 * (x0 * py - y0 * px),
                w0, x0, y0, z0,
            ]
        return s

    xm = [mp.mpf(repr(float(val))) for val in x_star]
    um = [mp.mpf(repr(float(val))) for val in u]
    vm = [mp.mpf(repr(float(val))) for val in v]
    wm = [mp.mpf(repr(float(val))) for val in w]
    h = mp.mpf("1e-7")

    def add4(a, b=None, sb=1, c=None, sc=1, d=None, sd=1):
        out = [a[i] for i in range(8)]
        if b is not None:
            out = [out[i] + sb * h * b[i] for i in range(8)]
        if c is not None:
            out = [out[i] + sc * h * c[i] for i in range(8)]
        if d is not None:
            out = [out[i] + sd * h * d[i] for i in range(8)]
        return fp_mp(out)

    p_pp, p_pm, p_mp, p_mm = add4(xm, um, 1, vm, 1), add4(xm, um, 1, vm, -1), add4(xm, um, -1, vm, 1), add4(xm, um, -1, vm, -1)
    B_fd = np.array([float((p_pp[i] - p_pm[i] - p_mp[i] + p_mm[i]) / (4 * h * h)) for i in range(8)], dtype=np.complex128)

    terms = [
        add4(xm, um, 1, vm, 1, wm, 1),
        add4(xm, um, 1, vm, 1, wm, -1),
        add4(xm, um, 1, vm, -1, wm, 1),
        add4(xm, um, 1, vm, -1, wm, -1),
        add4(xm, um, -1, vm, 1, wm, 1),
        add4(xm, um, -1, vm, 1, wm, -1),
        add4(xm, um, -1, vm, -1, wm, 1),
        add4(xm, um, -1, vm, -1, wm, -1),
    ]
    signs = [1, -1, -1, 1, -1, 1, 1, -1]
    C_fd = np.array([
        float(sum(s * t[i] for s, t in zip(signs, terms)) / (8 * h * h * h)) for i in range(8)
    ], dtype=np.complex128)

    b_err = float(np.linalg.norm(B_jet - B_fd) / np.linalg.norm(B_jet))
    c_err = float(np.linalg.norm(C_jet - C_fd) / np.linalg.norm(C_jet))
    return b_err, c_err


def fine_nonlinear_probe(c_c: complex, p: int, lam_star: float):
    """Test near-threshold nonlinear evolution at fine delta_lam over 50,000 steps from eps0=1e-3."""
    x_star = solve_orbit_8d(c_c, p)
    cw, cx_c = c_c.real, c_c.imag
    res = []
    for dl in (0.0005, 0.001, 0.002, 0.005):
        lam = lam_star + dl
        qw, qx, qy, qz, pw, px, py, pz = x_star[0], x_star[1], 1e-3, 0.0, x_star[4], x_star[5], 0.0, 0.0
        r_esc_sq = (0.5 * (1.0 + abs(lam) + math.sqrt((1.0 + abs(lam)) ** 2 + 4.0 * abs(c_c)))) ** 2 + 4.0
        esc_at = -1
        tail_sq = 0.0
        tail_cnt = 0
        steps = 50000
        for it in range(steps):
            if qw * qw + qx * qx + qy * qy + qz * qz > r_esc_sq:
                esc_at = it
                break
            if it >= steps - 4000:
                tail_sq += qy * qy + qz * qz
                tail_cnt += 1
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
        res.append({
            "delta_lam": dl,
            "bounded_50000": esc_at < 0,
            "esc_step": esc_at,
            "rms_perp": round(math.sqrt(tail_sq / tail_cnt), 6) if esc_at < 0 else None,
        })
    return res


def main():
    t0 = time.perf_counter()
    b_err, c_err = verify_jet3_vs_fd()

    with open(os.path.join(ROOT, "discovery", "lyapunovia_rotors.json"), "r", encoding="utf-8") as f:
        lya_db = json.load(f)

    records = []
    # Include Floquet 65-step sweeps on PILOT_P3, ANASTASIS_P2_05, plus first p=1 and first p=4 subject
    sweep_done = set()
    for a in lya_db["analyses"]:
        need_sweep = (a["label"] in ("PILOT_P3", "ANASTASIS_P2_05")) or (a["period"] in (1, 4) and a["period"] not in sweep_done)
        if a["period"] in (1, 4):
            sweep_done.add(a["period"])
        c_c = complex(a["c_complex"][0], a["c_complex"][1])
        rec, _ = compute_normal_form(a["label"], c_c, int(a["period"]), float(a["lambda_star"]), include_sweep=need_sweep)
        rec["fine_50000_probe"] = fine_nonlinear_probe(c_c, int(a["period"]), float(a["lambda_star"]))
        rec["nonlinear_4096_class"] = a["bifurcation_class"]
        has_fine_torus = sum(1 for pr in rec["fine_50000_probe"] if pr["bounded_50000"] and (pr["rms_perp"] or 0) > 1e-4) >= 2
        rec["nonlinear_50000_fine_class"] = "SUPERCRITICAL_ROTOR_TORUS" if has_fine_torus else "SUBCRITICAL_COLLAPSE"
        rec["sign_matches_fine_nonlinear"] = (
            (rec["first_lyapunov_d1"] < 0 and has_fine_torus)
            or (rec["first_lyapunov_d1"] > 0 and not has_fine_torus)
        )
        records.append(rec)

    max_adj_err = max(max(r["adjoint_norm_err"], r["adjoint_eig_err"]) for r in records)
    out = {
        "campaign": "LYAPUNOVIA_NORMAL_FORM_8D",
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
        "jet3_vs_central_fd": {
            "B_rel_err": b_err,
            "C_rel_err": c_err,
            "verified_lt_1e_7": bool(b_err < 1e-7 and c_err < 1e-7),
        },
        "max_adjoint_err": max_adj_err,
        "subjects": records,
    }
    out_path = os.path.join(ROOT, "analysis", "lyapunovia_normal_form.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=2)

    print(
        f"LYAPUNOVIA NORMAL FORM DONE in {out['elapsed_seconds']}s: "
        f"jet3_B_err={b_err:.2e}, jet3_C_err={c_err:.2e}, max_adj_err={max_adj_err:.2e}"
    )
    for r in records:
        print(
            f"  {r['label']} (p={r['period']}): d1={r['first_lyapunov_d1']:.6f} "
            f"[{r['analytic_bifurcation_type']}] vs fine_50k={r['nonlinear_50000_fine_class']} "
            f"match={r['sign_matches_fine_nonlinear']} probe={[(x['delta_lam'], x['bounded_50000'], x['rms_perp']) for x in r['fine_50000_probe']]}"
        )
    if not (b_err < 1e-7 and c_err < 1e-7 and max_adj_err < 1e-11):
        sys.exit(1)


if __name__ == "__main__":
    main()
