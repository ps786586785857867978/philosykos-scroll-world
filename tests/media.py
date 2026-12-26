"""Decode every clip. Check dimensions, lengths, blank frames and shared endpoint error."""
from pathlib import Path
import cv2 as cv
import numpy as np
root=Path(__file__).resolve().parents[1]/'public'/'grove'
for suffix,width in [('',1600),('-p',720)]:
    last=None
    for i,expected in enumerate([219,174,242,268],1):
        name=f'{i}{suffix}.mp4'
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
