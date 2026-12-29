"""One continuous place: first tree, crest, orchard, old tree, bottle. Metres; the walk runs along +Y."""
import sys, math, time, zlib, argparse
sys.path[:0] = [(__import__('os').environ['GROVE'] + '/kit')]; sys.dont_write_bytecode = True
import numpy as np, bpy, bmesh, cv2, kit, fig, grove
from mathutils import Vector, Matrix
from kit import srgb, U
kit.trim = lambda v, bits=9: np.ascontiguousarray(v, np.float32)       # full precision: this world is 400 m long
S = (__import__('os').environ['GROVE'] + '/scan/')
ARGS = sys.argv[1:]
ap = argparse.ArgumentParser(); [ap.add_argument('--' + k, type=t, default=d) for k, t, d in
  (('w', int, 960), ('h', int, 540), ('spp', int, 10), ('out', str, S + 'w_'), ('frames', str, '391'), ('tall', int, 0), ('sun', float, 56), ('sunlamp', float, 16), ('sky', float, 1.25), ('grass', float, 1.), ('seed', int, 4), ('frame', int, 7), ('depth', int, 1), ('bottle', str, 'stand-in'), ('resume', int, 0), ('ctx', str, ''), ('raw', int, 0), ('crop', str, ''), ('pin', int, 0), ('limit', float, 1e9))]
a = ap.parse_args(ARGS); t0 = time.time(); unit = lambda v: np.asarray(v, float) / np.linalg.norm(v)
FR = [int(x) for x in a.frames.split(',')] if ':' not in a.frames else list(range(*[int(x) for x in a.frames.split(':')]))
from walk import pose, OFF, OLD, STONE, BASE, TOP, GONE, SPLIT, path, ground
CTX = [int(x) for x in a.ctx.split(',')] if a.ctx else FR; CAMS = np.array([pose(f, a.tall)[0] for f in CTX]); Y0, Y1 = CAMS[:, 1].min(), CAMS[:, 1].max(); print('walk', FR[0], FR[-1], 'y', Y0.round(1), Y1.round(1))
NEARFIRST = Y0 < 9
if NEARFIRST:
    src = open(S + 'first.py').read().split('# ---------------------------------------------------------------- hilltop meadow from scanned grass')[0]
    sys.argv = ['first.py', '--tx', '.93', '--sun', '56', '--lseed', '20']; ns = {'__name__': 'first'}; exec(src, ns); sc = ns['sc']; FIRST = list(sc.collection.objects)
else: sc = kit.reset(); FIRST = []
sys.argv = [sys.argv[0]] + ARGS
def link(o, c=None): (c or sc.collection).objects.link(o); return o
def bring(name, pick, hi=''):
    with bpy.data.libraries.load(S + f'{name}{hi}/{name}.blend', link=False) as (x, y): y.objects = [n for n in x.objects if pick(n)]
    return [o for o in y.objects if o and o.type == 'MESH']
# ---------------------------------------------------------------- leaves cut from photographs, light enough to plant by the thousand
def leafmat(n, hue, val):
    m, g = kit.material(f'fig leaf {n} {hue}'); uv = g.n('UVMap', _uv_map='uv').outputs[0]
    d = g.n('TexImage', uv, _extension='EXTEND'); d.image = bpy.data.images.load(f'{S}leaf/{n}_diff.png', check_existing=True)
    rnd = g.xyz(g.attr('rnd'))[0]; inst = g.n('ObjectInfo').outputs['Random']
    hs = g.n('HueSaturation', Color=d.outputs[0]); g.put(hs.inputs['Hue'], g.math('ADD', hue - .008, g.math('ADD', g.math('MULTIPLY', rnd, .028), g.math('MULTIPLY', inst, .016)))); g.put(hs.inputs['Saturation'], 1.5); g.put(hs.inputs['Value'], g.math('ADD', val, g.math('MULTIPLY', rnd, .25)))
    top = hs.outputs[0]; back = g.n('NewGeometry').outputs['Backfacing']; pale = g.n('HueSaturation', Color=top); g.put(pale.inputs['Saturation'], .66); g.put(pale.inputs['Value'], 1.15)
    lum = g.n('RGBToBW', d.outputs[0]).outputs[0]; glow = g.mix(.30, g.mix(g.ramp(lum, [(.28, 0.), (.66, 1.)]), srgb('#2f6a08'), srgb('#93b32a')), top)
    p = g.n('BsdfPrincipled'); g.put(p.inputs['Base Color'], g.mix(back, top, pale.outputs[0])); g.put(p.inputs['Roughness'], .52); g.put(p.inputs['Specular IOR Level'], .4)
    g.out(g.n('MixShader', .40, p, g.n('BsdfTranslucent', glow))); return m
