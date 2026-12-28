// Every ray of many neighbouring real frames is put back where it hit the world, and seen again from one camera.
#include <math.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <omp.h>
typedef struct { float eye[3], R[3], U[3], F[3], f, cx, cy; } Cam;      // cx, cy and f in output pixels
typedef struct { float c[3], r, win; int move; float M[12]; } Ball;       // a place where something changes: only close moments count there; "move" carries a rolling thing to where it is now
#define SKYZ 5e4f
static inline void atomic_min(float *p, float v) { int32_t old, neu; memcpy(&neu, &v, 4); __atomic_load((int32_t *)p, &old, __ATOMIC_RELAXED); float o; memcpy(&o, &old, 4);
    while (v < o) { if (__atomic_compare_exchange((int32_t *)p, &old, &neu, 1, __ATOMIC_RELAXED, __ATOMIC_RELAXED)) return; memcpy(&o, &old, 4); } }
static inline float tolz(float z) { return z > SKYZ ? 1e30f : z * (.004f + z * .0003f) + .008f; }
typedef struct { const Cam *cams, *t; const float *jit, *dt; const Ball *balls; int nb, W, H; float **zs; } Job;
static inline long place(const Job *J, int k, int i, int j, float *zt) {
    const Cam *c = &J->cams[k], *t = J->t; float z = J->zs[k][(long)j * J->W + i], a = ((i + .5f) * .5f - c->cx + J->jit[2 * k]) / c->f, b = (c->cy + J->jit[2 * k + 1] - (j + .5f) * .5f) / c->f; int sky = z > SKYZ; float zz = sky ? 1e6f : z, d[3];
    for (int n = 0; n < 3; n++) d[n] = zz * (c->F[n] + a * c->R[n] + b * c->U[n]);
    if (!sky) { for (int n = 0; n < 3; n++) d[n] += c->eye[n];
        for (int m = 0; m < J->nb; m++) { const Ball *B = &J->balls[k * J->nb + m]; float x = d[0] - B->c[0], y = d[1] - B->c[1], w = d[2] - B->c[2]; if (x * x + y * y + w * w > B->r * B->r) continue; if (fabsf(J->dt[k]) > B->win) return -1;
            if (B->move) { float e[3]; for (int n = 0; n < 3; n++) e[n] = B->M[4 * n] * d[0] + B->M[4 * n + 1] * d[1] + B->M[4 * n + 2] * d[2] + B->M[4 * n + 3]; memcpy(d, e, 12); } break; }
        for (int n = 0; n < 3; n++) d[n] -= t->eye[n]; }
    float x = d[0] * t->R[0] + d[1] * t->R[1] + d[2] * t->R[2], y = d[0] * t->U[0] + d[1] * t->U[1] + d[2] * t->U[2], q = d[0] * t->F[0] + d[1] * t->F[1] + d[2] * t->F[2];
    if (q < .02f) return -1; float u = (x / q * t->f + t->cx) * 2, v = (t->cy - y / q * t->f) * 2; if (!(u >= 0 && v >= 0 && u < J->W && v < J->H)) return -1; *zt = q; return (long)v * J->W + (long)u; }
// where a point of this moment was at the moment of frame k; 0 if that frame does not count there
static inline int back(const Job *J, int k, const float *P, float *e) { memcpy(e, P, 12);
    for (int m = 0; m < J->nb; m++) { const Ball *B = &J->balls[k * J->nb + m]; float c[3]; memcpy(c, B->c, 12); if (B->move) for (int n = 0; n < 3; n++) c[n] = B->M[4 * n] * B->c[0] + B->M[4 * n + 1] * B->c[1] + B->M[4 * n + 2] * B->c[2] + B->M[4 * n + 3];
        float x = P[0] - c[0], y = P[1] - c[1], w = P[2] - c[2]; if (x * x + y * y + w * w > B->r * B->r) continue; if (fabsf(J->dt[k]) > B->win) return 0;
        if (B->move) { float g[3]; for (int n = 0; n < 3; n++) g[n] = P[n] - B->M[4 * n + 3]; for (int n = 0; n < 3; n++) e[n] = B->M[n] * g[0] + B->M[4 + n] * g[1] + B->M[8 + n] * g[2]; } break; }
    return 1; }
// what frame k saw where point e is: the ray nearest to it (-1: outside its picture), and how deep e lies there
static inline long look(const Job *J, int k, const float *e, float *qq) { const Cam *c = &J->cams[k]; float d[3] = {e[0] - c->eye[0], e[1] - c->eye[1], e[2] - c->eye[2]}, q = d[0] * c->F[0] + d[1] * c->F[1] + d[2] * c->F[2]; if (q < .02f) return -1;
    float uu = ((d[0] * c->R[0] + d[1] * c->R[1] + d[2] * c->R[2]) / q * c->f + c->cx - J->jit[2 * k]) * 2, vv = (c->cy + J->jit[2 * k + 1] - (d[0] * c->U[0] + d[1] * c->U[1] + d[2] * c->U[2]) / q * c->f) * 2; if (!(uu >= 0 && vv >= 0 && uu < J->W && vv < J->H)) return -1; *qq = q; return (long)vv * J->W + (long)uu; }
