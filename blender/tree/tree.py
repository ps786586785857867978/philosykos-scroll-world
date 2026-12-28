"""The first tree at true size, in one piece: trunk, limb, shoots, leaves and figs under one light. Centimetres."""
import sys, math, time
sys.path[:0] = [(__import__('os').environ['GROVE'] + '/kit')]; sys.dont_write_bytecode = True
import numpy as np, bpy, kit, fig, grove, leaf, materials as M
from kit import U, srgb
from grove import tube, basis, rot, leaf_spline
A = grove.A; W, H, SPP, OUT = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
R = np.random.default_rng(12)
# Fruit measured against the reference photograph: long neck, slim shoulders
fig.HEIGHT = 6.5
fig.PROFILE_R = np.array([.27, .31, .40, .58, .88, 1.36, 1.80, 2.02, 2.02, 1.74, 1.32, .82, .41, .0]); fig.radius0 = fig._spline(); fig.RIBS = .42; fig.HEIGHT = 6.2
sc = kit.reset(); t0 = time.time()
unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
LENS = 40.; PITCH = math.radians(5.)
F = np.array([0, math.cos(PITCH), math.sin(PITCH)]); X = np.array([1., 0, 0]); Uv = np.cross(X, F)

# ---------------------------------------------------------------- materials
def wood(name, d, tint, scale, bump, green=0., follow=False):
    m, g = kit.material(name)
    co = g.n('NewGeometry').outputs['Position']
    p = g.n('VectorMath', co, (1 / scale,) * 3, _operation='MULTIPLY').outputs[0]
    cm = g.n('VectorMath', co, (100,) * 3, _operation='MULTIPLY').outputs[0]
    ways = [(p, None)]
    if follow:
        # Let the grain turn off the trunk and run along each limb
        x, y, z = g.xyz(cm); wander = g.math('MULTIPLY', g.math('SUBTRACT', g.noise(cm, .16, 4, .6), .5), 16.)
        far = g.math('SQRT', g.math('ADD', g.math('POWER', g.math('SUBTRACT', x, 49.), 2.), g.math('POWER', g.math('SUBTRACT', y, 235.), 2.)))
        far = g.ramp(g.math('DIVIDE', g.math('SUBTRACT', g.math('ADD', far, wander), 27.), 14.), [(0., 0.), (1., 1.)])
        far = g.math('MULTIPLY', far, g.ramp(g.math('DIVIDE', g.math('ADD', g.math('ADD', z, 14.), g.math('MULTIPLY', wander, .6)), 24.), [(0., 0.), (1., 1.)]))
        right = g.math('GREATER_THAN', x, 52.)
        from mathutils import Vector
        for d3, side in (((-.45, -.78, .40), 0), ((.62, -.62, .55), 1)):
            q = Vector(d3).normalized().rotation_difference(Vector((0, 0, 1))).to_euler()
            mp = g.n('Mapping', p); mp.inputs['Rotation'].default_value = q
            ways.append((mp.outputs[0], g.math('MULTIPLY', far, right if side else g.math('SUBTRACT', 1., right))))
    def tex(k, color=False):
        out = None
        for vec, mask in ways:
            t = g.n('TexImage', vec, _projection='BOX', _projection_blend=.35); t.image = bpy.data.images.load(f'{A}{d}/{k}.jpg', check_existing=True)
            if not color: t.image.colorspace_settings.name = 'Non-Color'
            out = t.outputs[0] if out is None else g.mix(mask, out, t.outputs[0])
        return out
    col = g.mix(1., tex('diff', True), tint, 'MULTIPLY')
    col = g.mix(.7, col, g.ramp(g.noise(cm, .09, 5, .62), [(.32, .55), (.66, 1.15)]), 'MULTIPLY')
    if green: col = g.mix(green, col, srgb('#6d7440'))
    b = g.n('BsdfPrincipled'); g.put(b.inputs['Base Color'], col); g.put(b.inputs['Roughness'], .82); g.put(b.inputs['Specular IOR Level'], .25)
    h = g.math('ADD', tex('disp'), g.math('MULTIPLY', g.noise(cm, 2.2, 6, .7), .35))
    g.put(b.inputs['Normal'], g.n('Bump', Strength=.9, Distance=bump * U, Height=h)); g.out(b); return m
