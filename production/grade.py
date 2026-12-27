"""Supersample, soften background at the macro focus pull and grade one frame at a time."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,os
from route import timing
clock=timing(bool(os.getenv('PORTRAIT')))
cv.setNumThreads(3)
out=Path('portrait' if os.getenv('PORTRAIT') else 'cine')
if os.getenv('INBETWEEN'):
    from samples import extra
    clock=np.interp(extra,np.arange(len(clock)),clock)
    out=Path('micro-p' if os.getenv('PORTRAIT') else 'micro')
out.mkdir(exist_ok=True)
def ease(a,b,x):
    t=min(1.,max(0.,(x-a)/(b-a)))
    return t*t*(3-2*t)
def grade(im,i):
    im=cv.resize(im,(1600,900),interpolation=cv.INTER_AREA)
    im=cv.GaussianBlur(im,(3,3),.56)
    pic=cv.cvtColor(im,cv.COLOR_RGBA2BGR)
    if clock[i]>544:
        # Use the per-pixel focus pass so the trees blur behind the glass.
        t=ease(544,609,clock[i])
        matte=im[:,:,3].copy()
        half=cv.resize(im,(400,225),interpolation=cv.INTER_AREA).astype('f')
        a=half[:,:,3:]/255.
        half[:,:,:3]*=a
        half=cv.GaussianBlur(half,(0,0),.40+3.26*t)
        b=np.uint8(np.clip(half[:,:,:3]*255/np.maximum(half[:,:,3:],.3),0,255))
        blur=cv.cvtColor(cv.resize(b,(1600,900)),cv.COLOR_RGB2BGR)
        mask=cv.cvtColor(cv.convertScaleAbs(matte,alpha=min(1,t*6)),cv.COLOR_GRAY2BGR)
        pic=cv.add(cv.multiply(blur,mask,scale=1/255),cv.multiply(pic,255-mask,scale=1/255))
    # Broad glow driven only by sunlit areas, with a fixed exposure throughout the walk.
    low=cv.resize(pic,(160,90),interpolation=cv.INTER_AREA)
    hot=cv.subtract(cv.cvtColor(low,cv.COLOR_BGR2GRAY),150)
    bloom=cv.GaussianBlur(hot,(0,0),4)
    glow=cv.resize(bloom,(1600,900),interpolation=cv.INTER_LINEAR)
    pic=cv.addWeighted(pic,.977,cv.cvtColor(glow,cv.COLOR_GRAY2BGR),.22,0)
    return cv.transform(pic,np.float32([[.928,.078,.018,1],[.036,.947,.05,-4],[.012,.076,.967,-4]]))
if __name__=='__main__':
    w,ms,start,end,step=map(int,sys.argv[1:])
    h=w*9//16
    for i in range(start,end+1,step):
        buf=sys.stdin.buffer.read(w*h*4)
        if len(buf)!=w*h*4:raise RuntimeError('frame missing: '+str(i))
        im=grade(np.frombuffer(buf,np.uint8).reshape(h,w,4),i)
        if not cv.imwrite(str(out/f'{i:04d}.jpg'),im,[cv.IMWRITE_JPEG_QUALITY,97]):raise IOError(i)
