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
    for leg in range(1, 5):
        original = f'{leg}{suffix}.mp4'
        preview = f'{leg}{suffix}-lite.mp4'
        count = len(originals[original]['offsets'])-1
        assert index(root / preview, count) == previews[preview]
        full, lite = [cv.VideoCapture(str(root / f)) for f in (original, preview)]
        errors = []
        for n in range(count):
            ok, a = full.read()
            decoded, b = lite.read()
            assert ok and decoded and b.shape[:2] == size[::-1]
            # Filter compression noise before checking that the two views line up.
            small_a, small_b = (cv.resize(image, (96, 72), interpolation=cv.INTER_AREA)
                                for image in (a, b))
            errors.append(np.abs(small_a.astype(float) - small_b).mean())
            assert errors[-1] < 6, (preview, n, errors[-1])
        assert not lite.read()[0]
        full.release()
        lite.release()
        print(preview, count, 'aligned samples, max colour difference', round(max(errors), 2), flush=True)
