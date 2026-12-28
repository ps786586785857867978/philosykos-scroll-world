import materials as M
exec(open((__import__('os').environ['GROVE'] + '/tree/tree.py')).read().split('# ---------------------------------------------------------------- materials')[1].split('def leafmat')[0].split('mt = dict')[0].replace("A + ", "grove.A + ").replace("{A}", "{grove.A}"))
bark_ = wood('young wood', 'chinese_hackberry_bark', (1.25, 1.16, 1.0), .16, .06, .16); stalk_ = M.stem(); FULL = []
for n_ in 'ab':
    z = np.load(f'{S}leaf/{n_}.npz'); xy, tri, uv = z['xy'], z['tri'], z['uv']; e1, e2 = xy[tri[0, 1]] - xy[tri[0, 0]], xy[tri[0, 2]] - xy[tri[0, 0]]; FULL.append((xy, tri[:, ::-1] if e1[0] * e2[1] - e1[1] * e2[0] < 0 else tri, uv))
def viewer(f):
    eye, yaw, pitch, lens, *_ = pose(f); y, p = math.radians(yaw), math.radians(pitch); fw = np.array([math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p)]); rt = np.array([math.cos(y), -math.sin(y), 0]); up = np.cross(rt, fw); k = 36 / lens / 1600
    return (lambda px, py, d: eye + (fw + rt * (px - 800) * k + up * (450 - py) * k) * d), fw, rt, up
def bigleaf(name, e, gd, stalk, size, tip, face, r, kind=None, bend=1.):
    xy, tri, uv = FULL[int(r.integers(2)) if kind is None else kind]; x, y = xy.T; rad = np.hypot(x, y); zz = bend * (.16 * np.abs(x) - r.uniform(.12, .30) * rad ** 2 + .07 * np.sin(x * 7 + r.uniform(0, 6)) * rad + .05 * np.sin(y * 6 + r.uniform(0, 6)) * rad)
    j = e + unit(gd) * stalk; B = grove.basis(tip, face) * size; B[:, 0] *= 1 if r.random() < .5 else -1; q = np.full(len(x), r.random())
    kit.mesh(name, (np.stack([x, y, zz], -1) @ B.T + j) * 100, tri, LM[(0 if len(xy) > 3000 else 2) + int(r.integers(2))], uv=uv, attrs={'rnd': np.stack([q] * 3, -1)}); t = unit(tip)
    if stalk > .01: grove.tube(name + ' stalk', [e * 100, (e * .5 + j * .5 + [0, 0, .004]) * 100, (j - t * .006) * 100, (j + t * .012) * 100], [.23, .17, .15, .13], stalk_, 12)
