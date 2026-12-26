"""Export the actual grove meshes and packed photographs from the opened source file."""
import bpy,numpy as np,os
from pathlib import Path
out=Path('trip')
D=bpy.data
def save(o,name,mat,world=False):
    m=o.data
    def get(data,key,size,dtype='f'):
        a=np.empty((len(data),size),dtype)
        data.foreach_get(key,a.ravel())
        return a
    v=get(m.vertices,'co',3)
    n=get(m.vertices,'normal',3)
    if world:
        M=np.array(o.matrix_basis)
        v=v@M[:3,:3].T+M[:3,3]
        n=n@np.linalg.inv(M[:3,:3])
        if world==2:v[:,1]-=106.
    polys=m.loop_triangles
    t=get(polys,'vertices',3,'i')
    uv=np.zeros((len(v),2),'f')
    if m.uv_layers:
        uv[get(m.loops,'vertex_index',1,'i').ravel()]=get(m.uv_layers.active.data,'uv',2)
    a=get(polys,'material_index',1,'i')[:,0]
    ids=np.zeros(len(v),'i')
    ids[t[:,0]]=a
    ids[t[:,1]]=a
    ids[t[:,2]]=a
    tex=[]
    for ma in m.materials:
        img=next((k.image for k in ma.node_tree.nodes if getattr(k,'image',None)),None)
        tex.append(img.name if img else '')
        if img and not (out/img.name).exists(): (out/img.name).write_bytes(img.packed_file.data)
    print(name,len(t),v.min(0).round(2),v.max(0).round(2),tex,flush=True)
    np.savez(out/(name+'.npz'),v=v.astype('f'),n=n.astype('f'),uv=uv,ids=ids,mat=mat,t=t,tex=tex)
for name in ['evening.hdr','dry_ground_rocks_Diffuse.jpg','forrest_ground_01_Diffuse.jpg','bark_platanus_Diffuse.jpg']:
    (out/name).write_bytes(D.images[name].packed_file.data)
for i in [1,3,4,5,7,8]:
    for k in ['trunk','crown']:save(D.objects[f'Fig tree {i}, distant, {k}'],k+str(i),1 if k=='trunk' else 2)
for i,n in enumerate(['Poppy, wide','Poppy, open','Poppy, cup','Wild oats, green','Meadow near, mixed','Grass tuft, mixed','Lavender, full','Fig leaf, dried 1']):
    save(next(o for o in D.objects if o.name==n and o.library),'plant'+str(i),[6,6,6,7,8,8,9,10][i])
for i,o in enumerate(D.scenes['1 First tree'].objects):
    if o.type!='MESH':continue
    if o.name.startswith(('Fig on','Fig stalk','Leaf on','Branch','Twig')):save(o,'b%03d'%i,4 if o.name.startswith('Fig on') else 3 if o.name.startswith('Leaf') else 2,1)
    if o.name.startswith('Rock '):save(o,'r%03d'%i,5,2 if o.location.y>180 else 1)
for i,o in enumerate(D.scenes['5 Bottle'].objects):
    if o.type=='MESH' and o.name.startswith(('Flat stone','Bottle','Still life','Label','Cap','Collar','Perfume')):
        print('prop',o.name)
        save(o,'s%03d'%i,11 if o.name.startswith('Flat') else 12,2)
