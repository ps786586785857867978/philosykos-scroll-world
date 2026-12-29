"""Measure movement over equal scroll intervals using the delivered timing profiles."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'production'))
from timing import measure, MEDIA, STOPS

last = STOPS[-1]
knots = np.r_[np.arange(0, last, 4), last]
raw = (MEDIA / 'motion.js').read_text()
profiles = json.loads(raw.split('=', 1)[1].strip().rstrip(';'))
frames = np.arange(last + 1)


def spread(cumulative, route, end):
    # Compare 32 equal scroll windows through the same footage. Include the
    # final product settle separately so its deliberate slowdown is visible.
    boundaries = np.linspace(0, route[end], 33)
    motion = np.diff(np.interp(boundaries, route, cumulative))
    return motion.std() / motion.mean()


def check(suffix, keys, aspects):
    start, end = [np.array(profiles[key]) for key in keys]
    for aspect, steps in zip(aspects, measure(suffix, aspects)):
        scale = (aspect-aspects[0])/(aspects[-1]-aspects[0])
        distance = np.interp(frames, knots, start + scale*(end-start))
        assert distance[0] == 0 and distance[-1] == last
        assert np.all(np.diff(distance) > 0)
        # Even with the shortest supported document, the scroll positions
        # of adjacent master frames must remain distinct.
        pixels = np.round(distance*8500/last)
        assert np.all(np.diff(pixels) >= 1)
        cumulative = np.r_[0, steps.cumsum()]
        for stop in (800, last):
            before = spread(cumulative, frames, stop)
            after = spread(cumulative, distance, stop)
            print(f'Aspect {aspect:.3f}, through {stop}: {before:.1%} -> {after:.1%}', flush=True)
            assert after < before*.5, 'variation should at least halve'
            if stop == 800:
                assert after < .25, 'uneven travel before the final slowdown'


check('', ('squareWide', 'wide'), [1.1, 1.6, 16/9])
check('-p', ('phone', 'tablet'), [.46, .60, .8])
