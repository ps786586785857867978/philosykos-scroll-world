"""Small helpers around bpy: meshes from arrays, node graphs, camera and render settings."""
import math
import bpy
import numpy as np

U = .01                 # everything is designed in centimetres and stored in metres


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def trim(a, bits=9):
    """Drop meaningless float digits (micrometres) so the saved file compresses well."""
    a = np.ascontiguousarray(a, np.float32)
    v = a.view(np.uint32)
    return ((v + (1 << (bits - 1))) & ~np.uint32((1 << bits) - 1)).view(np.float32)


def mesh(name, verts, faces, material=None, smooth=True, attrs=None, uv=None):
    me = bpy.data.meshes.new(name)
    faces = np.asarray(faces)
    n, k = faces.shape
    me.vertices.add(len(verts))
    me.vertices.foreach_set('co', trim(np.asarray(verts) * U).ravel())
    me.loops.add(n * k)
    me.loops.foreach_set('vertex_index', faces.astype(np.int32).ravel())
    me.polygons.add(n)
    me.polygons.foreach_set('loop_start', np.arange(0, n * k, k, dtype=np.int32))
    if smooth:
        me.polygons.foreach_set('use_smooth', np.ones(n, bool))
    me.update(calc_edges=True)
    for key, val in (attrs or {}).items():
        a = me.attributes.new(key, 'FLOAT_VECTOR', 'POINT')
        a.data.foreach_set('vector', trim(val, 11).ravel())
    if uv is not None:
        layer = me.uv_layers.new(name='uv')
        layer.data.foreach_set('uv', np.asarray(uv, np.float32)[faces.ravel()].ravel())
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if material:
        me.materials.append(material)
    return ob


def move(ob, verts):
    ob.data.vertices.foreach_set('co', trim(np.asarray(verts) * U).ravel())
    ob.data.update()


class Graph:
    """Terse node building: g.n('ShaderNodeX', input=value_or_socket, _prop=value)."""
    def __init__(self, tree):
        self.t = tree
        tree.nodes.clear()

    def n(self, kind, *args, **kw):
        node = self.t.nodes.new(kind if kind.startswith('ShaderNode') else 'ShaderNode' + kind)
        for k, v in kw.items():
            if k.startswith('_'):
                setattr(node, k[1:], v)
        for i, v in enumerate(args):
            self.put(node.inputs[i], v)
        for k, v in kw.items():
            if not k.startswith('_'):
                self.put(node.inputs[k.replace('__', ' ')], v)
        return node

    def put(self, sock, v):
        if v is None:
            return
        if isinstance(v, bpy.types.Node):
            v = next(o for o in v.outputs if o.enabled)
        if isinstance(v, bpy.types.NodeSocket):
            self.t.links.new(v, sock)
        else:
            if sock.type == 'RGBA' and len(v) == 3:
                v = (*v, 1)
            sock.default_value = v

    def math(self, op, a, b=0., c=None, clamp=False):
        return self.n('Math', a, b, c, _operation=op, _use_clamp=clamp).outputs[0]

    def ramp(self, fac, stops, mode='EASE'):
        r = self.n('ValToRGB', fac)
        r.color_ramp.interpolation = mode
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for el, (p, c) in zip(e, stops):
            el.position = p
            el.color = (c, c, c, 1) if np.isscalar(c) else (*c, 1)
        return r.outputs[0]

    def mix(self, fac, a, b, blend='MIX'):
        m = self.t.nodes.new('ShaderNodeMix')
        m.data_type = 'RGBA'
        m.blend_type = blend
        self.put(m.inputs[0], fac)
        self.put(m.inputs[6], a)
        self.put(m.inputs[7], b)
        return m.outputs[2]

    def attr(self, name):
        return self.n('Attribute', _attribute_name=name).outputs['Vector']

    def xyz(self, v):
        return self.n('SeparateXYZ', v).outputs

    def scale(self, v, s):
        m = self.n('VectorMath', v, s, _operation='MULTIPLY')
        return m.outputs[0]

    def noise(self, vec, scale, detail=4, rough=.55, distort=0.):
        return self.n('TexNoise', Vector=vec, Scale=scale, Detail=detail, Roughness=rough, Distortion=distort).outputs[0]

    def voronoi(self, vec, scale, feature='F1', out='Distance', rand=1.):
        return self.n('TexVoronoi', Vector=vec, Scale=scale, Randomness=rand, _feature=feature).outputs[out]

    def out(self, surface, volume=None, displacement=None):
        o = self.n('OutputMaterial')
        self.put(o.inputs[0], surface)
        self.put(o.inputs[1], volume)
        self.put(o.inputs[2], displacement)


