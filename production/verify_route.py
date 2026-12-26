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
assert s.frame_start==1 and s.frame_end==720
roll=next(o for o in s.objects if 'coconut' in o.name)
for f in [0,20,45,160,320,480,572,600,663,677,698,709,719]:
    s.frame_set(f+1)
    m=np.array(s.camera.matrix_world)
    ref=cameras()[f]
    assert np.max(abs(m[:3,3]-ref[:3]))<.0002
    assert np.max(abs(-m[:3,2]-ref[12:15]))<.0002
    assert abs(s.camera.data.lens-ref[3])<.001
    pos=roll.matrix_world@Vector((0,0,.057))
    print(f+1,s.camera.location,pos)
    if f<=663:assert abs(pos.x+.6713)<.001
    if f>=709:assert pos.x<-.825
print('Verified continuous camera and roll')
