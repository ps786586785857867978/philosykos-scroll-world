"""Finished pictures from real rays only: no denoiser, no invented in-betweens."""
import os, ctypes, math, numpy as np, cv2
S = (__import__('os').environ['GROVE'] + '/scan/'); import sys; sys.path.insert(0, S)
from walk import pose
L = ctypes.CDLL(S + 'lab/lut.so'); G = ctypes.CDLL(S + 'lab/gather5.so'); LENS = ctypes.CDLL(S + 'lab/dof.so'); fp = ctypes.POINTER(ctypes.c_float)
class Cam(ctypes.Structure): _fields_ = [('eye', ctypes.c_float * 3), ('R', ctypes.c_float * 3), ('U', ctypes.c_float * 3), ('F', ctypes.c_float * 3), ('f', ctypes.c_float), ('cx', ctypes.c_float), ('cy', ctypes.c_float)]
CUBE = np.ascontiguousarray(np.load(S + 'lab/lut.npy').astype(np.float32)); p = lambda a: a.ctypes.data_as(fp)
class Ball(ctypes.Structure): _fields_ = [('c', ctypes.c_float * 3), ('r', ctypes.c_float), ('win', ctypes.c_float), ('move', ctypes.c_int), ('M', ctypes.c_float * 12)]
G.gather.argtypes = [ctypes.c_int, ctypes.POINTER(fp), ctypes.POINTER(fp), ctypes.POINTER(Cam), fp, fp, fp, ctypes.POINTER(Ball), ctypes.c_int, ctypes.c_float, ctypes.POINTER(Cam), ctypes.c_int, ctypes.c_int, ctypes.c_float, fp, fp]; LENS.lens.argtypes = [fp, fp, fp, ctypes.c_int, ctypes.c_int, ctypes.c_int, fp]; L.lut3.argtypes = [ctypes.c_long, fp, ctypes.c_float, fp, ctypes.c_int, ctypes.c_float, ctypes.c_float, fp]
def cam(f, tall, w, h):
    eye, yaw, pitch, lens, sx, sy, *_ = pose(f, tall); y, q = math.radians(yaw), math.radians(pitch); F = np.array([math.sin(y) * math.cos(q), math.cos(y) * math.cos(q), math.sin(q)]); R = np.array([math.cos(y), -math.sin(y), 0.]); U = np.cross(R, F); c = Cam()
    for n, v in (('eye', eye), ('R', R), ('U', U), ('F', F)): getattr(c, n)[:] = [float(x) for x in v]
    c.f, c.cx, c.cy = lens / 36 * w, w / 2 - sx * w, h / 2 + sy * w; return c
RING = np.array([[1, 1, 1], [1, 0, 1], [1, 1, 1]], np.uint8)
def calm(c):      # a single ray far brighter than every ray beside it is a stray glint, not something in the grove: bring it down to its brightest neighbour
    if not CALM: return c
    l = c.max(2); lim = cv2.dilate(l, RING) * 1.1 + .004; return np.ascontiguousarray((c * np.minimum(1, lim / np.maximum(l, 1e-6))[..., None]).astype(np.float32))
CALM = True
from walk import STONE, BASE, TOP, GONE, SPLIT
from moving import coconut      # where the coconut is, and how it is turned, at any frame
def ball(c, r, win, M=None): b = Ball(); b.c[:] = [float(q) for q in c]; b.r, b.win, b.move = r, win, int(M is not None); b.M[:] = [float(q) for q in (M[:3].ravel() if M is not None else np.eye(4)[:3].ravel())]; return b
_g = np.array([pose(q)[0] for q in range(0, 61)]); _g = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_g, axis=0), axis=1))]      # the fig's own clock, the same as in props.py
def fig_age(f, tall): sm = lambda x: (lambda x: x * x * (3 - 2 * x))(min(1., max(0., x))); g = float(np.interp(f, range(0, 61), _g / _g[GONE[tall]])); return sm((g - .06) / .62), SPLIT[tall] * sm((g - .48) / .50)
def like(k, f, tall): a, b = fig_age(k, tall), fig_age(f, tall); return abs(a[0] - b[0]) < .025 and abs(a[1] - b[1]) < .002
def places(k, f, tall):      # what changes by itself, as seen in frame k, for a picture at moment f
    if f < 70: return [ball((1.423, -12.859, 1.222), .085, 99. if abs(k - f) <= 1.01 or like(k, f, tall) else -1.)]      # the fig: only moments when it looked the same
    if f < 690: return []
    out = []
    if k >= 797 or f >= 797: Mk, Mf = coconut(k), coconut(f); out.append(ball(Mk[:3, 3], .070, 2.6 if min(k, f) >= 862 else .5, Mf @ np.linalg.inv(Mk)))      # while it rolls, only its own moment counts: the ball also holds the stone under it, which must not turn with it
    if 785 < f < 875: out.append(ball((STONE[0], STONE[1], BASE + TOP), .80, 2.6))      # its long shadow crosses the stone
    else: out.append(ball((STONE[0], STONE[1], BASE + TOP + .045), .095, 5.1))      # glass shows something else from every side
    while len(out) < 2: out.append(ball((0, 0, -999), .001, 99.))
    return out
