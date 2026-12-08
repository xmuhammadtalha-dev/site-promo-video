# site-promo-video by Setframe Design (setframe.design) — © 2026 Setframe Design. All rights reserved. See LICENSE.
# Camera model shared by the plan and the renderer.
# A page point (u, v) in CSS px is placed on a plane, tilted back (rx), turned sideways (ry),
# viewed from D page px away, scaled so the plane centre has `zoom` output px per page px,
# then rolled (rz) in the image. Negative ry / rz = left edge closer, text rising to the right.
import math, json
import numpy as np

W, H, FPS, D = 2880, 1800, 60, 1500.0
CUT = 0.5
PRE, POST = 0.5, 0.25             # each shot is filmed from -0.5 s to len+0.25 s (the cuts and the loop need the overlap)
OVER = 0.6                        # moves overrun 15% into the cuts so nothing stops dead

TOP_PAD = 300      # px of margin above the page (filmed in the page's own background colour)
X_PAD = 0
DOC = (2340, 8443)  # filmed window width (viewport_w + 2*pad_x) and full document height incl. pads
# Every coordinate below is a DOCUMENT coordinate of the filmed window (margins included).
# a = camera at the shot's start, b = at its end. ry/rz alternate sign shot to shot.
# Optional per shot: front=k (a move that does most of its travel early).
SHOTS = [
  dict(name='hero', len=6.0,
       a=dict(rx=27, ry=-12, rz=-8, zoom=2.25, cx=1150, cy=760),
       b=dict(rx=30, ry=-10, rz=-8, zoom=2.45, cx=1190, cy=850)),
  dict(name='features', len=5.0,
       a=dict(rx=27, ry=13, rz=8, zoom=2.10, cx=1130, cy=2840),
       b=dict(rx=30, ry=11, rz=9, zoom=2.15, cx=1210, cy=3200)),
  # ... one dict per shot; lengths add up to the video length
]
STARTS = [sum(s['len'] for s in SHOTS[:i]) for i in range(len(SHOTS))]
TOTAL = sum(s['len'] for s in SHOTS)

def ease(tl, L):
    """Half-cosine over [-OVER, L + OVER], so the camera is still drifting through the cuts."""
    s = (tl + OVER) / (L + 2 * OVER)
    s = min(1.0, max(0.0, s))
    return 0.5 - 0.5 * math.cos(math.pi * s)

def cam_at(shot, tl):
    e = ease(tl, shot['len']); a, b = shot['a'], shot['b']
    if shot.get('front'): e = 1 - (1 - e) ** shot['front']     # a move that does most of its travel early
    return {k: a[k] + (b[k] - a[k]) * e for k in a}

def project(c, pts):
    pts = np.asarray(pts, float)
    X = pts[:, 0] - c['cx']; Y = pts[:, 1] - c['cy']
    a = math.radians(c['rx']); b = math.radians(-c['ry']); th = math.radians(c['rz'])
    Y1 = Y * math.cos(a); Z1 = -Y * math.sin(a)
    X2 = X * math.cos(b) - Z1 * math.sin(b); Z2 = X * math.sin(b) + Z1 * math.cos(b)
    f = c['zoom'] * D; Z = D + Z2
    x = f * X2 / Z; y = f * Y1 / Z
    xr = x * math.cos(th) - y * math.sin(th); yr = x * math.sin(th) + y * math.cos(th)
    return np.stack([W / 2 + xr, H / 2 + yr], 1)

def homography(src, dst):
    import cv2
    return cv2.getPerspectiveTransform(np.float32(src), np.float32(dst))

def page_to_out(c):
    """3x3 matrix taking page coordinates to output pixels for camera c."""
    P = [(c['cx'] - 400, c['cy'] - 300), (c['cx'] + 400, c['cy'] - 300), (c['cx'] + 400, c['cy'] + 300), (c['cx'] - 400, c['cy'] + 300)]
    return homography(P, project(c, P))

def out_corners_on_page(c, scale=1.0):
    """Where the four output corners land on the page (scale > 1 = the frame zoomed in by a transition)."""
    Hm = np.linalg.inv(page_to_out(c))
    cx, cy, hw, hh = W / 2, H / 2, W / 2 / scale, H / 2 / scale
    q = np.array([[cx - hw, cy - hh, 1], [cx + hw, cy - hh, 1], [cx + hw, cy + hh, 1], [cx - hw, cy + hh, 1]]).T
    p = Hm @ q
    return (p[:2] / p[2]).T

def film_times(L):
    n = int(round((L + PRE + POST) * FPS)) + 1
    return [i / FPS - PRE for i in range(n)]

if __name__ == '__main__':
    plan = []
    for s in SHOTS:
        pts = np.concatenate([out_corners_on_page(cam_at(s, t)) for t in film_times(s['len'])])
        x0, y0 = pts.min(0) - 12; x1, y1 = pts.max(0) + 12
        clip = dict(x=float(math.floor(x0)), y=float(math.floor(y0)), w=float(math.ceil(x1 - x0)), h=float(math.ceil(y1 - y0)))
        plan.append(dict(name=s['name'], len=s['len'], clip=clip))
        print(f"{s['name']:9s} clip x {clip['x']-X_PAD:.0f}..{clip['x']+clip['w']-X_PAD:.0f}  y {clip['y']-TOP_PAD:.0f}..{clip['y']+clip['h']-TOP_PAD:.0f} (page)  {clip['w']:.0f} x {clip['h']:.0f}")
    json.dump(dict(top_pad=TOP_PAD, x_pad=X_PAD, doc=DOC, shots=plan), open('plan.json', 'w'), indent=1)
