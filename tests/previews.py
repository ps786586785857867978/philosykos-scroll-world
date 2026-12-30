"""Check the preview index and alignment of every moving frame with its original."""
import json
from pathlib import Path
import sys
import cv2 as cv
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'production'))
from previews import index, root

cv.setNumThreads(2)
def metadata(name):
    return json.loads((root / name).read_text().split('=', 1)[1].strip().rstrip(';'))

originals, previews = metadata('frames.js'), metadata('previews.js')
for suffix, size in [('', (640, 360)), ('-p', (384, 480))]:
    sparse = f'scrub{suffix}-lite.mp4'
    info = previews[sparse].copy()
    poses = info.pop('poses')
    assert len(poses) == 88 and poses == sorted(set(poses))
    stops = [0, 218, 391, 632, 899]
    assert all(t in poses for t in stops)
    assert index(root / sparse, len(poses), 12) == info
    scrub = cv.VideoCapture(str(root / sparse))
    seen = []
    for leg in range(1, 5):
        original = f'{leg}{suffix}.mp4'
        preview = f'{leg}{suffix}-lite.mp4'
        count = len(originals[original]['offsets'])-1
        assert index(root / preview, count) == previews[preview]
        full, lite = [cv.VideoCapture(str(root / f)) for f in (original, preview)]
        errors = []
        start = originals['times'].index(stops[leg-1])
        for n in range(count):
            ok, a = full.read()
            decoded, b = lite.read()
            assert ok and decoded and b.shape[:2] == size[::-1]
            # Filter compression noise before checking that the two views line up.
            small_a, small_b = (cv.resize(image, (96, 72), interpolation=cv.INTER_AREA)
                                for image in (a, b))
            errors.append(np.abs(small_a.astype(float) - small_b).mean())
            assert errors[-1] < 6, (preview, n, errors[-1])
            t = originals['times'][start+n]
            if t in poses and (t < stops[leg] or leg == 4):
                read, image = scrub.read()
                assert read and image.shape[:2] == size[::-1]
                small = cv.resize(image, (96, 72), interpolation=cv.INTER_AREA)
                assert np.abs(small_a.astype(float)-small).mean() < 6, (sparse, t)
                seen.append(t)
        assert not lite.read()[0]
        full.release()
        lite.release()
        print(preview, count, 'aligned samples, max colour difference', round(max(errors), 2), flush=True)
    assert seen == poses and not scrub.read()[0]
    scrub.release()
    print(sparse, len(poses), 'aligned fast-scroll samples', flush=True)
