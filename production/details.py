"""Loose stones and a low spray of scanned fig leaves framing the shell entrance."""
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
# The first tree is instance 0 in route.trees(). The left face of its fork
# crosses X=1.319 at (Y=6.68, Z=2.52), measured on the full trunk mesh.
# Grow a tapered spur out through that face and turn down into the neck.
NECK=np.array([.899,6.532,2.314])
SPUR=np.array([
    [1.435,6.714,2.627,.070],
    [1.317,6.680,2.571,.042],
    [1.240,6.650,2.547,.035],
    [1.144,6.604,2.515,.027],
    [1.067,6.578,2.489,.024],
    [.997,6.552,2.457,.025],
    [.949,6.535,2.425,.019],
    [.916,6.531,2.376,.013],
    [*NECK,.014],
    [.891,6.532,2.291,.011]
])
def stem_mesh():
    from route import spline
    rings,sides=91,20
    u=np.linspace(0,len(SPUR)-1,rings)
    path=spline(np.column_stack([np.arange(len(SPUR)),SPUR]),u)
    centers=path[:,:3]
    def unit(v):return v/np.linalg.norm(v,axis=-1,keepdims=True)
    along=unit(np.gradient(centers,axis=0))
    right=unit(np.cross(along,[0.,1.,0.]))
    up=np.cross(along,right)
    angle=np.arange(sides)*2*np.pi/sides
    radius=path[:,3,None]*(1+.045*np.sin(5*angle+.73*u[:,None])+.021*np.cos(3*angle-1.6*u[:,None]))
    normals=right[:,None,:]*np.cos(angle)[None,:,None]+up[:,None,:]*np.sin(angle)[None,:,None]
    verts=centers[:,None,:]+radius[:,:,None]*normals
    n=unit(np.cross(np.roll(verts,-1,1)-np.roll(verts,1,1),np.gradient(verts,axis=0)))
    a=np.arange((rings-1)*sides)
    b=a-a%sides+(a+1)%sides
    faces=np.vstack([np.stack([a,b,a+sides],1),np.stack([b,b+sides,a+sides],1)])
    return verts.reshape(-1,3),faces,n.reshape(-1,3),np.repeat(u/(len(SPUR)-1),sides)

def first_fig():
    top=np.array([-.385,.7654,1.4075])
    A=rot(2,-1.95)@rot(1,-.22)@np.diag([3.62,3.8,3.20])
    yield 'b149',A,NECK-A@top
    # Leaf bases sit in the wood. The smaller petiole is clear against the sky.
    for i,base,angle,twist,lean,size,node in [
        (153,(-.5289,.7886,1.4412),1.38,.05,-.32,2.36,5),
        (157,(-.4745,.7971,1.4493),-.07,-.63,.93,2.37,3),
        (179,(-.5981,.7948,1.4396),.97,.14,-.38,1.94,4),
        (155,(-.504,.7806,1.4146),.61,.27,.87,1.53,2),
        (163,(-.2203,.7647,1.4047),1.25,.04,-.42,1.87,5)]:
        A=rot(2,twist)@rot(1,angle)@rot(0,-lean)*size
        yield 'b'+str(i),A,SPUR[node,:3]-A@base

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