def corner():
    """The limb of the tree on the left that reaches over the crest. It leaves that tree's own fork, so it is never seen starting in mid-air."""
    spot, *_ = viewer(218); fr = np.random.default_rng(a.frame); tx, ty = -6.4 + OFF[0], 10.8 + OFF[1]; tz = float(ground(tx, ty)); up_ = lambda x, y, h: np.array([x, y, float(ground(x, y)) + h])
    limb = [np.array([tx + .10, ty + .08, tz + 1.15]), np.array([tx + .55, ty + .65, tz + 2.15]), up_(-3.45, -.55, 2.95), up_(-2.45, .75, 3.10), spot(-900, -420, 1.7)]; twig = limb + [spot(-260, -190, 1.25), spot(-40, -70, 1.12), spot(150, 0, 1.02), spot(330, 34, .98), spot(480, 40, 1.0)]
    grove.tube('Reaching limb', [p * 100 for p in twig], [5.6, 4.3, 3.2, 2.4, 1.6, .98, .80, .62, .42, .06], bark_, 28, knots=.18); wp = grove.leaf_spline(np.array(twig[5:]) * 100, .5) / 100
    for i, t in enumerate(np.linspace(.22, .96, 10)):
        gd = [fr.uniform(-.5, .9), fr.uniform(-.2, .8), fr.uniform(-.25, .5)]; bigleaf(f'Corner leaf {i}', wp[int(t * (len(wp) - 1))], gd, fr.uniform(.05, .09), fr.uniform(.13, .175), np.array(unit(gd)) * [.7, .7, .07] + [fr.uniform(-.2, .5), .1, -fr.uniform(.5, 1.0)], np.array([0, -.55, .75]) + SUNV * .3 + fr.normal(0, .22, 3), fr)
    # side shoots with their own leaves, all the way back to the crown
    q = np.random.default_rng(31); lp = grove.leaf_spline(np.array(twig[:7]) * 100, 2.) / 100; n = len(lp)
    for i, t in enumerate(np.linspace(.20, .90, 13)):
        o = lp[int(t * (n - 1))]; along = unit(lp[min(n - 1, int(t * (n - 1)) + 4)] - o); side = np.cross(along, [0, 0, 1.]) * (1 if i % 2 else -1); d = unit(along * .55 + side * q.uniform(.4, .9) + np.array([0, 0, q.uniform(.05, .75)])); L = q.uniform(.35, .75) * (1 - .45 * max(0, t - .6) / .3); sh = [o, o + d * L * .5 + [0, 0, .04], o + d * L + [0, 0, -.03 - .10 * q.random()]]
        grove.tube(f'Side shoot {i}', [p * 100 for p in sh], [1.05 - .4 * t, .62, .12], bark_, 14, knots=.15); sp = grove.leaf_spline(np.array(sh) * 100, 1.) / 100
        for k_, u in enumerate(np.linspace(.30, 1., 6)):
            e = sp[int(u * (len(sp) - 1))]; gd = unit(d * .5 + q.normal(0, .55, 3) + [0, 0, .35]); bigleaf(f'Limb leaf {i}-{k_}', e, gd, q.uniform(.05, .10), q.uniform(.13, .19), np.array(gd) * [.8, .8, .1] + [0, 0, -q.uniform(.35, 1.)], np.array([0, -.35, .85]) + SUNV * .35 + q.normal(0, .25, 3), q)
if Y0 < 14: corner()

