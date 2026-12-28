# Blender's own film look (AgX, Punchy), written down as a table so it can be applied to finished light
import bpy, numpy as np, cv2, sys
S=65; lo,hi=-12.,8.; v=2.**np.linspace(lo,hi,S); b,g,r=np.meshgrid(v,v,v,indexing='ij'); px=np.stack([r,g,b],-1).reshape(S*S,S,3).astype(np.float32)
rng=np.random.default_rng(1); test=(2.**rng.uniform(-9,4,(64,S,1))*rng.uniform(.3,1,(64,S,3))).astype(np.float32); al=np.vstack([px,test]); h,w=al.shape[:2]
sc=bpy.context.scene; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Punchy'; sc.view_settings.exposure=0; sc.view_settings.gamma=1; s=sc.render.image_settings; s.file_format='PNG'; s.color_depth='16'; s.color_mode='RGB'
im=bpy.data.images.new('t',w,h,float_buffer=True); im.colorspace_settings.name='Linear Rec.709'; q=np.ones((h,w,4),np.float32); q[...,:3]=al[::-1]; im.pixels.foreach_set(q.ravel()); im.update(); im.save_render('lab/lut.png',scene=sc)
o=cv2.imread('lab/lut.png',-1)[...,::-1].astype(np.float32)/65535; cube=o[:S*S].reshape(S,S,S,3); np.save('lab/lut.npy',cube)
import ctypes; L=ctypes.CDLL('lab/gather.so'); f=np.ctypeslib.ndpointer(np.float32,flags='C'); L.lut3.argtypes=[ctypes.c_long,f,ctypes.c_float,f,ctypes.c_int,ctypes.c_float,ctypes.c_float,f]; out=np.empty_like(test); L.lut3(test.size//3,test,0.,np.ascontiguousarray(cube),S,lo,hi,out); d=np.abs(out-o[S*S:]); print('table error mean',d.mean()*255,'worst',d.max()*255)
