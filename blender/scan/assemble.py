"""Grade the rendered frames, fill in the steps between them and encode them exactly as the site expects."""
import cv2, glob, json, os, re, subprocess as sp, sys, numpy as np
import tween
cv2.setNumThreads(3)
S = (__import__('os').environ['GROVE'] + '/scan/'); REPO = (__import__('os').environ['GROVE'] + '/../'); OUT = S + 'release/grove/'; os.makedirs(OUT, exist_ok=True); STOPS = [0, 218, 391, 632, 899]
j = open(REPO + 'public/grove/frames.js').read(); TIMES = json.loads(j[j.index('{'):j.rindex('}') + 1])['times']
KIND = {'w': (1280, 720, 1600, 900, ''), 'n': (576, 720, 720, 900, '-p')}
def graded(kind, f):
    p = S + f'film/{kind}/{f:03d}'; g = p + '_g.png'
    if not os.path.exists(g): sp.run([sys.executable, S + 'haze.py', p + '.png', p + '_h.png', open(p + '.txt').read()], check=True); sp.run([sys.executable, S + 'grade.py', p + '_h.png', g], check=True); os.remove(p + '_h.png')
    return cv2.imread(g)
class Film:
    def __init__(s, kind):
        s.kind = kind; s.w, s.h, s.W, s.H, _ = KIND[kind]; s.keys = sorted(int(os.path.basename(p)[:3]) for p in glob.glob(S + f'film/{kind}/*_d.png') if os.path.exists(p.replace('_d.', '_z.')) or 833 <= int(os.path.basename(p)[:3]) <= 865); s.cache = {}; s.flow = {}; s.lev = {}; s.dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); s.yy, s.xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
    def key(s, f):
        # A finished picture at the size the site plays. The five stops are the full-quality stills, so nothing changes when the walk starts or lands.
        if f not in s.cache:
            if len(s.cache) > 4: s.cache.pop(next(iter(s.cache)))
            still = S + f'fin/{s.kind}_{f}.final.png'
            if f in STOPS and os.path.exists(still): im = cv2.resize(cv2.imread(still), (s.W, s.H), interpolation=cv2.INTER_AREA)
            else: im = np.clip(cv2.resize(graded(s.kind, f).astype(np.float32), (s.W, s.H), interpolation=cv2.INTER_CUBIC), 0, 255).astype(np.uint8)
            s.cache[f] = im
        return s.cache[f]
    def dist(s, f):
        if f not in s.flow:
            if len(s.flow) > 4: s.flow.pop(next(iter(s.flow)))
            s.flow[f] = cv2.resize(tween.distance(S + f'film/{s.kind}/{f:03d}_z.png'), (s.W * 2, s.H * 2), interpolation=cv2.INTER_NEAREST)
        return s.flow[f]
    def bands(s, im):       # fine detail in three sizes, and how strong each is around every point
        out = []; g = im
        for sg in (.6, 1.1, 2.6): n = cv2.GaussianBlur(im, (0, 0), sg); q = g - n; g = n; e = cv2.resize(np.abs(q).mean(2), (s.W // 8, s.H // 8), interpolation=cv2.INTER_AREA); out.append((q, cv2.GaussianBlur(e, (0, 0), 4)))
        return g, out
    def level(s, f):
        if f not in s.lev:
            if len(s.lev) > 4: s.lev.pop(next(iter(s.lev)))
            s.lev[f] = [e for _, e in s.bands(s.key(f).astype(np.float32))[1]]
        return s.lev[f]
    def match(s, im, a, b, q):      # a calculated picture gets exactly the crispness of the real pictures on either side
        base, parts = s.bands(im.astype(np.float32)); out = base
        for (d, e), ea, eb in zip(parts, s.level(a), s.level(b)): gain = np.clip((ea * (1 - q) + eb * q + .08) / (e + .08), .45, 2.4); gain = cv2.resize(gain, (s.W, s.H), interpolation=cv2.INTER_LINEAR); gain = np.where(tween.between.sky > 0, np.minimum(gain, 1), gain); out = out + d * gain[..., None]      # bare sky never gets crisper
        im = im.astype(np.float32); k = np.ones((5, 5)); return np.clip(out, cv2.erode(im, k) - 7, cv2.dilate(im, k) + 7)      # crisper, but no halo round a lone leaf against the sky
    def at(s, f):
        # Crispness is added last, evenly, fading to none at the five full-quality stills
        if f in s.keys: im = s.key(int(f)); amt = 0. if f in STOPS else 1.
        else: a = max(k for k in s.keys if k < f); b = min(k for k in s.keys if k > f); q = (f - a) / (b - a); im = tween.between(f, a, b, s.key(a), s.key(b), s.dist(a), s.dist(b), int(s.kind == 'n')).astype(np.float32); amt = q if a in STOPS else 1 - q if b in STOPS else 1.; im = im + (cv2.resize(cv2.resize(im, (s.w, s.h), interpolation=cv2.INTER_AREA), (s.W, s.H), interpolation=cv2.INTER_CUBIC) - im) * amt * .6; im = s.match(s.match(im, a, b, q), a, b, q)      # the same pixel size as the real pictures, so no extra roughness
        im = im.astype(np.float32); return np.clip(im + (im - cv2.GaussianBlur(im, (0, 0), 1.2)) * .45 * amt, 0, 255).astype(np.uint8)

def index(name):
    data = open(OUT + name, 'rb').read(); pk = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_packets', '-show_entries', 'packet=pos,size,flags', '-of', 'json', OUT + name]))['packets']; o = data.index(b'avcC'); n = int.from_bytes(data[o - 4:o], 'big'); cfg = data[o + 4:o - 4 + n]; st = [int(p['pos']) for p in pk]
    for i, p in enumerate(pk): assert ('K' in p['flags']) == (i % 6 == 0) and (i == 0 or st[i] == st[i - 1] + int(pk[i - 1]['size']))
    return dict(codec='avc1.' + cfg[1:4].hex(), description=list(cfg), offsets=st + [st[-1] + int(pk[-1]['size'])])
def encode(kind, i, crf, src, out, extra=''):
    sp.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-an', '-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-crf', str(crf), '-g', '6', '-keyint_min', '6', '-sc_threshold', '0', '-bf', '0', *(['-x264-params', extra] if extra else []), '-movflags', '+faststart', out], check=True)
def leg(kind, i, crf):      # every frame once, kept without loss, so the files for the site can be made at any size later
    F = Film(kind); a, b = STOPS[i:i + 2]; suf = KIND[kind][4]; src = S + f'master/{i + 1}{suf}.mkv'
    p = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{F.W}x{F.H}', '-r', '30', '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p', '-qp', '0', '-threads', '1', src], stdin=sp.PIPE)
    for f in TIMES[TIMES.index(a):TIMES.index(b) + 1]:
        p.stdin.write(F.at(f).tobytes())
    p.stdin.close(); assert p.wait() == 0; encode(kind, i, crf, src, OUT + f'{i + 1}{suf}.mp4'); print(kind, i + 1, round(os.path.getsize(OUT + f'{i + 1}{suf}.mp4') / 1e6, 1), 'MB', flush=True)
if __name__ == '__main__':
    if sys.argv[1] == 'test':
        F = Film(sys.argv[2]); a, b = int(sys.argv[3]), int(sys.argv[4]); F.keys = [k for k in F.keys if len(sys.argv) < 6 or k % int(sys.argv[5]) == 0]; p = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{F.W}x{F.H}', '-r', '30', '-i', '-', '-c:v', 'libx264', '-crf', '23', '-g', '6', '-bf', '0', '-pix_fmt', 'yuv420p', S + 'test.mp4'], stdin=sp.PIPE)
        for f in range(a, b + 1):
            im = F.at(f); p.stdin.write(im.tobytes())
            if f in (a + 1, a + 2, b - 4, b - 2): cv2.imwrite(S + f'tst_{f}.jpg', im)
        p.stdin.close(); p.wait(); print('test', round(os.path.getsize(S + 'test.mp4') / 1e6, 2), 'MB for', b - a + 1)
    elif sys.argv[1] == 'index':
        d = {os.path.basename(p): index(os.path.basename(p)) for p in sorted(glob.glob(OUT + '*.mp4'))}; d['times'] = TIMES; open(OUT + 'frames.js', 'w').write('window.groveFrames=' + json.dumps(d, separators=(',', ':')) + ';\n')
        for k, (_, _, W, H, suf) in KIND.items():
            for n, f in enumerate(STOPS): cv2.imwrite(OUT + f'{n + 1}{suf}.webp', cv2.resize(cv2.imread(S + f'fin/{k}_{f}.final.png'), (W, H), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_WEBP_QUALITY, 86])
        print('total', round(sum(os.path.getsize(p) for p in glob.glob(OUT + '*.mp4')) / 1e6, 1), 'MB')
    elif sys.argv[1] == 'leg': cv2.setNumThreads(1); leg(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
