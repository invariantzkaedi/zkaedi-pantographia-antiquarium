/*
 * Freestanding 32-bit fixed-point ZCC WASM32 Horner Stability-Polynomial Classifier (Q10 input, Q14 coeffs).
 * Evaluates pilot degree-5 P_Z(lambda^2) monotonically certified over R without floats or heap allocation.
 * Safe 32-bit range: |lam_q10| > 1024 (|lam| > 1) is strictly unstable since P_Z(1) < 0 and P_Z'(x) < 0.
 */

int zkaedi_poly_stable_q10(int lam_q10) {
    int a = lam_q10 < 0 ? -lam_q10 : lam_q10;
    if (a >= 1024) {
        return 0;
    }
    int x_q10 = (a * a) / 1024;
    /* P_Z coefficients scaled by 16384 (2^14):
     * c0 = 16044, c1 = -82915, c2 = -57143, c3 = -23728, c4 = 333, c5 = -419
     */
    int acc = -419;
    acc = ((acc * x_q10) / 1024) + 333;
    acc = ((acc * x_q10) / 1024) - 23728;
    acc = ((acc * x_q10) / 1024) - 57143;
    acc = ((acc * x_q10) / 1024) - 82915;
    acc = ((acc * x_q10) / 1024) + 16044;
    return acc > 0 ? 1 : 0;
}

int main(void) {
    int s0 = zkaedi_poly_stable_q10(0);
    int s1 = zkaedi_poly_stable_q10(410);  /* ~0.400 < 0.4144 => 1 */
    int s2 = zkaedi_poly_stable_q10(440);  /* ~0.430 > 0.4144 => 0 */
    return (s0 == 1 && s1 == 1 && s2 == 0) ? 0 : 1;
}