LM = [leafmat(n, h_, v_) for n in 'ab' for h_, v_ in ((.488, .56), (.470, .70))]
BL = []
for n in 'ab':
    z = np.load(f'{S}leaf/{n}.npz'); xy, tri, uv = z['xy'], z['tri'], z['uv']; e1, e2 = xy[tri[0, 1]] - xy[tri[0, 0]], xy[tri[0, 2]] - xy[tri[0, 0]]
    if e1[0] * e2[1] - e1[1] * e2[0] < 0: tri = tri[:, ::-1]
    for k in range(5):
        r = np.random.default_rng(k * 7 + ord(n)); x, y = xy.T; rad = np.hypot(x, y)
        zz = (.10 + .12 * r.random()) * np.abs(x) - (.12 + .30 * r.random()) * rad ** 2 + .06 * np.sin(x * r.uniform(5, 9) + r.uniform(0, 6)) * rad + .05 * np.sin(y * r.uniform(5, 8)) * rad
        ob = kit.mesh(f'b{n}{k}', np.stack([x, y, zz], -1) * 100, tri, uv=uv); dm = ob.modifiers.new('d', 'DECIMATE'); dm.ratio = .028 if n == 'a' else .036
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); nv = len(ev.vertices); V = np.empty(nv * 3, np.float32); ev.vertices.foreach_get('co', V); V = V.reshape(-1, 3)
        ev.calc_loop_triangles(); T = np.empty(len(ev.loop_triangles) * 3, np.int32); ev.loop_triangles.foreach_get('vertices', T); L = np.empty(len(T), np.int32); ev.loop_triangles.foreach_get('loops', L)
        U_ = np.empty(len(ev.loops) * 2, np.float32); ev.uv_layers[0].data.foreach_get('uv', U_); vu = np.zeros((nv, 2), np.float32); vu[T] = U_.reshape(-1, 2)[L]
        BL.append((V.copy(), T.reshape(-1, 3).copy(), vu, 'ab'.index(n))); ob.to_mesh_clear(); bpy.data.objects.remove(ob)
print('leaf cage', [len(b[1]) for b in BL][:10])

SUNV = np.array([-.8, .56, .2])
def figtree(scan, pick, voxel, seed, name, size=(.095, .160), hi='', keep=.66, low=.40):
    """A scanned tree with its own small leaves replaced by fig leaves, as one instanceable collection."""
    o = bring(scan, pick, hi)[0]; me = o.data; r = np.random.default_rng(seed); names = [m.name for m in me.materials]; ls_ = [i for i, n in enumerate(names) if 'leaves' in n][0]
    co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); N = len(me.polygons)
    mi = np.empty(N, np.int32); me.polygons.foreach_get('material_index', mi); st = np.empty(N, np.int32); me.polygons.foreach_get('loop_start', st); li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
    pts = co[li[st[mi == ls_]]]; q = np.round(pts / voxel).astype(int); _, f = np.unique(q, axis=0, return_index=True); pts = pts[f]; H_ = co[:, 2].max(); wob = fig.fbm(pts * 1.7, seed + 3, 3); pts = pts[(pts[:, 2] > low * H_ + .16 * wob) & (wob > -.26) & (r.random(len(pts)) < keep)]
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == ls_], context='FACES'); bm.to_mesh(me); bm.free()
    col = bpy.data.collections.new(name); o.matrix_world = Matrix.Identity(4); link(o, col); mid = np.array([*np.median(pts[:, :2], 0), pts[:, 2].min()])
    for s_ in range(2):
        for v_ in range(2):
            sel = pts[(np.arange(len(pts)) % 4) == s_ * 2 + v_]; Vs, Fs, Us, Rs = [], [], [], []; n0 = 0; blades = [b for b in BL if b[3] == s_]
            for p in sel:
                V, T, UV, _ = blades[int(r.integers(len(blades)))]; out = unit((p - mid) * [1, 1, .4] + r.normal(0, .5, 3)); tip = unit(out * [1, 1, .2] + [0, 0, -r.uniform(.5, 1.3)] + r.normal(0, .2, 3)); face = unit(np.array([0, 0, 1.]) + out * .5 + SUNV * r.uniform(-.2, .4) + r.normal(0, .3, 3))
                B = grove.basis(tip, face) * r.uniform(*size); B[:, 0] *= 1 if r.random() < .5 else -1
                Vs.append(V @ B.T + p + r.normal(0, .02, 3)); Fs.append(T + n0); Us.append(UV); Rs.append(np.full(len(V), r.random())); n0 += len(V)
            R_ = np.concatenate(Rs); ob = kit.mesh(f'{name} leaves {s_}{v_}', np.concatenate(Vs) * 100, np.concatenate(Fs), LM[s_ * 2 + v_], uv=np.concatenate(Us), attrs={'rnd': np.stack([R_, R_, R_], -1)}); sc.collection.objects.unlink(ob); col.objects.link(ob)
    print(name, 'leaves', len(pts), 'height', round(float(co[:, 2].max()), 2), 'spread', (co.max(0) - co.min(0)).round(1)); return col