mt = dict(skin=M.skin(.12, .45, 1.55), flesh=M.flesh(), blossoms=M.blossoms(), water=M.water(), stem=stalk_)
fig.HEIGHT = 6.2; fig.PROFILE_R = np.array([.27, .31, .40, .58, .88, 1.36, 1.80, 2.02, 2.02, 1.74, 1.32, .82, .41, .0]); fig.radius0 = fig._spline(); fig.RIBS = .42
def sap():
    """Stop 3: a leaf stalk has snapped off and the milk is gathering on the break."""
    spot, fw, rt, up = viewer(391); r = np.random.default_rng(6); near = min((q for q in SET if q[0] > float(path(q[1])) and 46 < q[1] < 56), key=lambda q: q[1]); root = np.array([near[0], near[1], float(ground(*near)) + 2.7])
    P = [root, root * .55 + spot(2300, -140, 1.4) * .45, spot(2100, -90, 1.15), spot(1700, 95, .80), spot(1440, 200, .62), spot(1270, 262, .53), spot(1130, 283, .485), spot(1035, 262, .475), spot(985, 228, .48)]
    grove.tube('Orchard shoot', [p * 100 for p in P], [2.6, 1.8, 1.35, 1.02, .84, .74, .66, .56, .10], bark_, 30, knots=.20); wp = grove.leaf_spline(np.array(P[3:]) * 100, .4) / 100; at_ = lambda t: wp[int(t * (len(wp) - 1))]
    # the snapped stalk and its drop
    e = at_(.865); end = spot(985, 474, .452); d = unit(end - e); grove.tube('Snapped stalk', [e * 100, (e * .5 + end * .5 + rt * .003) * 100, end * 100], [.27, .205, .215], stalk_, 24)
    mk, g = kit.material('fig milk'); p = g.n('BsdfPrincipled', _subsurface_method='RANDOM_WALK'); g.put(p.inputs['Base Color'], (.74, .71, .62, 1)); g.put(p.inputs['Roughness'], .06); g.put(p.inputs['Subsurface Weight'], .55); g.put(p.inputs['Subsurface Radius'], (1, .9, .7)); g.put(p.inputs['Subsurface Scale'], .002); g.put(p.inputs['Coat Weight'], .6); g.put(p.inputs['Coat Roughness'], .03); g.out(p)
    t = np.linspace(0, 1, 34); an = np.linspace(0, 2 * math.pi, 33); rr = np.array([float(grove.pchip([0, .10, .30, .48, .68, .86, .96, 1.], np.array([.215, .245, .285, .315, .315, .235, .13, 0.])[:, None], float(q))[0]) for q in t])
    c = end * 100 + np.outer(np.clip(.12 - t * .4, 0, 1), -d) - np.outer((t * .72 - .06), [0, 0, 1.]); V = c[:, None] + np.stack([np.cos(an), np.sin(an), 0 * an], -1)[None] * rr[:, None, None]; kit.mesh('Drop of milk', V.reshape(-1, 3), fig.grid_faces(34, 33), mk)
    # one ripe fruit, split by its own weight
    h = at_(.715); top = (h + up * -.0165 + fw * -.004) * 100; f = grove.Fig('Split fig', top, turn=math.radians(38), tilt=(.05, .04), size=1.10, mats=mt, seed=5, flowers=1900, dew=26); f.open(.44, (1.3, .55, .5, 1.25))
    grove.tube('Split fig stalk', [h * 100, h * 60 + top * .4, top + [0, 0, .3], top + [0, 0, -.12]], [.36, .27, .27, .31], stalk_, 20)
    for i, (t_, g_, tip, sz) in enumerate([(.985, (-.5, .3, .6), (-.8, .2, -.35), .10), (.90, (.1, .5, .9), (-.2, .5, .75), .135), (.58, (.4, .6, .8), (.35, .5, .7), .15), (.44, (-.2, .7, .9), (-.35, .6, .6), .15), (.33, (.6, .2, .6), (.8, .1, -.5), .155), (.22, (.2, .6, .9), (.1, .5, .8), .15), (.12, (.7, .1, .3), (.6, .1, -.8), .16)]):
        W_ = lambda v: rt * v[0] + np.array([math.sin(0), 1., 0]) * v[1] + np.array([0, 0, 1.]) * v[2]
        bigleaf(f'Orchard leaf {i}', at_(t_), W_(g_), .07 if i else .045, sz, W_(tip), np.array([0, -.35, .85]) + SUNV * .4 + r.normal(0, .15, 3), r)
# the broken shoot is gone: nothing hangs in the alley

