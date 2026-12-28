import sys, cv2, numpy as np
im = cv2.imread(sys.argv[1], -1).astype(np.float32) / 65535; z = cv2.imread(sys.argv[1].replace('.png', '_d.png'), -1).astype(np.float32) / 65535; h, w = im.shape[:2]; k = float(sys.argv[3]) if len(sys.argv) > 3 else 1.
z = z[..., 0] if z.ndim == 3 else z; sky = z < .012; t = np.clip((z - .02) / .98, 0, 1); t[sky] = .55                           # t = 1 - exp(-d / 260 m)
x = np.linspace(0, 1, w)[None, :, None]; c = np.array([.34, .60, .92]) * .62 * (1 - x) ** 1.2 + np.array([.56, .50, .46]) * .46 * (1 - (1 - x) ** 1.2)   # BGR, golden towards the sun, blue away from it
a = (1 - (1 - t) ** (.95 * k))[..., None] * .70; a[sky] *= .30 * np.clip(1 - np.linspace(0, 1, h)[:, None] * 0, 0, 1)[..., None].repeat(w, 1)[sky]
lin = im[..., :3] ** 2.2; out = lin * (1 - a) + c * a
cv2.imwrite(sys.argv[2], ((out ** (1 / 2.2)).clip(0, 1) * 65535).astype(np.uint16))
