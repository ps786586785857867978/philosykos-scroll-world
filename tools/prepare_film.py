#!/usr/bin/env python3
"""Turn a film export into the files the scroll world needs.

    pip install numpy opencv-python-headless      (ffmpeg must be on PATH)
    python3 tools/prepare_film.py

Reads  public/media/philosykos-journey.mp4 (never modified)
Writes public/media/film/*  and  film.js

What it does, and why:
  1. Drops repeated frames. The export holds 24 fps footage in a 30 fps file, so
     every fifth frame is a copy; scrubbed slowly, each copy feels like a snag.
  2. Trims the black edge baked into the export.
  3. Measures how much the picture moves between frames and spreads the scroll
     distance to match, so still passages do not feel stuck and fast ones do not
     fly past. Each beat gets a little extra distance for reading.
  4. Encodes short clips with a keyframe every 4 frames, so any frame is cheap
     to reach in either direction: wide clips, narrower ones for upright phones,
     and one very small copy of the whole film that is ready almost at once.
"""
import hashlib
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "public/media/philosykos-journey.mp4"
OUT = ROOT / "public/media/film"

FPS = 24
EDGE = 6                       # black columns to trim from each side, in pixels
TRAVEL = 7.0                   # screens of scroll shared out by movement
CUTS = [6.3, 9.9, 14.9]        # where the film is split into clips, source seconds
TALL_X = [0.29, 0.31, 0.42, 0.25]   # left edge of each clip's upright crop (0..1)
TALL_W = 0.5                   # width of the upright crop (0..1)
# name: (source seconds, extra screens of scroll for reading)
BEATS = {"leaf": (3.1, 0.55), "fruit": (5.35, 0.6), "path": (8.3, 0.0),
         "wood": (13.3, 0.7), "scent": (19.1, 0.9)}


def measure():
    """Per frame: average movement in source pixels, and plain difference."""
    cap, prev, flow, diff = cv2.VideoCapture(str(SOURCE)), None, [0.0], [255.0]
    fps, width = cap.get(cv2.CAP_PROP_FPS), cap.get(cv2.CAP_PROP_FRAME_WIDTH)
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        grey = cv2.cvtColor(cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        if prev is not None:
            d = float(np.mean(cv2.absdiff(prev, grey)))
            diff.append(d)
            if d < 0.15:
                flow.append(0.0)
            else:
                f = cv2.calcOpticalFlowFarneback(prev, grey, None, .5, 4, 21, 3, 7, 1.5, 0)
                flow.append(float(np.mean(np.hypot(f[..., 0], f[..., 1]))) * width / 480)
        prev = grey
    return np.array(flow), np.array(diff), fps


def pace(flow, keep, fps):
    """Scroll position (in screens) at which each kept frame is shown."""
    at = lambda sec: int(np.argmin(np.abs(keep - sec * fps)))
    move = np.clip(flow[keep][1:], 0.25, 45) ** 0.38
    move = np.convolve(np.pad(move, 6, mode="edge"), np.ones(13) / 13, "valid")
    step = move / move.sum() * TRAVEL
    x = np.arange(len(step))
    for sec, extra in BEATS.values():
        if extra:
            bump = np.exp(-0.5 * ((x - at(sec)) / 13) ** 2)
            step += bump / bump.sum() * extra
    return np.concatenate([[0], np.cumsum(step)]), {k: at(s) for k, (s, _) in BEATS.items()}


def version():
    """Changes whenever the clips do, so browsers can cache them for good."""
    digest = hashlib.sha1()
    for clip in sorted(OUT.glob("*.mp4")):
        digest.update(clip.read_bytes())
    return digest.hexdigest()[:8]


def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, args)], check=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    flow, diff, fps = measure()
    keep = np.flatnonzero(diff >= 0.15)
    pos, beats = pace(flow, keep, fps)
    n, total = len(keep), pos[-1]
    print(f"{len(diff)} frames in, {n} unique, {total:.2f} screens of scroll")

    clean = OUT / "_clean.mp4"
    drop = "+".join(f"eq(n,{i})" for i in np.flatnonzero(diff < 0.15)) or "0"
    ffmpeg("-i", SOURCE, "-an", "-vf",
           f"select='not({drop})',crop=iw-{2 * EDGE}:ih:{EDGE}:0,scale=1920:1080:flags=lanczos,setsar=1,setpts=N/{FPS}/TB",
           "-r", FPS, "-c:v", "libx264", "-preset", "ultrafast", "-crf", "6", "-pix_fmt", "yuv420p", clean)

    edges = [0] + [int(np.argmin(np.abs(keep - s * fps))) for s in CUTS] + [n]
    x264 = ["-an", "-c:v", "libx264", "-preset", "slow", "-profile:v", "high", "-pix_fmt", "yuv420p", "-bf", "0",
            "-g", "4", "-keyint_min", "4", "-sc_threshold", "0", "-movflags", "+faststart", "-threads", "2"]
    jobs, clips = [], []
    for i, (a, b) in enumerate(zip(edges, edges[1:])):
        trim = f"trim=start_frame={a}:end_frame={b},setpts=PTS-STARTPTS"
        x, w = int(TALL_X[i] * 960) * 2, int(TALL_W * 960) * 2
        jobs.append(["-i", clean, "-vf", trim, *x264, "-crf", "24", OUT / f"wide-{i + 1}.mp4"])
        jobs.append(["-i", clean, "-vf", f"{trim},crop={w}:1080:{x}:0", *x264, "-crf", "25", OUT / f"tall-{i + 1}.mp4"])
        clips.append({"from": a, "to": b, "tallX": round(x / 1920, 4)})
    jobs.append(["-i", clean, "-vf", "scale=640:360:flags=lanczos", *x264, "-crf", "32", OUT / "small.mp4"])
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(lambda j: ffmpeg(*j), jobs))

    # Stills: the exact first frame (shown until video is ready) and one per beat.
    def still(frame, name, width, crop="null", quality=4):
        # JPEG uses the BT.601 matrix, the film BT.709.
        ffmpeg("-ss", f"{frame / FPS:.4f}", "-i", clean, "-frames:v", "1", "-vf",
               f"{crop},scale={width}:-2:flags=lanczos:in_color_matrix=bt709:out_color_matrix=bt601:out_range=pc,format=yuvj420p",
               "-q:v", quality, OUT / name)
    still(0, "first-wide.jpg", 1920, quality=6)
    still(0, "first-tall.jpg", int(TALL_W * 1920), f"crop={int(TALL_W * 1920)}:1080:{int(TALL_X[0] * 960) * 2}:0", quality=6)
    for name in ("leaf", "wood", "scent"):
        still(beats[name], f"{name}.jpg", 1600)
    still(n - 1, "share.jpg", 1200)
    clean.unlink()

    knots = list(range(0, n - 1, 6)) + [n - 1]
    data = {"version": version(), "fps": FPS, "frames": n, "screens": round(total, 2), "tallW": TALL_W, "clips": clips,
            "beats": {k: round(pos[f] / total, 4) for k, f in beats.items()},
            "pace": [[f, round(pos[f] / total, 4)] for f in knots]}
    (ROOT / "film.js").write_text("// Written by tools/prepare_film.py. Do not edit by hand.\nexport default "
                                  + json.dumps(data, separators=(",", ":")) + ";\n")
    print(json.dumps({k: data[k] for k in ("screens", "clips", "beats")}, indent=1))


if __name__ == "__main__":
    sys.exit(main())
