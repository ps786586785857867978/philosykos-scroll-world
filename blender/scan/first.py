"""First tree, from scans and photographs only. World in metres; helper meshes in centimetres."""
import sys, math, time
sys.path[:0] = [(__import__('os').environ['GROVE'] + '/kit')]; sys.dont_write_bytecode = True
import numpy as np, bpy, cv2, kit, fig, grove, materials as M
from mathutils import Vector, Matrix, kdtree
from kit import U, srgb
from grove import tube, rot, leaf_spline
S = (__import__('os').environ['GROVE'] + '/scan/'); A = grove.A
import argparse; ap = argparse.ArgumentParser(); [ap.add_argument('--' + k, type=t, default=d) for k, t, d in
  (('w', int, 960), ('h', int, 540), ('spp', int, 16), ('out', str, S + 'f.png'), ('yaw', float, -90), ('tx', float, .80), ('ty', float, 2.75), ('sun', float, 9), ('grass', float, 1.), ('ev', float, .9), ('seed', int, 3), ('probe', int, 0), ('ax', float, .50), ('ay', float, 2.25), ('az', float, 1.66), ('save', str, ''), ('fill', float, 1.75), ('sunlamp', float, 9), ('sky', float, 1.25), ('trunk', float, 5.), ('hx', float, .012), ('lseed', int, 20), ('plens', float, 0), ('sx', float, 0), ('sy', float, 0))]
a = ap.parse_args(); t0 = time.time(); R = np.random.default_rng(a.seed); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
sc = kit.reset(); CAM = np.array([0, 0, 1.30]); PITCH = math.radians(3.5); LENS = 35.
F = np.array([0, math.cos(PITCH), math.sin(PITCH)]); UP = np.array([0, -math.sin(PITCH), math.cos(PITCH)])
def px(p):
    q = np.asarray(p) - CAM; d = q @ F; return 800 + q[..., 0] / d * LENS / 36 * 1600, 450 - (q @ UP) / d * LENS / 36 * 1600, d
def link(o): sc.collection.objects.link(o); return o
def bring(name, pick):
    with bpy.data.libraries.load(S + f'{name}/{name}.blend', link=False) as (x, y): y.objects = [n for n in x.objects if pick(n)]
    return [o for o in y.objects if o and o.type == 'MESH']

# ---------------------------------------------------------------- the photographed evening is the only sun
H = S + 'kiara_7_late-afternoon.hdr'; im = cv2.imread(H, -1); l = cv2.GaussianBlur(cv2.resize(im, (2048, 1024), interpolation=cv2.INTER_AREA).mean(2), (0, 0), 2); yy, xx = np.unravel_index(l.argmax(), l.shape); saz = -(xx / 2048 - .5) * 2 * math.pi; SEL = 90 - 180 * yy / 1024; print('sun height', round(SEL, 1), 'peak', float(im.max()))
kit.world(sc, S + 'kiara_nosun.hdr', saz - math.radians(90 + a.sun), a.sky)
SUNRAY = np.array([-math.sin(math.radians(a.sun)) * math.cos(math.radians(SEL)), math.cos(math.radians(a.sun)) * math.cos(math.radians(SEL)), math.sin(math.radians(SEL))])

