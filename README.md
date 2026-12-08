# Site Promo Video — by Setframe Design

A Claude skill that turns a real website, landing page, Framer site or design artboard into a cinematic
**3D tilted-camera promo video**: 2880×1800, 60 fps, seamless loop, 20–25 s.

The page is filmed frame by frame from the live site with its **own animations** (tickers, counters, parallax,
typing, hovers). The camera, depth of field, blur-zoom cuts and loop are added in a second pass. Nothing is faked
and the design is never changed.

> © 2026 [Setframe Design](https://setframe.design). All rights reserved. Free to use for making videos, including
> client work. Not to be resold or republished. See [LICENSE](LICENSE).

## Examples

See [examples/](examples/) for videos made with this skill.

## What's inside

| File | What it does |
| --- | --- |
| `SKILL.md` | The method, house rules, workflow and every gotcha (this is what Claude reads) |
| `scripts/camera.py` | Shot plan + camera model; writes `plan.json` with each shot's filming clip |
| `scripts/film.js` | Pass 1: films each shot flat at 2× with the page clock stepped 1/60 s per frame |
| `scripts/render.py` | Pass 2: 3D camera, depth of field, cuts, loop, H.264 encode |
| `scripts/preview.py` | Camera framing preview from a few stills, before filming whole shots |
| `scripts/qc.py` | Delivery checks: duration, jumps, flashes, loop seam, cuts |
| `scripts/serve.js` | Static server for design-tool HTML exports |
| `scripts/shots.example.json` | Example per-shot filming settings |

## Install

**Claude (claude.ai / desktop):** download this repository as a ZIP, then add it as a skill in Settings → Capabilities → Skills.

**Claude Code:** clone into your skills folder:

```bash
git clone https://github.com/xmuhammadtalha-dev/site-promo-video ~/.claude/skills/site-promo-video
```

Then ask Claude for "a promo video of <url> in the site promo video style".

Requirements to run the scripts: Node 18+ with Playwright (Chromium), Python 3 with `numpy` and `opencv-python`,
and `ffmpeg`.

## Quick start (by hand)

```bash
mkdir mysite && cp scripts/* mysite/ && cd mysite
cp shots.example.json shots.json        # set url, viewport, margins, per-shot settings
# edit SHOTS in camera.py, then:
python3 camera.py                       # check every clip stays inside the page
node film.js hero stills 0,2,4 && python3 preview.py   # look at cprev/sheet.jpg
node film.js hero                       # film every shot
OUT=promo.mp4 python3 render.py full
python3 qc.py promo.mp4
```

---

Made by **[Setframe Design](https://setframe.design)**: Framer websites, landing pages and launch videos.
