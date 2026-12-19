/* DNK-001 internal finite binary64 kernel. No external interface or model format.
 * Neumaier compensated sum, matched to CPython 3.14.4 finite float sum semantics.
 * Compile without FP contraction, fast math, reassociation or excess precision.
 */
#include <float.h>
#include <fenv.h>
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#include <xmmintrin.h>

#if FLT_RADIX != 2 || DBL_MANT_DIG != 53 || DBL_MAX_EXP != 1024 || FLT_EVAL_METHOD != 0
#error Unsupported floating point evaluation model
#endif

enum { MAX_DIM = 118, MAX_HEADS = 3, MAX_ROWS = 128 };

int dnk_environment(void) {
    return sizeof(double) == 8 && fegetround() == FE_TONEAREST &&
           (_mm_getcsr() & 0x8040u) == 0;
}

/* Every product is rounded before the compensated addition. */
static double dot_finite(const double *w, const double *x, size_t dim) {
    double acc = 0.0, lost = 0.0;
    for (size_t j = 0; j < dim; ++j) {
        double product = w[j] * x[j];
        double next = acc + product;
        if (!isfinite(product) || !isfinite(next)) return NAN;
        double correction = fabs(acc) >= fabs(product)
            ? (acc - next) + product : (product - next) + acc;
        lost = lost + correction;
        acc = next;
    }
    if (!isfinite(lost)) return NAN;
    return lost == 0.0 ? acc : acc + lost;
}

int dnk_dot(const double *w, const double *x, size_t dim, double *out) {
    if (!dnk_environment() || !w || !x || !out || dim == 0 || dim > MAX_DIM) return 1;
    double v = dot_finite(w, x, dim);
    if (!isfinite(v)) return 2;
    *out = v;
    return 0;
}

static double logistic(double z) {
    if (z >= 0.0) {
        double a = exp(-(z > 40.0 ? 40.0 : z));
        return 1.0 / (1.0 + a);
    }
    double a = exp(z < -40.0 ? -40.0 : z);
    return a / (1.0 + a);
}

/* Row layout: denominator, heads targets, dim features. No averaged gradients.
 * Caller owns disjoint bounded buffers; partial updates on rejection are discarded.
 */
int dnk_batch(double *w, const double *rows, size_t n, size_t dim,
              size_t heads, double rate, int logistic_head) {
    if (!dnk_environment() || !w || !rows || !n || n > MAX_ROWS ||
        !dim || dim > MAX_DIM || !heads || heads > MAX_HEADS ||
        (logistic_head != 0 && logistic_head != 1) ||
        (logistic_head && heads != 1) || !isfinite(rate) || rate <= 0.0)
        return 1;
    const size_t stride = 1 + heads + dim;
    for (size_t i = 0; i < n; ++i) {
        const double *row = rows + i * stride;
        const double *y = row + 1;
        const double *x = y + heads;
        if (!isfinite(row[0]) || row[0] <= 0.0) return 2;
        double alpha = rate / row[0];
        if (!isfinite(alpha)) return 2;
        for (size_t j = 0; j < dim; ++j)
            if (!isfinite(x[j])) return 2;
        for (size_t h = 0; h < heads; ++h) {
            double *v = w + h * dim;
            double z = dot_finite(v, x, dim);
            if (!isfinite(y[h]) || !isfinite(z)) return 2;
            if (logistic_head && (y[h] < 0.0 || y[h] > 1.0)) return 2;
            double delta = y[h] - (logistic_head ? logistic(z) : z);
            double step = alpha * delta;
            if (!isfinite(step)) return 2;
            for (size_t j = 0; j < dim; ++j) {
                double next = 0.99999 * v[j] + step * x[j];
                if (!isfinite(next)) return 2;
                v[j] = next;
            }
        }
    }
    return 0;
}