RIPE = None
def ripening():
    """The opening fig ripens on its own tree: colour comes in along the ribs from the eye upwards, and the fruit swells and hangs a little lower."""
    global RIPE
    m, g = kit.material('ripening skin'); nt = m.node_tree; age = nt.nodes.new('ShaderNodeValue'); age.name = 'age'; A_ = age.outputs[0]
    rest = g.attr('rest'); phi, t, _ = g.xyz(g.attr('pt')); ring = g.n('CombineXYZ', g.math('COSINE', phi), g.math('SINE', phi), g.math('MULTIPLY', t, .22)).outputs[0]
    streak = g.noise(ring, 13, 6, .62, .05); fine = g.noise(ring, 46, 5, .6, .1); patch = g.noise(rest, .75, 4, .55, .1); mott = g.noise(rest, 2.6, 5, .6, .3)
    r0 = g.math('ADD', g.math('ADD', t, g.math('MULTIPLY', g.math('SUBTRACT', streak, .5), .34)), g.math('MULTIPLY', g.math('SUBTRACT', patch, .5), .22))
    ripe = g.ramp(r0, [(.02, srgb('#8d9a45')), (.12, srgb('#87823d')), (.22, srgb('#7a4a40')), (.36, srgb('#5a2140')), (.58, srgb('#381535')), (.80, srgb('#2a102c')), (.98, srgb('#4b1b30'))])
    red = g.ramp(g.math('MULTIPLY', streak, g.math('ADD', mott, .45)), [(.40, 0.), (.66, 1.)]); ripe = g.mix(g.math('MULTIPLY', red, .55 * .45), ripe, srgb('#7d2a45')); ripe = g.mix(g.math('MULTIPLY', g.ramp(fine, [(.30, 1.), (.52, 0.)]), .45 * .45), ripe, srgb('#1d0b22'))
    green = g.mix(g.ramp(patch, [(.32, 0.), (.70, 1.)]), srgb('#3f6321'), srgb('#5c7d30')); green = g.mix(g.ramp(streak, [(.46, 0.), (.74, .40)]), green, srgb('#7d9845')); green = g.mix(g.ramp(fine, [(.30, .30), (.50, 0.)]), green, srgb('#34541c')); green = g.mix(g.ramp(t, [(.04, .35), (.28, 0.)]), green, srgb('#7f9c48'))
    # where the colour has arrived: lower and sunnier parts first, breaking up along the ribs
    front = g.math('ADD', g.math('ADD', g.math('MULTIPLY', t, .55), g.math('MULTIPLY', streak, .60)), g.math('MULTIPLY', patch, .45)); lead = g.math('ADD', front, g.math('SUBTRACT', g.math('MULTIPLY', A_, 1.75), 1.45))
    blush = g.mix(g.ramp(streak, [(.4, 0.), (.6, 1.)]), srgb('#8b6a3a'), srgb('#8a4550')); mid = g.mix(g.ramp(lead, [(.02, 0.), (.22, 1.)]), green, blush); base = g.mix(g.ramp(lead, [(.16, 0.), (.52, 1.)]), mid, ripe)
    spots = g.math('LESS_THAN', g.voronoi(g.scale(rest, (1, 1, .62)), 6.4), g.math('MULTIPLY', g.noise(rest, 3.3, 2), .115)); base = g.mix(g.math('MULTIPLY', spots, .5), base, g.mix(A_, srgb('#c3cf90'), srgb('#c9a988')))
    bloom = g.math('MULTIPLY', g.math('MULTIPLY', g.ramp(g.noise(g.scale(rest, (1, 1, .55)), 1.3, 7, .68, .12), [(.40, 0.), (.64, 1.)]), g.ramp(t, [(.10, 0.), (.38, 1.)])), .12); base = g.mix(bloom, base, srgb('#a49bc4'))
    h = g.math('ADD', g.math('ADD', g.math('MULTIPLY', streak, .55), g.math('MULTIPLY', fine, .30)), g.math('MULTIPLY', spots, .10)); bump = g.n('Bump', Strength=.62 * .64, Distance=.055 * U, Height=h); base = g.mix(1., base, g.mix(A_, (1.12, 1.12, 1.12), (1.55, 1.395, 1.519)), 'MULTIPLY')
    p = g.n('BsdfPrincipled', _subsurface_method='RANDOM_WALK'); g.put(p.inputs['Base Color'], base); g.put(p.inputs['Roughness'], g.math('ADD', g.math('SUBTRACT', .58, g.math('MULTIPLY', A_, .15)), g.math('MULTIPLY', bloom, .9))); g.put(p.inputs['Normal'], bump); g.put(p.inputs['Specular IOR Level'], .42); g.put(p.inputs['Sheen Weight'], .03); g.put(p.inputs['Sheen Tint'], (*srgb('#b9aee0'), 1)); g.put(p.inputs['Sheen Roughness'], .4); g.put(p.inputs['Subsurface Weight'], .22); g.put(p.inputs['Subsurface Radius'], (1.0, .28, .22)); g.put(p.inputs['Subsurface Scale'], .22 * U); g.out(p)
    for o in [o for o in bpy.data.objects if o.name.startswith('Ripe fig') and o.type == 'MESH' and 'stalk' not in o.name]: bpy.data.objects.remove(o)
    top = np.array(ns['FIGTOP'], float) + np.array(OFF, float) * 100; f = grove.Fig('Ripe fig', top, turn=math.radians(TURN), tilt=(.05, .05), size=1.30, mats=dict(mt, skin=m), seed=3, flowers=1900, dew=34); RIPE = (A_, f); print('ripening fig at', top.round(1))
