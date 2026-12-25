#!/usr/bin/env python3
"""Prepare the film for the scroll world.

    pip install numpy opencv-python-headless        (ffmpeg must be on PATH)
    python3 tools/prepare_film.py

Reads  public/media/philosykos-journey.mp4 (never modified)
Writes public/media/film/*  and  film.js

Follows the clip recipe of https://github.com/oso95/scroll-world: real footage,
clips that meet on consecutive frames, full resolution, close keyframes.

  1. Drops repeated frames (the export holds 24 fps footage in a 30 fps file) and
     trims its black edge. Colours are left exactly as exported.
  2. Repairs the one bad join. The export cross-dissolves from the valley into the
     orchard, which shows as a double exposure when you stop on it. Those six
     frames are replaced by a camera move: the orchard rises, solid, in front of
     the valley, as if the camera swooped down between the trees.
  3. Thins out the second in which the film stands still at the old tree.
  4. Cuts the result into clips and encodes them for scrubbing.
"""
import hashlib
import json
import shutil
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "public/media/philosykos-journey.mp4"
OUT = ROOT / "public/media/film"
TMP = Path(tempfile.mkdtemp())
FPS = 24

# Numbers below count unique frames of this export. Check them again for a new film.
VALLEY = (153, 166)          # last clean frames before the dissolve
ORCHARD = 173                # first clean frame after it
MOVE = 21                    # frames the swoop takes
STILL = {264, 266, 269, 273, 278, 284, 290}    # what stays of 264 to 291, where nothing moves
END_SKIP = {455, 457}
CUTS = [76, 150, 238, 318]   # clip joins, counted in the finished film
TALL_X = [0.29, 0.29, 0.31, 0.42, 0.25]        # left edge of each clip's upright crop (0..1)
TALL_W = 0.5
PLACES = {"leaf": 66, "fruit": 128, "wood": 286}
TAGS = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "iec61966-2-1", "-color_range", "tv"]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


# ---------- the swoop ----------

W, H = 1920, 1080
YH, XV = 590.0, 1110.0       # horizon and vanishing point of the orchard run
UP = 640                     # foliage painted above the frame, so treetops have somewhere to be

ss=lambda x,a,b:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
X,Y=np.meshgrid(np.arange(W,dtype=np.float32),np.arange(-UP,H,dtype=np.float32)); rng=np.random.default_rng(5)
def noise(s): 
    n=cv2.resize(rng.normal(size=(int((H+UP)/s)+2,int(W/s)+2)).astype(np.float32),(W,H+UP),interpolation=cv2.INTER_CUBIC); return n/n.std()
n1,n2,n3=noise(95),noise(34),noise(13)
def crowns():
    """Height of the treetops: a rounded crown per tree, larger as the rows come closer."""
    x=np.arange(W,dtype=np.float32); d=np.abs(x-XV); left=YH-1.10*d; right=np.where(d<205,YH-2.95*d,-15-.52*(d-205)); base=np.where(x<XV,left,right)
    u=np.log(np.maximum(d,30)/30)*3.1; bump=(np.abs(np.sin(u*np.pi*.5+.6))**.7-.6)*np.clip(d*.20,6,150); return base-bump
TOP=crowns()[None]; SIL=ss(Y-TOP+n1*20+n2*24+n3*12,-16,22)*1.0
def sky(im):
    hsv=cv2.cvtColor(im.astype(np.uint8),cv2.COLOR_BGR2HSV).astype(np.float32); s,v=cv2.GaussianBlur(hsv[...,1],(0,0),1.2),cv2.GaussianBlur(hsv[...,2],(0,0),1.2)
    return ss(v,196,236)*(1-ss(s,62,112))*(1-ss(Y[UP:],YH-40,YH+10))
