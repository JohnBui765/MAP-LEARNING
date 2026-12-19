// A spinning world globe for seeing true distances: drag to turn it, pinch or scroll to zoom, tap a place
// to measure the great-circle route to it. An ES module; the page loads it with import('./globe.js').
// Drawing and clipping at the horizon use d3-geo (vendored in globe-d3.js, ISC licence, LICENSE-d3.txt).
//
// createGlobe(host, opts) -> { open(focusId?), close(), setData(data), destroy() }
//   host   an empty element; the module fills it with a full-size <canvas> and a small overlay.
//   opts   { data, learnable, startCity, onLearn(id), onClose(), colors }
//          data       D.globe: { q, countries: [{ n, id, p: [ring, ...] }], cities: [{ n, lon, lat, id, cap }] }.
//                     A ring is a flat int array [x0, y0, dx1, dy1, ...] with x = lon*q, y = lat*q: the first
//                     pair absolute, then deltas; longitudes may run past ±180 within a ring; closed implicitly;
//                     filled even-odd. Rings may wind either way: each is turned to enclose the smaller side.
//          learnable  { vn: 'Vietnam', ..., us: 'United States' }: the countries that have a map in the app.
//          startCity  the city the route starts from (default Hà Nội; else the first Vietnamese capital).
//          onLearn    called with a country id when the user asks to open that country's map.
//          onClose    called when the user taps ×.
//          colors     overrides: sea, land, learn, focus, border, graticule, route, ink, muted, paper, limb.
//   open(focusId)  turns the globe (animated unless reduced motion) to centre that country and sets point B
//                  to its capital, so the route from the start city shows at once ('vn': B unset).
//   close()        stops animation and drawing; the page hides the host. setData(data) swaps the data.
//   destroy()      removes everything the module added.
//   For tests: stats() -> { frameMs, avgMs, frames }; project([lon, lat]) -> [x, y] in CSS px or null when the
//   place is behind the Earth; view([lon, lat], k) centres the globe there at once.
// Distance: haversine, R = 6371.0 km, rounded to whole km, en-GB thousands separator (13,344 km).

import { geoOrthographic, geoPath, geoGraticule, geoArea, geoDistance, geoInterpolate, geoCentroid, geoContains } from './globe-d3.js';

const R_KM = 6371.0;
const DEG = Math.PI / 180;
const MAX_PX = 14e6;              // canvas pixels, at most
const K_MIN = 1, K_MAX = 8;
const SNAP = 22;                  // CSS px to snap a tap to a city
const TAP_MOVE = 8, TAP_MS = 500, DOUBLE_MS = 320;

export function haversine(a, b) {
  const [l1, p1] = [a[0] * DEG, a[1] * DEG], [l2, p2] = [b[0] * DEG, b[1] * DEG];
  const h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2;
  return 2 * R_KM * Math.asin(Math.min(1, Math.sqrt(h)));
}
export const formatKm = (km) => `${Math.round(km).toLocaleString('en-GB')} km`;

