#include <stdio.h>

/* ZKAEDI PANTOGRAPHIA OMEGA v4.0 — Hardened Freestanding C99 / WASM32 Kernel */

static int _clamp_range(int v, int lo, int hi) {
    if (v < lo) return lo;
    if (v > hi) return hi;
    return v;
}

int pantographia_wormhole_w_q10(int s_q10, int d_q10, int e_q10, int mut_a, int mut_b) {
    if (mut_a != mut_b) {
        return 0;
    }
    if (s_q10 < 0 || d_q10 < 0 || e_q10 < 0) {
        return 0;
    }
    int sc = _clamp_range(s_q10, 0, 1024);
    int dc = _clamp_range(d_q10, 0, 1024);
    int ec = _clamp_range(e_q10, 0, 1024);
    int sd = (sc * dc) >> 10;
    int w = (sd * ec) >> 10;
    if (w > 1024) {
        w = 1024;
    }
    return w;
}

int pantographia_budget_reserve_ok(int spent, int reserved, int est, int limit) {
    if (spent < 0 || reserved < 0 || est < 0 || limit < 0) {
        return 0;
    }
    if (spent > limit - reserved) {
        return 0;
    }
    if (est > (limit - spent - reserved)) {
        return 0;
    }
    return 1;
}

int pantographia_eig_score_q10(int info_q10, int val_q10, int conf_q10, int cost_q10) {
    if (info_q10 < 0 || val_q10 < 0 || conf_q10 < 0 || cost_q10 < 0) {
        return 0;
    }
    int ic = _clamp_range(info_q10, 0, 16384);
    int vc = _clamp_range(val_q10, 0, 1024);
    int cc = _clamp_range(conf_q10, 0, 1024);
    int mc = _clamp_range(cost_q10, 0, 16384);
    int num = (ic * vc) >> 10;
    num = (num * cc) >> 10;
    int denom = 10 + (mc * 10);
    if (denom <= 0) {
        return 0;
    }
    return (num << 10) / denom;
}

int main(void) {
    int op, a, b, c, d, e;
    while (scanf("%d %d %d %d %d %d", &op, &a, &b, &c, &d, &e) == 6) {
        if (op == 0) {
            printf("%d\n", pantographia_wormhole_w_q10(a, b, c, d, e));
        } else if (op == 1) {
            printf("%d\n", pantographia_budget_reserve_ok(a, b, c, d));
        } else {
            printf("%d\n", pantographia_eig_score_q10(a, b, c, d));
        }
    }
    return 0;
}
