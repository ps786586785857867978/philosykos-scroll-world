"""Cycles materials. Colours are measured by eye against photographs of ripe Ficus carica."""
import bpy
from kit import material, srgb, U


def skin(wax=.30, stripe=1., lift=1.):
    m, g = material('skin')
    rest = g.attr('rest')
    pt = g.attr('pt')                     # phi, t, q
    phi, t, _ = g.xyz(pt)
    # Stretched coordinates: streaks run from stem to eye
    ring = g.n('CombineXYZ', g.math('COSINE', phi), g.math('SINE', phi), g.math('MULTIPLY', t, .22)).outputs[0]
    streak = g.noise(ring, 13, 6, .62, .05)
    fine = g.noise(ring, 46, 5, .6, .1)
    patch = g.noise(rest, .75, 4, .55, .1)
    mott = g.noise(rest, 2.6, 5, .6, .3)

    ripeness = g.math('ADD', t, g.math('MULTIPLY', g.math('SUBTRACT', streak, .5), .34))
    ripeness = g.math('ADD', ripeness, g.math('MULTIPLY', g.math('SUBTRACT', patch, .5), .22))
    base = g.ramp(ripeness, [
        (.02, srgb('#8d9a45')), (.12, srgb('#87823d')), (.22, srgb('#7a4a40')),
        (.36, srgb('#5a2140')), (.58, srgb('#381535')), (.80, srgb('#2a102c')), (.98, srgb('#4b1b30'))])
    red = g.ramp(g.math('MULTIPLY', streak, g.math('ADD', mott, .45)), [(.40, 0.), (.66, 1.)])
    base = g.mix(g.math('MULTIPLY', red, .55 * stripe), base, srgb('#7d2a45'))
    dark = g.ramp(fine, [(.30, 1.), (.52, 0.)])
    base = g.mix(g.math('MULTIPLY', dark, .45 * stripe), base, srgb('#1d0b22'))

    # Waxy bloom, thumbed off in places
    wipe = g.noise(g.scale(rest, (1, 1, .55)), 1.3, 7, .68, .12)
    bloom = g.ramp(wipe, [(.40, 0.), (.64, 1.)])
    bloom = g.math('MULTIPLY', bloom, g.ramp(g.noise(rest, 24, 4, .7), [(.25, .35), (.7, 1.)]))
    bloom = g.math('MULTIPLY', bloom, g.ramp(t, [(.10, 0.), (.38, 1.)]))
    bloom = g.math('MULTIPLY', bloom, wax)
    base = g.mix(bloom, base, srgb('#a49bc4'))

    # Lenticels and the pale stretch marks of a ripe coat
    spots = g.voronoi(g.scale(rest, (1, 1, .62)), 6.4)
    size = g.math('MULTIPLY', g.noise(rest, 3.3, 2), .115)
    spots = g.math('LESS_THAN', spots, size)
    base = g.mix(g.math('MULTIPLY', spots, .62), base, srgb('#c9a988'))
    crack = g.noise(ring, 20, 3, .5, .9)
    crack = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', crack, .5)), [(.0, 1.), (.011, 0.)])
    crack = g.math('MULTIPLY', crack, g.ramp(g.noise(rest, 1.7, 2), [(.53, 0.), (.66, 1.)]))
    crack = g.math('MULTIPLY', crack, g.ramp(t, [(.25, 0.), (.5, 1.)]))
    base = g.mix(g.math('MULTIPLY', crack, .75), base, srgb('#c79a78'))

    h = g.math('ADD', g.math('MULTIPLY', streak, .55), g.math('MULTIPLY', fine, .30))
    h = g.math('ADD', h, g.math('MULTIPLY', spots, .10))
    h = g.math('SUBTRACT', h, g.math('MULTIPLY', crack, .22))
    h = g.math('ADD', h, g.math('MULTIPLY', g.noise(rest, 38, 3, .6), .07))
    bump = g.n('Bump', Strength=.62 * (.35 + .65 * stripe), Distance=.055 * U, Height=h)
    if lift != 1: base = g.mix(1., base, (1.0 * lift, .90 * lift, .98 * lift), 'MULTIPLY')
    rough = g.math('ADD', .34 + .16 * (1 - stripe), g.math('MULTIPLY', bloom, .9))
    p = g.n('BsdfPrincipled', _subsurface_method='RANDOM_WALK')
    g.put(p.inputs['Base Color'], base)
    g.put(p.inputs['Roughness'], rough)
    g.put(p.inputs['Normal'], bump)
    g.put(p.inputs['Specular IOR Level'], .42)
    g.put(p.inputs['Sheen Weight'], .16 if lift == 1 else .03)
    g.put(p.inputs['Sheen Tint'], (*srgb('#b9aee0'), 1))
    g.put(p.inputs['Sheen Roughness'], .4)
    g.put(p.inputs['Subsurface Weight'], .22)
    g.put(p.inputs['Subsurface Radius'], (1.0, .28, .22))
    g.put(p.inputs['Subsurface Scale'], .22 * U)
    g.out(p)
    return m


