"""Intel's cleaner, called on light that already holds dozens of rays per pixel shared between neighbouring frames."""
import ctypes, glob, numpy as np, os
D=__import__('os').path.join(__import__('os').path.dirname(__import__('importlib.util').util.find_spec('bpy').origin), 'lib', '')
for n in sorted(glob.glob(D+'libtbb*.so*')): 
    try: ctypes.CDLL(n,mode=ctypes.RTLD_GLOBAL)
    except OSError: pass
O=ctypes.CDLL(D+'libOpenImageDenoise.so.2',mode=ctypes.RTLD_GLOBAL); V=ctypes.c_void_p; C=ctypes.c_char_p; Z=ctypes.c_size_t
O.oidnNewDevice.restype=V; O.oidnNewDevice.argtypes=[ctypes.c_int]; O.oidnCommitDevice.argtypes=[V]; O.oidnNewFilter.restype=V; O.oidnNewFilter.argtypes=[V,C]
O.oidnSetSharedFilterImage.argtypes=[V,C,V,ctypes.c_int,Z,Z,Z,Z,Z]; O.oidnSetFilterBool.argtypes=[V,C,ctypes.c_bool]; O.oidnCommitFilter.argtypes=[V]; O.oidnExecuteFilter.argtypes=[V]; O.oidnGetDeviceError.argtypes=[V,ctypes.POINTER(C)]; O.oidnGetDeviceError.restype=ctypes.c_int; O.oidnReleaseFilter.argtypes=[V]
dev=O.oidnNewDevice(1); O.oidnCommitDevice(dev)
def clean(rgb,albedo=None):
    rgb=np.ascontiguousarray(rgb.astype(np.float32)); al=None if albedo is None else np.ascontiguousarray(albedo.astype(np.float32)); out=np.empty_like(rgb); h,w=rgb.shape[:2]; f=O.oidnNewFilter(dev,b'RT'); O.oidnSetSharedFilterImage(f,b'color',rgb.ctypes.data,3,w,h,0,0,0); O.oidnSetSharedFilterImage(f,b'output',out.ctypes.data,3,w,h,0,0,0); O.oidnSetFilterBool(f,b'hdr',True);
    if al is not None: O.oidnSetSharedFilterImage(f,b'albedo',al.ctypes.data,3,w,h,0,0,0)
    O.oidnCommitFilter(f); O.oidnExecuteFilter(f)
    m=C(); e=O.oidnGetDeviceError(dev,ctypes.byref(m)); O.oidnReleaseFilter(f)
    if e: raise RuntimeError((e,m.value))
    return out
