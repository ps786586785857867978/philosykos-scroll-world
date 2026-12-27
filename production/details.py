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
# An axil on the camera-facing fork of the first tree, in world metres.
BARK=np.array([1.37,6.723,2.323])
NECK=np.array([.995,6.511,2.36])
def first_fig():
    top=np.array([-.385,.7654,1.4075])
    A=rot(2,-1.95)@rot(1,-.068)@np.diag([3.97,4.10,3.51])
    yield 'b149',A,NECK-A@top
    # Short peduncle joining the fruit to a point inside the original trunk.
    base=np.array([-.3809,.7727,1.4234])
    tip=np.array([-.3867,.7631,1.402])
    def axes(direction):
        along=direction/np.linalg.norm(direction)
        across=np.cross(along,[0.,1.,0.])
        across/=np.linalg.norm(across)
        return np.stack([along,across,np.cross(along,across)],axis=1)
    d=NECK-BARK
    A=axes(d)@np.diag([np.linalg.norm(d)/np.linalg.norm(tip-base),5.2,5.2])@axes(tip-base).T
    yield 'b148',A,BARK-A@base
    for i,base,angle,twist,lean,size,u in [
        (153,(-.5289,.7886,1.4412),1.4,.51,.51,2.5,.87),
        (157,(-.4745,.7971,1.4493),-.04,-.6,.90,2.14,.55),
        (179,(-.5981,.7948,1.4396),.45,-.58,.15,1.87,.77),
        (155,(-.504,.7806,1.4146),.82,.22,-.48,2.05,.51),
        (163,(-.2203,.7647,1.4047),1.78,-.56,.17,2.47,.73)]:
        A=rot(2,twist)@rot(1,angle)@rot(0,lean)*size
        yield 'b'+str(i),A,BARK+u*d-A@base

    # Lobed leaves growing around the cut end of the upper fork.
    for i,base,angle,twist,lean,size in [
        (155,(-.504,.7806,1.4146),.52,-.37,-.43,2.13),
        (153,(-.5289,.7886,1.4412),1.74,.34,.34,2.22),
        (165,(-.1702,.7532,1.3493),-.61,-.87,-.47,2.32),
        (159,(-.3982,.7813,1.4325),-.24,-.56,.54,2.53),
        (179,(-.5981,.7948,1.4396),.74,-.13,.37,2.61)]:
        A=rot(2,twist)@rot(1,angle)@rot(0,lean)*size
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
