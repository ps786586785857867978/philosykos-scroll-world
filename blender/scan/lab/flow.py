# follow every small patch from one frame to the next, and see how much of its look is lost on the way
import sys,cv2,numpy as np
def loss(a,b,lo=540):
    ga,gb=[cv2.cvtColor(np.clip(x,0,255).astype(np.uint8),cv2.COLOR_BGR2GRAY) for x in (a,b)]; d=cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(0); fl=d.calc(cv2.GaussianBlur(ga,(0,0),1.),cv2.GaussianBlur(gb,(0,0),1.),None); h,w=ga.shape; y,x=np.mgrid[0:h,0:w].astype(np.float32)
    s=cv2.remap(gb.astype(np.float32),x+fl[...,0],y+fl[...,1],cv2.INTER_CUBIC); g=ga.astype(np.float32); c=slice(20,w-20); r=np.abs(s-g)[lo:h-20,c].mean(); t=np.abs(g-cv2.GaussianBlur(g,(0,0),6))[lo:h-20,c].mean(); return r,t,r/t
def report(nm,F):
    q=np.array([loss(a,b) for a,b in zip(F,F[1:])]).mean(0); print(nm,'lost',q[0].round(2),'detail',q[1].round(2),'share',q[2].round(3),flush=True)
