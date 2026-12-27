"""Fruiting shoots for the opening tree and the sheltered bottle arrangement."""
import numpy as np
from pathlib import Path
# Coordinates are relative to the bottle, with positive y behind it.
basis=np.array([[.8660254,.5,0],[-.5,.8660254,0],[0.,0.,1.]])
origin=np.array([-.62,95.60,-5.112])
def rot(axis,angle):
    v=np.eye(3)[axis]
    cross=np.cross(np.eye(3),v).T
    return np.outer(v,v)+(np.eye(3)-np.outer(v,v))*np.cos(angle)+cross*np.sin(angle)
def arrangement():
    for idx,xyz,span,angle in [
        (111,(-.320,-.084,.159),(.392,.162,.287),-.16),
        (109,(-.498,-.128,.161),(.38,.33,.47),.42),
        (109,(-.389,-.187,.061),(.349,.247,.245),2.71),
        (110,(-.236,-.154,.034),(.148,.093,.045),-.15),
        (111,(.404,.05,.052),(.38,.28,.22),-1.11)]:
        file='r'+str(idx)
        v=np.load('trip/'+file+'.npz')['v']
        A=basis@rot(2,angle)@np.diag(np.array(span)/np.ptp(v,axis=0))
        base=np.r_[v[:,:2].mean(0),v[:,2].max()]
        yield file,A,origin+basis@xyz-A@base
    for idx,xyz,scale,yaw,tilt,roll in [
        (153,(-.340,-.204,.015),.65,.65,.16,.07),
        (177,(-.339,-.223,.012),1.03,-.52,.62,-.3),
        (179,(-.371,-.226,.012),1.11,.06,-.93,.16),
        (153,(-.372,-.213,.020),.9,-.51,1.21,-.42),
        (153,(-.311,-.194,.021),.91,.73,-.17,.23),
        (165,(.323,-.104,-.013),1.15,1.9,-1.7,-.82),
        (153,(.315,-.113,-.008),.76,-.27,-.67,.31),
        (175,(.337,-.107,-.01),.98,1.4,.35,1.0)]:
        file='b'+str(idx)
        src=np.load('trip/'+file+'.npz')
        anchor=src['v'][src['uv'][:,1].argmin()]
        A=scale*basis@rot(2,yaw)@rot(1,tilt)@rot(0,roll)
        yield file,A,origin+basis@xyz-A@anchor
# The old limb sweeps down from inside the large fork, divides twice and
# turns up into the canopy. Only the two short side stalks carry fruit.
# Rows give world position and local radius in metres.
LIMB=np.array([
    [1.223,7.26,2.962,.121], [1.088,7.178,2.870,.103],
    [.999,7.044,2.812,.084], [.910,6.903,2.734,.055],
    [.854,6.766,2.641,.043], [.870,6.56,2.564,.026],
    [.815,6.48,2.511,.019], [.732,6.40,2.447,.018],
    [.656,6.37,2.455,.017], [.543,6.35,2.548,.016],
    [.423,6.25,2.545,.013], [.276,6.22,2.518,.012],
    [.171,6.18,2.568,.009], [.067,6.13,2.547,.004]
])
NECK=np.array([.721,6.364,2.403])
SMALL=np.array([.925,6.52,2.538])
SHOOTS=[
    LIMB,
    np.array([[.854,6.766,2.641,.031],[.777,6.611,2.643,.024],[.740,6.429,2.686,.018],
              [.697,6.29,2.761,.014],[.625,6.175,2.874,.010],[.551,6.095,3.006,.004]]),
    np.array([[.656,6.37,2.455,.015],[.539,6.30,2.428,.012],
              [.466,6.28,2.380,.010],[.348,6.34,2.371,.009],[.223,6.376,2.40,.004]]),
    np.array([[.732,6.40,2.447,.012],[.731,6.375,2.423,.009],[*NECK,.010],[.719,6.363,2.396,.012]]),
    np.array([[.870,6.56,2.564,.010],[.900,6.536,2.561,.008],[*SMALL,.008],[.928,6.518,2.530,.008]])
]
# Scanned leaf bases (the individual stems are separate objects in the source).
BASES={153:(-.5289,.7886,1.4412),157:(-.4745,.7971,1.4493),
       179:(-.5981,.7948,1.4396),155:(-.504,.7806,1.4146),
       163:(-.2203,.7647,1.4047),159:(-.3982,.7813,1.4325),
       165:(-.1702,.7532,1.3493)}
