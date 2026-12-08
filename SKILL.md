---
name: site-promo-video
description: "Make a 3D tilted-camera promo video (2880×1800, 60 fps, seamless loop) of a website, landing page, Framer site or design artboard, filmed frame by frame from the real page with its own animations. By Setframe Design."
license: "Proprietary. © 2026 Setframe Design. All rights reserved. See LICENSE."
metadata:
  author: "Setframe Design (setframe.design)"
  version: "1.1.0"
---

# Site Promo Video — by Setframe Design

> **site-promo-video** is created and owned by **Setframe Design** (https://setframe.design).
> © 2026 Setframe Design. All rights reserved. You may use this skill to make videos, including for paying clients.
> You may not resell, re-license or republish the skill, its scripts or its instructions (as they are or modified)
> without written permission from Setframe Design. Keep this notice in every copy. Full terms: `LICENSE`.

The look: the real page, filmed sharp at 2×, laid on a tilted plane (tilt back, side turn, roll) that drifts slowly;
depth of field blurs the top and bottom of the frame; 0.5 s blur-zoom cuts between shots; the last 0.5 s blends
back into the first frame so the file loops. The page's OWN motion plays (tickers, loops, counters, typing, hovers,
card sequences, parallax): nothing is faked. Default output: 2880×1800, 60 fps, H.264 CRF 15, yuv420p, no audio, 20–25 s.

Two passes, scripts in `scripts/` (copy them into a fresh work folder for each video):
1. **film.js** (Playwright + Chrome DevTools Protocol) films each shot flat. The page clock and every CSS/Web
   animation are frozen and stepped exactly 1/60 s per frame, so motion is perfectly even. Writes
   `frames/<shot>/NNNN.jpg` at 2×.
2. **render.py** (OpenCV) adds the camera: a perspective homography per frame, depth of field, blur-zoom cuts and the
   loop, then encodes with ffmpeg.
   - **camera.py** holds the shot plan and works out each shot's filming clip, written to `plan.json`.
   - **preview.py** shows the camera framing on a few stills before you film whole shots.
   - **qc.py** checks the finished file.
   - **serve.js** is a tiny static server for design-tool HTML exports.

Requirements: Node 18+ with `playwright` (Chromium), Python 3 with `numpy` and `opencv-python`, and `ffmpeg`.

## House rules (keep them)
- **No appear effects on screen.** Every shot opens on a settled page. Entrance and scroll-in reveals have finished
  before frame 0 (use `warm` / `settle_ms`). Continuous motion (tickers, loops, sequences, counters) keeps playing.
  A draw-on motion that IS the feature (a chart drawing itself, a prompt typing) may play on camera.
- **Show the motion.** Pick shots where things move, and give them the time:
  - interactive hero moments: 6–7 s;
  - feature grids: 5–6 s;
  - simple sections (pricing, CTA + footer, video/showcase): 2–4 s.

  Confirm the per-section seconds with the client when they care.
- Where a section loads in slowly (long build sequences), start its shot 2–4 s into its own timeline (`warm`).
- **Never change the site's design or copy.** Margins added for the camera use the page's own background colour.
  Say so in the delivery note, and mention anything filmed differently from the live page (footer pre-revealed,
  badge or custom cursor hidden, a 100vh section pinned to a fixed height).
- **Same visual style every time:**
  - alternate the sign of ry/rz from shot to shot;
  - rx 25–33°, |ry| 8–16°, |rz| 6–10°;
  - zoom ≈1.7–2.9 output px per CSS px (2.0 is the sharpest with a 2× source);
  - camera moves ease (half-cosine) and overrun into the cuts;
  - keep headings out of the top and bottom 20% of the frame, where depth of field blurs them.
- **End on CTA + footer** (one frame showing both reads best); the loop blends it back into the hero.
- Be honest about limits up front: a host the environment can't reach, stills-only sources (softer, no motion), an
  interaction that doesn't film cleanly.

