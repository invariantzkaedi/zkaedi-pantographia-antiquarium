#define _POSIX_C_SOURCE 199309L
#include <math.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <time.h>

static double wall_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
}

typedef struct { double lo, hi; } Iv;

static inline Iv iv_add(Iv a, Iv b) { return (Iv){nextafter(a.lo + b.lo, -INFINITY), nextafter(a.hi + b.hi, INFINITY)}; }
static inline Iv iv_sub(Iv a, Iv b) { return (Iv){nextafter(a.lo - b.hi, -INFINITY), nextafter(a.hi - b.lo, INFINITY)}; }
static inline Iv iv_mul(Iv a, Iv b) {
    double p1 = a.lo*b.lo, p2 = a.lo*b.hi, p3 = a.hi*b.lo, p4 = a.hi*b.hi;
    double mn = fmin(fmin(p1, p2), fmin(p3, p4));
    double mx = fmax(fmax(p1, p2), fmax(p3, p4));
    return (Iv){nextafter(mn, -INFINITY), nextafter(mx, INFINITY)};
}
static inline Iv iv_sqr(Iv a) {
    if (a.lo <= 0.0 && a.hi >= 0.0) {
        return (Iv){0.0, nextafter(fmax(a.lo*a.lo, a.hi*a.hi), INFINITY)};
    }
    double a2 = a.lo*a.lo, b2 = a.hi*a.hi;
    return (Iv){nextafter(fmin(a2, b2), -INFINITY), nextafter(fmax(a2, b2), INFINITY)};
}
static inline Iv iv_div_pos(Iv a, Iv d) {
    double p1 = a.lo/d.lo, p2 = a.lo/d.hi, p3 = a.hi/d.lo, p4 = a.hi/d.hi;
    return (Iv){nextafter(fmin(fmin(p1, p2), fmin(p3, p4)), -INFINITY), nextafter(fmax(fmax(p1, p2), fmax(p3, p4)), INFINITY)};
}

static int tile_certified_escaped(double x0, double x1, double y0, double y1,
                                  double lam, double r_esc_sq_hi, int steps) {
    Iv qw = {x0, x1}, qx = {y0, y1}, qy = {0.15, 0.15}, qz = {-0.1, -0.1};
    Iv pw = qw, px = qx, py = qy, pz = qz;
    const double cw = -0.2, cx_c = 0.7, cy_c = 0.15, cz_c = -0.1;

    for (int it = 0; it < steps; ++it) {
        Iv w2 = iv_sqr(qw), x2 = iv_sqr(qx), y2 = iv_sqr(qy), z2 = iv_sqr(qz);
        double n2_lo = nextafter(w2.lo + x2.lo + y2.lo + z2.lo, -INFINITY);
        if (n2_lo > r_esc_sq_hi) return 1;

        Iv xyz = iv_add(iv_add(x2, y2), z2);
        Iv nw = iv_add(iv_sub(w2, xyz), (Iv){cw, cw});
        Iv wx = iv_mul(qw, qx), wy = iv_mul(qw, qy), wz = iv_mul(qw, qz);
        Iv nx = iv_add((Iv){2.0*wx.lo, 2.0*wx.hi}, (Iv){cx_c, cx_c});
        Iv ny = iv_add((Iv){2.0*wy.lo, 2.0*wy.hi}, (Iv){cy_c, cy_c});
        Iv nz = iv_add((Iv){2.0*wz.lo, 2.0*wz.hi}, (Iv){cz_c, cz_c});

        if (lam != 0.0) {
            Iv crx = iv_sub(iv_mul(qy, pz), iv_mul(qz, py));
            Iv cry = iv_sub(iv_mul(qz, px), iv_mul(qx, pz));
            Iv crz = iv_sub(iv_mul(qx, py), iv_mul(qy, px));
            Iv pn2 = iv_add(iv_add(iv_sqr(pw), iv_sqr(px)), iv_add(iv_sqr(py), iv_sqr(pz)));
            Iv den = iv_add((Iv){1.0, 1.0}, pn2);
            double sc = 2.0 * lam;
            nx = iv_add(nx, iv_div_pos((Iv){sc*crx.lo, sc*crx.hi}, den));
            ny = iv_add(ny, iv_div_pos((Iv){sc*cry.lo, sc*cry.hi}, den));
            nz = iv_add(nz, iv_div_pos((Iv){sc*crz.lo, sc*crz.hi}, den));
        }
        if (!isfinite(nw.lo) || !isfinite(nw.hi) || (nw.hi - nw.lo) > 1e6) return 0;
        pw = qw; px = qx; py = qy; pz = qz;
        qw = nw; qx = nx; qy = ny; qz = nz;
    }
    return 0;
}

