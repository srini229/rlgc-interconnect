/* Speeds up MUMPS in the pip package palace-solver: its zgemmt goes column by column through zgemv.
   This version does the same update in blocks through zgemm. Results agree to rounding.
   gcc -O2 -shared -fPIC -o gemmt_shim.so gemmt_shim.c ; export LD_PRELOAD=$PWD/gemmt_shim.so */
#include <complex.h>
typedef double complex Z;
extern void zgemm_(const char*, const char*, const int*, const int*, const int*, const Z*, const Z*, const int*,
                   const Z*, const int*, const Z*, Z*, const int*);
#define NB 96
void zgemmt_(const char *uplo, const char *ta, const char *tb, const int *n, const int *k, const Z *alpha,
             const Z *a, const int *lda, const Z *b, const int *ldb, const Z *beta, Z *c, const int *ldc)
{
    const int up = (*uplo == 'U' || *uplo == 'u'), na = (*ta == 'N' || *ta == 'n'), nb = (*tb == 'N' || *tb == 'n');
    const long LA = *lda, LB = *ldb, LC = *ldc;
    static const Z zero = 0; int ld = NB;
    for (int j = 0; j < *n; j += NB) {
        int m = *n - j < NB ? *n - j : NB; Z w[NB * NB];
        const Z *bj = nb ? b + j * LB : b + j, *aj = na ? a + j : a + j * LA;
        zgemm_(ta, tb, &m, &m, k, alpha, aj, lda, bj, ldb, &zero, w, &ld);
        for (int q = 0; q < m; q++)
            for (int p = up ? 0 : q; p < (up ? q + 1 : m); p++) {
                Z *x = c + (j + p) + (j + q) * LC;
                *x = (*beta == 0 ? 0 : *beta * *x) + w[p + q * NB];
            }
        int r = up ? j : *n - j - m;
        if (r > 0) {
            int s = up ? 0 : j + m;
            zgemm_(ta, tb, &r, &m, k, alpha, na ? a + s : a + s * LA, lda, bj, ldb, beta, c + s + j * LC, ldc);
        }
    }
}
