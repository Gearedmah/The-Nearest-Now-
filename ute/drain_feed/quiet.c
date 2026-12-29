/* One corner of the key, `time` after a fresh start. v = three drains, delay, hump, total. Heun steps. */
#include <math.h>
#include <stdlib.h>
static double hump(double x, double n) { return x/(1 + pow(fabs(x), n)); }
static void f(const double *x, const double *o, const double *v, double *k) {
    double s = 1 - (x[0] + x[1] + x[2])/v[5];
    k[0] = s*hump(o[2], v[4]) - v[0]*x[0]; k[1] = s*hump(o[0], v[4]) - v[1]*x[1]; k[2] = s*hump(o[1], v[4]) - v[2]*x[2];
}
static void ago(const double *X, long i, double L, double *o) {
    long a = (long)L; double r = L - a; long p = i - a, q = p - 1; if (p < 0) p = 0; if (q < 0) q = 0;
    for (int j = 0; j < 3; j++) o[j] = (1 - r)*X[3*p + j] + r*X[3*q + j];
}
void answers(long m, const double *v, const double *ask, long steps, double dt, double *out) {
    double *X = malloc(sizeof(double)*3*(steps + 2)), o[3], k[3], l[3], y[3];
    for (long c = 0; c < m; c++) {
        const double *w = v + 6*c; double L = w[3]/dt; if (L < 1) L = 1;
        for (int j = 0; j < 3; j++) X[j] = ask[3*c + j];
        for (long i = 0; i < steps; i++) {
            double *x = X + 3*i, *z = x + 3; ago(X, i, L, o); f(x, o, w, k);
            for (int j = 0; j < 3; j++) z[j] = y[j] = x[j] + dt*k[j];
            ago(X, i + 1, L, o); f(y, o, w, l);
            for (int j = 0; j < 3; j++) { z[j] = x[j] + dt/2*(k[j] + l[j]); if (!(fabs(z[j]) < 1e3)) z[j] = 1e3; }
        }
        out[c] = X[3*steps];
    }
    free(X);
}
