// Checking a typed answer for Singapore's 55 planning areas. No browser APIs, so Node can test it.
// An ES module, like ie-check.js (which it follows): the page loads it with import('./sg-check.js').
//
// gradeSG(raw, unit, units) -> { ok, other, msg?, near? }
//   units is the list of units; unit is the one being asked. Each record has (only en is needed):
//   c ('AM'), en ('Ang Mo Kio'), zh ('宏茂桥'), py ('Hóngmàoqiáo'), alt (other accepted names: 'AMK', 'Bt Timah').
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo or two letters swapped (answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//
// What counts (case, accents, tone marks, apostrophes, hyphens and spaces are ignored, so Angmokio and
// Ang Mo Kio are the same):
//   names      the English name, every alt, the Chinese name (simplified or traditional characters) and its
//              pinyin with or without tones; Bt and Sg/Sungai are read as Bukit and Sungei.
//   wrappers   … Planning Area, … New Town, … Town, … Estate: the rest must still name the unit.
//   shared     Jurong, Marina, Bukit, Catchment, Islands alone ask which one you mean.
//   elsewhere  well-known places inside an area (Sentosa, Pulau Ubin, Chinatown) get a note.
//   typos      one letter wrong, missing, extra, or two neighbours swapped, on names of 6+ letters, when exactly
//              one unit is that close.

// ---------- keys ----------
export function key(s) {
  return String(s ?? '').normalize('NFKC').toLowerCase().replace(/&/g, 'and').replace(/đ/g, 'd').normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
}
// Traditional characters that Singapore's simplified names use, and their simplified forms.
const TRAD = { 橋: '桥', 後: '后', 東: '东', 紅: '红', 烏: '乌', 節: '节', 灣: '湾', 區: '区', 島: '岛', 濱: '滨', 萬: '万', 禮: '礼',
  蘭: '兰', 義: '义', 順: '顺', 實: '实', 龍: '龙', 達: '达', 馬: '马', 紐: '纽', 頓: '顿', 諾: '诺', 維: '维', 歐: '欧', 鎮: '镇',
  峽: '峡', 窯: '窑', 雙: '双', 驅: '驱', 讓: '让', 鵝: '鹅', 崗: '岗', 籠: '笼', 館: '馆', 裏: '里', 裡: '里', 陸: '陆', 聖: '圣' };
export function zkey(s) {
  return [...String(s ?? '').normalize('NFKC')].map((ch) => TRAD[ch] || ch).join('').replace(/[\s·・,，.。'’-]/g, '');
}
const isHan = (s) => /[\u3400-\u9fff]/.test(s);

// Shared parts of names: alone, they ask which unit is meant.
const SHARED = { jurong: ['JE', 'JW'], marina: ['ME', 'MS'], bukit: ['BM', 'BT', 'BK', 'BP'], catchment: ['CC', 'WC'],
  watercatchment: ['CC', 'WC'], islands: ['SI', 'NE', 'WI'], changi: [], 裕廊: ['JE', 'JW'], 滨海: ['ME', 'MS'], 武吉: ['BM', 'BT', 'BK', 'BP'] };
// Names that are not units: a note, or null for nothing.
const NOT_A_UNIT = {
  sentosa: 'Sentosa is in the Southern Islands planning area.', pulauubin: 'Pulau Ubin is in the North-Eastern Islands planning area.',
  ubin: 'Pulau Ubin is in the North-Eastern Islands planning area.', pulautekong: 'Pulau Tekong is in the North-Eastern Islands planning area.',
  tekong: 'Pulau Tekong is in the North-Eastern Islands planning area.', jurongisland: 'Jurong Island is in the Western Islands planning area.',
  changiairport: 'Changi Airport is in the Changi planning area.', botanicgardens: 'The Botanic Gardens are in Tanglin.',
  rafflesplace: 'Raffles Place is in the Downtown Core.', chinatown: 'Chinatown is in the Outram planning area.',
  littleindia: 'Little India is in the Rochor planning area.', johorbahru: 'Johor Bahru is in Malaysia, across the Strait of Johor.',
  johor: 'Johor is a state of Malaysia, across the Strait of Johor.', batam: 'Batam is an island of Indonesia, south of Singapore.',
  singapore: null, xingapo: null, tangiaba: null, central: null, east: null, north: null, northeast: null, west: null,
};
const PREFIX = ['the'];
const SUFFIX = ['planningarea', 'newtown', 'town', 'estate', 'area'];
const list = (a) => (Array.isArray(a) ? a : a ? [a] : []);
// Bt Merah, Sg Kadut, Sungai Kadut: the usual short forms of Bukit and Sungei.
const expand = (k) => [k, k.replace(/^bt(?=[a-z]{3})/, 'bukit'), k.replace(/^(sg|sungai)(?=kadut)/, 'sungei')].filter((x, i, a) => a.indexOf(x) === i);

// ---------- index ----------
// names: key -> Map(unit -> rank) (0 the English name, Chinese or pinyin, 1 an alt, 2 a shared part).
const CACHE = new WeakMap();
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const names = new Map();
  const fuzzy = new Map();
  const put = (k, u, r, fz = true) => {
    if (!k || (k.length < 2 && !isHan(k))) return;
    const e = names.get(k) || new Map();
    if (!e.has(u) || e.get(u) > r) e.set(u, r);
    names.set(k, e);
    if (fz && r <= 1 && k.length >= 5 && /[aeiouy]/.test(k)) fuzzy.set(k, e);
  };
  const byCode = new Map();
  for (const u of units) {
    if (!u || typeof u !== 'object') continue;
    byCode.set(String(u.c ?? '').replace(/^sg/, '').toUpperCase(), u);
    put(key(u.en), u, 0);
    put(zkey(u.zh), u, 0, false);
    put(key(u.py), u, 0);
    for (const n of list(u.alt)) put(isHan(n) ? zkey(n) : key(n), u, 1);
  }
  for (const [k, cs] of Object.entries(SHARED)) {
    const us = cs.map((c) => byCode.get(c)).filter(Boolean);
    if (us.length >= 2 && !names.has(k)) for (const u of us) put(k, u, 2, false);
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
  for (let n = 0; n < 2; n++) {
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
export function findSG(raw, units) {
  const t = String(raw ?? '').normalize('NFKC').trim();
  if (!t || !Array.isArray(units)) return null;
  const { names, fuzzy } = index(units);
  if (isHan(t)) {
    const z = zkey(t);
    const h = pick(names.get(z));
    if (h) return h;
    for (const w of ['规划区', '新镇', '镇']) if (z.endsWith(w)) { const hb = pick(names.get(z.slice(0, -w.length))); if (hb) return hb; }
    return null;
  }
  const k0 = key(t);
  if (!k0) return null;
  for (const k of expand(k0)) {
    const h = pick(names.get(k));
    if (h) return h;
  }
  if (k0 in NOT_A_UNIT) return { none: NOT_A_UNIT[k0] };
  const bases = expand(k0).flatMap(strip);
  for (const b of bases) {
    for (const x of expand(b)) { const hb = pick(names.get(x)); if (hb) return hb; }
    if (b in NOT_A_UNIT) return { none: NOT_A_UNIT[b] };
  }
  const close = new Set();
  for (const x of [...expand(k0), ...bases]) {
    if (x.length < 6) continue;
    for (const [fk, e] of fuzzy) if (lev(x, fk) <= 1) { const p = pick(e); if (p?.unit) close.add(p.unit); }
  }
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

export function gradeSG(raw, unit, units) {
  const f = findSG(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.none !== undefined) return f.none ? { ok: false, other: null, msg: f.none } : { ok: false, other: null };
  if (f.ambiguous) {
    const names = f.ambiguous.map((u) => u.en);
    const n = ['', '', 'Two', 'Three', 'Four'][names.length] || String(names.length);
    return { ok: false, other: null, ambiguous: true, candidates: f.ambiguous, close: f.ambiguous.includes(unit),
      msg: `${n} planning areas share that name: ${names.slice(0, -1).join(', ')} or ${names[names.length - 1]}?` };
  }
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${unit.en}` }
      : { ok: false, other: f.unit, near: true };
  }
  if (f.unit === unit) return { ok: true, other: null };
  return { ok: false, other: f.unit };
}