def flesh():
    m, g = material('flesh')
    rest = g.attr('rest')
    phi, t, q = g.xyz(g.attr('pt'))
    w = g.noise(rest, 2.2, 4, .6)
    f = g.noise(g.scale(rest, (1, 1, .5)), 11, 5, .6, .4)
    e = g.math('ADD', q, g.math('MULTIPLY', g.math('SUBTRACT', w, .5), .10))
    e = g.math('ADD', e, g.math('MULTIPLY', g.math('SUBTRACT', f, .5), .07))
    col = g.ramp(e, [
        (.0, srgb('#6e1119')), (.42, srgb('#a11f26')), (.63, srgb('#c23c38')), (.71, srgb('#e08d74')),
        (.77, srgb('#f2dcb8')), (.90, srgb('#f4ecd0')), (.965, srgb('#dfe0a6')), (.985, srgb('#6a3a4a'))])
    # The neck is all pith
    col = g.mix(g.ramp(t, [(.16, 1.), (.30, 0.)]), col, srgb('#eadfae'))
    fib = g.noise(g.scale(rest, (1, 1, .16)), 24, 4, .6, .5)
    col = g.mix(g.ramp(fib, [(.45, 0.), (.7, .28)]), col, srgb('#b88a5a'), 'MULTIPLY')
    h = g.math('ADD', g.math('MULTIPLY', f, .6), g.math('MULTIPLY', fib, .5))
    bump = g.n('Bump', Strength=.55, Distance=.06 * U, Height=h)
    wet = g.ramp(e, [(.55, .30), (.80, .45)])
    p = g.n('BsdfPrincipled', _subsurface_method='RANDOM_WALK')
    g.put(p.inputs['Base Color'], col)
    g.put(p.inputs['Roughness'], wet)
    g.put(p.inputs['Normal'], bump)
    g.put(p.inputs['Subsurface Weight'], .75)
    g.put(p.inputs['Subsurface Radius'], (1.0, .36, .22))
    g.put(p.inputs['Subsurface Scale'], .30 * U)
    g.put(p.inputs['Coat Weight'], g.ramp(e, [(.60, .22), (.80, .0)]))
    g.put(p.inputs['Coat Roughness'], .08)
    g.out(p)
    return m


def blossoms():
    """Translucent threads: pale at the root, garnet at the swollen tip, a seed inside some."""
    m, g = material('blossoms')
    rnd, s, size = g.xyz(g.attr('bl'))
    col = g.ramp(s, [(.0, srgb('#f0c9a0')), (.26, srgb('#e27a63')), (.52, srgb('#c22a34')),
                     (.78, srgb('#8f1220')), (.97, srgb('#b8403a'))])
    warm = g.ramp(rnd, [(.0, srgb('#ffd0b0')), (.5, srgb('#ffffff')), (1., srgb('#ffb2b4'))])
    col = g.mix(.8, col, warm, 'MULTIPLY')
    seed = g.math('MULTIPLY', g.math('GREATER_THAN', rnd, .80), g.ramp(s, [(.60, 0.), (.68, 1.), (.86, 1.), (.92, 0.)]))
    col = g.mix(g.math('MULTIPLY', seed, .7), col, srgb('#dba45a'))
    p = g.n('BsdfPrincipled', _subsurface_method='BURLEY')
    g.put(p.inputs['Base Color'], col)
    g.put(p.inputs['Roughness'], .17)
    g.put(p.inputs['Specular IOR Level'], .6)
    g.put(p.inputs['Coat Weight'], .5)
    g.put(p.inputs['Coat Roughness'], .05)
    tr = g.n('BsdfTranslucent', col)
    mx = g.n('MixShader', .42, p, tr)
    g.out(mx)
    return m