class Rays:
    def __init__(s, folder, tall, w, h, hold=16): s.d, s.tall, s.w, s.h, s.hold, s.c = folder, tall, w, h, hold, {}; s.keys = sorted(int(n[:3]) for n in os.listdir(folder) if n.endswith('.npz') and n[:3].isdigit())
    def get(s, k):
        if k not in s.c:
            while len(s.c) >= s.hold: s.c.pop(next(iter(s.c)))
            z = np.load(f'{s.d}/{k:03d}.npz'); s.c[k] = (calm(np.ascontiguousarray(z['c'].astype(np.float32))), np.ascontiguousarray(z['z'].astype(np.float32)), z['j'].astype(np.float32), np.ascontiguousarray(z['a'].astype(np.float32) / 255) if 'a' in z.files else None)
        return s.c[k]
    def light(s, f, W, clampv=6., full=False):
        ks = [k for k in s.keys if abs(k - f) < W]; D = [s.get(k) for k in ks]; n = len(ks); H2, W2 = s.h * 2, s.w * 2
        wt = np.array([.5 + .5 * math.cos(math.pi * (k - f) / W) for k in ks], np.float32); jit = np.array([[d[2][0] / 2, d[2][1] / 2] for d in D], np.float32); cams = (Cam * n)(*[cam(k, s.tall, s.w, s.h) for k in ks]); t = cam(f, s.tall, s.w, s.h)
        out = np.zeros((H2, W2, 3), np.float32); dep = np.zeros((H2, W2), np.float32); dt = np.array([k - f for k in ks], np.float32); bl = [places(k, f, s.tall) for k in ks]; nb = max(len(b) for b in bl); arr = (Ball * max(1, n * nb))()
        for a_, b_ in enumerate(bl):
            for c_, q_ in enumerate(b_): arr[a_ * nb + c_] = q_
        G.gather(n, (fp * n)(*[p(d[0]) for d in D]), (fp * n)(*[p(d[1]) for d in D]), cams, p(jit), p(wt), p(dt), arr, nb, 4.1, ctypes.byref(t), W2, H2, clampv, p(out), p(dep))
        gap = out[..., 0] < 0
        for _ in range(12):
            if not gap.any(): break
            ok = (~gap).astype(np.float32); k3 = np.ones((3, 3), np.float32); m = cv2.filter2D(ok, -1, k3); fill = cv2.filter2D(np.where(gap[..., None], 0, out).astype(np.float32), -1, k3) / np.maximum(m, 1)[..., None]; zf = cv2.filter2D(np.where(gap, 0, dep).astype(np.float32), -1, k3) / np.maximum(m, 1); new = gap & (m > 0); out = np.where(new[..., None], fill, out).astype(np.float32); dep = np.where(new, zf, dep).astype(np.float32); gap &= ~new
        x = ((np.arange(W2) + .5) / 2 - t.cx) / t.f; y = (t.cy - (np.arange(H2) + .5) / 2) / t.f; far = dep > 5e4; dist = np.where(far, 0, dep) * np.sqrt(1 + x[None] ** 2 + y[:, None] ** 2); T = np.where(far, 0, 1 - np.exp(-dist / 260)); half = lambda a: cv2.resize(a.astype(np.float32), (s.w, s.h), interpolation=cv2.INTER_AREA)
        if not full: return half(out), half(T), half(far.astype(np.float32)), n
        alb = None
        if all(d[3] is not None for d in D):      # the plain colour of every surface, free of noise, so skin and leaf veins survive the cleaning
            alb = np.zeros((H2, W2, 3), np.float32); d2 = np.zeros((H2, W2), np.float32); G.gather(n, (fp * n)(*[p(d[3]) for d in D]), (fp * n)(*[p(d[1]) for d in D]), cams, p(jit), p(wt), p(dt), arr, nb, 4.1, ctypes.byref(t), W2, H2, 9., p(alb), p(d2)); alb = np.maximum(alb, 0)
        return out, dist.astype(np.float32), far, half(T), half(far.astype(np.float32)), alb, half
def finish(lin, T, sky, f, tall):
    *_, ev, hz = pose(f, tall); out = np.empty_like(lin); lin = np.ascontiguousarray(lin); L.lut3(lin.size // 3, p(lin), float(ev), p(CUBE), 65, -12., 8., p(out)); im = out[..., ::-1]; h, w = im.shape[:2]
    # haze.py
    x = np.linspace(0, 1, w)[None, :, None]; c = np.array([.34, .60, .92]) * .62 * (1 - x) ** 1.2 + np.array([.56, .50, .46]) * .46 * (1 - (1 - x) ** 1.2); g = T / np.maximum(1 - sky, 1e-3); a = ((1 - (1 - g) ** (.95 * hz)) * .70 * (1 - sky) + (1 - .45 ** (.95 * hz)) * .70 * .30 * sky)[..., None]; im = (im ** 2.2 * (1 - a) + c * a) ** (1 / 2.2)
    # grade.py
    im = im.clip(0, 1).astype(np.float32) ** 2.2; hot = np.maximum(im - .55, 0); g = cv2.GaussianBlur(hot, (0, 0), w * .012) * .4 + cv2.GaussianBlur(hot, (0, 0), w * .05) * .42; im = im + g * np.array([.55, .80, 1.]); l = np.clip(im.mean(2, keepdims=True) / .5, 0, 1); im = np.clip(im * (np.array([.80, .97, 1.09]) * l + np.array([.93, .99, 1.03]) * (1 - l)), 0, None)
    im = np.where(im > .78, .78 + .22 * (1 - np.exp(-(im - .78) / .22)), im) ** (1 / 2.2); m = im.mean(2, keepdims=True); sat = im.max(2, keepdims=True) - im.min(2, keepdims=True); im = m + (im - m) * (1 + .26 * (1 - sat)); im = im + .13 * (im - .5) * (1 - np.abs(2 * im - 1)) * 1.6
    yy, xx = np.mgrid[0:h, 0:w]; im = im * (1 - .16 * np.clip(np.hypot((xx / w - .5) * 1.1, yy / h - .5) - .35, 0, 1)[..., None] * 2); return (im.clip(0, 1) * 255).astype(np.float32)
