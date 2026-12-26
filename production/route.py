"""One continuous lane, shared by the Blender preview and the offline renderer."""
import numpy as np
from motion import macro_pose
STOPS=[0,160,320,480,719]
MACRO=600
def path(y):
    return -.23+.81*np.sin(y*.215-.84)*np.clip(y/9,0,1)-1.10*np.exp(-((y-92.7)/3.2)**2)
def terrain(x,y):
    # Re-space the grove for a single camera move. Retain the stone's original elevation.
    x,y=np.asarray(x),np.asarray(y)
    z=np.mean([np.interp(y+d,[-4,3,13,26,30,44,52,84,95,101,130,220],
                   [.10,.04,.48,1.63,1.60,-4.55,-6.55,-6.61,-5.54,-5.52,-6.5,-9]) for d in (-2,0,2)],axis=0)
    z+=.14*np.sin(y*.39+x*.27)*np.sin(x*.65-y*.31)+.03*np.cos(x*2.7+y*1.6)+.02*np.sin(x*5-y*3)
    z+=np.minimum(1,abs(x)/8)*(.5*np.sin(y*.24+x*.27)+.86*np.sin(x*.41-y*.13))
    z+=np.maximum(0,abs(x)-16)*(.14+.072*np.cos(y*.14))
    return z-.081*np.exp(-((x-path(y))/.62)**2)
def trees():
    # Coordinates are independent of frame number and view direction.
    r=np.random.default_rng(77)
    places=[(3.05,13,1,1.26,2.62),(-7,17,7,1.1,.7),(-4.3,25.5,4,1.1,3.8),
            (8.5,21,5,1.04,4.2),(6.1,32,8,1.13,3),(-7.3,36,5,1.05,1),
            (-12,24,1,1.17,5.1),(12,31,5,1.3,1.8),(2.35,98.6,3,1.72,2.4)]
    for y in np.arange(49.5,82,5.55):
        for j in range(-5,7):
            x=(j-.5)*6.6+r.uniform(-.42,.42)
            places.append((x,y+r.uniform(-.37,.37),r.choice([1,4,5,7,8]),r.uniform(.82,1.08),r.uniform(0,6.28)))
    for i in range(60):
        x=r.uniform(-42,42)
        y=r.uniform(103,147)
        if abs(x)<6 and y<120:continue
        places.append((x,y,r.choice([4,5,7,8]),r.uniform(.85,1.47),r.uniform(0,6.28)))
    return [(x,y,float(terrain(x,y)-s*.17),s,a,int(k)) for x,y,k,s,a in places]
def spline(keys,frames):
    times=np.array(keys)[:,0]
    v=np.array(keys)[:,1:]
    slopes=np.diff(v,axis=0)/np.diff(times)[:,None]
    d=(slopes[:-1]+slopes[1:])*.5
    d=np.where(slopes[:-1]*slopes[1:]>0,np.sign(d)*np.minimum(abs(d),2.3*np.minimum(abs(slopes[:-1]),abs(slopes[1:]))),0.)
    d=np.vstack([slopes[0],d,slopes[-1]*0])
    i=(np.searchsorted(times,frames)-1).clip(0,len(v)-2)
    span=(times[i+1]-times[i])[:,None]
    t=((frames-times[i])[:,None]/span).clip(0,1)
    return v[i]+(v[i+1]-v[i])*t*t*(3-2*t)+span*t*(1-t)*((1-t)*d[i]-t*d[i+1])
def cameras():
    # frame, xyz (metres), yaw and pitch (degrees), focal length (mm)
    keys=[
    [0,0,0,1.08,1.98,7.3,30],[12,.012,.22,1.077,2.35,7.3,30],
    [24,.036,.84,1.08,3.4,6.9,29.4],[52,.18,5.9,1.32,4.3,6.2,27.5],
    [84,.30,12.4,1.96,-2.8,3,25.7],[116,-.30,19.5,2.49,-4.4,1,26],
    [142,-.82,25.6,3.24,2.45,-4.8,27.5],[160,-.74,29.1,3.48,4.2,-9.6,29],
    [188,.09,33.2,2.88,2.5,-13.1,28],[220,.61,38.2,1.18,-2.4,-15.8,26.5],
    [260,-.04,45.1,-3.04,-3.7,-9.9,25],[290,-.68,50.4,-4.64,1.9,-1.3,25.2],
    [320,-.68,55.4,-5.04,2.55,3.2,26],[375,.24,65.6,-5.17,-2.3,3.3,24.8],
    [427,-.52,75.2,-5.03,.82,2.6,25.5],[458,-.49,80,-5.08,2,4.4,26],
    [480,-.75,83.5,-5.01,4.65,7.9,28.5],[515,-1.28,89,-4.81,10.6,8.6,28],
    [536,-1.73,91.91,-4.62,18.3,3.86,29],[550,-1.80,93.22,-4.70,24.4,-4.9,31.8],
    [566,-1.39,94.18,-4.88,27.7,-6.85,37.5],[580,-1.095,94.71,-4.975,28.45,-5.54,52],
    [592,-1.003,94.88,-5.005,28.56,-3.77,76],[600,-.9958,94.8932,-5.0071,28.565,-3.5763,84]]
    poses=spline(keys,np.arange(MACRO+1))
    yaw,pitch=np.deg2rad(poses[:,3:5]).T
    r=np.stack([np.cos(yaw),-np.sin(yaw),yaw*0],1)
    f=np.stack([np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)],1)
    u=np.cross(r,f)
    out=np.column_stack([poses[:,:3],poses[:,5],r,yaw*0,u,yaw*0,f,yaw*0])
    for i in range(332,451):
        x,y,z,l=macro_pose(i)
        a=out[MACRO].copy()
        a[:3]+=x*r[-1]+y*u[-1]+z*f[-1]
        a[3]*=l
        out=np.vstack([out,a])
    return out.astype('f')
if __name__=='__main__':cameras().tofile('trip/camera.bin')
