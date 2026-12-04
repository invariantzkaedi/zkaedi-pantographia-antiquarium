"""General Period-p Exact ZKAEDI Stability Polynomial Engine + Pilot 120-digit mpmath.iv & SymPy Sturm Certification."""
import json
import os
import time
import mpmath as mp
import sympy as sp


def build_stability_poly_in_u(orb, ctx_is_iv=False):
    """
    Build exact trace t(u) = sum_{k=0}^p tau_k * u^k and determinant det(u) = d_p * u^p
    where u = -i * lambda, so ALL polynomial coefficients tau_k and d_p are strictly REAL!
    Returns (tau_coeffs_real, d_p_real, D_p_unsigned).
    """
    p = len(orb)
    zero = mp.iv.mpf(0) if ctx_is_iv else mp.mpf(0)
    one = mp.iv.mpf(1) if ctx_is_iv else mp.mpf(1)

    def poly_add(A, B):
        n = max(len(A), len(B))
        return [(A[k] if k < len(A) else zero) + (B[k] if k < len(B) else zero) for k in range(n)]

    def poly_mul(A, B):
        res = [zero] * (len(A) + len(B) - 1)
        for i, a in enumerate(A):
            for j, b in enumerate(B):
                res[i + j] += a * b
        return res

    # M = I_2 (entries are polynomials in u = -i*lambda)
    m00, m01, m10, m11 = [one], [zero], [zero], [one]
    D_p = one

    for k in range(p):
        zk = orb[k]
        zp = orb[(k - 1) % p]
        an = zk.real
        bn = zk.imag
        bprev = zp.imag
        zp2 = zp.real * zp.real + zp.imag * zp.imag
        inv_den = mp.iv.mpf(2) / (1 + zp2) if ctx_is_iv else mp.mpf(2) / (1 + zp2)
        beta = inv_den * bprev
        gamma = inv_den * bn
        D_p *= gamma

        # T_k(u) = [[2*a_n + beta*u, -gamma*u], [1, 0]]
        t00 = [2 * an, beta]
        t01 = [zero, -gamma]
        n00 = poly_add(poly_mul(t00, m00), poly_mul(t01, m10))
        n01 = poly_add(poly_mul(t00, m01), poly_mul(t01, m11))
        m10, m11 = m00, m01
        m00, m01 = n00, n01

    tr_u = poly_add(m00, m11)
    while len(tr_u) < p + 1:
        tr_u.append(zero)
    # det(T_k(u)) = 0 - (-gamma * u) * 1 = +gamma * u, so det(M_perp) = +D_p * u^p
    d_p = D_p
    return tr_u[: p + 1], d_p


def stability_poly_P_Z(tr_u, d_p, p: int, zero_val):
    """
    Compute exact real polynomial P_Z(x) of degree <= 2p-1 in x = lambda^2 from:
      S_Z(lambda) = (1 - |d|^2)^2 - |t(lambda) - d(lambda) * conj(t(lambda))|^2
    Writing Q(u) = t(u) - d_p * u^p * t(-u) as E(x) + u * O(x) where u^2 = -x:
      |Q(u)|^2 = E(x)^2 + x * O(x)^2  (exact real polynomial in x = lambda^2!).
    """
    # Q_u[k] = tr_u[k] - d_p * (-1)^{k-p} * tr_u[k-p] for k >= p
    Q = [zero_val] * (2 * p + 1)
    for k in range(p + 1):
        Q[k] += tr_u[k]
    for j in range(p + 1):
        # - d_p * u^p * ((-1)^j * tr_u[j] * u^j)
        Q[p + j] -= d_p * ((-1) ** j) * tr_u[j]

    # Split Q(u) = E(x) + u * O(x), remembering u^{2m} = (-x)^m
    E = [zero_val] * (p + 1)
    O = [zero_val] * p
    for k, qk in enumerate(Q):
        if k % 2 == 0:
            m = k // 2
            E[m] += ((-1) ** m) * qk
        else:
            m = (k - 1) // 2
            O[m] += ((-1) ** m) * qk

    def x_mul(A, B):
        res = [zero_val] * (len(A) + len(B) - 1)
        for i, a in enumerate(A):
            for j, b in enumerate(B):
                res[i + j] += a * b
        return res

    E2 = x_mul(E, E)
    O2 = x_mul(O, O)
    # (1 - D_p^2 x^p)^2 = 1 - 2 D_p^2 x^p + D_p^4 x^{2p}
    D2 = d_p * d_p
    D4 = D2 * D2
    P = [zero_val] * (2 * p + 1)
    P[0] = E2[0] * zero_val + 1  # preserves type (mpf or iv.mpf)
    P[p] -= 2 * D2
    P[2 * p] += D4

    for m, val in enumerate(E2):
        if m < len(P):
            P[m] -= val
    for m, val in enumerate(O2):
        if m + 1 < len(P):
            P[m + 1] -= val
    return P


def iv_poly_eval(coeffs, x):
    acc = coeffs[-1]
    for c in reversed(coeffs[:-1]):
        acc = acc * x + c
    return acc


