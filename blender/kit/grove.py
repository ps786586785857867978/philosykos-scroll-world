"""The macro walk: one continuous take through five close-ups of a fig tree.

Frames match the website's five stops: 1 fruit, 219 leaf, 392 open fig, 633 bark, 900 bottle.
"""
import math, os, sys
import numpy as np
import bpy
import kit, fig, leaf, materials as M
from kit import U

A = (__import__('os').environ['GROVE'] + '/assets/')
SUN_AZ = math.radians(90 + 24)
SUN = np.array([math.cos(SUN_AZ), math.sin(SUN_AZ), .40])
OPEN_AT = np.array([1.2, 27.0, -1.0])          # stem of the fig that opens
LIMB_Y = 47.


def rot(axis, a):
    c, s = math.cos(a), math.sin(a)
    x, y, z = np.array(axis, float) / np.linalg.norm(axis)
    return np.array([[c + x*x*(1-c), x*y*(1-c)-z*s, x*z*(1-c)+y*s], [y*x*(1-c)+z*s, c+y*y*(1-c), y*z*(1-c)-x*s], [z*x*(1-c)-y*s, z*y*(1-c)+x*s, c+z*z*(1-c)]])


def basis(tip, face):
    """Columns x, y, z for a leaf whose midrib runs to `tip` and whose upper face looks at `face`."""
    y = np.array(tip, float); y /= np.linalg.norm(y)
    z = np.array(face, float); z -= y * (z @ y); z /= np.linalg.norm(z)
    return np.stack([np.cross(y, z), y, z], 1)


def tube(name, pts, radii, mat, sides=28, knots=0., seed=0, repeat=6.):
    """A twig through pts with leaf scars and a wandering surface."""
    p = leaf_spline(pts)
    n = len(p)
    r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(radii)), radii)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))])
    for k in np.arange(1.7, s[-1], 2.9) if knots else []:
        r = r * (1 + knots * np.exp(-((s - k) / .16) ** 2) + knots * .45 * np.exp(-((s - k - .34) / .1) ** 2))
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    up = np.array([.13, .2, 1.]); u = np.cross(up, d); u /= np.linalg.norm(u, axis=1, keepdims=True); w = np.cross(d, u)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ring = u[:, None] * np.cos(a)[None, :, None] + w[:, None] * np.sin(a)[None, :, None]
    q = p[:, None] + ring * r[:, None, None]
    bump = fig.fbm(q * 1.6 / max(.4, r.mean()), 9 + seed, 4)
    q = p[:, None] + ring * (r[:, None] * (1 + .07 * bump))[..., None]
    uv = np.stack([np.broadcast_to(a / (2 * math.pi), (n, sides + 1)) * max(1, round(2 * math.pi * r.mean() / repeat * 2) / 2), np.broadcast_to(s[:, None] / repeat, (n, sides + 1))], -1)
    return kit.mesh(name, q.reshape(-1, 3), fig.grid_faces(n, sides + 1), mat, attrs={'rest': q.reshape(-1, 3)}, uv=uv.reshape(-1, 2))


def leaf_spline(pts, step=.12):
    p = np.array(pts, float)
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = []
    for i in range(1, len(p) - 2):
        n = max(2, int(np.linalg.norm(p[i + 1] - p[i]) / step)); t = np.linspace(0, 1, n, endpoint=False)[:, None]
        a, b, c, d = p[i - 1:i + 3]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t ** 2 + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [p[-2][None]])


