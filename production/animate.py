"""Create an editable animation copy beside the supplied asset folder. Never overwrite grove_scenes.blend."""
import bpy, sys, os, math
import numpy as np
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from motion import *
def animate_coconut(s):
    # Support the irregular scanned shell on the actual rock, not an ideal sphere.
    shell=next(o for o in s.objects if 'coconut' in o.name)
    stone=next(o for o in s.objects if o.name.startswith('Flat stone'))
    M=stone.matrix_world
    surface=BVHTree.FromPolygons([M @ v.co for v in stone.data.vertices],[tuple(p.vertices) for p in stone.data.polygons])
    m=shell.matrix_world.copy()
    pivot=Vector((0.,0.,.057))
    center=m@pivot
    direction=Vector((-.8660254,.5,0.))
    axis=Vector((0,0,1)).cross(direction)
    initial=m.to_quaternion()
    shell.rotation_mode='QUATERNION'
    points=np.array([v.co[:] for v in shell.data.vertices])
    points=(points-np.array(pivot))*np.array(shell.scale)
    previous=initial
    for k in range(ROLL_START,ROLL_END+1):
        u=(k-ROLL_START)/(ROLL_END-ROLL_START)
        # Accelerate down a slight incline. Roll angle follows travelled surface distance.
        d=.185*(.13*u+.87*u*u)
        rot=Quaternion(axis,d/.045) @ initial
        if rot.dot(previous)<0: rot.negate()
        assert abs(rot.magnitude-1)<1e-5
        previous=rot.copy()
        pos=center+direction*d
        cloud=points@np.array(rot.to_matrix()).T
        bottom=cloud[:,2].min()
        contact=[]
        for x,y,z in cloud[cloud[:,2]<bottom+.005][::4]:
            hit=surface.ray_cast(Vector((pos.x+x,pos.y+y,center.z+.18)), Vector((0,0,-1)), .45)[0]
            if hit is not None: contact.append(hit.z-z)
        pos.z=max(contact) if contact else pos.z-4.905*(max(0,d-.13)/.3)**2
        shell.rotation_quaternion=rot
        shell.location=pos-rot@(pivot*shell.scale[0])
        shell.keyframe_insert('location',frame=k+1)
        shell.keyframe_insert('rotation_quaternion',frame=k+1)
    return shell

if __name__=="__main__":
    D=bpy.data
    scenes=sorted(D.scenes,key=lambda s:s.name)
    assert len(scenes)==5
    dest=os.path.dirname(D.filepath)
    output=os.path.join(dest,'Philosykos motion.blend')
    assert os.path.realpath(output)!=os.path.realpath(D.filepath)
    
    for i,s in enumerate(scenes):
        bpy.context.window.scene=s
        bpy.context.view_layer.update()
        cam=s.camera
        base=cam.matrix_world.copy()
        first,last=[(0,66),(33,166),(133,266),(233,376),(331,450)][i]
        s.render.fps=30
        s.frame_start,s.frame_end=first+1,last+1
        s.timeline_markers.new('Chapter '+str(i+1),frame=LANDINGS[i]+1)
        s.render.use_motion_blur=False
        s.view_layers[0].use_pass_z=True
        if i==4:
            shell=animate_coconut(s)
            s.timeline_markers.new('Roll',frame=ROLL_START+1)
        for f in range(first,last+1):
            right,up,forward,lens=pose(i,f)
            cam.location=base@Vector((right,up,-forward))
            cam.data.lens=LENSES[i]*lens
            cam.keyframe_insert('location',frame=f+1)
            cam.data.keyframe_insert('lens',frame=f+1)
            if i==4:
                cam.data.dof.focus_distance=.772-forward
                cam.data.dof.keyframe_insert('focus_distance',frame=f+1)
        s.frame_set(LANDINGS[i]+1)
    bpy.context.window.scene=scenes[0]
    bpy.ops.wm.save_as_mainfile(filepath=output,compress=True,relative_remap=True)