# Foliage above the frame: carried outward along the direction of travel, broken up so it does not repeat.
_s=np.minimum(1,(YH-14-np.abs(n1)*26-np.abs(n2)*14)/np.maximum(YH-Y,1)); _s=np.where(Y<14,_s*(1-.10*ss(-Y,0,120)*(.5+.5*np.tanh(n1*.9+n2*.6))),1)
MX,MY=(XV+(X-XV)*_s+np.where(Y<14,n2*16+n3*5,0)*ss(-Y,-14,60)).astype(np.float32),(YH+(Y-YH)*_s+np.where(Y<14,n3*4,0)*ss(-Y,-14,60)).astype(np.float32)
def tall(im): return cv2.remap(im,MX,MY,cv2.INTER_LINEAR,borderMode=cv2.BORDER_REFLECT_101).reshape(H+UP,W,-1)
def skyplate(im,k):
    w=(k>.9).astype(np.float32); rows=(im*w[...,None]).sum(1)/np.maximum(w.sum(1),1)[:,None]; ok=np.where(w.sum(1)>40)[0]; r=np.stack([np.interp(np.arange(H),ok,rows[ok,c]) for c in range(3)],1).astype(np.float32)
    return cv2.GaussianBlur(np.repeat(r[:,None],W,1),(0,0),12)
N, VAL, ORC0 = MOVE, list(range(VALLEY[0], VALLEY[1] + 1)), ORCHARD
def ease(u): u=np.clip(u,0,1); return 1-(1-u)**2.3*(1+1.1*u)
def shift(j): return 1560*(1-ease((j+.3)/(N-.4)))
def one(j):
    val=rd(VAL[min(j,len(VAL)-1)])
    if j>=len(VAL): z=1.022**(j-len(VAL)+1); val=cv2.warpAffine(val,np.float32([[z,0,XV*(1-z)],[0,z,560*(1-z)]]),(W,H),borderMode=cv2.BORDER_REPLICATE)
    orc=rd(ORC0+j); k=sky(orc); m=(1-k)[...,None]; blur=lambda q:cv2.GaussianBlur(q,(0,0),38)
    leafy=blur(orc*m)/np.maximum(blur(m.squeeze()),.02)[...,None]; T=tall(orc*m+leafy*(1-m)); T[UP:]=orc    # no sky in the added foliage
    al=np.vstack([np.ones((UP,W),np.float32),1-k]); join=ss(Y,-10,60); al=al*join+np.where(Y<60,1,al)*(1-join)*1.0 
    al=np.where(Y<0,SIL,al)                                                # the painted crowns only above the frame
    near=np.clip(np.abs(X-XV)/900,0,1); src=np.dstack([T*al[...,None],al*255]).astype(np.float32); acc=0; K=14
    yy=np.arange(H,dtype=np.float32)[:,None]+UP
    for q in range(K):
        d=shift(j+(q/(K-1)-.5)*.55)*(.86+.3*near[UP:]); acc=acc+cv2.remap(src,X[UP:],(yy-d).astype(np.float32),cv2.INTER_LINEAR,borderMode=cv2.BORDER_CONSTANT,borderValue=(0,0,0,0))
    acc/=K; a=(acc[...,3:]/255).clip(0,1); back=ss(j,N-9,N-2); bg=val*(1-back)+skyplate(orc,k)*back
    out=bg*(1-a)+acc[...,:3]; end=ss(j,N-2.6,N-.4); return (out*(1-end)+orc*end).clip(0,255).astype(np.uint8)


def rd(n):
    return cv2.imread(str(TMP / f"{n}.png")).astype(np.float32)


# ---------- the film ----------

