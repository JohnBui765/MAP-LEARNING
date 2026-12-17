// Checking a typed answer for North or South Korea's provincial-level units. No browser APIs, so Node can
// test it. An ES module, like jp-check.js: the page loads it with import('./kr-check.js').
//
// gradeKR(raw, unit, units) -> { ok, other, msg?, near?, close?, ambiguous?, candidates? }
//   units is ONE country's list (North or South); unit is the one being asked. Each record has:
//   hangul (경상북도, 서울특별시, 평양직할시), short (경북, '' if none), hanja ('' if none),
//   ro (the app's spelling: RR in the South, DPRK's own in the North), rr (Revised Romanization),
//   mr (McCune–Reischauer, with ŏ ŭ and apostrophes), alt and altKo (arrays of extra accepted spellings,
//   in any script), hanjaBase (optional), en ('North Gyeongsang', 'Seoul').
//   ok         = the answer names `unit`
//   other      = the different unit it names, else null
//   near       = accepted with one typo (Latin answers of 6+ letters, only when one unit fits)
//   msg        = a short English note, only when there is something to say
//   ambiguous  = the answer is a name two units share (Hamgyong, 경상, 전라도, 黃海): not ok, other null;
//                candidates = those units; close = true when `unit` is one of them (the page shows msg)
//
// What counts:
//   Hangul   the full name, the name without its type suffix (도, 시, 특별시, 광역시, 직할시, 특급시,
//            특별자치시, 특별자치도, 통합특별시), the short form (경북) with or without 도/시;
//            a different suffix of the same kind is accepted (강원도 for 강원특별자치도, 서울시);
//            the initial-sound rule is ignored (량강도 = 양강도, 라선 = 나선); spaces ignored
//   Hanja    traditional, with or without the suffix; the short form built from the name (慶北);
//            compatibility ideographs and common Japanese/simplified variants (黄 広 済 清 尚 壌 両) folded
//   Latin    RR, McCune–Reischauer, the DPRK's own system, alt spellings and English names; case,
//            diacritics (ŏ ŭ), apostrophes, hyphens and spaces ignored; eo = o, eu = u; ph th kh = p t k;
//            g d b j = k t p ch; doubled letters single; sh = s; an optional suffix word of the unit's
//            kind (-do, Province, -si, City, Metropolitan City, Special City, teukbyeolsi …); for a
//            North/South pair also North X / South X / X North and Xbuk(-do) / Xnam(-do)
//   Ambiguous a pair's shared stem (Hamgyong, Gyeongsang, Jeolla, 평안, 황해도) names neither: hint.

const HANGUL = /[\uac00-\ud7a3\u1100-\u11ff\u3130-\u318f]/;
const HAN = /[\u3400-\u9fff\uf900-\ufaff]/;
const LATIN = /[a-z]/i;

// ---------- Hangul ----------
const L_RR = ['g', 'kk', 'n', 'd', 'tt', 'r', 'm', 'b', 'pp', 's', 'ss', '', 'j', 'jj', 'ch', 'k', 't', 'p', 'h'];
const V_RR = ['a', 'ae', 'ya', 'yae', 'eo', 'e', 'yeo', 'ye', 'o', 'wa', 'wae', 'oe', 'yo', 'u', 'wo', 'we', 'wi', 'yu', 'eu', 'ui', 'i'];
const T_RR = ['', 'k', 'k', 'k', 'n', 'n', 'n', 't', 'l', 'k', 'm', 'l', 'l', 'l', 'p', 'l', 'm', 'p', 'p', 't', 't', 'ng', 't', 't', 'k', 't', 'p', 't'];
// A final consonant read into a following ㅇ-initial syllable (RR spells it as an initial).
const T_LIAISON = { 1: 'g', 4: 'n', 7: 'd', 8: 'r', 16: 'm', 17: 'b', 19: 's', 22: 'j', 23: 'ch', 24: 'k', 25: 't', 26: 'p' };
const IY = new Set([2, 3, 6, 7, 12, 17, 20]);       // ㅑ ㅒ ㅕ ㅖ ㅛ ㅠ ㅣ

const syl = (ch) => { const c = ch.charCodeAt(0) - 0xac00; return c >= 0 && c < 11172 ? [Math.floor(c / 588), Math.floor((c % 588) / 28), c % 28] : null; };
const mk = (l, v, t) => String.fromCharCode(0xac00 + l * 588 + v * 28 + t);

