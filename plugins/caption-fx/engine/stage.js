/* caption-fx stage: deterministic, frame-by-frame caption graphics.
   init(cfg) builds the DOM once; draw(t, layer) poses everything for time t and returns
   true when something is visible. layer is "front" (over the speaker) or "back" (behind the speaker). */
'use strict';
const W = 1080, H = 1920;
const S = document.getElementById('stage');
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
const lerp = (a, b, t) => a + (b - a) * t;
const outCubic = t => 1 - Math.pow(1 - clamp(t), 3);
const outQuint = t => 1 - Math.pow(1 - clamp(t), 5);
const outExpo = t => (t = clamp(t)) >= 1 ? 1 : 1 - Math.pow(2, -10 * t);
const inCubic = t => Math.pow(clamp(t), 3);
const inOut = t => (t = clamp(t)) < .5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2;
const spring = (dt, w = 14, d = 9) => dt <= 0 ? 0 : 1 - Math.exp(-d * dt) * Math.cos(w * dt); // seconds in, overshoots then settles
const el = (tag, cls, parent, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; (parent || S).appendChild(e); return e; };
const rgba = (hex, a) => { const n = parseInt(hex.slice(1), 16); return `rgba(${n >> 16 & 255},${n >> 8 & 255},${n & 255},${a})`; };
const LEAD = 0.05;          // words land a hair before they are heard, which reads as "in sync"
const SAFE_W = 940;         // keep clear of the Reels / TikTok side buttons

let C, words, style, face, zoom, fps;

const THEMES = {
  kinetic: {
    editorial: { base: ['Inter Tight', 800, 104, 'none', '-0.02em'], emph: ['Instrument Serif', 400, 196, 'none', '-0.01em', 'italic'], c1: '#FFE9B0', c2: '#FFB13B', text: '#FFFFFF' },
    bold:      { base: ['Anton', 400, 128, 'uppercase', '0.01em'], emph: ['Anton', 400, 196, 'uppercase', '0.005em'], c1: '#FFF27A', c2: '#FFC400', text: '#FFFFFF' },
    clean:     { base: ['Bricolage', 800, 104, 'none', '-0.025em'], emph: ['Bricolage', 800, 150, 'none', '-0.03em'], c1: '#B6FFE4', c2: '#3DFFB0', text: '#FFFFFF' },
    sunset:    { base: ['Inter Tight', 900, 100, 'uppercase', '-0.01em'], emph: ['Instrument Serif', 400, 180, 'none', '-0.01em', 'italic'], c1: '#FFC2A8', c2: '#FF5E3A', text: '#FFFFFF' },
  },
  glow: { ice: '#5CCBFF', ember: '#FFAA3B', violet: '#A979FF', lime: '#B9FF3B', rose: '#FF5FA2', gold: '#FFD25C' },
  orbit: { chrome: ['#FFFFFF', '#9AD8FF'], gold: ['#FFF3CF', '#FFB21E'], neon: ['#E9FFF7', '#2CFFB5'], fire: ['#FFE6D6', '#FF4D2E'], violet: ['#F1E9FF', '#9A6BFF'] },
  ribbon: {
    lime:   { a: ['#D9FF3D', '#0B0B0B'], b: ['#0B0B0B', '#D9FF3D'] },
    violet: { a: ['#7A5CFF', '#FFFFFF'], b: ['#FFFFFF', '#2B1A73'] },
    sunset: { a: ['#FF5A36', '#FFFFFF'], b: ['#FFE6C7', '#1B1B1B'] },
    mono:   { a: ['#FFFFFF', '#111111'], b: ['#111111', '#FFFFFF'] },
    candy:  { a: ['#FF4FA3', '#FFFFFF'], b: ['#FFF04A', '#141414'] },
  },
};

