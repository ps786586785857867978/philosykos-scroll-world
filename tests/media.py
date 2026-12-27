"""Decode every clip. Check dimensions, lengths, blank frames and shared endpoint error."""
from pathlib import Path
import cv2 as cv
import numpy as np
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'production'))
from samples import STOPS,timeline
root=Path(__file__).resolve().parents[1]/'public'/'grove'
index=json.loads((root/'frames.js').read_text().split('=',1)[1].strip().rstrip(';'))
assert index['times']==timeline
for suffix,width in [('',1600),('-p',720)]:
    last=None
    for i,(start,end) in enumerate(zip(STOPS,STOPS[1:]),1):
        name=f'{i}{suffix}.mp4'
        expected=timeline.index(end)-timeline.index(start)+1
        assert len(index[name]['offsets'])==expected+1
        v=cv.VideoCapture(str(root/name))
        assert v.isOpened() and abs(v.get(cv.CAP_PROP_FPS)-30)<.01
        count=0
        while True:
            ok,frame=v.read()
            if not ok:break
            assert frame.shape==(900,width,3)
            assert frame[::10,::10].std()>8
            if count==0 and last is not None:
                error=cv.absdiff(last,frame).mean()
                print(name,'join mean channel error',round(error,3))
                assert error<4
            last=frame
            count+=1
        assert count==expected,(name,count)
        v.release()
        print(name,count,'frames OK')
