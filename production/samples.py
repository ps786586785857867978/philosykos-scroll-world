"""Additional camera positions for the slower portion of a chapter click."""
from route import STOPS,LENGTH,cameras
import numpy as np

# Preserve every original frame. Sample more densely towards each landing
# so an accelerating camera doesn't have to travel half a film frame to move.
# Match the integral of the site's 800 ms ramp at 60 camera frames/sec.
# Samples closer than .02 frames to a master pose reuse that pose.
def distance(t):
    x=t/48
    return 48*x*x*(.25+x*(.5-.25*x))
spacing=[d for d in map(distance,range(1,48)) if abs(d-round(d))>=.02]
extra=sorted(round(s+sign*u,3) for s in STOPS for sign in (-1,1) for u in spacing
             if 0<s+sign*u<LENGTH-1)
timeline=sorted([*range(LENGTH),*extra])
assert len(timeline)==len(set(timeline))
assert all(f<816 or f>862 for f in extra)  # rolling poses remain on the master clock
if __name__=='__main__':
    for portrait,name in [(False,'micro'),(True,'micro-p')]:
        path=np.zeros((LENGTH,16),'f')
        path[:len(extra)]=cameras(portrait,extra)
        path[:len(extra),7]=extra
        path.tofile('trip/'+name+'.bin')
    print(len(extra)-1)