# ---------------------------------------------------------------- the scanned tree, its small leaves taken off
src = bring('island_tree_02', lambda n: n == 'island_tree_02_LOD0')[0]; me = src.data
TREE = Matrix.Translation((a.tx, a.ty, -.04)) @ Matrix.Rotation(math.radians(a.yaw), 4, 'Z')
nv = len(me.vertices); co = np.empty(nv * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
W4 = np.array(TREE); wco = co @ W4[:3, :3].T + W4[:3, 3]
npoly = len(me.polygons); mi = np.empty(npoly, np.int32); me.polygons.foreach_get('material_index', mi); lt = np.empty(npoly, np.int32); me.polygons.foreach_get('loop_total', lt); ls = np.empty(npoly, np.int32); me.polygons.foreach_get('loop_start', ls)
li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
names = [m.name for m in me.materials]; leafslot = [i for i, n in enumerate(names) if 'leaves' in n][0]; barkslot = [i for i, n in enumerate(names) if n.startswith('island_tree_02') and 'leaves' not in n and 'branches' not in n][0]
isleaf = mi == leafslot; cent = wco[li[ls]]
leafpts = cent[isleaf]; solid = np.zeros(nv, bool)
for k in range(3): solid[li[ls[~isleaf] + k]] = True
trunk = np.zeros(nv, bool); trunk[li[ls[mi == barkslot]]] = True
import bmesh
bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == leafslot], context='FACES'); bm.to_mesh(me); bm.free()
src.matrix_world = TREE; link(src); src.name = 'First tree (scan)'
tv = wco[trunk]; sv = wco[solid]; print('trunk', len(tv), 'solid', len(sv), 'leaf faces', len(leafpts), 'names', names)
if a.probe:
    x, y, d = px(tv); m = (d > .5); g = np.zeros((90, 160)); 
    for want in ((.10, 1.45, 1.62), (.3, 1.7, 1.6), (-.1, 1.6, 1.8), (.3, 2.0, 1.5)):
        i = np.argmin(((tv - want) ** 2).sum(1)); print('near', want, tv[i].round(3), 'px', [float(v.round()) for v in px(tv[i])[:2]])
KD = kdtree.KDTree(len(sv[::3]));
for i, p in enumerate(sv[::3]): KD.insert(p, i)
KD.balance()

# ---------------------------------------------------------------- real fig leaves
def leafmat(n, hue, val, warm):
    m, g = kit.material(f'fig leaf {n} {hue}'); uv = g.n('UVMap', _uv_map='uv').outputs[0]
    d = g.n('TexImage', uv, _extension='EXTEND'); d.image = bpy.data.images.load(f'{S}leaf/{n}_diff.png', check_existing=True)
    b = g.n('TexImage', uv, _extension='EXTEND'); b.image = bpy.data.images.load(f'{S}leaf/{n}_bump.png', check_existing=True); b.image.colorspace_settings.name = 'Non-Color'
    rnd = g.n('ObjectInfo').outputs['Random']; hs = g.n('HueSaturation', Color=d.outputs[0]); g.put(hs.inputs['Hue'], g.math('ADD', hue, g.math('MULTIPLY', rnd, .028))); g.put(hs.inputs['Saturation'], 1.55); g.put(hs.inputs['Value'], g.math('ADD', val, g.math('MULTIPLY', rnd, .22)))
    top = hs.outputs[0]; back = g.n('NewGeometry').outputs['Backfacing']; pale = g.n('HueSaturation', Color=top); g.put(pale.inputs['Saturation'], .62); g.put(pale.inputs['Value'], 1.18)
    face = g.mix(back, top, pale.outputs[0])
    lum = g.n('RGBToBW', d.outputs[0]).outputs[0]
    glow = g.mix(g.ramp(lum, [(.28, 0.), (.66, 1.)]), srgb('#2f6a08'), srgb('#93b32a')); glow = g.mix(.30, glow, top)
    bump = g.n('Bump', Strength=.55, Distance=.0007, Height=b.outputs[0])
    p = g.n('BsdfPrincipled'); g.put(p.inputs['Base Color'], face); g.put(p.inputs['Roughness'], g.ramp(b.outputs[0], [(.3, .62), (.7, .40)])); g.put(p.inputs['Specular IOR Level'], .42); g.put(p.inputs['Normal'], bump)
    g.out(g.n('MixShader', .40, p, g.n('BsdfTranslucent', glow, Normal=bump))); return m
