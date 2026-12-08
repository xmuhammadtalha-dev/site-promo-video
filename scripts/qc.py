# site-promo-video by Setframe Design (setframe.design) — © 2026 Setframe Design. All rights reserved. See LICENSE.
# python3 qc.py video.mp4 : the delivery checklist on the finished file
import sys, subprocess, json, os
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from camera import STARTS, FPS
v = sys.argv[1]
info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-count_frames', '-show_entries', 'stream=width,height,r_frame_rate,nb_read_frames,pix_fmt', '-show_entries', 'format=duration', '-of', 'json', v], capture_output=True, text=True).stdout)
st = info['streams'][0]
print(f"size {st['width']}x{st['height']}  fps {st['r_frame_rate']}  frames {st['nb_read_frames']}  duration {float(info['format']['duration']):.3f}s  {st['pix_fmt']}")
w, h = 192, 120
raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', v, '-vf', f'scale={w}:{h}:flags=area,format=gray', '-f', 'rawvideo', '-'], capture_output=True).stdout
F = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
n = len(F)
d = np.array([np.abs(F[i] - F[i - 1]).mean() for i in range(n)])   # d[0] = loop seam (last frame -> first)
cuts = [int(round(s * FPS)) for s in STARTS[1:]] + [n - 15]
near_cut = lambda i: any(min((i - c) % n, (c - i) % n) <= 16 for c in cuts)
bad = []
for i in range(n):
    if near_cut(i): continue
    nb = [d[(i + k) % n] for k in range(-6, 7) if k]
    if d[i] > 3 * np.median(nb) + 1.0: bad.append((i, round(d[i], 2), round(float(np.median(nb)), 2)))
flash = []
for i in range(n):
    a, b, c = F[i - 1], F[i], F[(i + 1) % n]
    if np.abs(a - c).mean() < 1.0 and np.abs(b - a).mean() > 4.0: flash.append(i)
print(f"frame-to-frame change: median {np.median(d):.2f}, max outside cuts {max(d[i] for i in range(n) if not near_cut(i)):.2f}, max inside cuts {max(d[i] for i in range(n) if near_cut(i)):.2f}")
print(f"loop seam (frame {n-1} -> 0): {d[0]:.2f}  (median ordinary change {np.median(d):.2f})")
print('jumps outside cuts:', bad or 'none'); print('single-frame flashes:', flash or 'none')
lum = F.mean((1, 2))
for c in cuts:
    idx = [(c + k) % n for k in range(-15, 16)]
    s = np.diff(lum[idx]); sg = np.sign(s[np.abs(s) > 0.15])
    flips = int((np.diff(sg) != 0).sum()) if len(sg) > 1 else 0
    print(f"cut at frame {c:4d}: brightness {lum[idx[0]]:.1f} -> {lum[idx[-1]]:.1f}, direction changes {flips}")