function font(e, f, scale = 1) {
  e.style.fontFamily = `"${f[0]}", "Inter Tight", "Inter", sans-serif`;
  e.style.fontWeight = f[1]; e.style.fontSize = (f[2] * scale) + 'px';
  e.style.textTransform = f[3]; e.style.letterSpacing = f[4]; e.style.fontStyle = f[5] || 'normal';
}
function pageAt(t) { // index of the page on screen (including its exit)
  for (let i = C.pages.length - 1; i >= 0; i--) if (t >= C.pages[i].s - LEAD - 0.03) return t < C.pages[i].e + 0.3 ? i : -1;
  return -1;
}
function faceAt(t) { // face box after the punch-in zoom, in stage pixels
  const f = Math.min(face.length - 1, Math.max(0, Math.round(t * fps)));
  const [cx, cy, fw, fh] = face[f] || [W / 2, H * 0.36, 300, 360];
  const z = zoom[f] || 1, ox = W / 2, oy = H * 0.42;
  return [ox + (cx - ox) * z, oy + (cy - oy) * z, fw * z, fh * z];
}
function fitPage(p) { // shrink a page that is wider than the safe area
  p.style.transform = 'none';
  const r = p.getBoundingClientRect();
  return r.width > SAFE_W ? SAFE_W / r.width : 1;
}

/* =========================== KINETIC ("Pulse") =========================== */
const kinetic = {
  setup() {
    const th = THEMES.kinetic[C.theme] || THEMES.kinetic.editorial; this.th = th;
    this.scrim = el('div', 'abs', S);
    Object.assign(this.scrim.style, { left: '-10%', width: '120%', top: (H * 0.64 - 420) + 'px', height: '840px',
      background: 'radial-gradient(ellipse 48% 42% at 50% 50%, rgba(0,0,0,.42), rgba(0,0,0,0) 70%)' });
    this.pages = C.pages.map(pg => {
      const box = el('div', 'abs', S);
      Object.assign(box.style, { left: '0', width: W + 'px', top: (H * 0.64) + 'px', textAlign: 'center', transformOrigin: '50% 0' });
      const inner = el('div', '', box); inner.style.transform = 'translateY(-50%)';
      const e = pg.emph[0];
      const lines = e == null ? [pg.words] : [pg.words.filter(i => i < e), [e], pg.words.filter(i => i > e)];
      const ws = [];
      lines.forEach(L => {
        if (!L.length) return;
        const line = el('div', '', inner);
        Object.assign(line.style, { lineHeight: '1.02', whiteSpace: 'normal', textWrap: 'balance', maxWidth: SAFE_W + 'px', margin: '0 auto' });
        L.forEach(i => {
          const isE = i === e;
          const s = el('span', '', line, words[i].w.replace(/[.,;:]$/, ''));
          Object.assign(s.style, { display: 'inline-block', margin: '0 .13em', willChange: 'transform' });
          font(s, isE ? th.emph : th.base);
          if (isE) {
            Object.assign(s.style, { backgroundImage: `linear-gradient(100deg, ${th.c2} 0%, ${th.c1} 38%, #FFFFFF 50%, ${th.c1} 62%, ${th.c2} 100%)`,
              backgroundSize: '320% 100%', WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent',
              padding: '0 .08em', lineHeight: '1.0', margin: '-.02em .1em .04em' });
          } else {
            s.style.color = th.text;
            s.style.textShadow = '0 3px 10px rgba(0,0,0,.30), 0 10px 34px rgba(0,0,0,.30)';
          }
          ws.push({ el: s, i, isE });
        });
      });
      return { box, ws, pg, fit: 1 };
    });
    this.pages.forEach(p => { p.fit = fitPage(p.box); p.box.style.display = 'none'; });
  },
  draw(t, layer) {
    this.pages.forEach(p => p.box.style.display = 'none');
    if (layer !== 'front') { this.scrim.style.opacity = 0; return false; }
    const k = pageAt(t); let pres = 0;
    if (k >= 0) {
      const p = this.pages[k], pg = p.pg; p.box.style.display = 'block';
      const exitQ = clamp((t - (pg.e - 0.2)) / 0.14);
      p.box.style.transform = `scale(${p.fit})`;
      p.ws.forEach(({ el: s, i, isE }) => {
        const dt = t - (words[i].s - LEAD);
        if (dt <= 0) { s.style.opacity = 0; return; }
        const sp = spring(dt, isE ? 13 : 16, isE ? 8 : 11);
        let y = 46 * (1 - outCubic(dt / 0.3)), sc = isE ? 1 + 0.75 * (1 - sp) : 1 + 0.28 * (1 - sp);
        let blur = (isE ? 16 : 11) * (1 - outCubic(dt / 0.22)), op = clamp(dt / 0.1), rot = isE ? -7 * (1 - sp) : 0;
        const active = t >= words[i].s && t < words[i].e + 0.05;
        if (!isE && active) sc *= 1.035;
        y -= 60 * inCubic(exitQ); op *= 1 - exitQ; blur += 12 * exitQ;
        s.style.opacity = op;
        s.style.transform = `translateY(${y}px) scale(${sc}) rotate(${rot}deg)`;
        if (isE) {
          s.style.backgroundPosition = `${lerp(100, 0, outCubic((dt - 0.12) / 0.7))}% 0`;
          s.style.filter = `blur(${blur}px) drop-shadow(0 0 22px ${rgba(this.th.c2, 0.55 * op)}) drop-shadow(0 8px 26px rgba(0,0,0,.45))`;
        } else s.style.filter = blur > 0.05 ? `blur(${blur}px)` : 'none';
      });
      pres = clamp((t - pg.s + 0.2) / 0.25) * (1 - exitQ);
    }
    this.scrim.style.opacity = pres;
    return k >= 0;
  },
};