BL = []
for n in 'ab':
    z = np.load(f'{S}leaf/{n}.npz'); xy, tri, uv = z['xy'], z['tri'], z['uv']; mats = [leafmat(n, .488, .56, 0), leafmat(n, .470, .70, 0)]
    e1, e2 = xy[tri[0, 1]] - xy[tri[0, 0]], xy[tri[0, 2]] - xy[tri[0, 0]]
    if e1[0] * e2[1] - e1[1] * e2[0] < 0: tri = tri[:, ::-1]
    for k in range(6):
        r = np.random.default_rng(k * 7 + ord(n)); x, y = xy.T; rad = np.hypot(x, y)
        zz = (.10 + .10 * r.random()) * np.abs(x) - (.10 + .26 * r.random()) * rad ** 2 + (.04 + .05 * r.random()) * np.sin(x * r.uniform(5, 9) + r.uniform(0, 6)) * rad + .05 * np.sin(y * r.uniform(5, 8) + r.uniform(0, 6)) * rad + .035 * np.sin(np.arctan2(x, y) * 9 + r.uniform(0, 6)) * rad ** 2 + r.uniform(-.10, .10) * x * y
        ob = kit.mesh(f'blade {n}{k}', np.stack([x, y * (1 - .06 * rad), zz], -1) * 100, tri, mats[k % 2], uv=uv); sc.collection.objects.unlink(ob); BL.append(ob.data)          # one metre long, scaled per leaf
stalkm = M.stem(); nleaf = 0; FRUIT = np.array([a.hx, .665, 1.262])
def basis(tip, face): return grove.basis(tip, face)
SUNV = np.array([-.15, .93, .22])
def shades(p, reach):
    q = np.asarray(p) - FRUIT; t = q @ SUNRAY; return t > .02 and np.linalg.norm(q - SUNRAY * t) < reach
def leaf(e, g, length, stalk, r, near=False, droop=None, clear=None):
    """e: joint on the twig (m); g: direction the stalk grows."""
    global nleaf
    j = e + g * stalk + [0, 0, -.12 * stalk]
    tip = unit(g * [1, 1, .15] * r.uniform(.5, 1.1) + [0, 0, -(droop if droop is not None else r.uniform(.45, 1.25))] + r.normal(0, .16, 3)); face = unit(np.array([0, 0, 1.]) + SUNV * r.uniform(-.3, .4) + r.normal(0, .28, 3))
    see = unit(j - CAM); d = basis(tip, face)[:, 2] @ see
    if near and abs(d) < .3: face = face - see * (.5 if d <= 0 else -.5)
    B = basis(tip, face) * length; B[:, 0] *= (-1 if r.random() < .5 else 1)
    if clear and not clear([px(j + B[:, 1] * t + B[:, 0] * w_) for t in (.0, .3, .65, 1.) for w_ in (-.38, 0, .38)], abs(unit(B[:, 2]) @ see)): return False
    if any(shades(j + B[:, 1] * t, .50 * length + .035) for t in (.1, .5, .9)): return False
    nleaf += 1
    o = link(bpy.data.objects.new(f'Leaf {nleaf:04d}', BL[int(r.integers(len(BL)))])); o.matrix_world = Matrix(np.vstack([np.hstack([B, j[:, None]]), [0, 0, 0, 1]]).tolist())
    c = [e * 100, (e + g * stalk * .5 + [0, 0, .06 * stalk]) * 100, (j - tip * .006) * 100, (j + tip * .012) * 100]
    kk = length / .15; ob = tube(f'Leaf stalk {nleaf:04d}', c, [.23 * kk, .17 * kk, .15 * kk, .13 * kk], stalkm, 10 if near else 5)