/* Certified Euclidean trapping centers (3-cycle in 8D) */
typedef struct { double s[8]; } State8;

static int eval_point_cascade3(double x0, double y0, double lam, double r_esc_sq, int max_iter,
                               const State8 *xs, double r_trap_sq, int do_trap) {
    double qw = x0, qx = y0, qy = 0.15, qz = -0.1;
    double pw = x0, px = y0, py = 0.15, pz = -0.1;
    for (int it = 0; it < max_iter; ++it) {
        double n2 = qw*qw + qx*qx + qy*qy + qz*qz;
        if (n2 > r_esc_sq) return 0; /* ESCAPED */
        if (do_trap && it >= 9 && (it % 3 == 0)) {
            for (int k = 0; k < 3; ++k) {
                const double *c = xs[k].s;
                double d = (qw-c[0])*(qw-c[0]) + (qx-c[1])*(qx-c[1]) + (qy-c[2])*(qy-c[2]) + (qz-c[3])*(qz-c[3])
                         + (pw-c[4])*(pw-c[4]) + (px-c[5])*(px-c[5]) + (py-c[6])*(py-c[6]) + (pz-c[7])*(pz-c[7]);
                if (d <= r_trap_sq) return 1; /* CERTIFIED_BOUNDED */
            }
        }
        double crx = 2.0 * (qy * pz - qz * py);
        double cry = 2.0 * (qz * px - qx * pz);
        double crz = 2.0 * (qx * py - qy * px);
        double inv = lam / (1.0 + pw*pw + px*px + py*py + pz*pz);
        double nw = qw*qw - qx*qx - qy*qy - qz*qz - 0.2;
        double nx = 2.0*qw*qx + 0.7 + inv * crx;
        double ny = 2.0*qw*qy + 0.15 + inv * cry;
        double nz = 2.0*qw*qz - 0.1 + inv * crz;
        pw = qw; px = qx; py = qy; pz = qz;
        qw = nw; qx = nx; qy = ny; qz = nz;
    }
    return 2; /* NOT_ESCAPED_WITHIN_N */
}

