"""The camera's walk. Frames 0..899, with the site's five stops at 0, 218, 391, 632, 899."""
import math, numpy as np
OFF = np.array([1.43, -13.5, -.05])                       # where the approved first-tree scene sits in the world
OLD = np.array([2.45, 121.2]); STONE = np.array([1.02, 119.75])
def path(y):
    y = np.asarray(y, float); hill = .55 + 2.1 * np.sin(y * .052 - .15) * np.clip(y / 12, 0, 1) - .2 * np.clip(y / 6, 0, 1)
    f = y + 13.5; first = -.30 - .055 * f + .16 * np.sin(f * .55 + .6) + 1.43
    t = np.clip((y + 3) / 3., 0, 1); t = t * t * (3 - 2 * t); return first * (1 - t) + hill * t
def ground(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    z = np.interp(y, [-6, 0, 2.5, 5, 10, 18, 30, 48, 95, 118, 126, 150, 230, 420], [.1, 0, -.18, -1.0, -3.6, -7.4, -10.6, -11.8, -12.0, -11.75, -11.75, -10.9, .5, 12])
    z = z + .10 * np.sin(x * .55 + y * .21) + .05 * np.sin(x * 1.7 - y * .9) + .012 * np.maximum(0, np.abs(x) - 6) * np.clip(y / 40, 0, 1) + .35 * np.sin(x * .11 + 1) * np.clip(y / 30, 0, 1) + 2.4 * np.sin(x * .021 + y * .013) * np.clip((y - 140) / 80, 0, 1)
    z = z - .07 * np.exp(-((x - path(y)) / .55) ** 2)
    fx, fy = x - OFF[0], y - OFF[1]
    g = .05 * np.sin(fx * .9 + fy * .4) + .035 * np.sin(fx * 2.1 - fy * 1.3) + .012 * np.sin(fx * 5 + fy * 4.1) - .05 * np.exp(-((x - path(y)) / .30) ** 2) + .018 * np.maximum(0, np.abs(fx + .3) - 1.5) ** 1.3 + .010 * np.clip(fy - 3, 0, 9) + OFF[2]
    t = np.clip((y + 3.2) / 3.4, 0, 1); t = t * t * (3 - 2 * t); return g * (1 - t) + z * t
def _on(y, h, dx=0.): return (float(path(y)) + dx, y, float(ground(path(y) + dx, y)) + h)
F = lambda x, y, z: (x + OFF[0], y + OFF[1], z + OFF[2])
BASE = float(ground(*STONE)); TOP = .46                    # the stone's seat, metres over the ground
# frame, eye, yaw, pitch, lens, focus m, aperture cm, exposure, haze
KEYS = [
 (0,   F(0, 0, 1.30), 0, 3.5, 35, .67, .13, 1.75, 0),
 (34,  F(-.07, .10, 1.245), 1.0, 3.0, 34, .62, .13, 1.75, .05),
 (66,  F(-.27, .36, 1.12), 1.0, 3.5, 33, 1.0, .13, 1.75, .15),
 (98,  F(-.42, .95, 1.05), .5, 4.5, 32, 3.0, .13, 1.74, .3),
 (128, F(-.52, 2.1, 1.16), 0, 3.0, 31, 6, .13, 1.72, .5),
 (158, F(-.64, 4.6, 1.42), .5, 0, 30.5, 9, .14, 1.70, .8),
 (188, F(-.98, 8.6, 1.75), 1.0, -4, 30, 9, .14, 1.66, 1.2),
 (218, (0, -.4, 2.35 + float(ground(0, 0))), 1.15, -7.5, 30, 9, .14, 1.62, 1.5),
 (246, _on(4.6, 2.35), 1.0, -8.5, 30, 12, .14, 1.62, 1.5),
 (280, _on(12.5, 2.15), 1.5, -7.5, 30, 14, .14, 1.64, 1.4),
 (320, _on(24, 1.85), 3.0, -3.5, 31, 12, .14, 1.68, 1.3),
 (358, _on(36.5, 1.62), 1.0, -.6, 32, 10, .13, 1.72, 1.2),
 (391, _on(45.6, 1.55, -.10), -3.0, .8, 34, 10, .13, 1.74, 1.2),
 (418, _on(48.0, 1.50, -.48), -3.0, .8, 33, 10, .13, 1.75, 1.2),
 (456, _on(57, 1.52, -.10), -4.5, .8, 32, 10, .14, 1.75, 1.2),
 (505, _on(72, 1.55), -5.5, .8, 32, 12, .14, 1.74, 1.2),
 (555, _on(89, 1.55), -2.0, 1.0, 33, 14, .14, 1.72, 1.2),
 (592, _on(103.0, 1.52), 12.0, 1.6, 35, 10, .14, 1.76, 1.1),
 (632, (-1.30, 118.05, float(ground(-1.30, 118.05)) + 1.42), 51.0, -1.6, 38, 4.3, .15, 1.80, .8),
 (668, (-.72, 118.45, float(ground(-.72, 118.45)) + 1.18), 48.0, -4.5, 43, 3.2, .16, 1.80, .6),
 (712, (-.08, 118.72, BASE + .88), 42.0, -10.0, 54, 1.7, .15, 1.80, .4),
 (765, (.36, 118.88, BASE + .68), 34.5, -7.0, 70, 1.08, .14, 1.80, .3),
 (830, (.55, 118.98, BASE + .585), 29.6, -3.6, 73, .89, .13, 1.90, .3),
 (899, (.582, 119.021, BASE + .575), 28.9, -2.8, 74, .85, .13, 1.90, .3),
]
# upright framing: lens, shift x, shift y
TALL = [(0, 62, -.03, -.235), (100, 48, -.02, -.12), (218, 40, -.03, -.12), (300, 40, -.02, -.08), (391, 42, 0, -.08), (440, 42, 0, -.08), (555, 42, 0, -.08), (632, 50, .05, -.12), (720, 60, 0, -.12), (830, 80, -.005, -.15), (899, 82, -.005, -.15)]
def pchip(x, y, q):
    x, y = np.asarray(x, float), np.asarray(y, float); h = np.diff(x); d = np.diff(y, axis=0) / h[:, None]; m = np.zeros_like(y); w1, w2 = (2 * h[1:] + h[:-1])[:, None], (h[1:] + 2 * h[:-1])[:, None]
    same = d[:-1] * d[1:] > 0
    with np.errstate(divide='ignore', invalid='ignore'): m[1:-1] = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    m[0] = d[0] * .6; m[-1] = 0; i = int(np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(h) - 1)); t = (q - x[i]) / h[i]
    return (1 + 2*t) * (1-t)**2 * y[i] + t*(1-t)**2 * h[i] * m[i] + t*t*(3-2*t) * y[i+1] + t*t*(t-1) * h[i] * m[i+1]