mt = dict(skin=M.skin(.20, .38), water=M.water(), stem=M.stem())
def leafmat(name, shade): return M.leaf(A + 'leaf_map.hdr', name, shade=shade)
LM = [leafmat('leaf a', (.50, .66, .58)), leafmat('leaf b', (.40, .56, .52)), leafmat('leaf c', (.62, .72, .52))]
trunkm = wood('trunk bark', 'bark_willow_02', (.86, .76, .66), .62, 1.0, follow=True)
limbm = wood('limb bark', 'chinese_hackberry_bark', (1., .92, .80), .30, .16)
twigm = wood('young wood', 'chinese_hackberry_bark', (1., .95, .78), .12, .05, .28)

# ---------------------------------------------------------------- wood
def rings(pts, rad, sides=40, wob=.10, seed=0, step=1.2):
    p = leaf_spline(pts, step); n = len(p); r = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad)
    d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True)
    x = np.empty_like(d); x[0] = unit(np.cross(d[0], [.3, .9, .1]))
    for i in range(1, n): x[i] = unit(x[i - 1] - d[i] * (x[i - 1] @ d[i]))
    y = np.cross(d, x); a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    q = x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]
    s = np.arange(n) * step / max(2., r.mean())
    c = np.stack([np.broadcast_to(np.cos(a), (n, sides)), np.broadcast_to(np.sin(a), (n, sides)), np.broadcast_to(s[:, None] * .5, (n, sides))], -1)
    rr = r[:, None] * (1 + wob * fig.fbm(c * 1.1, seed, 4) + wob * .35 * fig.fbm(c * [3, 3, .8], seed + 5, 3))
    rr = np.concatenate([rr[:1] * .001, rr[:1] * .6, rr, rr[-1:] * .6, rr[-1:] * .001]); q = np.concatenate([q[:1], q[:1], q, q[-1:], q[-1:]]); pp = np.concatenate([p[:1], p[:1], p, p[-1:], p[-1:]]); n += 4
    V = (pp[:, None] + q * rr[..., None]).reshape(-1, 3)
    f = [(i * sides + j, i * sides + (j + 1) % sides, (i + 1) * sides + (j + 1) % sides, (i + 1) * sides + j) for i in range(n - 1) for j in range(sides)]
    f += [(0 + j, (j + 1) % sides, 0, 0) for j in []]
    return V, np.array(f), p, r
parts = [rings([(64, 246, -175), (58, 242, -120), (52, 238, -62), (47, 233, -14), (46, 231, 18), (54, 236, 52), (66, 246, 96), (72, 255, 150)], [44, 35, 29, 27, 28, 21, 17, 14], 64, .16, 1),
         rings([(50, 234, -14), (43, 226, 10), (31, 207, 26), (17, 180, 35), (4, 152, 39), (-12, 128, 41), (-34, 110, 45), (-60, 98, 53)], [16, 15.5, 11, 7.6, 5.6, 4.3, 3.2, 2.2], 48, .10, 2),
         rings([(48, 232, 6), (60, 226, 30), (80, 205, 48), (104, 176, 58), (130, 150, 66)], [14, 13, 8.5, 6, 4.2], 40, .10, 3),
         rings([(40, 222, 14), (18, 232, 44), (-14, 246, 66), (-60, 258, 82), (-110, 262, 98)], [11, 9.5, 7, 5, 3.4], 40, .10, 4)]
