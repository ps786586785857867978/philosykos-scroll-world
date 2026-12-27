"""Reopen the saved unified Blender shot. Confirm its links and camera track."""
from pathlib import Path
import bpy,sys,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from route import cameras,trees
from mathutils.bvhtree import BVHTree
d=bpy.data
assert not any(o.is_missing for o in d.objects)
assert all(Path(bpy.path.abspath(l.filepath)).is_file() for l in d.libraries)
s=bpy.context.scene
print('Opened',s.name,len(s.objects),'objects',len(d.libraries),'links')
assert s.frame_start==1 and s.frame_end==900
from details import first_fig,fruit_shape,branch_name,LEAVES
fig=s.objects['Ripe fig on first tree']
_,A,offset=next(first_fig())
expected=fruit_shape(np.load('trip/b149.npz')['v'])@A.T+offset
points=np.array([fig.matrix_world@v.co for v in fig.data.vertices])
assert np.max(abs(points-expected))<.0002
print('Opening fig verified',len(points),'vertices')
def surface(obj,placement):
    m=obj.data
    return BVHTree.FromPolygons([placement@v.co for v in m.vertices],
        [t.vertices[:] for t in m.loop_triangles],all_triangles=True)
x,y,z,_,_,kind=trees()[0]
first=next(o for o in s.objects if o.instance_collection and (o.location-Vector((x,y,z))).length<.001)
trunk=first.instance_collection.objects[f'Fig tree {kind}, distant, trunk']
def placed_mesh(name):
    obj=s.objects[name]
    return surface(obj,obj.matrix_world)
limbs=[placed_mesh(branch_name(i)) for i in range(5+len(LEAVES))]
# Read the actual instance placement, which includes the asset library's
# collection offset as well as the local origin of this particular trunk.
deps=bpy.context.evaluated_depsgraph_get()
placed=next(it.matrix_world.copy() for it in deps.object_instances
            if it.is_instance and it.parent and it.parent.name==first.name and it.object.name==trunk.name)
links=[limbs[0].overlap(surface(trunk,placed))]
links.extend(limbs[0].overlap(part) for part in limbs[1:5])
links.append(limbs[3].overlap(surface(fig,fig.matrix_world)))
links.append(limbs[4].overlap(placed_mesh('Small fig on first tree')))
print('Tree, forks, stalks and fruit intersections',list(map(len,links)))
assert all(links)
for j,(parent,*_) in enumerate(LEAVES):
    stalk=limbs[j+5]
    assert stalk.overlap(limbs[parent]),('stalk',j+1)
    assert stalk.overlap(placed_mesh(f'Opening leaf {j+1:02d}')),('blade',j+1)
print('Verified',len(LEAVES),'leaf attachments')
roll=next(o for o in s.objects if 'coconut' in o.name)
for f in [0,20,55,218,391,632,712,775,816,824,842,856,862,899]:
    s.frame_set(f+1)
    m=np.array(s.camera.matrix_world)
    ref=cameras()[f]
    assert np.max(abs(m[:3,3]-ref[:3]))<.0002
    assert np.max(abs(-m[:3,2]-ref[12:15]))<.0002
    assert abs(s.camera.data.lens-ref[3])<.001
    pos=roll.matrix_world@Vector((0,0,.057))
    print(f+1,s.camera.location,pos)
    if f<=816:assert abs(pos.x+.848)<.001
    if f>=862:assert abs(pos.x+.6713)<.001
print('Verified continuous camera and roll')