_x = [k[0] for k in KEYS]; _v = np.array([[*k[1], k[2], k[3], k[4], math.log(k[5]), k[6], k[7], k[8]] for k in KEYS]); _tx = [k[0] for k in TALL]; _tv = np.array([k[1:] for k in TALL], float)
STOPS = (0, 218, 391, 632, 899)
def pose(f, tall=0):
    w = np.linspace(-1, 1, 9); k = 1 - w * w * .98; k /= k.sum(); span = 13 * min(1., min(abs(f - s) for s in STOPS) / 13)
    v = sum(kk * pchip(_x, _v, float(np.clip(f + ww * span, 0, 899))) for kk, ww in zip(k, w)); t = pchip(_tx, _tv, float(f)) if tall else (v[5], 0., 0.)
    return v[:3], v[3], v[4], t[0], t[1], t[2], math.exp(v[6]), v[7], v[8], v[9]
GONE = (56, 38)      # the frame at which the opening fig leaves the picture: wide, tall. It must have opened by then. A tall phone shows only the middle 416 of the 720 pixels.
SPLIT = (.40, .26)      # how far it opens. From the tall picture's side a wider split lines up with the one at the back, and the hills show through the fig.
# The frames that Blender renders. A picture without rays of its own borrows them from its neighbours, which works only while nothing passes quickly by the lens:
# where leaves do (the way out from under the first tree, and everything from the slope on), every frame is rendered.
LIGHT = sorted({*range(0, 66), *range(66, 124, 2), *range(124, 155), *range(156, 230, 2), *range(230, 900)})
