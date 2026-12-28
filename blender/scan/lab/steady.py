"""Hold the ground still: every spot is averaged with itself a moment before and after, carried along by the ground's own smooth movement."""
import sys; sys.path.insert(0,(__import__('os').environ['GROVE'] + '/scan/lab')); from light import *
def load(f): z=np.load(f'lab/cache/{f:03d}.npz'); return z['im'].astype(np.float32),z['T'],z['sky'].astype(np.float32)
TN=.25; LET=6.
def far(T,sky): return np.maximum(-260*np.log(np.maximum(1-T/np.maximum(1-sky,1e-3),1e-5)),.05).astype(np.float32)
def field(T,sky,w,h,sg):      # a smooth distance for the ground and what stands on it
    v=(sky<.5).astype(np.float32); l=np.log(np.maximum(-260*np.log(np.maximum(1-T/np.maximum(1-sky,1e-3),1e-5)),.05))*v; k=lambda a:cv2.GaussianBlur(a.astype(np.float32),(0,0),sg); return np.exp(k(l)/np.maximum(k(v),1e-4)),v
from walk import ground, STONE, BASE, TOP
def low(T,sky,c,d,w,h,f=300.):      # 1 on the ground and in the grass, 0 from the trunks and leaves upwards
    r=-260*np.log(np.maximum(1-T/np.maximum(1-sky,1e-3),1e-5)); P=np.array(c.eye[:],np.float32)+d*r[...,None]; q=cv2.resize(P[...,:2].astype(np.float32),(w//4,h//4),interpolation=cv2.INTER_AREA); g=cv2.resize(ground(q[...,0],q[...,1]).astype(np.float32),(w,h)); m=np.clip((1.25-(P[...,2]-g))/.35,0,1)*(sky<.3); 
    for c0,r0,on in (((1.423,-12.859,1.222),.12,f<72),((STONE[0],STONE[1],BASE+TOP+.06),.62,f>600)):
        if on: m=m*np.clip((np.linalg.norm(P-np.array(c0,np.float32),axis=2)-r0)/.08,0,1)
    m=cv2.erode(cv2.medianBlur(m.astype(np.float32),5),np.ones((3,3))); return cv2.GaussianBlur(m,(0,0),2.)
def steady(f,get,span,sg=5.,tall=0,w=1600,h=900):
    im,T,sky=get(f); D,v=field(T,sky,w,h,sg); c=cam(f,tall,w,h); y,x=np.mgrid[0:h,0:w].astype(np.float32); d=((x+.5-c.cx)/c.f)[...,None]*np.array(c.R[:],np.float32)+((c.cy-y-.5)/c.f)[...,None]*np.array(c.U[:],np.float32)+np.array(c.F[:],np.float32); d/=np.linalg.norm(d,axis=2,keepdims=True); M=low(T,sky,c,d,w,h,f); P=np.array(c.eye[:],np.float32)+d*D[...,None]
    # a tall blade standing clear of the rest is followed at its own distance; everything else moves with the ground around it
    r=far(T,sky); near=np.clip((np.log(D)-np.log(r)-.10)/.12,0,1); near=cv2.GaussianBlur(near.astype(np.float32),(0,0),.7); De=np.exp(np.log(D)*(1-near)+np.log(np.minimum(r,D))*near); P=np.array(c.eye[:],np.float32)+d*De[...,None].astype(np.float32)
    t=cam(f+1,tall,w,h); go=float(np.linalg.norm(np.array(t.eye[:])-np.array(c.eye[:]))); off=np.abs(1/np.maximum(r,.3)-1/np.maximum(D,.3))*go*c.f*np.hypot((x-w/2)/c.f,(y-h/2)/c.f); off=cv2.GaussianBlur(cv2.dilate(off.astype(np.float32),np.ones((3,3))),(0,0),1.2); M=M*np.exp(-(off*span*.5/LET)**2)      # the few that swing past the lens stay sharp
    acc=im.copy(); tot=np.ones((h,w),np.float32)
    for g_ in range(int(np.ceil(f-span)),int(np.floor(f+span))+1):
        k=g_-f; wt=.5+.5*np.cos(np.pi*k/span)
        if abs(k)<1e-6 or wt<=1e-3 or not 0<=g_<=899: continue
        t=cam(f+k,tall,w,h); q=P-np.array(t.eye[:],np.float32); z=q@np.array(t.F[:],np.float32); u=(q@np.array(t.R[:],np.float32))/np.maximum(z,.02)*t.f+t.cx-.5; r=t.cy-(q@np.array(t.U[:],np.float32))/np.maximum(z,.02)*t.f-.5
        o=get(f+k); s=cv2.remap(o[0],u.astype(np.float32),r.astype(np.float32),cv2.INTER_CUBIC,borderMode=cv2.BORDER_REPLICATE); ok=((z>.05)&(u>0)&(u<w-1)&(r>0)&(r<h-1)).astype(np.float32); ro=cv2.remap(far(o[1],o[2]),u.astype(np.float32),r.astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE); e=np.log(np.linalg.norm(q,axis=2)/np.maximum(ro,.05)); ok=ok*np.exp(-(np.clip(np.where(e>0,e-TN,-e-.35),0,None)/.10)**2)      # not where something nearer has moved in front
        g=wt*ok*v; acc+=s*g[...,None]; tot+=g
    return im+(acc/tot[...,None]-im)*M[...,None]
if __name__=='__main__':
    import flow; C={}
    def get(f):
        if f not in C: C[f]=load(f)
        return C[f]
    f0=[get(f)[0] for f in (419,420,421)]; flow.report('single pictures',f0); T,sky=get(420)[1:]
    for LET,span in ((3.5,4.),(6.,4.)):
        F=[steady(f,get,span) for f in (419,420,421)]; flow.report(f'steadied over {span}, {LET}',F); cv2.imwrite(f'lab/st_{LET}.png',F[1].clip(0,255).astype(np.uint8))
    cv2.imwrite('lab/moved.png',(np.abs(F[1]-f0[1])*6).clip(0,255).astype(np.uint8))