V, FF, n = [], [], 0
for v, f, *_ in parts: V.append(v); FF.append(f + n); n += len(v)
tr = kit.mesh('First tree', np.concatenate(V), np.concatenate(FF), trunkm)
mod = tr.modifiers.new('One piece', 'REMESH'); mod.mode = 'VOXEL'; mod.voxel_size = .85 * U; mod.use_smooth_shade = True
sm = tr.modifiers.new('Soften joins', 'SMOOTH'); sm.factor = .5; sm.iterations = 9
grain = bpy.data.objects.new('grain', None); grain.scale = (1, 1, 5.5); sc.collection.objects.link(grain)
for nm, size, amount in (('ridges', .045, 1.7), ('crumbs', .013, .55)):
    tx = bpy.data.textures.new(nm, 'CLOUDS'); tx.noise_scale = size; tx.noise_depth = 3
    dm = tr.modifiers.new(nm, 'DISPLACE'); dm.texture = tx; dm.texture_coords = 'OBJECT'; dm.texture_coords_object = grain; dm.strength = amount * U; dm.mid_level = .5
limb = parts[1]; limb2 = parts[2]; limb3 = parts[3]

# ---------------------------------------------------------------- leaves (shared meshes, many instances)
VAR = []
sheets = {'near': leaf.sheet(7., 1.6), 'far': leaf.sheet(16., 6.)}
for k in range(9):
    for d in ('near', 'far'):
        v, tri = sheets[d]; uv = np.stack([v[:, 0] / 900, 1 - v[:, 1] / 1380], -1)
        q = leaf.shape(v, 60 + k, .18 + .05 * (k % 4), .35 + .16 * (k % 5), 1.35)
        ob = kit.mesh(f'blade {k} {d}', q, tri, LM[k % 3], uv=uv); sc.collection.objects.unlink(ob); VAR.append(ob.data)
from mathutils import Matrix
count = 0
def blade(joint, tip, face, size, k, d):
    global count; count += 1
    look = unit(joint); dot = basis(tip, face)[:, 2] @ look
    if abs(dot) < .34: face = np.asarray(face) - look * (.55 if dot <= 0 else -.55)      # never quite edge-on to the lens
    B = basis(tip, face) * size; mir = -1 if k % 2 else 1; B = B * np.array([mir, 1, 1])
    ob = bpy.data.objects.new(f'Leaf {count:03d}', VAR[(k % 9) * 2 + (d == 'far')]); m = Matrix(np.vstack([np.hstack([B, (np.asarray(joint) * U)[:, None]]), [0, 0, 0, 1]]).tolist()); ob.matrix_world = m
    sc.collection.objects.link(ob)
SUN_DIR = unit([-.26, .95, .30])
def shoot(pts, rad, leaves, seed, first=.25, d='far', size=1., petiole=9., skip=(), name='Shoot', toward=None, wood=True):
    """A year's growth: nodes with raised rings, one leaf per node, turning 140 degrees each time."""
    r = np.random.default_rng(seed); p = leaf_spline(pts, .25); s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]); L = s[-1]
    at = lambda t: np.array([np.interp(t * L, s, p[:, i]) for i in range(3)])
    nodes = np.linspace(first, 1., leaves) ** .86
    n = len(p); rr = np.interp(np.linspace(0, 1, n), np.linspace(0, 1, len(rad)), rad)
    for t in np.concatenate([np.arange(.06, first, .09), nodes]): rr = rr * (1 + .20 * np.exp(-((s - t * L) / .14) ** 2) + .10 * np.exp(-((s - t * L - .35) / .10) ** 2))
    dd = np.gradient(p, axis=0); dd /= np.linalg.norm(dd, axis=1, keepdims=True); x = np.empty_like(dd); x[0] = unit(np.cross(dd[0], [.2, .3, .9]))
    for i in range(1, n): x[i] = unit(x[i - 1] - dd[i] * (x[i - 1] @ dd[i]))
    y = np.cross(dd, x); sides = 18 if d == 'near' else 9; a = np.linspace(0, 2 * math.pi, sides + 1)
    q = p[:, None] + (x[:, None] * np.cos(a)[None, :, None] + y[:, None] * np.sin(a)[None, :, None]) * rr[:, None, None]
    if wood: kit.mesh(name, q.reshape(-1, 3), fig.grid_faces(n, sides + 1), twigm)
    out = []
    phase = r.uniform(0, 6.28)
    for i, t in enumerate(nodes):
        e = at(t); axis = unit(at(min(1, t + .02)) - at(max(0, t - .02))); ax = unit(np.cross(axis, [.21, .1, .97])); ay = np.cross(axis, ax)
        ph = phase + i * 2.44; away = ax * math.cos(ph) + ay * math.sin(ph)
        out.append((e, axis, away))
        if i in skip: continue
        young = 1 - .45 * (i / max(1, leaves - 1)) ** 3
        g = unit(away * .95 + axis * .55 + np.array([0, 0, .42])); l = petiole * r.uniform(.75, 1.2) * young
        mid = e + g * l * .55 + [0, 0, .06 * l]; j = e + g * l + [0, 0, -.10 * l]
        col = tube(f'{name} stalk', [e, mid, j - unit(j - mid) * .3, j + unit(j - mid) * .1], [.26, .19, .17, .15], mt['stem'], 9 if d == 'near' else 6)
        # Blades hang from the stalk and turn their faces up to the light
        tip = unit(g * [1, 1, .2] * r.uniform(.6, 1.1) + np.array([0, 0, -r.uniform(.35, .95)]) + r.normal(0, .14, 3))
        fc = unit(np.array([0, 0, 1.]) + SUN_DIR * r.uniform(-.1, .5) + r.normal(0, .22, 3) + (toward if toward is not None else 0))
        blade(j, tip, fc, size * young * r.uniform(.82, 1.16), int(r.integers(0, 90)), d)
    return out