KIND = [figtree('island_tree_02', lambda n: n == 'island_tree_02_LOD0', .105, 1, 'Fig tree A'), figtree('island_tree_01', lambda n: n == 'island_tree_01_LOD1', .125, 2, 'Fig tree B')]
SIZE = [1.0, .72]
# ---------------------------------------------------------------- the land
from numpy import linspace
yy = np.concatenate([linspace(-15.2, 12, 420), linspace(12.1, 60, 300), linspace(60.3, 128, 330), linspace(128.6, 430, 200)]); uu = linspace(-1, 1, 420); Y = np.repeat(yy[:, None], 420, 1)
X = np.sign(uu)[None] * np.abs(uu)[None] ** 1.35 * (6 + .95 * np.maximum(yy, 0) + .9 * np.clip(-yy, 0, 14))[:, None]; Z = ground(X, Y)
m, g = kit.material('ground'); pos = g.n('NewGeometry').outputs['Position']; at = g.xyz(g.attr('way'))
def tx(d, k, sc_, col=False):
    t = g.n('TexImage', g.n('VectorMath', pos, (sc_,) * 3, _operation='MULTIPLY').outputs[0]); t.image = bpy.data.images.load(f'{S}tex/{d}/{k}.jpg', check_existing=True)
    if not col: t.image.colorspace_settings.name = 'Non-Color'
    return t.outputs[0]
nn = g.noise(pos, 3, 5, .65); k_ = g.ramp(g.math('ADD', at[0], g.math('MULTIPLY', g.math('SUBTRACT', nn, .5), .6)), [(.35, 0.), (.65, 1.)])
turf = g.mix(g.ramp(g.noise(pos, .22, 6, .68), [(.36, 0.), (.62, 1.)]), srgb('#6c8432'), srgb('#c2b465')); turf = g.mix(g.ramp(g.noise(pos, 2.4, 6, .75), [(.40, .55), (.62, 0.)]), turf, srgb('#4e6426'))
soil = g.mix(g.math('MULTIPLY', at[1], .9), g.mix(1., tx('dry_ground_rocks', 'diff', .7, True), (.74, .66, .52), 'MULTIPLY'), turf)
c_ = g.mix(k_, soil, g.mix(1., tx('stony_dirt_path', 'diff', .55, True), (1.75, 1.95, 1.95), 'MULTIPLY')); hh = g.mix(k_, tx('dry_ground_rocks', 'disp', .7), tx('stony_dirt_path', 'disp', .55))
b = g.n('BsdfPrincipled'); g.put(b.inputs['Base Color'], c_); g.put(b.inputs['Roughness'], 1.); g.put(b.inputs['Specular IOR Level'], .04); g.put(b.inputs['Normal'], g.n('Bump', Strength=1., Distance=.05, Height=hh)); g.out(b)