q = np.round(leafpts / .115).astype(int); _, first = np.unique(q, axis=0, return_index=True); pick = leafpts[first]; R.shuffle(pick)
HERO = np.array([a.hx, .68, 1.312])
for p in pick:
    X, Y, d = px(p)
    if d < .62 or R.random() < .30: continue
    if -200 < X < 1200 and Y > 300 and d < 3.4: continue
    if ((X - 560) / 300) ** 2 + ((Y - 330) / 170) ** 2 < 1 and d < 4: continue
    if 560 < X < 1080 and Y > 210 and d < 1.25: continue
    e, _, dist = KD.find(p); e = np.array(e)
    g = unit(p - e + R.normal(0, .02, 3) + [0, 0, .01]) if dist > .004 else unit(R.normal(0, 1, 3) + [0, 0, .5])
    leaf(e, g, R.uniform(.105, .175), R.uniform(.045, .095), R, near=d < 1.6)
print('leaves', nleaf, round(time.time() - t0, 1), flush=True)

# ---------------------------------------------------------------- the fruiting shoot grows from the scan's own wood
exec(open((__import__('os').environ['GROVE'] + '/tree/tree.py')).read().split('# ---------------------------------------------------------------- materials')[1].split('def leafmat')[0].split('mt = dict')[0])
twigm = wood('young wood', 'chinese_hackberry_bark', (1.25, 1.16, 1.0), .16, .06, .16)
root = tv[np.argmin(((tv - np.array([a.ax, a.ay, a.az])) ** 2).sum(1))]; print('branch leaves the scan at', root.round(3), 'px', px(root)[:2])
h = HERO; mid = root * .5 + h * .5
P = np.array([root - unit(h - root) * .02, root * .8 + h * .2 + [.01, 0, .015], mid + [.015, 0, .02], root * .22 + h * .78 + [.02, 0, .012], h + [.028, .045, .012], h + [-.012, -.02, .012], h + [-.055, -.06, .032], h + [-.098, -.085, .078]]) * 100
W = leaf_spline(P, .22); n = len(W)
s0 = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]); env = np.clip(s0 / 14, 0, 1) * np.clip((s0[-1] - s0) / 16, .12, 1) * np.interp(s0[-1] - s0, [20, 50], [1, .12])      # calmer towards the trunk: the camera looks straight along that part, and its bends piled up into a knot
rk = np.random.default_rng(17); kn = np.arange(0, s0[-1] + 12, 9.5); W = W + np.stack([np.interp(s0, kn, rk.normal(0, 1, len(kn)) * amp) for amp in (1.25, .8, 1.35)], -1) * env[:, None]      # a change of direction at every old joint
ker = np.hanning(23); ker /= ker.sum(); W = np.stack([np.convolve(np.pad(c, 11, 'edge'), ker, 'valid') for c in W.T], 1); n = len(W); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]); r0 = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, 8), [2.6, 1.75, 1.2, .78, .60, .54, .46, .30])
nodes = s[-1] - np.cumsum(np.r_[1.2, np.linspace(1.8, 3.6, 9), 4.5, 5.5, 6.5]); nodes = nodes[nodes > 6]; back = np.linspace(nodes[-1] - 9, 16, 7); nodes = np.r_[nodes, back]
for k in nodes: r0 = r0 * (1 + .19 * np.exp(-((s - k) / .16) ** 2) + .10 * np.exp(-((s - k - .4) / .11) ** 2))
r0 = r0 * np.clip((s[-1] - s) / 1.5, .02, 1) ** .62 * (1 + .22 * np.exp(-((s[-1] - s - 1.3) / .45) ** 2))      # closes in the pointed bud of a fig shoot
D = np.gradient(W, axis=0); D /= np.linalg.norm(D, axis=1, keepdims=True); X = np.empty_like(D); X[0] = unit(np.cross(D[0], [.2, .3, .9]))
for i in range(1, n): X[i] = unit(X[i - 1] - D[i] * (X[i - 1] @ D[i]))
Y = np.cross(D, X); an = np.linspace(0, 2 * math.pi, 33); ring = X[:, None] * np.cos(an)[None, :, None] + Y[:, None] * np.sin(an)[None, :, None]
rr = r0[:, None] * (1 + .07 * fig.fbm((W[:, None] + ring * 2) * .55, 3, 4) + .025 * fig.fbm((W[:, None] + ring) * 2.6, 8, 3)); V = W[:, None] + ring * rr[..., None]
kit.mesh('Fruiting shoot', V.reshape(-1, 3), fig.grid_faces(n, 33), twigm)
rn = np.random.default_rng(a.seed + a.lseed)
bx, by, _ = px(W / 100); order = np.argsort(bx); bxs, bys = bx[order], by[order]; placed = []
def free(qs, facing):
    if min(q[2] for q in qs) < .46 or facing < .28: return False
    if any(q[0] < 700 and q[1] > 468 for q in qs): return False                 # the title sits here
    for q in qs[3:]:
        if q[1] > np.interp(q[0], bxs, bys) - 16 and q[0] > bxs[0] - 20: return False
        if 1095 < q[0] < 1290 and 215 < q[1] < 330: return False           # the place where the branch joins the tree
    c = np.mean([(q[0], q[1]) for q in qs], 0)
    if any(np.hypot(*(c - o)) < 150 for o in placed): return False
    placed.append(c); return True
