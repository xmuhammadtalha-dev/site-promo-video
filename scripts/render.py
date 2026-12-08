# site-promo-video by Setframe Design (setframe.design) — © 2026 Setframe Design. All rights reserved. See LICENSE.
# Pass 2: the 3D camera. python3 render.py stills 0.5,2,...   |   OUT=name.mp4 python3 render.py full
import sys, os, json, math, subprocess
import numpy as np, cv2
from camera import SHOTS, W, H, FPS, CUT, PRE, STARTS, TOTAL, cam_at, page_to_out

HERE = os.path.dirname(os.path.abspath(__file__))
PLAN = {s['name']: s for s in json.load(open(os.path.join(HERE, 'plan.json')))['shots']}
SRC_SCALE = 2.0
N = int(round(TOTAL * FPS))

def smooth(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1); return k * k * (3 - 2 * k)

# depth of field: sharp across the middle 30% of the height, light blur 30-78% out, strong blur beyond 62%
r = np.abs(np.arange(H) - H / 2) / (H / 2)
W1 = smooth(0.30, 0.78, r).astype(np.float32)[:, None, None]
W2 = smooth(0.62, 1.00, r).astype(np.float32)[:, None, None]

def blur(img, sigma):
    if sigma < 0.3: return img
    k = 4 if sigma > 6 else 2
    small = cv2.resize(img, (W // k, H // k), interpolation=cv2.INTER_AREA)
    small = cv2.GaussianBlur(small, (0, 0), sigma / k)
    return cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR)

_cache = {}
def frame(name, tl):
    i = int(round((tl + PRE) * FPS))
    key = (name, i)
    if key not in _cache:
        if len(_cache) > 6: _cache.clear()
        p = os.path.join(HERE, 'frames', name, f'{i:04d}.jpg')
        im = cv2.imread(p, cv2.IMREAD_COLOR)
        if im is None: raise SystemExit(f'missing {p}')
        _cache[key] = im
    return _cache[key]

def shot_frame(si, tl, zoom=1.0, extra_blur=0.0):
    s = SHOTS[si]; clip = PLAN[s['name']]['clip']
    src = frame(s['name'], tl)
    c = cam_at(s, tl)
    S = np.array([[1 / SRC_SCALE, 0, clip['x']], [0, 1 / SRC_SCALE, clip['y']], [0, 0, 1]])
    Z = np.array([[zoom, 0, W / 2 * (1 - zoom)], [0, zoom, H / 2 * (1 - zoom)], [0, 0, 1]])
    M = Z @ page_to_out(c) @ S
    # coverage: every output corner must come from inside the filmed frame
    inv = np.linalg.inv(M); hs, ws = src.shape[:2]
    for (x, y) in [(0, 0), (W, 0), (W, H), (0, H)]:
        q = inv @ [x, y, 1]; u, v = q[:2] / q[2]
        if not (-0.5 <= u <= ws + 0.5 and -0.5 <= v <= hs + 0.5):
            raise SystemExit(f'coverage: {s["name"]} t={tl:.3f} corner {(x, y)} -> src {(u, v)} outside {ws}x{hs}')
    out = cv2.warpPerspective(src, M, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT, borderValue=(255, 0, 255))
    b1, b2 = blur(out, 2.5), blur(out, 6.0)
    f = out.astype(np.float32)
    f += (b1.astype(np.float32) - f) * W1
    f += (b2.astype(np.float32) - f) * W2
    out = np.clip(f, 0, 255).astype(np.uint8)
    if extra_blur > 0.3: out = blur(out, extra_blur)
    return out

def render_at(n):
    t = n / FPS
    k = max(i for i in range(len(SHOTS)) if STARTS[i] <= t + 1e-9); tl = t - STARTS[k]; L = SHOTS[k]['len']
    half = CUT / 2
    last = len(SHOTS) - 1
    if k == last and tl > L - CUT:   # the loop: the last 0.5 s blends the closing shot into the hero's opening frames
        q = (tl - (L - CUT)) / (CUT - 1 / FPS)
        return blend(k, tl, 0, tl - L, q)
    if tl < half and k > 0:             # cut into shot k (the video opens clean on the hero)
        q = (tl + half) / CUT
        return blend(k - 1, tl + SHOTS[k - 1]['len'], k, tl, q)
    if tl > L - half and k < last:   # cut out of shot k
        q = (tl - (L - half)) / CUT
        return blend(k, tl, k + 1, tl - L, q)
    return shot_frame(k, tl)

def blend(a, ta, b, tb, q):
    e = float(smooth(0, 1, q))
    A = shot_frame(a, ta, zoom=1 + 0.07 * q, extra_blur=12.5 * q)
    B = shot_frame(b, tb, zoom=1 + 0.07 * (1 - q), extra_blur=12.5 * (1 - q))
    return cv2.addWeighted(A, 1 - e, B, e, 0)

if __name__ == '__main__':
    mode = sys.argv[1]
    if mode == 'stills':
        os.makedirs(os.path.join(HERE, 'cstills'), exist_ok=True)
        for ts in sys.argv[2].split(','):
            n = int(round(float(ts) * FPS)) % N
            im = render_at(n)
            cv2.imwrite(os.path.join(HERE, 'cstills', f'{float(ts):05.2f}.jpg'), cv2.resize(im, (W // 2, H // 2), interpolation=cv2.INTER_AREA), [cv2.IMWRITE_JPEG_QUALITY, 88])
            print('still', ts, flush=True)
    else:
        out = os.path.join(HERE, os.environ.get('OUT', 'promo.mp4')); tmp = out.replace('.mp4', '.tmp.mp4')
        ff = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
                               '-c:v', 'libx264', '-crf', '15', '-preset', 'veryfast', '-profile:v', 'high', '-pix_fmt', 'yuv420p', '-r', str(FPS), '-movflags', '+faststart', tmp], stdin=subprocess.PIPE)
        a, b = (int(x) for x in (sys.argv[2].split(':') if len(sys.argv) > 2 else (0, N)))
        for n in range(a, b):
            ff.stdin.write(render_at(n).tobytes())
            if n % 60 == 0: print('frame', n, flush=True)
        ff.stdin.close(); ff.wait()
        if ff.returncode == 0: os.replace(tmp, out); print('wrote', out)
