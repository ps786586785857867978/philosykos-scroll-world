import sys; sys.path.insert(0,(__import__('os').environ['GROVE'] + '/scan/lab')); import film2; from light import *
W=film2.Walk(sys.argv[1]); 
for f in sys.argv[2].split(','): t=time.time() if 0 else None; im,T,sky=W.make(float(f)); cv2.imwrite(f'lab/m_{sys.argv[1]}{int(float(f)):03d}.png',im.clip(0,255).astype(np.uint8)); print(f,'ok',flush=True)