## Workflow
1. **Get the real page running.** Options, best first:
   - **Live URL.** Check it with `curl -s -o /dev/null -w "%{http_code}"`. If your environment has a network allowlist
     and the site is blocked, ask the user to allow the domains: the site, `framerusercontent.com`, `framer.com`,
     `fonts.gstatic.com` and any video CDN. Don't tunnel around an allowlist.
   - **Local project** (Next.js etc.): build, run `next start`, and film localhost.
   - **Design-tool HTML exports** (`*.dc.html` + `support.js` + `vendor/`): serve the folder with `serve.js`.
     - Exports often miss runtime images referenced as `/_blob/<id>`. Fetch those assets from the source design and
       serve them at `/_blob/<id>` (serve.js sniffs the content type).
     - If Google Fonts is unreachable, run `npm i @fontsource/<family>`, write a local @font-face CSS, and route
       googleapis to it (`fonts_css`).
   - **A pasted HTML snapshot** (inline computed styles, no keyframes or JS) has NO animation, so find the original source.
   - **Framer project via the Framer MCP:**
     - `list_projects` → `open_project`, then read `api.publishing.status()` for the published URL;
     - walk the page tree for `tickerEffect`, `loopEffect`, `appearEffect`, `textEffect`, `styleTransformEffect` and
       code components to find which sections move, and check the other pages too;
     - MCP screenshots are 1× stills, so use them only as a last resort.
2. **Scout** (in real time, at the desktop width):
   - take a full-page screenshot and get the section rects, preferably by `data-framer-name` on Framer sites;
   - run a stepped-clock probe (frames at 0, 0.3, 0.6, 1, 1.6 s, compared) to see what moves and when entrances finish;
   - probe interactions (click, hover) the same way.

   Instant content swaps read as glitches, so skip them unless they're the point (e.g. a prompt box that types).
3. **Plan.**
   - Write the shot list with seconds (they add up to the target length), alternating light and dark sections,
     ending on CTA + footer.
   - Measure anchor rects in the FILMED window (margins included) and write the `SHOTS` in `camera.py`.
   - Run `python3 camera.py`. Every clip must stay inside the document: x ≥ 0, x+w ≤ window width, y ≥ 0.
   - If a clip doesn't fit: use wider margins (`pad_x`/`pad_top`, in the page's background colour), move cx/cy,
     raise zoom, flip the ry sign (the far side covers more page), or film a wider window (see gotchas).
4. **shots.json**: per-shot url, viewport, margins, background colour, warm, cursor path and CSS tweaks (see below and
   `scripts/shots.example.json`).
5. **Stills first.**
   - Run `node film.js <shot> stills -0.5,0,2,4`, then `python3 preview.py`, and look at `cprev/sheet.jpg`.
   - Then film all shots with `node film.js <shot>` (2 at a time on a 2-core machine).
   - Run `python3 render.py stills 0.5,3,...` and make a contact sheet. Look at every shot's start, middle and end,
     and at every cut.
   - Fix the framing and refilm only the shots that changed.
6. **Render.**
   - Run `OUT=name.mp4 python3 render.py full`. It takes about 6 min per 20 s on 2 cores.
   - To halve the wait, render two ranges in parallel and join them losslessly:
     - `OUT=a.mp4 python3 render.py full 0:720 & OUT=b.mp4 python3 render.py full 720:1440`
     - then `ffmpeg -f concat -safe 0 -i list.txt -c copy name.mp4`.
   - Then run `python3 qc.py name.mp4`. Check for:
     - the exact duration and frame count;
     - no jumps or flashes outside the cuts;
     - a loop seam about the size of an ordinary frame change;
     - cut brightness that changes in one direction only.
   - A flagged jump that is the design's own fast fade is fine, but check the frames before calling it a glitch.
     Pull 6–8 frames from the final file and look at them before delivering.
7. **Deliver.** Send the file, and say per shot what's shown, the timings, the QC result and any honest notes.

## Filming modes (shots.json)
- **Live site / app (`hold: false`).** The window is as tall as the clip.
  - `prescroll: true` runs down the page so scroll-in effects play and lazy images load. Then the script scrolls to
    the clip, pauses, and steps `warm` seconds.
  - `prescroll_to: <y>` stops the prescroll above a section, so its draw-on motion plays on camera instead.
  - Reveals often trigger only when an element reaches about 60% of the viewport (rootMargin -40%), so elements in the
    lower part of a short window stay hidden. Fix this with prescroll. For footers that reveal only at the page bottom,
    scroll to the very bottom in real time, then back to the clip, and wait about 2.5 s before pausing.
  - Hide sticky headers, cookie bars, chat widgets, "Made in Framer" badges and custom-cursor dots with `css`.
    Abort analytics with `block`.
