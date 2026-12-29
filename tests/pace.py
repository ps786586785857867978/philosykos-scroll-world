"""Estimate apparent camera speed on the delivered video, independent of scrolling."""
from pathlib import Path
import cv2 as cv
import numpy as np
import argparse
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


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--constant-speed', action='store_true',
                    help='also enforce the older Metal render’s global speed limits')
args = parser.parse_args()
for suffix, name in [('', 'Desktop'), ('-p', 'Portrait')]:
    travel = np.array(list(speeds(suffix)))
    assert travel.size == 899
    # Compare windows of 25 frame intervals before the final deliberate slowdown.
    pace = travel[:800].reshape(-1, 25).mean(axis=1)
    variation = pace.std() / pace.mean()
    print(name, 'variation', f'{variation:.1%}', 'maximum step', round(travel.max(), 2),
          'at frame', travel.argmax(), 'ending mean', round(travel[-25:].mean(), 2), flush=True)
    if args.constant_speed:
        assert variation < .25, 'check the hill, orchard and approach for a change in pace'
        assert travel.max() < 3 * np.median(pace), 'check the largest step for a jump'
    # A sustained pan in the final Blender film is much faster than the
    # bottle close-up. Detect isolated jumps relative to the surrounding
    # 11 frames, allowing half a pixel of optical-flow noise at rest.
    local = np.array([np.median(travel[max(0,i-5):i+6]) for i in range(len(travel))])
    spike = np.argmax(travel - 2*local)
    assert np.all(travel < 2*local + .5), f'isolated motion spike at {spike}'
    assert np.all(pace > 0), 'frozen section before the bottle'
    assert travel[-25:].mean() < .25 * pace.mean(), 'check the final camera settle'
