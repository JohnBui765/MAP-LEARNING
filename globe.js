// A spinning world globe for seeing true distances: drag to turn it, pinch or scroll to zoom, tap a place
// to measure the great-circle route to it. An ES module; the page loads it with import('./globe.js').
// The globe is drawn by this module (orthographic projection, own clipping at the horizon); d3-geo (vendored
// in globe-d3.js, ISC licence, LICENSE-d3.txt) is used for areas, centroids, point-in-polygon, distances and
// the graticule. Dragging uses versors (unit quaternions), after d3's "versor dragging" example.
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
//   For tests: stats() -> { frameMs, avgMs, frames, p95Ms, maxMs, fps, mode, scale, ... } (p95/max/fps over the
//   last 2 s of drawing); resetStats(); project([lon, lat]) -> [x, y] in CSS px or null when the place is behind
//   the Earth; view([lon, lat], k) centres the globe there at once; rotation() -> [λ, φ, γ]; zoom() -> k.
// Distance: haversine, R = 6371.0 km, rounded to whole km, en-GB thousands separator (13,344 km).
//
// Speed: each ring is kept as unit vectors (Float32Array) with a bounding cap. A frame rotates them with one
// 3x3 matrix, skips rings behind the Earth or off screen, and draws rings wholly in front straight to the
// canvas; only rings that cross the horizon are clipped, by closing them along the rim of the disc. While the
// globe moves it draws a simplified copy of the land (Douglas-Peucker on the sphere, chosen so the error stays
// near a pixel), no labels, into a second canvas at a lower resolution; ~120 ms after the last movement it
// draws once more at full detail and resolution.
//
// Hidden readout: a long press (0.8 s) on the distance panel shows or hides frame times (remembered).

import { geoArea, geoDistance, geoInterpolate, geoCentroid, geoContains, geoGraticule } from './globe-d3.js';

const R_KM = 6371.0;
const DEG = Math.PI / 180;
const MAX_PX = 14e6;              // canvas pixels, at most
const K_MIN = 1, K_MAX = 8;
const SNAP = 22;                  // CSS px to snap a tap to a city
const TAP_MOVE = 8, TAP_MS = 500, DOUBLE_MS = 320;
const REST_MS = 120;              // full detail this long after the last movement
const FLING_TAU = 300;            // ms: fling speed decays as exp(-t / tau)
const VEL_MS = 80;                // the fling takes its speed from the last 80 ms of the drag
const FPS_KEY = 'map-learning.globe.fps';
const LODS = [0.5, 0.3, 0.18, 0.1, 0.05];   // simplification tolerances, degrees (coarse to fine)
const LOD_PX = 1.6;               // largest error allowed while moving, CSS px
const NORTH_SNAP = 0.5;           // degrees: a tilt smaller than this is invisible, so no compass

export function haversine(a, b) {
  const [l1, p1] = [a[0] * DEG, a[1] * DEG], [l2, p2] = [b[0] * DEG, b[1] * DEG];
  const h = Math.sin((p2 - p1) / 2) ** 2 + Math.cos(p1) * Math.cos(p2) * Math.sin((l2 - l1) / 2) ** 2;
  return 2 * R_KM * Math.asin(Math.min(1, Math.sqrt(h)));
}
export const formatKm = (km) => `${Math.round(km).toLocaleString('en-GB')} km`;

const CSS = `
.gl-root{position:absolute;inset:0;overflow:hidden;background:var(--gl-bg);font-family:"Be Vietnam Pro",system-ui,-apple-system,sans-serif;color:var(--gl-ink);-webkit-tap-highlight-color:transparent;user-select:none;-webkit-user-select:none;-webkit-touch-callout:none}
.gl-canvas,.gl-fast{position:absolute;inset:0;width:100%;height:100%;display:block}
.gl-canvas{touch-action:none;cursor:grab}
.gl-canvas:active{cursor:grabbing}
.gl-fast{pointer-events:none}
.gl-ui{position:absolute;inset:0;pointer-events:none}
.gl-ui>*{pointer-events:auto}
.gl-x{position:absolute;top:calc(8px + env(safe-area-inset-top,0px));right:calc(8px + env(safe-area-inset-right,0px));width:44px;height:44px;border:0;border-radius:50%;background:var(--gl-material);color:var(--gl-ink);display:grid;place-items:center;padding:0;box-shadow:0 1px 3px rgba(16,32,44,.12);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);cursor:pointer}
.gl-x svg{width:16px;height:16px}
.gl-compass{position:absolute;top:calc(60px + env(safe-area-inset-top,0px));right:calc(8px + env(safe-area-inset-right,0px));width:44px;height:44px;border:0;border-radius:50%;background:var(--gl-material);color:var(--gl-ink);display:grid;place-items:center;padding:0;box-shadow:0 1px 3px rgba(16,32,44,.12);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);cursor:pointer;transition:opacity .2s,transform .2s}
.gl-compass[hidden]{display:grid;opacity:0;transform:scale(.6);pointer-events:none!important}
.gl-compass svg{width:30px;height:30px;will-change:transform}
.gl-compass:focus-visible{outline:2px solid var(--gl-ink);outline-offset:2px}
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
.gl-fps{position:absolute;top:calc(8px + env(safe-area-inset-top,0px));left:calc(8px + env(safe-area-inset-left,0px));padding:4px 9px;border-radius:10px;background:var(--gl-material);-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);font:500 10.5px/1.35 ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;color:var(--gl-muted);font-variant-numeric:tabular-nums;white-space:pre;pointer-events:none!important;box-shadow:0 1px 3px rgba(16,32,44,.1)}
`;

function cssVar(name, fallback) {
  try {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    return v || fallback;
  } catch { return fallback; }
}

// ---------- versors (unit quaternions), as in d3-versor ----------
function versor([l, p, g]) {
  l *= DEG / 2; p *= DEG / 2; g = (g || 0) * DEG / 2;
  const sl = Math.sin(l), cl = Math.cos(l), sp = Math.sin(p), cp = Math.cos(p), sg = Math.sin(g), cg = Math.cos(g);
  return [cl * cp * cg + sl * sp * sg, sl * cp * cg - cl * sp * sg, cl * sp * cg + sl * cp * sg, cl * cp * sg - sl * sp * cg];
}
function vRotation([a, b, c, d]) {
  return [
    Math.atan2(2 * (a * b + c * d), 1 - 2 * (b * b + c * c)) / DEG,
    Math.asin(Math.max(-1, Math.min(1, 2 * (a * c - d * b)))) / DEG,
    Math.atan2(2 * (a * d + b * c), 1 - 2 * (c * c + d * d)) / DEG,
  ];
}
function vDelta(v0, v1) {
  const w = [v0[1] * v1[2] - v0[2] * v1[1], v0[2] * v1[0] - v0[0] * v1[2], v0[0] * v1[1] - v0[1] * v1[0]];
  const l = Math.hypot(w[0], w[1], w[2]);
  if (!l) return [1, 0, 0, 0];
  const t = Math.acos(Math.max(-1, Math.min(1, v0[0] * v1[0] + v0[1] * v1[1] + v0[2] * v1[2]))) / 2, s = Math.sin(t);
  return [Math.cos(t), w[2] / l * s, -w[1] / l * s, w[0] / l * s];
}
function vMul([a1, b1, c1, d1], [a2, b2, c2, d2]) {
  return [
    a1 * a2 - b1 * b2 - c1 * c2 - d1 * d2,
    a1 * b2 + b1 * a2 + c1 * d2 - d1 * c2,
    a1 * c2 - b1 * d2 + c1 * a2 + d1 * b2,
    a1 * d2 + b1 * c2 - c1 * b2 + d1 * a2,
  ];
}
const vConj = ([a, b, c, d]) => [a, -b, -c, -d];
const cart = (lon, lat) => { lon *= DEG; lat *= DEG; const c = Math.cos(lat); return [c * Math.cos(lon), c * Math.sin(lon), Math.sin(lat)]; };
const toLonLat = (v) => [Math.atan2(v[1], v[0]) / DEG, Math.asin(Math.max(-1, Math.min(1, v[2]))) / DEG];
const wrap180 = (a) => ((a + 540) % 360 + 360) % 360 - 180;

