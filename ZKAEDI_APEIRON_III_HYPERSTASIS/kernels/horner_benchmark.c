#define _POSIX_C_SOURCE 199309L
#include <math.h>
#include <stdio.h>
#include <time.h>

static double wall_sec(void) {
    struct timespec ts;
    clock_gettime(CLOCK_MONOTONIC, &ts);
    return (double)ts.tv_sec + 1e-9 * (double)ts.tv_nsec;
}

typedef struct { double r, i; } cpx;
static inline cpx cmul(cpx a, cpx b) { return (cpx){a.r*b.r - a.i*b.i, a.r*b.i + a.i*b.r}; }
static inline cpx cadd(cpx a, cpx b) { return (cpx){a.r + b.r, a.i + b.i}; }
static inline cpx csub(cpx a, cpx b) { return (cpx){a.r - b.r, a.i - b.i}; }

int main(void) {
    /* Certified period-3 pilot orbit & stability polynomial coefficients */
    const double a[3] = {0.1301425841041864, -0.19177790251687507, -0.7214398815331093};
    const double b[3] = {0.09335413603151336, 0.7471403117399578, 0.43627161099746146};
    const double zp2[3] = {
        a[2]*a[2] + b[2]*b[2],
        a[0]*a[0] + b[0]*b[0],
        a[1]*a[1] + b[1]*b[1]
    };
    const double P[6] = {
        0.979250088548237, -5.060705893369495, -3.487712696704292,
        -1.448264108465584, 0.020319511666895, -0.025582000503134
    };
    const double dp = 0.04579862921172844; /* prod(2*b_n/(1+|z_{n-1}|^2)) */
    const int N_TEST = 100000;
    const int REPS = 50; /* 5,000,000 total evaluations per kernel */

    int agree = 0;
    volatile double sink1 = 0.0, sink2 = 0.0;

    /* Agreement check on 100k test lambdas across [-0.7, +0.7] */
    for (int i = 0; i < N_TEST; ++i) {
        double lam = -0.7 + 1.4 * (double)i / (double)(N_TEST - 1);
        double x = lam * lam;
        double pv = ((((P[5]*x + P[4])*x + P[3])*x + P[2])*x + P[1])*x + P[0];
        double dm = fabs(dp * lam * lam * lam);
        int poly_stable = (dm < 1.0 && pv > 0.0);

        cpx m00 = {1,0}, m01 = {0,0}, m10 = {0,0}, m11 = {1,0};
        for (int k = 0; k < 3; ++k) {
            double kap = (2.0 * lam) / (1.0 + zp2[k]);
            double bp = b[(k + 2) % 3];
            cpx t00 = {2.0 * a[k], -kap * bp};
            cpx t01 = {0.0, kap * b[k]};
            cpx n00 = cadd(cmul(t00, m00), cmul(t01, m10));
            cpx n01 = cadd(cmul(t00, m01), cmul(t01, m11));
            m10 = m00; m11 = m01; m00 = n00; m01 = n01;
        }
        cpx tr = cadd(m00, m11);
        cpx det = csub(cmul(m00, m11), cmul(m01, m10));
        cpx disc = csub(cmul(tr, tr), (cpx){4.0 * det.r, 4.0 * det.i});
        double r = hypot(disc.r, disc.i);
        double sr = sqrt(0.5 * (r + disc.r));
        double si = (disc.i >= 0 ? 1.0 : -1.0) * sqrt(fmax(0.0, 0.5 * (r - disc.r)));
        double e1 = hypot(0.5*(tr.r + sr), 0.5*(tr.i + si));
        double e2 = hypot(0.5*(tr.r - sr), 0.5*(tr.i - si));
        int eig_stable = (fmax(e1, e2) < 1.0);
        if (poly_stable == eig_stable) agree++;
    }

    double t0 = wall_sec();
    double acc1 = 0.0;
    for (int rep = 0; rep < REPS; ++rep) {
        for (int i = 0; i < N_TEST; ++i) {
            double lam = -0.7 + 1.4 * (double)i / (double)(N_TEST - 1);
            double x = lam * lam;
            double pv = ((((P[5]*x + P[4])*x + P[3])*x + P[2])*x + P[1])*x + P[0];
            acc1 += pv;
        }
    }
    double t_horner = wall_sec() - t0;
    sink1 = acc1;

    double t1 = wall_sec();
    double acc2 = 0.0;
    for (int rep = 0; rep < REPS; ++rep) {
        for (int i = 0; i < N_TEST; ++i) {
            double lam = -0.7 + 1.4 * (double)i / (double)(N_TEST - 1);
            cpx m00 = {1,0}, m01 = {0,0}, m10 = {0,0}, m11 = {1,0};
            for (int k = 0; k < 3; ++k) {
                double kap = (2.0 * lam) / (1.0 + zp2[k]);
                double bp = b[(k + 2) % 3];
                cpx t00 = {2.0 * a[k], -kap * bp};
                cpx t01 = {0.0, kap * b[k]};
                cpx n00 = cadd(cmul(t00, m00), cmul(t01, m10));
                cpx n01 = cadd(cmul(t00, m01), cmul(t01, m11));
                m10 = m00; m11 = m01; m00 = n00; m01 = n01;
            }
            cpx tr = cadd(m00, m11);
            cpx det = csub(cmul(m00, m11), cmul(m01, m10));
            cpx disc = csub(cmul(tr, tr), (cpx){4.0 * det.r, 4.0 * det.i});
            double r = hypot(disc.r, disc.i);
            double sr = sqrt(0.5 * (r + disc.r));
            double si = (disc.i >= 0 ? 1.0 : -1.0) * sqrt(fmax(0.0, 0.5 * (r - disc.r)));
            double e1 = hypot(0.5*(tr.r + sr), 0.5*(tr.i + si));
            double e2 = hypot(0.5*(tr.r - sr), 0.5*(tr.i - si));
            acc2 += fmax(e1, e2);
        }
    }
    double t_eig = wall_sec() - t1;
    sink2 = acc2;
    (void)sink1; (void)sink2;

    printf("{\"evals\":%d,\"classification_agreements\":%d,\"horner_sec\":%.6f,\"complex_eig_sec\":%.6f,\"horner_speedup\":%.2f}\n",
           N_TEST * REPS, agree, t_horner, t_eig, t_eig / fmax(t_horner, 1e-9));
    return 0;
}