const CSS = `
.gl-root{position:absolute;inset:0;overflow:hidden;background:var(--gl-bg);font-family:"Be Vietnam Pro",system-ui,-apple-system,sans-serif;color:var(--gl-ink);-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none}
.gl-canvas{position:absolute;inset:0;width:100%;height:100%;touch-action:none;display:block;cursor:grab}
.gl-canvas:active{cursor:grabbing}
.gl-ui{position:absolute;inset:0;pointer-events:none}
.gl-ui>*{pointer-events:auto}
.gl-x{position:absolute;top:calc(8px + env(safe-area-inset-top,0px));right:calc(8px + env(safe-area-inset-right,0px));width:44px;height:44px;border:0;border-radius:50%;background:var(--gl-material);color:var(--gl-ink);display:grid;place-items:center;padding:0;box-shadow:0 1px 3px rgba(16,32,44,.12);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);cursor:pointer}
.gl-x svg{width:16px;height:16px}
.gl-panel{position:absolute;left:calc(12px + env(safe-area-inset-left,0px));right:calc(12px + env(safe-area-inset-right,0px));bottom:calc(12px + env(safe-area-inset-bottom,0px));max-width:440px;margin:0 auto;padding:14px 16px 12px;border-radius:18px;background:var(--gl-material);-webkit-backdrop-filter:blur(18px) saturate(1.4);backdrop-filter:blur(18px) saturate(1.4);box-shadow:0 10px 30px rgba(16,32,44,.16),0 1px 3px rgba(16,32,44,.1)}
.gl-route{font-size:15px;font-weight:600;line-height:1.3;margin:0;overflow-wrap:anywhere}
.gl-km{font-size:30px;font-weight:700;letter-spacing:-.01em;line-height:1.15;margin-top:2px;font-variant-numeric:tabular-nums}
.gl-where{font-size:13px;color:var(--gl-muted);margin-top:1px;min-height:1em}
.gl-hint{font-size:15px;color:var(--gl-muted);line-height:1.35}
.gl-row{display:flex;gap:8px;margin-top:10px;flex-wrap:wrap}
.gl-btn{min-height:44px;padding:0 16px;border:0;border-radius:12px;font:inherit;font-size:15px;font-weight:600;background:rgba(118,118,128,.12);color:var(--gl-ink);cursor:pointer}
.gl-btn.gl-primary{background:var(--gl-ink);color:var(--gl-paper);flex:1 1 auto}
.gl-btn[aria-pressed="true"]{background:var(--gl-hl);color:var(--gl-ink)}
.gl-btn:focus-visible,.gl-x:focus-visible{outline:2px solid var(--gl-ink);outline-offset:2px}
`;

function cssVar(name, fallback) {
  try {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  } catch { return fallback; }
}

// ---------- data ----------
function decodeRing(arr, q) {
  const pts = [];
  let x = 0, y = 0;
  for (let i = 0; i + 1 < arr.length; i += 2) {
    if (i === 0) { x = arr[0]; y = arr[1]; } else { x += arr[i]; y += arr[i + 1]; }
    pts.push([x / q, y / q]);
  }
  if (pts.length && (pts[0][0] !== pts[pts.length - 1][0] || pts[0][1] !== pts[pts.length - 1][1])) pts.push(pts[0].slice());
  return pts;
}
// A bounding cap: centre and angular radius, to skip rings fast when looking up a point.
function cap(ring) {
  const c = geoCentroid({ type: 'MultiPoint', coordinates: ring });
  let r = 0;
  for (const p of ring) r = Math.max(r, geoDistance(c, p));
  return { c, r };
}
function prepare(data) {
  const q = data?.q || 100;
  const countries = [];
  for (const raw of data?.countries || []) {
    const rings = [];
    for (const arr of raw.p || []) {
      const ring = decodeRing(arr, q);
      if (ring.length < 4) continue;
      // d3 fills the side a ring winds around: make every ring enclose the smaller side of the sphere
      let a = geoArea({ type: 'Polygon', coordinates: [ring] });
      if (a > 2 * Math.PI) { ring.reverse(); a = 4 * Math.PI - a; }
      rings.push({ ring, area: a, ...cap(ring) });
    }
    if (!rings.length) continue;
    const big = rings.reduce((m, r) => (r.area > m.area ? r : m));
    countries.push({
      n: raw.n, id: raw.id || null, rings,
      geo: { type: 'MultiPolygon', coordinates: rings.map((r) => [r.ring]) },
      center: geoCentroid({ type: 'Polygon', coordinates: [big.ring] }),
    });
  }
  const cities = (data?.cities || []).filter((c) => Number.isFinite(c.lon) && Number.isFinite(c.lat))
    .map((c) => ({ ...c, p: [c.lon, c.lat] }));
  return { countries, cities };
}
// The country a point is in (even-odd over its rings), learnable countries first.
function countryAt(model, p) {
  const order = [...model.countries.filter((c) => c.id), ...model.countries.filter((c) => !c.id)];
  for (const c of order) {
    let n = 0;
    for (const r of c.rings) {
      if (geoDistance(r.c, p) > r.r + 1e-9) continue;
      if (geoContains({ type: 'Polygon', coordinates: [r.ring] }, p)) n++;
    }
    if (n % 2) return c;
  }
  return null;
}
const fmtLatLon = ([lon, lat]) => {
  let l = ((lon + 540) % 360) - 180;
  return `${Math.abs(lat).toFixed(2)}° ${lat >= 0 ? 'N' : 'S'}, ${Math.abs(l).toFixed(2)}° ${l >= 0 ? 'E' : 'W'}`;
};

