// the lens: what is out of focus spreads into a small disc, and never spills over something sharper in front of it
#include <math.h>
#include <stdlib.h>
#include <omp.h>
void lens(const float *in, const float *z, const float *rad, int w, int h, int R, float *out) {
    #pragma omp parallel for schedule(dynamic, 8)
    for (int y = 0; y < h; y++) for (int x = 0; x < w; x++) { long p = (long)y * w + x; float rp = rad[p], zp = z[p], s[3] = {0, 0, 0}, t = 0;
        for (int dy = -R; dy <= R; dy++) for (int dx = -R; dx <= R; dx++) { int X = x + dx, Y = y + dy; if (X < 0 || Y < 0 || X >= w || Y >= h) continue; long q = (long)Y * w + X; float rq = rad[q]; if (z[q] > zp * 1.05f && rq > rp) rq = rp; float d = sqrtf((float)(dx * dx + dy * dy)), c = rq + .5f - d; if (c <= 0) continue; if (c > 1) c = 1; float a = c / (3.14159f * rq * rq + 1.f);
            t += a; for (int n = 0; n < 3; n++) s[n] += a * in[3 * q + n]; }
        for (int n = 0; n < 3; n++) out[3 * p + n] = s[n] / t; } }
