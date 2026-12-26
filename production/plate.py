"""Blender 5.3.1 background script. Set GROVE_DIR to the supplied project directory, with -- scene width samples outdir.
The adjustments only affect this process. No changes are written to the source blend."""
import bpy, sys, os, math
from mathutils import Vector
number,width,samples,dest=sys.argv[sys.argv.index('--')+1:][:4]
i=int(number)
D=bpy.data
sys.path.insert(0, os.path.abspath(os.environ["GROVE_DIR"]))
import build_scenes as grove
# Assemble only the assets seen in this view. The complete file plus its BVH
# can exceed 8 GB. Reuse crowns, but keep the author's individual transforms.
bpy.ops.wm.read_factory_settings(use_empty=True)
asset=grove.asset
def limited(kind, name, file):
    if file.startswith('trees'):
        n=int(name.split(' ')[2].split(',')[0])
        n=([1,4,8] if i==1 else [3,4,8] if i==4 else [4,8,2])[n%3]
        if i==1 and name.startswith('Fig tree 1,'): n=1
        if i in (4,5) and name.startswith('Fig tree 3'): n=3
        if i==5: n=3
        return asset(kind,f'Fig tree {n}, distant','trees_distant')
    return asset(kind,name,file)
grove.asset=limited
key=list(grove.PLACES)[i-1]
place=grove.Place(key)
if i==5: place.p["trees"]=10
place.build()
s=place.scene
bpy.context.window.scene=s
for o in s.objects:
    if i==5 and ('coconut' in o.name or o.name.startswith(('Pebbles','Fallen','Meadow far','Meadow middle','Lavender','Rock '))):
        o.hide_render=True
s.render.resolution_x=int(width)
s.render.resolution_y=round(int(width)*9/16)
s.render.resolution_percentage=100
s.render.threads_mode='FIXED'
s.render.threads=6
s.cycles.samples=int(samples)
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_threshold=.09
s.cycles.texture_limit_render='2048' if i==5 else '1024'
s.cycles.max_bounces=12 if i==5 else 4
s.cycles.diffuse_bounces=2
s.cycles.glossy_bounces=3
s.cycles.use_denoising=True
s.render.use_motion_blur=False
s.view_layers[0].use_pass_z=True
s.render.filepath=os.path.abspath(os.path.join(dest,number+'.exr'))
print('Rendering',s.name,s.render.filepath,flush=True)
bpy.ops.render.render(write_still=True)