def material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, Graph(m.node_tree)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c)


def look_at(cam, eye, target, roll=0.):
    from mathutils import Vector, Matrix
    f = (Vector(target) - Vector(eye)).normalized()
    up = Vector((0, 0, 1))
    r = f.cross(up).normalized()
    u = r.cross(f)
    c, s = math.cos(roll), math.sin(roll)
    r, u = r * c + u * s, u * c - r * s
    m = Matrix((r, u, -f)).transposed().to_4x4()
    m.translation = Vector(eye)
    cam.matrix_world = m


def camera(scene, sensor=36):
    c = bpy.data.cameras.new('camera')
    c.sensor_width = sensor
    c.clip_start = .001
    c.clip_end = 500
    c.dof.use_dof = True
    c.dof.aperture_blades = 0
    ob = bpy.data.objects.new('camera', c)
    scene.collection.objects.link(ob)
    scene.camera = ob
    return ob


def aim(ob, eye, target, lens, focus, aperture, roll=0.):
    """Centimetres. aperture is the radius of the lens opening."""
    look_at(ob, np.asarray(eye) * U, np.asarray(target) * U, roll)
    ob.data.lens = lens
    ob.data.dof.focus_distance = focus * U
    ob.data.dof.aperture_fstop = lens * 1e-3 / (2 * aperture * U)


def settings(scene, w, h, samples, noise=.02, bounces=9):
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = w, h
    r.resolution_percentage = 100
    c = scene.cycles
    c.device = 'CPU'
    c.samples = samples
    c.use_adaptive_sampling = True
    c.adaptive_threshold = noise
    c.adaptive_min_samples = 12
    c.use_denoising = True
    c.denoiser = 'OPENIMAGEDENOISE'
    c.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    c.max_bounces = bounces
    c.diffuse_bounces = 3
    c.glossy_bounces = 3
    c.transmission_bounces = 8
    c.transparent_max_bounces = 12
    c.volume_bounces = 0
    c.sample_clamp_indirect = 4
    c.sample_clamp_direct = 0
    c.blur_glossy = 1.
    c.caustics_reflective = False
    c.caustics_refractive = False
    r.use_persistent_data = False
    r.film_transparent = False
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.color_depth = '16'


def world(scene, path, yaw, strength, tint=(1, 1, 1), sky_dim=None):
    w = bpy.data.worlds.new('sky')
    scene.world = w
    w.use_nodes = True
    g = Graph(w.node_tree)
    co = g.n('TexCoord').outputs['Generated']
    mp = g.n('Mapping', co)
    mp.inputs['Rotation'].default_value[2] = yaw
    env = g.n('TexEnvironment', mp.outputs[0])
    env.image = bpy.data.images.load(path)
    col = g.mix(1., env.outputs[0], tint, 'MULTIPLY')
    bg = g.n('Background', col, strength)
    o = g.n('OutputWorld')
    g.put(o.inputs[0], bg)
    return g, bg


def sun(scene, direction, strength, color, angle=1.):
    from mathutils import Vector
    l = bpy.data.lights.new('sun', 'SUN')
    l.energy = strength
    l.color = color
    l.angle = math.radians(angle)
    ob = bpy.data.objects.new('sun', l)
    ob.rotation_euler = (-Vector(direction)).to_track_quat('-Z', 'Y').to_euler()
    scene.collection.objects.link(ob)
    return ob


def area(scene, name, at, towards, size, energy, color):
    from mathutils import Vector
    l = bpy.data.lights.new(name, 'AREA')
    l.shape, l.size, l.energy, l.color = 'DISK', size * U, energy, color
    ob = bpy.data.objects.new(name, l)
    at, towards = Vector(at) * U, Vector(towards) * U
    ob.location = at
    ob.rotation_euler = (towards - at).to_track_quat('-Z', 'Y').to_euler()
    ob.visible_camera = False
    scene.collection.objects.link(ob)
    return ob
