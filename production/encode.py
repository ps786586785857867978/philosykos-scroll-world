"""Encode four independently downloadable sections from a single uninterrupted 720-frame take."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,subprocess as sp,os
from route import STOPS,spline
out=Path(os.environ.get('MOVIES',Path(__file__).resolve().parents[1]/'public'/'grove'))
out.mkdir(exist_ok=True,parents=True)
cv.setNumThreads(2)
# In a portrait crop, lead from the figs to the lane and follow the shell before revealing the label.
centers=spline([(0,.258),(10,.257),(36,.472),(68,.517),(108,.474),(160,.504),(204,.47),
                (248,.485),(290,.51),(320,.511),(388,.50),(450,.51),(480,.543),
                (515,.508),(552,.50),(573,.48),(600,.366),(638,.26),
                (667,.222),(681,.224),(708,.479),(719,.479)],np.arange(720)).ravel()
def pipe(name,w,crf):
    return sp.Popen(['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x900','-r','30','-i','-','-an','-vcodec','libx264','-preset','veryfast','-threads','3','-pix_fmt','yuv420p','-crf',str(crf),'-g','6','-keyint_min','6','-sc_threshold','0','-bf','0','-movflags','+faststart',str(out/name)],stdin=sp.PIPE)
def index(name):
    file=out/name
    data=file.read_bytes()
    packets=json.loads(sp.check_output(['ffprobe','-v','error','-select_streams','v','-show_packets','-show_entries','packet=pos,size,flags','-of','json',str(file)]))['packets']
    offset=data.index(b'avcC')
    size=int.from_bytes(data[offset-4:offset],'big')
    config=data[offset+4:offset-4+size]
    starts=[int(p['pos']) for p in packets]
    for i,p in enumerate(packets):
        assert ('K' in p['flags'])==(i%6==0)
        if i:assert starts[i]==starts[i-1]+int(packets[i-1]['size'])
    return dict(codec='avc1.'+config[1:4].hex(),description=list(config),offsets=starts+[starts[-1]+int(packets[-1]['size'])])
def leg(i):
    start,end=STOPS[i:i+2]
    desk=pipe(f'{i+1}.mp4',1600,21)
    phone=pipe(f'{i+1}-p.mp4',720,20)
    for f in range(start,end+1):
        im=cv.imread(f'cine/{f:04d}.jpg')
        x=np.clip(centers[f]*1600,360,1240)
        small=cv.getRectSubPix(im,(720,900),(x-.5,449.5))
        if f in (start,end):
            num=STOPS.index(f)+1
            for suffix,data in [('',im),('-p',small)]:
                cv.imwrite(str(out/f'{num}{suffix}.webp'),data,[cv.IMWRITE_WEBP_QUALITY,92])
        desk.stdin.write(im.tobytes())
        phone.stdin.write(small.tobytes())
    for encoder in [desk,phone]:
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError('ffmpeg failed')
    print('Encoded',i+1,start,end,flush=True)
for arg in sys.argv[1:]:
    if arg=='index':
        info={p.name:index(p.name) for p in sorted(out.glob('*.mp4'))}
        (out/'frames.js').write_text('window.groveFrames='+json.dumps(info,separators=(',',':'))+';\n')
    else:leg(int(arg)-1)