for i, k in enumerate(nodes):
    e = np.array([np.interp(k, s, W[:, c]) for c in range(3)]); ax = np.array([np.interp(k, s, D[:, c]) for c in range(3)]); u = unit(np.cross(ax, [.1, .2, .95])); v = np.cross(ax, u); ph = 1.1 + i * 2.44
    g = unit((u * math.cos(ph) + v * math.sin(ph)) * .9 + ax * .5 + [0, 0, .55]); 
    if 3 <= i <= 6 or i in (8, 10, 12): continue                                             # the fruit hang here
    X1, Y1, d1 = px(e / 100 + g * .1)
    rn = np.random.default_rng((a.seed + a.lseed) * 100 + i)
    for t in range(160):                                                   # turn the leaf round the twig until it leaves the wood, the fruit and its neighbours free
        w = rn.uniform(0, 6.28) if t else ph; g = unit((u * math.cos(w) + v * math.sin(w)) * .9 + ax * .4 + [0, 0, .55])
        if leaf(e / 100, g, (.090 if i == 0 else .130) * rn.uniform(.85, 1.1), (.050 if i < 2 else .085) * rn.uniform(.85, 1.2), rn, near=True, droop=rn.uniform(-.2, .7), clear=free): break
fig.HEIGHT = 6.2; fig.PROFILE_R = np.array([.27, .31, .40, .58, .88, 1.36, 1.80, 2.02, 2.02, 1.74, 1.32, .82, .41, .0]); fig.radius0 = fig._spline(); fig.RIBS = .42
mt = dict(skin=M.skin(.12, .45, 1.55), water=M.water(), stem=stalkm)
def hang(name, k, dx, dy, drop, lean, size, turn, seed, dew):
    global FIGTOP
    e = np.array([np.interp(k, s, W[:, c]) for c in range(3)]); top = e + [dx, dy, -drop]; f = grove.Fig(name, top, turn=turn, tilt=lean, size=size, mats=mt, seed=seed, opens=False, dew=dew); f.open(0); FIGTOP = top
    tube(name + ' stalk', [e + [dx * .15, 0, -.15], e + [dx * .8, dy * .7, -drop * .35], top + [0, 0, .25 * size], top + [0, 0, -.12]], [.34, .25, .22 * size, .26 * size], stalkm, 20)
hang('Ripe fig', (nodes[4] + nodes[5]) / 2, -.1, -.5, 1.15, (.05, .05), 1.30, .6, 3, 34)