def repeats():
    cap, prev, i, out = cv2.VideoCapture(str(SOURCE)), None, 0, []
    while True:
        ok, frame = cap.read()
        if not ok:
            return out, i
        grey = cv2.cvtColor(cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None and np.mean(cv2.absdiff(prev, grey)) < 0.15:
            out.append(i)
        prev, i = grey, i + 1


def main():
    cv2.setNumThreads(1)
    OUT.mkdir(parents=True, exist_ok=True)
    drop, count = repeats()
    unique = count - len(drop)
    fine = ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "3", "-pix_fmt", "yuv420p", "-r", FPS, *TAGS]
    clean = TMP / "clean.mp4"
    ffmpeg("-i", SOURCE, "-an", "-vf", f"select='not({'+'.join(f'eq(n,{d})' for d in drop)})',crop=1908:1074:6:3,"
           f"scale=1920:1080:flags=lanczos,setsar=1,setpts=N/{FPS}/TB", *fine, clean)

    ffmpeg("-i", clean, "-vf", f"select='between(n,{VALLEY[0]},{ORCHARD + MOVE})',scale=in_color_matrix=bt709:in_range=tv,format=rgb24",
           "-vsync", "0", "-start_number", VALLEY[0], "-compression_level", "1", TMP / "%d.png")
    with ThreadPoolExecutor(4) as pool:
        for j, image in enumerate(pool.map(one, range(MOVE))):
            cv2.imwrite(str(TMP / f"swoop-{j:02d}.png"), image)
    swoop = TMP / "swoop.mp4"
    ffmpeg("-framerate", FPS, "-i", TMP / "swoop-%02d.png", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setsar=1", *fine, swoop)

    rest = [n for n in range(ORCHARD + MOVE, unique) if n not in END_SKIP and (not 264 <= n <= 291 or n in STILL)]
    parts = [(clean, range(0, VALLEY[0])), (swoop, range(MOVE)), (clean, rest)]
    frames = sum(len(r) for _, r in parts)
    graph = ";".join(f"[{i}:v]select='{'+'.join(f'eq(n,{n})' for n in r)}',setpts=N/{FPS}/TB[p{i}]" for i, (_, r) in enumerate(parts))
    film = TMP / "film.mp4"
    script = TMP / "graph.txt"
    script.write_text(graph + ";[p0][p1][p2]concat=n=3:v=1[v]")
    ffmpeg(*sum((["-i", f] for f, _ in parts), []), "-filter_complex_script", script, "-map", "[v]", *fine, film)

    edges = [0, *CUTS, frames]
    x264 = ["-an", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-bf", "0", "-g", "4",
            "-keyint_min", "4", "-sc_threshold", "0", "-movflags", "+faststart", "-threads", "2", *TAGS]
    crisp = "unsharp=5:5:0.45:5:5:0"
    jobs, clips = [], []
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        trim, x = f"trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS", int(TALL_X[i] * 960) * 2
        jobs.append(["-i", film, "-vf", f"{trim},{crisp}", *x264, "-crf", "21", OUT / f"wide-{i + 1}.mp4"])
        jobs.append(["-i", film, "-vf", f"{trim},crop={int(TALL_W * 1920)}:1080:{x}:0,{crisp}", *x264, "-crf", "23", OUT / f"tall-{i + 1}.mp4"])
        clips.append({"from": a, "to": b, "tallX": round(x / 1920, 4)})
    jobs.append(["-i", film, "-vf", "scale=854:480:flags=lanczos", *x264, "-crf", "29", OUT / "light.mp4"])

    def still(frame, name, width, crop="null", quality=5):
        jobs.append(["-ss", f"{frame / FPS:.4f}", "-i", film, "-frames:v", "1", "-vf",
                     f"{crop},{crisp},scale={width}:-2:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc,format=yuvj420p",
                     "-q:v", quality, OUT / name])
    still(0, "first-wide.jpg", 1920)
    still(0, "first-tall.jpg", 960, f"crop=960:1080:{int(TALL_X[0] * 960) * 2}:0")
    for name, frame in {**PLACES, "scent": frames - 1}.items():
        still(frame, f"{name}.jpg", 1600)
    still(frames - 1, "share.jpg", 1200)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda job: ffmpeg(*job), jobs))

    digest = hashlib.sha1()
    for clip in sorted(OUT.glob("*.mp4")):
        digest.update(clip.read_bytes())
    data = {"version": digest.hexdigest()[:8], "fps": FPS, "frames": frames, "tallW": TALL_W, "clips": clips, "places": PLACES}
    (ROOT / "film.js").write_text("// Written by tools/prepare_film.py. Do not edit by hand.\nexport default " + json.dumps(data) + ";\n")
    print(frames, "frames,", round(frames / FPS, 1), "seconds")
    shutil.copy(film, ROOT / ".film-master.mp4")
    shutil.rmtree(TMP)


if __name__ == "__main__":
    main()
