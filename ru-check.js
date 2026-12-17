// Checking a typed answer for Russia's federal subjects. No browser APIs, so Node can test it.
// An ES module, like kr-check.js: the page loads it with import('./ru-check.js').
//
// gradeRU(raw, unit, units) -> { ok, other, msg?, near?, close?, ambiguous?, candidates? }
//   units is the list of subjects; unit is the one being asked. Each record has (only ru or en is needed):
//   ru (full Russian name: Республика Саха (Якутия), Московская область, Москва), rs (short Russian
//   name: Якутия, Московская), en (Sakha Republic, Moscow Oblast, Moscow), alt (array of extra accepted
//   names, in any script), type ('republic' | 'krai' | 'oblast' | 'federal city' | 'autonomous oblast' |
//   'autonomous okrug') and vi (Vietnamese name or null: Mát-xcơ-va).
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo or two letters swapped (Latin answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//   ambiguous  = the answer is a name two units share (Altai: the Republic and the Krai): not ok, other null;
//                candidates = those units; close = true when `unit` is one of them (the page shows msg)
//
// What counts:
//   Cyrillic  the full name or the short one, any case, ё = е, spaces/hyphens/dashes/brackets ignored;
//             with or without a type word before or after (республика, область, обл., край, автономный
//             округ, автономная область, АО, город, г.); each part of a name with a dash or brackets
//             (Югра, Кузбасс, Алания, Якутия). Latin look-alike letters typed among Cyrillic are read as Cyrillic.
//   Latin     BGN/PCGN, ISO 9 and the scientific system (Čeljabinsk, Jakutija, Hakasija), simple ASCII
//             (Chelyabinsk, Cheliabinsk), English names and alternatives: case, diacritics, apostrophes,
//             soft and hard signs, hyphens and spaces ignored; kh = h = x, ts = tz = c, shch = sch = šč,
//             zh = ž, ch = č, sh = š; y = j = i (so ya = ja = ia, yu = ju = iu, -skiy = -sky = -skij = -skii);
//             ye = e at the start and after a vowel (Yevreyskaya, Adygeya = Adygea); w = v; doubled
//             letters single; Saint / Sankt = St. A type word before or after, in English, Russian or
//             Vietnamese (Oblast, Region, Province, Krai, Kray, Territory, Republic, Republic of,
//             Respublika, Autonomous Okrug, AO, City, Gorod (before the name only: Belgorod), Tỉnh, Thành phố …)
//             must fit the unit's type: Moscow Region is the oblast, Moscow City the city, Republic of Altai the
//             republic. A typed name in parts (Kemerovo Oblast — Kuzbass) counts when its parts agree.
//   Vietnamese the unit's vi name, with or without diacritics.
//   Look-alikes: the plain name goes to the unit whose own name it is (Moscow is the city, Leningrad the
//   oblast); a name that is equally both units' (Altai, Altay, Altaj) is ambiguous: a hint, not ok.

const CYR = /[\u0400-\u04ff]/;
const LATIN = /[a-z]/i;

// ---------- Cyrillic -> BGN/PCGN ----------
const BGN = {
  а: 'a', б: 'b', в: 'v', г: 'g', д: 'd', е: 'e', ё: 'ë', ж: 'zh', з: 'z', и: 'i', й: 'y', к: 'k', л: 'l', м: 'm',
  н: 'n', о: 'o', п: 'p', р: 'r', с: 's', т: 't', у: 'u', ф: 'f', х: 'kh', ц: 'ts', ч: 'ch', ш: 'sh', щ: 'shch',
  ъ: '', ы: 'y', ь: '', э: 'e', ю: 'yu', я: 'ya',
  // the few non-Russian letters that turn up in Cyrillic names of the republics' peoples
  і: 'i', ї: 'yi', є: 'ye', ґ: 'g', ў: 'w', ә: 'ä', ө: 'ö', ү: 'ü', ң: 'ng', һ: 'h', ҫ: 's',
};
const VOWELS_CY = 'аеёиоуыэюяіїє';

// Cyrillic -> BGN/PCGN (the system English-language maps use): е and ё are ye / yë at the start of a word
// and after a vowel, й, ъ or ь; the soft and hard signs are left out, or with { signs: true } written ʹ ʺ.
// Anything not Cyrillic is kept. The first letter keeps the source's case (Щ -> Shch).
export function romanize(cyr, opts = {}) {
  const s = String(cyr ?? '').normalize('NFC');
  let out = '';
  let prev = '';
  for (const ch of s) {
    const lo = ch.toLowerCase();
    let r = BGN[lo];
    if (r === undefined) { out += ch; prev = ''; continue; }
    if (lo === 'е' || lo === 'ё') {
      const yat = !prev || VOWELS_CY.includes(prev) || 'йъь'.includes(prev);
      r = yat ? (lo === 'е' ? 'ye' : 'yë') : r;
    }
    if (lo === 'ь' && opts.signs) r = 'ʹ';
    if (lo === 'ъ' && opts.signs) r = 'ʺ';
    if (ch !== lo && r) r = r[0].toUpperCase() + r.slice(1);
    out += r;
    prev = lo;
  }
  return out;
}

// ---------- Latin ----------
// Letters of other systems spelled out before diacritics are dropped (ISO 9, scientific, GOST).
const LETTER = {
  č: 'ch', ĉ: 'ch', š: 'sh', ŝ: 'shch', ž: 'zh', ẑ: 'zh', ë: 'e', è: 'e', é: 'e', ê: 'e', û: 'yu', â: 'ya',
  ŭ: 'u', ĭ: 'y', ȳ: 'y', ý: 'y', ʹ: '', ʺ: '', "'": '', '’': '', '‘': '', 'ʼ': '', '`': '', '"': '', đ: 'd',
};
const plain = (s) => String(s ?? '').normalize('NFKC').toLowerCase().replace(/đ/g, 'd').normalize('NFD').replace(/[\u0300-\u036f]/g, '');

// Typed letters (or Cyrillic) -> one canonical spelling, so BGN, ISO 9, scientific and loose spellings meet.
// The result is only for comparing: upper-case letters in it stand for ч ш щ ж.
export function canon(text, { iso = true } = {}) {
  let s = String(text ?? '').normalize('NFKC');
  if (CYR.test(s)) s = romanize(cyrFix(s));
  s = s.toLowerCase();
  if (iso) s = [...s].map((c) => LETTER[c] ?? c).join('');
  // word by word, so a doubled letter across two words stays (Krasnoyarsk Krai is not Krasnoyarskrai)
  return plain(s).split(/[\s\-‐‑–—.,;:()/\\]+/).map(canonWord).join('');
}
function canonWord(w) {
  let s = w.replace(/[^a-z]/g, '');
  s = s.replace(/^(saint|sankt)$/, 'st');
  s = s.replace(/shch|sch/g, 'W').replace(/zh/g, 'Z').replace(/kh/g, 'x').replace(/ch/g, 'C').replace(/sh/g, 'S')
    .replace(/ts|tz/g, 'c').replace(/h/g, 'x').replace(/w/g, 'v').replace(/[yj]/g, 'i');
  s = s.replace(/([a-zA-Z])\1+/g, '$1');
  s = s.replace(/ie/g, 'e').replace(/([aeiou])i(?=[aeiou])/g, '$1');
  return s.replace(/([a-zA-Z])\1+/g, '$1');
}
// A second reading of Latin text: every diacritic simply dropped (Vietnamese â is a, not ISO 9's я).
const canonPlain = (t) => canon(plain(t), { iso: false });

// Latin look-alikes typed among Cyrillic (a keyboard switched mid-word) read as Cyrillic.
const LOOK = { a: 'а', c: 'с', e: 'е', o: 'о', p: 'р', x: 'х', y: 'у', A: 'А', B: 'В', C: 'С', E: 'Е', H: 'Н', K: 'К',
  M: 'М', O: 'О', P: 'Р', T: 'Т', X: 'Х', Y: 'У' };
function cyrFix(s) {
  if (!CYR.test(s)) return s;
  return s.replace(/[A-Za-z]/g, (c) => LOOK[c] ?? c);
}
const cKey = (s) => cyrFix(String(s ?? '').normalize('NFKC').normalize('NFC')).toLowerCase().replace(/ё/g, 'е').replace(/[^\u0400-\u04ff]/g, '');

// ---------- type words ----------
const REP = 'republic', KR = 'krai', OB = 'oblast', FC = 'federal city', AOB = 'autonomous oblast', AOK = 'autonomous okrug';
const ALL_T = [REP, KR, OB, FC, AOB, AOK];
// Words (Latin, Russian or Vietnamese) that may stand after a name, and the types each fits.
const SUFFIX = [
  [['oblast', 'oblastʹ', 'obl', 'oblasti', 'область', 'обл', 'tỉnh'], [OB, AOB]],
  [['region', 'regione', 'regio'], [OB, KR, AOB, AOK]],
  [['province', 'prov'], [OB, KR]],
  [['krai', 'kray', 'kraj', 'territory', 'край', 'vùng', 'khu vực'], [KR]],
  [['republic', 'respublika', 'rep', 'resp', 'республика', 'респ', 'cộng hòa', 'cộng hoà'], [REP]],
  // never 'gorod' / 'город' after a name: Belgorod, Novgorod end in it
  [['city', 'federal city', 'city of federal significance', 'city of federal importance', 'город федерального значения',
    'thành phố', 'tp'], [FC]],
  [['autonomous okrug', 'autonomous district', 'autonomous area', 'okrug', 'district', 'автономный округ', 'округ'], [AOK]],
  [['ao', 'ао', 'autonomous', 'khu tự trị', 'tự trị'], [AOB, AOK]],
  [['autonomous oblast', 'autonomous region', 'автономная область'], [AOB]],
];
// Words that may stand before a name (Republic of Tatarstan, Respublika Altay, г. Москва, Tỉnh Mát-xcơ-va).
const PREFIX = [
  [['republic of', 'republic', 'respublika', 'республика', 'cộng hòa', 'cộng hoà', 'nước cộng hòa'], [REP]],
  [['city of', 'gorod', 'город', 'thành phố', 'tp'], [FC]],
  [['tỉnh'], [OB, AOB]],
  [['vùng', 'khu vực'], [KR]],
  [['khu tự trị'], [AOB, AOK]],
];
const G_PREFIX = [[['г'], [FC]]];             // г. Москва: only on what is typed, never on the table's names

function wordList(table, key) {
  const m = new Map();
  for (const [ws, types] of table) for (const w of ws) {
    const k = key(w);
    if (k) m.set(k, [...new Set([...(m.get(k) || []), ...types])]);
  }
  return [...m].sort((a, b) => b[0].length - a[0].length);
}
const isCyr = (w) => CYR.test(w);
const L_SUF = wordList(SUFFIX, (w) => canonPlain(w));
const L_PRE = wordList(PREFIX, (w) => canonPlain(w));
const C_SUF = wordList(SUFFIX.map(([ws, t]) => [ws.filter(isCyr), t]), cKey);
const C_PRE = wordList(PREFIX.map(([ws, t]) => [ws.filter(isCyr), t]), cKey);
const C_PRE_IN = wordList([...PREFIX, ...G_PREFIX].map(([ws, t]) => [ws.filter(isCyr), t]), cKey);

// Up to three type words off either end -> [base, [types each word fits]].
function strip(k, pre, suf, min = 3) {
  let out = k;
  const found = [];
  for (let n = 0; n < 3; n++) {
    let hit = false;
    for (const [w, t] of pre) if (out.length >= w.length + min && out.startsWith(w)) { out = out.slice(w.length); found.push(t); hit = true; break; }
    for (const [w, t] of suf) if (out.length >= w.length + min && out.endsWith(w)) { out = out.slice(0, -w.length); found.push(t); hit = true; break; }
    if (!hit) break;
  }
  return [out, found];
}
const fits = (found, u) => !u.type || !ALL_T.includes(u.type) || found.every((t) => t.includes(u.type));

// ---------- index ----------
const list = (a) => (Array.isArray(a) ? a : a ? [a] : []);
// A name and its parts: Республика Саха (Якутия) -> itself, Республика Саха, Якутия;
// Khanty-Mansi Autonomous Okrug – Yugra -> itself, Khanty-Mansi Autonomous Okrug, Yugra.
const parts = (s) => {
  const t = String(s ?? '').trim();
  if (!t) return [];
  const ps = t.split(/[—–()]|\s-\s/).map((x) => x.trim()).filter(Boolean);
  return ps.length > 1 ? [t, ...ps] : [t];
};

// Ranks: 0 a full name (Russian, English, Vietnamese) or one of its parts; 1 the same without its type
// words, and the short Russian name; 2 an alternative; 3 an alternative without its type words.
// A key goes to the units of its best rank: one unit names it, two or more make it ambiguous.
const CACHE = new WeakMap();
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const maps = { c: new Map(), l: new Map() };
  const put = (m, k, u, r) => {
    if (!k || k.length < 2) return;
    const map = maps[m];
    const e = map.get(k) || new Map();
    if (!e.has(u) || e.get(u) > r) e.set(u, r);
    map.set(k, e);
  };
  const putC = (name, u, r) => {
    const k = cKey(name);
    put('c', k, u, r);
    put('c', strip(k, C_PRE, C_SUF)[0], u, r + 1);
  };
  const putL = (name, u, r, alsoPlain) => {
    for (const k of new Set([canon(name), alsoPlain ? canonPlain(name) : null])) {
      if (!k) continue;
      put('l', k, u, r);
      put('l', strip(k, L_PRE, L_SUF)[0], u, r + 1);
    }
  };
  for (const u of units) {
    for (const p of parts(u.ru)) { putC(p, u, 0); putL(romanize(p), u, 0); }
    for (const p of parts(u.rs)) { putC(p, u, 0); putL(romanize(p), u, 1); }
    for (const p of parts(u.en)) putL(p, u, 0, true);
    for (const p of parts(u.vi)) putL(plain(p), u, 0);
    for (const a of list(u.alt)) for (const p of parts(a)) {
      if (CYR.test(p)) { putC(p, u, 2); putL(romanize(p), u, 2); } else putL(p, u, 2, true);
    }
  }
  ix = { maps };
  CACHE.set(units, ix);
  return ix;
}

