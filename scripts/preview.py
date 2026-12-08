# site-promo-video by Setframe Design (setframe.design) — © 2026 Setframe Design. All rights reserved. See LICENSE.
# python3 preview.py : quick framing check BEFORE filming whole shots.
# Takes the flat stills written by `node film.js <shot> stills t1,t2,...` (stills/<shot>/<t>.jpg), puts each one
# through the real camera of its shot at that time, and writes cprev/<shot>_<t>.jpg (960x600) plus cprev/sheet.jpg.
import os, glob, cv2, numpy as np
import render
os.makedirs('cprev', exist_ok=True)
outs = []
for si, s in enumerate(render.SHOTS):
    for f in sorted(glob.glob(f'stills/{s["name"]}/*.jpg')):
        t = float(os.path.basename(f)[:-4]); im = cv2.imread(f)
        render.frame = lambda name, tl, im=im: im          # serve the still instead of frames/<shot>/NNNN.jpg
        out = cv2.resize(render.shot_frame(si, t), (960, 600), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f'cprev/{s["name"]}_{t:05.2f}.jpg', out); outs.append(out)
if outs:
    if len(outs) % 2: outs.append(outs[0] * 0)
    cv2.imwrite('cprev/sheet.jpg', np.vstack([np.hstack(outs[i:i + 2]) for i in range(0, len(outs), 2)]))
    print(len(outs), 'previews -> cprev/')
