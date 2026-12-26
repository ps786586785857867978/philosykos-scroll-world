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
if __name__=='__main__':
    from pack import batch,single
    import ast
    names=ast.literal_eval(Path('trip/textures.txt').read_text())
    with open('trip/edge.bin','wb') as out:
        for name,A,b in arrangement():
            src=np.load('trip/'+name+'.npz')
            v=src['v']@A.T+b
            center=v.mean(0)
            n=src['n']@np.linalg.inv(A)
            k=np.full(len(v),14 if name[0]=='r' else 15)
            layer=np.full(len(v),names.index(src['tex'][0]))
            data=np.column_stack([v-center,k,n,layer,src['uv'],v[:,2],k])
            ins=single.copy()
            ins[0,:3]=center
            batch(out,data,src['t'],ins,1,190)