wide_ = np.interp(Y, [-4, 0, 80], [.36, .62, 1.55]); wide_ = np.where(Y > 95, np.interp(Y, [95, 112], [1.55, .62]), wide_)
way = np.exp(-((X - path(Y)) / wide_) ** 4) * np.clip((168 - Y) / 80, 0, 1) ** .8 * np.where(Y > 118.5, np.clip((122.5 - Y) / 4, 0, 1), 1); far = np.where(Y > 0, np.clip((Y + 1) / 12, .45, 1), np.clip((Y + 6) / 12, 0, .45)); far = np.where((Y > 92) & (Y < 150), np.interp(np.hypot(X - .3, Y - 119.5), [7, 24], [.42, 1.]), far)
kit.mesh('Hillside', np.stack([X, Y, Z], -1).reshape(-1, 3) * 100, fig.grid_faces(*X.shape), m, attrs={'way': np.stack([way, far, 0 * way], -1).reshape(-1, 3)})
# ---------------------------------------------------------------- orchard rows and the wilder slope beyond (same planting as the approved hill)
r = np.random.default_rng(a.seed); trees = 0; SET = []
def plant(x, y, s, k=None, w=None):
    global trees; k = int(r.integers(2)) if k is None else k; e = bpy.data.objects.new(f'Fig tree {trees:03d}', None); e.instance_type = 'COLLECTION'; e.instance_collection = KIND[k]; e.empty_display_size = .3; trees += 1
    e.matrix_world = Matrix.Translation((x, y, float(ground(x, y)) - .10)) @ Matrix.Rotation(r.uniform(0, 6.28) if w is None else w, 4, 'Z') @ Matrix.Diagonal((s * SIZE[k], s * SIZE[k], s * SIZE[k] * r.uniform(.92, 1.12), 1)); link(e)
for row, y in enumerate(np.arange(19, 96, 6.6)):
    for j in range(-12, 13):
        x = (j - .5) * 6.9 + r.normal(0, .35) + float(path(y)) * .6
        if abs(x) > .72 * y + 9 or r.random() < .05: continue
        lane = np.interp(y, [18, 45, 95], [5.0, 4.0, 3.4])
        if abs(x - float(path(y))) < lane: x = float(path(y)) + (lane + .3) * np.sign(x - float(path(y)))
        if any(np.hypot(x - q[0], y - q[1]) < 3.6 for q in SET): continue
        SET.append((x, y))
        plant(x, y + r.normal(0, .4), r.uniform(1.12, 1.5))
for _ in range(900):
    y = r.uniform(106, 380); x = r.uniform(-.8, .8) * y; go = math.sin(x * .045 + 1.2) * math.sin(y * .038) + r.normal(0, .35) > .12
    if go:
        s_ = r.uniform(.8, 2.2)
        if np.hypot(x - OLD[0], y - OLD[1]) < 13 or (y < 128 and abs(x - float(path(y))) < 7) or (0 < (x - OLD[0]) * -.829 + (y - OLD[1]) * .559 < 62 and abs((x - OLD[0]) * .559 + (y - OLD[1]) * .829) < 5.5): r.integers(2); r.uniform(0, 6.28); r.uniform(.92, 1.12); continue
        plant(x, y, s_)