# ---------------------------------------------------------------- hilltop meadow from scanned grass
path = lambda y: -.30 - .055 * y + .16 * np.sin(y * .55 + .6)
def ground(x, y):
    z = .05 * np.sin(x * .9 + y * .4) + .035 * np.sin(x * 2.1 - y * 1.3) + .012 * np.sin(x * 5 + y * 4.1); z = z - .05 * np.exp(-((x - path(y)) / .30) ** 2)
    z = z + .018 * np.maximum(0, np.abs(x + .3) - 1.5) ** 1.3 + .010 * np.clip(y - 3, 0, 9)
    return z - .035 * np.maximum(0, y - 12.5) ** 1.7
gx, gy = np.meshgrid(np.linspace(-16, 16, 420), np.linspace(-1, 1, 460)); gy = np.where(gy > -2, .2 + ((gy + 1) / 2) ** 1.7 * 24, 0); gz = ground(gx, gy)
m, g = kit.material('ground'); pos = g.n('NewGeometry').outputs['Position']; at = g.xyz(g.attr('way'))[0]
def tx(d, k, sc_, col=False):
    t = g.n('TexImage', g.n('VectorMath', pos, (sc_,) * 3, _operation='MULTIPLY').outputs[0]); t.image = bpy.data.images.load(f'{S}tex/{d}/{k}.jpg', check_existing=True)
    if not col: t.image.colorspace_settings.name = 'Non-Color'
    return t.outputs[0]
