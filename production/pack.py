"""Pack fixed planting and Blender geometry for offline Metal rendering."""
import numpy as np, cv2 as cv, sys, os, struct
from pathlib import Path
from route import *
root=Path('trip')
cv.setNumThreads(2)
textures=['dry_ground_rocks_Diffuse.jpg','forrest_ground_01_Diffuse.jpg','bark_platanus_Diffuse.jpg']
def tex(name):
    if not name:return 2
    if name not in textures:textures.append(str(name))
    return textures.index(name)
single=np.array([[0,0,0,1,1,0,0,0]],'f')
def batch(file,v,t,ins=single,radius=500,reach=500):
    if len(ins)==0 or not len(t):return
    file.write(struct.pack('iiiff',len(v),len(t)*3,len(ins),radius,reach))
    np.asarray(v,'f').tofile(file)
    np.asarray(t,'i').tofile(file)
    np.asarray(ins,'f').tofile(file)
def read(name,cell=0):
    a=np.load(root/(name+'.npz'))
    v,n,uv,t,ids,k,tx=[a[s] for s in ['v','n','uv','t','ids','mat','tex']]
    if cell:
        ix=np.floor(v/cell).astype(np.int64)
        code=ix[:,0]*2**40+ix[:,1]*2**22+ix[:,2]*16+ids
        _,keep,idx=np.unique(code,return_index=True,return_inverse=True)
        t=idx.ravel()[t]
        t=t[(t[:,0]!=t[:,1])&(t[:,0]!=t[:,2])&(t[:,1]!=t[:,2])]
        v,n,uv,ids=(q[keep] for q in (v,n,uv,ids))
    layer=np.array([tex(q) for q in tx])[ids]
    mat=np.full(len(v),int(k))
    if k==2 and len(tx)>1:mat=np.where(ids==0,2,np.where(ids==6,4,3))
    if k==6:mat=np.where(ids==0,8,np.where(ids==1,13,6))
    if k==9:mat=np.where(ids==0,8,9)
    if k==7:mat=np.where(ids==0,8,7)
    return np.column_stack([v,mat,n,layer,uv,v[:,2],ids]).astype('f'),t
def scatter(x,y,s,a,b=0,c=0):
    return np.column_stack([x,y,terrain(x,y)-.012,s,np.cos(a),np.sin(a),np.broadcast_to(b,len(x)),np.broadcast_to(c,len(x))])
