"""Use the project's film transform and preserve a separate metric depth pass for the camera move."""
from pathlib import Path
import cv2 as cv, numpy as np, OpenEXR, sys
import finish
for index in sys.argv[1:]:
    i=int(index)
    place=list(finish.PLACES)[i-1]
    src=f'renders/{i}.exr'
    finish.PLACES[place]['raw']=.057 if i!=5 else .10
    if i==3: finish.PLACES[place]['exposure']=5.5
    bgr=finish.finish(place,src)[...,::-1].copy()
    cv.imwrite(f'renders/{i}.png',bgr)
    f=OpenEXR.File(src,separate_channels=True)
    z=next(v.pixels for p in f.parts for k,v in p.channels.items() if k.endswith('Depth.Z')).astype(np.float32)
    print(place,z.shape,np.percentile(z,[0,1,25,50,75,99,100]),flush=True)
    np.save(f'renders/{i}.npy',np.nan_to_num(z,nan=500,posinf=500).clip(.1,500))
    cv.imwrite(f'renders/look{i}.jpg',cv.resize(bgr,(960,540),interpolation=cv.INTER_AREA))