def water():
    m, g = material('water')
    gl = g.n('BsdfGlass', (1, 1, 1, 1), .0, 1.333)
    tr = g.n('BsdfTransparent', (.93, .94, .95, 1))
    lp = g.n('LightPath')
    fac = g.math('MAXIMUM', lp.outputs['Is Shadow Ray'], lp.outputs['Is Diffuse Ray'])
    g.out(g.n('MixShader', fac, gl, tr))
    return m


def stem():
    m, g = material('stem')
    rest = g.attr('rest')
    n = g.noise(g.scale(rest, (1, 1, .3)), 9, 5, .6, .3)
    col = g.ramp(n, [(.3, srgb('#5d6a2c')), (.55, srgb('#8f9550')), (.75, srgb('#b9ab72'))])
    p = g.n('BsdfPrincipled')
    g.put(p.inputs['Base Color'], col)
    g.put(p.inputs['Roughness'], .55)
    g.put(p.inputs['Subsurface Weight'], .3)
    g.put(p.inputs['Subsurface Radius'], (.8, .7, .3))
    g.put(p.inputs['Subsurface Scale'], .1 * U)
    g.put(p.inputs['Normal'], g.n('Bump', Strength=.5, Distance=.03 * U, Height=n))
    g.out(p)
    return m


def leaf(field_path, name='leaf', shade=1., age=0.):
    """Two-sided leaf. Light through it is yellow-green and the vein net glows paler."""
    m, g = material(name)
    uv = g.n('UVMap', _uv_map='uv').outputs[0]
    im = g.n('TexImage', uv, _interpolation='Cubic', _extension='EXTEND')
    im.image = bpy.data.images.load(field_path, check_existing=True)
    im.image.colorspace_settings.name = 'Non-Color'
    rib, sec, edge = g.n('SeparateColor', im).outputs[:3]
    # Fine net, in leaf units, warped so the cells wander
    p = g.n('VectorMath', uv, (90., 138., 0), _operation='MULTIPLY').outputs[0]
    warp = g.n('TexNoise', Vector=p, Scale=.55, Detail=2).outputs['Color']
    p2 = g.n('VectorMath', p, g.n('VectorMath', warp, (1.1, 1.1, 0), _operation='MULTIPLY').outputs[0], _operation='ADD').outputs[0]
    def net(scale, width):
        v = g.n('TexVoronoi', Vector=p2, Scale=scale, _feature='DISTANCE_TO_EDGE', _voronoi_dimensions='2D').outputs[0]
        return g.ramp(v, [(0., 1.), (width, 0.)]), v
    n1, d1 = net(.62, .085)
    n2, d2 = net(1.75, .11)
    n3, d3 = net(5.2, .15)
    r = g.ramp(g.math('DIVIDE', rib, 3.), [(.0, 1.), (.20, .95), (.46, .0)])
    s = g.ramp(g.math('DIVIDE', sec, 3.), [(.0, 1.), (.18, .85), (.52, .0)])
    big = g.math('MAXIMUM', r, g.math('MULTIPLY', s, .85))
    fine = g.math('MAXIMUM', g.math('MULTIPLY', n1, .60), g.math('MAXIMUM', g.math('MULTIPLY', n2, .42), g.math('MULTIPLY', n3, .24)))
    vein = g.math('MAXIMUM', big, fine)

    tone = g.noise(p, .16, 4, .6)
    tone2 = g.noise(p, 1.3, 5, .6)
    t = g.math('ADD', g.math('MULTIPLY', tone, .7), g.math('MULTIPLY', tone2, .3))
    top = g.ramp(t, [(.3, srgb('#24401a')), (.55, srgb('#3a5c24')), (.75, srgb('#56742c'))])
    top = g.mix(g.math('MULTIPLY', vein, .62), top, srgb('#b4bf78'))
    under = g.mix(.35, top, srgb('#8d9f72'))
    back = g.n('NewGeometry').outputs['Backfacing']
    face = g.mix(back, top, under)
    glow = g.ramp(t, [(.28, srgb('#2f5a08')), (.50, srgb('#5c8a10')), (.74, srgb('#94a81c'))])
    glow = g.mix(g.math('MULTIPLY', vein, .66), glow, srgb('#cdd66e'))
    # The thick ribs hold back some light
    glow = g.mix(g.math('MULTIPLY', r, .6), glow, srgb('#8d8a3c'))
    # Dry freckles and a scorched margin
    fre = g.math('LESS_THAN', g.voronoi(p, .55), g.math('MULTIPLY', g.noise(p, .3, 2), .10))
    rim = g.ramp(g.math('ADD', g.math('DIVIDE', edge, 14.), g.math('MULTIPLY', g.math('SUBTRACT', tone2, .5), 1.1)), [(.0, 1.), (.22, 0.)])
    dry = g.math('MAXIMUM', g.math('MULTIPLY', fre, .55), g.math('MULTIPLY', rim, .75))
    face = g.mix(dry, face, srgb('#5d4a26'))
    glow = g.mix(dry, glow, srgb('#7d5a20'))
    if shade != 1:
        face = g.mix(1., face, tuple(shade) if hasattr(shade, '__len__') else (shade,) * 3, 'MULTIPLY')
        glow = g.mix(1., glow, tuple(shade) if hasattr(shade, '__len__') else (shade,) * 3, 'MULTIPLY')

    puff = g.math('ADD', g.math('MULTIPLY', g.ramp(d1, [(0., 0.), (.42, 1.)]), .55), g.math('MULTIPLY', g.ramp(d2, [(0., 0.), (.40, 1.)]), .30))
    puff = g.math('ADD', puff, g.math('MULTIPLY', g.ramp(d3, [(0., 0.), (.4, 1.)]), .08))
    puff = g.math('MULTIPLY', puff, g.math('SUBTRACT', 1., g.math('MULTIPLY', big, .9)))
    h = g.math('SUBTRACT', puff, g.math('MULTIPLY', big, .75))
    bump = g.n('Bump', Strength=.42, Distance=.045 * U, Height=h)
    b = g.n('BsdfPrincipled')
    g.put(b.inputs['Base Color'], face)
    g.put(b.inputs['Roughness'], g.math('ADD', .40, g.math('MULTIPLY', tone2, .22)))
    g.put(b.inputs['Specular IOR Level'], .45)
    g.put(b.inputs['Normal'], bump)
    tr = g.n('BsdfTranslucent', glow, Normal=bump)
    g.out(g.n('MixShader', .52, b, tr))
    return m


