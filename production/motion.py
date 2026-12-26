"""Frame numbers are zero based in the player and one based inside Blender."""
import math
LANDINGS = (0, 100, 200, 300, 450)
LENSES = (30,32,28,29,84)
ROLL_START, ROLL_END = 394, 440

def clamp(x):
    return min(1., max(0., x))

def smooth(x):
    x=clamp(x)
    return x*x*(3-2*x)

def pose(i, frame):
    # Local camera axes (right, up, forward, focal length ratio).
    # Walk through the first row, descend into the grove, then lean into the still life.
    start,end=[(0,66),(33,166),(133,266),(233,376),(331,450)][i]
    t = clamp((frame-start)/(end-start))
    if i==4:
        t=1-(1-t)**2
    else:
        t=t*.44+smooth(t)*.56
    length=[.295,1.27,1.13,1.6,.083][i]
    right=[.033,-.131,.061,-.133,.008][i]
    lift=[.009,.095,-.042,-.13,-.003][i]
    zoom=[.139,.165,.135,.235,.034][i]
    return (t*right, t*lift, t*length, 1+zoom*t)
