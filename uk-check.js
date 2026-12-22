// Checking a typed answer for the United Kingdom's counties. No browser APIs, so Node can test it.
// An ES module, like us-check.js: the page loads it with import('./uk-check.js').
//
// gradeGB(raw, unit, units) -> { ok, other, msg?, near?, close?, ambiguous?, candidates? }
//   units is the list of units; unit is the one being asked. Each record has (only en is needed):
//   c ('KEN'), en ('Kent'), vi (Vietnamese name or null), alt (array of extra accepted names: old
//   abbreviations such as Hants and Oxon, Welsh, Gaelic, Irish and Cornish names, other usual forms).
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo or two letters swapped (answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//   ambiguous  = the answer is the shared part of several units' names (Yorkshire, Sussex, Glamorgan,
//                Lothian, Ayrshire, Lanarkshire, Dunbartonshire): not ok, other null; candidates = those
//                units; close = true when `unit` is one of them (the page shows msg)
//
// What counts (case, diacritics, apostrophes, periods, commas, hyphens and spaces are ignored; & = and):
//   names      the English name, the vi name and every alt.
//   wrappers   County …, Co. …, … County, The …, City of …, … Council: the rest must still name the unit.
//   N/S/E/W    N., S., E., W. for North, South, East, West (N Yorks, E Sussex, W Lothian).
//   cities     a few cities that are not units get a note naming their county (Cardiff, Belfast, York…).
//   typos      one letter wrong, missing, extra, or two neighbours swapped, on names of 6+ letters, when exactly
//              one unit is that close.

// ---------- keys ----------
export function key(s) {
  return String(s ?? '').normalize('NFKC').toLowerCase().replace(/&/g, 'and').replace(/đ/g, 'd').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
}

// Shared parts of names: a hint naming the units, by code.
const SHARED = {
  yorkshire: ['NYK', 'WYK', 'SYK', 'ERY'], sussex: ['ESX', 'WSX'], glamorgan: ['MGM', 'SGM', 'WGM'],
  lothian: ['ELN', 'MLN', 'WLN'], ayrshire: ['EAY', 'NAY', 'SAY'], lanarkshire: ['NLK', 'SLK'],
  dunbartonshire: ['EDU', 'WDU'], riding: ['ERY'],
};
// Names that are not units: a note, or null for nothing.
const NOT_A_UNIT = {
  cardiff: 'Cardiff is a city. Its county is South Glamorgan.',
  caerdydd: 'Caerdydd (Cardiff) is a city. Its county is South Glamorgan.',
  belfast: 'Belfast is a city, mostly in County Antrim; its south-east is in County Down.',
  york: 'York is a city in North Yorkshire.',
  birmingham: 'Birmingham is a city in the West Midlands county.',
  leeds: 'Leeds is a city in West Yorkshire.', sheffield: 'Sheffield is a city in South Yorkshire.',
  liverpool: 'Liverpool is a city in Merseyside.', newcastle: 'Newcastle upon Tyne is a city in Tyne and Wear.',
  newcastleupontyne: 'Newcastle upon Tyne is a city in Tyne and Wear.',
  swansea: 'Swansea is a city. Its county is West Glamorgan.',
  cumberland: 'Cumberland is now part of Cumbria.', westmorland: 'Westmorland is now part of Cumbria.',
  middlesex: 'Middlesex was abolished in 1965; most of it is now in Greater London.',
  humberside: 'Humberside was abolished in 1996: the East Riding of Yorkshire and northern Lincolnshire.',
  avon: 'Avon was abolished in 1996: Bristol, and parts of Gloucestershire and Somerset.',
  cleveland: 'Cleveland was abolished in 1996: split between County Durham and North Yorkshire.',
  england: null, wales: null, scotland: null, northernireland: null, ireland: null, unitedkingdom: null, britain: null,
};
const PREFIX = ['countyof', 'county', 'cityof', 'co', 'the'];
const SUFFIX = ['councilarea', 'council', 'county'];

const list = (a) => (Array.isArray(a) ? a : a ? [a] : []);

// ---------- index ----------
// names: key -> Map(unit -> rank) (0 the English or Vietnamese name, 1 an alt or short form, 2 a shared part).
const CACHE = new WeakMap();
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const names = new Map();
  const fuzzy = new Map();
  const put = (k, u, r) => {
    if (!k || k.length < 2) return;
    const e = names.get(k) || new Map();
    if (!e.has(u) || e.get(u) > r) e.set(u, r);
    names.set(k, e);
    if (r <= 1 && k.length >= 5 && /[aeiouy]/.test(k)) fuzzy.set(k, e);
  };
  const byCode = new Map();
  for (const u of units) {
    if (!u || typeof u !== 'object') continue;
    byCode.set(String(u.c ?? '').replace(/^gb/, '').toUpperCase(), u);
    for (const n of [u.en, u.vi]) put(key(n), u, 0);
    for (const n of list(u.alt)) put(key(n), u, 1);
    // N. Yorkshire, E. Sussex, W. Lothian, S. Glamorgan
    const m = /^(north|south|east|west)\s+(.+)$/i.exec(String(u.en ?? '').trim());
    if (m) put(m[1][0].toLowerCase() + key(m[2]), u, 1);
    // City of Edinburgh / Aberdeen City / Dundee City: the city's name alone
    const c1 = /^city of\s+(.+)$/i.exec(String(u.en ?? '').trim()), c2 = /^(.+?)\s+city$/i.exec(String(u.en ?? '').trim());
    if (c1) put(key(c1[1]), u, 1);
    if (c2) put(key(c2[1]), u, 1);
    // Orkney Islands / Shetland Islands: the plain name
    const isl = /^(.+?)\s+islands$/i.exec(String(u.en ?? '').trim());
    if (isl) put(key(isl[1]), u, 1);
  }
  for (const [k, cs] of Object.entries(SHARED)) {
    const us = cs.map((c) => byCode.get(c)).filter(Boolean);
    if (us.length >= 2 && !names.has(k)) for (const u of us) put(k, u, 2);
  }
  ix = { names, fuzzy };
  CACHE.set(units, ix);
  return ix;
}

