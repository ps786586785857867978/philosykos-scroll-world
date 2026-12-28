// Every ray of many neighbouring real frames is put back where it hit the world, and seen again from one camera.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef struct { float eye[3], R[3], U[3], F[3], f, cx, cy; } Cam;      // cx, cy and f in output pixels
#define SKYZ 5e4f
static inline void atomic_min(float *p, float v) { int32_t old, neu; memcpy(&neu, &v, 4); __atomic_load((int32_t *)p, &old, __ATOMIC_RELAXED); float o; memcpy(&o, &old, 4);
    while (v < o) { if (__atomic_compare_exchange((int32_t *)p, &old, &neu, 1, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) return; memcpy(&o, &old, 4); } }
static inline float tolz(float z) { return z > SKYZ ? 1e30f : z * (.004f + z * .0003f) + .008f; }
static inline int place(const Cam *c, const Cam *t, float jx, float jy, int i, int j, float z, int W, int H, float *zt) {
    float a = ((i + .5f) * .5f - c->cx + jx) / c->f, b = (c->cy + jy - (j + .5f) * .5f) / c->f; int sky = z > SKYZ; float zz = sky ? 1e6f : z, d[3];
    for (int k = 0; k < 3; k++) d[k] = zz * (c->F[k] + a * c->R[k] + b * c->U[k]) + (sky ? 0 : c->eye[k] - t->eye[k]);
    float x = d[0] * t->R[0] + d[1] * t->R[1] + d[2] * t->R[2], y = d[0] * t->U[0] + d[1] * t->U[1] + d[2] * t->U[2], q = d[0] * t->F[0] + d[1] * t->F[1] + d[2] * t->F[2];
    if (q < .02f) return -1; float u = (x / q * t->f + t->cx) * 2, v = (t->cy - y / q * t->f) * 2; if (!(u >= 0 && v >= 0 && u < W && v < H)) return -1; *zt = q; return (int)v * W + (int)u; }
// rgb: float N x H x W x 3 pointers, z: N pointers; W, H are twice the output size
void gather(int N, float **rgb, float **zs, const Cam *cams, const float *jit, const float *wt, const Cam *t, int W, int H, float clampv, float *out, float *depth, float *cover) {
    long M = (long)W * H; float *z0 = malloc(M * 4), *z1 = malloc(M * 4), *A = calloc(M * 4, 4), *B = calloc(M * 4, 4);
    #pragma omp parallel for
    for (long i = 0; i < M; i++) z0[i] = z1[i] = 1e30f;
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { float q; int p = place(&cams[k], t, jit[2 * k], jit[2 * k + 1], i, j, zs[k][(long)j * W + i], W, H, &q); if (p >= 0) atomic_min(&z0[p], q); }
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { float q; int p = place(&cams[k], t, jit[2 * k], jit[2 * k + 1], i, j, zs[k][(long)j * W + i], W, H, &q); if (p >= 0 && q > z0[p] + tolz(z0[p])) atomic_min(&z1[p], q); }
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { long s = (long)j * W + i; float q; int p = place(&cams[k], t, jit[2 * k], jit[2 * k + 1], i, j, zs[k][s], W, H, &q); if (p < 0) continue;
        float *D = q <= z0[p] + tolz(z0[p]) ? A : q <= z1[p] + 2 * tolz(z1[p]) ? B : 0; if (!D) continue; float w = wt[k]; const float *c = rgb[k] + 3 * s; float m = fmaxf(c[0], fmaxf(c[1], c[2])), g = m > clampv ? w * clampv / m : w;
        for (int n = 0; n < 3; n++) {
            #pragma omp atomic
            D[4L * p + n] += c[n] * g; }
        #pragma omp atomic
        D[4L * p + 3] += w; }
    #pragma omp parallel for schedule(dynamic, 16)
    for (int v = 0; v < H; v++) for (int u = 0; u < W; u++) { long p = (long)v * W + u; float al = 1, zz = z0[p]; float *a = A + 4 * p, *b = B + 4 * p; depth[p] = zz;
        if (zz > 1e29f) { out[3 * p] = -1; cover[p] = 0; continue; }
        if (b[3] > 0) { // how many rays should this surface have caught here if it filled the whole spot?
            float x = ((u + .5f) * .5f - t->cx) / t->f, y = (t->cy - (v + .5f) * .5f) / t->f, P[3], want = 0; for (int n = 0; n < 3; n++) P[n] = t->eye[n] + zz * (t->F[n] + x * t->R[n] + y * t->U[n]);
            for (int k = 0; k < N; k++) { const Cam *c = &cams[k]; float d[3] = {P[0] - c->eye[0], P[1] - c->eye[1], P[2] - c->eye[2]}, q = d[0] * c->F[0] + d[1] * c->F[1] + d[2] * c->F[2]; if (q < .02f) continue;
                float uu = ((d[0] * c->R[0] + d[1] * c->R[1] + d[2] * c->R[2]) / q * c->f + c->cx - jit[2 * k]) * 2, vv = (c->cy + jit[2 * k + 1] - (d[0] * c->U[0] + d[1] * c->U[1] + d[2] * c->U[2]) / q * c->f) * 2; if (!(uu >= 0 && vv >= 0 && uu < W && vv < H)) continue;
                if (zs[k][(long)vv * W + (long)uu] < q - 2 * tolz(q)) continue; float r = zz * c->f / (q * t->f); want += wt[k] * r * r; }
            al = want > 0 ? fminf(1, a[3] / (.72f * want)) : 1; }
        for (int n = 0; n < 3; n++) out[3 * p + n] = al * a[n] / a[3] + (al < 1 ? (1 - al) * b[n] / b[3] : 0); cover[p] = al; }
    // a leaf passing close by is caught by few rays; close the pinholes in it before the sky shines through
    float all = 0; for (int k = 0; k < N; k++) all += wt[k]; float *o2 = malloc(M * 12), *d2 = malloc(M * 4);
    for (int it = 0; it < 3; it++) { memcpy(o2, out, M * 12); memcpy(d2, depth, M * 4);
        #pragma omp parallel for schedule(dynamic, 16)
        for (int v = 1; v < H - 1; v++) for (int u = 1; u < W - 1; u++) { long p = (long)v * W + u; float zz = d2[p]; int c = 0; float s[3] = {0, 0, 0}, zs_ = 0, sup = 0;
            for (int dv = -1; dv <= 1; dv++) for (int du = -1; du <= 1; du++) { long q = p + (long)dv * W + du; if (q == p || !(d2[q] < zz * .4f) || o2[3 * q] < 0) continue; c++; zs_ += d2[q]; sup += A[4 * q + 3]; for (int n = 0; n < 3; n++) s[n] += o2[3 * q + n]; }
            if (c >= 5 && sup / c < .55f * all) { for (int n = 0; n < 3; n++) out[3 * p + n] = s[n] / c; depth[p] = zs_ / c; A[4 * p + 3] = sup / c; } } }
    free(o2); free(d2);
    free(z0); free(z1); free(A); free(B); }
// colour through a cube of 65 steps a side, in stops from lo to hi
void lut3(long n, const float *in, float ev, const float *cube, int S, float lo, float hi, float *out) {
    float e = exp2f(ev), sc = (S - 1) / (hi - lo);
    #pragma omp parallel for
    for (long i = 0; i < n; i++) { int b[3]; float f[3]; for (int k = 0; k < 3; k++) { float v = (log2f(fmaxf(in[3 * i + k] * e, 1e-8f)) - lo) * sc; v = fminf(fmaxf(v, 0), S - 1.001f); b[k] = (int)v; f[k] = v - b[k]; }
        for (int c = 0; c < 3; c++) { float s = 0; for (int q = 0; q < 8; q++) { int x = b[0] + (q & 1), y = b[1] + (q >> 1 & 1), z = b[2] + (q >> 2); s += cube[3 * ((long)(z * S + y) * S + x) + c] * ((q & 1) ? f[0] : 1 - f[0]) * ((q >> 1 & 1) ? f[1] : 1 - f[1]) * ((q >> 2) ? f[2] : 1 - f[2]); } out[3 * i + c] = s; } } }
