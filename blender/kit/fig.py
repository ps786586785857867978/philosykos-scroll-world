"""The hero fig: a ripe fruit torn into four petals that open like a flower.

Everything is generated in rest space (centimetres, stem at the origin, fruit
hanging along -Z) and then bent by `unfold`, so skin, flesh, blossoms and dew all
stay attached to each other at any opening.
"""
import math
import numpy as np

HEIGHT = 5.6            # stem to eye
PETALS = 4
HINGE = 0.13            # where the tears stop, as a fraction of the height


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def fbm(p, seed=0, octaves=4, gain=.5):
    """Cheap periodic-free value built from rotated sines. p is (..., 3)."""
    rng = np.random.default_rng(seed)
    out = np.zeros(p.shape[:-1])
    amp, freq, total = 1., 1., 0.
    for _ in range(octaves):
        for _ in range(4):
            d = rng.normal(size=3)
            d /= np.linalg.norm(d)
            out += amp * np.sin((p @ d) * freq * 2.1 + rng.uniform(0, 6.283)) / 4
        total += amp
        amp *= gain
        freq *= 2.03
    return out / total


PROFILE_T = np.array([0, .03, .08, .15, .24, .36, .50, .63, .75, .85, .92, .965, .99, 1.])
PROFILE_R = np.array([.27, .30, .40, .62, 1.02, 1.62, 2.12, 2.33, 2.24, 1.86, 1.36, .84, .42, .0])


def _spline():
    # Monotone-ish cubic through the profile
    t, r = PROFILE_T, PROFILE_R
    m = np.gradient(r, t)
    def f(x):
        x = np.clip(x, 0, 1)
        i = np.clip(np.searchsorted(t, x, side='right') - 1, 0, len(t) - 2)
        h = t[i + 1] - t[i]
        s = (x - t[i]) / h
        a = (1 + 2 * s) * (1 - s) ** 2
        b = s * (1 - s) ** 2
        c = s * s * (3 - 2 * s)
        d = s * s * (s - 1)
        return np.maximum(0, a * r[i] + b * h * m[i] + c * r[i + 1] + d * h * m[i + 1])
    return f


radius0 = _spline()


RIBS = 1.


def surface(phi, t):
    """Rest position of the skin with the ribs and soft dents of a ripe fruit."""
    z = -HEIGHT * t
    r = radius0(t)
    q = np.stack([np.cos(phi) * 1.1, np.sin(phi) * 1.1, z * .33], -1)
    env = smooth((t - .02) / .3) * smooth((1.0 - t) / .16)
    ribs = 0
    for n, a, ph, tw in ((11, .020, .4, .5), (17, .012, 2.1, -.7), (29, .006, 4., .4)):
        wob = fbm(q * 1.3, 40 + n, 2) * 1.2
        ribs = ribs + a * np.cos(n * phi + ph + tw * t * 3 + wob * 1.6)
    ribs = ribs - .018 * np.abs(np.sin(6.5 * phi + 1.3 * fbm(q, 8, 2)))
    lumps = .045 * fbm(q * 1.2, 5, 3)
    r = r * (1 + env * (ribs * 1.25 * RIBS + lumps))
    # The eye is a shallow crater
    r = np.maximum(r, 0)
    z = z + .20 * np.exp(-(r / .52) ** 2) * smooth((t - .85) / .1)
    lean = .30 * smooth(t) ** 2
    return np.stack([r * np.cos(phi) + lean, r * np.sin(phi) * .97, z], -1)


def tear(k, t):
    """Azimuth of tear k: wandering, not a knife cut."""
    base = math.pi / 4 + k * 2 * math.pi / PETALS + (.10, -.13, .08, -.05)[k % PETALS]
    w = .085 * np.sin(t * 9.3 + k * 2.4) + .05 * np.sin(t * 21 + k * 1.1) + .022 * np.sin(t * 47 + k * 5)
    return base + w * smooth((1 - t) / .1)


