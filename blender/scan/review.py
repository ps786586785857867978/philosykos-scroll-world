"""One video to watch: the four joined parts back to back, with a short rest at every stop."""
import cv2, subprocess as sp, sys
S=(__import__('os').environ['GROVE'] + '/scan/'); suf='-p' if sys.argv[1]=='n' else ''; W,H=(720,900) if suf else (1600,900); out=sys.argv[2]; crf=sys.argv[3]
p=sp.Popen(['ffmpeg','-v','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{W}x{H}','-r','30','-i','-','-an','-c:v','libx264','-preset','slow','-crf',crf,'-pix_fmt','yuv420p','-movflags','+faststart',out],stdin=sp.PIPE); n=0
for leg in range(1,5):
    c=cv2.VideoCapture(S+f'release/grove/{leg}{suf}.mp4'); k=0; last=None
    while True:
        ok,f=c.read()
        if not ok: break
        k+=1
        if k==1 and leg>1: continue          # the stop itself is already on screen
        for _ in range(24 if k==1 else 1): p.stdin.write(f.tobytes()); n+=1
        last=f
    for _ in range(45 if leg==4 else 24): p.stdin.write(last.tobytes()); n+=1
p.stdin.close(); assert p.wait()==0; print(n,'frames',round(n/30,1),'s')