// The initial-sound rule (두음법칙) on the first syllable, so DPRK and ROK spellings meet: 량 -> 양, 라 -> 나, 녀 -> 여.
function dueum(s) {
  const p = s && syl(s[0]);
  if (!p) return s;
  let [l, v, t] = p;
  if (l === 5) l = IY.has(v) ? 11 : 2;
  else if (l === 2 && IY.has(v)) l = 11;
  return mk(l, v, t) + s.slice(1);
}

// Hangul -> Revised Romanization, syllable by syllable with the commonest sound changes (enough for names).
export function romanize(hangul) {
  const ps = [...String(hangul ?? '').normalize('NFC')].map(syl).filter(Boolean);
  let out = '';
  ps.forEach(([l, v, t], i) => {
    const prev = ps[i - 1];
    let init = L_RR[l];
    if (prev) {
      const pt = prev[2];
      if (l === 11 && T_LIAISON[pt]) init = T_LIAISON[pt];
      else if (l === 5 && (pt === 4 || pt === 8)) init = 'l';          // ㄴ/ㄹ + ㄹ -> ll
      else if (l === 2 && pt === 8) init = 'l';                        // ㄹ + ㄴ -> ll
    } else if (l === 5) init = 'r';
    let fin = T_RR[t];
    const next = ps[i + 1];
    if (next) {
      if (next[0] === 11 && T_LIAISON[t]) fin = '';
      else if (t === 4 && next[0] === 5) fin = 'l';
    }
    out += init + V_RR[v] + fin;
  });
  return out;
}

const hKey = (s) => dueum(String(s ?? '').normalize('NFKC').normalize('NFC').replace(/[\s·・\-–—.,()]/g, ''));
const H_SFX = ['통합특별시', '특별자치도', '특별자치시', '특별시', '광역시', '직할시', '특급시', '도', '시'];

// ---------- Hanja ----------
const HANJA_FOLD = {
  黄: '黃', 両: '兩', 两: '兩', 壌: '壤', 広: '廣', 广: '廣', 済: '濟', 济: '濟', 清: '淸', 尚: '尙', 别: '別', 辖: '轄',
  級: '級', 级: '級', 开: '開', 罗: '羅', 庆: '慶', 镜: '鏡', 江: '江', 统: '統', 合: '合', 区: '區', 东: '東', 丽: '麗',
};
const zKey = (s) => [...String(s ?? '').normalize('NFKC').replace(/[\s·・\-–—.,()]/g, '')].map((c) => HANJA_FOLD[c] || c).join('');
const Z_SFX = ['統合特別市', '特別自治道', '特別自治市', '特別市', '廣域市', '直轄市', '特級市', '道', '市'].map(zKey);

// ---------- Latin ----------
// Typed letters -> one canonical spelling, so RR, McCune–Reischauer and the DPRK's system meet.
export function canon(text) {
  let s = String(text ?? '').normalize('NFKC').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
  s = s.replace(/ph/g, 'p').replace(/th/g, 't').replace(/kh/g, 'k').replace(/sh/g, 's')
    .replace(/eo/g, 'o').replace(/eu/g, 'u')
    .replace(/j/g, 'ch').replace(/g/g, 'k').replace(/d/g, 't').replace(/b/g, 'p');
  return s.replace(/([a-z])\1+/g, '$1');
}
const SFX_WORDS = {
  do: ['do', 'province', 'prov', 'state', 'specialselfgoverningprovince', 'specialautonomousprovince',
    'selfgoverningprovince', 'teukbyeoljachido', 'tukpyolchachido'],
  si: ['si', 'city', 'metropolitancity', 'metropolitan', 'specialcity', 'specialmetropolitancity',
    'specialselfgoverningcity', 'specialautonomouscity', 'teukbyeolsi', 'gwangyeoksi', 'jikhalsi', 'teukgeupsi',
    'tukpyolsi', 'kwangyoksi', 'chikhalsi', 'tukkupsi', 'directlygovernedcity', 'directlycontrolledcity',
    'speciallevelcity', 'specialautonomoustown', 'tonghapteukbyeolsi', 'integratedspecialcity'],
};
const SFX = Object.fromEntries(Object.entries(SFX_WORDS).map(([k, v]) => [k, [...new Set(v.map(canon))].sort((a, b) => b.length - a.length)]));
const NORTH = canon('north'), SOUTH = canon('south'), BUK = canon('buk'), NAM = canon('nam'), DO = canon('do');