crest = plant(-3.9, 1.9, 1.25, 0, 4.2)
# ---------------------------------------------------------------- the old tree
if Y1 > 60: BIG = figtree('island_tree_01', lambda n: n == 'island_tree_01_LOD0', .085, 5, 'Old tree', size=(.055, .090), hi='_hi', keep=.80, low=.27); BS = 1.9
else: BIG = KIND[1]; BS = 1.9
e = bpy.data.objects.new('The old tree', None); e.instance_type = 'COLLECTION'; e.instance_collection = BIG; e.matrix_world = Matrix.Translation((*OLD, float(ground(*OLD)) - .16)) @ Matrix.Rotation(math.radians(200), 4, 'Z') @ Matrix.Scale(BS, 4); link(e)
print('trees', trees, round(time.time() - t0, 1), flush=True)
# ---------------------------------------------------------------- scanned grass and flowers, planted by the metre so every part of the walk sees the same ones
def tint(obs, hue, sat, val):
    done = set()
    for o in obs:
        for sl in o.material_slots:
            mm = sl.material
            if mm.name in done: continue
            done.add(mm.name); nt = mm.node_tree
            for nd in [x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED']:
                s0 = nd.inputs['Base Color']
                if s0.is_linked:
                    f0 = s0.links[0].from_socket; h0 = nt.nodes.new('ShaderNodeHueSaturation'); h0.inputs['Hue'].default_value = hue; h0.inputs['Saturation'].default_value = sat; h0.inputs['Value'].default_value = val; nt.links.new(f0, h0.inputs['Color']); nt.links.new(h0.outputs[0], s0)
dry = bring('grass_medium_02', lambda n: n.startswith('grass_medium_02_') and not n.endswith('_geo') and 'nodes' not in n and 'sphere' not in n); green = bring('grass_medium_01', lambda n: n.endswith('_LOD1')); flo = bring('flower_ursinia', lambda n: n.endswith('_LOD1')); wht = bring('flower_heliophila', lambda n: n.endswith('_LOD1'))
tint(dry, .505, 1.30, 4.0); tint(green, .482, 1.05, 2.6); tint(flo, .385, 1.6, .72)
count = 0
# one planting for the whole walk: which blades exist, and how big they are, depends only on where they stand, never on which part is being rendered
ROUTE = np.array([pose(f, 0)[0][:2] for f in range(0, 900, 6)] + [pose(899, 0)[0][:2]]); RY = np.maximum.accumulate(ROUTE[:, 1]); RX = ROUTE[:, 0]; YA, YB = RY[0], RY[-1]
EYE_Y = []; SEEN_Y = [None]
def reach(y):
    if SEEN_Y[0] is None or abs(y - SEEN_Y[0]) > .5:
        SEEN_Y[0] = y
        for s_ in EYE_Y: s_.default_value = float(y)
def strips(kinds, per, lo, hi, tag, drift=None):
    global count; out = []
    for k in range(int(math.floor(max(-15, Y0 - 3.5))), 182):
        q = np.random.default_rng(zlib.crc32(tag.encode()) + k + 100); d = max(0., k - Y1); half = 44 if k > 100 else min(5.5 + .72 * max(0, k - YA), 46); n = int(per * a.grass * 92); x = q.uniform(-46, 46, n) + float(path(k)); y = k + q.random(n); rank = q.random(n); sc_ = q.uniform(lo, hi, n); kd = q.integers(len(kinds), size=n); ro = q.uniform(0, 6.28, n); ti = q.normal(0, .10, n); st_ = q.uniform(.9, 1.25, n)
        near = np.hypot(np.maximum(0, np.abs(x - np.interp(y, RY, RX)) - 1), np.maximum(0, np.maximum(y - YB, YA - y)))
        keep = (rank < np.minimum(1, (11 / np.maximum(near, 1e-3)) ** 1.35)) & (np.abs(x - float(path(k))) < half)
        x, y, rank, sc_, kd, ro, ti, st_, near = (q_[keep] for q_ in (x, y, rank, sc_, kd, ro, ti, st_, near)); dd = np.abs(x - path(y)); ed = np.interp(y, [-4, 0, 14, 40, 96, 112, 119, 121.5], [.30, .60, .70, .95, .95, .60, .50, 0]) * (.75 + .6 * rank)
        ok = ~((dd < ed) | (np.hypot(x - OLD[0], y - OLD[1]) < .85) | (np.hypot(x - STONE[0], y - STONE[1]) < .56))
        if drift is not None: ok &= np.sin(x * .9 + 1) * np.sin(y * .7) >= drift
        along = (x - STONE[0]) * -.829 + (y - STONE[1]) * .559; aside = np.abs((x - STONE[0]) * .559 + (y - STONE[1]) * .829); low_ = np.where(((0 < along) & (along < 9) & (aside < .85)) | (np.hypot(x - .5, y - 119.2) < 1.15) | (np.hypot(x + .6, y - 118.4) < .9), .34, 1.)      # grass the evening sun has to reach over
        s = low_ * sc_ * (.42 + .58 * np.clip((dd - ed) / .8, 0, 1)) * (1 + .020 * near); gz = ground(x, y) - .015; cz, sz_, cx_, sx_ = np.cos(ro), np.sin(ro), np.cos(ti), np.sin(ti); st_ = st_ * s
        count += int(ok.sum()); out.append(np.stack([x, y, gz, ti, 0 * ti, ro, s, s, st_, kd], 1)[ok])
    P = np.concatenate(out)
    for n_ in range(len(kinds)):      # every kind of tuft once, set out on its own list of places
        q = P[P[:, 9] == n_].astype(np.float32); me = bpy.data.meshes.new(f'{tag} places {n_}'); me.vertices.add(len(q)); me.vertices.foreach_set('co', np.ascontiguousarray(q[:, :3]).ravel())
        for nm, c0 in (('rot', 3), ('scl', 6)): at_ = me.attributes.new(nm, 'FLOAT_VECTOR', 'POINT'); at_.data.foreach_set('vector', np.ascontiguousarray(q[:, c0:c0 + 3]).ravel())
        o = link(bpy.data.objects.new(f'{tag} {n_}', me)); ng = bpy.data.node_groups.new(f'{tag} {n_}', 'GeometryNodeTree'); ng.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry'); ng.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry'); N_ = ng.nodes.new; gi, go, ip, oi = N_('NodeGroupInput'), N_('NodeGroupOutput'), N_('GeometryNodeInstanceOnPoints'), N_('GeometryNodeObjectInfo')
        oi.inputs['Object'].default_value = kinds[n_]; oi.inputs['As Instance'].default_value = True; ng.links.new(gi.outputs[0], ip.inputs['Points']); ng.links.new(oi.outputs['Geometry'], ip.inputs['Instance']); ng.links.new(ip.outputs[0], go.inputs[0])
        for nm, so in (('rot', 'Rotation'), ('scl', 'Scale')): na = N_('GeometryNodeInputNamedAttribute'); na.data_type = 'FLOAT_VECTOR'; na.inputs['Name'].default_value = nm; ng.links.new(next(s_ for s_ in na.outputs if s_.enabled and s_.name == 'Attribute'), ip.inputs[so])
        # far meadow stays short and golden, as approved: a tuft rises gently once the camera is about sixty metres away, so nothing ever pops up
        po, sp, cy = N_('GeometryNodeInputPosition'), N_('ShaderNodeSeparateXYZ'), N_('ShaderNodeValue'); cy.outputs[0].default_value = float(Y1); EYE_Y.append(cy.outputs[0]); ng.links.new(po.outputs[0], sp.inputs[0]); df, mr, vm, cp = N_('ShaderNodeMath'), N_('ShaderNodeMapRange'), N_('ShaderNodeVectorMath'), N_('FunctionNodeCompare')
        df.operation = 'SUBTRACT'; ng.links.new(sp.outputs[1], df.inputs[0]); ng.links.new(cy.outputs[0], df.inputs[1]); mr.interpolation_type = 'SMOOTHSTEP'; ng.links.new(df.outputs[0], mr.inputs['Value'])
        for nm, v_ in (('From Min', 54.), ('From Max', 66.), ('To Min', 1.), ('To Max', .02)): mr.inputs[nm].default_value = v_
        vm.operation = 'SCALE'; ng.links.new(ip.inputs['Scale'].links[0].from_socket, vm.inputs[0]); ng.links.new(mr.outputs[0], vm.inputs['Scale']); ng.links.new(vm.outputs[0], ip.inputs['Scale']); cp.data_type = 'FLOAT'; cp.operation = 'LESS_THAN'; ng.links.new(df.outputs[0], cp.inputs[0]); cp.inputs[1].default_value = 65.5; ng.links.new(cp.outputs[0], ip.inputs['Selection'])
        o.modifiers.new('plant', 'NODES').node_group = ng
