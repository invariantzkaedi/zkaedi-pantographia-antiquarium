#ifndef PANTOGRAPHIA_SDK_H
#define PANTOGRAPHIA_SDK_H
int pantographia_wormhole_w_q10(int s_q10, int d_q10, int e_q10, int mut_a, int mut_b);
int pantographia_budget_reserve_ok(int spent, int reserved, int est, int limit);
int pantographia_eig_score_q10(int info_q10, int val_q10, int conf_q10, int cost_q10);
#endif