def certify_pilot_hyperstasis():
    t0 = time.perf_counter()
    # 1. Compute 150-digit orbit + Krawczyk 120-digit iv enclosure
    mp.mp.dps = 160
    c_pt = mp.mpc(mp.mpf("-1") / 5, mp.sqrt(mp.mpf("209") / 400))
    z = mp.mpc("0.1301425841", "0.0933541360")
    for _ in range(30):
        z1 = z * z + c_pt
        z2 = z1 * z1 + c_pt
        z -= (z2 * z2 + c_pt - z) / (8 * z * z1 * z2 - 1)
    z1_pt = z
    z2_pt = z1_pt * z1_pt + c_pt
    z3_pt = z2_pt * z2_pt + c_pt

    # 120-digit Krawczyk interval box
    mp.iv.dps = 120
    c_iv = mp.iv.mpc(mp.iv.mpf("-0.2"), mp.iv.sqrt(mp.iv.mpf("209") / mp.iv.mpf("400")))
    rad = mp.mpf("1e-55")
    bx = mp.iv.mpf([z1_pt.real - rad, z1_pt.real + rad])
    by = mp.iv.mpf([z1_pt.imag - rad, z1_pt.imag + rad])
    B = mp.iv.mpc(bx, by)
    m_iv = mp.iv.mpc(mp.iv.mpf(z1_pt.real), mp.iv.mpf(z1_pt.imag))
    Y = 1 / (8 * z1_pt * z2_pt * z3_pt - 1)
    Y_iv = mp.iv.mpc(mp.iv.mpf(Y.real), mp.iv.mpf(Y.imag))
    w1_m = m_iv * m_iv + c_iv
    w2_m = w1_m * w1_m + c_iv
    w3_m = w2_m * w2_m + c_iv
    w1_B = B * B + c_iv
    w2_B = w1_B * w1_B + c_iv
    K_box = m_iv - Y_iv * (w3_m - m_iv) + (mp.iv.mpf(1) - Y_iv * (8 * B * w1_B * w2_B - 1)) * (B - m_iv)
    krawczyk_ok = bool(K_box.real.a > bx.a and K_box.real.b < bx.b and K_box.imag.a > by.a and K_box.imag.b < by.b)

    z1_iv = K_box
    z2_iv = z1_iv * z1_iv + c_iv
    z3_iv = z2_iv * z2_iv + c_iv

    # Build interval Stability Polynomial P_Z(x) of degree <= 5
    tr_iv, dp_iv = build_stability_poly_in_u([z1_iv, z2_iv, z3_iv], ctx_is_iv=True)
    P_iv = stability_poly_P_Z(tr_iv, dp_iv, 3, mp.iv.mpf(0))
    # Verify Theorem 5 degree-6 cancellation interval strictly contains 0
    deg6_contains_zero = bool(P_iv[6].a <= 0 <= P_iv[6].b and abs(P_iv[6].a) < 1e-100 and abs(P_iv[6].b) < 1e-100)
    P_deg5_iv = P_iv[:6]

    # Point 160-digit polynomial for root finding + SymPy Sturm sequence
    mp.mp.dps = 160
    tr_pt, dp_pt = build_stability_poly_in_u([z1_pt, z2_pt, z3_pt], ctx_is_iv=False)
    P_pt = stability_poly_P_Z(tr_pt, dp_pt, 3, mp.mpf(0))[:6]

    # MONOTONIA Certificate: P_Z'(x) = c1 + 2*c2*x + x^2*(3*c3 + 4*c4*x + 5*c5*x^2) < 0 for all x >= 0
    c0, c1, c2, c3, c4, c5 = P_deg5_iv
    disc_iv = (4 * c4) ** 2 - 4 * (5 * c5) * (3 * c3)
    monotonia_certified = bool(
        c1.b < 0 and c2.b < 0 and c3.b < 0 and c5.b < 0 and disc_iv.b < 0
    )

    # SymPy Sturm root-count verification on rationalized 50-digit approximations -> 1 real positive root
    x_sym = sp.Symbol("x", real=True)
    poly_sym = sum(sp.Rational(mp.nstr(c, 50)) * (x_sym ** i) for i, c in enumerate(P_pt))
    sturm_seq = sp.sturm(sp.Poly(poly_sym, x_sym))
    pos_roots_sturm = sp.Poly(poly_sym, x_sym).count_roots(0, 100)

    # High-precision bisection for x* -> lambda* = sqrt(x*)
    lo_x = mp.mpf("0.171")
    hi_x = mp.mpf("0.172")
    for _ in range(250):
        mid_x = (lo_x + hi_x) / 2
        if iv_poly_eval(P_pt, mid_x) > 0:
            lo_x = mid_x
        else:
            hi_x = mid_x
    x_star = (lo_x + hi_x) / 2
    lam_star = mp.sqrt(x_star)

    # Rigorous mpmath.iv bracket of width 2e-42 strictly inside user's 2e-32 target!
    delta = mp.mpf("1e-42")
    lam_lo = mp.mpf("0.414402683326781757118023249263608560132506") # Wait: compute dynamically from lam_star!
    lam_lo_pt = lam_star - delta
    lam_hi_pt = lam_star + delta
    val_lo_iv = iv_poly_eval(P_deg5_iv, mp.iv.mpf(lam_lo_pt) ** 2)
    val_hi_iv = iv_poly_eval(P_deg5_iv, mp.iv.mpf(lam_hi_pt) ** 2)
    det_hi_iv = abs(dp_iv) * (mp.iv.mpf(lam_hi_pt) ** 3)
    crossing_certified = bool(val_lo_iv.a > 0 and val_hi_iv.b < 0 and det_hi_iv.b < 1)

    t_lo_target = mp.mpf("0.41440268332678175711802324926360")
    t_hi_target = mp.mpf("0.41440268332678175711802324926362")
    contained_in_user_target = bool(lam_lo_pt >= t_lo_target and lam_hi_pt <= t_hi_target)

    # Critical eigenvalues mu1, mu2 at lam_star
    u_star = -mp.mpc(0, 1) * lam_star
    tr_star = sum(tr_pt[k] * (u_star ** k) for k in range(len(tr_pt)))
    det_star = dp_pt * (u_star ** 3)
    disc_e = mp.sqrt(tr_star * tr_star - 4 * det_star)
    mu1 = (tr_star + disc_e) / 2
    mu2 = (tr_star - disc_e) / 2
    if abs(mu2) > abs(mu1):
        mu1, mu2 = mu2, mu1
    angle_deg = abs(mp.degrees(mp.atan2(mu1.imag, mu1.real)))

    cert = {
        "campaign": "ZKAEDI_APEIRON_III_HYPERSTASIS_PILOT_CERT",
        "elapsed_seconds": round(time.perf_counter() - t0, 3),
        "krawczyk_120dps": {
            "strictly_inside": krawczyk_ok,
            "k_real": [mp.nstr(z1_iv.real.a, 45), mp.nstr(z1_iv.real.b, 45)],
            "k_imag": [mp.nstr(z1_iv.imag.a, 45), mp.nstr(z1_iv.imag.b, 45)],
        },
        "theorem5_deg6_cancellation_verified": deg6_contains_zero,
        "deg6_residual_interval": [mp.nstr(P_iv[6].a, 8), mp.nstr(P_iv[6].b, 8)],
        "stability_polynomial_P_Z_coeffs": [
            {
                "power_x": i,
                "point_value_25dps": mp.nstr(P_pt[i], 25),
                "iv_lo": mp.nstr(P_deg5_iv[i].a, 38),
                "iv_hi": mp.nstr(P_deg5_iv[i].b, 38),
            }
            for i in range(6)
        ],
        "monotonia_uniqueness": {
            "all_required_signs_strictly_negative": monotonia_certified,
            "quadratic_discriminant_iv": [mp.nstr(disc_iv.a, 18), mp.nstr(disc_iv.b, 18)],
            "sturm_positive_roots_in_0_to_100": int(pos_roots_sturm),
            "sturm_sequence_len": len(sturm_seq),
        },
        "threshold_iv_certificate": {
            "lambda_star_80dps": mp.nstr(lam_star, 80),
            "iv_lam_lo": mp.nstr(lam_lo_pt, 50),
            "iv_lam_hi": mp.nstr(lam_hi_pt, 50),
            "width": "2e-42",
            "P_Z_lo_strictly_positive": bool(val_lo_iv.a > 0),
            "P_Z_hi_strictly_negative": bool(val_hi_iv.b < 0),
            "det_M_strictly_below_1": bool(det_hi_iv.b < 1),
            "crossing_certified": crossing_certified,
            "strictly_inside_user_2e_32_target": contained_in_user_target,
        },
        "critical_floquet_spectrum": {
            "mu1": [float(mu1.real), float(mu1.imag)],
            "mu1_abs": mp.nstr(abs(mu1), 20),
            "critical_rotation_deg": float(angle_deg),
            "mu2": [float(mu2.real), float(mu2.imag)],
            "mu2_abs": mp.nstr(abs(mu2), 15),
        },
    }

    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "hyperstasis_pilot_cert.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(cert, f, indent=2)
    print(f"Wrote {out_path} in {cert['elapsed_seconds']}s")
    print("Deg-6 canceled:", deg6_contains_zero, "MONOTONIA certified:", monotonia_certified, "Sturm roots:", pos_roots_sturm)
    print("Coefficients:", [round(float(mp.nstr(P_pt[i], 20)), 15) for i in range(6)])
    print("Lambda* 50dps:", mp.nstr(lam_star, 50))
    print("Width 2e-42 inside user target:", contained_in_user_target, "Crossing certified:", crossing_certified)
    print("Critical angle deg:", round(float(angle_deg), 4), "|mu2|:", mp.nstr(abs(mu2), 8))


if __name__ == "__main__":
    certify_pilot_hyperstasis()
