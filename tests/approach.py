"""Measure motion in the encoded images sampled on a 30 Hz chapter click."""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'production'))
from samples import STOPS,timeline,distance
root=Path(__file__).resolve().parents[1]/'public'/'grove'
cv.setNumThreads(2)
flow=cv.DISOpticalFlow_create(cv.DISOPTICAL_FLOW_PRESET_FAST)
for suffix in ['', '-p']:
    for i,(start,end) in enumerate(zip(STOPS,STOPS[1:])):
        clip=cv.VideoCapture(str(root/f'{i+1}{suffix}.mp4'))
        times=np.array(timeline[timeline.index(start):timeline.index(end)+1])
        for edge,sign in [(start,1),(end,-1)]:
            indices=[int(np.abs(times-edge-sign*distance(k)).argmin()) for k in range(0,40,2)]
            first=min(indices)
            clip.set(cv.CAP_PROP_POS_FRAMES,first)
            frames={}
            for n in range(first,max(indices)+1):
                ok,im=clip.read()
                assert ok
                if n in indices:
                    frames[n]=cv.resize(cv.cvtColor(im,cv.COLOR_BGR2GRAY),None,fx=.5,fy=.5,interpolation=cv.INTER_AREA)
            speeds=[]
            for a,b in zip(indices, indices[1:]):
                field=flow.calc(frames[a],frames[b],None)
                speeds.append(np.percentile(np.linalg.norm(field,axis=2),75)*2)
            # The first subpixel motion may be below codec precision in the
            # bottle macro. Check successive 133 ms windows, in actual pixels.
            windows=np.mean(np.reshape(speeds[:16],(4,4)),axis=1)
            print(suffix or 'wide',edge,sign,'pixels per draw',windows.round(2))
            assert windows[0]>0 and np.all(np.diff(windows)>0), 'frozen or uneven chapter approach'
        clip.release()