# ---------------------------------------------------------------- the fruiting shoot
exec(open((__import__('os').environ['GROVE'] + '/tree/hero.py')).read())

# ---------------------------------------------------------------- the rest of the canopy
def crown(limb, a, b, count, spread, seed, d='far', up=.5, length=(28, 48)):
    r = np.random.default_rng(seed); p = limb[2]
    for i in range(count):
        q = p[int(r.uniform(a, b) * (len(p) - 1))]; g = unit(r.normal(0, 1, 3) * [1, .8, .6] + [0, -.15, up]); l = r.uniform(*length) * spread
        e = q + g * l
        if AVOID(e, q): continue
        side = r.normal(0, .12, 3) * l
        shoot([q, q * .66 + e * .34 + side + [0, 0, -.04 * l], q * .33 + e * .67 + side * .6, e + [0, 0, .06 * l]], [1.0, .75, .55, .36], int(r.integers(6, 10)), seed * 100 + i, .30, d, r.uniform(.95, 1.2), 9.5, name=f'Shoot {seed}-{i}')
CANOPY()
print('leaves', count, 'built', round(time.time() - t0, 1), flush=True)

# ---------------------------------------------------------------- light: low sun ahead on the left, evening sky, warm bounce off the meadow
az = math.atan2(SUN_DIR[1], SUN_DIR[0])
kit.world(sc, A + 'kiara_soft.hdr', float(open((__import__('os').environ['GROVE'] + '/opening/az')).read()) - az, .62, (1., .93, .86))
kit.sun(sc, SUN_DIR, 7., (1, .74, .46), 1.6)
kit.area(sc, 'Meadow bounce', (-30, 20, -95), FOCUS, 150, 26., (1, .80, .52))
kit.area(sc, 'Open sky behind the camera', (40, -140, 110), FOCUS, 190, 62., (.86, .93, 1.))
cam = kit.camera(sc); kit.aim(cam, (0, 0, 0), F * 10, LENS, float(np.array(FOCUS) @ F) - 1.6, APERTURE)
kit.settings(sc, W, H, SPP); sc.cycles.transparent_max_bounces = 16; sc.render.film_transparent = True; sc.render.image_settings.color_mode = 'RGBA'; sc.render.filepath = OUT
t0 = time.time(); bpy.ops.render.render(write_still=True); print('RENDER', round(time.time() - t0, 1))