def bark(folder, name='bark', scale=(1., 1.), tint=(1, 1, 1), bump=.5, dist=.12, close=False):
    """A photographed Poly Haven bark, mapped along the limb."""
    m, g = material(name)
    uv = g.n('UVMap', _uv_map='uv').outputs[0]
    mp = g.n('Mapping', uv)
    mp.inputs['Scale'].default_value = (*scale, 1)
    def tex(kind, color=False):
        t = g.n('TexImage', mp.outputs[0])
        t.image = bpy.data.images.load(f'{folder}/{kind}.jpg', check_existing=True)
        if not color:
            t.image.colorspace_settings.name = 'Non-Color'
        return t.outputs[0]
    rest = g.attr('rest')
    col = g.mix(1., tex('diff', True), tint, 'MULTIPLY')
    grime = g.ramp(g.noise(rest, .55, 5, .65), [(.35, .55), (.65, 1.1)])
    col = g.mix(.8, col, grime, 'MULTIPLY')
    normal = g.n('Bump', Strength=bump, Distance=dist * U, Height=tex('disp'))
    if close:
        # What the photograph cannot hold at this distance: fibres, hairline splits, crumbs and lichen
        warp = g.n('VectorMath', rest, g.n('VectorMath', g.n('TexNoise', Vector=rest, Scale=1.3, Detail=3).outputs['Color'], (.55, .9, .55), _operation='MULTIPLY').outputs[0], _operation='ADD').outputs[0]
        grain = g.noise(g.scale(warp, (1, .11, 1)), 15, 7, .72)
        fine = g.noise(g.scale(warp, (1, .22, 1)), 52, 6, .75)
        crumb = g.noise(rest, 21, 8, .78)
        split = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', g.noise(g.scale(warp, (1, .09, 1)), 5.5, 3, .6), .5)), [(0., 1.), (.022, 0.)])
        plate = g.ramp(g.n('TexVoronoi', Vector=g.scale(warp, (1, .45, 1)), Scale=2.6, _feature='DISTANCE_TO_EDGE').outputs[0], [(0., 1.), (.035, 0.)])
        gap = g.math('MAXIMUM', split, g.math('MULTIPLY', plate, .7))
        col = g.mix(g.ramp(grain, [(.32, .75), (.56, 0.)]), col, srgb('#2c1d14'))
        col = g.mix(g.ramp(crumb, [(.52, 0.), (.72, .55)]), col, srgb('#a48e76'))
        col = g.mix(g.math('MULTIPLY', gap, .85), col, srgb('#150d08'))
        moss = g.math('MULTIPLY', g.ramp(g.noise(rest, .42, 4, .6), [(.52, 0.), (.66, 1.)]), g.ramp(g.noise(rest, 9, 6, .7), [(.46, 0.), (.58, 1.)]))
        col = g.mix(g.math('MULTIPLY', moss, .62), col, srgb('#8d9270'))
        hh = g.math('ADD', g.math('MULTIPLY', grain, .8), g.math('ADD', g.math('MULTIPLY', fine, .35), g.math('MULTIPLY', crumb, .45)))
        hh = g.math('ADD', g.math('SUBTRACT', hh, g.math('MULTIPLY', gap, .9)), g.math('MULTIPLY', moss, .12))
        normal = g.n('Bump', Strength=.85, Distance=.11 * U, Height=hh, Normal=normal)
    p = g.n('BsdfPrincipled')
    g.put(p.inputs['Base Color'], col)
    g.put(p.inputs['Roughness'], g.math('ADD', .55, g.math('MULTIPLY', tex('rough'), .40)))
    g.put(p.inputs['Specular IOR Level'], .28)
    g.put(p.inputs['Normal'], normal)
    g.out(p)
    return m