def build():
    with open(root/'land.bin','wb') as file:
        # Fine central strip, wider wings with vertices shared along the seams.
        axis=np.r_[np.linspace(-95,-12,144,endpoint=False),np.linspace(-12,12,351,endpoint=False),np.linspace(12,95,145)]
        x,y=np.meshgrid(axis,np.r_[np.linspace(-2,102,1510,endpoint=False),np.linspace(102,170,152)])
        z=terrain(x,y)
        gy,gx=np.gradient(z,y[:,0],axis)
        nx=len(axis)
        p=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
        t=np.stack([p,p+1,p+nx,p+1,p+nx+1,p+nx],1).reshape(-1,3)
        trail=np.abs(x-path(y))
        v=np.stack([x,y,z,z*0,-gx,-gy,z*0+1,z*0,x/2,y/2,trail,z*0],-1)
        batch(file,v.reshape(-1,12),t)
        forest=np.array(trees())
        for number in [1,3,4,5,7,8]:
            for far in [False,True]:
                m=(forest[:,5]==number)&(((abs(forest[:,0])>7)|(forest[:,1]>102))==far)
                if not m.any():continue
                x,y,z,s,a,k=forest[m].T
                ins=np.column_stack([x,y,z,s,np.cos(a),np.sin(a),np.sin(y*42),np.ones(len(x))])
                for name,cell in [('trunk',.065 if far else .007 if number==3 else .021),('crown',.095 if far else .038)]:
                    v,t=read(name+str(number),cell)
                    batch(file,v,t,ins,10)
                    print(name,number,far,len(t),len(ins),flush=True)
        for q in sorted(root.glob('[brs][0-9]*.npz')):
            name=q.stem
            v,t=read(name, .012 if name.startswith('r') else .001 if name.startswith('s') else 0)
            if name in ['r104','r105','r106']:
                v[:,1]-=24
                v[:,2]+=terrain(*v[:,:2].mean(0))-v[:,2].min()-.14
            if name[0]=='b':continue # retain the source textures in the atlas
            if name[0]=='s':
                v[:,11]=int(name[1:])
            center=v[:,:3].mean(0).copy()
            v[:,:3]-=center
            ins=single.copy()
            ins[0,:3]=center
            batch(file,v,t,ins,2,190)
        for placement in outcrop():
            v,t=read('r'+str(placement[0]),.014)
            A,offset=place_rock(v,placement)
            v[:,:3]=v[:,:3]@A.T+offset
            v[:,4:7]=v[:,4:7]@A.T
            center=v[:,:3].mean(0).copy()
            v[:,:3]-=center
            ins=single.copy()
            ins[0,:3]=center
            batch(file,v,t,ins,3,190)
    rng=np.random.default_rng(128)
    with open(root/'flowers.bin','wb') as file:
        for i,count,area,cell,reach in [(0,1600,8,.0042,24),(1,1800,8,.0042,24),(2,1550,8,.0042,24),(3,2900,5,.0085,17),(6,240,6,.0048,24),(7,1670,1.8,.009,14)]:
            x,y=rng.uniform(-area,area,count),rng.uniform(1.6,108,count)
            lane=np.abs(x-path(y))
            drift=np.sin(x*1.35+y*.49)+np.sin(y*.78-x*1.03)+.53*np.sin(y*.29)
            m=((lane>.53)&(drift>-.42 if i<3 else drift<1.6)) if i!=7 else (y>44)
            m&=np.hypot(x+.69,y-95.47)>1.35
            # Keep red petals and stems out of the macro sightline.
            m&=~((y>93)&(abs(x+.62-(y-95.6)*.51)<2.4))
            if i<3:m&=(y<50)|(y>84)|(rng.random(count)<.21)
            x,y=x[m],y[m]
            if i in (0,1,2,6):
                local=np.random.default_rng(2160+i)
                drifts=[(-1.98,94.98),(.64,95.12),(-2.01,95.93),(-.02,94.71),(-2.01,94.1),(1.6,94.8),(-3.9,93.15)]
                pts=np.vstack([local.normal(xy,[.18,.19],size=(7 if i==6 else 3,2)) for xy in drifts])
                x,y=np.r_[x,pts[:,0]],np.r_[y,pts[:,1]]
            # Leave a clear envelope around the still life, including the lean of flower stems.
            visible=((abs(y-95.51)>.88)|(x< -1.78)|(x>.20))
            x,y=x[visible],y[visible]
            v,t=read('plant'+str(i),cell)
            if i==7:
                v[:,2]+=.022
            ins=scatter(x,y,rng.uniform(.78,1.38,len(x)),rng.uniform(0,6.28,len(x)),rng.random(len(x)))
            close=np.hypot(x+.65,y-95.4)<2.25
            ins[close,3]*=(.78 if i<3 else .92)
            ins[:,7]=-(reach+12)
            batch(file,v,t,ins,1.1,reach+12)
            print('plant',i,len(t),len(ins))
        # Tufts of fine blades. Shorter and thinner toward the footpath.
        for j in range(7):
            count=11000
            x,y=rng.uniform(-16,16,count),rng.uniform(.5,121,count)
            d=np.abs(x-path(y))+.16*np.sin(x*4+y*3)+.09*np.sin(y*6)
            m=(d>rng.uniform(.32,.68,count))&(np.hypot(x+.69,y-95.47)>.739)
            m&=~((y>95.1)&(y<96.5)&(abs(x+.62-(y-95.6)*.51)<.71))
            x,y,d=x[m],y[m],d[m]
            thick=np.clip(.54+.23*np.sin(1.44*x+y*.91)+.21*np.cos(y*.68-x*.59)+.14*rng.standard_normal(len(d)),0,1)
            ins=scatter(x,y,(.48+thick)*np.clip((d-.18)/.94,.39,1),rng.uniform(0,6.28,len(x)),thick,rng.random(len(x)))
            n=52
            a=rng.uniform(0,6.28,n)
            b=rng.uniform(0,6.28,n)
            dx,dy=np.cos(a),np.sin(a)
            h=rng.uniform(.135,.46,n)
            w=rng.uniform(.003,.011,n)
            lean=rng.uniform(.05,.29,n)
            length=rng.uniform(.005,.145,n)
            rx,ry=np.cos(b)*length,np.sin(b)*length
            blade=[]
            for u,side in [(0,-1),(0,1),(.62,-.52),(.62,.52),(1,0)]:
                bend=u**1.8*lean
                blade.append(np.column_stack([rx+dx*bend+side*w*dy,ry+dy*bend-side*w*dx,h*u-.018,h*0+8,-dx,-dy,h*0+u,h*0,h*0,h*0,h*0+u,h]))
            v=np.vstack(blade)
            t=np.array([[0,1,2],[2,1,3],[2,3,4]])[:,:,None]*n+np.arange(n)
            batch(file,v,t.transpose(2,0,1).reshape(-1,3),ins,1,51)
    with open(root/'atlas.bin','wb') as stream:
        print(textures)
        (root/"textures.txt").write_text(repr(textures))
        for f in textures:
            im=cv.imread(str(root/f))
            rgba=cv.cvtColor(cv.resize(im,(1024,1024),interpolation=cv.INTER_AREA),cv.COLOR_BGR2RGBA)
            rgba[::-1].tofile(stream)
    product=cv.imread('renders/5.png')
    cv.cvtColor(product,cv.COLOR_BGR2RGBA).tofile(root/'macro.bin')
    sky=cv.imread(str(root/'evening.hdr'),-1)
    sky=cv.resize(sky,(4096,2048),interpolation=cv.INTER_AREA)
    sky=np.clip((sky*1.22/(sky+.58))**.61,0,1)
    cv.cvtColor((sky*255).astype('uint8'),cv.COLOR_BGR2RGBA).tofile(root/'sky.bin')
if __name__=='__main__':build()
