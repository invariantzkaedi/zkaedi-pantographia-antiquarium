#include <stdio.h>
/*
 * Freestanding scalar integer Q10 fixed-point (SCALE = 1024) ZKAEDI Recurrence Kernel
 * Designed cleanly for ZCC --target=wasm32 compilation & Node WASM32 differential verification.
 * Computes escape iterations for 16-bit/32-bit scaled quaternions without floats or heap allocation.
 */

int zkaedi_step_q10(int qw, int qx, int qy, int qz,
                    int pw, int px, int py, int pz,
                    int cw, int cx, int cy, int cz,
                    int lam_q10, int max_iter, int r_sq_q20) {
    int i;
    for (i = 0; i < max_iter; i = i + 1) {
        int n2 = qw * qw + qx * qx + qy * qy + qz * qz;
        if (n2 > r_sq_q20) {
            return i;
        }
        int nw = ((qw * qw - qx * qx - qy * qy - qz * qz) / 1024) + cw;
        int nx = ((2 * qw * qx) / 1024) + cx;
        int ny = ((2 * qw * qy) / 1024) + cy;
        int nz = ((2 * qw * qz) / 1024) + cz;

        /* Commutator cross-product: 2 * (q_im x p_im) scaled cleanly in Q10 */
        int crx = (2 * (qy * pz - qz * py)) / 1024;
        int cry = (2 * (qz * px - qx * pz)) / 1024;
        int crz = (2 * (qx * py - qy * px)) / 1024;

        int pn2_q10 = (pw * pw + px * px + py * py + pz * pz) / 1024;
        int denom = 1024 + pn2_q10;
        if (denom < 1024) denom = 1024;

        int mx = (lam_q10 * crx) / denom;
        int my = (lam_q10 * cry) / denom;
        int mz = (lam_q10 * crz) / denom;

        pw = qw; px = qx; py = qy; pz = qz;
        qw = nw; qx = nx + mx; qy = ny + my; qz = nz + mz;
    }
    return -1;
}


int main(void) {
    int qw,qx,qy,qz,pw,px,py,pz,cw,cx,cy,cz,lam,mi,rsq;
    while (scanf("%d %d %d %d %d %d %d %d %d %d %d %d %d %d %d",
                 &qw,&qx,&qy,&qz,&pw,&px,&py,&pz,&cw,&cx,&cy,&cz,&lam,&mi,&rsq) == 15) {
        printf("%d\n", zkaedi_step_q10(qw,qx,qy,qz,pw,px,py,pz,cw,cx,cy,cz,lam,mi,rsq));
    }
    return 0;
}
