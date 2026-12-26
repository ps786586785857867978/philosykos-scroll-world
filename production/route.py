"""One continuous lane, shared by the Blender preview and the offline renderer."""
import numpy as np

STOPS=[0,218,391,632,899]
LENGTH=900
ROLL=816
def path(y):
    return -.23+.81*np.sin(y*.215-.84)*np.clip(y/9,0,1)-2.67*np.exp(-((y-95.6)/4.3)**2)
def terrain(x,y):
    # Re-space the grove for a single camera move. Retain the stone's original elevation.
    x,y=np.asarray(x),np.asarray(y)
    z=np.mean([np.interp(y+d,[-4,3,13,26,30,44,52,84,95,101,130,220],
                   [.10,.04,.48,1.63,1.60,-4.55,-6.55,-6.61,-5.54,-5.52,-6.5,-9]) for d in (-2,0,2)],axis=0)
    z+=.14*np.sin(y*.39+x*.27)*np.sin(x*.65-y*.31)+.03*np.cos(x*2.7+y*1.6)+.02*np.sin(x*5-y*3)
    z+=np.minimum(1,abs(x)/8)*(.5*np.sin(y*.24+x*.27)+.86*np.sin(x*.41-y*.13))
    z+=np.maximum(0,abs(x)-16)*(.14+.072*np.cos(y*.14))
    # The path bends around a rocky bank at the foot of the old tree.
    z+=.29*np.exp(-((x+.05)/2.35)**2-((y-95.94)/1.31)**2)
    z+=.47*np.exp(-((x-.48)/2.6)**2-((y-89)/2.36)**2)
    return z-.081*np.exp(-((x-path(y))/.62)**2)
def trees():
    # Coordinates are independent of frame number and view direction.
    r=np.random.default_rng(77)
    places=[(1.92,6.6,3,1.32,3.54),(-5.4,11.3,7,1.2,.7),(7.7,16.3,5,1.12,2.1),(-4.3,25.5,4,1.1,3.8),
            (8.5,21,5,1.04,4.2),(6.1,32,8,1.13,3),(-7.3,36,5,1.05,1),
            (-12,24,1,1.17,5.1),(12,31,5,1.3,1.8),(1.18,97.15,3,1.83,2.4),(-5.8,94.6,5,1.23,.57),(6.85,87.6,1,1.16,4.7),(-8.1,89,7,1.18,.5)]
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
# Scan index, centre of placement, scale, turn, target height of the highest point.
def outcrop():
    return [
        (109,.14,95.98,.69,.2,-5.166),(111,-1.34,95.63,.69,-.74,-5.135),
        (110,-1.24,95.07,.91,.2,-5.292),(111,-.34,95.13,.53,1.03,-5.215),
        (109,.94,95.45,.64,2.1,-5.093),(110,-1.73,95.31,.45,.5,-5.376),
        (111,-1.86,96.04,.99,-.5,-4.96),(109,-2.02,97.1,1.,2.,-4.87),
        (109,2.15,95.91,.73,-1.3,-5.04),(111,-.82,94.86,.26,-.95,-5.424),
        (110,-1.52,94.71,.56,-.1,-5.46),(109,.4,93.94,.39,1.3,-5.46),
        (110,-.11,94.81,.57,1.8,-5.39),(111,2.67,94.85,.83,.3,-5.22),
        (109,-3.66,94.43,.97,.22,-5.16),(111,-2.99,93.74,.65,-1.,-5.31),
        (111,1.9,91.74,.64,.2,-5.55),(109,3.9,92.4,1.17,.73,-5.05)]
def place_rock(v,params):
    _,x,y,k,a,z=params
    c,s=np.cos(a),np.sin(a)
    A=k*np.array([[c,-s,0],[s,c,0],[0,0,1.]])
    offset=np.array([x,y,z])-A@np.array([*v[:,:2].mean(0),v[:,2].max()])
    return A,offset

