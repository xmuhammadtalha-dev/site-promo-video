// site-promo-video by Setframe Design (setframe.design) — © 2026 Setframe Design. All rights reserved. See LICENSE.
// node film.js <shot> [stills t1,t2,...]
// Pass 1: films one shot FLAT from a real page, frame by frame at 2x, into frames/<shot>/NNNN.jpg.
// The page clock (Date, timers, rAF) and every CSS/Web animation are frozen and stepped exactly 1/FPS per
// frame, so the page's own motion (tickers, loops, counters, typing, hover states) plays back perfectly even.
// Per-shot settings live in shots.json; the camera clip comes from plan.json (camera.py).
const { chromium } = require('playwright');
const fs = require('fs'), path = require('path');
const NAME = process.argv[2], STILLS = process.argv[3] === 'stills' ? (process.argv[4] || '').split(',').map(Number) : null;
const PLAN = JSON.parse(fs.readFileSync(path.join(__dirname, 'plan.json')));
const CFG = JSON.parse(fs.readFileSync(path.join(__dirname, 'shots.json')));
const SHOT = PLAN.shots.find((s) => s.name === NAME); if (!SHOT) throw new Error('no shot ' + NAME);
const S = { ...CFG.defaults, ...CFG.shots[NAME] };
const FPS = 60, PRE = 0.5, LEN = SHOT.len, POST = 0.25;
const OUT = path.join(__dirname, STILLS ? 'stills' : 'frames', NAME); fs.rmSync(OUT, { recursive: true, force: true }); fs.mkdirSync(OUT, { recursive: true });
const CURSOR = '<svg xmlns="http://www.w3.org/2000/svg" width="28" height="28" viewBox="0 0 24 24" style="overflow:visible;filter:drop-shadow(0 2px 3px rgba(0,0,0,.45))"><path fill="CFILL" stroke="CSTROKE" stroke-width="1.4" stroke-linejoin="round" paint-order="stroke" d="M7.407 2.486c-.917-.612-2.251.046-2.152 1.238l.029.347a86 86 0 0 0 2.79 15.693c.337 1.224 2.03 1.33 2.544.195l2.129-4.697c.203-.449.697-.737 1.234-.68l5.266.564c1.209.13 2.063-1.346 1.094-2.281A91 91 0 0 0 7.703 2.684z"/></svg>';

