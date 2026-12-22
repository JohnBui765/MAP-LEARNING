// Checking a typed answer for the states of the United States. No browser APIs, so Node can test it.
// An ES module, like ru-check.js: the page loads it with import('./us-check.js').
//
// gradeUS(raw, unit, units) -> { ok, other, msg?, near?, close?, ambiguous?, candidates? }
//   units is the list of units; unit is the one being asked. Each record has (only en is needed):
//   c (FIPS code: '06'), usps ('CA'), en ('California'), vi (Vietnamese name or null: Hạ Uy Di, Nữu Ước,
//   Hoa Thịnh Đốn), alt (array of extra accepted names) and type ('state' | 'commonwealth' | 'district').
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo or two letters swapped (Latin answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//   ambiguous  = the answer is half of two units' names (Carolina, Dakota): not ok, other null;
//                candidates = those units; close = true when `unit` is one of them (the page shows msg)
//
// What counts (case, diacritics, apostrophes, periods, commas, hyphens and spaces are ignored):
//   names      the English name, the vi name (with or without diacritics) and every alt.
//   codes      the two-letter USPS code (ca, CA, C.A.), only as the whole answer and never with a typo.
//   abbrevs    the traditional ones (Ala., Calif., Mass., N.Mex., Penna., W.Va., Wis. / Wisc. …), and
//              N. / S. / W. for North / South / West (N. Carolina, S. Dakota, W. Virginia).
//   wrappers   State of …, The State of …, Commonwealth of …, … State (New York State, Washington State),
//              Vietnamese Bang … / Tiểu bang …; the rest must still name the unit.
//   DC         District of Columbia, Washington DC, Washington, D.C., D.C., DC, Hoa Thịnh Đốn — added for the
//              unit whose usps is DC (or type 'district') whatever the table lists. Plain Washington is the
//              state: asked DC, it is not ok (other = the state) and msg says so; the other way round too.
//   halves     Carolina and Dakota alone are ambiguous (a hint, not a grade); Jersey, Hampshire, York and
//              Mexico alone name nothing (Mexico gets a note: it is a country). Virginia is only Virginia.
//   typos      one letter wrong, missing, extra, or two neighbours swapped, on names of 6+ letters, when exactly
//              one unit is that close (the name itself may be 5 letters: Texass; Kansas and Arkansas, Iowa and Ohio never meet).

// ---------- keys ----------
// Letters only, lower case, no diacritics (đ = d): the form every name and answer is compared in.
export function key(s) {
  return String(s ?? '').normalize('NFKC').toLowerCase().replace(/đ/g, 'd').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
}

// Traditional (AP / GPO) abbreviations, by USPS code. Typed with or without the periods.
const ABBR = {
  AL: ['Ala.'], AZ: ['Ariz.'], AR: ['Ark.'], CA: ['Calif.', 'Cal.'], CO: ['Colo.', 'Col.'], CT: ['Conn.'], DE: ['Del.'],
  FL: ['Fla.'], GA: ['Ga.'], IL: ['Ill.'], IN: ['Ind.'], KS: ['Kan.', 'Kans.'], KY: ['Ky.'], LA: ['La.'], MD: ['Md.'],
  MA: ['Mass.'], MI: ['Mich.'], MN: ['Minn.'], MS: ['Miss.'], MO: ['Mo.'], MT: ['Mont.'], NE: ['Neb.', 'Nebr.'],
  NV: ['Nev.'], NH: ['N.H.'], NJ: ['N.J.'], NM: ['N.M.', 'N.Mex.'], NY: ['N.Y.'], NC: ['N.C.'], ND: ['N.D.', 'N.Dak.'],
  OK: ['Okla.'], OR: ['Ore.', 'Oreg.'], PA: ['Pa.', 'Penn.', 'Penna.'], RI: ['R.I.'], SC: ['S.C.'], SD: ['S.D.', 'S.Dak.'],
  TN: ['Tenn.'], TX: ['Tex.'], VT: ['Vt.'], VA: ['Va.'], WA: ['Wash.'], WV: ['W.Va.', 'W.Virg.'], WI: ['Wis.', 'Wisc.'],
  WY: ['Wyo.'], DC: ['D.C.'],
};
const DC_NAMES = ['District of Columbia', 'Washington DC', 'Washington, D.C.', 'Washington District of Columbia',
  'Washington D.C. City', 'Hoa Thịnh Đốn'];
// Halves of two-word names that name two units: a hint. Halves that name none on their own: a note or nothing.
const HALVES = { carolina: ['NC', 'SC'], dakota: ['ND', 'SD'] };
const NOT_A_STATE = { mexico: 'Mexico is a country. The state is New Mexico.', jersey: null, hampshire: null, york: null, newyorkcity: null };
// Words that may wrap a name, as keys. Longest first, so 'thestateof' goes before 'stateof'.
const PREFIX = ['thecommonwealthof', 'commonwealthof', 'thestateof', 'stateof', 'tieubang', 'bang', 'the'];
const SUFFIX = ['commonwealth', 'state'];

const list = (a) => (Array.isArray(a) ? a : a ? [a] : []);
const isDC = (u) => String(u.usps ?? '').toUpperCase() === 'DC' || u.type === 'district';

// ---------- index ----------
// names: key -> Map(unit -> rank) (0 the English or Vietnamese name, 1 an alt or abbreviation, 2 a half that
// names two units): a key goes to the units of its best rank, so an alt never takes another unit's own name
// (a table listing Washington among DC's alts still leaves plain Washington to the state).
// codes: two-letter key -> unit; fuzzy: name and alt keys a typo may reach (5+ letters; the answer needs 6+).
const CACHE = new WeakMap();
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const names = new Map();
  const codes = new Map();
  const fuzzy = new Map();
  const put = (k, u, r) => {
    if (!k || k.length < 2) return;
    const e = names.get(k) || new Map();
    if (!e.has(u) || e.get(u) > r) e.set(u, r);
    names.set(k, e);
    if (r <= 1 && k.length >= 5 && /[aeiou]/.test(k)) fuzzy.set(k, e);
  };
  const byCode = new Map();
  for (const u of units) {
    if (!u || typeof u !== 'object') continue;
    const code = String(u.usps ?? '').toUpperCase();
    if (/^[A-Z]{2}$/.test(code)) { codes.set(code.toLowerCase(), u); byCode.set(code, u); }
    for (const n of [u.en, u.vi]) put(key(n), u, 0);
    for (const n of [...list(u.alt), ...(isDC(u) ? DC_NAMES : [])]) put(key(n), u, 1);
    // N. Carolina, S. Dakota, W. Virginia
    const m = /^(north|south|west)\s+(.+)$/i.exec(String(u.en ?? '').trim());
    if (m) put(m[1][0].toLowerCase() + key(m[2]), u, 1);
    for (const a of ABBR[code] || []) put(key(a), u, 1);
  }
  for (const [k, cs] of Object.entries(HALVES)) {
    const us = cs.map((c) => byCode.get(c)).filter(Boolean);
    if (us.length === 2 && !names.has(k)) for (const u of us) put(k, u, 2);
  }
  ix = { names, codes, fuzzy };
  CACHE.set(units, ix);
  return ix;
}