// ---------- the globe ----------
export function createGlobe(host, opts = {}) {
  if (!document.getElementById('gl-style')) {
    const st = document.createElement('style');
    st.id = 'gl-style';
    st.textContent = CSS;
    document.head.appendChild(st);
  }
  const learnable = opts.learnable || {};
  const reduced = typeof matchMedia === 'function' ? matchMedia('(prefers-reduced-motion: reduce)') : { matches: false };

  const col = {
    bg: cssVar('--fog', '#e4ebee'),
    sea: cssVar('--sea', '#cfe6f0'),
    land: cssVar('--other', '#d9d5d0'),
    learn: '#b4d9bc',
    focus: '#7aadaa',
    border: '#ffffff',
    graticule: 'rgba(45,106,147,.16)',
    route: cssVar('--cap', '#e3262f'),
    ink: cssVar('--ink', '#1f2b33'),
    muted: cssVar('--muted', '#5b6870'),
    paper: cssVar('--paper', '#fffdf8'),
    limb: cssVar('--border', '#8b7d67'),
    hl: cssVar('--hl', '#ffd43b'),
    ...(opts.colors || {}),
  };

  // ---- DOM ----
  const root = document.createElement('div');
  root.className = 'gl-root';
  root.style.setProperty('--gl-bg', col.bg);
  root.style.setProperty('--gl-ink', col.ink);
  root.style.setProperty('--gl-muted', col.muted);
  root.style.setProperty('--gl-paper', col.paper);
  root.style.setProperty('--gl-hl', col.hl);
  root.style.setProperty('--gl-material', 'rgba(255,253,248,.86)');
  const canvas = document.createElement('canvas');
  canvas.className = 'gl-canvas';
  canvas.setAttribute('role', 'img');
  const ui = document.createElement('div');
  ui.className = 'gl-ui';
  ui.innerHTML = `<button type="button" class="gl-x" aria-label="Close the globe"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
<div class="gl-panel" aria-live="polite"><div class="gl-body"></div><div class="gl-row"><button type="button" class="gl-btn gl-primary gl-learn" hidden></button><button type="button" class="gl-btn gl-start" aria-pressed="false">Change start</button></div></div>`;
  root.append(canvas, ui);
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
  host.appendChild(root);
  const $ = (s) => ui.querySelector(s);
  const btnX = $('.gl-x'), panel = $('.gl-panel'), body = $('.gl-body'), btnLearn = $('.gl-learn'), btnStart = $('.gl-start');
  const ctx = canvas.getContext('2d');

  // ---- state ----
  let model = prepare(opts.data);
  let rot = [-105, -15];            // d3 rotate: [-centre lon, -centre lat]
  let k = 1;
  let W = 0, H = 0, dpr = 1, R0 = 100, CX = 0, CY = 0;
  let focus = null;
  let A = null, B = null;           // { p: [lon, lat], name, city? }
  let pickStart = false;
  let isOpen = false;
  let raf = 0, dirty = false;
  let anim = null;                  // { t0, dur, step(t) }
  let inertia = null;               // { vx, vy, t }
  const stats = { frameMs: 0, frames: 0, total: 0 };

  const proj = geoOrthographic().clipAngle(90).precision(0);
  const path = geoPath(proj, ctx);
  const grat = geoGraticule().step([30, 30])();
  const widths = new Map();

  function startCity() {
    const want = opts.startCity || 'Hà Nội';
    return model.cities.find((c) => c.n === want) || model.cities.find((c) => c.id === 'vn' && c.cap) || null;
  }
  function resetA() {
    const s = startCity();
    A = s ? { p: s.p, name: s.n, city: s } : { p: [105.8342, 21.0278], name: opts.startCity || 'Hà Nội' };
  }
  resetA();

  // ---- layout ----
  function layout() {
    const r = root.getBoundingClientRect();
    W = Math.max(1, r.width); H = Math.max(1, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, 3);
    if (W * H * dpr * dpr > MAX_PX) dpr = Math.sqrt(MAX_PX / (W * H));
    canvas.width = Math.round(W * dpr); canvas.height = Math.round(H * dpr);
    const reserve = (panel.offsetHeight || 120) + 24;
    const top = 56;
    const availH = Math.max(120, H - reserve - top);
    R0 = Math.max(40, Math.min(W - 16, availH * 0.96) / 2);
    CX = W / 2; CY = top + availH / 2;
    request();
  }
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(layout) : null;
  if (ro) ro.observe(root); else window.addEventListener('resize', layout);

  // ---- drawing ----
  function request() {
    dirty = true;
    if (!raf && isOpen) raf = requestAnimationFrame(frame);
  }
  function frame(now) {
    raf = 0;
    let more = false;
    if (anim) {
      const t = Math.min(1, (now - anim.t0) / anim.dur);
      anim.step(t < 0 ? 0 : t);
      if (t >= 1) anim = null; else more = true;
      dirty = true;
    }
    if (inertia) {
      const dt = Math.min(48, now - inertia.t);
      inertia.t = now;
      const f = Math.exp(-dt / 320);
      inertia.vx *= f; inertia.vy *= f;
      turn(inertia.vx * dt, inertia.vy * dt);
      if (Math.hypot(inertia.vx, inertia.vy) < 0.01) inertia = null; else more = true;
      dirty = true;
    }
    if (dirty) { dirty = false; draw(); }
    if (more && isOpen) raf = requestAnimationFrame(frame);
  }
  function setProj() {
    proj.scale(R0 * k).translate([CX, CY]).rotate(rot).clipExtent([[-8, -8], [W + 8, H + 8]]);
  }
  const visible = (p) => geoDistance(p, [-rot[0], -rot[1]]) < Math.PI / 2 - 1e-3;

  function draw() {
    const t0 = performance.now();
    setProj();
    ctx.setTransform(1, 0, 0, 1, 0, 0);
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    const r = R0 * k;
    // soft shadow under the disc: blurred once per size into a spare canvas (a live shadowBlur costs a lot at 3x)
    drawShadow(r);
    ctx.beginPath(); ctx.arc(CX, CY, r, 0, 2 * Math.PI); ctx.fillStyle = col.sea; ctx.fill();
    // graticule
    ctx.beginPath(); path(grat); ctx.strokeStyle = col.graticule; ctx.lineWidth = 1; ctx.stroke();
    // land: all others in one path, then each learnable country
    const lw = Math.min(1.2, 0.5 + 0.12 * k);
    ctx.lineJoin = 'round';
    // rings wholly behind the Earth are skipped before d3 sees them
    const ctr = [-rot[0], -rot[1]];
    const geoOf = (c) => {
      const vis = c.rings.filter((g) => geoDistance(ctr, g.c) < Math.PI / 2 + g.r + 1e-3);
      return vis.length === c.rings.length ? c.geo : vis.length ? { type: 'MultiPolygon', coordinates: vis.map((g) => [g.ring]) } : null;
    };
    ctx.beginPath();
    for (const c of model.countries) if (!c.id || !(c.id in learnable)) { const g = geoOf(c); if (g) path(g); }
    ctx.fillStyle = col.land; ctx.fill('evenodd');
    ctx.strokeStyle = col.border; ctx.lineWidth = lw; ctx.stroke();
    let fc = null;
    for (const c of model.countries) {
      if (!c.id || !(c.id in learnable)) continue;
      if (c.id === focus) { fc = c; continue; }
      const g = geoOf(c);
      if (g) { ctx.beginPath(); path(g); ctx.fillStyle = col.learn; ctx.fill('evenodd'); ctx.stroke(); }
    }
    const fg = fc && geoOf(fc);
    if (fg) {
      ctx.beginPath(); path(fg); ctx.fillStyle = col.focus; ctx.fill('evenodd');
      ctx.strokeStyle = col.border; ctx.lineWidth = lw; ctx.stroke();
    }
    // route
    if (A && B) {
      const d = geoDistance(A.p, B.p);
      if (d > 1e-6) {
        const n = Math.max(2, Math.ceil(d / DEG / 0.5));
        const ip = geoInterpolate(A.p, B.p);
        const line = { type: 'LineString', coordinates: Array.from({ length: n + 1 }, (_, i) => ip(i / n)) };
        ctx.beginPath(); path(line);
        ctx.lineCap = 'round';
        ctx.strokeStyle = 'rgba(255,255,255,.9)'; ctx.lineWidth = 6; ctx.stroke();
        ctx.strokeStyle = col.route; ctx.lineWidth = 2.6; ctx.stroke();
      }
    }
    // the edge of the Earth
    ctx.beginPath(); ctx.arc(CX, CY, r, 0, 2 * Math.PI);
    ctx.strokeStyle = col.limb; ctx.globalAlpha = 0.5; ctx.lineWidth = 1; ctx.stroke(); ctx.globalAlpha = 1;
    drawCities();
    for (const [pt, fill] of [[A, col.ink], [B, col.route]]) {
      if (!pt || !visible(pt.p)) continue;
      const [x, y] = proj(pt.p);
      ctx.beginPath(); ctx.arc(x, y, 6, 0, 2 * Math.PI);
      ctx.fillStyle = fill; ctx.fill(); ctx.lineWidth = 2.5; ctx.strokeStyle = '#fff'; ctx.stroke();
    }
    const ms = performance.now() - t0;
    stats.frames++; stats.total += ms; stats.frameMs = ms;
  }

  let shadow = null;   // { key, c }
  function drawShadow(r) {
    if (r > Math.hypot(W, H)) return;            // zoomed in past the screen: no edge to see
    const key = `${Math.round(r * 2)}|${dpr}`;
    if (!shadow || shadow.key !== key) {
      const pad = 40, size = Math.ceil((r + pad) * 2 * dpr);
      if (size > 4096) { shadow = null; return; }
      const c = document.createElement('canvas');
      c.width = c.height = size;
      const g = c.getContext('2d');
      g.scale(dpr, dpr);
      g.shadowColor = 'rgba(16,32,44,.18)'; g.shadowBlur = 24 * dpr; g.shadowOffsetY = 6 * dpr;
      g.beginPath(); g.arc(r + pad, r + pad, r - 1, 0, 2 * Math.PI); g.fillStyle = col.sea; g.fill();
      shadow = { key, c, pad };
    }
    ctx.drawImage(shadow.c, CX - r - shadow.pad, CY - r - shadow.pad, (r + shadow.pad) * 2, (r + shadow.pad) * 2);
  }
  function textW(font, s) {
    const kk = font + '|' + s;
    let w = widths.get(kk);
    if (w === undefined) { ctx.font = font; w = ctx.measureText(s).width; widths.set(kk, w); }
    return w;
  }
  const FONT_A = '600 12.5px "Be Vietnam Pro", system-ui, sans-serif';
  const FONT_B = '400 11.5px "Be Vietnam Pro", system-ui, sans-serif';
  function drawCities() {
    const boxes = [];
    // the route's ends first, then learnable countries' cities, then the other capitals
    const isEnd = (c) => (A && A.city === c) || (B && B.city === c);
    const rank = (c) => (isEnd(c) ? 0 : c.id && c.id in learnable ? (c.cap ? 1 : 2) : c.cap ? 3 : 4);
    const list = model.cities.filter((c) => visible(c.p)).map((c) => ({ c, r: rank(c), xy: proj(c.p) }))
      .filter(({ xy }) => xy && xy[0] > -40 && xy[0] < W + 40 && xy[1] > -20 && xy[1] < H + 20)
      .sort((a, b) => a.r - b.r);
    // every dot keeps its space; a label may touch only its own dot
    for (const { xy: [x, y] } of list) boxes.push(Object.assign([x - 4, y - 4, x + 4, y + 4], { x }));
    ctx.textBaseline = 'middle';
    ctx.lineJoin = 'round';
    for (const { c, r, xy: [x, y] } of list) {
      const strong = r <= 2;
      if (!isEnd(c)) {
        ctx.beginPath(); ctx.arc(x, y, strong ? 3 : 2.3, 0, 2 * Math.PI);
        ctx.fillStyle = strong ? col.ink : col.muted; ctx.fill();
        ctx.lineWidth = 1.2; ctx.strokeStyle = '#fff'; ctx.stroke();
      }
      const font = strong ? FONT_A : FONT_B;
      const w = textW(font, c.n), h = strong ? 15 : 13;
      const gap = isEnd(c) ? 10 : 6;
      const tries = [[x + gap, y, 'left'], [x - gap - w, y, 'left'], [x - w / 2, y - h - 2, 'left'], [x - w / 2, y + h + 2, 'left']];
      for (const [tx, ty] of tries) {
        const b = [tx - 2, ty - h / 2, tx + w + 2, ty + h / 2];
        if (b[0] < 2 || b[2] > W - 2 || b[1] < 2 || b[3] > H - 2) continue;
        if (boxes.some((o) => o.x !== x && b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])) continue;
        boxes.push(b);
        ctx.font = font;
        ctx.lineWidth = 3; ctx.strokeStyle = 'rgba(255,255,255,.92)'; ctx.strokeText(c.n, tx, ty);
        ctx.fillStyle = strong ? col.ink : col.muted; ctx.fillText(c.n, tx, ty);
        break;
      }
    }
  }

  // ---- panel ----
  function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
  function mapName(id) { const n = learnable[id]; return id === 'us' ? `the ${n}` : n; }
  function updatePanel() {
    let label;
    btnStart.setAttribute('aria-pressed', String(pickStart));
    btnStart.textContent = pickStart ? 'Tap the new start' : 'Change start';
    if (pickStart) {
      body.innerHTML = `<div class="gl-hint">Tap a city or any place to start from there.</div>`;
      btnLearn.hidden = true;
      label = 'World globe. Choosing a new starting point.';
    } else if (!B) {
      body.innerHTML = `<div class="gl-hint">Tap any place to measure the distance from <b>${esc(A.name)}</b>.</div>`;
      btnLearn.hidden = true;
      label = `World globe. Starting point ${A.name}.`;
    } else {
      const km = formatKm(haversine(A.p, B.p));
      const where = B.country ? B.country.n : 'At sea';
      body.innerHTML = `<p class="gl-route">${esc(A.name)} → ${esc(B.name)}</p><div class="gl-km">${esc(km)}</div><div class="gl-where">${esc(where)} · shortest route over the Earth</div>`;
      const id = B.country?.id;
      if (id && id in learnable && id !== focus) {
        btnLearn.hidden = false;
        btnLearn.textContent = `Open ${mapName(id)} map`;
        btnLearn.dataset.id = id;
      } else btnLearn.hidden = true;
      label = `World globe. ${A.name} to ${B.name}: ${km}${B.country ? `, in ${B.country.n}` : ''}.`;
    }
    canvas.setAttribute('aria-label', label);
    layoutSoon();
  }
  let lastPanelH = 0;
  function layoutSoon() {
    const h = panel.offsetHeight;
    if (h && Math.abs(h - lastPanelH) > 4) { lastPanelH = h; layout(); } else request();
  }
  function placeAt(p, city) {
    const country = countryAt(model, p);
    return { p, city: city || null, name: city ? city.n : fmtLatLon(p), country };
  }
  function cityCapital(id) {
    return model.cities.find((c) => c.id === id && c.cap) || model.cities.find((c) => c.id === id) || null;
  }

  // ---- motion ----
  function turn(dxDeg, dyDeg) {
    rot = [rot[0] + dxDeg, Math.max(-90, Math.min(90, rot[1] - dyDeg))];
  }
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
  function flyTo(center, kTo = k, durMax = 1100) {
    inertia = null;
    const c0 = [-rot[0], -rot[1]];
    const d = geoDistance(c0, center);
    const k0 = k;
    if (reduced.matches || (d < 1e-4 && Math.abs(kTo - k0) < 1e-3)) {
      rot = [-center[0], -center[1]]; k = kTo; anim = null; request(); return;
    }
    const ip = geoInterpolate(c0, center);
    anim = {
      t0: performance.now(), dur: Math.min(durMax, 450 + 650 * d / Math.PI),
      step(t) {
        const e = ease(t);
        const p = ip(e);
        rot = [-p[0], -p[1]];
        k = k0 * Math.pow(kTo / k0, e);
      },
    };
    request();
  }

  // ---- pointers ----
  const pts = new Map();
  let gesture = null;   // { mode: 'drag' | 'pinch', ... }
  let lastTap = null;   // { t, x, y, prevA, prevB, prevPick }
  let samples = [];
  const pos = (e) => { const r = canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };

  function onDown(e) {
    if (e.button !== undefined && e.button > 0) return;
    canvas.setPointerCapture?.(e.pointerId);
    const [x, y] = pos(e);
    pts.set(e.pointerId, { x, y });
    anim = null; inertia = null;
    if (pts.size === 1) {
      gesture = { mode: 'drag', x0: x, y0: y, x, y, t0: performance.now(), moved: 0 };
      samples = [{ t: performance.now(), x, y }];
    } else if (pts.size === 2) {
      const [a, b] = [...pts.values()];
      gesture = { mode: 'pinch', d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, k0: k, mx: (a.x + b.x) / 2, my: (a.y + b.y) / 2, moved: 99 };
    }
  }
  function onMove(e) {
    const p = pts.get(e.pointerId);
    if (!p || !gesture) return;
    const [x, y] = pos(e);
    p.x = x; p.y = y;
    const f = 1 / (R0 * k) / DEG;    // degrees per CSS px at the centre
    if (gesture.mode === 'drag' && pts.size === 1) {
      const dx = x - gesture.x, dy = y - gesture.y;
      gesture.x = x; gesture.y = y;
      gesture.moved = Math.max(gesture.moved, Math.hypot(x - gesture.x0, y - gesture.y0));
      if (gesture.moved < TAP_MOVE) return;
      turn(dx * f, dy * f);
      const t = performance.now();
      samples.push({ t, x, y });
      while (samples.length > 2 && t - samples[0].t > 100) samples.shift();
      request();
    } else if (gesture.mode === 'pinch' && pts.size >= 2) {
      const [a, b] = [...pts.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      turn((mx - gesture.mx) * f, (my - gesture.my) * f);
      gesture.mx = mx; gesture.my = my;
      k = Math.max(K_MIN, Math.min(K_MAX, gesture.k0 * d / gesture.d0));
      request();
    }
  }
  function onUp(e) {
    const p = pts.get(e.pointerId);
    if (!p) return;
    pts.delete(e.pointerId);
    const g = gesture;
    if (!g) return;
    if (g.mode === 'pinch') {
      if (pts.size === 1) {   // carry on dragging with the finger that stays, but never as a tap
        const [q] = [...pts.values()];
        gesture = { mode: 'drag', x0: q.x - 99, y0: q.y, x: q.x, y: q.y, t0: 0, moved: 99 };
        samples = [];
      } else gesture = null;
      return;
    }
    gesture = null;
    if (e.type === 'pointercancel') return;
    const now = performance.now();
    if (g.moved < TAP_MOVE && now - g.t0 < TAP_MS) { tap(g.x0, g.y0, now); return; }
    // inertia from the last ~100 ms of the drag
    if (!reduced.matches && samples.length >= 2) {
      const s0 = samples[0], s1 = samples[samples.length - 1];
      const dt = s1.t - s0.t;
      if (dt > 0 && now - s1.t < 80) {
        const f = 1 / (R0 * k) / DEG;
        const vx = (s1.x - s0.x) / dt * f, vy = (s1.y - s0.y) / dt * f;
        if (Math.hypot(vx, vy) > 0.02) { inertia = { vx, vy, t: now }; request(); }
      }
    }
  }
  function unproject(x, y) {
    setProj();
    const r = R0 * k;
    if (Math.hypot(x - CX, y - CY) > r) return null;
    const p = proj.invert([x, y]);
    return p && Number.isFinite(p[0]) ? p : null;
  }
  function tap(x, y, now) {
    // a second tap close by: zoom in on that spot and undo what the first tap set
    if (lastTap && now - lastTap.t < DOUBLE_MS && Math.hypot(x - lastTap.x, y - lastTap.y) < 30) {
      A = lastTap.A; B = lastTap.B; pickStart = lastTap.pick;
      lastTap = null;
      updatePanel();
      const p = unproject(x, y);
      if (p) flyTo(p, k >= K_MAX - 1e-6 ? K_MIN : Math.min(K_MAX, k * 2), 450);
      return;
    }
    lastTap = { t: now, x, y, A, B, pick: pickStart };
    setProj();
    let city = null, best = SNAP;
    for (const c of model.cities) {
      if (!visible(c.p)) continue;
      const [cx, cy] = proj(c.p);
      const d = Math.hypot(cx - x, cy - y);
      if (d < best) { best = d; city = c; }
    }
    const p = city ? city.p : unproject(x, y);
    if (!p) return;
    const place = placeAt(p, city);
    if (pickStart) { A = place; pickStart = false; } else B = place;
    updatePanel();
  }
  function onWheel(e) {
    e.preventDefault();
    anim = null;
    const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaY;
    k = Math.max(K_MIN, Math.min(K_MAX, k * Math.exp(-dy * 0.0022)));
    request();
  }
  const stopGesture = (e) => e.preventDefault();
  canvas.addEventListener('pointerdown', onDown);
  canvas.addEventListener('pointermove', onMove);
  canvas.addEventListener('pointerup', onUp);
  canvas.addEventListener('pointercancel', onUp);
  canvas.addEventListener('wheel', onWheel, { passive: false });
  root.addEventListener('gesturestart', stopGesture);
  root.addEventListener('gesturechange', stopGesture);
  root.addEventListener('dblclick', stopGesture);

  btnX.addEventListener('click', () => opts.onClose?.());
  btnStart.addEventListener('click', () => {
    if (pickStart) { pickStart = false; } else pickStart = true;
    updatePanel();
  });
  btnLearn.addEventListener('click', () => { const id = btnLearn.dataset.id; if (id) opts.onLearn?.(id); });
  root.addEventListener('keydown', (e) => { if (e.key === 'Escape') opts.onClose?.(); });

  // ---- API ----
  function open(focusId) {
    isOpen = true;
    focus = focusId && focusId in learnable ? focusId : null;
    pickStart = false;
    lastTap = null;
    if (!A || !A.city || A.city.n !== (opts.startCity || 'Hà Nội')) resetA();
    const c = focus ? model.countries.find((x) => x.id === focus) : null;
    if (focus && focus !== 'vn') {
      const capC = cityCapital(focus);
      B = capC ? placeAt(capC.p, capC) : null;
    } else B = null;
    layout();
    updatePanel();
    const center = c ? c.center : A.p;
    flyTo(center, 1);
    request();
  }
  function close() {
    isOpen = false;
    anim = null; inertia = null; gesture = null; pts.clear();
    if (raf) cancelAnimationFrame(raf);
    raf = 0;
  }
  function setData(data) {
    model = prepare(data);
    widths.clear();
    resetA();
    if (B) B = B.city ? placeAt(B.p, model.cities.find((c) => c.n === B.city.n) || null) : placeAt(B.p, null);
    updatePanel();
    request();
  }
  function destroy() {
    close();
    if (ro) ro.disconnect(); else window.removeEventListener('resize', layout);
    root.remove();
  }
  layout();
  updatePanel();
  // for tests: where a place is on screen (CSS px, null when behind the Earth), and an instant view
  function project(p) { setProj(); return visible(p) ? proj(p) : null; }
  function view(center, kk = k) { anim = null; inertia = null; rot = [-center[0], -center[1]]; k = Math.max(K_MIN, Math.min(K_MAX, kk)); request(); }
  return { open, close, setData, destroy, project, view,
    stats: () => ({ frameMs: stats.frameMs, frames: stats.frames, avgMs: stats.frames ? stats.total / stats.frames : 0 }) };
}