def design(u):
    # A gentle lateral drift. All angles are resolved in a continuous tangent frame.
    keys=[
    [0,-.43,0,1.14,6.1,10.6,28],[35,-.32,3.9,1.38,4.,7.3,27],
    [76,-.06,10.5,1.72,-.7,3.7,26],[116,-.29,18.75,2.29,-1.8,1.1,26],
    [141,-.66,24.8,3.08,.7,-3.9,26.8],[160,-.67,29.3,3.38,2.25,-8.5,27.8],
    [190,-.04,34.4,2.74,1.35,-12.7,27.6],[222,.31,39.1,.64,-.85,-14.5,26.6],
    [260,-.04,45.1,-2.87,-1.44,-9.41,26],[291,-.39,50.4,-4.62,.75,-1.6,25.9],
    [320,-.39,55.4,-4.95,1.15,2.48,26],[375,.03,65.6,-5.02,-.4,3.,25.7],
    [427,-.32,75.2,-4.99,-.32,2.33,26],[458,-.47,80,-5.04,1.62,4.3,26.4],
    [480,-.75,83.5,-4.93,3.08,6.85,27.6],[509,-1.25,88.21,-4.59,6.08,5.3,28.6],
    [530,-1.69,91.1,-4.47,13.2,-.46,30],[548,-1.65,93.12,-4.59,20.54,-6.8,33.5],
    [563,-1.35,94.18,-4.81,24.49,-7.76,39],[578,-1.109,94.68,-4.951,25.57,-6.13,52.4],
    [600,-.9958,94.8932,-5.0071,25.83,-3.58,72.],
    [625,-.981,94.913,-5.012,25.81,-3.47,78.],
    [650,-.972,94.93,-5.014,25.76,-3.36,80.]]
    # Gaussian smoothing across all knots keeps acceleration continuous.
    w=np.exp(-.5*(np.arange(-16,17)/5.7)**2)
    xx=np.arange(-16,667)
    v=spline(keys,xx)
    v[:16]=v[16]+xx[:16,None]*(v[17]-v[16])
    v=np.stack([np.convolve(q,w/w.sum(),'valid') for q in v.T],1)
    return np.stack([np.interp(u,np.arange(651),q) for q in v.T],1)
def transform(poses):
    yaw,pitch=np.deg2rad(poses[:,3:5]).T
    r=np.stack([np.cos(yaw),-np.sin(yaw),yaw*0],1)
    f=np.stack([np.sin(yaw)*np.cos(pitch),np.cos(yaw)*np.cos(pitch),np.sin(pitch)],1)
    u=np.cross(r,f)
    return np.column_stack([poses[:,:3],poses[:,5],r,yaw*0,u,yaw*0,f,yaw*0]).astype('f')
def cameras(portrait=False):
    u=timing()
    p=design(u)
    if portrait:
        t=np.clip((u-540)/62,0,1)
        p[:,5]*=1-.386*t*t*(3-2*t)
    return transform(p)
def timing():
    # Monotone inverse of smoothed image travel measured in the pilot.
    # Retain a gradual deceleration while the shell settles.
    keys=[
        [0.0, 0.0], [10.805, 12.147], [22.041, 23.112], [33.934, 33.052],
        [45.844, 42.86], [57.366, 53.094], [68.543, 63.948], [79.591, 74.99],
        [90.963, 85.226], [102.78, 94.433], [114.892, 102.775], [127.271, 110.402],
        [140.042, 117.384], [153.34, 123.902], [167.045, 130.18], [180.978, 136.561],
        [194.345, 143.726], [205.902, 152.87], [215.695, 166.224], [224.636, 184.355],
        [233.488, 203.235], [242.792, 220.312], [253.014, 233.935], [264.438, 244.457],
        [277.01, 252.995], [290.114, 260.836], [303.155, 268.32], [315.951, 275.941],
        [328.34, 283.61], [340.986, 291.342], [354.021, 299.133], [366.559, 307.012],
        [378.584, 315.117], [391.025, 323.095], [403.836, 330.83], [416.541, 338.492],
        [429.003, 345.975], [441.624, 353.032], [454.892, 359.816], [469.087, 366.309],
        [482.876, 372.813], [495.374, 379.701], [507.973, 386.748], [521.174, 393.845],
        [534.225, 401.004], [547.065, 408.183], [560.203, 415.505], [573.388, 422.987],
        [585.915, 431.359], [597.331, 440.928], [608.142, 451.942], [619.173, 462.992],
        [630.447, 473.426], [641.643, 483.539], [652.659, 493.493], [663.528, 503.315],
        [674.363, 512.795], [685.383, 521.619], [696.664, 529.718], [708.134, 537.17],
        [719.666, 544.103], [731.144, 550.666], [742.711, 557.007], [754.704, 563.257],
        [767.231, 569.566], [779.972, 576.126], [792.275, 583.312], [807.0, 594.381],
        [828.0, 607.0], [861.0, 624.0], [899.0, 650.0],
    ]
    return spline(keys,np.arange(LENGTH))[:,0]
if __name__=='__main__':
    cameras().tofile('trip/camera.bin')
    cameras(True).tofile('trip/vertical.bin')
    transform(np.array([[-.9958,94.8932,-5.0071,28.565,-3.5763,84.]])).tofile('trip/projection.bin')