void gather(int N, float **rgb, float **zs, const Cam *cams, const float *jit, const float *wt, const float *dt, const Ball *balls, int nb, float close_, const Cam *t, int W, int H, float clampv, float *out, float *depth) {
    Job J = {cams, t, jit, dt, balls, nb, W, H, zs}; long M = (long)W * H; float *z0 = malloc(M * 4), *z1 = malloc(M * 4), *A = calloc(M * 4, 4), *B = calloc(M * 4, 4), *An = calloc(M, 4);
    #pragma omp parallel for
    for (long i = 0; i < M; i++) z0[i] = z1[i] = 1e30f;
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { float q; long p = place(&J, k, i, j, &q); if (p >= 0) atomic_min(&z0[p], q); }
    // a thing that has come closer since an earlier frame: its rays now lie further apart than the spots of this picture. Find spots that fell between them.
    float *zS = malloc(M * 4), *hole = calloc(M * 3, 4);
    #pragma omp parallel for
    for (long i = 0; i < M; i++) zS[i] = 1e30f;
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { float z = zs[k][(long)j * W + i]; if (z > SKYZ) continue; float q; long p = place(&J, k, i, j, &q); if (p < 0) continue; float m = z * t->f / (q * cams[k].f); if (m < .8f) continue; int h = (int)ceilf(fminf(.75f * m, 8)), v = p / W, u = p % W;
        for (int y = v - h < 0 ? 0 : v - h; y <= v + h && y < H; y++) for (int x = u - h < 0 ? 0 : u - h; x <= u + h && x < W; x++) atomic_min(&zS[(long)y * W + x], q); }
    #pragma omp parallel for schedule(dynamic, 16)
    for (int v = 0; v < H; v++) for (int u = 0; u < W; u++) { long p = (long)v * W + u; float zz = zS[p]; hole[3 * p] = -1; if (zz > 1e29f || zz + 2 * tolz(zz) >= z0[p]) continue;
        float x = ((u + .5f) * .5f - t->cx) / t->f, y = (t->cy - (v + .5f) * .5f) / t->f, P[3], e[3], yes = 0, no = 0, C[3] = {0, 0, 0}, cw = 0; for (int n = 0; n < 3; n++) P[n] = t->eye[n] + zz * (t->F[n] + x * t->R[n] + y * t->U[n]);
        for (int k = 0; k < N; k++) { float q; if (!back(&J, k, P, e)) continue; long s = look(&J, k, e, &q); if (s < 0) continue; float zk = zs[k][s], r = zz * cams[k].f / (q * t->f), g = wt[k] * fminf(r * r, 1.5f); if (zk < q - 3 * tolz(q)) continue; if (zk > q + 3 * tolz(q)) { no += g; continue; } yes += g;
            const float *c = rgb[k] + 3 * s; float m = fmaxf(c[0], fmaxf(c[1], c[2])), w = m > clampv ? g * clampv / m : g; for (int n = 0; n < 3; n++) C[n] += c[n] * w; cw += g; }
        if (yes > no && cw > 0) for (int n = 0; n < 3; n++) hole[3 * p + n] = C[n] / cw; }
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) { if (fabsf(dt[k]) > close_) continue; for (int i = 0; i < W; i++) { float q; long p = place(&J, k, i, j, &q); if (p >= 0 && q > z0[p] + tolz(z0[p])) atomic_min(&z1[p], q); } }
    #pragma omp parallel for collapse(2) schedule(dynamic, 16)
    for (int k = 0; k < N; k++) for (int j = 0; j < H; j++) for (int i = 0; i < W; i++) { long s = (long)j * W + i; float q; long p = place(&J, k, i, j, &q); if (p < 0) continue; int nearby = fabsf(dt[k]) <= close_, front = q <= z0[p] + tolz(z0[p]);
        float *D = front ? A : (nearby && q <= z1[p] + 2 * tolz(z1[p])) ? B : 0; if (!D) continue; float w = wt[k]; const float *c = rgb[k] + 3 * s; float m = fmaxf(c[0], fmaxf(c[1], c[2])), g = m > clampv ? w * clampv / m : w;
        for (int n = 0; n < 3; n++) {
            #pragma omp atomic
            D[4 * p + n] += c[n] * g; }
        #pragma omp atomic
        D[4 * p + 3] += w;
        if (front && nearby) {
            #pragma omp atomic
            An[p] += 1; } }
    #pragma omp parallel for schedule(dynamic, 16)
    for (int v = 0; v < H; v++) for (int u = 0; u < W; u++) { long p = (long)v * W + u; float al = 1, zz = z0[p]; float *a = A + 4 * p, *b = B + 4 * p; depth[p] = zz;
        if (hole[3 * p] >= 0) { memcpy(out + 3 * p, hole + 3 * p, 12); depth[p] = zS[p]; continue; }
        if (zz > 1e29f || a[3] <= 0) { out[3 * p] = -1; continue; }
        if (b[3] > 0) { // how many rays should this surface have caught at this very moment if it filled the whole spot?
            float x = ((u + .5f) * .5f - t->cx) / t->f, y = (t->cy - (v + .5f) * .5f) / t->f, P[3], want = 0; for (int n = 0; n < 3; n++) P[n] = t->eye[n] + zz * (t->F[n] + x * t->R[n] + y * t->U[n]);
            float S = 0, F = 0, e[3];
            for (int k = 0; k < N; k++) { if (fabsf(dt[k]) > close_ || !back(&J, k, P, e)) continue; float q; long s = look(&J, k, e, &q); if (s < 0) continue; float zk = zs[k][s]; if (zk < q - 2 * tolz(q)) continue; float r = zz * cams[k].f / (q * t->f); want += r * r; if (zk > q + 3 * tolz(q)) F += r * r; else S += r * r; }
            al = F <= .12f * (S + F) ? 1 : fminf(1, An[p] / (.72f * want)); }
        for (int n = 0; n < 3; n++) out[3 * p + n] = al * a[n] / a[3] + (al < 1 ? (1 - al) * b[n] / b[3] : 0); }
    free(zS); free(hole); free(z0); free(z1); free(A); free(B); free(An); }
