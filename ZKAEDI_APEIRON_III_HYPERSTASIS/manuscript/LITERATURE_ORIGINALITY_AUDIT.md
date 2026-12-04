# Scholarly Originality & Literature Equivalence Audit — ZKAEDI APEIRON III (`HYPERSTASIS`)

**Overall External Novelty Classification:** `UNKNOWN` *(pending external peer review)*

This document rigorously separates **established mathematical foundations** in the published dynamical-systems and computer-assisted-proof literature from the **specific ZKAEDI construction and computational theorems** developed in APEIRON Ω, ANASTASIS, and HYPERSTASIS.

---

## 1. Established Foundations (Not Claimed as New Discoveries)

| Component | Classical Literature & Standard Form |
| :--- | :--- |
| **Quaternion Julia Dynamics** | **Alan Norton (1982)** (*Generation and Display of Geometric Fractals in 3-D*, SIGGRAPH) and **John Holbrook (1987)** (*Quaternionic Fatou–Julia Sets*); non-trivial quaternion polynomial roots studied systematically in 3D/4D rendering. |
| **Memory / Delay-Coupled Polynomial Maps** | Delayed feedback in complex/quaternion maps and Pyragas-style delayed stabilization (**Pyragas 1992**); general skew-product / delay-differential and difference systems. |
| **Normal Hyperbolicity & Transverse Stability of Invariant Submanifolds** | **Bedding & Briggs (1996)** (quaternion Julia transverse behavior), **Alexander, Yorke, You & Kan (1992)** (*Riddled basins*, Int. J. Bifurc. Chaos), **Ott & Sommerer (1994)** (*Blowout bifurcations*), **Ashwin, Buescu & Stewart (1996)** (*From attractor to chaotic saddle: transverse Lyapunov exponents*). |
| **2×2 Discrete Unit-Circle Criterion** | **Schur (1917)**, **Cohn (1922)**, **Jury (1964)** (*Theory and Application of the z-Transform Method*), specifically $|d| < 1$ and $|t - d\bar{t}| < 1 - |d|^2$. |
| **Discrete Neimark–Sacker Normal Form ($d_1$)** | **Kuznetsov (2004)** (*Elements of Applied Bifurcation Theory*, Chapter 5, Theorem 5.2) multi-linear evaluation $B(u,v), C(u,v,w)$ along critical eigenvectors $q, p_L$. |
| **Interval Arithmetic, Bernstein Forms, Sturm Isolation & Krawczyk** | **Moore (1966)** (*Interval Analysis*), **Krawczyk (1969)** (*Newton-Algorithmen zur Bestimmung von Nullstellen*), **Sturm (1829)**, **Garloff / Cargo & Shisha (1966)** (Bernstein polynomial range enclosures), **Tucker (2011)** (*Validated Numerics*). |

---

## 2. Specific ZKAEDI Specializations & Results Established Here

1. **Exact Noncommutative Quaternion-Commutator Transfer Matrix $T_n(u)$ (`Theorem 5`):**
   - Applying $[q_n, q_{n-1}] / (1 + \|q_{n-1}\|^2)$ transversely around *any* complex subalgebra periodic orbit $\{z_1, \dots, z_p\}$ decomposes the 8D Jacobian cleanly into an invariant longitudinal $4\times 4$ block plus an isomorphic complex $2\times 2$ block whose step matrices $T_n(u)$ have **strictly real entries** in $u = -i\lambda$, with exact determinant $+\gamma_n u$.
   - *External comparison caveat:* Whether an equivalent algebraic parity cancellation ($\tau_p = D_p \implies \deg_x P_Z \le 2p - 1$) has appeared in specialized delay-coupled quaternion or matrix-product papers has **not** yet been exhaustively ruled out across non-English or closed archives.
2. **MONOTONIA & STURMIA Pilot Certificate:**
   - Using the Schur–Cohn formula combined with $u = -i\lambda$ parity, the 8D stability boundary of the pilot period-3 orbit collapses to a single monotonic degree-5 polynomial with certified bracket width **`1.095 × 10⁻⁵⁰`** (`90`-dps `mpmath.iv` + 1-piece Bernstein basis proof + rational Sturm count `= 1`), strictly reproducing and sharpening by `10¹⁸×` the `2 × 10⁻³²` independent bracket.
3. **Analytic 8D $d_1$ Split Explaining Pilot Collapse vs. P2/P3 Rotors (`LYAPUNOVIA`):**
   - Exact 14-digit `Jet3` tensor evaluation of Kuznetsov's $d_1$ matches `8/8` (`100%`) of long `50,000`-step evolutions — establishing why `PILOT_P3` (`d1 = +0.221759 > 0`) undergoes subcritical collapse whereas `ANASTASIS_P2_05` (`d1 = -3.117233 < 0`), `P2-0001` (`-4.345545`), and even narrow-window `P3-0002` (`-0.452044`) sustain supercritical off-plane invariant tori.
4. **Failure Modes & Open Problems Preserved Honestly:**
   - `ANTIMARTYRIA` tested `1,289` distinct attracting Mandelbrot orbits (`1,000` POLYNOMIA + `32/32` periods `1..32` + `257` boundary orbits) and `6` weighted 2-delay extensions without finding a multi-window counterexample; however, universal uniqueness (`∀c, ∀p`) remains **UNPROVED** (`PARTIALLY_VERIFIED`).
   - External scholarly priority of the ZKAEDI stability polynomial specialization awaits peer review (`UNKNOWN`).
