"""Build temporary playback tracks from the original MP4s, retaining every sample."""
import json
from pathlib import Path
import subprocess

root = Path(__file__).resolve().parents[1] / 'public' / 'grove'
group = 24


def encode(source, target, size, crf):
    subprocess.run([
        'ffmpeg', '-y', '-v', 'error', '-i', source, '-an',
        '-vf', f'scale={size}:flags=lanczos', '-fps_mode', 'passthrough',
        '-c:v', 'libx264', '-preset', 'medium', '-crf', str(crf), '-g', str(group),
        '-sc_threshold', '0', '-bf', '0', '-pix_fmt', 'yuv420p', '-threads', '4',
        '-movflags', '+faststart', target
    ], check=True)


def index(file, count):
    info = json.loads(subprocess.check_output([
        'ffprobe', '-v', 'error', '-select_streams', 'v:0', '-of', 'json',
        '-show_entries', 'stream=avg_frame_rate,has_b_frames:packet=pos,size,flags,pts_time', file
    ]))
    stream, = info['streams']
    packets = info['packets']
    assert len(packets) == count and stream['avg_frame_rate'] == '30/1'
    assert not stream['has_b_frames']
    offsets = [int(p['pos']) for p in packets]
    offsets.append(offsets[-1] + int(packets[-1]['size']))
    for i, p in enumerate(packets):
        assert abs(float(p['pts_time']) - i/30) < .00001
        assert ('K' in p['flags']) == (i % group == 0)
        assert offsets[i+1] - offsets[i] == int(p['size'])
    # Read the AVCDecoderConfigurationRecord from FFmpeg's fast-start header.
    data = file.read_bytes()[:offsets[0]]
    start = data.index(b'avcC')
    size = int.from_bytes(data[start-4:start], 'big')
    description = data[start+4:start+size-4]
    assert description[0] == 1
    return dict(codec='avc1.' + description[1:4].hex(), description=list(description),
                offsets=offsets, group=group)


if __name__ == '__main__':
    originals = json.loads((root / 'frames.js').read_text().split('=', 1)[1].strip().rstrip(';'))
    previews = {}
    for suffix, size, crf in [('', '640:360', 30), ('-p', '384:480', 29)]:
        for i in range(1, 5):
            src = root / f'{i}{suffix}.mp4'
            dest = root / f'{i}{suffix}-lite.mp4'
            encode(src, dest, size, crf)
            previews[dest.name] = index(dest, len(originals[src.name]['offsets'])-1)
            print(dest.name, dest.stat().st_size, 'bytes', flush=True)
    (root / 'previews.js').write_text('window.grovePreviews=' +
                                      json.dumps(previews, separators=(',', ':')) + ';\n')
