"""Where the coconut is and how it is turned, written down by Blender itself."""
import numpy as np, os
S=(__import__('os').environ['GROVE'] + '/scan/raw/coconut.npy'); T=np.load(S) if os.path.exists(S) else None
def coconut(f):
    f=min(max(float(f),798.),899.); i=int(np.floor(f)); q=f-i; a=T[i-798]
    if q<1e-6: return a.astype(float)
    b=T[min(i+1,899)-798]; m=a*(1-q)+b*q; u,_,v=np.linalg.svd(m[:3,:3]); m=m.astype(float); m[:3,:3]=u@v; return m
