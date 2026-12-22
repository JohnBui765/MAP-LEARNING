// Checking a typed answer for the Republic of Ireland's counties. No browser APIs, so Node can test it.
// An ES module, like uk-check.js (which it follows): the page loads it with import('./ie-check.js').
//
// gradeIE(raw, unit, units) -> { ok, other, msg?, near? }
//   units is the list of units; unit is the one being asked. Each record has (only en is needed):
//   c ('COR'), en ('Cork'), ga (Irish name), reg (vehicle registration mark: 'C', 'KY'), alt (other
//   accepted names: Queen's County, King's County, North Tipperary …).
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo or two letters swapped (answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//
// What counts (case, fadas and other accents, apostrophes, periods, hyphens and spaces are ignored):
//   names      the English name, the Irish name (with or without a leading An), every alt, and the
//              registration mark (D, C, KY), as with the US postal codes.
//   wrappers   County …, Co. …, Contae …, … County, The …: the rest must still name the unit.
//   elsewhere  Northern Ireland's six counties, towns and the four councils of Dublin get a note.
//   typos      one letter wrong, missing, extra, or two neighbours swapped, on names of 6+ letters, when exactly
//              one unit is that close.

// ---------- keys ----------
export function key(s) {
  return String(s ?? '').normalize('NFKC').toLowerCase().replace(/&/g, 'and').replace(/đ/g, 'd').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
}

// Shared parts of names: none among Ireland's counties.
const SHARED = {};
// Names that are not units: a note, or null for nothing.
const NI = 'is in Northern Ireland, part of the United Kingdom: switch the country to the UK for it.';
const NOT_A_UNIT = {
  antrim: `Antrim ${NI}`, armagh: `Armagh ${NI}`, down: `Down ${NI}`, fermanagh: `Fermanagh ${NI}`, tyrone: `Tyrone ${NI}`,
  londonderry: `Londonderry ${NI}`, derry: `Derry ${NI}`, belfast: `Belfast ${NI}`,
  fingal: 'Fingal is one of the four council areas of County Dublin.', southdublin: 'South Dublin is one of the four council areas of County Dublin.',
  dunlaoghairerathdown: 'Dún Laoghaire–Rathdown is one of the four council areas of County Dublin.', dunlaoghaire: 'Dún Laoghaire is a town in County Dublin.',
  athlone: 'Athlone is a town in County Westmeath.', drogheda: 'Drogheda is a town in County Louth.', dundalk: 'Dundalk is the county town of Louth.',
  bray: 'Bray is a town in County Wicklow.', navan: 'Navan is the county town of Meath.', ennis: 'Ennis is the county town of Clare.',
  tralee: 'Tralee is the county town of Kerry.', killarney: 'Killarney is a town in County Kerry.', letterkenny: 'Letterkenny is a town in County Donegal.',
  lifford: 'Lifford is the county town of Donegal.', naas: 'Naas is the county town of Kildare.', newbridge: 'Newbridge is a town in County Kildare.',
  portlaoise: 'Portlaoise is the county town of Laois.', tullamore: 'Tullamore is the county town of Offaly.', mullingar: 'Mullingar is the county town of Westmeath.',
  castlebar: 'Castlebar is the county town of Mayo.', clonmel: 'Clonmel is the county town of Tipperary.', nenagh: 'Nenagh is a town in County Tipperary.',
  carrickonshannon: 'Carrick-on-Shannon is the county town of Leitrim.', swords: 'Swords is a town in County Dublin.', ballina: 'Ballina is a town in County Mayo.',
  connemara: 'Connemara is a region of County Galway.', burren: 'The Burren is a region of County Clare.', theburren: 'The Burren is a region of County Clare.',
  leinster: null, munster: null, connacht: null, connaught: null, ulster: null, ireland: null, eire: null, northernireland: null, unitedkingdom: null,
};
const PREFIX = ['countyof', 'county', 'contae', 'co', 'the'];
const SUFFIX = ['countycouncil', 'council', 'county'];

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
    byCode.set(String(u.c ?? '').replace(/^ie/, '').toUpperCase(), u);
    for (const n of [u.en, u.ga]) put(key(n), u, 0);
    for (const n of list(u.alt)) put(key(n), u, 1);
    // An Clár, An Mhí, An Cabhán: the Irish name without its article
    const an = /^an\s+(.+)$/i.exec(String(u.ga ?? '').trim());
    if (an) put(key(an[1]), u, 1);
    // the registration mark, one or two letters (C, D, KY): taken exactly, never as a typo
    const rg = key(u.reg);
    if (rg) { const e = names.get(rg) || new Map(); e.set(u, 1); names.set(rg, e); }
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
export function findIE(raw, units) {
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

export function gradeIE(raw, unit, units) {
  const f = findIE(raw, units);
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
