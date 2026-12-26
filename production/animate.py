"""Solve contact on the scanned slab before placing the still life on the new route."""
import numpy as np
from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree
from motion import ROLL_START, ROLL_END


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
