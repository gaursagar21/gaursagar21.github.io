"""build_film.py [preview | hd | best] : builds the renderer, works out the light, draws every frame, joins it all into one video. Safe to stop and start again."""
import os, sys, subprocess, struct, lzma, zipfile, hashlib, queue, threading, time, platform
import numpy as np
from PIL import Image, ImageFilter
HERE = os.path.dirname(os.path.abspath(__file__)); os.chdir(HERE); from shots import SHOTS, FPS, X, frames, line
#            width height passes      more passes = smoother edges and shadows
SIZES = dict(preview=(480, 360, 1), hd=(1440, 1080, 4), best=(1920, 1440, 8)); RAYS = 90                # RAYS: paths per corner for the soft light
mode = sys.argv[1] if len(sys.argv) > 1 else 'hd'
if mode not in SIZES: sys.exit('Use: ./run.sh preview | hd | best')
W, H, PASSES = SIZES[mode]; FILM = './work/film'; PARTS = 'work/' + mode; OUT = f'shamli-film-{mode}.mp4'; os.makedirs(PARTS, exist_ok=True)
try: RAM = os.sysconf('SC_PHYS_PAGES') * os.sysconf('SC_PAGE_SIZE') / 2 ** 30
except (ValueError, OSError): RAM = 16
JOBS = int(os.environ.get('JOBS', 0)) or max(1, min(os.cpu_count(), int(RAM * .6 / (.5 + W * H * 7e-8))))
say = lambda *a: print(*a, flush=True); newer = lambda a, b: not os.path.exists(a) or os.path.getmtime(a) < os.path.getmtime(b)

def build():
    if not newer(FILM, 'film.c'): return
    for f in (['-mcpu=native'] if platform.machine() == 'arm64' else ['-march=native'], []):
        if subprocess.run(['cc', '-O3', *f, '-ffast-math', '-w', 'film.c', '-o', FILM, '-lm']).returncode == 0: return
    sys.exit('The C compiler failed. On a Mac: xcode-select --install')

def unpack():                                                 # scene/ -> the files film.c reads
    for s in ('day', 'night'):
        d = f'work/{s}/'; os.makedirs(d, exist_ok=True)
        if os.path.exists(d + 'ready'): continue
        say('unpacking', s); b = lzma.open(f'scene/{s}.xz').read(); nv, nt = struct.unpack('<2i', b[:8]); p = 8
        def take(rows, n):
            nonlocal p; a = np.cumsum(np.frombuffer(b, '<i4', rows * n, p).reshape(n, rows).astype(np.int64), axis=1).T; p += rows * n * 4; return a
        v = np.concatenate([take(nv, 3) / 8000, take(nv, 3) / 2000, take(nv, 2) / 16384], axis=1).astype('<f4'); t = take(nt, 4).astype('<i4')
        open(d + 'verts.bin', 'wb').write(struct.pack('<i', nv) + v.tobytes()); open(d + 'tris.bin', 'wb').write(struct.pack('<i', nt) + t.tobytes())
        for n in ('mats.bin', 'lights.bin', 'flames.bin', 'suns.txt'): k = struct.unpack('<i', b[p:p + 4])[0]; open(d + n, 'wb').write(b[p + 4:p + 4 + k]); p += 4 + k
        z = zipfile.ZipFile('scene/pictures.zip'); pics = sorted(z.namelist())
        with open(d + 'tex.bin', 'wb') as f:
            f.write(struct.pack('<i', len(pics)))
            for q in pics: im = Image.open(z.open(q)).convert('RGBA'); f.write(struct.pack('<2i', *im.size) + im.tobytes())
        open(d + 'ready', 'w').close()

def light():                                                  # once; kept in work/
    for s in ('day', 'night'):
        d = f'work/{s}'
        if os.path.exists(d + '/light.bin'): continue
        t = time.time(); say(f'light for the {s} scene ({JOBS} processes)...'); P = [subprocess.Popen([FILM, 'bake', d, str(RAYS), str(k), str(JOBS)], stderr=subprocess.DEVNULL) for k in range(JOBS)]
        if any([p.wait() for p in P]) or subprocess.run([FILM, 'join', d, str(JOBS)], stderr=subprocess.DEVNULL).returncode: sys.exit('The light step failed: delete work/ and try again.')
        say(f'   {time.time() - t:.0f} s')

FF = ['ffmpeg', '-y', '-v', 'error']; RAW = ['-f', 'rawvideo', '-pix_fmt', 'rgb24']; N = 12                       # N: frames in each little file
def pieces():                                                 # each shot in short runs of frames, named by what is in them
    r = []; code = open('film.c', 'rb').read()
    for s in SHOTS:
        ls = [line(**{**k, 'fade': 1, 'passes': PASSES}) for _, k in frames(s)]
        for i in range(0, len(ls), N): q = ls[i:i + N]; r.append((s, i, q, f"{PARTS}/{s['name']}-{i:04d}-{hashlib.md5(code + ''.join(q).encode()).hexdigest()[:8]}.mp4"))
    return r