class Fig:
    """A fig that can be opened at any frame."""
    def __init__(self, name, at, turn=0., tilt=(0, 0), size=1., mats=None, dew=0, seed=3, flowers=True, opens=True):
        self.at, self.size = np.array(at, float), size
        self.R = rot((1, 0, 0), tilt[0]) @ rot((0, 1, 0), tilt[1]) @ rot((0, 0, 1), turn)
        self.parts = []
        v, f, k, a = fig.build_skin(); self.add(name + ' skin', v, f, k, mats['skin'], {'rest': v + seed, 'pt': a})
        if opens:
            v, f, k, a = fig.build_flesh(); self.add(name + ' flesh', v, f, k, mats['flesh'], {'rest': v + seed, 'pt': a})
        if flowers and opens:
            v, f, k, a = fig.build_blossoms(flowers if flowers > 1 else 1100, seed=seed); self.add(name + ' blossoms', v, f, k, mats['blossoms'], {'bl': a})
        if dew:
            v, f, k = fig.build_dew(dew, seed + 8); self.add(name + ' dew', v, f, k, mats['water'], None)
        self.now = None

    def add(self, name, v, f, k, mat, attrs):
        ob = kit.mesh(name, v, f, mat, attrs=attrs)
        if 'blossoms' in name:
            sub = ob.modifiers.new('Round', 'SUBSURF'); sub.levels, sub.render_levels = 0, 1
        self.parts.append((ob, v, k))

    def open(self, amount, curls=None):
        if self.now is not None and abs(amount - self.now) < 1e-5:
            return
        self.now = amount
        for ob, v, k in self.parts:
            kit.move(ob, (fig.unfold(v, k, amount, curls) * self.size) @ self.R.T + self.at)

    def world(self, p):
        return (np.asarray(p) * self.size) @ self.R.T + self.at