TURN = 38
def lone_leaf():
    # one curled pale leaf beside the trunk reads as a second, unripe fig now that the fig starts out green
    spot, fw, rt, up = viewer(0); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); eye = np.array(pose(0)[0])
    for px_, py_ in ((1268, 560), (1262, 600), (1280, 585)):
        d = unit(spot(px_, py_, 1.) - eye); ok, loc, n_, i_, ob, M_ = sc.ray_cast(dg, eye.tolist(), d.tolist()); print('beside the trunk', px_, py_, ob.name if ok else None, round(float(np.linalg.norm(np.array(loc) - eye)), 2))
        if ok and ob.name.startswith('Leaf ') and 'stalk' not in ob.name:
            for n in (ob.name, ob.name.replace('Leaf ', 'Leaf stalk ')):
                if n in bpy.data.objects: bpy.data.objects[n].hide_render = bpy.data.objects[n].hide_viewport = True
            bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get()
if NEARFIRST: ripening(); lone_leaf()
_go = np.array([pose(q)[0] for q in range(0, 61)]); _go = np.r_[0, np.cumsum(np.linalg.norm(np.diff(_go, axis=0), axis=1))]
def gone(f): return float(np.interp(f, range(0, 61), _go / _go[56]))      # how far the camera has set off: 0 at rest, 1 as it goes past the fig
def smooth(x): x = float(np.clip(x, 0, 1)); return x * x * (3 - 2 * x)
def age_at(f): return smooth((gone(f) - .06) / .62)      # nothing happens before the camera leaves; then it colours
def split_at(f): return .40 * smooth((gone(f) - .48) / .50)      # and once ripe it opens, while the camera goes by