strips(dry, 21, 1.15, 2.1, 'Dry grass'); strips(green, 9, 1.05, 1.8, 'Green grass'); strips(flo, 4.2, 1.1, 1.9, 'Flowers', -.05); strips(wht, .22, .7, 1.0, 'White flowers', .1)
print('grass', count, round(time.time() - t0, 1), flush=True)
# ---------------------------------------------------------------- the approved first tree, moved into place
for o in FIRST: o.matrix_world = Matrix.Translation(OFF.tolist()) @ o.matrix_world
if NEARFIRST:
    far_ = KIND[1]
    for X_, Y_, s_, w_ in ((-6.4, 10.8, .85, 1.0), (-4.6, 17.5, .80, 3.9)):
        if Y_ < 13: e = bpy.data.objects.new('Grove tree', None); e.instance_type = 'COLLECTION'; e.instance_collection = far_; e.matrix_world = Matrix.Translation((X_ + OFF[0], Y_ + OFF[1], float(ground(X_ + OFF[0], Y_ + OFF[1])) - .08)) @ Matrix.Rotation(w_, 4, 'Z') @ Matrix.Scale(s_, 4); link(e)
exec(open(S + 'props.py').read())
# ---------------------------------------------------------------- light, exactly as approved
im = cv2.imread(S + 'kiara_7_late-afternoon.hdr', -1); l = cv2.GaussianBlur(cv2.resize(im, (2048, 1024), interpolation=cv2.INTER_AREA).mean(2), (0, 0), 2); v0, u0 = np.unravel_index(l.argmax(), l.shape); saz = -(u0 / 2048 - .5) * 2 * math.pi; SEL = 90 - 180 * v0 / 1024
G_, bg = kit.world(sc, S + 'kiara_nosun.hdr', saz - math.radians(90 + a.sun), a.sky)
kit.sun(sc, np.array([-math.sin(math.radians(a.sun)), math.cos(math.radians(a.sun)), math.tan(math.radians(SEL))]), a.sunlamp, (1, .60, .29), 1.8)
cam = kit.camera(sc); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.clip_end = 2000; cam.data.clip_start = .02
kit.settings(sc, a.w, a.h, a.spp); sc.cycles.transparent_max_bounces = 24; sc.cycles.sample_clamp_indirect = 6; sc.render.use_persistent_data = True; sc.render.image_settings.color_depth = '16'
m, g = kit.material('distance'); d_ = g.n('CameraData').outputs['View Distance']; g.out(g.n('Emission', (1, 1, 1, 1), g.math('ADD', .02, g.math('MULTIPLY', .98, g.math('SUBTRACT', 1., g.math('EXPONENT', g.math('MULTIPLY', d_, -1 / 260.)))))))
if a.depth == 2: a.spp = 1
def halton(i, b):
    f, r_ = 1., 0.
    while i > 0: f /= b; r_ += f * (i % b); i //= b
    return r_