- **Scroll-linked sections** (parallax, scroll transforms, sticky stacks):
  - `scroll_by: <px>` scrolls the page linearly over the shot while the camera stays fixed in the window, so the
    effect plays under the camera;
  - for custom curves, use `page_hook` (JS body taking `t`, run every frame).
- **Design artboard (`hold: true`).** The window is the whole document.
  - `html.__hold body>*{display:none}` hides the page until fonts and images are ready. It is then shown with the
    clock paused, so IntersectionObserver-started sequences begin at page time 0 under full control.
  - `warm` sets how far into the sequence the shot starts (e.g. 2.0 s, or 3.5 s for slow build-ins).
  - Call `document.fonts.load()` explicitly for every weight in `font_loads`, because hidden text doesn't load fonts.
- **Framer sites.** The Framer runtime uses rAF/performance.now (faked by `clock.install`) and WAAPI (stepped).
  - Fixed navs sit at the viewport top. Hide them for non-hero shots. In the hero with a top margin, make the nav
    `position:absolute; top:0` inside its relative parent.
  - Use deviceScaleFactor 1 with capture `scale: 2` for crisp 2× frames.
- **Cursor.** `cursor.path` takes keyframes `{t, sel, i, dx, dy, click, arc}`.
  - The cursor eases between targets. It reads live element rects, so it follows panels that animate open.
  - The REAL mouse moves with it, so hovers and tilts react.
  - Clicks fire real events, so typing driven by the page's own timers plays in stepped time.
  - Use a light cursor on dark UI and a dark one on light UI.

## Gotchas learned
- **Window width changes responsive layouts.** Film at the design width (1440) or the live site's desktop width (1920),
  and add margins for the camera instead of widening content. Re-measure rects in the filmed window.
  - Exception: when a full-bleed site renders identically but centred at a wider width, film the wider window
    (e.g. 2320 for a 1920 design, so page x + 200). The sections' own full-bleed backgrounds become the side margins,
    so you don't need coloured padding.
- **Window height changes layouts too.** 100vh/92vh sections grow with a tall filming window. Pin them in `css` to
  their height at a normal 900 px-tall screen (e.g. `.hero{height:900px!important;min-height:0!important}`) and
  verify against a 1920×900 screenshot.
  - `captureBeyondViewport` is not a fix: fixed overlays (grain canvases, navs) stay viewport-bound and leave seams.
- **The capture clip must lie inside the window (0..VW).** `Page.captureScreenshot` with a negative x or an
  overflowing width returns shrunk content padded with black. film.js refuses such clips.
- **`Page.captureScreenshot` clip coordinates** are document CSS px. With DSF 1, use `scale: 2` for a 2× frame
  (DSF 2 + scale 1 gave 1×).
- **Framer picks images by DPR** via srcset. They are still crisp at scale 2 in practice, but check a 1:1 crop.
- **Component variant switches** (e.g. a Monthly/Yearly toggle) can half-finish under the stepped clock: labels change
  but the pill never moves. Probe them and drop the interaction if it doesn't complete cleanly.
- **A left-aligned heading near the page edge** can't be framed with ry<0. Flip to ry>0 or add a left margin.
- **Video assets on an unreachable CDN** film as blank cards. Skip the section or get the host allowed.
- **Per-section lengths:** camera, render and qc all read `len` per shot, and the cuts sit at the cumulative starts.
- **Old frames:** refilm a shot whenever its camera a/b changes, because the clip changes.

## Credits
Method, scripts and visual style: **Setframe Design** — https://setframe.design.
If you publish a video made with this skill, a credit ("Promo video style by Setframe Design") is appreciated but not
required. "Setframe" and "Setframe Design" are names of Setframe Design and may not be used to brand derivative tools.
