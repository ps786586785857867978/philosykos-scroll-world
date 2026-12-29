"""Make the site's files from the finished parts that film2.py keeps, in exactly the format its player expects.
assemble.py leg w|n part crf    encode one part, 1 to 4
assemble.py index               once all eight parts are there: the five stills for both layouts, and frames.js"""
import cv2, glob, json, os, subprocess as sp, sys
S = (__import__('os').environ['GROVE'] + '/scan/'); REPO = (__import__('os').environ['GROVE'] + '/../'); OUT = S + 'release/grove/'; os.makedirs(OUT, exist_ok=True)
j = open(REPO + 'public/grove/frames.js').read(); TIMES = json.loads(j[j.index('{'):j.rindex('}') + 1])['times']; SUF = {'w': '', 'n': '-p'}; STOPS = [0, 218, 391, 632, 899]
def index(name):
    data = open(OUT + name, 'rb').read(); pk = json.loads(sp.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v', '-show_packets', '-show_entries', 'packet=pos,size,flags', '-of', 'json', OUT + name]))['packets']; o = data.index(b'avcC'); n = int.from_bytes(data[o - 4:o], 'big'); cfg = data[o + 4:o - 4 + n]; st = [int(p['pos']) for p in pk]
    for i, p in enumerate(pk): assert ('K' in p['flags']) == (i % 6 == 0) and (i == 0 or st[i] == st[i - 1] + int(pk[i - 1]['size']))
    return dict(codec='avc1.' + cfg[1:4].hex(), description=list(cfg), offsets=st + [st[-1] + int(pk[-1]['size'])])
def leg(kind, part, crf):
    name = f'{part}{SUF[kind]}'; out = OUT + name + '.mp4'
    n = TIMES.index(STOPS[part]) - TIMES.index(STOPS[part - 1]) + 1; zones = f'zones=0,0,b=2.6/{n - 1},{n - 1},b=6'      # two files meet in the same picture at each stop: extra data for that one picture only, or the player pauses there while it unpacks the group
    sp.run(['ffmpeg', '-v', 'error', '-y', '-i', S + f'master2/{name}.mkv', '-an', '-c:v', 'libx264', '-preset', 'slow', '-pix_fmt', 'yuv420p', '-crf', str(crf), '-g', '6', '-keyint_min', '6', '-sc_threshold', '0', '-bf', '0', '-x264-params', zones, '-movflags', '+faststart', out], check=True); print(name, len(index(name + '.mp4')['offsets']) - 1, 'pictures', round(os.path.getsize(out) / 1e6, 1), 'MB', flush=True)
def still(part, suf, last):      # the first or last picture of a finished part, so a still and the film it hands over to are the same picture
    c = cv2.VideoCapture(S + f'master2/{part}{suf}.mkv'); im = None
    while True:
        ok, f = c.read()
        if not ok: return im
        im = f
        if not last: return im
if __name__ == '__main__':
    if sys.argv[1] == 'leg': leg(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    elif sys.argv[1] == 'index':
        d = {f'{p}{s}.mp4': index(f'{p}{s}.mp4') for p in range(1, 5) for s in SUF.values()}; d = dict(sorted(d.items())); d['times'] = TIMES; open(OUT + 'frames.js', 'w').write('window.groveFrames=' + json.dumps(d, separators=(',', ':')) + ';\n')
        for s in SUF.values():
            for n in range(5): cv2.imwrite(OUT + f'{n + 1}{s}.webp', still(min(n + 1, 4), s, n == 4), [cv2.IMWRITE_WEBP_QUALITY, 90])
        print('total', round(sum(os.path.getsize(p) for p in glob.glob(OUT + '*.mp4')) / 1e6, 1), 'MB')