if a.raw:      # pure light, nothing cleaned or guessed: one ray through each quarter pixel, with its exact distance; many neighbouring frames are added up afterwards
    import os, OpenEXR
    vl = sc.view_layers[0]; vl.use_pass_z = True; c_ = sc.cycles; c_.samples = a.raw; c_.use_denoising = False; c_.use_adaptive_sampling = False; c_.pixel_filter_type = 'BOX'; c_.filter_width = .01; sc.render.resolution_x, sc.render.resolution_y = a.w * 2, a.h * 2
    r_ = sc.render; r_.image_settings.media_type = 'MULTI_LAYER_IMAGE' if hasattr(r_.image_settings, 'media_type') else None; r_.image_settings.file_format = 'OPEN_EXR_MULTILAYER'; r_.image_settings.color_depth = '32'; r_.image_settings.exr_codec = 'NONE'; r_.use_persistent_data = True; cam.data.dof.use_dof = False
    if COCO is not None:
        T_ = []
        for f in range(798, 900): animate(f); T_.append(np.array(COCO[0].matrix_world))
        np.save(S + 'raw/coconut.npy', np.array(T_, np.float64)); print('coconut track saved', flush=True)
    for f in FR:
        if a.resume and os.path.exists(f'{a.out}{f:03d}.npz'): continue
        if time.time() - t0 > a.limit: print('PAUSED', flush=True); sys.exit()
        t = time.time(); eye, yaw, pitch, lens, sx, sy, *_ = pose(f, a.tall); y_, p_ = math.radians(yaw), math.radians(pitch); fw = np.array([math.sin(y_) * math.cos(p_), math.cos(y_) * math.cos(p_), math.sin(p_)]); jx, jy = halton(f + 1, 2) - .5, halton(f + 1, 3) - .5
        kit.aim(cam, eye * 100, (eye + fw) * 100, lens, 1000, .1); cam.data.dof.use_dof = False; cam.data.shift_x, cam.data.shift_y = sx + jx / (2 * a.w), sy + jy / (2 * a.w); c_.seed = f; animate(f); reach(float(eye[1])); al_ = f < 72 or f >= 690; vl.cycles.denoising_store_passes = al_; tmp = f'{a.out}tmp{os.getpid()}.exr'; r_.filepath = tmp; bpy.ops.render.render(write_still=True); t1 = time.time()
        ch = {k: v for q in OpenEXR.File(tmp, separate_channels=True).parts for k, v in q.channels.items()}; g_ = lambda e: next(np.asarray(v.pixels) for k, v in ch.items() if k.endswith(e)); rgb = np.stack([g_('Combined.' + q) for q in 'RGB'], -1); z = g_('Depth.Z'); ex = dict(a=(np.stack([g_('Denoising Albedo.' + q) for q in 'RGB'], -1).clip(0, 1) * 255 + .5).astype(np.uint8)) if al_ else {}; np.savez(f'{a.out}part{f:03d}.npz', **ex, c=rgb.astype(np.float16), z=z.astype(np.float32), j=np.array([jx, jy])); os.replace(f'{a.out}part{f:03d}.npz', f'{a.out}{f:03d}.npz'); os.remove(tmp); print('RAW', f, round(t1 - t, 1), flush=True)
    sys.exit()