// ---------- index ----------
const alts = (u) => [u.alt, u.altKo].flatMap((a) => (Array.isArray(a) ? a : a ? [a] : []));
const kindOf = (u) => (/도$/.test(String(u.hangul ?? '').trim()) ? 'do' : 'si');
// The suffix kinds a unit takes: its own, and a Hangul alt's (전라남도 lets the merged city take -do too).
const KINDS = new WeakMap();
const kindsOf = (u) => {
  let k = KINDS.get(u);
  if (!k) {
    k = new Set([kindOf(u), ...alts(u).filter((a) => HANGUL.test(a)).map((a) => kindOf({ hangul: a }))]);
    KINDS.set(u, k);
  }
  return k;
};
const stripH = (s) => { for (const x of H_SFX) if (s.length > x.length && s.endsWith(x)) return [s.slice(0, -x.length), x]; return [s, '']; };
const stripZ = (s) => { for (const x of Z_SFX) if (s.length > x.length && s.endsWith(x)) return [s.slice(0, -x.length), x]; return [s, '']; };
const H_KIND = (x) => (x === '도' || x === '특별자치도' ? 'do' : 'si');
const Z_KIND = (x) => (x === zKey('道') || x === zKey('特別自治道') ? 'do' : 'si');

const CACHE = new WeakMap();
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const maps = { h: new Map(), z: new Map(), l: new Map() };
  const clash = { h: new Set(), z: new Set(), l: new Set() };
  const stems = { h: new Map(), z: new Map(), l: new Map() };   // key -> Set(units): only hints, never names
  const put = (m, k, u) => {
    if (!k || clash[m].has(k)) return;
    const map = maps[m];
    if (map.has(k) && map.get(k) !== u) { map.delete(k); clash[m].add(k); return; }
    map.set(k, u);
  };
  const stem = (m, k, u) => { if (!k) return; if (!stems[m].has(k)) stems[m].set(k, new Set()); stems[m].get(k).add(u); };

  for (const u of units) {
    const alt = alts(u);
    const hangul = [u.hangul, u.short, ...alt.filter((a) => HANGUL.test(a))].filter(Boolean);
    const hanja = [u.hanja, u.hanjaBase, ...alt.filter((a) => HAN.test(a) && !HANGUL.test(a))].filter(Boolean);
    const latin = [u.ro, u.rr, u.mr, u.en, ...alt.filter((a) => !HANGUL.test(a) && !HAN.test(a))].filter(Boolean);

    // Hangul: whole, without suffix; North/South pairs leave their stem as a hint (경상북 -> 경상).
    const hBases = new Set();
    for (const h of hangul) { const k = hKey(h); put('h', k, u); const [b] = stripH(k); put('h', b, u); hBases.add(b); }
    for (const b of hBases) {
      if (b.length > 2 && /[북남]$/.test(b)) stem('h', b.slice(0, -1), u);
      latin.push(romanize(b));                           // the Hangul read in RR: a safety net for the table
    }
    // Hanja: whole, without suffix; the short form built from the Hangul one (경북 -> 慶北), syllable by syllable.
    const zBases = new Set();
    for (const z of hanja) { const k = zKey(z); put('z', k, u); const [b] = stripZ(k); put('z', b, u); zBases.add(b); }
    const hb = stripH(hKey(u.hangul))[0], zb = stripZ(zKey(u.hanja))[0];
    if (u.short && hb && zb && [...hb].length === [...zb].length) {
      const hs = [...hb], zs = [...zb];
      const short = [...hKey(u.short)].map((c) => { const i = hs.indexOf(c); return i < 0 ? null : zs[i]; });
      if (short.every(Boolean)) put('z', short.join(''), u);
    }
    for (const b of zBases) if (b.length > 2 && /[北南]$/.test(b)) stem('z', b.slice(0, -1), u);

    // Latin: each spelling, plus suffix forms are handled at lookup. Pairs: North X / South X / X North,
    // Xbuk / Xnam with -do, and the bare stem X as a hint.
    for (const raw of latin) {
      const k = canon(raw);
      put('l', k, u);
      const b = stripL(k, kindOf(u));
      put('l', b, u);
      let st = null, side = null;
      for (const [w, sd] of [[BUK, 'n'], [NAM, 's']]) if (b.length > w.length + 3 && b.endsWith(w)) { st = b.slice(0, -w.length); side = sd; }
      for (const [w, sd] of [[NORTH, 'n'], [SOUTH, 's']]) if (b.length > w.length + 3 && b.startsWith(w)) { st = b.slice(w.length); side = sd; }
      if (st) {
        const dir = side === 'n' ? NORTH : SOUTH, bn = side === 'n' ? BUK : NAM;
        for (const f of [dir + st, st + dir, st + bn, st + bn + DO]) put('l', f, u);
        stem('l', st, u);
      }
    }
  }
  // A stem is a hint only when two units share it and it is no unit's own name.
  for (const m of ['h', 'z', 'l']) for (const [k, s] of stems[m]) if (s.size < 2 || maps[m].has(k)) stems[m].delete(k);
  ix = { maps, stems };
  CACHE.set(units, ix);
  return ix;
}