// The units an index entry names: { unit } | { ambiguous } | null.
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

// Up to two wrapper words off either end -> the keys left, longest (least stripped) first.
function strip(k) {
  const out = [];
  let cur = k;
  for (let n = 0; n < 3; n++) {
    let hit = false;
    for (const w of PREFIX) if (cur.length >= w.length + 2 && cur.startsWith(w)) { cur = cur.slice(w.length); hit = true; break; }
    if (!hit) for (const w of SUFFIX) if (cur.length >= w.length + 2 && cur.endsWith(w)) { cur = cur.slice(0, -w.length); hit = true; break; }
    if (!hit) break;
    out.push(cur);
  }
  return out;
}

// Edit distance capped at 2, with two neighbours swapped counting as one.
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
export function findUS(raw, units) {
  const t = String(raw ?? '').normalize('NFKC').trim();
  if (!t || !Array.isArray(units)) return null;
  const { names, codes, fuzzy } = index(units);
  const k = key(t);
  if (!k) return null;
  // A code is the whole answer: two letters, with only spaces or periods around them.
  if (k.length === 2) {
    if (/^[\s.]*[a-z][\s.]*[a-z][\s.]*$/i.test(t) && codes.has(k)) return { unit: codes.get(k) };
    const h = pick(names.get(k));
    return h || null;
  }
  const h = pick(names.get(k));
  if (h) return h;
  if (k in NOT_A_STATE) return { none: NOT_A_STATE[k] };
  const bases = strip(k);
  for (const b of bases) {
    const hb = pick(names.get(b)) || (b.length === 2 && codes.has(b) ? { unit: codes.get(b) } : null);
    if (hb) return hb;
    if (b in NOT_A_STATE) return { none: NOT_A_STATE[b] };
  }
  // One typo on 6+ letters, when one unit alone is that close.
  const close = new Set();
  for (const x of [k, ...bases]) {
    if (x.length < 6) continue;
    for (const [fk, e] of fuzzy) if (lev(x, fk) <= 1) { const p = pick(e); if (p?.unit) close.add(p.unit); }
  }
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

const label = (u) => (isDC(u) ? 'Washington, D.C.' : u.en || u.usps || '');

export function gradeUS(raw, unit, units) {
  const f = findUS(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.none !== undefined) return f.none ? { ok: false, other: null, msg: f.none } : { ok: false, other: null };
  if (f.ambiguous) {
    const names = f.ambiguous.map(label).join(' or ');
    return { ok: false, other: null, ambiguous: true, candidates: f.ambiguous, close: f.ambiguous.includes(unit),
      msg: `Two states share that name: ${names}?` };
  }
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${label(unit)}` }
      : { ok: false, other: f.unit, near: true };
  }
  if (f.unit === unit) return { ok: true, other: null };
  const r = { ok: false, other: f.unit };
  if (unit && isDC(unit) && String(f.unit.usps).toUpperCase() === 'WA') r.msg = 'That is Washington State. The capital is Washington, D.C.';
  else if (unit && String(unit.usps).toUpperCase() === 'WA' && isDC(f.unit)) r.msg = 'That is the capital, Washington, D.C. The state is plain Washington.';
  return r;
}