// The rotation of d3's projection.rotate([λ, φ, γ]) as a matrix: rows give, for a point on the unit sphere,
// its depth towards the viewer, its screen x and its screen y (up).
function rotMatrix(rot, out = new Float64Array(9)) {
  const l = rot[0] * DEG, p = rot[1] * DEG, g = (rot[2] || 0) * DEG;
  const cl = Math.cos(l), sl = Math.sin(l), cp = Math.cos(p), sp = Math.sin(p), cg = Math.cos(g), sg = Math.sin(g);
  for (let j = 0; j < 3; j++) {
    let x = j === 0 ? 1 : 0, y = j === 1 ? 1 : 0, z = j === 2 ? 1 : 0;
    const x1 = x * cl - y * sl, y1 = x * sl + y * cl;         // longitude
    x = x1; y = y1;
    const x2 = x * cp - z * sp, z2 = z * cp + x * sp;         // latitude
    x = x2; z = z2;
    const y3 = y * cg - z * sg, z3 = z * cg + y * sg;         // roll
    out[j] = x; out[3 + j] = y3; out[6 + j] = z3;
  }
  return out;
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
// Douglas-Peucker on unit vectors (distance from the chord, in radians, near enough for small tolerances).
function simplify(V, n, tol) {
  if (n < 6) return null;
  const keep = new Uint8Array(n);
  const d2 = (i, a, b) => {
    const ax = V[3 * a], ay = V[3 * a + 1], az = V[3 * a + 2];
    const ux = V[3 * b] - ax, uy = V[3 * b + 1] - ay, uz = V[3 * b + 2] - az;
    const px = V[3 * i] - ax, py = V[3 * i + 1] - ay, pz = V[3 * i + 2] - az;
    const uu = ux * ux + uy * uy + uz * uz;
    let t = uu ? (px * ux + py * uy + pz * uz) / uu : 0;
    t = t < 0 ? 0 : t > 1 ? 1 : t;
    const dx = px - t * ux, dy = py - t * uy, dz = pz - t * uz;
    return dx * dx + dy * dy + dz * dz;
  };
  // split the closed ring at the point farthest from the first
  let far = 0, fd = -1;
  for (let i = 1; i < n; i++) {
    const dx = V[3 * i] - V[0], dy = V[3 * i + 1] - V[1], dz = V[3 * i + 2] - V[2];
    const d = dx * dx + dy * dy + dz * dz;
    if (d > fd) { fd = d; far = i; }
  }
  keep[0] = keep[far] = 1;
  const t2 = tol * tol;
  const stack = [0, far, 1, far, n, 1];    // segments [a, b, first]; index n means the first point again
  while (stack.length) {
    const first = stack.pop(), b = stack.pop(), a = stack.pop();
    const bb = b === n ? 0 : b;
    let m = -1, md = first ? -1 : t2;      // the two first halves keep their farthest point: at least a quad
    for (let i = a + 1; i < b; i++) { const d = d2(i, a, bb); if (d > md) { md = d; m = i; } }
    if (m >= 0) { keep[m] = 1; stack.push(a, m, 0, m, b, 0); }
  }
  let c = 0;
  for (let i = 0; i < n; i++) c += keep[i];
  if (c < 3 || c > n * 0.85) return null;
  const out = new Float32Array(3 * c);
  for (let i = 0, j = 0; i < n; i++) if (keep[i]) { out[j++] = V[3 * i]; out[j++] = V[3 * i + 1]; out[j++] = V[3 * i + 2]; }
  return out;
}
function toVectors(ring) {
  const n = ring.length - 1;          // the closing point is implicit
  const V = new Float32Array(3 * n);
  let sx = 0, sy = 0, sz = 0;
  for (let i = 0; i < n; i++) {
    const v = cart(ring[i][0], ring[i][1]);
    V[3 * i] = v[0]; V[3 * i + 1] = v[1]; V[3 * i + 2] = v[2];
    sx += v[0]; sy += v[1]; sz += v[2];
  }
  const l = Math.hypot(sx, sy, sz);
  let cx = 1, cy = 0, cz = 0, r = Math.PI;
  if (l > 1e-9) {
    cx = sx / l; cy = sy / l; cz = sz / l;
    let mn = 1;
    for (let i = 0; i < n; i++) mn = Math.min(mn, cx * V[3 * i] + cy * V[3 * i + 1] + cz * V[3 * i + 2]);
    r = Math.acos(Math.max(-1, Math.min(1, mn))) + 1e-5;
  }
  // on screen the ring lies within scale * 2 sin(r / 2) of the cap centre's image
  return { V, n, cx, cy, cz, r, chord: 2 * Math.sin(Math.min(Math.PI, r) / 2), lod: LODS.map((t) => simplify(V, n, t * DEG)) };
}
function prepare(data) {
  const q = data?.q || 100;
  const countries = [];
  for (const raw of data?.countries || []) {
    const rings = [];
    for (const arr of raw.p || []) {
      const ring = decodeRing(arr, q);
      if (ring.length < 4) continue;
      // make every ring enclose the smaller side of the sphere (for looking up places)
      let a = geoArea({ type: 'Polygon', coordinates: [ring] });
      if (a > 2 * Math.PI) { ring.reverse(); a = 4 * Math.PI - a; }
      rings.push({ ring, area: a, ...cap(ring), g: toVectors(ring) });
    }
    if (!rings.length) continue;
    const big = rings.reduce((m, r) => (r.area > m.area ? r : m));
    countries.push({
      n: raw.n, id: raw.id || null, rings, gs: rings.map((r) => r.g),
      center: geoCentroid({ type: 'Polygon', coordinates: [big.ring] }),
    });
  }
  const cities = (data?.cities || []).filter((c) => Number.isFinite(c.lon) && Number.isFinite(c.lat))
    .map((c) => ({ ...c, p: [c.lon, c.lat], v: cart(c.lon, c.lat) }));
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
// the graticule as d3 draws it (30° steps, points every 2.5°), as unit vectors
const GRAT = geoGraticule().step([30, 30])().coordinates.map((line) => {
  const V = new Float32Array(line.length * 3);
  line.forEach(([lon, lat], i) => { const v = cart(lon, lat); V[3 * i] = v[0]; V[3 * i + 1] = v[1]; V[3 * i + 2] = v[2]; });
  return V;
});

function readFlag() { try { return localStorage.getItem(FPS_KEY) === '1'; } catch { return false; } }
function writeFlag(on) { try { if (on) localStorage.setItem(FPS_KEY, '1'); else localStorage.removeItem(FPS_KEY); } catch { /* private mode */ } }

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
  // two canvases: the light one (lower resolution, simplified land) shows while the globe moves, under the full
  // one, which turns transparent meanwhile; neither bitmap is resized while moving
  const fast = document.createElement('canvas');
  fast.className = 'gl-fast';
  fast.setAttribute('aria-hidden', 'true');
  fast.style.opacity = '0';          // the full canvas is transparent around the disc: hide the light one at rest
  const canvas = document.createElement('canvas');
  canvas.className = 'gl-canvas';
  canvas.setAttribute('role', 'img');
  const ui = document.createElement('div');
  ui.className = 'gl-ui';
  ui.innerHTML = `<button type="button" class="gl-x" aria-label="Close the globe"><svg viewBox="0 0 16 16" aria-hidden="true"><path d="M3 3l10 10M13 3L3 13" stroke="currentColor" stroke-width="2" stroke-linecap="round"/></svg></button>
<button type="button" class="gl-compass" aria-label="Turn the globe north-up" hidden><svg viewBox="0 0 30 30" aria-hidden="true"><path d="M15 3l4.2 12H10.8z" fill="#e3262f"/><path d="M15 27l-4.2-12h8.4z" fill="currentColor" opacity=".55"/></svg></button>
<div class="gl-panel" aria-live="polite"><div class="gl-body"></div><div class="gl-row"><button type="button" class="gl-btn gl-primary gl-learn" hidden></button><button type="button" class="gl-btn gl-start" aria-pressed="false">Change start</button></div></div>`;
  const pill = document.createElement('div');
  pill.className = 'gl-fps';
  pill.setAttribute('aria-hidden', 'true');
  pill.hidden = true;
  ui.appendChild(pill);
  root.append(fast, canvas, ui);
  if (getComputedStyle(host).position === 'static') host.style.position = 'relative';
  host.appendChild(root);
  const $ = (s) => ui.querySelector(s);
  const btnX = $('.gl-x'), panel = $('.gl-panel'), body = $('.gl-body'), btnLearn = $('.gl-learn'), btnStart = $('.gl-start'), btnCompass = $('.gl-compass'), needle = btnCompass.querySelector('svg');
  const ctx = canvas.getContext('2d');
  const fctx = fast.getContext('2d');

  // ---- state ----
  let model = prepare(opts.data);
  let rot = [-105, -15, 0];         // d3 rotate: [-centre lon, -centre lat, roll]
  let k = 1;
  let W = 0, H = 0, dpr = 1, R0 = 100, CX = 0, CY = 0;
  let fastScale = 2;                // resolution of the light canvas
  let focus = null;
  let A = null, B = null;           // { p: [lon, lat], name, city? }
  let pickStart = false;
  let isOpen = false;
  let raf = 0, dirty = false, motion = false, restTimer = 0, lastMotion = -1e9, showing = 'full';
  let anim = null;                  // { t0, dur, step(t), done? }
  let inertia = null;               // { axis: [x, y, z] (versor parts), w: rad/ms, t }
  let rubber = 0;                   // timer: spring back after a wheel past the zoom limits
  let rect = null;
  const M = new Float64Array(9);

  // frame timing: every draw (cpu ms) and the intervals between frames drawn back to back
  const stats = { frameMs: 0, frames: 0, total: 0 };
  let samples = [];                 // { t, ms, light }
  let intervals = [];               // { t, dt }
  let lastFrameT = 0, lastFrameMoving = false;
  const ema = { draw: 4, gap: 16 }; // light frames, for choosing the light resolution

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
    rect = r;
    W = Math.max(1, r.width); H = Math.max(1, r.height);
    dpr = Math.min(window.devicePixelRatio || 1, 3);
    if (W * H * dpr * dpr > MAX_PX) dpr = Math.sqrt(MAX_PX / (W * H));
    const cw = Math.round(W * dpr), ch = Math.round(H * dpr);
    if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; }
    fastScale = Math.min(fastScale, dpr);
    sizeFast();
    const reserve = (panel.offsetHeight || 120) + 24;
    const top = 56;
    const availH = Math.max(120, H - reserve - top);
    R0 = Math.max(40, Math.min(W - 16, availH * 0.96) / 2);
    CX = W / 2; CY = top + availH / 2;
    changed();
  }
  function sizeFast() {
    const cw = Math.round(W * fastScale), ch = Math.round(H * fastScale);
    if (fast.width !== cw || fast.height !== ch) { fast.width = cw; fast.height = ch; }
  }
  const ro = typeof ResizeObserver === 'function' ? new ResizeObserver(layout) : null;
  if (ro) ro.observe(root); else window.addEventListener('resize', layout);

  // ---- scheduling: one render per animation frame, only when something changed ----
  function request() {
    if (!raf && isOpen) raf = requestAnimationFrame(frame);
  }
  function moved() { motion = true; request(); }
  function changed() { dirty = true; request(); }
  function frame(now) {
    raf = 0;
    if (!isOpen) return;
    if (anim) {
      const t = Math.min(1, Math.max(0, (now - anim.t0) / anim.dur));
      anim.step(t);
      motion = true;
      if (t >= 1) { const a = anim; anim = null; a.done?.(); }
    }
    if (inertia) {
      const dt = Math.min(64, Math.max(0, now - inertia.t));
      inertia.t = now;
      const f = Math.exp(-dt / FLING_TAU);
      const ang = inertia.w * FLING_TAU * (1 - f);    // the exact integral over dt: frame-rate independent
      inertia.w *= f;
      const h = ang / 2, s = Math.sin(h);
      rot = vRotation(vMul(versor(rot), [Math.cos(h), inertia.axis[0] * s, inertia.axis[1] * s, inertia.axis[2] * s]));
      motion = true;
      if (inertia.w * R0 * k < 0.02) { inertia = null; settle(); }   // under ~0.3 px a frame: stop
    }
    if (motion) {
      motion = false;
      updateCompass();
      if (lastFrameMoving && now - lastFrameT < 100) { intervals.push({ t: now, dt: now - lastFrameT }); ema.gap += (now - lastFrameT - ema.gap) * 0.1; }
      lastFrameT = now; lastFrameMoving = true;
      lastMotion = performance.now();
      if (showing !== 'fast') chooseFastScale();
      render(fctx, fastScale, true);
      if (showing !== 'fast') { fast.style.opacity = ''; canvas.style.opacity = '0'; showing = 'fast'; }
      dirty = true;                               // the full picture is now stale
      clearTimeout(restTimer);
      restTimer = setTimeout(() => { restTimer = 0; request(); }, REST_MS + 4);
    } else if (dirty) {
      const quiet = performance.now() - lastMotion;
      if (quiet >= REST_MS - 2 || showing === 'full') {
        dirty = false;
        lastFrameMoving = false;
        render(ctx, dpr, false);
        if (showing !== 'full') { canvas.style.opacity = ''; fast.style.opacity = '0'; showing = 'full'; }
      } else if (!restTimer) restTimer = setTimeout(() => { restTimer = 0; request(); }, REST_MS - quiet + 4);
    }
    if (!pill.hidden && now - pillT > 250) updatePill(now);
    if (anim || inertia) raf = requestAnimationFrame(frame);
  }
  // the light canvas's resolution: 2x (or the screen's, if lower), dropping to 1.5x and 1x when frames run long
  function chooseFastScale() {
    const steps = [2, 1.5, 1].filter((s) => s <= dpr + 1e-6);
    if (!steps.length) steps.push(dpr);
    let i = steps.findIndex((s) => Math.abs(s - fastScale) < 1e-6);
    if (i < 0) i = 0;
    if ((ema.draw > 9 || ema.gap > 26) && i < steps.length - 1) i++;
    else if (ema.draw < 3.5 && ema.gap < 19 && i > 0) i--;
    if (steps[i] !== fastScale) { fastScale = steps[i]; sizeFast(); }
  }

  // ---- drawing ----
  function render(g, sc, light) {
    const t0 = performance.now();
    const s = R0 * k;
    rotMatrix(rot, M);
    const m0 = M[0], m1 = M[1], m2 = M[2], m3 = M[3], m4 = M[4], m5 = M[5], m6 = M[6], m7 = M[7], m8 = M[8];
    g.setTransform(1, 0, 0, 1, 0, 0);
    g.clearRect(0, 0, g.canvas.width, g.canvas.height);
    g.setTransform(sc, 0, 0, sc, 0, 0);
    // soft shadow under the disc: blurred once per size into a spare canvas (a live shadowBlur costs a lot at 3x)
    drawShadow(g, sc, s, light);
    g.beginPath(); g.arc(CX, CY, s, 0, 2 * Math.PI); g.fillStyle = col.sea; g.fill();
    // graticule
    g.beginPath();
    for (const L of GRAT) linePath(g, L, light ? 2 : 1, s);
    g.strokeStyle = col.graticule; g.lineWidth = 1; g.stroke();

    // land: all others in one path, then each learnable country, then the focus
    let lod = -1;
    if (light) for (let i = 0; i < LODS.length; i++) if (s * LODS[i] * DEG <= LOD_PX) { lod = i; break; }
    const lw = Math.min(1.2, 0.5 + 0.12 * k);
    const tiny = light ? 0.9 : 0;
    const HALF = Math.PI / 2;
    const ringsPath = (c) => {
      let any = false;
      for (const r of c.gs) {
        const dc = m0 * r.cx + m1 * r.cy + m2 * r.cz;
        const th = Math.acos(dc > 1 ? 1 : dc < -1 ? -1 : dc);
        if (th - r.r >= HALF) continue;                                   // wholly behind the Earth
        const b = s * r.chord;
        if (b < tiny) continue;                                           // a speck, while moving
        const x = CX + s * (m3 * r.cx + m4 * r.cy + m5 * r.cz), y = CY - s * (m6 * r.cx + m7 * r.cy + m8 * r.cz);
        if (x + b < -4 || x - b > W + 4 || y + b < -4 || y - b > H + 4) continue;   // off screen
        any = true;
        const V = lod >= 0 && r.lod[lod] ? r.lod[lod] : r.V;
        const n = V === r.V ? r.n : V.length / 3;
        if (th + r.r < HALF - 2e-3) {                                     // wholly in front: straight to the canvas
          g.moveTo(CX + s * (m3 * V[0] + m4 * V[1] + m5 * V[2]), CY - s * (m6 * V[0] + m7 * V[1] + m8 * V[2]));
          for (let i = 3, e = 3 * n; i < e; i += 3) {
            const vx = V[i], vy = V[i + 1], vz = V[i + 2];
            g.lineTo(CX + s * (m3 * vx + m4 * vy + m5 * vz), CY - s * (m6 * vx + m7 * vy + m8 * vz));
          }
          g.closePath();
        } else clippedRing(g, V, n, s);
      }
      return any;
    };
    g.lineJoin = 'round';
    g.beginPath();
    let fc = null;
    for (const c of model.countries) if (!c.id || !(c.id in learnable)) ringsPath(c);
    g.fillStyle = col.land; g.fill('evenodd');
    g.strokeStyle = col.border; g.lineWidth = lw; g.stroke();
    for (const c of model.countries) {
      if (!c.id || !(c.id in learnable)) continue;
      if (c.id === focus) { fc = c; continue; }
      g.beginPath();
      if (ringsPath(c)) { g.fillStyle = col.learn; g.fill('evenodd'); g.stroke(); }
    }
    if (fc) {
      g.beginPath();
      if (ringsPath(fc)) { g.fillStyle = col.focus; g.fill('evenodd'); g.strokeStyle = col.border; g.lineWidth = lw; g.stroke(); }
    }
    // route
    if (A && B) {
      const RV = routeVectors();
      if (RV) {
        g.beginPath(); linePath(g, RV, 1, s);
        g.lineCap = 'round';
        g.strokeStyle = 'rgba(255,255,255,.9)'; g.lineWidth = 6; g.stroke();
        g.strokeStyle = col.route; g.lineWidth = 2.6; g.stroke();
      }
    }
    // the edge of the Earth
    g.beginPath(); g.arc(CX, CY, s, 0, 2 * Math.PI);
    g.strokeStyle = col.limb; g.globalAlpha = 0.5; g.lineWidth = 1; g.stroke(); g.globalAlpha = 1;
    if (!light) drawCities(g);
    for (const [pt, fill] of [[A, col.ink], [B, col.route]]) {
      if (!pt) continue;
      const xy = projectV(ptVec(pt));
      if (!xy) continue;
      g.beginPath(); g.arc(xy[0], xy[1], 6, 0, 2 * Math.PI);
      g.fillStyle = fill; g.fill(); g.lineWidth = 2.5; g.strokeStyle = '#fff'; g.stroke();
    }
    const now = performance.now();
    const ms = now - t0;
    stats.frames++; stats.total += ms; stats.frameMs = ms;
    samples.push({ t: now, ms, light });
    if (light) ema.draw += (ms - ema.draw) * 0.15;
    while (samples.length && now - samples[0].t > 2000) samples.shift();
    while (intervals.length && now - intervals[0].t > 2000) intervals.shift();
  }

  // A ring that crosses the horizon. Its hidden stretches are replaced by the rim of the disc, swept through the
  // angles the hidden points have as seen from the centre, so the fill takes the side the ring really encloses.
  function clippedRing(g, V, n, s) {
    const m0 = M[0], m1 = M[1], m2 = M[2], m3 = M[3], m4 = M[4], m5 = M[5], m6 = M[6], m7 = M[7], m8 = M[8];
    const turn = (a1, a0) => { let d = a1 - a0; if (d > Math.PI) d -= 2 * Math.PI; else if (d < -Math.PI) d += 2 * Math.PI; return d; };
    let some = false;                              // nothing in front: nothing to draw
    for (let j = 0, e = 3 * n; j < e; j += 3) if (m0 * V[j] + m1 * V[j + 1] + m2 * V[j + 2] > 0) { some = true; break; }
    if (!some) return;
    let pd = 0, py = 0, pz = 0, pvis = false, ang = 0, sweep = 0, aStart = 0;
    for (let i = 0; i <= n; i++) {
      const j = (i === n ? 0 : i) * 3;
      const vx = V[j], vy = V[j + 1], vz = V[j + 2];
      const d = m0 * vx + m1 * vy + m2 * vz, y = m3 * vx + m4 * vy + m5 * vz, z = m6 * vx + m7 * vy + m8 * vz;
      const vis = d > 0;
      if (i === 0) {
        if (vis) g.moveTo(CX + s * y, CY - s * z);
        else { ang = aStart = Math.atan2(-z, y); sweep = 0; g.moveTo(CX + s * Math.cos(ang), CY + s * Math.sin(ang)); }
      } else if (vis && pvis) {
        if (i < n) g.lineTo(CX + s * y, CY - s * z);
      } else if (!vis && !pvis) {
        const a1 = Math.atan2(-z, y);
        sweep += turn(a1, ang); ang = a1;
        if (i === n && Math.abs(sweep) > 1e-9) g.arc(CX, CY, s, aStart, aStart + sweep, sweep < 0);
      } else {
        // the edge crosses the horizon here
        const t = pd / (pd - d), cy = py + t * (y - py), cz = pz + t * (z - pz), l = Math.hypot(cy, cz) || 1;
        const ac = Math.atan2(-cz, cy);
        if (pvis) {                                // going behind: to the rim, then follow the hidden point
          g.lineTo(CX + s * cy / l, CY - s * cz / l);
          aStart = ac; sweep = 0;
          const a1 = Math.atan2(-z, y);
          sweep += turn(a1, ac); ang = a1;
          if (i === n && Math.abs(sweep) > 1e-9) g.arc(CX, CY, s, aStart, aStart + sweep, sweep < 0);
        } else {                                   // coming out: along the rim to the crossing, then on
          sweep += turn(ac, ang); ang = ac;
          if (Math.abs(sweep) > 1e-9) g.arc(CX, CY, s, aStart, aStart + sweep, sweep < 0);
          if (i < n) g.lineTo(CX + s * y, CY - s * z);
        }
      }
      pd = d; py = y; pz = z; pvis = vis;
    }
    g.closePath();
  }
  // an open line (graticule, route), cut where it goes behind the Earth
  function linePath(g, V, step, s) {
    const m0 = M[0], m1 = M[1], m2 = M[2], m3 = M[3], m4 = M[4], m5 = M[5], m6 = M[6], m7 = M[7], m8 = M[8];
    const n = V.length / 3;
    let pd = 0, py = 0, pz = 0, pvis = false;
    for (let i = 0; ; i = Math.min(n - 1, i + step)) {
      const j = 3 * i, vx = V[j], vy = V[j + 1], vz = V[j + 2];
      const d = m0 * vx + m1 * vy + m2 * vz, y = m3 * vx + m4 * vy + m5 * vz, z = m6 * vx + m7 * vy + m8 * vz;
      const vis = d > 0;
      if (i > 0 && vis !== pvis) {
        const t = pd / (pd - d), cy = py + t * (y - py), cz = pz + t * (z - pz), l = Math.hypot(cy, cz) || 1;
        if (pvis) g.lineTo(CX + s * cy / l, CY - s * cz / l);
        else g.moveTo(CX + s * cy / l, CY - s * cz / l);
      }
      if (vis) { if (i === 0) g.moveTo(CX + s * y, CY - s * z); else g.lineTo(CX + s * y, CY - s * z); }
      pd = d; py = y; pz = z; pvis = vis;
      if (i >= n - 1) break;
    }
  }
  let route = null;   // { a, b, V }
  function routeVectors() {
    if (route && route.a === A && route.b === B) return route.V;
    const d = geoDistance(A.p, B.p);
    let V = null;
    if (d > 1e-6) {
      const n = Math.max(2, Math.ceil(d / DEG / 0.5));
      const ip = geoInterpolate(A.p, B.p);
      V = new Float64Array(3 * (n + 1));
      for (let i = 0; i <= n; i++) { const p = ip(i / n), v = cart(p[0], p[1]); V[3 * i] = v[0]; V[3 * i + 1] = v[1]; V[3 * i + 2] = v[2]; }
    }
    route = { a: A, b: B, V };
    return V;
  }
  const ptVec = (pt) => pt.city?.v || (pt.v ||= cart(pt.p[0], pt.p[1]));
  // a unit vector -> CSS px, or null when behind the Earth (uses the matrix of the current rotation)
  function projectV(v) {
    const d = M[0] * v[0] + M[1] * v[1] + M[2] * v[2];
    if (d <= 1e-3) return null;
    const s = R0 * k;
    return [CX + s * (M[3] * v[0] + M[4] * v[1] + M[5] * v[2]), CY - s * (M[6] * v[0] + M[7] * v[1] + M[8] * v[2])];
  }
  // CSS px -> the unit vector under it, for a given rotation and zoom; outside the disc: the nearest point on
  // the rim (clamp) or null
  function invertAt(x, y, r = rot, kk = k, clamp = true) {
    const Mi = rotMatrix(r);
    const s = R0 * kk;
    let yv = (x - CX) / s, zv = (CY - y) / s;
    let q = yv * yv + zv * zv;
    if (q > 1) {
      if (!clamp) return null;
      const l = Math.sqrt(q) / 0.99999; yv /= l; zv /= l; q = yv * yv + zv * zv;
    }
    const d = Math.sqrt(Math.max(0, 1 - q));
    return [Mi[0] * d + Mi[3] * yv + Mi[6] * zv, Mi[1] * d + Mi[4] * yv + Mi[7] * zv, Mi[2] * d + Mi[5] * yv + Mi[8] * zv];
  }

  // The soft shadow under the disc, blurred into a spare canvas (a live shadowBlur costs a lot at 3x): at rest
  // for the exact size, while moving the unzoomed one scaled, so zooming never re-blurs it.
  const shadows = { rest: null, base: null };   // { key, c, pad }
  function shadowSprite(slot, r, sc) {
    const key = `${Math.round(r * 2)}|${sc}`;
    let sh = shadows[slot];
    if (!sh || sh.key !== key) {
      const pad = 40, size = Math.ceil((r + pad) * 2 * sc);
      const c = sh?.c || document.createElement('canvas');
      c.width = c.height = size;
      const cg = c.getContext('2d');
      cg.setTransform(sc, 0, 0, sc, 0, 0);
      cg.shadowColor = 'rgba(16,32,44,.18)'; cg.shadowBlur = 24 * sc; cg.shadowOffsetY = 6 * sc;
      cg.beginPath(); cg.arc(r + pad, r + pad, r - 1, 0, 2 * Math.PI); cg.fillStyle = col.sea; cg.fill();
      sh = shadows[slot] = { key, c, pad, r };
    }
    return sh;
  }
  function drawShadow(g, sc, r, light) {
    if (r > Math.hypot(W, H)) return;            // zoomed in past the screen: no edge to see
    if (Math.ceil((r + 40) * 2 * dpr) > 4096) return;   // as at rest: too big to blur
    const sh = light ? shadowSprite('base', R0, Math.min(dpr, 2)) : shadowSprite('rest', r, sc);
    const e = (sh.r + sh.pad) * r / sh.r;
    g.drawImage(sh.c, CX - e, CY - e, 2 * e, 2 * e);
  }
  function textW(g, font, s) {
    const kk = font + '|' + s;
    let w = widths.get(kk);
    if (w === undefined) { g.font = font; w = g.measureText(s).width; widths.set(kk, w); }
    return w;
  }
  const FONT_A = '600 12.5px "Be Vietnam Pro", system-ui, sans-serif';
  const FONT_B = '400 11.5px "Be Vietnam Pro", system-ui, sans-serif';
  function drawCities(g) {
    const boxes = [];
    // the route's ends first, then learnable countries' cities, then the other capitals
    const isEnd = (c) => (A && A.city === c) || (B && B.city === c);
    const rank = (c) => (isEnd(c) ? 0 : c.id && c.id in learnable ? (c.cap ? 1 : 2) : c.cap ? 3 : 4);
    const list = [];
    for (const c of model.cities) {
      const xy = projectV(c.v);
      if (xy && xy[0] > -40 && xy[0] < W + 40 && xy[1] > -20 && xy[1] < H + 20) list.push({ c, r: rank(c), xy });
    }
    list.sort((a, b) => a.r - b.r);
    // every dot keeps its space; a label may touch only its own dot
    for (const { xy: [x, y] } of list) boxes.push(Object.assign([x - 4, y - 4, x + 4, y + 4], { x }));
    g.textBaseline = 'middle';
    g.lineJoin = 'round';
    for (const { c, r, xy: [x, y] } of list) {
      const strong = r <= 2;
      if (!isEnd(c)) {
        g.beginPath(); g.arc(x, y, strong ? 3 : 2.3, 0, 2 * Math.PI);
        g.fillStyle = strong ? col.ink : col.muted; g.fill();
        g.lineWidth = 1.2; g.strokeStyle = '#fff'; g.stroke();
      }
      const font = strong ? FONT_A : FONT_B;
      const w = textW(g, font, c.n), h = strong ? 15 : 13;
      const gap = isEnd(c) ? 10 : 6;
      const tries = [[x + gap, y], [x - gap - w, y], [x - w / 2, y - h - 2], [x - w / 2, y + h + 2]];
      for (const [tx, ty] of tries) {
        const b = [tx - 2, ty - h / 2, tx + w + 2, ty + h / 2];
        if (b[0] < 2 || b[2] > W - 2 || b[1] < 2 || b[3] > H - 2) continue;
        if (boxes.some((o) => o.x !== x && b[0] < o[2] && b[2] > o[0] && b[1] < o[3] && b[3] > o[1])) continue;
        boxes.push(b);
        g.font = font;
        g.lineWidth = 3; g.strokeStyle = 'rgba(255,255,255,.92)'; g.strokeText(c.n, tx, ty);
        g.fillStyle = strong ? col.ink : col.muted; g.fillText(c.n, tx, ty);
        break;
      }
    }
  }

  // ---- the hidden frame-time readout ----
  let pillT = 0, pillTimer = 0;
  function windowStats() {
    const ms = samples.map((x) => x.ms).sort((a, b) => a - b);
    const n = ms.length;
    const avg = n ? ms.reduce((a, b) => a + b, 0) / n : 0;
    const p95 = n ? ms[Math.min(n - 1, Math.floor(n * 0.95))] : 0;
    const max = n ? ms[n - 1] : 0;
    const gaps = intervals.map((x) => x.dt).sort((a, b) => a - b);
    const gAvg = gaps.length ? gaps.reduce((a, b) => a + b, 0) / gaps.length : 0;
    const gP95 = gaps.length ? gaps[Math.min(gaps.length - 1, Math.floor(gaps.length * 0.95))] : 0;
    return { n, avg, p95, max, fps: gAvg ? 1000 / gAvg : 0, gapAvg: gAvg, gapP95: gP95 };
  }
  function updatePill(now) {
    pillT = now;
    const w = windowStats();
    const mode = showing === 'fast' ? `light ×${fastScale}` : `full ×${+dpr.toFixed(2)}`;
    const f = (x) => x.toFixed(1);
    pill.textContent = `${w.fps ? Math.round(w.fps) : '–'} fps · ${mode}\n${f(w.avg)} avg · ${f(w.p95)} p95 · ${f(w.max)} max ms`;
  }
  function setPill(on) {
    pill.hidden = !on;
    clearInterval(pillTimer); pillTimer = 0;
    if (on) { updatePill(performance.now()); pillTimer = setInterval(() => { if (isOpen) updatePill(performance.now()); }, 500); }
  }
  // a long press on the panel, without moving, shows or hides it
  let press = null, swallowClick = false;
  panel.addEventListener('pointerdown', (e) => {
    swallowClick = false;
    clearTimeout(press?.timer);
    press = { x: e.clientX, y: e.clientY, timer: setTimeout(() => {
      press = null;
      const on = pill.hidden;
      setPill(on); writeFlag(on);
      swallowClick = true;           // the release that ends the long press is not a click
    }, 800) };
  });
  const endPress = () => { if (press) { clearTimeout(press.timer); press = null; } };
  panel.addEventListener('pointermove', (e) => { if (press && Math.hypot(e.clientX - press.x, e.clientY - press.y) > TAP_MOVE) endPress(); });
  panel.addEventListener('pointerup', endPress);
  panel.addEventListener('pointercancel', endPress);
  panel.addEventListener('contextmenu', (e) => e.preventDefault());
  panel.addEventListener('click', (e) => { if (swallowClick) { swallowClick = false; e.stopPropagation(); e.preventDefault(); } }, true);
  if (readFlag()) setPill(true);

  // ---- panel ----
  function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c])); }
  function mapName(id) { const n = learnable[id]; return id === 'us' || id === 'gb' ? `the ${n}` : n; }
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
    if (h && Math.abs(h - lastPanelH) > 4) { lastPanelH = h; layout(); } else changed();
  }
  function placeAt(p, city) {
    const country = countryAt(model, p);
    return { p, city: city || null, name: city ? city.n : fmtLatLon(p), country };
  }
  function cityCapital(id) {
    return model.cities.find((c) => c.id === id && c.cap) || model.cities.find((c) => c.id === id) || null;
  }

  // ---- motion ----
  const ease = (t) => (t < 0.5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);
  const easeOut = (t) => 1 - (1 - t) ** 3;
  const clampK = (kk) => Math.max(K_MIN, Math.min(K_MAX, kk));
  // past the limits the zoom gives way less and less (a rubber band)
  const BAND = Math.log(1.2);        // at most 20% past a limit
  const softK = (kk) => (kk > K_MAX ? K_MAX * Math.exp(BAND * Math.tanh(Math.log(kk / K_MAX) / BAND / 2.5))
    : kk < K_MIN ? K_MIN / Math.exp(BAND * Math.tanh(Math.log(K_MIN / kk) / BAND / 2.5)) : kk);
  function stopMotion() { anim = null; inertia = null; clearTimeout(rubber); rubber = 0; }

  function flyTo(center, kTo = k, durMax = 1100) {
    stopMotion();
    const c0 = [-rot[0], -rot[1]];
    const d = geoDistance(c0, center);
    const k0 = k, g0 = rot[2] || 0;
    if (reduced.matches || (d < 1e-4 && Math.abs(kTo - k0) < 1e-3 && Math.abs(g0) < 0.05)) {
      rot = [-center[0], -center[1], 0]; k = kTo; changed(); return;
    }
    const ip = geoInterpolate(c0, center);
    anim = {
      t0: performance.now(), dur: Math.min(durMax, 450 + 650 * d / Math.PI),
      step(t) {
        const e = ease(t);
        const p = ip(e);
        rot = [-p[0], -p[1], g0 * (1 - e)];
        k = k0 * Math.pow(kTo / k0, e);
      },
    };
    request();
  }
  // The rotation that puts unit vector v at screen (x, y) at zoom kk keeping the roll (north stays where it is),
  // nearest the current rotation; null when there is none nearby (then a versor is used).
  function pinNorth(v, x, y, kk) {
    const g = rot[2] || 0;
    const s = R0 * kk;
    const yv = (x - CX) / s, zv = (CY - y) / s;
    const q = yv * yv + zv * zv;
    if (q >= 1) return null;
    const d = Math.sqrt(1 - q);
    const gr = g * DEG, cg = Math.cos(gr), sg = Math.sin(gr);
    const y1 = yv * cg + zv * sg, k1 = zv * cg - yv * sg;            // undo the roll
    const lon = Math.atan2(v[1], v[0]), lat = Math.asin(Math.max(-1, Math.min(1, v[2])));
    const cl = Math.cos(lat);
    if (cl < 1e-6 || Math.abs(y1) > cl) return null;
    const a = Math.asin(y1 / cl);
    let best = null;
    for (const u of [a, Math.PI - a]) {                                 // u = lon + λ
      const x1 = cl * Math.cos(u), z1 = Math.sin(lat);
      const ph = wrap180((Math.atan2(k1, d) - Math.atan2(z1, x1)) / DEG);
      if (Math.abs(ph) > 89.9) continue;
      const lam = wrap180((u - lon) / DEG);
      const cost = Math.abs(wrap180(lam - rot[0])) + Math.abs(ph - rot[1]);
      if (!best || cost < best.cost) best = { r: [lam, ph, g], cost };
    }
    return best && best.cost < 60 ? best.r : null;
  }
  // set zoom kk and keep the place v (a unit vector) at screen (x, y); r0/q0: the rotation it was grabbed with
  function zoomPin(v, x, y, kk, r0, q0) {
    k = kk;
    if (!v) return;
    const r = pinNorth(v, x, y, kk);
    if (r) { rot = r; return; }
    const v1 = invertAt(x, y, r0, kk);
    rot = vRotation(vMul(q0, vDelta(v, v1)));
  }
  // zoom to kTo about screen (x, y), animated (about 300 ms) unless reduced motion
  function zoomAbout(x, y, kTo, dur = 300) {
    stopMotion();
    const r0 = rot.slice(), q0 = versor(r0), k0 = k;
    const v = invertAt(x, y, r0, k0, false);
    lastAnchor = [x, y];
    if (reduced.matches || dur <= 0) { zoomPin(v, x, y, kTo, r0, q0); moved(); settle(); return; }
    anim = {
      t0: performance.now(), dur,
      step(t) { zoomPin(v, x, y, k0 * Math.pow(kTo / k0, easeOut(t)), r0, q0); },
      done: settle,
    };
    request();
  }
  // after a gesture: spring back inside the zoom limits; the tilt stays as the user left it (the compass resets it)
  function settle() {
    if (gesture || anim || inertia) return;
    if (k > K_MAX + 1e-6 || k < K_MIN - 1e-6) {
      const [x, y] = lastAnchor || [CX, CY];
      zoomAbout(x, y, clampK(k), 260);
      return;
    }
    const g0 = wrap180(rot[2] || 0);
    if (g0 && Math.abs(g0) < NORTH_SNAP) { rot = [rot[0], rot[1], 0]; moved(); }   // an invisible tilt: tidy it
  }
  // the compass: turn north up again, smoothly (about 0.3 to 0.7 s)
  function northUp() {
    const g0 = wrap180(rot[2] || 0);
    if (!g0) return;
    stopMotion();
    if (reduced.matches) { rot = [rot[0], rot[1], 0]; moved(); return; }
    const r0 = rot.slice();
    anim = {
      t0: performance.now(), dur: 260 + 440 * Math.min(1, Math.abs(g0) / 120),
      step(t) { rot = [r0[0], r0[1], g0 * (1 - easeOut(t))]; },
    };
    request();
  }

  // the compass shows only while north is not up; its red tip points to north on screen
  let compassG = null;
  function updateCompass() {
    const g = wrap180(rot[2] || 0);
    const show = Math.abs(g) >= NORTH_SNAP;
    if (btnCompass.hidden === show) btnCompass.hidden = !show;
    if (show && g !== compassG) { compassG = g; needle.style.transform = `rotate(${(-g).toFixed(2)}deg)`; }
  }
  btnCompass.addEventListener('click', northUp);

  // ---- pointers ----
  const pts = new Map();
  let gesture = null;   // { mode: 'drag' | 'pinch', ... }
  let lastTap = null;   // { t, x, y, A, B, pick }
  let lastAnchor = null;
  let trail = [];       // recent finger positions of a drag: { t, x, y }
  const pos = (e) => { const r = rect || canvas.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  const evT = (e, now) => (Math.abs(e.timeStamp - now) < 1000 ? e.timeStamp : now);

  function beginDrag(x, y, moved0) {
    const r0 = rot.slice();
    gesture = { mode: 'drag', x0: x, y0: y, x, y, t0: performance.now(), moved: moved0, r0, q0: versor(r0), v0: invertAt(x, y, r0, k) };
    trail = [{ t: performance.now(), x, y }];
  }
  function beginPinch() {
    const [a, b] = [...pts.values()];
    const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
    const r0 = rot.slice();
    gesture = { mode: 'pinch', d0: Math.hypot(a.x - b.x, a.y - b.y) || 1, k0: k, r0, q0: versor(r0), v0: invertAt(mx, my, r0, k), moved: 99 };
    lastAnchor = [mx, my];
  }
  // the grabbed place follows the finger: rotate by the versor between where it was and where the finger is
  const dragRot = (g, x, y) => vRotation(vMul(g.q0, vDelta(g.v0, invertAt(x, y, g.r0, k))));
  function onDown(e) {
    if (e.button !== undefined && e.button > 0) return;
    canvas.setPointerCapture?.(e.pointerId);
    rect = canvas.getBoundingClientRect();
    const [x, y] = pos(e);
    pts.set(e.pointerId, { x, y });
    stopMotion();
    if (pts.size === 1) beginDrag(x, y, 0);
    else if (pts.size === 2) beginPinch();
  }
  function onMove(e) {
    const p = pts.get(e.pointerId);
    if (!p || !gesture) return;
    const now = performance.now();
    const [x, y] = pos(e);
    p.x = x; p.y = y;
    if (gesture.mode === 'drag' && pts.size === 1) {
      const evs = e.getCoalescedEvents?.() || [];
      if (evs.length > 1) for (const ce of evs) { const [cx, cy] = pos(ce); trail.push({ t: evT(ce, now), x: cx, y: cy }); }
      else trail.push({ t: evT(e, now), x, y });
      while (trail.length > 2 && trail[trail.length - 1].t - trail[0].t > 200) trail.shift();
      gesture.x = x; gesture.y = y;
      gesture.moved = Math.max(gesture.moved, Math.hypot(x - gesture.x0, y - gesture.y0));
      if (gesture.moved < TAP_MOVE) return;
      rot = dragRot(gesture, x, y);
      moved();
    } else if (gesture.mode === 'pinch' && pts.size >= 2) {
      const [a, b] = [...pts.values()];
      const d = Math.hypot(a.x - b.x, a.y - b.y) || 1;
      const mx = (a.x + b.x) / 2, my = (a.y + b.y) / 2;
      lastAnchor = [mx, my];
      zoomPin(gesture.v0, mx, my, softK(gesture.k0 * d / gesture.d0), gesture.r0, gesture.q0);
      moved();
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
        beginDrag(q.x, q.y, 99);
      } else if (pts.size === 0) { gesture = null; settle(); }
      return;
    }
    gesture = null;
    if (e.type === 'pointercancel') { settle(); return; }
    const now = performance.now();
    if (g.moved < TAP_MOVE && now - g.t0 < TAP_MS) { tap(g.x0, g.y0, now); return; }
    // fling: the turn made over the last ~80 ms of the drag, carried on and dying away
    if (!reduced.matches && trail.length >= 2 && g.moved >= TAP_MOVE) {
      const last = trail[trail.length - 1];
      let first = trail[0];
      for (const s of trail) if (last.t - s.t <= VEL_MS) { first = s; break; }
      const dt = last.t - first.t;
      if (dt > 8 && now - last.t < 60) {
        let dq = vMul(vConj(versor(dragRot(g, first.x, first.y))), versor(dragRot(g, last.x, last.y)));
        if (dq[0] < 0) dq = dq.map((x) => -x);
        const ang = 2 * Math.acos(Math.min(1, dq[0]));
        const sl = Math.hypot(dq[1], dq[2], dq[3]);
        const w = Math.min(ang / dt, 0.012);          // rad/ms, capped
        if (sl > 1e-9 && w > 0.00012) {
          inertia = { axis: [dq[1] / sl, dq[2] / sl, dq[3] / sl], w, t: now };
          request();
          return;
        }
      }
    }
    settle();
  }
  function tap(x, y, now) {
    // a second tap close by: zoom ×2 about that spot and undo what the first tap set
    if (lastTap && now - lastTap.t < DOUBLE_MS && Math.hypot(x - lastTap.x, y - lastTap.y) < 30) {
      A = lastTap.A; B = lastTap.B; pickStart = lastTap.pick;
      lastTap = null;
      updatePanel();
      zoomAbout(x, y, k >= K_MAX - 1e-6 ? K_MIN : Math.min(K_MAX, k * 2), 300);
      return;
    }
    lastTap = { t: now, x, y, A, B, pick: pickStart };
    rotMatrix(rot, M);
    let city = null, best = SNAP;
    for (const c of model.cities) {
      const xy = projectV(c.v);
      if (!xy) continue;
      const d = Math.hypot(xy[0] - x, xy[1] - y);
      if (d < best) { best = d; city = c; }
    }
    let p = city ? city.p : null;
    if (!p) { const v = invertAt(x, y, rot, k, false); if (v) p = toLonLat(v); }
    if (!p) return;
    const place = placeAt(p, city);
    if (pickStart) { A = place; pickStart = false; } else B = place;
    updatePanel();
  }
  function onWheel(e) {
    e.preventDefault();
    anim = null; inertia = null;
    rect = canvas.getBoundingClientRect();
    const [x, y] = pos(e);
    const dy = e.deltaMode === 1 ? e.deltaY * 16 : e.deltaMode === 2 ? e.deltaY * 400 : e.deltaY;
    let f = Math.exp(-dy * 0.0022);
    if ((k >= K_MAX && f > 1) || (k <= K_MIN && f < 1)) f = Math.pow(f, 0.25);     // resist past the limits
    const kt = Math.max(K_MIN / 1.12, Math.min(K_MAX * 1.12, k * f));
    const r0 = rot.slice();
    zoomPin(invertAt(x, y, r0, k, false), x, y, kt, r0, versor(r0));
    lastAnchor = [x, y];
    moved();
    clearTimeout(rubber);
    rubber = setTimeout(() => { rubber = 0; settle(); }, 160);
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
    changed();
  }
  function close() {
    isOpen = false;
    stopMotion(); gesture = null; pts.clear();
    clearTimeout(restTimer); restTimer = 0;
    if (raf) cancelAnimationFrame(raf);
    raf = 0;
  }
  function setData(data) {
    model = prepare(data);
    widths.clear();
    route = null;
    resetA();
    if (B) B = B.city ? placeAt(B.p, model.cities.find((c) => c.n === B.city.n) || null) : placeAt(B.p, null);
    updatePanel();
    changed();
  }
  function destroy() {
    close();
    clearInterval(pillTimer);
    if (ro) ro.disconnect(); else window.removeEventListener('resize', layout);
    root.remove();
  }
  layout();
  updatePanel();
  // for tests: where a place is on screen (CSS px, null when behind the Earth), and an instant view
  function project(p) { rotMatrix(rot, M); return projectV(cart(p[0], p[1])); }
  function view(center, kk = k) { stopMotion(); rot = [-center[0], -center[1], 0]; k = clampK(kk); changed(); }
  return { open, close, setData, destroy, project, view,
    rotation: () => rot.slice(), zoom: () => k,
    resetStats: () => { samples = []; intervals = []; stats.frames = 0; stats.total = 0; },
    stats: () => {
      const w = windowStats();
      return { frameMs: stats.frameMs, frames: stats.frames, avgMs: stats.frames ? stats.total / stats.frames : 0,
        p95Ms: w.p95, p95: w.p95, maxMs: w.max, windowAvgMs: w.avg, fps: w.fps, gapAvgMs: w.gapAvg, gapP95Ms: w.gapP95,
        mode: showing === 'fast' ? 'light' : 'full', scale: showing === 'fast' ? fastScale : dpr, fastScale,
        samples: samples.map((x) => ({ ms: x.ms, light: x.light })) };
    } };
}