def stand_in_bottle(path):
    """Only for previews: same size and proportions as the owner's bottle, which the scene links instead."""
    import subprocess
    def lathe(rx, ry, zs, prof, name, mat, sides=96, power=2.5):
        a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
        c, s = np.cos(a), np.sin(a)
        c, s = np.sign(c) * np.abs(c) ** (2 / power), np.sign(s) * np.abs(s) ** (2 / power)
        v = np.stack([np.outer(prof, c * rx), np.outer(np.minimum(1, prof * 1.15), s * ry), np.repeat(np.array(zs)[:, None], sides, 1)], -1).reshape(-1, 3)
        f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(len(zs) - 1) for j in range(sides)]
        return v, np.array(f)
    glass, g = kit.material('Glass'); gl = g.n('BsdfGlass', (1, 1, 1, 1), 0., 1.51); tr = g.n('BsdfTransparent', (.955, .965, .95, 1)); lp = g.n('LightPath')
    g.out(g.n('MixShader', g.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']), gl, tr))
    juice, g = kit.material('Perfume'); gl = g.n('BsdfGlass', (.97, .93, .70, 1), 0., 1.36); tr = g.n('BsdfTransparent', (.95, .90, .62, 1)); lp = g.n('LightPath')
    g.out(g.n('MixShader', g.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray']), gl, tr))
    black, g = kit.material('Black lacquer'); g.out(g.n('BsdfPrincipled', (.003, .003, .003, 1), Roughness=.18))
    label, g = kit.material('Bottle label'); t = g.n('TexImage', g.n('UVMap', _uv_map='uv').outputs[0]); t.image = bpy.data.images.load(path)
    g.out(g.n('MixShader', t.outputs[1], g.n('BsdfTransparent'), g.n('BsdfPrincipled', t.outputs[0], Roughness=.55)))
    z = np.linspace(0, 1, 60)
    prof = lambda z: (1 - np.abs(z * 1.72 - .86) ** 2.9 * .62) * fig.smooth(z / .012 + .3)
    obs = []
    def outer(k, z0, z1, n): return lathe(3.74 * k, 1.48 * k, z0 + (z1 - z0) * z, np.where(z > .985, .32, prof(z)), n, None)
    v, f = outer(1, 0, 8.6, 'o'); obs.append(kit.mesh('glass outside', v, f, glass))
    v, f = outer(.90, .75, 8.1, 'i'); v[:, 1] *= .72; obs.append(kit.mesh('glass inside', v, f[:, ::-1], glass))
    v, f = outer(.905, .74, 7.3, 'p'); v[:, 1] *= .725; obs.append(kit.mesh('perfume', v, f, juice))
    def cyl(r, z0, z1, name, mat, ry=None):
        zz = np.array([z0, z0, z0 + .06, z1 - .06, z1, z1]); pr = np.array([0, .96, 1, 1, .96, 0])
        v, f = lathe(r, ry or r, zz, pr, name, mat, 72, 2.); return kit.mesh(name, v, f, mat)
    obs += [cyl(1.43, 8.45, 9.0, 'collar', black, 1.12), cyl(.95, 8.9, 9.5, 'neck', black), cyl(1.235, 9.4, 12.6, 'cap', black)]
    x, y = np.meshgrid(np.linspace(-1, 1, 30), np.linspace(-1, 1, 36)); n = x.size
    v = np.stack([x.ravel() * 2.41, -1.50 - 0 * x.ravel(), 4.35 + y.ravel() * 3.01], -1)
    obs.append(kit.mesh('label', v, fig.grid_faces(36, 30), label, uv=np.stack([x.ravel() * .5 + .5, y.ravel() * .5 + .5], -1)))
    return obs


def build(quality='draft', bottle='stand-in'):
    sc = kit.reset()
    sc.name = 'Philosykos macro walk'
    S = {'scene': sc}
    m = S['mats'] = dict(skin=M.skin(), flesh=M.flesh(), blossoms=M.blossoms(), water=M.water(), stem=M.stem(),
        leaf=M.leaf(A + 'leaf_map.hdr'), dark=M.leaf(A + 'leaf_map.hdr', 'leaf in shade', shade=.16), twig=M.bark(A + 'chinese_hackberry_bark', 'twig bark', bump=.9, dist=.05),
        bark=M.bark(A + 'bark_willow_02', 'old bark', bump=.8, dist=.35, tint=(.80, .64, .50), close=True), mote=M.mote(), sawn=M.sawn())
    leaf.fields(A + 'leaf_map.hdr') if not os.path.exists(A + 'leaf_map.hdr') else None

    sheets = {k: leaf.sheet(*a) for k, a in dict(close=(6., 1.1), far=(12., 4.)).items()}
    S['n'] = 0
    def put_leaf(joint, tip, face, seed, size=1., droop=.45, fold=.35, stalk=None, mirror=False, wave=1., detail='far', mat='leaf'):
        v, tri = sheets[detail]; uv = np.stack([v[:, 0] / 900, 1 - v[:, 1] / 1380], -1)
        p = leaf.shape(v, seed, fold, droop, wave) * size
        if mirror: p = p * [-1, 1, 1]
        B = basis(tip, face)
        S['n'] += 1
        ob = kit.mesh(f"Leaf {S['n']:02d}", p @ B.T + np.array(joint), tri[:, ::-1] if mirror else tri, m[mat], uv=uv)
        if stalk is not None:
            j, e = np.array(joint, float), np.array(stalk, float)
            t = np.array(tip, float) / np.linalg.norm(tip)
            tube(f"Leaf stalk {S['n']:02d}", [e, e * .55 + j * .45 - [0, 0, .25], j - t * .5, j + t * .15], [.17, .13, .12, .11], m['stem'], 14)
        return ob

    # 1  the ripe fig, hung in front of the leaf it will lead to
    S['hero'] = Fig('Hero fig', (0, 0, 0), turn=math.radians(-52), tilt=(.05, -.09), mats=m, dew=230, seed=3)
    tube('Hero twig', [(13, 5, 5.6), (7.5, 2.6, 3.4), (3, .7, 2.0), (.0, .0, 1.35), (-4.2, .6, 1.7), (-9, 2.6, 3.4), (-15, 6, 6)], [.62, .52, .44, .40, .34, .27, .20], m['twig'], knots=.17)
    tube('Hero stalk', [(.10, .02, 1.25), (.04, 0, .75), (0, 0, .25), (0, 0, -.12)], [.23, .20, .235, .29], m['stem'], 20)
    S['twin'] = Fig('Second fig', (5.5, 5.2, .9), turn=1.1, tilt=(.02, .16), size=.84, mats=m, seed=9, opens=False)
    tube('Second stalk', [(5.9, 1.95, 2.8), (5.7, 3.9, 2.6), (5.5, 5.1, 1.5), (5.5, 5.2, .77)], [.18, .16, .18, .23], m['stem'], 16)
    # 2  the leaf with the sun behind it
    put_leaf((.9, 12.3, 5.4), (-.12, .10, -1), (.10, -1, .15), 3, 1.12, .10, .22, stalk=(3.2, 9, 8.2), detail='close')
    # leaves that frame the opening and carry the green through the background
    put_leaf((-5.0, 1.8, 3.2), (-.75, -.25, -.55), (.25, -.75, .7), 5, .82, .6, stalk=(-4.6, .7, 1.8))
    put_leaf((7.4, 2.4, 4.0), (.75, -.1, -.5), (-.2, -.65, .8), 8, .80, .55, stalk=(6.5, 2.2, 3.1), mirror=True)
    for j, t, f, s, k in [((-9, 11, 6.5), (-.35, .1, -1), (.35, -1, .2), 11, 1.2), ((10.5, 13, 6.5), (.25, .1, -1), (-.3, -1, .25), 12, 1.25),
                          ((-14, 17, 2), (-.2, .3, -1), (.5, -1, .1), 13, 1.3), ((15.5, 18, 1.0), (.1, .1, -1), (-.5, -1, .1), 14, 1.2),
                          ((-6, 19, 12), (.2, .2, -1), (.1, -1, .3), 15, 1.2), ((8, 21, 13), (-.1, .2, -1), (-.1, -1, .3), 16, 1.2),
                          ((-9.5, 27, 3.5), (-.35, .1, -1), (.6, -1, .3), 17, 1.1), ((12, 29, 4), (.3, .1, -1), (-.6, -1, .3), 18, 1.1),
                          ((-6.5, 35, 7), (-.4, .1, -.8), (.3, -1, .5), 19, 1.2), ((9, 37, 8), (.5, .1, -.8), (-.3, -1, .5), 20, 1.2)]:
        put_leaf(j, t, f, s, k, .45)
    # 3  the fig that opens like the flower it is
    S['open'] = Fig('Opening fig', OPEN_AT, turn=math.radians(45), tilt=(-.03, .04), size=1.12, mats=m, dew=60, seed=5, flowers=2100)
    o = OPEN_AT
    tube('Opening twig', [o + [-13, 3, 7], o + [-6, 1, 3.6], o + [0, 0, 1.6], o + [6, -.4, 2.4], o + [14, 2, 5]], [.55, .47, .40, .34, .25], m['twig'], knots=.17, seed=4)
    tube('Opening stalk', [o + [0, 0, 1.45], o + [0, 0, .8], o + [0, 0, -.12]], [.25, .22, .33], m['stem'], 20)
    # 4  the old limb: real relief from the photographed bark
    old_limb(S, m)
    # 5  bottle, fruit and a leaf on the wood
    y = 80.
    top = S['ground']
    if bottle == 'stand-in':
        for ob in stand_in_bottle(A + 'label_standin.png'):
            ob.name = 'Stand-in ' + ob.name
            ob.location = np.array([.4, y, top(.4, y) + .02]) * U
            ob.rotation_euler[2] = math.radians(4)
            S.setdefault('bottle', []).append(ob)
    S['rest1'] = Fig('Fig by the bottle', (0, 0, 0), size=.92, mats=m, dew=60, seed=12, opens=False)
    settle(S['rest1'], rot((0, 0, 1), -.55) @ rot((0, 1, 0), math.radians(-101)) @ rot((0, 0, 1), .45), (-3.3, y - 1.6), top, 0.)
    S['half'] = Fig('Open fig by the bottle', (0, 0, 0), size=1.0, mats=m, dew=40, seed=14)
    # Fallen on its side, the opening turned to the lens
    settle(S['half'], rot((0, 0, 1), -.42) @ rot((1, 0, 0), math.radians(-62)) @ rot((0, 0, 1), math.radians(45)), (8.6, y + 2.6), top, .52)
    put_leaf((4.2, y - 3.4, top(4.2, y - 3.4) + .35), (.90, -.22, -.03), (.10, -.25, 1), 23, .66, .16, .2, detail='close')
    # A shaded spray of leaves behind the closing words
    n0 = S['n']
    zt = top(0, y)
    for i, (x, yy, z, tx, k) in enumerate([(-12, 96, 17, -.3, 1.5), (-20, 95, 15.5, .2, 1.6), (-7.5, 101, 20, .5, 1.4), (-17, 99, 22, -.1, 1.6), (-24, 101, 21, .1, 1.7), (-25, 97, 11, .3, 1.4)]):
        ob = put_leaf((x, yy, zt + z), (tx, .15, -1), (.15 - tx * .4, -1, .2), 40 + i, k, .35, mat='dark')
        S.setdefault('late', []).append(ob)
    # Pollen adrift in the light
    r = np.random.default_rng(2)
    n = 420
    P = np.stack([r.uniform(-16, 16, n), r.uniform(-9, 94, n), r.uniform(-9, 13, n)], -1)
    ico = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
    face = np.array([[0, 2, 4], [2, 1, 4], [1, 3, 4], [3, 0, 4], [2, 0, 5], [1, 2, 5], [3, 1, 5], [0, 3, 5]])
    V = (P[:, None] + ico[None] * r.uniform(.006, .022, (n, 1, 1))).reshape(-1, 3)
    kit.mesh('Pollen', V, (face[None] + np.arange(n)[:, None, None] * 6).reshape(-1, 3), m['mote'])

    # Light: the photographed misty sunrise, plus one hard low sun and two soft reflectors
    kit.world(sc, A + 'sky_soft.hdr', -.6227 - SUN_AZ, .60, (1.0, .93, .84))
    kit.sun(sc, SUN, 8.5, (1, .72, .42), 1.2)
    kit.area(sc, 'Reflector, hero', (11, -15, 3), (0, 0, -3), 13, .42, (1, .90, .80))
    kit.area(sc, 'Reflector, open fig', (7, 11, -9), OPEN_AT + [0, 0, -4], 10, .35, (1, .86, .78))
    kit.area(sc, 'Reflector, bottle', (13, 56, 17), (0, 80, 4), 15, .95, (1, .90, .78))
    kit.area(sc, 'Kiss, hero split', (-4.6, -9.5, -6.2), (-.4, -1.6, -3.9), 2.0, .075, (1, .84, .72))
    kit.area(sc, 'Kiss, open fig', (3.2, 66, 9), S['half'].at + [0, -2, 1.5], 3.5, .22, (1, .86, .72))
    kit.area(sc, 'Reflector, sawn end', (15, 31, 1), (1, 40, -7), 5, .42, (1, .86, .70))
    kit.area(sc, 'Rim, hero', (9, 13, 7), (0, 0, -2.6), 4, .55, (1, .80, .55))
    S['cam'] = kit.camera(sc)
    return S


def settle(f, R, xy, ground, opening):
    """Lower a fig until it just touches the wood."""
    f.R, f.at = R, np.array([0., 0., 0.])
    p = np.vstack([(fig.unfold(v, k, opening) * f.size) @ R.T for ob, v, k in f.parts[:1]])[::97]
    mid = (p.min(0) + p.max(0)) / 2
    p = p - [mid[0] - xy[0], mid[1] - xy[1], 0]
    low = p[p[:, 2] < np.percentile(p[:, 2], 25)]
    lift = max(ground(x, y, 3) - z for x, y, z in low[:: max(1, len(low) // 160)])
    f.at = np.array([xy[0] - mid[0], xy[1] - mid[1], lift - .10])


def old_limb(S, m):
    """Heavy limb lying along the walk. Displaced with the scanned height map, not just bumped."""
    import cv2
    d = cv2.imread(A + 'bark_willow_02/disp.jpg', 0).astype(np.float32) / 255
    d = cv2.GaussianBlur(d, (0, 0), 1.5)
    R, y0, y1 = 13., 40., 112.
    nx, ny = 760, 860
    a = np.linspace(-1.25, 1.25, nx)
    y = y0 + (y1 - y0) * np.linspace(0, 1, ny) ** 1.25
    Aa, Y = np.meshgrid(a, y)
    u, vv = Aa * R * 1.5 / 40., Y / 40.
    h = cv2.remap(d, ((u % 1) * (d.shape[1] - 1)).astype(np.float32), (((1 - vv) % 1) * (d.shape[0] - 1)).astype(np.float32), cv2.INTER_LINEAR)
    lump = .55 * fig.fbm(np.stack([Aa * 1.5, Y * .12, 0 * Y], -1), 21, 3)
    sag = -.35 * np.exp(-((Y - 80) / 7.) ** 2) * np.exp(-(Aa / .55) ** 2)
    flat = np.exp(-((Y - 80) / 6.) ** 2) * np.exp(-(Aa * R / 9) ** 4)      # worn smooth where the bottle stands
    rr = R + (lump + sag) * (1 - .6 * flat) + (h - .5) * (1.75 - 1.0 * flat)
    cx, cz = 1.0 + .012 * (Y - 80), -17.5 - .02 * (Y - 80)
    P = np.stack([cx + rr * np.sin(Aa) * 1.65, Y, cz + rr * np.cos(Aa)], -1)
    # Local bark detail comes from the same photograph
    S['limb'] = kit.mesh('Old limb', P.reshape(-1, 3), fig.grid_faces(ny, nx), m['bark'], attrs={'rest': P.reshape(-1, 3)}, uv=np.stack([u, vv], -1).reshape(-1, 2))
    # Sawn end: a disc that borrows its rim from the bark
    q = np.linspace(0, 1, 60)[:, None, None]
    top = P[0]
    b = np.linspace(a[-1], 2 * math.pi + a[0], 240)[1:-1]
    low = np.stack([cx[0, 0] + R * 1.65 * np.sin(b), np.full(len(b), y0), cz[0, 0] + R * np.cos(b)], -1)
    rim = np.vstack([top, low, top[:1]])
    hub = np.array([cx[0, 0], y0, cz[0, 0] + 4.])
    D = hub + (rim - hub)[None] * q
    D[..., 1] += .35 * fig.fbm(D * .25, 31, 3) * (1 - q[..., 0] ** 6) - .25 * (1 - q[..., 0] ** 8)
    rad = np.linalg.norm((D - hub)[..., [0, 2]], axis=-1)
    ang = np.arctan2(D[..., 0] - hub[0], D[..., 2] - hub[2])
    S['sawn'] = kit.mesh('Sawn end', D.reshape(-1, 3), fig.grid_faces(60, len(rim)), m['sawn'], attrs={'rest': D.reshape(-1, 3), 'polar': np.stack([rad, ang, 0 * ang], -1).reshape(-1, 3)})
    def ground(x, yy, reach=20):
        j = np.argmin(np.abs(y - yy)); i = np.argmin(np.abs(P[j, :, 0] - x))
        return float(P[max(0, j - reach):j + reach + 1, max(0, i - reach):i + reach + 1, 2].max())
    S['ground'] = ground


# frame: eye, target, lens, focus point, lens opening (cm)
def track(S):
    o = OPEN_AT; g = S['ground']
    b = np.array([.4, 80., g(.4, 80.)])
    k = lambda x, y: np.array([x, y, g(x, y)])
    return [
        (0,   (1.6, -19.6, -4.5), (-1.55, 0, -2.45), 50, (0, -2.2, -3.2), .34),
        (70,  (2.6, -12.0, -4.2), (-.45, 0, -2.9), 48, (0, -2.1, -3.2), .28),
        (128, (4.1, -5.2, -5.3), (.6, 7, -2.2), 42, (.6, 6, -2.0), .22),
        (154, (4.3, -1.4, -5.5), (.3, 9.5, -1.2), 40, (.5, 9.5, -1.4), .19),
        (180, (3.5, 2.0, -4.6), (.0, 11.5, -.4), 38, (.3, 11.8, -.4), .18),
        (218, (1.0, 4.6, -2.1), (-.2, 12.2, .15), 36, (.1, 12.1, .2), .13),
        (262, (-2.2, 8.2, -1.6), (-2.6, 13, -1.4), 34, (-1.8, 12.2, -.9), .16),
        (305, (-3.6, 13.4, -4.0), (.4, 26, -3.8), 36, (.9, 25, -4.2), .26),
        (345, (-1.4, 14.6, -6.4), (1.1, 27, -4.0), 40, (1.1, 25, -4.2), .26),
        (391, (.7, 16.6, -7.6), (1.0, 27, -3.9), 42, (1.2, 25.4, -4.4), .17),
        (440, (1.15, 22.6, -6.2), (1.25, 31, -5.4), 34, (1.2, 27.4, -4.8), .12),
        (478, (1.25, 28.0, -5.6), (1.3, 40, -6.0), 32, (1.3, 39.7, -7), .13),
        (530, (1.0, 36.0, -1.6), (.9, 50, -4.9), 34, k(1, 46), .20),
        (585, (-1.6, 42.5, -.9), (.4, 56, -4.9), 38, k(-.6, 50), .16),
        (632, (-3.0, 46.2, -.3), (.9, 62, -4.3), 40, k(-1.3, 54.2), .115),
        (700, (-3.2, 49.5, -.4), (.0, 80, -1.2), 42, k(-.8, 62), .15),
        (780, (-3.4, 50.6, 1.0), (-.5, 80, 1.3), 42, b + [0, -1.6, 4], .18),
        (850, (-3.6, 49.6, 2.0), (-.9, 80, 2.0), 42, b + [0, -1.6, 4], .20),
        (899, (-3.6, 48.4, 2.5), (-1.2, 80, 2.2), 42, b + [0, -1.6, 4], .22),
    ]


def pchip(x, y, q):
    """Monotone cubic interpolation, so the camera never overshoots a mark."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    h = np.diff(x); d = np.diff(y, axis=0) / h[:, None]
    m = np.zeros_like(y)
    w1, w2 = (2 * h[1:] + h[:-1])[:, None], (h[1:] + 2 * h[:-1])[:, None]
    same = d[:-1] * d[1:] > 0
    with np.errstate(divide='ignore', invalid='ignore'):
        m[1:-1] = np.where(same, (w1 + w2) / (w1 / d[:-1] + w2 / d[1:]), 0)
    i = np.clip(np.searchsorted(x, q, side='right') - 1, 0, len(h) - 1)
    t = (q - x[i]) / h[i]
    return ((1 + 2*t) * (1-t)**2 * y[i] + t*(1-t)**2 * h[i] * m[i] + t*t*(3-2*t) * y[i+1] + t*t*(t-1) * h[i] * m[i+1])


def pose(S, f):
    T = S.setdefault('track', track(S))
    x = [t[0] for t in T]
    raw = np.array([np.concatenate([t[1], t[2], [t[3]], t[4], [t[5]]]) for t in T])
    # Average over a short window: the marks stay put, the corners disappear
    w = np.linspace(-1, 1, 9); k = (1 - w * w); k /= k.sum()
    span = 14 * min(1, f / 14, (899 - f) / 14)
    p = sum(kk * pchip(x, raw, np.clip(f + ww * span, 0, 899)) for kk, ww in zip(k, w))
    eye, tgt, lens, foc, ap = p[:3], p[3:6], p[6], p[7:10], p[10]
    fwd = (tgt - eye) / np.linalg.norm(tgt - eye)
    kit.aim(S['cam'], eye, tgt, lens, max(.6, float((foc - eye) @ fwd)), ap)
    s = fig.smooth
    S['hero'].open(.21 + .12 * float(s(f / 110)), (1.5, .4, .25, 1.35))
    S['twin'].open(0.)
    S['open'].open(.10 + .98 * float(s((f - 255) / 150)) + .10 * float(s((f - 400) / 60)))
    S['rest1'].open(.0)
    S['half'].open(.52)
    return eye, tgt
