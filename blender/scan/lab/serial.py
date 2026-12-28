"""serial.py kinds seconds : one part after the other, one heavy job at a time; safe to stop and start again."""
import os, subprocess as sp, sys, time, glob
S = (__import__('os').environ['GROVE'] + '/scan/'); T0 = time.time(); LIM = float(sys.argv[2]); ST = [0, 218, 391, 632, 899]; PY = sys.executable; left = lambda: LIM - (time.time() - T0)
FRAMES = sorted({*range(0, 66), *range(66, 586, 2), 391, *range(586, 642), *range(642, 790, 2), *range(790, 900)})
for k in sys.argv[1]:
    size = ['--w', '1600', '--h', '900'] if k == 'w' else ['--w', '720', '--h', '900', '--tall', '1']; suf = '-p' if k == 'n' else ''; os.makedirs(S + f'raw/{k}', exist_ok=True)
    for i in range(4):
        if os.path.exists(S + f'master2/{i + 1}{suf}.mkv'): continue
        while True:
            need = [f for f in FRAMES if ST[i] - 18 <= f <= ST[i + 1] + 18 and not os.path.exists(S + f'raw/{k}/{f:03d}.npz')]
            if not need: break
            if left() < 240: print('PAUSED', flush=True); sys.exit()
            for q in glob.glob(S + f'raw/{k}/tmp*') + glob.glob(S + f'raw/{k}/part*'): os.remove(q)
            t = time.time(); r = sp.run([PY, S + 'world.py', '--raw', '1', '--ctx', '0,899', '--frames', ','.join(map(str, need)), *size, '--resume', '1', '--limit', str(left() - 60), '--out', S + f'raw/{k}/'], cwd=S, stdout=open(S + f'raw/{k}.log', 'w'), stderr=sp.STDOUT); done = sum(os.path.exists(S + f'raw/{k}/{f:03d}.npz') for f in need); print(k, i + 1, 'frames', f'{done}/{len(need)}', round(time.time() - t), 's', 'exit', r.returncode, flush=True)
            if not done: sys.exit('no progress')
        if left() < 120: print('PAUSED', flush=True); sys.exit()
        t = time.time(); r = sp.run([PY, S + 'lab/film2.py', k, str(i), str(left() - 90)], cwd=S, capture_output=True, text=True); print(k, i + 1, 'finish', r.stdout.strip()[-200:], round(time.time() - t), 's', r.stderr[-300:] if r.returncode else '', flush=True)
        if r.returncode or not os.path.exists(S + f'master2/{i + 1}{suf}.mkv'): sys.exit()
        print('PART', k, i + 1, 'READY', flush=True); sys.exit()      # stop here so it can be looked at
print('ALL READY', flush=True)