COCO = None
def still_life():
    global COCO
    ro = bring('namaqualand_boulder_05', lambda n: True, '_hi'); ro = max(ro, key=lambda o: len(o.data.vertices)); link(ro); n = len(ro.data.vertices); co = np.empty(n * 3, np.float32); ro.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); ext = co.max(0) - co.min(0); k = .98 / ext[:2].max(); print('stone', n, ext.round(2))
    k *= 1.22; M0 = np.array(Matrix.Rotation(2.1, 4, 'Z') @ Matrix.Diagonal((k, k, k * 1.34, 1)) @ Matrix.Translation((-(co.max(0) + co.min(0)) / 2).tolist())); v = co @ M0[:3, :3].T + M0[:3, 3]
    # The scanned boulder gives the shape. Its own coarse facets are replaced by a dense skin that carries a photographed limestone face.
    ro.matrix_world = Matrix.Identity(4); ro.data.vertices.foreach_set('co', v.astype(np.float32).ravel()); ro.data.update(); ro.modifiers.clear()
    q_ = ro.modifiers.new('r', 'REMESH'); q_.mode = 'VOXEL'; q_.voxel_size = .016; q_ = ro.modifiers.new('s', 'SMOOTH'); q_.factor = .5; q_.iterations = 26; q_ = ro.modifiers.new('d', 'SUBSURF'); q_.levels = q_.render_levels = 2
    bpy.context.view_layer.update(); ev_ = ro.evaluated_get(bpy.context.evaluated_depsgraph_get()); me_ = ev_.to_mesh(); n = len(me_.vertices); v = np.empty(n * 3, np.float32); me_.vertices.foreach_get('co', v); v = v.reshape(-1, 3).astype(np.float64); fc = np.empty(len(me_.loops), np.int32); me_.loops.foreach_get('vertex_index', fc); fc = fc.reshape(-1, 4); ev_.to_mesh_clear(); bpy.data.objects.remove(ro); print('stone skin', n, v.min(0).round(2), v.max(0).round(2))
    def normals(v): a_ = np.cross(v[fc[:, 2]] - v[fc[:, 0]], v[fc[:, 3]] - v[fc[:, 1]]); N_ = np.zeros_like(v); [np.add.at(N_, fc[:, i], a_) for i in range(4)]; return N_ / np.maximum(np.linalg.norm(N_, axis=1, keepdims=True), 1e-12)
    nm = normals(v); up0 = nm[:, 2].copy(); bot = v[:, 2].min(); r0 = np.hypot(v[:, 0], v[:, 1]); mid = (nm[:, 2] > .5) & (r0 < .10); seat_ = float(np.median(v[mid, 2])); top_h = seat_ - bot
    w_ = np.clip(1 - (r0 - .19) / .36, 0, 1); w_ = w_ * w_ * (3 - 2 * w_); dep = np.clip((v[:, 2] - bot) / top_h, 0, 1.3) ** 1.5 * np.clip(nm[:, 2] * 1.6 + .2, 0, 1)
    v[:, 2] += (np.minimum(v[:, 2], seat_ + .02) * (1 - w_) + seat_ * w_ - v[:, 2]) * np.clip(dep, 0, 1); nm = normals(v)
    TILE = .85; rest_ = v / TILE + [.13, .41, .27]; tw = np.abs(nm) ** 5; tw /= tw.sum(1, keepdims=True); CO = np.load(S + 'rock/coarse.npy'); sz = CO.shape[0]
    def samp(u, w): return cv2.remap(np.pad(CO, 2, mode='wrap'), ((u % 1) * sz + 1.5).astype(np.float32).reshape(-1, 1)[:, :], (((1 - w) % 1) * sz + 1.5).astype(np.float32).reshape(-1, 1), cv2.INTER_LINEAR)[:, 0]
    def tri(f): return np.concatenate([sum(tw[i:i + 30000, k_] * f(rest_[i:i + 30000, a_], rest_[i:i + 30000, b_]) for k_, (a_, b_) in enumerate(((1, 2), (0, 2), (0, 1)))) for i in range(0, n, 30000)])
    hgt_ = tri(samp) - .52; r0 = np.hypot(v[:, 0], v[:, 1]); flat = np.clip((r0 - .20) / .30, 0, 1); flat = np.where(nm[:, 2] > .4, flat * flat * (3 - 2 * flat), 1.); v += nm * (hgt_ * (.012 + .078 * flat))[:, None]
    lift = v[:, 2] - seat_; v[:, 2] = np.where((lift > .004) & (r0 < .62), seat_ + .004 + (lift - .004) * .25, v[:, 2]); v += [STONE[0], STONE[1], BASE + TOP - seat_]
    ms, g = kit.material('limestone'); at_r = g.n('Attribute', _attribute_name='rest').outputs['Vector']; at_w = g.n('SeparateXYZ', g.n('Attribute', _attribute_name='tw').outputs['Vector']); sp_ = g.n('SeparateXYZ', at_r)
    def look(name, data):
        out = None
        for k_, (a_, b_) in enumerate(((1, 2), (0, 2), (0, 1))):
            t = g.n('TexImage', g.n('CombineXYZ', sp_.outputs[a_], sp_.outputs[b_], 0.).outputs[0]); t.image = bpy.data.images.load(S + 'rock/' + name, check_existing=True)
            if data: t.image.colorspace_settings.name = 'Non-Color'
            t = g.n('VectorMath', t.outputs[0], _operation='SCALE'); g.nt.links.new(at_w.outputs[k_], t.inputs['Scale']) if hasattr(g, 'nt') else g.put(t.inputs['Scale'], at_w.outputs[k_]); out = t.outputs[0] if out is None else g.n('VectorMath', out, t.outputs[0], _operation='ADD').outputs[0]
        return out
    pb = g.n('BsdfPrincipled'); hs = g.n('HueSaturation'); g.put(hs.inputs['Color'], look('diff.jpg', 0)); g.put(hs.inputs['Value'], .70); g.put(hs.inputs['Saturation'], 1.05); g.put(pb.inputs['Base Color'], hs.outputs[0]); g.put(pb.inputs['Roughness'], .82); g.put(pb.inputs['Normal'], g.n('Bump', Strength=1., Distance=.017, Height=g.n('SeparateXYZ', look('fine.png', 1)).outputs[0])); g.out(pb)
    kit.mesh('Limestone', v * 100, fc, ms, attrs={'rest': rest_, 'tw': tw})
    res = .005; N = 240; H = np.full((N, N), -99.); ix = np.round((v[:, 0] - STONE[0]) / res).astype(int) + N // 2; iy = np.round((v[:, 1] - STONE[1]) / res).astype(int) + N // 2; ok = (ix >= 0) & (ix < N) & (iy >= 0) & (iy < N); np.maximum.at(H, (iy[ok], ix[ok]), v[ok, 2])
    for _ in range(14): H = np.where(H < -50, cv2.dilate(H, np.ones((3, 3))), H)
    H = cv2.GaussianBlur(H.astype(np.float32), (0, 0), 1.0); hgt = lambda x, y: float(H[int(np.clip(round((y - STONE[1]) / res) + N // 2, 0, N - 1)), int(np.clip(round((x - STONE[0]) / res) + N // 2, 0, N - 1))])
    eye, yaw, *_ = pose(899); yw = math.radians(31.); fw = np.array([math.sin(yw), math.cos(yw)]); rt = np.array([math.cos(yw), -math.sin(yw)]); c = STONE; z = BASE + TOP; tilt = .004
    for ob in grove.stand_in_bottle(grove.A + 'label_standin.png'): ob.name = 'Bottle ' + ob.name; ob.matrix_world = Matrix.Translation((c[0], c[1], z - .35 * tilt)) @ Matrix.Rotation(-yw + .10, 4, 'Z')
    top_ = v[v[:, 2] > BASE + TOP - .30]; seat = lambda q: float(np.max(top_[np.hypot(top_[:, 0] - q[0], top_[:, 1] - q[1]) < .016, 2], initial=BASE + TOP - .30))
    G = lambda x, y, reach=0: seat((x / 100, y / 100)) * 100
    p = (c + rt * .100 - fw * .004) * 100; f = grove.Fig('Open fig by the bottle', (0, 0, 0), size=1.0, mats=mt, seed=14, dew=18, flowers=1700); grove.settle(f, grove.rot((0, 0, 1), -yw + .30) @ grove.rot((1, 0, 0), math.radians(-64)) @ grove.rot((0, 0, 1), math.radians(45)), p, G, .50); f.open(.50)
    r = np.random.default_rng(3); q = c + rt * .040 - fw * .088; bigleaf('Leaf on the stone', np.array([*q, BASE + TOP + .008]), (0, 0, 1), .001, .100, np.array([*(rt * .90 - fw * .43), .0]), np.array([*(-fw * .10), 1.]), r, 0, .28)
    # the coconut: husk fibres laid round a slightly pointed shell
    nu, nv = 120, 90; u_ = np.linspace(0, 2 * math.pi, nu + 1); t_ = np.linspace(0, math.pi, nv); TT, UU = np.meshgrid(t_, u_, indexing='ij'); d = np.stack([np.sin(TT) * np.cos(UU), np.sin(TT) * np.sin(UU), np.cos(TT)], -1); rad = 5.3 * (1 + .035 * fig.fbm(d * 2.2, 3, 4) + .02 * np.cos(3 * UU) * np.sin(TT)); V = d * rad[..., None] * [1, 1, 1.10]
    mk, g = kit.material('coconut'); cc = g.attr('rest'); n1 = g.noise(g.scale(cc, (1.9, 1.9, .16)), 3.0, 8, .74, .25); n2 = g.noise(cc, .7, 4, .6); col = g.ramp(n1, [(.26, srgb('#24140c')), (.44, srgb('#4b2f1c')), (.62, srgb('#74512f')), (.84, srgb('#a88a60'))]); col = g.mix(g.ramp(n2, [(.4, 0.), (.7, .5)]), col, srgb('#33200f')); pb = g.n('BsdfPrincipled'); g.put(pb.inputs['Base Color'], col); g.put(pb.inputs['Roughness'], .86); g.put(pb.inputs['Normal'], g.n('Bump', Strength=1., Distance=.0045, Height=n1)); g.out(pb)
    straw, g = kit.material('husk fibre'); pf = g.n('BsdfPrincipled'); g.put(pf.inputs['Base Color'], g.ramp(g.noise(g.attr('rest'), 1.6, 3), [(.3, srgb('#4a3019')), (.6, srgb('#8a6a42')), (.8, srgb('#b89a6c'))])); g.put(pf.inputs['Roughness'], .7); g.out(g.n('MixShader', .25, pf, g.n('BsdfTranslucent', (.45, .30, .15, 1))))
    shell = kit.mesh('Coconut', V.reshape(-1, 3), fig.grid_faces(nv, nu + 1), mk, attrs={'rest': V.reshape(-1, 3)}); m_ = 9000; th = np.arccos(r.uniform(-.97, .97, m_)); ph = r.uniform(0, 6.283, m_); L = r.uniform(.8, 4.2, m_) / 5.5; dr = r.normal(0, .20, m_); lift = r.uniform(.01, .55, m_) * r.random(m_) ** 2.4; S_ = np.linspace(0, 1, 5); FV = []
    for s_ in S_:
        T_ = th + L * s_; P_ = ph + dr * L * s_ / np.maximum(.2, np.sin(th)); dd = np.stack([np.sin(T_) * np.cos(P_), np.sin(T_) * np.sin(P_), np.cos(T_)], -1); o = dd * (5.36 + lift * s_ ** 1.5 * 1.6)[:, None] * [1, 1, 1.10]; wd = r.uniform(.008, .022, m_)[:, None] * (1 - s_ * .8); side = np.stack([-np.sin(P_), np.cos(P_), 0 * P_], -1); FV += [o - side * wd, o + side * wd]
    FV = np.stack(FV, 1); b_ = np.array([[0, 1, 3, 2], [2, 3, 5, 4], [4, 5, 7, 6], [6, 7, 9, 8]]); fib = kit.mesh('Coconut fibres', FV.reshape(-1, 3), (b_[None] + np.arange(m_)[:, None, None] * 10).reshape(-1, 4), straw, attrs={'rest': FV.reshape(-1, 3)})
    COCO = (shell, fib, c, rt, fw, seat); print('seat', round(seat(c + rt * -.128 + fw * .03) - BASE, 3), round(seat(c) - BASE, 3))
if Y1 > 100: still_life()
def animate(f):
    if RIPE is not None:
        A_, fg, = RIPE; q = age_at(f); A_.default_value = q; fg.size = 1.30 * (.80 + .20 * q); fg.now = None; fg.open(split_at(f), (1.3, .55, .5, 1.25))
    if COCO is None: return
    # It comes from well outside the picture, so neither it nor its long evening shadow ever pops into view, then slows to rest.
    shell, fib, c, rt, fw, hgt = COCO; t = float(np.clip((f - 798) / 66, 0, 1)); x = -.128 - .87 * (1 - t) ** 2.2; shell.hide_render = fib.hide_render = f < 798; R_ = .054; p = c + rt * x + fw * (.030 + .02 * (1 - t)); g_ = c + rt * max(x, -.30) + fw * .03; z = np.mean([hgt(g_ + rt * o) for o in (-.03, -.015, 0, .015, .03)]); roll = (x + .128) / R_
    m = Matrix.Translation((p[0], p[1], z + R_ - .003)) @ Matrix.Rotation(-math.atan2(rt[1], rt[0]) * -1, 4, 'Z') @ Matrix.Rotation(roll, 4, 'Y') @ Matrix.Rotation(1.15, 4, 'X') @ Matrix.Rotation(.5, 4, 'Z')
    shell.matrix_world = m; fib.matrix_world = m
