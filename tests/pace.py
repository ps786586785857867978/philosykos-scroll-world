"""Estimate apparent camera speed on the delivered video, independent of scrolling."""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'production'))
from samples import STOPS,timeline

root = Path(__file__).resolve().parents[1] / 'public' / 'grove'
cv.setNumThreads(3)


def frames(suffix):
    for i in range(1, 5):
        clip = cv.VideoCapture(str(root / f'{i}{suffix}.mp4'))
        assert clip.isOpened()
        # The player uses the incoming clip for each shared endpoint.
        base=timeline.index(STOPS[i-1])
        for j in range(int(clip.get(cv.CAP_PROP_FRAME_COUNT)) - int(i < 4)):
            ok, frame = clip.read()
            assert ok
            # Compare the same unit of camera travel throughout the movie.
            if timeline[base+j]%1:continue
            small = cv.resize(frame, (round(frame.shape[1] * .36), 324), interpolation=cv.INTER_AREA)
            yield cv.cvtColor(small, cv.COLOR_BGR2GRAY)
        clip.release()


def speeds(suffix):
    flow = cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
    images = frames(suffix)
    previous = next(images)
    for current in images:
        velocity = flow.calc(previous, current, None)
        magnitude = cv.magnitude(velocity[:, :, 0], velocity[:, :, 1])
        yield np.percentile(magnitude[12:-12:4, 20:-20:4], 75)
        previous = current


for suffix, name in [('', 'Desktop'), ('-p', 'Portrait')]:
    travel = np.array(list(speeds(suffix)))
    assert travel.size == 899
    # Compare windows of 25 frame intervals before the final deliberate slowdown.
    pace = travel[:800].reshape(-1, 25).mean(axis=1)
    variation = pace.std() / pace.mean()
    print(name, 'variation', f'{variation:.1%}', 'maximum step', round(travel.max(), 2),
          'at frame', travel.argmax(), 'ending mean', round(travel[-25:].mean(), 2), flush=True)
    assert variation < .25, 'check the hill, orchard and approach for a change in pace'
    assert travel.max() < 3 * np.median(pace), 'check the largest step for a jump'
    assert travel[-25:].mean() < .25 * pace.mean(), 'check the final camera settle'
