"""The finished walk:  film2.py w|n leg(0-3) [seconds]   makes every picture, steadies the ground, keeps a lossless copy. Safe to stop and start again."""
import sys, os, json, time, subprocess as sp; sys.path.insert(0, (__import__('os').environ['GROVE'] + '/scan/lab')); import light; from light import *; from clean import clean; import steady as ST
light.CALM = False; STOPS = [0, 218, 391, 632, 899]; REPO = (__import__('os').environ['GROVE'] + '/../'); j = open(REPO + 'public/grove/frames.js').read(); TIMES = json.loads(j[j.index('{'):j.rindex('}') + 1])['times']; WIN = 14.; SPAN = 4.
class Walk:
    def __init__(s, kind): s.kind, s.tall = kind, int(kind == 'n'); s.w, s.h = (720, 900) if s.tall else (1600, 900); s.R = Rays(S + f'raw/{kind}', s.tall, s.w, s.h, 15 if s.tall else 14); s.d = S + f'pic/{kind}/'; os.makedirs(s.d, exist_ok=True); s.c = {}
    def name(s, f): return s.d + f'{f:08.3f}.npz'
    def make(s, f):
        f = float(f); out, dist, far, T, sky, alb, half = s.R.light(f, WIN, full=True); c2 = clean(out, alb); *_, lens, sx, sy, fo, ap, ev, hz = pose(f, s.tall); K = ap * lens / 36 * s.w / (fo * 100); radius = lambda d: np.minimum(K * np.abs(d - fo) / np.maximum(d, .05), 9).astype(np.float32)
        if K * .9 < .8: lin = half(c2)
        else:       # the lens: near things and far things are blurred apart, so an outline in focus stays clean
            d2 = np.where(far, 1e5, dist).astype(np.float32); cut = fo * 1.55; near = (d2 < cut); ln = np.log(np.maximum(d2, .05)); lay = []
            for m in (near, ~near):
                a = half(m.astype(np.float32)); k = np.maximum(a, 1e-4); col = half(c2 * m[..., None]) / k[..., None]; dep = np.exp(half(ln * m) / k); e = a > .02
                if m is not near or True:       # carry colour and distance on underneath whatever hides them
                    w0 = np.where(e, 1, 0).astype(np.float32); fc = 0; fd = 0; tw = 0
                    for sg, q in ((1.5, 1.), (5, .01), (20, .0001), (80, 1e-6)): b = cv2.GaussianBlur(w0, (0, 0), sg) * q; tw = tw + b; fc = fc + cv2.GaussianBlur((col * w0[..., None]).astype(np.float32), (0, 0), sg) * q; fd = fd + cv2.GaussianBlur((np.log(np.maximum(dep, .05)) * w0).astype(np.float32), (0, 0), sg) * q
                    tw = np.maximum(tw, 1e-12); col = np.where(e[..., None], col, fc / tw[..., None]); dep = np.where(e, dep, np.exp(fd / tw))
                lay.append((np.ascontiguousarray(col.astype(np.float32)), np.ascontiguousarray(dep.astype(np.float32)), a))
            res = []
            for n_, (col, dep, a) in enumerate(lay):
                r = np.ascontiguousarray(radius(dep)); o = np.empty_like(col); q = np.ascontiguousarray(np.stack([a, a, a], -1).astype(np.float32)); R_ = int(np.ceil(np.percentile(r, 99.9))) + 1; LENS.lens(p(col), p(dep), p(r), s.w, s.h, R_, p(o)); al = a
                if n_ == 0: flat = np.ones_like(dep); o2 = np.empty_like(col); LENS.lens(p(q), p(np.ascontiguousarray(flat)), p(r), s.w, s.h, R_, p(o2)); al = o2[..., 0]
                res.append((o, al))
            al = res[0][1][..., None]; lin = res[0][0] * al + res[1][0] * (1 - al)
        im = finish(lin, T, sky, f, s.tall); return im, T, sky
    def pic(s, f):
        f = round(float(f), 3)
        if f not in s.c:
            while len(s.c) > 11: s.c.pop(next(iter(s.c)))
            n = s.name(f)
            if os.path.exists(n): z = np.load(n); s.c[f] = (z['im'].astype(np.float32), z['T'].astype(np.float32), z['sky'].astype(np.float32) / 255)
            else:
                im, T, sky = s.make(f); q = n[:-4] + '.part.npz'; np.savez(q, im=im.astype(np.float16), T=T.astype(np.float32), sky=(sky * 255 + .5).astype(np.uint8)); os.replace(q, n); s.c[f] = (im.astype(np.float32), T, sky)
        return s.c[f]
    def final(s, f): return ST.steady(f, s.pic, SPAN, tall=s.tall, w=s.w, h=s.h)
    def leg(s, i, limit):
        t0 = time.time(); a, b = STOPS[i:i + 2]; ts = TIMES[TIMES.index(a):TIMES.index(b) + 1]; need = sorted({*range(max(0, a - 4), min(899, b + 4) + 1), *[round(float(t), 3) for t in ts]})
        for f in need:
            if os.path.exists(s.name(float(f))): continue
            while not s.ready(f):
                if time.time() - t0 > limit: print('PAUSED at', f, flush=True); return False
                time.sleep(10)
            s.c.pop(round(float(f), 3), None); s.pic(f)
            if time.time() - t0 > limit: print('PAUSED at', f, flush=True); return False
        os.makedirs(S + 'master2', exist_ok=True); out = S + f'master2/{i + 1}{"-p" if s.tall else ""}.mkv'
        q = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{s.w}x{s.h}', '-r', '30', '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-qp', '0', out + '.part.mkv'], stdin=sp.PIPE)
        for t in ts: q.stdin.write(s.final(round(float(t), 3)).clip(0, 255).astype(np.uint8).tobytes())
        q.stdin.close(); assert q.wait() == 0; os.replace(out + '.part.mkv', out); print('LEG', s.kind, i + 1, len(ts), round(time.time() - t0), 's', flush=True); return True
    def ready(s, f):      # every real frame this picture draws on has been rendered
        lo, hi = max(0, f - WIN), min(899, f + WIN); return all(os.path.exists(S + f'raw/{s.kind}/{k:03d}.npz') for k in FRAMES if lo <= k <= hi) and (s.R.__setattr__('keys', sorted(int(n[:3]) for n in os.listdir(s.R.d) if n.endswith('.npz') and n[:3].isdigit())) or True)
FRAMES = sorted({*range(0, 66), *range(66, 586, 2), 391, *range(586, 642), *range(642, 790, 2), *range(790, 900)})
if __name__ == '__main__': Walk(sys.argv[1]).leg(int(sys.argv[2]), float(sys.argv[3]) if len(sys.argv) > 3 else 1e9)
