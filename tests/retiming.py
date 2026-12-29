"""Measure movement over equal scroll intervals using the delivered timing profiles."""
import json
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'production'))
from timing import measure, MEDIA, STOPS

last = STOPS[-1]
raw = (MEDIA / 'motion.js').read_text()
profiles = json.loads(raw.split('=', 1)[1].strip().rstrip(';'))
frames = np.arange(last + 1)


def spread(cumulative, route, start, end, windows):
    boundaries = np.linspace(route[start], route[end], windows+1)
    motion = np.diff(np.interp(boundaries, route, cumulative))
    return motion.std() / motion.mean()


def check(suffix, keys, aspects):
    start, end = [np.array(profiles[key]) for key in keys]
    for aspect, steps in zip(aspects, measure(suffix, aspects)):
        scale = (aspect-aspects[0])/(aspects[-1]-aspects[0])
        distance = start + scale*(end-start)
        assert len(distance) == len(frames)
        assert distance[0] == 0 and distance[-1] == last
        assert np.all(np.diff(distance) > 0)
        # Even with the shortest supported document, the scroll positions
        # of adjacent master frames must remain distinct.
        pixels = np.round(distance*8500/last)
        assert np.all(np.diff(pixels) >= 1)
        cumulative = np.r_[0, steps.cumsum()]
        # Test camera travel separately from the slower fruit and bottle shots.
        # Also report the full journey so the intentional holds stay visible.
        for lo, hi, windows in [(92, 764, 48), (0, last, 32)]:
            before = spread(cumulative, frames, lo, hi, windows)
            after = spread(cumulative, distance, lo, hi, windows)
            print(f'Aspect {aspect:.3f}, {lo}–{hi}: {before:.1%} -> {after:.1%}', flush=True)
            if lo == 92:
                assert after < min(.08, before*.25), 'uneven camera travel'
            else:
                assert after < before*.6, 'unexplained variation across full journey'
        # Inspect the actual scroll needed to ripen and split the fig, and
        # bound abrupt timing changes at the old tree in either direction.
        assert 72 <= distance[60]-distance[20] <= 86
        start_split = 38 if suffix else 48
        assert 17 <= distance[start_split+9]-distance[start_split] <= 21
        assert np.max(np.abs(np.diff(np.log(np.diff(distance))))) < .4


check('', ('squareWide', 'wide'), [1.1, 1.6, 16/9])
check('-p', ('phone', 'tablet'), [.46, .60, .8])