int main(int argc, char **argv) {
    if (argc < 5) return 2;
    int N = atoi(argv[1]);
    double lam = atof(argv[2]);
    int max_iter = atoi(argv[3]);
    double r_euclid = atof(argv[4]);
    double r_trap_sq = r_euclid * r_euclid;

    double r_esc = 0.5 * (3.0 + sqrt(12.0));
    double r_esc_sq = r_esc * r_esc;
    double r_esc_sq_hi = nextafter(r_esc_sq, INFINITY);

    /* Exact period-3 orbit in quaternion space */
    double u_norm = sqrt(0.5225);
    double ux = 0.7 / u_norm, uy = 0.15 / u_norm, uz = -0.1 / u_norm;
    double zr[3] = {0.1301425841041864, -0.19177790251687507, -0.7214398815331093};
    double zi[3] = {0.09335413603151336, 0.7471403117399578, 0.43627161099746146};
    State8 xs[3];
    for (int k = 0; k < 3; ++k) {
        int kp = (k + 2) % 3;
        xs[k].s[0] = zr[k]; xs[k].s[1] = zi[k]*ux; xs[k].s[2] = zi[k]*uy; xs[k].s[3] = zi[k]*uz;
        xs[k].s[4] = zr[kp]; xs[k].s[5] = zi[kp]*ux; xs[k].s[6] = zi[kp]*uy; xs[k].s[7] = zi[kp]*uz;
    }

    uint8_t *dense_out = calloc((size_t)N * N, 1);
    uint8_t *cas_out = calloc((size_t)N * N, 1);
    double *lin = malloc((size_t)N * sizeof(double));
    for (int i = 0; i < N; ++i) lin[i] = -1.5 + 3.0 * (double)i / (double)(N - 1);

    /* 1. Compiled C99 Dense FP64 Baseline */
    double t0 = wall_sec();
    for (int iy = 0; iy < N; ++iy) {
        double y = lin[iy];
        for (int ix = 0; ix < N; ++ix) {
            int st = eval_point_cascade3(lin[ix], y, lam, r_esc_sq, max_iter, xs, 0.0, 0);
            dense_out[iy * N + ix] = (uint8_t)(st > 0 ? 1 : 0);
        }
    }
    double t_dense = wall_sec() - t0;

    /* 2. Compiled C99 Dual-Certified Cascade III */
    double t1 = wall_sec();
    int culled_ext = 0, trapped_int = 0, unresolved = 0;
    for (int iy0 = 0; iy0 < N; iy0 += 32) {
        for (int ix0 = 0; ix0 < N; ix0 += 32) {
            if (tile_certified_escaped(lin[ix0], lin[ix0+31], lin[iy0], lin[iy0+31], lam, r_esc_sq_hi, 12)) {
                culled_ext += 1024;
                continue;
            }
            for (int iy1 = iy0; iy1 < iy0 + 32; iy1 += 16) {
                for (int ix1 = ix0; ix1 < ix0 + 32; ix1 += 16) {
                    if (tile_certified_escaped(lin[ix1], lin[ix1+15], lin[iy1], lin[iy1+15], lam, r_esc_sq_hi, 12)) {
                        culled_ext += 256;
                        continue;
                    }
                    for (int iy2 = iy1; iy2 < iy1 + 16; iy2 += 8) {
                        for (int ix2 = ix1; ix2 < ix1 + 16; ix2 += 8) {
                            if (tile_certified_escaped(lin[ix2], lin[ix2+7], lin[iy2], lin[iy2+7], lam, r_esc_sq_hi, 12)) {
                                culled_ext += 64;
                                continue;
                            }
                            for (int dy = 0; dy < 8; ++dy) {
                                int iy = iy2 + dy;
                                double y = lin[iy];
                                for (int dx = 0; dx < 8; ++dx) {
                                    int ix = ix2 + dx;
                                    int st = eval_point_cascade3(lin[ix], y, lam, r_esc_sq, max_iter, xs, r_trap_sq, r_euclid > 0.0);
                                    cas_out[iy * N + ix] = (uint8_t)st;
                                    if (st == 1) trapped_int++;
                                    else if (st == 2) unresolved++;
                                }
                            }
                        }
                    }
                }
            }
        }
    }
    double t_cas = wall_sec() - t1;

    int false_esc = 0, false_bnd = 0, total_non = 0;
    for (int i = 0; i < N * N; ++i) {
        int d_non = dense_out[i];
        int c_non = (cas_out[i] > 0) ? 1 : 0;
        total_non += c_non;
        if (d_non && !c_non) false_esc++;
        if (!d_non && cas_out[i] == 1) false_bnd++;
    }

    printf("{\"c99_dense_sec\":%.6f,\"c99_cascade_sec\":%.6f,\"speedup_vs_c99_dense\":%.3f,"
           "\"culled_ext\":%d,\"trapped_int\":%d,\"unresolved\":%d,\"total_non_escaped\":%d,"
           "\"false_escapes\":%d,\"false_bounded\":%d}\n",
           t_dense, t_cas, t_dense / fmax(t_cas, 1e-9),
           culled_ext, trapped_int, unresolved, total_non, false_esc, false_bnd);

    free(dense_out); free(cas_out); free(lin);
    return (false_esc == 0 && false_bnd == 0) ? 0 : 1;
}
