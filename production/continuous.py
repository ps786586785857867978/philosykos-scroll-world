"""Blender 5.3.1. Assemble a single editable tracking shot from the original grove."""
import bpy,sys,os
from pathlib import Path
import numpy as np
from mathutils import Vector, Matrix
D=bpy.data
folder=Path(D.filepath).parent
sys.path[:0]=[str(folder),os.path.dirname(os.path.abspath(__file__))]
from route import *
from animate import animate_coconut
import build_scenes as grove
src=list(sorted(D.scenes,key=lambda x:x.name))
bpy.context.window.scene=src[-1]
bpy.context.view_layer.update()
original=np.array(next(o for o in src[-1].objects if 'coconut' in o.name).matrix_world)
shell=animate_coconut(src[-1])
piv=Vector((0,0,.057))
matrices=[]
for i in range(395,442):
    src[-1].frame_set(i)
    matrices.append(np.array(shell.matrix_world))
# Map extracted world-space vertices to each rolling pose, in the new valley.
move=np.eye(4)
move[1,3]=-106
changes=np.array([move@mat@np.linalg.inv(original)@np.linalg.inv(move) for mat in matrices])
centers=np.array([(move@mat@np.array([*piv,1]))[:3] for mat in matrices])
np.column_stack([changes[:,:3].reshape(-1,12),centers,centers[:,0]*0]).astype('f').tofile('trip/shell.bin')
src[-1].frame_set(395)
p=grove.Place('meadow')
s=p.scene
s.name='Philosykos | The continuous walk'
bpy.context.window.scene=s
p.settings()
s.world=src[0].world
for k in ('haze','haze_from_sun'):s[k]=src[0][k]
def add(o,group,offset):
    n=o.copy()
    n.animation_data_clear()
    p.put(n,group)
    n.location+=Vector(offset)
    return n
for o in src[0].objects:
    if o.type=='LIGHT' and o.data.type=='SUN':add(o,'Lighting',(0,0,0))
for o in D.collections['1 First tree: Rocks'].objects:
    shift=0
    dz=0
    if o.location.y>180:shift=-106
    elif o.location.y>40:
        shift=-24
        z=np.array([v.co[:] for v in o.data.vertices])@np.array(o.matrix_basis)[:3,:3].T+np.array(o.location)
        dz=terrain(*z[:,:2].mean(0))-z[:,2].min()-.14
    add(o,'Field stones',(0,shift,dz))
for placement in outcrop():
    idx=placement[0]
    o=list(src[0].objects)[idx]
    assert o.name.startswith('Rock')
    vertices=np.load('trip/r%d.npz'%idx)['v']
    A,offset=place_rock(vertices,placement)
    n=add(o,'Outcrop',(0,0,0))
    n.matrix_world=Matrix.Translation(Vector(offset))@Matrix(A).to_4x4()@Matrix.Translation((0,0,-106))@o.matrix_basis
from details import arrangement,first_fig,fruit_shape,segment,wood,branch_name,LEAVES
leaf_no=0
for name,A,offset in [*arrangement(),*first_fig()]:
    o=list(src[0].objects)[int(name[1:])]
    src_transform=o.matrix_basis.copy()
    if name.startswith('r'):src_transform=Matrix.Translation((0,0,-106))@src_transform
    transform=Matrix.Translation(Vector(offset))@Matrix(A).to_4x4()@src_transform
    # Some stones have nonuniform scale in local axes. Bake the affine transform
    # into a copy so Blender preserves the full orientation.
    n=add(o,'First tree fruit' if (A@np.load('trip/'+name+'.npz')['v'].mean(0)+offset)[1]<10 else 'Sheltered edge',(0,0,0))
    n.data=o.data.copy()
    loc=transform.translation.copy()
    transform.translation=Vector((0,0,0))
    n.data.transform(transform)
    if name=='b147':
        n.name='Small fig on first tree'
    if loc.y<10 and name not in ('b149','b147') and leaf_no<len(LEAVES):
        leaf_no+=1
        n.name=f'Opening leaf {leaf_no:02d}'
    if name=='b149':
        # Apply the same nonuniform ripening as in the Metal preview.
        coords=fruit_shape(np.load('trip/b149.npz')['v'])@A.T+offset
        n.data.vertices.foreach_set('co',(coords-np.array(loc)).astype('f').ravel())
        n.data.update()
        n.name='Ripe fig on first tree'
        mat=n.data.materials[0].copy()
        n.data.materials[0]=mat
        mat.name='Ripe fig | dusk'
        nodes=mat.node_tree.nodes
        for bs in [node for node in nodes if node.type=='BSDF_PRINCIPLED']:
            bs.inputs['Roughness'].default_value=.77
            color=bs.inputs['Base Color']
            if color.is_linked:
                previous=color.links[0].from_socket
                muted=nodes.new('ShaderNodeHueSaturation')
                muted.inputs['Saturation'].default_value=.68
                muted.inputs['Value'].default_value=.77
                mat.node_tree.links.new(previous,muted.inputs['Color'])
                mat.node_tree.links.new(muted.outputs['Color'],color)
    n.matrix_world=Matrix.Translation(loc)
