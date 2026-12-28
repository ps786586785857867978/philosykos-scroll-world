"""Cut two real fig leaves out of their photographs: colour, relief and outline all come from the picture."""
import sys, bpy, cv2, numpy as np
sys.path.insert(0, (__import__('os').environ['GROVE'] + '/kit')); sys.dont_write_bytecode = True
import leaf
A = (__import__('os').environ['GROVE'] + '/assets/')
L2 = [(555,268),(535,232),(510,195),(480,160),(440,128),(390,100),(340,82),(290,72),(262,78),(200,92),(130,110),(80,140),(45,168),(60,200),(100,235),(150,278),(200,300),(250,312),(300,314),(325,322),(310,338),(270,345),(220,342),(170,345),(110,368),(65,395),(42,440),(38,490),(45,550),(60,600),(85,638),(140,655),(215,664),(290,660),(370,645),(420,622),(455,585),(465,540),(460,500),(475,465),(495,443),(515,443),(530,465),(535,510),(550,545),(580,580),(620,605),(670,620),(710,625),(760,610),(800,578),(830,540),(848,500),(842,460),(825,425),(800,402),(825,390),(845,372),(840,345),(810,322),(770,312),(765,290),(735,272),(700,262),(650,262),(600,266)]
specs = [('a', 'leaf_214942300.jpg', (168, 245), np.array(leaf.OUTLINE, float), (398, 1086), (318, 60)),
         ('b', 'leaf_91700261.jpeg', (409, 483), np.array(L2, float), (555, 268), (130, 600))]
for name, f, off, out, root, tip in specs:
    im = cv2.imread(A + f); off = np.array(off, float); o = out + off; lo = (o.min(0) - 40).astype(int).clip(0); hi = (o.max(0) + 40).astype(int)
    hi = np.minimum(hi, [im.shape[1], im.shape[0]]); c = im[lo[1]:hi[1], lo[0]:hi[0]].copy(); o = o - lo; root, tip = (np.array(p, float) + off - lo for p in (root, tip))
    m = np.zeros(c.shape[:2], np.uint8); cv2.fillPoly(m, [np.round(o).astype(np.int32)], 255)
    gc = np.where(cv2.erode(m, np.ones((15, 15))) > 0, cv2.GC_FGD, np.where(cv2.dilate(m, np.ones((19, 19))) > 0, np.where(m > 0, cv2.GC_PR_FGD, cv2.GC_PR_BGD), cv2.GC_BGD)).astype(np.uint8)
    cv2.grabCut(c, gc, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
    k = ((gc == 1) | (gc == 3)).astype(np.uint8) * 255; k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((5, 5))); k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((7, 7)))
    k = (cv2.GaussianBlur(k, (0, 0), 1.6) > 127).astype(np.uint8) * 255
    cs, _ = cv2.findContours(k, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE); e = max(cs, key=cv2.contourArea)[:, 0].astype(float)
    k[:] = 0; cv2.fillPoly(k, [e.astype(np.int32)], 255)
    # Even out the light in the photograph so the leaf can be lit again, then bleed colour past the rim
    fl = c.astype(np.float32) / 255; w = (k > 0).astype(np.float32); w = cv2.erode(w, np.ones((5, 5)))
    lum = fl.mean(2); blur = cv2.GaussianBlur(lum * w, (0, 0), 60) / (cv2.GaussianBlur(w, (0, 0), 60) + 1e-4); mean = (lum * w).sum() / w.sum()
    flat = fl * (mean / np.maximum(blur, .08))[..., None] ** .75
    filled = cv2.inpaint((flat.clip(0, 1) * 255).astype(np.uint8), ((w == 0) * 255).astype(np.uint8) & cv2.dilate(k, np.ones((25, 25))), 5, cv2.INPAINT_TELEA)
    filled[(cv2.dilate(k, np.ones((25, 25))) == 0)] = (flat[w > 0].mean(0) * 255)
    hp = lum - cv2.GaussianBlur(lum, (0, 0), 9); hp = (cv2.GaussianBlur(hp, (0, 0), .8) * 2.2 + .5).clip(0, 1); hp[w == 0] = .5
    S = 2; cv2.imwrite(f'leaf/{name}_diff.png', cv2.resize(filled, None, fx=S, fy=S, interpolation=cv2.INTER_LANCZOS4)); cv2.imwrite(f'leaf/{name}_bump.png', cv2.resize((hp * 255).astype(np.uint8), None, fx=S, fy=S, interpolation=cv2.INTER_CUBIC))
    # mesh
    keep = [0]
    for i in range(1, len(e)):
        if np.linalg.norm(e[i] - e[keep[-1]]) > 3.2: keep.append(i)
    e = e[keep]; dist = cv2.distanceTransform(k, cv2.DIST_L2, 5); rng = np.random.default_rng(1); pts = []; st = 15.
    for r, y in enumerate(np.arange(5, c.shape[0] - 5, st * .866)):
        for x in np.arange(5 + (r % 2) * st / 2, c.shape[1] - 5, st):
            if dist[int(y), int(x)] > 7: pts.append((x + rng.uniform(-1, 1), y + rng.uniform(-1, 1)))
    from mathutils.geometry import delaunay_2d_cdt; from mathutils import Vector
    al = np.vstack([e, np.array(pts)]); o3 = delaunay_2d_cdt([Vector(p) for p in al], [], [list(range(len(e)))], 1, 1e-4)
    v = np.array([[p.x, p.y] for p in o3[0]]); t = np.array([q for q in o3[2] if len(q) == 3])
    up = (tip - root) / np.linalg.norm(tip - root); right = np.array([-up[1], up[0]]); q = v - root
    xy = np.stack([q @ right, q @ up], -1) / np.linalg.norm(tip - root)            # midrib length = 1
    np.savez(f'leaf/{name}.npz', xy=xy, tri=t, uv=np.stack([v[:, 0] / c.shape[1], 1 - v[:, 1] / c.shape[0]], -1)); print(name, c.shape, len(v), len(t), xy.min(0).round(2), xy.max(0).round(2))
    pv = filled.copy(); pv[k == 0] = 90; cv2.imwrite(f'leaf/{name}_pv.jpg', pv)