/* ============================= GLOW ("Halo") ============================= */
function glowFactory(opts) {
  return {
    setup() {
      this.c = THEMES.glow[C.theme] || THEMES.orbit[C.theme]?.[1] || THEMES.glow.ice;
      const size = opts.size, y = opts.y;
      this.pages = C.pages.map(pg => {
        const box = el('div', 'abs', S);
        Object.assign(box.style, { left: (W - SAFE_W) / 2 + 'px', width: SAFE_W + 'px', top: y + 'px', textAlign: 'center', transformOrigin: '50% 50%' });
        const inner = el('div', '', box);
        Object.assign(inner.style, { transform: 'translateY(-50%)', lineHeight: '1.16' });
        const ws = pg.words.map(i => {
          const isE = pg.emph.includes(i) && opts.emph;
          const wrap = el('span', '', inner);
          Object.assign(wrap.style, { display: 'inline-block', position: 'relative', margin: isE ? '0 .5em' : '0 .2em', verticalAlign: 'middle', fontSize: (isE ? size * 1.12 : size) + 'px' });
          let cap = null;
          if (isE) {
            cap = el('i', '', wrap);
            Object.assign(cap.style, { position: 'absolute', left: '-.32em', right: '-.32em', top: '.06em', bottom: '.02em', borderRadius: '999px',
              border: `3px solid ${this.c}`, background: rgba(this.c, 0.16),
              boxShadow: `0 0 26px ${rgba(this.c, .75)}, 0 0 70px ${rgba(this.c, .35)}, inset 0 0 22px ${rgba(this.c, .45)}` });
          }
          const s = el('span', '', wrap, words[i].w.replace(/[.,;:]$/, ''));
          Object.assign(s.style, { position: 'relative', display: 'inline-block', fontFamily: '"Inter Tight", sans-serif', fontWeight: isE ? 900 : 800,
            fontSize: '1em', letterSpacing: '-0.02em', textTransform: isE ? 'uppercase' : 'none' });
          return { wrap, s, cap, i, isE };
        });
        const flare = el('div', 'abs', box);
        Object.assign(flare.style, { width: '1100px', height: '120px', left: '50%', top: '0', marginLeft: '-550px', marginTop: '-60px', pointerEvents: 'none',
          background: `radial-gradient(ellipse 50% 3.5% at 50% 50%, rgba(255,255,255,.95), ${rgba(this.c, .55)} 40%, rgba(0,0,0,0) 100%),
                       radial-gradient(ellipse 9% 40% at 50% 50%, rgba(255,255,255,.55), ${rgba(this.c, .25)} 45%, rgba(0,0,0,0) 100%)`,
          mixBlendMode: 'screen', opacity: 0 });
        return { box, inner, ws, pg, flare, fit: 1 };
      });
      this.pages.forEach(p => { p.fit = fitPage(p.box); p.box.style.display = 'none'; });
    },
    draw(t, layer, hideAmt = 0) {
      this.pages.forEach(p => p.box.style.display = 'none');
      if (layer !== 'front') return false;
      const k = pageAt(t); if (k < 0) return false;
      const p = this.pages[k], pg = p.pg, c = this.c;
      p.box.style.display = 'block';
      const inQ = outCubic((t - (pg.s - 0.14)) / 0.26), exQ = clamp((t - (pg.e - 0.2)) / 0.14);
      const op = inQ * (1 - exQ) * (1 - hideAmt);
      p.box.style.opacity = op;
      p.box.style.filter = `blur(${10 * (1 - inQ) + 8 * exQ}px)`;
      p.box.style.transform = `translateY(${18 * (1 - inQ) - 22 * inCubic(exQ)}px) scale(${p.fit})`;
      p.inner.style.letterSpacing = `${0.12 * (1 - inQ)}em`;
      let flareOn = 0, flareX = 0, flareY = 0;
      p.ws.forEach(({ wrap, s, cap, i, isE }) => {
        const w = words[i], dt = t - (w.s - LEAD);
        const att = clamp(dt / 0.08), rel = clamp((t - w.e) / 0.4);
        const g = dt < 0 ? 0 : att * (1 - 0.75 * rel);        // glow: rises fast, settles to a 25% afterglow
        const spoken = dt >= 0;
        const lift = dt < 0 ? 0 : outQuint(dt / 0.25) * (1 - outCubic(rel));
        s.style.color = spoken ? '#FFFFFF' : 'rgba(255,255,255,.42)';
        s.style.textShadow = [`0 0 ${3 + 3 * g}px ${rgba(c, .95 * g)}`, `0 0 ${12 + 8 * g}px ${rgba(c, .9 * g)}`,
          `0 0 ${32 + 16 * g}px ${rgba(c, .7 * g)}`, `0 0 ${70 + 30 * g}px ${rgba(c, .5 * g)}`, '0 4px 18px rgba(0,0,0,.35)'].join(',');
        wrap.style.transform = `translateY(${-6 * lift}px) scale(${1 + 0.085 * lift})`;
        if (isE) {
          const q = outExpo(dt / 0.45);
          cap.style.clipPath = `inset(0 ${(1 - q) * 100}% 0 0 round 999px)`;
          cap.style.opacity = dt < 0 ? 0 : 1;
          s.style.color = spoken ? '#FFFFFF' : 'rgba(255,255,255,.42)';
          const fl = dt < 0 ? 0 : Math.sin(Math.PI * clamp(dt / 0.6)) ** 1.5;
          if (fl > flareOn) { flareOn = fl; flareX = wrap.offsetLeft + wrap.offsetWidth / 2 - SAFE_W / 2; flareY = wrap.offsetTop + wrap.offsetHeight / 2 - p.inner.offsetHeight / 2; }
        }
      });
      p.flare.style.opacity = flareOn;
      p.flare.style.transform = `translate(${flareX}px, ${flareY}px) scaleX(${0.4 + 0.9 * flareOn})`;
      return op > 0.002;
    },
  };
}
const glow = glowFactory({ size: 84, y: H * 0.70, emph: true });