def unfold(p, petal, opening, curls=None):
    """Bend rest points of a petal outwards about the hinge below the stem."""
    if np.isscalar(petal):
        petal = np.full(len(p), petal)
    out = p.copy()
    zh = -HEIGHT * HINGE
    s = np.maximum(0, zh - p[:, 2])
    length = HEIGHT * (1 - HINGE)
    grid = np.linspace(0, length * 1.15, 400)
    ds = grid[1]
    for k in range(PETALS):
        m = petal == k
        if not m.any():
            continue
        amount = opening * (1 if curls is None else curls[k])
        az = (tear(k, .6) + tear(k + 1 if k + 1 < PETALS else 0, .6) + (2 * math.pi if k + 1 == PETALS else 0)) / 2
        d = np.array([math.cos(az), math.sin(az)])
        # Angle grows along the petal, most of it just below the neck
        ang = amount * (.75 * smooth(grid / (length * .55)) + .25 * grid / length)
        cx = np.concatenate([[0], np.cumsum(np.sin(ang))[:-1] * ds])
        cz = np.concatenate([[0], np.cumsum(-np.cos(ang))[:-1] * ds])
        a = np.interp(s[m], grid, ang)
        x0 = np.interp(s[m], grid, cx)
        z0 = np.interp(s[m], grid, cz)
        radial = p[m, 0] * d[0] + p[m, 1] * d[1]
        side = -p[m, 0] * d[1] + p[m, 1] * d[0]
        top = p[m, 2] > zh
        rx = x0 + radial * np.cos(a)
        rz = zh + z0 + radial * np.sin(a)
        rz = np.where(top, p[m, 2], rz)
        # Petals cup slightly as they fall open
        side = side * (1 - .05 * amount * smooth(s[m] / length))
        out[m] = np.stack([rx * d[0] - side * d[1], rx * d[1] + side * d[0], rz], -1)
    return out


def grid_faces(nu, nv, offset=0, flip=False):
    i = np.arange((nu - 1) * (nv - 1))
    a = i // (nv - 1) * nv + i % (nv - 1)
    f = np.stack([a, a + 1, a + nv + 1, a + nv], -1) + offset
    return f[:, ::-1] if flip else f


def build_skin(nu=104, nv=290):
    """Four skin patches. Returns verts, faces, petal ids and (phi, t) per vertex."""
    V, F, K, A = [], [], [], []
    n = 0
    t = np.linspace(0, 1, nv) ** .97
    for k in range(PETALS):
        lo = tear(k, t)
        hi = tear(k + 1, t) if k + 1 < PETALS else tear(0, t) + 2 * math.pi
        u = np.linspace(0, 1, nu)[:, None]
        phi = lo + (hi - lo) * u
        T = np.broadcast_to(t, phi.shape)
        p = surface(phi, T)
        V.append(p.reshape(-1, 3))
        F.append(grid_faces(nu, nv, n, True))
        K.append(np.full(nu * nv, k))
        A.append(np.stack([phi.ravel(), T.ravel(), np.ones(nu * nv)], -1))
        n += nu * nv
    return map(np.concatenate, (V, F, K, A))


def wall(t):
    """Fraction of the radius where the white rind gives way to the flowers."""
    return .80 - .20 * smooth((.34 - t) / .24) - .10 * smooth((t - .86) / .12)


def hollow(t):
    """Radius fraction of the cavity at the heart of the fig."""
    return .30 * np.exp(-((t - .60) / .20) ** 2)


