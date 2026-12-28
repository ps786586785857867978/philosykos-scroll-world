"""A fig leaf with real venation.

Outline and first-order veins were traced from Martin Kalfatovic's photograph
(iNaturalist 214942300, CC BY). Second-order veins grow from those by rule and are
stored as distance fields, so the shader stays sharp however close the camera gets.
Leaf units are photo pixels; UNIT converts to centimetres.
"""
import math
import os
import cv2
import numpy as np

UNIT = 15.5 / 1300
ROOT = np.array([398., 1086.])
OUTLINE = [(272,28),(310,25),(345,45),(375,58),(395,80),(410,105),(430,135),(455,170),(470,200),(490,215),(520,220),(550,220),(565,240),(572,275),(580,300),(577,350),(572,390),(555,430),(530,465),(500,490),(480,510),(470,550),(455,590),(450,640),(452,690),(460,735),(475,758),(495,755),(510,735),(520,710),(510,680),(505,630),(512,585),(530,560),(550,520),(570,500),(590,465),(612,440),(640,425),(670,392),(700,385),(727,373),(740,410),(755,460),(770,500),(778,540),(782,580),(792,625),(790,680),(775,710),(750,725),(720,750),(690,775),(650,790),(625,800),(612,825),(620,850),(645,862),(680,855),(695,835),(715,810),(745,793),(780,785),(820,793),(838,830),(850,880),(860,930),(845,975),(815,1000),(795,1040),(770,1055),(700,1060),(655,1056),(690,1067),(710,1090),(690,1120),(665,1150),(630,1165),(600,1190),(560,1200),(530,1180),(490,1150),(470,1120),(455,1098),(430,1090),(410,1092),(398,1096),(384,1100),(377,1150),(378,1220),(365,1300),(340,1340),(315,1325),(305,1280),(298,1235),(280,1230),(240,1255),(205,1280),(190,1270),(160,1240),(130,1235),(110,1200),(80,1160),(45,1110),(30,1080),(60,1040),(90,1000),(130,988),(165,995),(205,1007),(228,995),(230,960),(215,925),(200,928),(185,950),(150,960),(130,940),(125,890),(130,840),(115,780),(95,740),(85,690),(68,640),(55,580),(90,555),(130,545),(165,560),(195,570),(215,600),(235,660),(255,720),(270,770),(285,790),(300,790),(300,740),(295,690),(280,640),(290,600),(280,550),(265,490),(240,440),(225,405),(212,350),(205,300),(198,250),(205,185),(240,180),(250,130),(275,98),(284,86)]
RIBS = [
    [(398,1086),(390,950),(378,820),(362,680),(352,560),(345,440),(340,330),(335,200),(325,110),(312,60),(300,30)],
    [(395,1070),(345,985),(290,910),(250,850),(210,770),(150,690),(105,620),(60,582)],
    [(402,1070),(450,980),(510,880),(560,780),(600,680),(640,590),(680,500),(712,425),(726,380)],
    [(405,1080),(470,1045),(540,1025),(610,1000),(700,945),(770,895),(836,850)],
    [(390,1084),(330,1085),(270,1105),(200,1108),(130,1100),(36,1080)],
    [(406,1084),(470,1078),(530,1095),(600,1110),(660,1108),(704,1090)],
    [(394,1090),(372,1130),(352,1200),(337,1335)]]


def spline(pts, step=3., closed=False):
    p = np.array(pts, float)
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        n = max(2, int(np.linalg.norm(p[i + 1] - p[i]) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + ([] if closed else [p[-2][None]]))


def margin():
    e = spline(OUTLINE, 4., True)
    d = np.gradient(e, axis=0)
    n = np.stack([d[:, 1], -d[:, 0]], -1)
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    s = np.cumsum(np.linalg.norm(d, axis=1))
    # Rounded teeth, uneven like the real margin
    tooth = np.abs(np.sin(s / 13.5 + 1.2 * np.sin(s / 71))) ** .7 * (2.6 + 1.6 * np.sin(s / 97))
    return e + n * tooth[:, None]


def secondaries(mask):
    rng = np.random.default_rng(5)
    dist = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    ribs = [spline(r, 2.) for r in RIBS]
    occupied = np.zeros(mask.shape, np.uint8)
    for r in ribs:
        cv2.polylines(occupied, [np.round(r).astype(np.int32)], False, 255, 2)
    veins = []
    for ri, r in enumerate(ribs):
        s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(r, axis=0), axis=1))])
        pos, side = 58. if ri == 0 else 45., 1
        while pos < s[-1] - 25:
            i = int(np.searchsorted(s, pos))
            d = r[min(i + 6, len(r) - 1)] - r[max(i - 6, 0)]
            d /= np.linalg.norm(d)
            a = side * math.radians(rng.uniform(47, 58))
            c, sn = math.cos(a), math.sin(a)
            v = np.array([d[0] * c - d[1] * sn, d[0] * sn + d[1] * c])
            p = r[i].copy()
            path = [p.copy()]
            for k in range(400):
                # Curve gently back towards the tip of the lobe
                v = v + d * .0075
                v /= np.linalg.norm(v)
                p = p + v * 2
                x, y = int(p[0]), int(p[1])
                if not (0 <= x < mask.shape[1] and 0 <= y < mask.shape[0]) or dist[y, x] < 4:
                    break
                if k > 9 and occupied[y, x]:
                    break
                path.append(p.copy())
            if len(path) > 16:
                veins.append(np.array(path))
                cv2.polylines(occupied, [np.round(path).astype(np.int32)], False, 255, 2)
            pos += rng.uniform(22, 36) if side < 0 else rng.uniform(20, 32)
            side = -side
    return ribs, veins