(async () => {
  const clip = SHOT.clip;
  const VW = S.viewport_w + 2 * S.pad_x;
  // CDP captures a clip that starts left of 0 or runs past the window wrongly (shrunk content, black fill): refuse it
  if (clip.x < 0 || clip.x + clip.w > VW) throw new Error(`clip x ${clip.x}..${clip.x + clip.w} is outside the window 0..${VW}: move cx, raise zoom, or widen the window/margins`);
  const VH = S.hold ? Math.ceil(PLAN.doc[1]) : Math.ceil(clip.h) + 4;
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: VW, height: VH }, deviceScaleFactor: 1 });
  const p = await ctx.newPage();
  const cdp = await ctx.newCDPSession(p);
  const errs = []; p.on('pageerror', (e) => errs.push(e.message));
  if (S.fonts_css) await p.route(/fonts\.googleapis\.com/, (r) => r.fulfill({ path: path.join(__dirname, S.fonts_css), contentType: 'text/css' }));
  for (const rx of S.block || []) await p.route(new RegExp(rx), (r) => r.abort());
  await p.addInitScript(([S]) => {
    // Web Animations created after the freeze start paused (we step them by hand)
    const make = Element.prototype.animate; Element.prototype.animate = function (...a) { const x = make.apply(this, a); if (window.__freeze) x.pause(); return x; };
    document.addEventListener('DOMContentLoaded', () => {
      const st = document.createElement('style');
      // the page gets a margin of its own background colour so a tilted camera can see past its edges
      st.textContent = `html,body{background:${S.bg}!important} body{margin:0!important;padding:${S.pad_top}px ${S.pad_x}px ${S.pad_bottom}px!important}
        html{scroll-behavior:auto!important} ::-webkit-scrollbar{display:none} ${S.css || ''}
        html.__hold body>*{display:none!important} #film-cursor{position:absolute;left:0;top:0;z-index:2147483647;pointer-events:none;transform-origin:0 0}`;
      document.head.appendChild(st);
      if (S.hold) document.documentElement.classList.add('__hold');
    });
  }, [S]);
  await p.mouse.move(2, VH - 2);
  await p.clock.install();
  await p.goto(S.url, { waitUntil: S.wait_until || 'load', timeout: 120000 });
  await p.evaluate(async (fams) => {
    for (const f of fams) await document.fonts.load(f).catch(() => {});
    await document.fonts.ready;
    document.querySelectorAll('img').forEach((i) => { i.loading = 'eager'; });
    await Promise.all([...document.images].map((i) => (i.complete ? i.decode().catch(() => {}) : new Promise((r) => { i.onload = i.onerror = r; }))));
  }, S.font_loads || []);
  if (!S.hold && S.prescroll) {
    // run down the whole page once in real time, so scroll-in effects have played and lazy images loaded
    const H = await p.evaluate(() => document.documentElement.scrollHeight);
    const LIM = S.prescroll_to != null ? Math.min(H, S.prescroll_to) : H;   // prescroll_to: stop above a section whose reveal should play on camera
    for (let y = 0; y < LIM; y += 450) { await p.evaluate((y) => scrollTo(0, y), y); await p.waitForTimeout(90); }
    await p.evaluate(async () => { await Promise.all([...document.images].map((i) => (i.complete ? i.decode().catch(() => {}) : new Promise((r) => { i.onload = i.onerror = r; })))); });
  }
  await p.waitForTimeout(S.settle_ms);           // load-in finishes in real time (the shot opens on a settled page)
  if (!S.hold) { await p.evaluate((y) => window.scrollTo(0, y), clip.y); await p.waitForTimeout(S.after_scroll_ms || 0); }
  await p.clock.pauseAt(new Date(Date.now() + 1000));
  await cdp.send('Animation.enable'); await cdp.send('Animation.setPlaybackRate', { playbackRate: 0 });
  await p.evaluate(() => {
    window.__freeze = true;
    window.__anims = (dt) => {
      for (const a of document.getAnimations()) {
        try {
          if (a.playState === 'running') a.pause();
          const end = a.effect && a.effect.getComputedTiming().endTime; const next = (a.currentTime || 0) + dt * (a.playbackRate || 1);
          if (isFinite(end) && next >= end) a.finish(); else a.currentTime = next;
        } catch {}
      }
    };
    document.documentElement.classList.remove('__hold');   // hold mode: the page appears now, at page time 0
  });
  if (!S.hold) { const sy = await p.evaluate(() => scrollY); if (Math.abs(sy - clip.y) > 1) throw new Error(`could not scroll to ${clip.y} (at ${sy})`); }
  const sy = S.hold ? 0 : clip.y;
  const step = 1000 / FPS; let acc = 0;
  const tick = async () => { acc += step; const ms = Math.floor(acc); acc -= ms; await p.clock.runFor(ms); await p.evaluate((dt) => window.__anims(dt), step); };
  for (let i = 0, n = Math.round(S.warm * FPS); i < n; i++) await tick();   // page seconds before frame -PRE

  // ------------------------------------------------ optional cursor choreography
  // S.cursor = { color: 'dark'|'light', path: [ {t, sel, i?, dx?, dy?, click?, arc?} ... ] }  (t in shot seconds)
  let hook = async () => {};
  if (S.cursor) {
    const fill = S.cursor.color === 'light' ? '#fff' : '#111', stroke = S.cursor.color === 'light' ? '#111' : '#fff';
    await p.evaluate((svg) => { const c = document.createElement('div'); c.id = 'film-cursor'; c.innerHTML = svg; c.style.opacity = 0; document.body.appendChild(c); }, CURSOR.replace('CFILL', fill).replace('CSTROKE', stroke));
    const where = async (k) => p.evaluate(([sel, i, dx, dy]) => { const e = document.querySelectorAll(sel)[i || 0]; if (!e) return null; const r = e.getBoundingClientRect(); return { x: r.left + scrollX + r.width / 2 + (dx || 0), y: r.top + scrollY + r.height / 2 + (dy || 0) }; }, [k.sel, k.i, k.dx, k.dy]);
    const keys = S.cursor.path; const io = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
    const done = new Set(); let last = null;
    hook = async (t) => {
      let j = keys.findIndex((k) => k.t > t); if (j === -1) j = keys.length;
      const A = keys[Math.max(0, j - 1)], B = keys[Math.min(j, keys.length - 1)];
      const pa = A.pos || (A.pos = await where(A)); const pb = (B === A) ? pa : await where(B);   // live target: follows moving UI
      const e = B === A || t <= A.t ? (t < A.t ? 0 : 1) : io(Math.min(1, (t - A.t) / Math.max(0.01, (B.t - (B.hold || 0)) - A.t)));
      const arc = (B.arc || 0) * Math.sin(Math.PI * e);
      const pos = { x: pa.x + (pb.x - pa.x) * e, y: pa.y + (pb.y - pa.y) * e - arc };
      const o = Math.max(0, Math.min(1, (t - keys[0].t) / 0.25));
      let press = 0;
      for (const k of keys) if (k.click && t > k.t - 0.07 && t < k.t + 0.17) press = Math.sin(Math.PI * (t - k.t + 0.07) / 0.24);
      if (!last || Math.abs(pos.x - last.x) > 0.01 || Math.abs(pos.y - last.y) > 0.01) await p.mouse.move(pos.x, pos.y - sy);   // real pointer: hovers react
      for (const k of keys) if (k.click && !done.has(k) && t >= k.t) { done.add(k); await p.mouse.down(); await p.mouse.up(); }
      last = pos; const kk = 1 - 0.13 * press;
      await p.evaluate(([x, y, o, k]) => { const c = document.getElementById('film-cursor'); c.style.transform = `translate(${x - 6.1 * k}px, ${y - 2.9 * k}px) scale(${k})`; c.style.opacity = o; }, [pos.x, pos.y, t < keys[0].t ? 0 : o, kk]);
    };
  }
  // ------------------------------------------------ optional per-frame page hook (scroll-driven sections etc.)
  // S.page_hook = "JS function body taking (t) — runs in the page every frame", e.g. window.scrollTo for scroll-linked effects
  const pageHook = S.page_hook ? async (t) => p.evaluate(new Function('t', S.page_hook), t) : async () => {};

  const n = Math.round((PRE + LEN + POST) * FPS) + 1;
  // S.scroll_by: the page scrolls this many px (linearly) over the filmed span while the camera stays fixed in the window,
  // so scroll-linked effects (parallax, scroll transforms, sticky stacks) play under the camera
  let off = 0;
  const scrollAt = async (i) => { if (!S.scroll_by) return; off = Math.round(S.scroll_by * i / (n - 1)); await p.evaluate((y) => window.scrollTo(0, y), clip.y + off); };
  const grab = async (q) => Buffer.from((await cdp.send('Page.captureScreenshot', { format: 'jpeg', quality: q, clip: { x: clip.x, y: clip.y + off, width: clip.w, height: clip.h, scale: 2 } })).data, 'base64');
  const want = STILLS ? new Set(STILLS.map((s) => Math.round((s + PRE) * FPS))) : null;
  for (let i = 0; i < n; i++) {
    const t = i / FPS - PRE;
    await scrollAt(i); await tick(); await pageHook(t); await hook(t);
    if (want && !want.has(i)) continue;
    fs.writeFileSync(path.join(OUT, want ? `${t.toFixed(2)}.jpg` : `${String(i).padStart(4, '0')}.jpg`), await grab(STILLS ? 85 : 95));
    if (!want && i % 60 === 0) console.log(NAME, 'frame', i);
  }
  console.log(NAME, 'done', n, 'frames', errs.length ? 'page errors: ' + errs.slice(0, 3).join(' | ') : '');
  await b.close();
})().catch((e) => { console.error(NAME, e); process.exit(1); });