# Shoot, node, leaf, offset from the joint to the blade, blade direction, length, roll.
LEAVES=[
 (0,2,153,(.074,-.105,.056),(.92,-.31,.2),.362,.46),
 (0,3,179,(.053,-.075,.067),(.63,-.4,.78),.39,-.63),
 (0,5,157,(.113,.042,.016),(.83,.27,-.72),.399,-.41),
 (0,6,163,(.020,.046,.071),(.24,.18,.95),.405,-.74),
 (0,7,179,(-.139,-.016,-.027),(-.86,-.24,-.71),.35,.17),
 (0,9,155,(-.056,-.037,.091),(-.66,.08,.91),.404,.26),
 (0,10,159,(-.112,.043,-.021),(-.97,.2,-.12),.36,.74),
 (0,12,153,(-.026,-.074,.095),(-.29,-.38,.95),.349,.88),
 (0,13,157,(-.075,.007,-.009),(-.73,.27,-.88),.275,.48),
 (1,2,159,(-.068,-.022,.035),(-1.,-.51,.21),.396,-.38),
 (1,3,153,(.052,-.057,.069),(.83,-.59,.66),.352,-.15),
 (1,4,157,(-.089,.018,.062),(-.87,.37,.31),.386,.56),
 (1,5,179,(.046,-.024,.084),(.3,.46,.88),.255,-.96),
 (2,1,155,(-.008,-.049,.052),(.21,-.37,.81),.30,-.46),
 (2,2,153,(-.052,-.066,-.060),(-.66,-.13,-.69),.304,-.38),
 (2,3,179,(-.082,.041,.013),(-.86,.19,.54),.31,-.25),
 (2,4,153,(-.049,-.052,-.019),(-.96,-.49,-.14),.226,-.53)
]
def unit(v):
    return v/np.linalg.norm(v,axis=-1,keepdims=True)
def leaf_placement(idx,base,direction,length,angle):
    file='b'+str(idx)
    v=np.load('trip/'+file+'.npz')['v']
    origin=BASES[idx]
    midrib=v[np.linalg.norm(v-origin,axis=1).argmax()]-origin
    n=np.linalg.eigh(np.cov(v.T))[1][:,0]
    if n[1]>0:n=-n
    def frame(axis,normal):
        z=unit(axis)
        x=unit(np.cross(normal,z))
        return np.stack([x,np.cross(z,x),z],axis=1)
    A=frame(direction,[0.,-1.,.04])@rot(2,angle)@frame(midrib,n).T
    A*=.77*length/np.linalg.norm(midrib)
    return file,A,base-A@origin

def wood():
    yield from SHOOTS
    for trunk,node,idx,offset,*_ in LEAVES:
        p=SHOOTS[trunk][node,:3]
        q=p+offset
        # Nest terminal petioles inside the final internode, where the
        # wood still has enough diameter to fully surround the base.
        terminal=node==len(SHOOTS[trunk])-1
        root=SHOOTS[trunk][-2,:3]*.28+p*.72 if terminal else p
        yield np.array([[*root,.0025 if terminal else .006],[*((p+q)*.5+[0,0,.011]),.004],
                        [*q,.004],[*(q+.03*np.array(offset)),.003]])

def segment(points,j):
    from route import spline
    sides=18 if j<3 else 10
    u=np.linspace(0,len(points)-1,12*(len(points)-1)+1)
    path=spline(np.column_stack([np.arange(len(points)),points]),u)
    centers=path[:,:3]
    along=unit(np.gradient(centers,axis=0))
    right=np.empty_like(along)
    right[0]=unit(np.cross(along[0],np.eye(3)[np.argmin(abs(along[0]))]))
    for k in range(1,len(u)):
        right[k]=unit(right[k-1]-along[k]*np.dot(along[k],right[k-1]))
    up=np.cross(along,right)
    a=np.arange(sides)*2*np.pi/sides
    # Raised nodes, shallow fluting and irregular bark on the thicker wood.
    node=np.exp(-((u-u.round())/.135)**2)
    ridge=(.052*np.sin(5*a+u[:,None]*.43)+.038*np.cos(3*a-u[:,None]*.82))
    radius=path[:,3,None]*(1+.17*node[:,None]+ridge)
    radial=right[:,None,:]*np.cos(a)[None,:,None]+up[:,None,:]*np.sin(a)[None,:,None]
    verts=centers[:,None,:]+radius[:,:,None]*radial
    n=unit(np.cross(np.roll(verts,-1,1)-np.roll(verts,1,1),np.gradient(verts,axis=0)))
    a=np.arange((len(u)-1)*sides)
    b=a-a%sides+(a+1)%sides
    faces=np.vstack([np.stack([a,b,a+sides],1),np.stack([b,b+sides,a+sides],1)])
    young=np.clip((.036-path[:,3])/.030,0,1)*.79 if j<3 else np.full(len(u),.91 if j<5 else 1.)
    return verts.reshape(-1,3),faces,n.reshape(-1,3),np.repeat(young,sides)