# Give each supporting shoot and stalk its own editable mesh.
for j,points in enumerate(wood()):
    v,faces,_,u=segment(points,j)
    name=branch_name(j)
    spur=D.meshes.new(name)
    spur.from_pydata((v-points[0,:3]).tolist(),[],faces.tolist())
    spur.update()
    spur.materials.append(D.objects['Fig tree 3, distant, trunk'].data.materials[0])
    spur.materials.append(list(src[0].objects)[148].data.materials[0])
    uv=spur.uv_layers.new()
    for poly in spur.polygons:
        poly.use_smooth=True
        poly.material_index=int(u[poly.vertices[0]]>.63)
        for k in poly.loop_indices:
            i=spur.loops[k].vertex_index
            uv.data[k].uv=(v[i,0]*2,v[i,2]*2.8)
    limb=D.objects.new(name,spur)
    limb.location=Vector(points[0,:3])
    p.put(limb,'First tree fruit')
for o in D.collections['5 Bottle: Still life on stone'].objects:
    n=add(o,'Bottle and fruit',(0,-106,0))
    if o==shell:
        n.rotation_mode='QUATERNION'
        for i,mat in enumerate(matrices):
            n.matrix_world=Matrix(move@mat)
            n.keyframe_insert('location',frame=ROLL+1+i)
            n.keyframe_insert('rotation_quaternion',frame=ROLL+1+i)
for x,y,z,size,a,k in trees():
    n=bpy.data.objects.new('Fig tree '+str(k),None)
    n.instance_type='COLLECTION'
    n.instance_collection=next(c for c in D.collections if c.name==f'Fig tree {k}, distant')
    n.location=(x,y,z)
    n.rotation_euler.z=a
    n.scale=(size,)*3
    p.put(n,'Grove')
axis=np.r_[np.linspace(-95,-12,144,endpoint=False),np.linspace(-12,12,351,endpoint=False),np.linspace(12,95,145)]
x,y=np.meshgrid(axis,np.r_[np.linspace(-2,102,1510,endpoint=False),np.linspace(102,170,152)])
z=terrain(x,y)
nx=len(axis)
a=np.arange(x.size).reshape(x.shape)[:-1,:-1].ravel()
quads=np.stack([a,a+1,a+nx+1,a+nx],1)
ground=D.meshes.new('Continuous terrain')
ground.vertices.add(x.size)
ground.vertices.foreach_set('co',np.stack([x,y,z],-1).astype('f').ravel())
ground.loops.add(quads.size)
ground.loops.foreach_set('vertex_index',quads.astype('i').ravel())
ground.polygons.add(len(a))
ground.polygons.foreach_set('loop_start',np.arange(0,quads.size,4,dtype='i'))
ground.update()
ground.materials.append(D.materials['Ground'])
p.put(D.objects.new(ground.name,ground),'Hillside')
# Viewport proxies are hidden until requested. Original high-detail plant assets remain linked.
with open('trip/flowers.bin','rb') as f:
    for j,key in enumerate(['Poppy, wide','Poppy, open','Poppy, cup','Wild oats, green','Lavender, full','Fig leaf, dried 1']+['Grass tuft, mixed']*7):
        nv,ni,n=np.fromfile(f,'i',count=3)
        f.seek(int(8+nv*48+ni*4),1)
        q=np.fromfile(f,'f',count=n*8).reshape(n,8)
        ang=np.arctan2(q[:,5],q[:,4])
        ob=next(o for o in D.objects if o.library and o.name==key)
        p.scatter('Walk '+key,ob,q[:,:3],np.column_stack([ang*0,ang*0,ang]),q[:,3],'Wildflowers')
c=D.cameras.new('Travel camera')
c.clip_start=.025
c.clip_end=220
cam=p.put(D.objects.new(c.name,c),'Tracking camera')
cam.rotation_mode='QUATERNION'
s.camera=cam
s.frame_start,s.frame_end,s.render.fps=1,LENGTH,30
for frame,label in zip(STOPS,['First tree','Hilltop','Orchard','Old tree','Bottle']):s.timeline_markers.new(label,frame=frame+1)
s.timeline_markers.new('Coconut rolls',frame=ROLL+1)
for i,v in enumerate(cameras()):
    cam.location=v[:3]
    cam.rotation_quaternion=Matrix((v[4:7],v[8:11],-v[12:15])).transposed().to_quaternion()
    c.lens=v[3]
    c.keyframe_insert('lens',frame=i+1)
    cam.keyframe_insert('location',frame=i+1)
    cam.keyframe_insert('rotation_quaternion',frame=i+1)
for old in src:D.scenes.remove(old)
s.frame_set(1)
bpy.context.view_layer.update()
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':area.spaces.active.region_3d.view_perspective='CAMERA'
output=folder/'Philosykos grove walk.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=True)
