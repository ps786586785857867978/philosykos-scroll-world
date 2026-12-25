#!/usr/bin/env python3
"""Turn a film export into the pictures the scroll world draws from.

    pip install numpy opencv-python-headless onnxruntime
    python3 tools/prepare_world.py [--upscaler realesr-general-x4v3.onnx]

Reads  public/media/philosykos-journey.mp4 (never modified)
Writes public/media/world/*  and  world.js

The page does not scrub video. It holds a set of sharp key pictures and, between
each pair, a small map of how the paint moves from one to the next. The graphics
card uses those maps to draw the exact in-between picture for any scroll position,
so there is nothing to seek and no frame rate to notice.

  1. Drop repeated frames and trim the black edge of the export.
  2. Keep only the SHOTS listed below. The run through the orchard (5.9 to 9.8 s)
     is left out: it is motion-blurred and cross-dissolved in the export, so it
     cannot be stopped on. The page crosses that gap with painted foliage instead.
  3. Pick keys by distance moved, not time, so still stretches vanish and equal
     scroll always gives equal movement.
  4. Optionally sharpen each key with a small upscaler (BSD-licensed Real-ESRGAN).
"""
import argparse
import hashlib
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "public/media/philosykos-journey.mp4"
OUT = ROOT / "public/media/world"
CACHE = ROOT / ".cache"

EDGE = 6                    # black columns to trim from each side, in pixels
SHOTS = {"fig": (0.0, 5.86), "tree": (9.84, 19.1)}   # source seconds
STEP = 26                   # movement between keys, in pixels of a 1920-wide picture
WIDE = (2304, 1296)
TALL_W = 0.5                # width of the upright crop, as a share of the picture
FLOW = (240, 135)           # size of one movement map
COLUMNS = 8                 # movement maps per row of the sheet