// Letters with an optional trailing suffix word of the unit's kind removed (up to two: 'bukdo province').
function stripL(k, kind) {
  let out = k;
  for (let n = 0; n < 2; n++) {
    const w = (kind ? SFX[kind] : [...SFX.do, ...SFX.si]).find((x) => out.length > x.length + 2 && out.endsWith(x));
    if (!w) break;
    out = out.slice(0, -w.length);
  }
  return out;
}

function lev(a, b) {
  const m = a.length, n = b.length;
  if (Math.abs(m - n) > 1) return 2;
  const dp = Array.from({ length: m + 1 }, (_, i) => [i]);
  for (let j = 1; j <= n; j++) dp[0][j] = j;
  for (let i = 1; i <= m; i++) for (let j = 1; j <= n; j++)
    dp[i][j] = Math.min(dp[i - 1][j] + 1, dp[i][j - 1] + 1, dp[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1));
  return dp[m][n];
}

// Which unit the answer names: { unit, near? } | { ambiguous: [units] } | null.
export function findKR(raw, units) {
  const t = String(raw ?? '').normalize('NFKC').normalize('NFC').trim();
  if (!t) return null;
  const { maps, stems } = index(units);
  const amb = (s) => (s ? { ambiguous: [...s] } : null);
  if (HANGUL.test(t)) {
    if (LATIN.test(t) || HAN.test(t)) return null;
    const k = hKey(t);
    if (maps.h.has(k)) return { unit: maps.h.get(k) };
    const [b, x] = stripH(k);
    const hit = x && maps.h.get(b);
    if (hit && kindsOf(hit).has(H_KIND(x))) return { unit: hit };
    return amb(stems.h.get(k) || (x === '도' && stems.h.get(b)));
  }
  if (HAN.test(t)) {
    if (LATIN.test(t)) return null;
    const k = zKey(t);
    if (maps.z.has(k)) return { unit: maps.z.get(k) };
    const [b, x] = stripZ(k);
    const hit = x && maps.z.get(b);
    if (hit && kindsOf(hit).has(Z_KIND(x))) return { unit: hit };
    return amb(stems.z.get(k) || (x === zKey('道') && stems.z.get(b)));
  }
  const c = canon(t);
  if (!c) return null;
  if (maps.l.has(c)) return { unit: maps.l.get(c) };
  for (const kind of ['do', 'si']) {
    const b = stripL(c, kind);
    if (b !== c && maps.l.has(b) && kindsOf(maps.l.get(b)).has(kind)) return { unit: maps.l.get(b) };
  }
  const s = stems.l.get(c) || stems.l.get(stripL(c, 'do'));
  if (s) return amb(s);
  // One typo, on 6+ letters, when one unit alone is that close.
  // A suffix word counts only for a unit of that kind; the first letter must be right (Gyeongbuk is not Pyeongbuk).
  const cands = [[c, null], [stripL(c, 'do'), 'do'], [stripL(c, 'si'), 'si']].filter(([x, k]) => x.length >= 6 && (!k || x !== c));
  const close = new Set();
  for (const [k, u] of maps.l) {
    if (k.length >= 6 && cands.some(([x, kind]) => x[0] === k[0] && (!kind || kindsOf(u).has(kind)) && lev(x, k) <= 1)) close.add(u);
  }
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

export function gradeKR(raw, unit, units) {
  const f = findKR(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.ambiguous) {
    const names = f.ambiguous.map((u) => u.en || u.ro).join(' or ');
    return { ok: false, other: null, ambiguous: true, candidates: f.ambiguous, close: f.ambiguous.includes(unit),
      msg: `Two units share that name: ${names}?` };
  }
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${unit.ro}` }
      : { ok: false, other: f.unit, near: true };
  }
  return f.unit === unit ? { ok: true, other: null } : { ok: false, other: f.unit };
}
