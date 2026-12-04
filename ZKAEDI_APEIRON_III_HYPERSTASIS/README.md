# ZKAEDI APEIRON III — HYPERSTASIS

Full 12-campaign formal derivation, `120`-dps `mpmath.iv` + Bernstein + Sturm certification, `Jet3` 8D center-manifold normal forms, `32`-period atlas, ZCC WASM32 + Triton `sm_120` PTX Joule benchmarking, complete 8-page zero-CDN Observatory, and fail-closed verification suite. **Immutable Baselines Preserved:** `ZKAEDI_APEIRON_OMEGA` (`32` files) + `ZKAEDI_APEIRON_II_ANASTASIS` (`23` files) = **`55` intact SHA-256 entries**.

## Verified 12-Campaign Ledger

| Campaign | Verdict | Key Quantitative Result | Primary Artifact |
| :--- | :--- | :--- | :--- |
| **HYPERSTASIS** | `VERIFIED` | Exact period-$p$ $P_Z(x)$ reduction ($\deg_x \le 2p-1$) up to `p=32` | [hyperstasis_polynomial.py](analysis/hyperstasis_polynomial.py) |
| **MONOTONIA** | `VERIFIED` | Single-piece Bernstein $P'(x)<0$ on $[0, 100]$ + neg discriminant | [sturmia_bernstein_cert.py](analysis/sturmia_bernstein_cert.py) |
| **STURMIA** | `VERIFIED` | Adaptive `90`-dps $\pm\lambda_*$ width **`1.095e-50`**; `12/12` Sturm `=1` | [sturmia_apodictica_certs.json](analysis/sturmia_apodictica_certs.json) |
| **POLYNOMIA** | `VERIFIED` | `1,000` orbits (`p=1..8`) + `32/32` periods (`max_cancel=3.16e-81`) | [polynomia_1000.json](discovery/polynomia_1000.json) |
| **RESONANTIA** | `VERIFIED` | `956` Generic NS, `26` `(1:4)`, `15` `(1:3)`, `3` `(1:2)` Flip | [ZKAEDI_RESONANCE.html](observatory/ZKAEDI_RESONANCE.html) |
| **ROTATORIA** | `VERIFIED` | Supercritical off-plane tori (`ANASTASIS_P2_05`, `P2-0001`, `P3-0002`) | [ZKAEDI_ROTORS.html](observatory/ZKAEDI_ROTORS.html) |
| **LYAPUNOVIA** | `VERIFIED` | `Jet3` 8D normal-form $d_1$ (`1.42e-14` vs FD) matches `8/8` at `50k` steps | [lyapunovia_normal_form.json](analysis/lyapunovia_normal_form.json) |
| **CASCADE III** | `VERIFIED` | **`19.43×`** vs NumPy, **`10.672×`** vs C99 Dense (`0/0` errors) | [cascade_v3_benchmark.json](verification/cascade_v3_benchmark.json) |
| **ANAGNORISIS II** | `VERIFIED` | **`100 / 100`** frozen GPU holdouts confirmed (`18` rotors) | [anagnorisis_100_results.json](discovery/anagnorisis_100_results.json) |
| **ANTIMARTYRIA** | `PARTIAL` | `0` multi-window across `1,289` Mandelbrot orbits + `6` 2-delay models | [antimartyria_periods32.json](discovery/antimartyria_periods32.json) |
| **POLYSILICON** | `PARTIAL` | C99 `43.82×`, WASM32 `1024/1024`, Triton `239.2M/J` (`6.299×`), SPIR-V N/A | [polysilicon_gpu_ptx_report.json](verification/polysilicon_gpu_ptx_report.json) |
| **APODICTICA** | `VERIFIED` | Complete nonlinear 8D IV Jacobian trapping $F^3(\mathcal{E}(r))\subseteq \mathcal{E}(r)$ | [HYPERSTASIS_REPORT.json](verification/HYPERSTASIS_REPORT.json) |
| **Literature Audit** | `UNKNOWN` | Classical Schur–Cohn/Kuznetsov separated from ZKAEDI specialization | [LITERATURE_ORIGINALITY_AUDIT.md](manuscript/LITERATURE_ORIGINALITY_AUDIT.md) |

## Zero-CDN Observatory Suite (8 Pages)
1. [HYPERSTASIS_HUB.html](observatory/HYPERSTASIS_HUB.html) — Unified 12-campaign cockpit & KPI overview
2. [ZKAEDI_POLYNOMIAL.html](observatory/ZKAEDI_POLYNOMIAL.html) — Interactive $P_Z(\lambda^2)$ & Bernstein/Sturm certificate explorer
3. [ZKAEDI_RESONANCE.html](observatory/ZKAEDI_RESONANCE.html) — Critical angle $\theta^*/360^\circ$ & resonance-locking atlas
4. [ZKAEDI_ROTORS.html](observatory/ZKAEDI_ROTORS.html) — Live WebGL2 FP64 3D supercritical rotor + real `gl.finish()` GPU timing
5. [ZKAEDI_TORUS.html](observatory/ZKAEDI_TORUS.html) — Invariant circles, $\sqrt{\Delta\lambda}$ scaling & analytic $d_1$
6. [ZKAEDI_SPECTRUM.html](observatory/ZKAEDI_SPECTRUM.html) — All 8 real-system Floquet eigenvalues (`4` longitudinal + `4` transverse)
7. [ZKAEDI_STABILITY_ATLAS.html](observatory/ZKAEDI_STABILITY_ATLAS.html) — Clickable Mandelbrot $c$-plane + `12`D 2-delay memory
8. [CASCADE_III_OBSERVATORY.html](observatory/CASCADE_III_OBSERVATORY.html) — Multi-backend runtimes, `APODICTICA` enclosures & GPU Joules/eval