def draw():
    todo = queue.Queue(); P = pieces(); left = [p for p in P if not os.path.exists(p[3])]; n = sum(len(p[2]) for p in left); done = [0]; bad = []; lock = threading.Lock(); t0 = time.time()
    for p in left: todo.put(p)
    if n: say(f'{n} frames to draw at {W}x{H}, {JOBS} at a time')
    def worker():
        proc = {}
        try:
            while not bad:
                try: s, i, ls, fn = todo.get_nowait()
                except queue.Empty: break
                c = s['scene']
                if c not in proc:
                    for q in proc.values(): q.stdin.close(); q.wait()
                    proc = {c: subprocess.Popen([FILM, 'render', 'work/' + c, str(W), str(H)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)}
                a = proc[c]; tmp = fn[:-4] + '.part.mp4'; e = subprocess.Popen(FF + RAW + ['-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-threads', '1', '-c:v', 'libx264', '-crf', '9', '-preset', 'veryfast', '-pix_fmt', 'yuv444p', '-vf', 'scale=out_color_matrix=bt709', '-colorspace', 'bt709', tmp], stdin=subprocess.PIPE)
                for l in ls:
                    a.stdin.write(l.encode()); a.stdin.flush(); b = a.stdout.read(W * H * 3)
                    if len(b) != W * H * 3: raise RuntimeError('the renderer stopped')
                    e.stdin.write(b)
                    with lock:
                        done[0] += 1; k = done[0]
                        if k % 24 == 0 or k == n: say(f'   {k}/{n} frames, about {(time.time() - t0) / k * (n - k) / 60:.0f} min left')
                e.stdin.close()
                if e.wait(): raise RuntimeError('ffmpeg failed')
                os.replace(tmp, fn)
        except Exception as x: bad.append(x)
        for q in proc.values(): q.kill()
    T = [threading.Thread(target=worker, daemon=True) for _ in range(JOBS)]; [t.start() for t in T]; [t.join() for t in T]
    if bad: sys.exit(f'Stopped: {bad[0]}. Run it again to carry on; if it keeps happening, try JOBS=4 ./run.sh {mode}')
    return P

CARDS = [('title', 1.0, 5.2), ('monsoon', 34.7, 37.6), ('diwali', 47.4, 50.0), ('end', 56.6, 60.0)]                 # words: which picture in cards/, from, to (seconds)
def finish(P):
    say('joining the shots'); sm = lambda x: (lambda c: c * c * (3 - 2 * c))(min(1.0, max(0.0, x))); C = []
    for n, a, b in CARDS:
        m = Image.open(f'cards/{n}.png').convert('L').resize((W, H), Image.LANCZOS); g = lambda r: np.asarray(m.filter(ImageFilter.GaussianBlur(H * r)), np.float32) / 255; C.append((a, b, (np.asarray(m, np.float32) / 255)[..., None], np.clip(g(.012) * .75 + g(.04) * 1.1, 0, .62)[..., None]))
    def stream(name):
        for s, i, ls, fn in P:
            if s['name'] != name: continue
            d = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', fn, *RAW, '-'], stdout=subprocess.PIPE)
            for _ in ls: yield np.frombuffer(d.stdout.read(W * H * 3), np.uint8).reshape(H, W, 3)
            d.stdout.close(); d.wait()
    end = {s['name']: round(s['t1'] * FPS) + (0 if s is SHOTS[-1] else round(X * FPS)) for s in SHOTS}; S = {}; T = SHOTS[-1]['t1']; tmp = 'work/out.part.mp4'
    e = subprocess.Popen(FF + RAW + ['-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-i', 'work/music.wav', '-map', '0:v', '-map', '1:a', '-vf', 'scale=out_color_matrix=bt709', '-c:v', 'libx264', '-preset', 'slow', '-crf', '20', '-maxrate', '14M', '-bufsize', '28M', '-pix_fmt', 'yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
    for f in range(round(T * FPS)):
        im = None; t = f / FPS
        for s in SHOTS:
            a = round(s['t0'] * FPS)
            if not a <= f < end[s['name']]: continue
            g = next(S.setdefault(s['name'], stream(s['name']))); im = g if im is None else im + (g.astype(np.float32) - im) * sm((f - a + 1) / (X * FPS + 1))
        for a, b, w, sh in C:
            if a < t < b: k = sm((t - a) / .9) * (sm((b - t) / .8) if b < T else 1); im = im * (1 - sh * k); im = im + (np.array([255, 250, 240], np.float32) - im) * w * k
        k = sm((t + .04) / 1.1) * sm((T - t) / 1.2); im = im * k if k < 1 else im; e.stdin.write((im if im.dtype == np.uint8 else np.clip(im + .5, 0, 255).astype(np.uint8)).tobytes())
    e.stdin.close()
    if e.wait(): sys.exit('ffmpeg failed while joining')
    os.replace(tmp, OUT); say(f'\nDone: {os.path.join(HERE, OUT)}  ({os.path.getsize(OUT) / 1e6:.0f} MB)')

t0 = time.time(); build(); unpack(); light()
if newer('work/music.wav', 'music.py'): say('music'); subprocess.run([sys.executable, 'music.py', 'work/music.wav'], check=True, stdout=subprocess.DEVNULL)
finish(draw()); say(f'{(time.time() - t0) / 60:.0f} min in all')