def build_flesh(nr=72, nv=210):
    """Both torn faces of every petal, softly pillowed so they never look sliced."""
    V, F, K, A = [], [], [], []
    n = 0
    t = np.linspace(HINGE * .9, 1, nv)
    for k in range(PETALS):
        for side in (0, 1):
            az = tear(k, t) if side == 0 else (tear(k + 1, t) if k + 1 < PETALS else tear(0, t) + 2 * math.pi)
            q = np.linspace(1, 0, nr)[:, None]
            T = np.broadcast_to(t, (nr, nv))
            Z = np.broadcast_to(az, (nr, nv))
            edge = surface(Z, T)
            axis = surface(Z, T).copy()
            lean = .30 * smooth(T) ** 2
            axis[..., 0] = lean
            axis[..., 1] = 0
            # The bottom crater would pull the axis up; keep it straight inside
            p = axis + (edge - axis) * q[..., None]
            inward = np.stack([-np.sin(Z), np.cos(Z), 0 * Z], -1) * (1 if side == 0 else -1)
            w = wall(T)
            pulp = smooth((w - q) / .10)
            noise = fbm(p * 2.6, 70 + k * 2 + side, 4)
            relief = pulp * (.10 + .10 * noise) - .02 * smooth((q - w) / .1) * (1 + noise)
            cavity = smooth((hollow(T) * (1 + .25 * noise) - q) / .10)
            p = p - inward * (relief * smooth((1 - q) / .06))[..., None]
            p = p + inward * (cavity * .55 * smooth(q * 6 + .25))[..., None]
            V.append(p.reshape(-1, 3))
            F.append(grid_faces(nr, nv, n, side == 0))
            K.append(np.full(nr * nv, k))
            A.append(np.stack([Z.ravel(), T.ravel(), np.broadcast_to(q, (nr, nv)).ravel()], -1))
            n += nr * nv
    return map(np.concatenate, (V, F, K, A))


def blossom(rings=7, sides=6):
    """One tiny flower: a fleshy thread that swells to a drupelet. Points along +Z."""
    s = np.linspace(0, 1, rings)
    r = np.array([.15, .13, .20, .52, .80, .62, .0])[:rings]
    s = np.array([0, .22, .44, .62, .78, .93, 1.])[:rings]
    a = np.linspace(0, 2 * math.pi, sides, endpoint=False)
    v = np.stack([np.outer(r, np.cos(a)), np.outer(r, np.sin(a)), np.repeat(s[:, None], sides, 1) * 3.2], -1).reshape(-1, 3)
    f = []
    for i in range(rings - 1):
        for j in range(sides):
            b = (j + 1) % sides
            f.append((i * sides + j, i * sides + b, (i + 1) * sides + b, (i + 1) * sides + j))
    return v, np.array(f), np.repeat(s, sides)


def frames(n, rng):
    """Orthonormal frames whose z axis is n, spun at random."""
    n = n / np.linalg.norm(n, axis=1, keepdims=True)
    h = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]])
    x = np.cross(h, n)
    x /= np.linalg.norm(x, axis=1, keepdims=True)
    y = np.cross(n, x)
    a = rng.uniform(0, 2 * math.pi, len(n))[:, None]
    return np.stack([x * np.cos(a) + y * np.sin(a), y * np.cos(a) - x * np.sin(a), n], -1)


