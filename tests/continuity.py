"""Decode the shipped films, checking for flashes, frame discontinuities and mismatched posters.
Run from the repository root with Python 3, ffprobe and ffmpeg on PATH.
"""
import json
from pathlib import Path
import subprocess

MEDIA = Path(__file__).resolve().parents[1] / 'public' / 'grove'
raw = (MEDIA / "frames.js").read_text()
index = json.loads(raw[raw.index("{"):raw.rindex("}") + 1])


def check_stream(name, width, height):
    """Validate the byte ranges and six-sample decode groups used by FrameTrack."""
    data = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_name,width,height,avg_frame_rate,has_b_frames:packet=pos,size,flags",
        "-of", "json", MEDIA / name
    ]))
    stream, = data["streams"]
    assert (stream["width"], stream["height"]) == (width, height), name
    if name.endswith(".webp"):
        assert stream["codec_name"] == "webp", name
        return
    assert stream["codec_name"] == "h264" and stream["avg_frame_rate"] == "30/1", name
    assert not stream["has_b_frames"], name
    offsets = index[name]["offsets"]
    assert len(offsets) == len(data["packets"]) + 1, name
    for i, packet in enumerate(data["packets"]):
        assert offsets[i] == int(packet["pos"]), (name, i)
        assert offsets[i + 1] - offsets[i] == int(packet["size"]), (name, i)
        assert ("K" in packet["flags"]) == (i % 6 == 0), (name, i)


def frames(name, width, height):
    # Area averaging preserves large changes, suppressing compression noise.
    check_stream(name, 720 if "-p." in name else 1600, 900)
    pixels = subprocess.check_output([
        "ffmpeg", "-v", "error", "-xerror", "-i", MEDIA / name, "-vf",
        f"scale={width}:{height}:flags=area", "-pix_fmt", "rgb24", "-f", "rawvideo", "-"
    ])
    stride = width * height * 3
    assert pixels and len(pixels) % stride == 0, name
    return [pixels[i:i + stride] for i in range(0, len(pixels), stride)]


def difference(a, b):
    """Mean absolute error in 8-bit RGB levels per channel."""
    return sum(abs(x - y) for x, y in zip(a, b)) / len(a)


for suffix, w, h in [("", 128, 72), ("-p", 64, 80)]:
    posters = [frames(f"{i}{suffix}.webp", w, h)[0] for i in range(1, 6)]
    seam_errors, poster_errors, changes, flashes = [], [], [], []
    previous = None
    for part in range(1, 5):
        name = f"{part}{suffix}.mp4"
        clip = frames(name, w, h)
        assert len(clip) == len(index[name]["offsets"]) - 1, name
        if previous is not None:
            seam_errors.append(difference(previous, clip[0]))
        poster_errors.extend([difference(posters[part - 1], clip[0]),
                              difference(posters[part], clip[-1])])
        previous = clip[-1]
        brightness = [sum(frame) / len(frame) for frame in clip]
        assert min(brightness) > 10 and max(brightness) < 245, f"Black or white frame in {name}"
        flashes.extend(abs(a - b) for a, b in zip(brightness, brightness[1:]))
        changes.extend(difference(a, b) for a, b in zip(clip, clip[1:]))
    print("Portrait" if suffix else "Landscape",
          "join errors", [round(x, 2) for x in seam_errors],
          "max poster error %.2f, max brightness step %.2f, max motion step %.2f" %
          (max(poster_errors), max(flashes), max(changes)))
    # These are regression limits for this particular sunlit walk, all on a 0–255 scale.
    assert max(seam_errors) < 3, "Mismatched first/last frames"
    assert max(poster_errors) < 5, "Mismatched poster"
    assert max(flashes) < 12, "Sudden exposure change"
    assert max(changes) < 40, "Abrupt jump in the camera path"