function pick(entry) {
  if (!entry) return null;
  let best = Infinity;
  let us = [];
  for (const [u, r] of entry) {
    if (r < best) { best = r; us = [u]; } else if (r === best) us.push(u);
  }
  if (!us.length) return null;
  return us.length === 1 ? { unit: us[0] } : { ambiguous: us };
}

// Up to two wrapper words off either end -> the keys left, least stripped first.
function strip(k) {
  const out = [];
  let cur = k;
  for (let n = 0; n < 3; n++) {
    let hit = false;
    for (const w of PREFIX) if (cur.length >= w.length + 3 && cur.startsWith(w)) { cur = cur.slice(w.length); hit = true; break; }
    if (!hit) for (const w of SUFFIX) if (cur.length >= w.length + 3 && cur.endsWith(w)) { cur = cur.slice(0, -w.length); hit = true; break; }
    if (!hit) break;
    out.push(cur);
  }
  return out;
}

function lev(a, b) {
  const m = a.length, n = b.length;
  if (Math.abs(m - n) > 1) return 2;
  const dp = Array.from({ length: m + 1 }, (_, i) => [i]);
  for (let j = 1; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++) {
    dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
    if (i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1]) dp[i][j] = Math.min(dp[i][j], dp[i - 2][j - 2] + 1);
  }
  return dp[m][n];
}

// Which unit the answer names: { unit, near? } | { ambiguous: [units] } | { none: msg|null } | null.
export function findGB(raw, units) {
  const t = String(raw ?? '').normalize('NFKC').trim();
  if (!t || !Array.isArray(units)) return null;
  const { names, fuzzy } = index(units);
  const k = key(t);
  if (!k) return null;
  const h = pick(names.get(k));
  if (h) return h;
  if (k in NOT_A_UNIT) return { none: NOT_A_UNIT[k] };
  const bases = strip(k);
  for (const b of bases) {
    const hb = pick(names.get(b));
    if (hb) return hb;
    if (b in NOT_A_UNIT) return { none: NOT_A_UNIT[b] };
  }
  const close = new Set();
  for (const x of [k, ...bases]) {
    if (x.length < 6) continue;
    for (const [fk, e] of fuzzy) if (lev(x, fk) <= 1) { const p = pick(e); if (p?.unit) close.add(p.unit); }
  }
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

export function gradeGB(raw, unit, units) {
  const f = findGB(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.none !== undefined) return f.none ? { ok: false, other: null, msg: f.none } : { ok: false, other: null };
  if (f.ambiguous) {
    const names = f.ambiguous.map((u) => u.en);
    const n = ['', '', 'Two', 'Three', 'Four'][names.length] || String(names.length);
    return { ok: false, other: null, ambiguous: true, candidates: f.ambiguous, close: f.ambiguous.includes(unit),
      msg: `${n} counties share that name: ${names.slice(0, -1).join(', ')} or ${names[names.length - 1]}?` };
  }
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${unit.en}` }
      : { ok: false, other: f.unit, near: true };
  }
  if (f.unit === unit) return { ok: true, other: null };
  return { ok: false, other: f.unit };
}