def read_frames():
    """Unique frames inside SHOTS, trimmed, with the source time of each."""
    cap, prev, i, shots = cv2.VideoCapture(str(SOURCE)), None, 0, {k: [] for k in SHOTS}
    fps = cap.get(cv2.CAP_PROP_FPS)
    while True:
        ok, frame = cap.read()
        if not ok:
            return shots
        t, i = i / fps, i + 1
        small = cv2.cvtColor(cv2.resize(frame, (480, 270), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY)
        repeat = prev is not None and np.mean(cv2.absdiff(prev, small)) < 0.15
        prev = small
        for name, (a, b) in SHOTS.items():
            if a <= t <= b and not repeat:
                crop = frame[3:-3, EDGE:-EDGE]
                shots[name].append((t, cv2.resize(crop, (1920, 1080), interpolation=cv2.INTER_LANCZOS4)))


DIS = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
DIS.setFinestScale(1)


def flow(a, b):
    """Movement from a to b, in pixels of a 1920-wide picture."""
    grey = [cv2.cvtColor(cv2.resize(x, (960, 540), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY) for x in (a, b)]
    return DIS.calc(*grey, None) * 2


def pick_keys(frames):
    """Indices of the keys, and how far the picture has moved by each."""
    keys, moved, since = [0], [0.0], 0.0
    for i in range(1, len(frames)):
        since += float(np.hypot(*flow(frames[i - 1][1], frames[i][1]).transpose(2, 0, 1)).mean())
        if since >= STEP or i == len(frames) - 1:
            keys.append(i)
            moved.append(moved[-1] + since)
            since = 0.0
    return keys, moved


def pack(f):
    """A movement map small enough to send: 8 bits per axis and one scale."""
    s = cv2.resize(cv2.GaussianBlur(f, (0, 0), 3), FLOW, interpolation=cv2.INTER_AREA)
    top = float(np.abs(s).max()) or 1.0
    return np.round(s / top * 127 + 128).astype(np.uint8), top


def sharpen(img, name, net):
    if not net:
        soft = cv2.GaussianBlur(img, (0, 0), 1.6)
        return cv2.resize(cv2.addWeighted(img, 1.5, soft, -0.5, 0), WIDE, interpolation=cv2.INTER_LANCZOS4)
    CACHE.mkdir(exist_ok=True)
    saved = CACHE / f"{name}.png"
    if saved.exists():
        return cv2.imread(str(saved))
    # The film carries less detail than its size suggests, so 1280 x 720 loses nothing here.
    base = cv2.resize(img, (1280, 720), interpolation=cv2.INTER_AREA)
    big = np.zeros((2880, 5120, 3), np.uint8)
    for y in range(0, 720, 240):
        for x in range(0, 1280, 320):
            y0, y1, x0, x1 = max(y - 12, 0), min(y + 252, 720), max(x - 12, 0), min(x + 332, 1280)
            tile = base[y0:y1, x0:x1, ::-1].transpose(2, 0, 1)[None].astype(np.float32) / 255
            up = (net.run(None, {net.get_inputs()[0].name: tile})[0][0].transpose(1, 2, 0)[..., ::-1].clip(0, 1) * 255)
            oy, ox = (y - y0) * 4, (x - x0) * 4
            big[y * 4:(y + 240) * 4, x * 4:(x + 320) * 4] = up[oy:oy + 960, ox:ox + 1280]
    # Keep some of the original so the brushwork survives.
    img = cv2.addWeighted(cv2.resize(big, WIDE, interpolation=cv2.INTER_AREA), 0.75,
                          cv2.resize(img, WIDE, interpolation=cv2.INTER_CUBIC), 0.25, 0)
    cv2.imwrite(str(saved), img)
    return img


def webp(img, name, quality):
    """quality above 100 means lossless."""
    cv2.imwrite(str(OUT / f"{name}.webp"), img, [cv2.IMWRITE_WEBP_QUALITY, quality])


def main():
    args = argparse.ArgumentParser()
    args.add_argument("--upscaler")
    args.add_argument("--plan", action="store_true", help="show the keys and stop")
    args = args.parse_args()
    shots, plan, keys = read_frames(), {}, []
    for name, frames in shots.items():
        index, moved = pick_keys(frames)
        plan[name] = {"first": len(keys), "moved": [round(m, 1) for m in moved],
                      "times": [round(frames[i][0], 2) for i in index]}
        keys += [(name, frames[i][1]) for i in index]
        print(name, len(index), "keys,", round(moved[-1]), "px of movement")
    if args.plan:
        return print(json.dumps(plan))

    OUT.mkdir(parents=True, exist_ok=True)
    net = None
    if args.upscaler:
        import onnxruntime
        net = onnxruntime.InferenceSession(args.upscaler)
    rows = -(-len(keys) // COLUMNS)
    sheet = np.full((rows * FLOW[1], COLUMNS * FLOW[0] * 2, 3), 128, np.uint8)
    scale, jobs = [], []
    with ThreadPoolExecutor(3) as pool:
        for i, (shot, img) in enumerate(keys):
            if i + 1 < len(keys) and keys[i + 1][0] == shot:
                (there, a), (back, b) = pack(flow(img, keys[i + 1][1])), pack(flow(keys[i + 1][1], img))
                y, x = (i // COLUMNS) * FLOW[1], (i % COLUMNS) * FLOW[0] * 2
                for k, m in enumerate((there, back)):
                    # OpenCV stores blue first, so red is x and green is y in the browser.
                    sheet[y:y + FLOW[1], x + k * FLOW[0]:x + (k + 1) * FLOW[0], 2] = m[..., 0]
                    sheet[y:y + FLOW[1], x + k * FLOW[0]:x + (k + 1) * FLOW[0], 1] = m[..., 1]
                scale.append([round(a, 1), round(b, 1)])
            else:
                scale.append([0, 0])
            fine = sharpen(img, f"{shot}-{i:03d}", net)
            left = {"fig": 0.29, "tree": 0.42}[shot]
            if shot == "tree":   # follow the subject from the trunk to the bottle
                t = plan["tree"]["times"][i - plan["tree"]["first"]]
                left = float(np.interp(t, [9.8, 13.5, 15.6], [0.42, 0.42, 0.25]))
            x = round(left * WIDE[0])
            plan[shot].setdefault("left", []).append(round(x / WIDE[0], 4))
            jobs += [pool.submit(webp, fine, f"wide-{i:02d}", 78),
                     pool.submit(webp, fine[:, x:x + round(TALL_W * WIDE[0])], f"tall-{i:02d}", 76),
                     pool.submit(webp, cv2.resize(fine, (512, 288), interpolation=cv2.INTER_AREA), f"small-{i:02d}", 62)]
        for job in jobs:
            job.result()
    webp(sheet, "movement", 101)
    # The picture shown when the page is shared.
    cv2.imwrite(str(OUT / "share.jpg"), cv2.resize(fine, (1200, 675), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 82])

    digest = hashlib.sha1()
    for file in sorted(OUT.glob("*.webp")):
        digest.update(file.read_bytes())
    data = {"version": digest.hexdigest()[:8], "tallW": TALL_W, "columns": COLUMNS, "rows": rows,
            "flow": FLOW, "scale": scale, "shots": plan}
    (ROOT / "world.js").write_text("// Written by tools/prepare_world.py. Do not edit by hand.\nexport default "
                                   + json.dumps(data, separators=(",", ":")) + ";\n")


if __name__ == "__main__":
    main()
