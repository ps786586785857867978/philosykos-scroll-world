"""Timing of the calibrated bottle move in the original still-life scene."""
ROLL_START, ROLL_END = 394, 440

def macro_pose(frame):
    # Local camera axes (right, up, forward, focal length ratio).
    t=1-(1-(frame-331)/119)**2
    return .003*t,-.003*t,.061*t,1+.055*t
