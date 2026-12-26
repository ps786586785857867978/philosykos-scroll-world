"""Reproject the Cycles views along the animated cameras and write four seekable legs per layout.
Run from the working directory containing renders/ and project.so."""
from motion import *
import numpy as np, cv2 as cv, sys, os, subprocess as sp, ctypes as ct
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'public'/'grove'
cv.setNumThreads(2)
project=ct.CDLL('./project.so').project
project.argtypes=[ct.c_int,ct.c_int,ct.c_void_p,ct.c_void_p]+[ct.c_float]*5
project.restype=None
H,W=900,1600
Y,X=np.mgrid[:H,:W].astype('f')
cam_map=np.empty((H,W,2),'f')
class View:
    def __init__(self,i):
        self.i=i
        self.img=cv.imread(f'renders/{i+1}.png')
        self.f=W*LENSES[i]/36.
        z=np.load(f'renders/{i+1}.npy')
        # Convert Cycles ray length to inverse axial depth, suppress isolated grass samples.
        q=np.sqrt(1+((X-W/2)**2+(Y-H/2)**2)/self.f**2)/z
        self.q=cv.bilateralFilter(cv.medianBlur(q,5),7,.065,3).clip(.002,[1.45,.48,.56,.52,1.63][i])
        # Separate the close branch. Reveal sky under leaves as they pass the lens.
        if i==0:
            branch=((self.q>.80)&(Y<H*.47)).astype('uint8')*255
            self.mask=cv.GaussianBlur(branch,(7,7),1.25)
            self.figs=self.img
            small=cv.resize(self.img,(400,225),interpolation=cv.INTER_AREA)
            cut=cv.dilate(cv.resize(branch,(400,225)),np.ones((5,5),'uint8'))
            behind=cv.resize(cv.inpaint(small,cut,4,cv.INPAINT_NS),(W,H),interpolation=cv.INTER_CUBIC)
            self.img=np.where(cv.dilate(branch,np.ones((9,9),'uint8'))[:,:,None]>0,behind,self.img)
            self.q[branch>0]=.005
        self.raw=self.q.copy()
        if i==4:
            # Glass and liquid have multiple surfaces. Keep the label and bottle rigid.
            self.q[:]=1/.80
        else:
            # Use a continuous depth surface across noisy foliage and narrow trunks.
            coarse=cv.resize(self.q,(W//8,H//8),interpolation=cv.INTER_AREA)
            self.q=cv.resize(cv.GaussianBlur(coarse,(0,0),[4,5,10,7][i]),(W,H),interpolation=cv.INTER_CUBIC)
    def at(self,f):
        project(W,H,self.q.ctypes.data,cam_map.ctypes.data,self.f,*pose(self.i,f))
        img=cv.remap(self.img,cam_map,None,cv.INTER_LINEAR,borderMode=cv.BORDER_REFLECT)
        if self.i==0:
            x,y,z,l=pose(0,f)
            scale=l*.8/(.8-z)
            m=np.array([[scale,0,W/2*(1-scale)-self.f*x*scale/.8],
                        [0,scale,H/2*(1-scale)+self.f*y*scale/.8]])
            part=cv.warpAffine(self.figs,m,(W,400))
            mask=cv.warpAffine(self.mask,m,(W,400)).astype('f')[:,:,None]/255.
            img[:400]=img[:400]*(1-mask)+part*mask
            if f==0: img=self.figs.copy()
        if self.i==4 and f<=ROLL_END:
            # The shell is separately path traced with matching lights. Use the
            # same depth buffer to occlude it with the closer fig and bottle.
            a=cv.imread('renders/roll/%04d.png'%(max(f,ROLL_START)+1),cv.IMREAD_UNCHANGED)
            if a is None: raise FileNotFoundError('missing coconut animation')
            if f<ROLL_START:
                # Match the shell's starting pose to the approach camera.
                x,y,z,l=pose(4,f)
                x0,y0,z0,l0=pose(4,ROLL_START)
                sc=l/l0*(.874-z0)/(.874-z)
                m=np.array([[sc,0,640*(1-sc)+1280*84/36*l*(x0-x)/(.874-z)],
                            [0,sc,360*(1-sc)+1280*84/36*l*(y-y0)/(.874-z)]])
                a=cv.warpAffine(a,m,(640,720))
            a=cv.resize(a,(800,H))
            # Match the leading edge of the foreground stone in the reprojected plate.
            # The near lip hides the bottom of the shell as it passes behind the fig.
            drop=round(4+max(0,f-411)**2*.05)
            a=cv.warpAffine(a,np.float32([[1,0,0],[0,1,drop]]),(800,H))
            alpha=a[:,:,3].astype('f')/255
            if alpha.max()>.52:
                yy,xx=np.where(alpha>.5)
                left=img[:,:800]
                near=cv.remap(self.raw,cam_map[:,:800],None,cv.INTER_LINEAR)
                visible=np.clip((1.229-near)*28,0,1)
                shadow=np.exp(-((X[:,:800]-float(xx.mean()))/143)**2-((Y[:,:800]-float(yy.max())+4)/25)**2)
                shadow*=min(1.,xx.max()/185.)
                region=left*(1-.48*shadow[:,:,None])
                w=(alpha*visible)[:,:,None]
                left[:]=np.clip(region*(1-w)+a[:,:,:3]*[.90,.96,1.06]*w,0,255)
        return img

def phone_center(f):
    # Linger on the foreground figs and follow the coconut before settling on the label.
    keys=[(0,.206),(50,.41),(100,.445),(200,.491),(300,.527),(356,.42),(389,.223),(407,.192),(443,.461),(450,.461)]
    for (a,x),(b,y) in zip(keys,keys[1:]):
        if f<=b: return x+(y-x)*smooth((f-a)/(b-a))
    return .45

def stream(name,w,h,gop,quality):
    return sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r','30','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','2','-pix_fmt','yuv420p','-crf',str(quality),'-g',str(gop),'-keyint_min',str(gop),'-sc_threshold','0','-bf','0','-movflags','+faststart',str(out/name)],stdin=sp.PIPE)

def leg(i):
    start,end=LANDINGS[i:i+2]
    a,b=View(i),View(i+1)
    # A moving band of warm light carries the transition across the grove.
    # Stagger the dissolve spatially so fine edges don't smear across the whole screen.
    mid=[50,150,250,353][i]
    sun=[(.36,.48),(.4,.36),(.44,.55),(.41,.70)][i]
    dist=np.hypot(X/W-sun[0],(Y/H-sun[1])*.63)
    contour=cv.GaussianBlur(cv.cvtColor(a.img,cv.COLOR_BGR2GRAY),(0,0),16).astype('f')/255
    gate=dist*1.12-.26*contour
    gate=(gate-gate.min())/(gate.max()-gate.min())
    desktop=stream(f'{i+1}.mp4',W,H,8,21)
    portrait=stream(f'{i+1}-p.mp4',720,H,4,20)
    for f in range(start,end+1):
        p=(f-mid+16)/32
        if p<=0: im=a.at(f)
        elif p>=1: im=b.at(f)
        else:
            t=np.clip(p*2.35-gate*1.35,0,1)
            t=(t*t*(3-2*t))[:,:,None]
            mixed=a.at(f)*(1-t)+b.at(f)*t
            light=4*t*(1-t)*(.13 if i<3 else .07)
            im=np.clip(mixed+(255-mixed)*light*np.array([.50,.86,1.],dtype='f'),0,255).astype('uint8')
        x=max(360,phone_center(f)*W)
        phone=cv.getRectSubPix(im,(720,H),(x-.5,H*.5-.5))
        if f in (start,end):
            num=LANDINGS.index(f)+1
            for suffix,data in [('',im),('-p',phone)]:
                cv.imwrite(str(out/f'{num}{suffix}.webp'),data,[cv.IMWRITE_WEBP_QUALITY,90])
        if f%10==0 or f in (mid,394,409,418,425,435):
            cv.imwrite(f'renders/test{f}.jpg',cv.resize(im,(720,405),interpolation=cv.INTER_AREA))
            cv.imwrite(f'renders/m{f}.jpg',cv.resize(phone,(360,450),interpolation=cv.INTER_AREA))
        desktop.stdin.write(im.tobytes())
        portrait.stdin.write(phone.tobytes())
    for encoder in (desktop,portrait):
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError('ffmpeg failed')
    print('Encoded',i+1,start,end,flush=True)
for arg in sys.argv[1:]: leg(int(arg)-1)
