"""Build frame-aligned previews and a sparse track for rapid scrolling."""
from bisect import bisect_left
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


def index(file, count, span=group):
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
        assert ('K' in p['flags']) == (i % span == 0)
        assert offsets[i+1] - offsets[i] == int(p['size'])
    # Read the AVCDecoderConfigurationRecord from FFmpeg's fast-start header.
    data = file.read_bytes()[:offsets[0]]
    start = data.index(b'avcC')
    size = int.from_bytes(data[start-4:start], 'big')
    description = data[start+4:start+size-4]
    assert description[0] == 1
    return dict(codec='avc1.' + description[1:4].hex(), description=list(description),
                offsets=offsets, group=span)


def fast_scroll(suffix, size, crf, timeline):
    """Keep 88 real poses spaced along the route, including every chapter."""
    profiles = json.loads((root / 'motion.js').read_text().split('=', 1)[1].strip().rstrip(';'))
    first, second = ('tablet', 'phone') if suffix else ('squareWide', 'wide')
    distance = [(a+3*b)/4 for a, b in zip(profiles[first], profiles[second])]
    poses = [bisect_left(distance, 899*i/87) for i in range(88)]
    for stop in [218, 391, 632]:
        closest = min(range(len(poses)), key=lambda i: abs(distance[poses[i]]-distance[stop]))
        poses[closest] = stop
    assert len(set(poses)) == 88 and poses == sorted(poses)
    target = root / f'scrub{suffix}-lite.mp4'
    filters, inputs = [], []
    for i, (start, end) in enumerate(zip([0,218,391,632], [218,391,632,900])):
        inputs.extend(['-i', root / f'{i+1}{suffix}.mp4'])
        ids = [timeline.index(t)-timeline.index(start) for t in poses if start <= t < end]
        select = '+'.join(f'eq(n,{n})' for n in ids)
        filters.append(f"[{i}:v]select='{select}',scale={size}:flags=lanczos,setpts=N/(30*TB)[p{i}]")
    filters.append('[p0][p1][p2][p3]concat=n=4:v=1:a=0,setpts=N/(30*TB)[v]')
    subprocess.run([
        'ffmpeg', '-v', 'error', '-y', *inputs, '-filter_complex', ';'.join(filters),
        '-map', '[v]', '-r', '30', '-an', '-c:v', 'libx264', '-crf', str(crf),
        '-g', '12', '-sc_threshold', '0', '-bf', '0', '-pix_fmt', 'yuv420p',
        '-threads', '4', '-movflags', '+faststart', target
    ], check=True)
    return target.name, dict(index(target, len(poses), 12), poses=poses)


if __name__ == '__main__':
    originals = json.loads((root / 'frames.js').read_text().split('=', 1)[1].strip().rstrip(';'))
    previews = {}
    for suffix, size, crf in [('', '640:360', 30), ('-p', '384:480', 29)]:
        name, info = fast_scroll(suffix, size, crf, originals['times'])
        previews[name] = info
        for i in range(1, 5):
            src = root / f'{i}{suffix}.mp4'
            dest = root / f'{i}{suffix}-lite.mp4'
            encode(src, dest, size, crf)
            previews[dest.name] = index(dest, len(originals[src.name]['offsets'])-1)
            print(dest.name, dest.stat().st_size, 'bytes', flush=True)
    (root / 'previews.js').write_text('window.grovePreviews=' +
                                      json.dumps(previews, separators=(',', ':')) + ';\n')