nn = g.noise(pos, 5, 5, .65); k_ = g.ramp(g.math('ADD', at, g.math('MULTIPLY', g.math('SUBTRACT', nn, .5), .6)), [(.35, 0.), (.65, 1.)])
c_ = g.mix(k_, g.mix(1., tx('dry_ground_rocks', 'diff', .7, True), (.74, .66, .52), 'MULTIPLY'), g.mix(1., tx('stony_dirt_path', 'diff', .55, True), (.92, .84, .70), 'MULTIPLY')); hh = g.mix(k_, tx('dry_ground_rocks', 'disp', .7), tx('stony_dirt_path', 'disp', .55))
b = g.n('BsdfPrincipled'); g.put(b.inputs['Base Color'], c_); g.put(b.inputs['Roughness'], 1.); g.put(b.inputs['Specular IOR Level'], .04); g.put(b.inputs['Normal'], g.n('Bump', Strength=1., Distance=.05, Height=hh)); g.out(b)
way = np.exp(-((gx - path(gy)) / .36) ** 4)
kit.mesh('Hilltop', np.stack([gx, gy, gz], -1).reshape(-1, 3) * 100, fig.grid_faces(460, 420), m, attrs={'way': np.stack([way, 0 * way, 0 * way], -1).reshape(-1, 3)})
dry = bring('grass_medium_02', lambda n: n.startswith('grass_medium_02_') and not n.endswith('_geo') and 'nodes' not in n and 'sphere' not in n); green = bring('grass_medium_01', lambda n: n.endswith('_LOD1') and 'geonodes' not in n) or bring('grass_medium_01', lambda n: n.endswith('_LOD1'))
flo = bring('flower_ursinia', lambda n: n.endswith('_LOD1')); wht = bring('flower_heliophila', lambda n: n.endswith('_LOD1'))
print('grass kinds', len(dry), len(green), len(flo), len(wht))
def tint(obs, hue, sat, val, tag):
    done = {}
    for o in obs:
        for sl in o.material_slots:
            mm = sl.material
            if mm.name in done: continue
            done[mm.name] = 1; nt = mm.node_tree
            for nd in [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED']:
                s0 = nd.inputs['Base Color']
                if s0.is_linked:
                    f0 = s0.links[0].from_socket; h0 = nt.nodes.new('ShaderNodeHueSaturation'); h0.inputs['Hue'].default_value = hue; h0.inputs['Saturation'].default_value = sat; h0.inputs['Value'].default_value = val; nt.links.new(f0, h0.inputs['Color']); nt.links.new(h0.outputs[0], s0)
tint(dry, .497, 1.35, 3.1, 'dry'); tint(green, .478, 1.0, 1.8, 'green'); tint(flo, .385, 1.6, .72, 'poppy')
def scatter(kinds, count, lo, hi, tag, edge=.30, drift=None):
    r = np.random.default_rng(abs(hash(tag)) % 1000 + 1); k = 0
    y = .9 + (r.random(count) ** .62) * 15.5; x = r.uniform(-1, 1, count) * (y * .60 + 1.4)
    for X_, Y_ in zip(x, y):
        if abs(X_ - path(Y_)) < edge * r.uniform(.75, 1.35): continue
        if drift and math.sin(X_ * 1.7 + 1) * math.sin(Y_ * 1.1) < drift: continue
        verge = np.clip((abs(X_ - path(Y_)) - edge) / .75, 0, 1); o = link(bpy.data.objects.new(f'{tag} {k}', kinds[int(r.integers(len(kinds)))].data)); s_ = r.uniform(lo, hi) * (.42 + .58 * verge); k += 1      # trodden short beside the path
        o.matrix_world = Matrix.Translation((X_, Y_, float(ground(np.float64(X_), np.float64(Y_))) - .01)) @ Matrix.Rotation(r.uniform(0, 6.28), 4, 'Z') @ Matrix.Rotation(r.normal(0, .10), 4, 'X') @ Matrix.Diagonal((s_, s_, s_ * r.uniform(.9, 1.25), 1))
import zlib; hash = lambda t: zlib.crc32(t.encode())
G = a.grass; scatter(dry, int(5200 * G), 1.1, 2.0, 'Dry grass'); scatter(green, int(1700 * G), 1.0, 1.7, 'Green grass'); scatter(flo, int(900 * G), 1.1, 1.9, 'Red flowers', .34, .05); scatter(wht, int(34 * G), .8, 1.1, 'White flowers', .4, .2)
# More of the grove along the path, the same scans further off
far = bring('island_tree_01', lambda n: n.endswith('_LOD1') and 'leaves' not in n and 'branches' not in n) or bring('island_tree_01', lambda n: n == 'island_tree_01_LOD0')
far = max(far, key=lambda o: len(o.data.vertices)); print('far tree', far.name, len(far.data.vertices), [round(v, 1) for v in far.dimensions])
for X_, Y_, s_, w_ in ((-6.4, 10.8, .85, 1.0), (-4.6, 17.5, .80, 3.9), (3.6, 13.0, .85, 5.2)):
    o = link(bpy.data.objects.new('Grove tree', far.data)); o.matrix_world = Matrix.Translation((X_, Y_, float(ground(np.float64(X_), np.float64(Y_))) - .08)) @ Matrix.Rotation(w_, 4, 'Z') @ Matrix.Scale(s_, 4)
print('built', round(time.time() - t0, 1), 'objects', len(sc.objects), flush=True)

hc = (HERO + [0, 0, -.045]) * 100
sd = np.array([-math.sin(math.radians(a.sun)), math.cos(math.radians(a.sun)), math.tan(math.radians(SEL))]); kit.sun(sc, sd, a.sunlamp, (1, .60, .29), 1.8)
cam = kit.camera(sc); kit.aim(cam, CAM * 100, (CAM + F) * 100, LENS, float((HERO - CAM) @ F) * 100 - 1.6, .13)
kit.settings(sc, a.w, a.h, a.spp); cam.data.sensor_fit = 'HORIZONTAL'
if a.plens: cam.data.lens = a.plens; cam.data.shift_x = a.sx; cam.data.shift_y = a.sy; cam.data.dof.aperture_fstop = a.plens * 1e-3 / (2 * .0013)
sc.cycles.transparent_max_bounces = 24; sc.cycles.sample_clamp_indirect = 6; sc.view_settings.exposure = a.ev; sc.view_settings.look = 'AgX - Punchy'; sc.render.image_settings.color_depth = '16'; sc.render.filepath = a.out
if a.save: bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=a.save, compress=True)
t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', round(time.time() - t0, 1))