def fields(path, scale=3):
    """Colour-coded map: R distance to ribs, G distance to secondaries (both over the local
    vein width), B distance to the margin. All in leaf units."""
    if os.path.exists(path):
        return
    w, h = 900, 1380
    mask = np.zeros((h, w), np.uint8)
    cv2.fillPoly(mask, [np.round(margin()).astype(np.int32)], 255)
    ribs, veins = secondaries(mask)

    def dist(lines, wide, thin, reach=None):
        im = np.full((h * scale, w * scale), 255, np.uint8)
        width = np.zeros(im.shape, np.float32)
        for l in lines:
            s = np.linspace(0, 1, len(l))
            size = 1 if reach is None else min(1, len(l) / reach)
            for i in range(len(l) - 1):
                a, b = (tuple(int(v) for v in np.round(q * scale)) for q in l[i:i + 2])
                cv2.line(im, a, b, 0, 1)
                cv2.line(width, a, b, float(size * (wide + (thin - wide) * s[i] ** .75)), 1)
        d, lab = cv2.distanceTransformWithLabels(im, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        zero = im == 0
        table = np.zeros(lab.max() + 1, np.float32)
        table[lab[zero]] = np.maximum(width[zero], thin * .5)
        out = d / scale / table[lab]
        return cv2.GaussianBlur(np.minimum(out, 40).astype(np.float32), (0, 0), 1.0)
    big = np.zeros((h * scale, w * scale), np.uint8)
    cv2.fillPoly(big, [np.round(margin() * scale).astype(np.int32)], 255)
    edge = cv2.distanceTransform(big, cv2.DIST_L2, 5) / scale
    ink = np.dstack([edge, dist(veins, 2.0, .5, 60), dist(ribs, 5.2, .9)]).astype(np.float32)
    cv2.imwrite(path, ink)                                   # OpenCV writes BGR


def sheet(step=9., rim=4.):
    """Flat triangulated leaf. Returns points in leaf units and triangles."""
    from mathutils.geometry import delaunay_2d_cdt
    from mathutils import Vector
    m = margin()
    keep = [0]
    for i in range(1, len(m)):
        if np.linalg.norm(m[i] - m[keep[-1]]) > rim:
            keep.append(i)
    m = m[keep]
    mask = np.zeros((1400, 900), np.uint8)
    cv2.fillPoly(mask, [np.round(m).astype(np.int32)], 255)
    d = cv2.distanceTransform(mask, cv2.DIST_L2, 5)
    rng = np.random.default_rng(1)
    pts = []
    row = 0
    for y in np.arange(10, 1390, step * .866):
        for x in np.arange(8 + (row % 2) * step / 2, 890, step):
            if d[int(y), int(x)] > step * .55:
                pts.append((x + rng.uniform(-.8, .8), y + rng.uniform(-.8, .8)))
        row += 1
    allp = np.vstack([m, np.array(pts)])
    n = len(m)
    out = delaunay_2d_cdt([Vector(p) for p in allp], [], [list(range(n))], 1, 1e-4)
    v = np.array([[p.x, p.y] for p in out[0]])
    f = np.array([t for t in out[2] if len(t) == 3])
    return v, f


def shape(p, seed=0, fold=.35, droop=.5, wave=1., cup=0.):
    """Bend the flat sheet. Leaf stalk joint at the origin, tip along +Y, face +Z. Centimetres."""
    rng = np.random.default_rng(seed)
    x = (p[:, 0] - ROOT[0]) * UNIT
    y = -(p[:, 1] - ROOT[1]) * UNIT
    r = np.hypot(x, y)
    a = np.arctan2(x, y + 1e-9)
    z = fold * np.abs(x) * (1 - np.exp(-np.abs(x) / 1.4)) * .55
    for n in range(4):
        k, ph = rng.uniform(.25, .75), rng.uniform(0, 6.28)
        th = rng.uniform(0, 6.28)
        z = z + wave * .20 / (1 + n * .4) * np.sin((x * math.cos(th) + y * math.sin(th)) * k * (1 + n * .5) + ph) * np.minimum(1, r / 4)
    z = z + wave * .16 * np.sin(a * 7 + rng.uniform(0, 6)) * (r / 9) ** 2
    z = z - droop * (r / 11) ** 2 * 3.2 + cup * (x / 6) ** 2
    # Bend rather than shear: pull the tip in as it droops
    s = 1 - .10 * droop * (r / 12) ** 2
    return np.stack([x * s, y * s, z], -1)
