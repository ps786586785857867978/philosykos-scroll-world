
import sys, cv2, numpy as np
im = cv2.imread(sys.argv[1], -1).astype(np.float32) / 65535; h, w = im.shape[:2]; im = im[..., :3] ** 2.2
hot = np.maximum(im - .55, 0); g = cv2.GaussianBlur(hot, (0, 0), w * .012) * .4 + cv2.GaussianBlur(hot, (0, 0), w * .05) * .42
im = im + g * np.array([.55, .80, 1.])                                   # lens bloom round the sun
l = im.mean(2, keepdims=True); im = im * (np.array([.80, .97, 1.09]) * np.clip(l / .5, 0, 1) + np.array([.93, .99, 1.03]) * (1 - np.clip(l / .5, 0, 1)))
im = np.clip(im, 0, None); im = np.where(im > .78, .78 + .22 * (1 - np.exp(-(im - .78) / .22)), im) ** (1 / 2.2)
m_ = im.mean(2, keepdims=True); sat = (im.max(2, keepdims=True) - im.min(2, keepdims=True)); im = m_ + (im - m_) * (1 + .26 * (1 - sat))      # lift the dull colours, leave the rich ones
im = im + .13 * (im - .5) * (1 - np.abs(2 * im - 1)) * 1.6
yy, xx = np.mgrid[0:h, 0:w]; im = im * (1 - .16 * np.clip(np.hypot((xx / w - .5) * 1.1, yy / h - .5) - .35, 0, 1)[..., None] * 2)
cv2.imwrite(sys.argv[2], (im.clip(0, 1) * 255 + .5).astype(np.uint8))
