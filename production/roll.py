"""Render only the moving shell with the still life lights, same coordinates as the final shot."""
import os,sys, bpy
sys.path[:0]=[os.environ["GROVE_DIR"],os.path.dirname(os.path.abspath(__file__))]
from animate import animate_coconut
from motion import *
import build_scenes as grove
from mathutils import Vector, Matrix
from bpy_extras.object_utils import world_to_camera_view
bpy.ops.wm.read_factory_settings(use_empty=True)
place=grove.Place('bottle')
c=grove.asset('collections','Still life on stone','bottle')
place.stand=Vector((*grove.STILL_LIFE,grove.h(*grove.STILL_LIFE)+c['stone_foot']-.16))
place.still=place.arrangement('Still life on stone','bottle',Matrix.Translation(place.stand)@Matrix.Rotation(-grove.FACING,4,'Z'))
place.light()
place.camera()
place.settings()
s=place.scene
bpy.context.window.scene=s
bpy.context.view_layer.update()
shell=animate_coconut(s)
for o in place.still:
    if o!=shell: o.visible_camera=False
r=s.render
r.resolution_x,r.resolution_y=1280,720
r.use_persistent_data=True
r.film_transparent=True
r.threads_mode='FIXED'
r.threads=5
r.image_settings.media_type='IMAGE'
r.image_settings.file_format='PNG'
r.image_settings.color_mode='RGBA'
r.image_settings.color_depth='8'
s.view_settings.view_transform='AgX'
s.view_settings.exposure=1.2
s.cycles.samples=5
s.cycles.max_bounces=3
s.cycles.texture_limit_render='1024'
s.frame_start,s.frame_end=ROLL_START+1,ROLL_END+1
cam=s.camera
base=cam.matrix_world.copy()
for f in range(ROLL_START,ROLL_END+1):
    x,y,z,lens=pose(4,f)
    cam.location=base@Vector((x,y,-z))
    cam.data.lens=84*lens
    cam.data.dof.focus_distance=.772-z
    cam.keyframe_insert('location',frame=f+1)
    cam.data.keyframe_insert('lens',frame=f+1)
    cam.data.dof.keyframe_insert('focus_distance',frame=f+1)
    s.frame_set(f+1)
    print('roll',f,world_to_camera_view(s,cam,shell.matrix_world@Vector((0,0,.057))),flush=True)
r.use_border=r.use_crop_to_border=True
r.border_min_x=0
r.border_max_x=.5
r.border_min_y=0
r.border_max_y=1
r.filepath=os.path.abspath('renders/roll/####')
bpy.ops.render.render(animation=True)