def mote():
    m, g = material('mote')
    g.out(g.n('MixShader', .6, g.n('BsdfTranslucent', (1, .9, .7, 1)), g.n('BsdfDiffuse', (1, .92, .8, 1))))
    return m


def sawn():
    """The cut end of the limb: growth rings, rays and drying cracks."""
    m, g = material('sawn wood')
    x, y, _ = g.xyz(g.attr('polar'))                 # radius in cm, angle, 0
    rest = g.attr('rest')
    wob = g.math('MULTIPLY', g.math('SUBTRACT', g.noise(rest, .22, 3), .5), 3.2)
    ringed = g.math('ADD', x, wob)
    band = g.math('FRACT', g.math('ADD', g.math('MULTIPLY', ringed, 2.9), g.math('MULTIPLY', g.noise(rest, .9, 3), .5)))
    band = g.ramp(band, [(0., .25), (.12, 1.), (.75, .72), (1., .25)])
    fib = g.noise(g.scale(rest, (1, 1, 1)), 7, 6, .7)
    col = g.ramp(g.math('DIVIDE', ringed, 20.), [(0., srgb('#4a3324')), (.35, srgb('#735840')), (.78, srgb('#93785a')), (.95, srgb('#5a4432'))])
    col = g.mix(g.math('MULTIPLY', g.math('SUBTRACT', 1., band), .50), col, srgb('#3a2417'))
    col = g.mix(g.ramp(fib, [(.35, .6), (.62, 0.)]), col, srgb('#4a3426'))
    col = g.mix(g.ramp(g.noise(rest, .45, 5, .7), [(.42, 0.), (.72, .6)]), col, srgb('#8c8478'))
    ray = g.noise(g.n('CombineXYZ', g.math('MULTIPLY', y, 2.2), g.math('MULTIPLY', x, .035), 0.).outputs[0], 2.0, 2, .4)
    crack = g.ramp(g.math('ABSOLUTE', g.math('SUBTRACT', ray, .5)), [(0., 1.), (.007, 0.)])
    crack = g.math('MULTIPLY', crack, g.ramp(g.noise(rest, .30, 2), [(.42, 0.), (.55, 1.)]))
    col = g.mix(crack, col, srgb('#1c0f08'))
    h = g.math('SUBTRACT', g.math('ADD', g.math('MULTIPLY', band, .3), g.math('MULTIPLY', fib, .5)), g.math('MULTIPLY', crack, 1.2))
    p = g.n('BsdfPrincipled')
    g.put(p.inputs['Base Color'], col)
    g.put(p.inputs['Roughness'], .72)
    g.put(p.inputs['Normal'], g.n('Bump', Strength=.7, Distance=.08 * U, Height=h))
    g.out(p)
    return m