/* =========================== ORBIT (3D ring) ============================= */
const orbit = {
  setup() {
    const th = THEMES.orbit[C.theme] || THEMES.orbit.chrome; this.th = th;
    this.base = glowFactory({ size: 66, y: H * 0.745, emph: false });
    const saveTheme = C.theme; C.theme = C.theme in THEMES.glow ? C.theme : 'ice';
    this.base.setup(); this.base.c = th[1]; C.theme = saveTheme;
    this.persp = el('div', 'abs', S);
    Object.assign(this.persp.style, { left: 0, top: 0, width: W + 'px', height: H + 'px', perspective: '1700px' });
    const meas = document.createElement('canvas').getContext('2d');
    this.moments = C.moments.map(m => {
      if (m.kind === 'behind') {
        const box = el('div', 'abs', S);
        Object.assign(box.style, { left: 0, width: W + 'px', textAlign: 'center', whiteSpace: 'nowrap', transformOrigin: '50% 50%' });
        const tx = el('div', '', box, m.text);
        Object.assign(tx.style, { fontFamily: 'Anton', fontSize: '400px', lineHeight: '0.9', textTransform: 'uppercase',
          backgroundImage: `linear-gradient(180deg, #FFFFFF 10%, ${th[0]} 45%, ${th[1]} 100%)`, WebkitBackgroundClip: 'text', backgroundClip: 'text', color: 'transparent' });
        const fit = Math.min(1, 1020 / Math.max(1, tx.getBoundingClientRect().width));
        tx.style.fontSize = (400 * fit) + 'px';
        box.style.display = 'none';
        return { m, kind: 'behind', box, tx };
      }
      // ring: lay glyphs out along the circumference by their real advance widths
      const ring = el('div', 'abs', this.persp);
      Object.assign(ring.style, { left: 0, top: 0, width: 0, height: 0, transformStyle: 'preserve-3d' });
      return { m, kind: 'ring', ring, built: 0, chars: [], segs: [], meas };
    });
  },
  buildRing(o, R, fs) {
    if (o.built && Math.abs(o.built - R) < 1) return;
    o.ring.innerHTML = ''; o.chars = []; o.segs = []; o.built = R;
    const m = o.meas; m.font = `400 ${fs}px Anton`;
    const unit = (o.m.text + '  •  ').split('');
    const circ = 2 * Math.PI * R;
    const uw = unit.reduce((a, ch) => a + m.measureText(ch === '•' ? '•' : ch).width + fs * 0.06, 0);
    const reps = Math.max(1, Math.round(circ / uw));
    const seq = []; for (let r = 0; r < reps; r++) seq.push(...unit);
    const widths = seq.map(ch => m.measureText(ch).width + fs * 0.06);
    const tot = widths.reduce((a, b) => a + b, 0), k = circ / tot;
    let acc = 0;
    seq.forEach((ch, idx) => {
      const ang = (acc + widths[idx] / 2) * k / R * 180 / Math.PI; acc += widths[idx];
      const s = el('span', '', o.ring, ch === ' ' ? ' ' : ch);
      Object.assign(s.style, { position: 'absolute', left: 0, top: 0, fontFamily: 'Anton', fontSize: fs + 'px', lineHeight: '1',
        backfaceVisibility: 'visible', whiteSpace: 'pre', willChange: 'transform' });
      o.chars.push({ s, ang, ch, idx: idx / seq.length });
    });
    const N = 120;
    for (let j = 0; j < N; j++) for (const dy of [-0.62, 0.62]) {
      const s = el('i', '', o.ring);
      Object.assign(s.style, { position: 'absolute', left: 0, top: 0, width: (circ / N + 2) + 'px', height: '3px', backfaceVisibility: 'visible' });
      o.segs.push({ s, ang: j * 360 / N, dy: dy * fs });
    }
  },
  activeMoment(t) {
    for (const o of this.moments) if (t >= o.m.s && t < o.m.e) return o;
    return null;
  },
  draw(t, layer) {
    let any = false;
    const o = this.activeMoment(t);
    // ordinary captions duck out while a ring/headline moment owns the screen
    let duck = 0;
    for (const x of this.moments) duck = Math.max(duck, clamp((t - x.m.s + 0.15) / 0.2) * (1 - clamp((t - x.m.e + 0.25) / 0.25)));
    if (layer === 'front') any = this.base.draw(t, 'front', duck) || any;
    else this.base.pages.forEach(p => p.box.style.display = 'none');
    this.moments.forEach(x => { if (x.kind === 'behind') x.box.style.display = 'none'; else x.ring.style.display = 'none'; });
    if (!o) return any;
    const [fx, fy, fw, fh] = faceAt(t), u = t - o.m.s, D = o.m.e - o.m.s;
    const outQ = clamp((u - (D - 0.42)) / 0.42);
    if (o.kind === 'behind') {
      if (layer !== 'back') return any;
      o.box.style.display = 'block';
      const q = outQuint(u / 0.7);
      o.box.style.top = Math.max(120, fy - fh * 0.5 - o.tx.offsetHeight * 0.62) + 'px';
      o.box.style.opacity = clamp(u / 0.2) * (1 - outQ);
      o.box.style.filter = `blur(${14 * (1 - outCubic(u / 0.35)) + 10 * outQ}px) drop-shadow(0 18px 40px rgba(0,0,0,.35))`;
      o.box.style.transform = `translateY(${60 * (1 - q) - 50 * inCubic(outQ)}px) scale(${1.18 - 0.18 * q + 0.04 * u / D})`;
      o.tx.style.letterSpacing = `${0.18 * (1 - q)}em`;
      return true;
    }
    // ring around the head
    const R = Math.round(clamp(fw * 0.95, 220, 400));
    const fs = Math.round(clamp(R * 0.27, 60, 112));
    this.buildRing(o, R, fs);
    const th = this.th;
    const cx = fx, cy = fy + fh * 0.42;
    this.persp.style.perspectiveOrigin = `${cx}px ${cy - 120}px`;
    o.ring.style.display = 'block';
    const sc = (0.6 + 0.4 * spring(u, 9, 6)) * (1 + 0.22 * inCubic(outQ));
    const rot = -(300 * (1 - outExpo(u / 1.3)) + 34 * u + 160 * outQ * outQ);
    o.ring.style.transform = `translate(${cx}px, ${cy}px) rotateZ(-7deg) rotateX(-15deg) scale(${sc})`;
    const reveal = outCubic(u / 0.6) * 1.06, fade = clamp(u / 0.15) * (1 - outQ);
    for (const c of o.chars) {
      const a = c.ang + rot, cz = Math.cos(a * Math.PI / 180);
      const front = cz >= 0;
      const show = (front === (layer === 'front')) && c.idx <= reveal;
      if (!show) { c.s.style.visibility = 'hidden'; continue; }
      c.s.style.visibility = 'visible';
      c.s.style.transform = `rotateY(${a}deg) translateZ(${R}px) translate(-50%, -50%)`;
      const lum = front ? 0.62 + 0.38 * cz : 0.5;
      c.s.style.opacity = fade * (front ? 1 : 0.8);
      c.s.style.color = front ? `color-mix(in srgb, ${th[0]} ${Math.round(lum * 100)}%, ${th[1]})` : `color-mix(in srgb, ${th[1]} 55%, #3a3a3a)`;
      c.s.style.textShadow = front ? `0 0 14px ${rgba(th[1], .75 * cz)}, 0 0 40px ${rgba(th[1], .35 * cz)}` : 'none';
      any = true;
    }
    for (const g of o.segs) {
      const a = g.ang + rot, cz = Math.cos(a * Math.PI / 180), front = cz >= 0;
      if (front !== (layer === 'front') || (g.ang / 360) > reveal) { g.s.style.visibility = 'hidden'; continue; }
      g.s.style.visibility = 'visible';
      g.s.style.transform = `rotateY(${a}deg) translateZ(${R + 2}px) translate(-50%, ${g.dy}px)`;
      g.s.style.background = front ? rgba(th[1], 0.9 * fade) : rgba(th[1], 0.4 * fade);
      g.s.style.boxShadow = front ? `0 0 12px ${rgba(th[1], .8 * fade)}` : 'none';
    }
    return true;
  },
};

