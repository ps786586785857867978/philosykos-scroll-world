"""Reopen the saved unified Blender shot. Confirm its links and camera track."""
from pathlib import Path
import bpy,sys,numpy as np
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).parent))
from route import cameras
d=bpy.data
assert not any(o.is_missing for o in d.objects)
assert all(Path(bpy.path.abspath(l.filepath)).is_file() for l in d.libraries)
s=bpy.context.scene
print('Opened',s.name,len(s.objects),'objects',len(d.libraries),'links')
assert s.frame_start==1 and s.frame_end==900
from details import first_fig,fruit_shape
fig=s.objects['Ripe fig on first tree']
_,A,offset=next(first_fig())
expected=fruit_shape(np.load('trip/b149.npz')['v'])@A.T+offset
points=np.array([fig.matrix_world@v.co for v in fig.data.vertices])
assert np.max(abs(points-expected))<.0002
print('Opening fig verified',len(points),'vertices')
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