def build_blossoms(per_face=1300, seed=3):
    """Flowers rooted in the rind, combed towards the hollow, on every torn face."""
    rng = np.random.default_rng(seed)
    bv, bf, bs = blossom()
    P, N, S, K, Tn = [], [], [], [], []
    for k in range(PETALS):
        for side in (0, 1):
            m = per_face * 4
            t = rng.uniform(.22, .992, m)
            q = np.sqrt(rng.uniform(0, 1, m))
            w = wall(t)
            q = q * w
            keep = (q > .06) & (rng.uniform(0, 1, m) < np.maximum(.42, radius0(t) / 2.35))
            t, q, w = t[keep][:per_face], q[keep][:per_face], w[keep][:per_face]
            az = tear(k, t) if side == 0 else (tear(k + 1, t) if k + 1 < PETALS else tear(0, t))
            edge = surface(az, t)
            axis = np.stack([.30 * smooth(t) ** 2, 0 * t, edge[:, 2]], -1)
            p = axis + (edge - axis) * q[:, None]
            inward = np.stack([-np.sin(az), np.cos(az), 0 * az], -1) * (1 if side == 0 else -1)
            heart = np.array([.12, 0, -HEIGHT * .60])
            to = heart - p
            to /= np.linalg.norm(to, axis=1, keepdims=True) + 1e-6
            d = to * 1.0 - inward * rng.uniform(.25, .95, (len(p), 1)) + rng.normal(0, .22, p.shape)
            size = rng.uniform(.060, .108, len(p)) * (.70 + .50 * q / w)
            p = p + inward * (rng.uniform(.02, .12, len(p)) + .42 * smooth((hollow(t) - q) / .10 + .3) * smooth(q * 6 + .25))[:, None]
            P.append(p); N.append(d); S.append(size); K.append(np.full(len(p), k)); Tn.append(rng.uniform(0, 1, len(p)))
    P, N, S, K, Tn = map(np.concatenate, (P, N, S, K, Tn))
    R = frames(N, rng)
    n = len(P)
    V = np.einsum('nij,vj->nvi', R, bv) * S[:, None, None]
    # A little gravity and curl so no two threads match
    bend = rng.normal(0, .10, (n, 1, 3)) * (bs ** 2)[None, :, None]
    V = V + bend * S[:, None, None] * 6 + P[:, None]
    F = (bf[None] + (np.arange(n) * len(bv))[:, None, None]).reshape(-1, 4)
    attr = np.stack([np.repeat(Tn, len(bv)), np.tile(bs, n), np.repeat(S, len(bv))], -1)
    return V.reshape(-1, 3), F, np.repeat(K, len(bv)), attr


def build_dew(count=190, seed=11, face=None):
    """Beads of dew as sessile caps sitting on the skin."""
    rng = np.random.default_rng(seed)
    nr, ns = 9, 18
    V, F, K = [], [], []
    n = 0
    placed = []
    tries = 0
    while len(placed) < count and tries < count * 40:
        tries += 1
        t = rng.uniform(.14, .95)
        k = rng.integers(PETALS)
        lo, hi = float(tear(k, t)), float(tear(k + 1, t) if k + 1 < PETALS else tear(0, t) + 2 * math.pi)
        phi = rng.uniform(lo + .07, hi - .07)
        size = .022 + .115 * rng.uniform() ** 4.2
        p = surface(np.array([phi]), np.array([t]))[0]
        if any(np.linalg.norm(p - o) < (size + s) * 1.12 for o, s in placed):
            continue
        placed.append((p, size))
        e = 2e-3
        du = surface(np.array([phi + e]), np.array([t]))[0] - p
        dv = surface(np.array([phi]), np.array([t + e]))[0] - p
        nrm = np.cross(dv, du)
        nrm /= np.linalg.norm(nrm)
        x = du / np.linalg.norm(du)
        y = np.cross(nrm, x)
        a = np.linspace(0, 2 * math.pi, ns, endpoint=False)
        b = np.linspace(-.5, math.pi / 2, nr)      # carries on below the skin
        lob = 1 + .06 * np.sin(2 * a + rng.uniform(0, 6)) + .04 * np.sin(3 * a + rng.uniform(0, 6))
        rr = np.cos(b)[:, None] * lob[None]
        hh = np.sin(b)[:, None] * .62
        sag = np.array([0, 0, -1.]) - nrm * -nrm[2]
        v = (x * (rr * np.cos(a))[..., None] + y * (rr * np.sin(a))[..., None] + nrm * np.broadcast_to(hh, rr.shape)[..., None])
        v = v + sag * (.22 * np.maximum(0, np.sin(b)))[:, None, None] * min(1, size / .07)
        v = (p + v * size).reshape(-1, 3)
        V.append(v)
        f = []
        for i in range(nr - 1):
            for j in range(ns):
                c = (j + 1) % ns
                f.append((n + i * ns + j, n + i * ns + c, n + (i + 1) * ns + c, n + (i + 1) * ns + j))
        F.append(np.array(f)); K.append(np.full(len(v), k))
        n += len(v)
    return map(np.concatenate, (V, F, K))