// The units an index entry names, given the type words typed: { unit } | { ambiguous } | null.
function pick(entry, found) {
  if (!entry) return null;
  let best = Infinity;
  let us = [];
  for (const [u, r] of entry) {
    if (!fits(found, u)) continue;
    if (r < best) { best = r; us = [u]; } else if (r === best) us.push(u);
  }
  if (!us.length) return null;
  return us.length === 1 ? { unit: us[0] } : { ambiguous: us };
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

// Which unit the answer names: { unit, near? } | { ambiguous: [units] } | null.
export function findRU(raw, units, typos = true) {
  const t = String(raw ?? '').normalize('NFKC').normalize('NFC').trim();
  if (!t || !Array.isArray(units)) return null;
  const { maps } = index(units);
  if (CYR.test(t)) {
    const k = cKey(t);
    const hit = pick(maps.c.get(k), []);
    if (hit) return hit;
    const [b, found] = strip(k, C_PRE_IN, C_SUF, 2);
    if (b !== k) { const h = pick(maps.c.get(b), found); if (h) return h; }
  }
  if (!CYR.test(t) && !LATIN.test(t)) return null;
  const keys = [...new Set([canon(t), canonPlain(t)])].filter(Boolean);
  for (const k of keys) { const h = pick(maps.l.get(k), []); if (h) return h; }
  const bases = [];
  for (const k of keys) {
    const [b, found] = strip(k, L_PRE, L_SUF);
    if (b === k) continue;
    bases.push([b, found]);
    const h = pick(maps.l.get(b), found);
    if (h) return h;
  }
  // A name in parts (Kemerovo Oblast — Kuzbass, Sakha (Yakutia)): every part that names a unit names the same one.
  const ps = parts(t);
  if (ps.length > 1) {
    const hits = ps.slice(1).map((p) => findRU(p, units, false));
    const us = new Set(hits.filter((h) => h && h.unit).map((h) => h.unit));
    if (us.size === 1 && !hits.some((h) => h && h.ambiguous)) return { unit: [...us][0] };
  }
  if (!typos) return null;
  // One typo (or two letters swapped), on 6+ letters, when one unit alone is that close; the first letter must be right.
  const cands = [...keys.map((k) => [k, []]), ...bases].filter(([x]) => x.length >= 6);
  const close = new Set();
  for (const [k, e] of maps.l) {
    if (k.length < 6) continue;
    for (const [x, found] of cands) {
      if (x[0] !== k[0] || lev(x, k) > 1) continue;
      for (const u of e.keys()) if (fits(found, u)) close.add(u);
    }
  }
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

const label = (u) => u.en || romanize(u.rs || u.ru) || u.ru || '';

export function gradeRU(raw, unit, units) {
  const f = findRU(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.ambiguous) {
    const names = f.ambiguous.map(label).join(' or ');
    return { ok: false, other: null, ambiguous: true, candidates: f.ambiguous, close: f.ambiguous.includes(unit),
      msg: `${f.ambiguous.length === 2 ? 'Two units' : 'Several units'} share that name: ${names}?` };
  }
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${label(unit)}` }
      : { ok: false, other: f.unit, near: true };
  }
  return f.unit === unit ? { ok: true, other: null } : { ok: false, other: f.unit };
}
