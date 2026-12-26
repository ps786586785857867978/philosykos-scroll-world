"""Encode four independently downloadable sections from a single uninterrupted 900-frame take."""
from pathlib import Path
import cv2 as cv,numpy as np,sys,json,subprocess as sp,os
from route import STOPS,spline
out=Path(os.environ.get('MOVIES',Path(__file__).resolve().parents[1]/'public'/'grove'))
out.mkdir(exist_ok=True,parents=True)
cv.setNumThreads(2)
# Track the trunk and path. In the last approach, use a second lens on the same camera.
centers=spline([(0,.576),(42,.548),(83,.497),(158,.484),(218,.506),(268,.488),
                (316,.494),(391,.504),(490,.505),(569,.508),(632,.541),
                (678,.516),(710,.491),(748,.509),(777,.513),(810,.471),
                (835,.429),(855,.446),(888,.48),(899,.48)],np.arange(900)).ravel()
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
        vertical=cv.imread(f'portrait/{f:04d}.jpg') if f>=700 else im
        small=cv.getRectSubPix(vertical,(720,900),(x-.5,449.5))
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