/* ============================ RIBBON ("Tape") ============================ */
const ribbon = {
  setup() {
    const th = THEMES.ribbon[C.theme] || THEMES.ribbon.lime; this.th = th;
    const mkRibbon = (parent, colors, size, notch = 24) => {
      const w = el('div', '', parent);
      Object.assign(w.style, { display: 'block', width: 'max-content', margin: '0 auto', filter: 'drop-shadow(0 16px 22px rgba(0,0,0,.38)) drop-shadow(0 3px 4px rgba(0,0,0,.25))', willChange: 'transform' });
      const clip = el('div', '', w);
      const r = el('div', '', clip);
      Object.assign(r.style, { background: colors[0], color: colors[1], padding: `${size * 0.16}px ${size * 0.42 + notch}px ${size * 0.2}px`,
        fontFamily: '"Archivo Black", "Anton", sans-serif', fontSize: size + 'px', lineHeight: '1', textTransform: 'uppercase', letterSpacing: '-0.01em',
        whiteSpace: 'nowrap', clipPath: `polygon(0 0, 100% 0, calc(100% - ${notch}px) 50%, 100% 100%, 0 100%, ${notch}px 50%)`,
        backgroundImage: 'linear-gradient(180deg, rgba(255,255,255,.22), rgba(255,255,255,0) 38%, rgba(0,0,0,0) 70%, rgba(0,0,0,.14))' });
      return { w, clip, r };
    };
    this.mk = mkRibbon;
    this.pages = C.pages.map(pg => {
      const box = el('div', 'abs', S);
      Object.assign(box.style, { left: 0, width: W + 'px', top: H * 0.655 + 'px', transformOrigin: '50% 50%' });
      const inner = el('div', '', box); inner.style.transform = 'translateY(-50%)';
      const e = pg.emph[0];
      let groups;
      if (e != null) groups = [pg.words.filter(i => i < e), [e], pg.words.filter(i => i > e)].filter(g => g.length);
      else {
        const chars = pg.words.reduce((a, i) => a + words[i].w.length + 1, 0);
        if (pg.words.length >= 3 && chars > 13) { const h = Math.ceil(pg.words.length / 2); groups = [pg.words.slice(0, h), pg.words.slice(h)]; }
        else groups = [pg.words];
      }
      const ribs = groups.map((g, j) => {
        const isE = g.length === 1 && g[0] === e;
        const rb = mkRibbon(inner, isE ? th.b : th.a, isE ? 118 : 84);
        rb.w.style.margin = (j ? '-6px' : '0') + ' auto 0';
        const ws = g.map((i, n) => { const s = el('span', '', rb.r, (n ? ' ' : '') + words[i].w.replace(/[.,;:!?]$/, '')); return { s, i }; });
        const rotBase = [-3.2, 2.4, -1.8][j % 3] * (isE ? 1.3 : 1);
        return { ...rb, ws, isE, start: words[g[0]].s, rotBase, j };
      });
      return { box, ribs, pg, fit: 1 };
    });
    this.pages.forEach(p => { p.fit = fitPage(p.box); p.box.style.display = 'none'; });
    if (C.title && C.title.name) {
      const tb = el('div', 'abs', S);
      Object.assign(tb.style, { left: '64px', top: '250px', textAlign: 'left' });
      const n = mkRibbon(tb, th.a, 64, 18), r = C.title.role ? mkRibbon(tb, th.b, 38, 14) : null;
      n.w.style.margin = '0'; n.r.textContent = C.title.name;
      if (r) { r.w.style.margin = '-4px 0 0 26px'; r.r.textContent = C.title.role; r.r.style.fontFamily = '"Inter Tight", sans-serif'; r.r.style.fontWeight = 800; }
      this.title = { tb, parts: [n, r].filter(Boolean) };
    }
  },
  pose(rb, t, t0, t1, rotBase, stamp) {
    const dt = t - t0;
    if (dt < 0) { rb.w.style.opacity = 0; return; }
    rb.w.style.opacity = 1;
    const q = outExpo(dt / 0.34), xq = clamp((t - t1) / 0.18);
    rb.clip.style.clipPath = xq > 0 ? `inset(-20px -40px -20px ${inCubic(xq) * 100}%)` : `inset(-20px ${(1 - q) * 100}% -20px -40px)`;
    const wob = 0.45 * Math.sin(t * 4.1 + rotBase * 3);
    let sc = 1, rot = rotBase + (1 - outCubic(dt / 0.45)) * (rotBase < 0 ? -5 : 5) + wob;
    if (stamp) { sc = 1 + 0.45 * (1 - spring(dt, 15, 9)); rot += -6 * (1 - spring(dt, 12, 8)); }
    rb.w.style.transform = `translateX(${-70 * (1 - outQuint(dt / 0.4)) + 90 * inCubic(xq)}px) rotate(${rot}deg) scale(${sc})`;
  },
  draw(t, layer) {
    this.pages.forEach(p => p.box.style.display = 'none');
    if (this.title) this.title.tb.style.display = 'none';
    if (layer !== 'front') return false;
    let any = false;
    if (this.title) {
      const T = C.title;
      if (t >= T.s && t < T.e + 0.4) {
        this.title.tb.style.display = 'block'; any = true;
        this.title.parts.forEach((rb, j) => this.pose(rb, t, T.s + j * 0.14, T.e - 0.05 * j, j ? 1.2 : -2.2, false));
      }
    }
    const k = pageAt(t);
    if (k < 0) return any;
    const p = this.pages[k], pg = p.pg; p.box.style.display = 'block';
    p.box.style.transform = `scale(${p.fit})`;
    p.ribs.forEach(rb => {
      this.pose(rb, t, Math.max(pg.s - LEAD, rb.start - 0.1), pg.e - 0.24 + 0.03 * rb.j, rb.rotBase, rb.isE);
      rb.ws.forEach(({ s, i }) => { s.style.opacity = t >= words[i].s - LEAD ? 1 : 0.38; });
    });
    return true;
  },
};

const STYLES = { kinetic, glow, orbit, ribbon };
window.init = async (cfg) => {
  C = cfg; words = C.words; fps = C.fps || 30; face = C.face || []; zoom = C.zoom || [];
  await document.fonts.load('400 100px Anton'); await document.fonts.load('400 100px "Archivo Black"');
  await document.fonts.load('800 100px "Inter Tight"'); await document.fonts.load('900 100px "Inter Tight"');
  await document.fonts.load('italic 400 100px "Instrument Serif"'); await document.fonts.load('800 100px Bricolage');
  await document.fonts.ready;
  style = STYLES[C.style]; style.setup();
  return true;
};
window.draw = (t, layer) => style.draw(t, layer);