print('built', round(time.time() - t0, 1), 'objects', len(sc.objects), flush=True)
def shoot(depth):
    vl = sc.view_layers[0]; vl.material_override = m if depth else None; bg.inputs[1].default_value = 0 if depth else a.sky; v = sc.view_settings; v.view_transform = 'Raw' if depth else 'AgX'; v.look = 'None' if depth else 'AgX - Punchy'
    sc.cycles.samples = 5 if depth else a.spp; sc.cycles.use_denoising = not depth
for depth in ([2] if a.depth == 2 else [0, 1] if a.depth == 3 else [0, 1, 2] if a.depth else [0]):
    shoot(depth)
    if depth == 2: sc.cycles.samples = 1; sc.cycles.use_adaptive_sampling = False; sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = .01; sc.render.resolution_x, sc.render.resolution_y = a.w * 2, a.h * 2      # one exact distance per quarter pixel, never an average of near and far
    import os
    todo = [f for f in FR if not (a.resume and os.path.exists(f"{a.out}{f:03d}{['.txt', '_d.png', '_z.png'][depth]}"))]
    if a.crop:      # a small patch only, with as many rays as it takes and nothing cleaned
        r_ = sc.render; r_.use_border = True; r_.use_crop_to_border = True; r_.border_min_x, r_.border_min_y, r_.border_max_x, r_.border_max_y = [float(q) for q in a.crop.split(',')]; sc.cycles.use_denoising = False; sc.cycles.use_adaptive_sampling = False
    for f in todo:
        sc.render.use_persistent_data = f != todo[-1]      # let go of this pass's copy of the world before the next pass builds its own
        t = time.time(); eye, yaw, pitch, lens, sx, sy, focus, ap_, ev, hz = pose(f, a.tall); y_, p_ = math.radians(yaw), math.radians(pitch); fw = np.array([math.sin(y_) * math.cos(p_), math.cos(y_) * math.cos(p_), math.sin(p_)])
        kit.aim(cam, eye * 100, (eye + fw) * 100, lens, focus * 100, ap_); cam.data.shift_x, cam.data.shift_y = sx, sy; cam.data.dof.use_dof = depth != 2 and not a.pin; sc.view_settings.exposure = 0 if depth else ev; animate(f); reach(float(eye[1]))
        sc.render.filepath = f"{a.out}{f:03d}{['', '_d', '_z'][depth]}.png"; bpy.ops.render.render(write_still=True)
        if not depth: open(f'{a.out}{f:03d}.txt', 'w').write(str(hz)); print('FRAME', f, round(time.time() - t, 1), flush=True)