def branch_name(j):
    parts=('Lower fruiting limb','Upper fork','Lateral shoot','Ripe fig stalk','Small fig stalk')
    return parts[j] if j<len(parts) else f'Opening leaf stem {j-len(parts)+1:02d}'

def stem_mesh():
    verts,triangles,normals,weights=[],[],[],[]
    start=0
    for j,points in enumerate(wood()):
        v,t,n,w=segment(points,j)
        verts.append(v)
        triangles.append(t+start)
        normals.append(n)
        weights.append(w)
        start+=len(v)
    return tuple(np.concatenate(a) for a in [verts,triangles,normals,weights])

def first_fig():
    top=np.array([-.385,.7654,1.4075])
    A=rot(2,-.88)@rot(1,.08)@np.diag([2.97,3.05,2.78])
    yield 'b149',A,NECK-A@top
    B=rot(2,.52)@rot(1,.018)@np.diag([2.25,2.34,1.93])
    yield 'b147',B,SMALL-B@[-.300,.762,1.395]
    for trunk,node,idx,offset,*args in LEAVES:
        yield leaf_placement(idx,SHOOTS[trunk][node,:3]+offset,*args)

    # Lobed leaves growing around the cut end of the upper fork.
    for i,base,angle,twist,lean,size in [
        (155,(-.504,.7806,1.4146),.52,-.37,-.43,2.13),
        (153,(-.5289,.7886,1.4412),1.74,.34,.34,2.22),
        (165,(-.1702,.7532,1.3493),-.61,-.87,-.47,2.32),
        (159,(-.3982,.7813,1.4325),-.24,-.56,.54,2.53),
        (179,(-.5981,.7948,1.4396),.74,-.13,.37,2.61)]:
        A=rot(2,twist)@rot(1,angle)@rot(0,-lean)*size
        yield 'b'+str(i),A,np.array([.718,7.264,2.897])-A@base

def fruit_shape(v):
    # The scan has a long tapered neck. Keep its slight lean and irregular
    # surface, lift the shoulders and compress the neck as the fruit ripens.
    x,y,z=v.T
    h=np.clip((z-1.3489)/.0602,0,1)
    cx=np.interp(h,[0,.36,.67,.85,1],[-.3756,-.3754,-.3776,-.381,-.385])
    cy=np.interp(h,[0,.36,.67,.85,1],[.779,.7805,.777,.771,.7654])
    theta=np.arctan2(y-cy,x-cx)
    r=1+.22*h**3+.021*np.cos(8*theta+3*h)+.012*np.sin(5*theta-h)
    return np.column_stack([cx+(x-cx)*r,cy+(y-cy)*r,1.3489+.0602*(h+.13*h*h*(1-h))])

if __name__=='__main__':
    from pack import batch,single
    import ast
    names=ast.literal_eval(Path('trip/textures.txt').read_text())
    with open('trip/edge.bin','wb') as out:
        for name,A,b in [*arrangement(),*first_fig()]:
            src=np.load('trip/'+name+'.npz')
            local=src['v']
            if name=='b149':local=fruit_shape(local)
            v=local@A.T+b
            center=v.mean(0)
            n=src['n']@np.linalg.inv(A)
            kind={2:16,3:17,4:18}[int(src['mat'])] if center[1]<10 else (14 if name[0]=='r' else 15)
            k=np.full(len(v),kind)
            layer=np.full(len(v),names.index(src['tex'][0]) if src['tex'][0] else 2)
            data=np.column_stack([v-center,k,n,layer,src['uv'],v[:,2],k])
            ins=single.copy()
            ins[0,:3]=center
            batch(out,data,src['t'],ins,1,190)

        v,t,n,u=stem_mesh()
        center=v.mean(0)
        ins=single.copy()
        ins[0,:3]=center
        data=np.column_stack([v-center,u*0+16,n,u*0+2,v[:,0:2],v[:,2],u])
        batch(out,data,t,ins,1,190)
