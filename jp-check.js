// Checking a typed answer for Japan's prefectures. No browser APIs, so Node can test it.
//
// gradeJP(raw, unit, units) -> { ok, other, msg?, near? }
//   unit, and each record in units, has: ja (北海道, 東京, 大阪, 青森), full (北海道, 東京都, 大阪府, 青森県),
//   kana (hiragana of the short name: ほっかいどう), ro (Hepburn with macrons: Hokkaidō, Tōkyō),
//   en (English: Hokkaido, Tokyo) and type ('to' | 'do' | 'fu' | 'ken').
//   ok    = the answer names `unit`
//   other = the different unit it names, else null
//   msg   = a short English note (Kunrei spelling, one letter off), only when there is something to say
//   near  = true when accepted with one typo (as the app's matchName)
//
// What counts:
//   kanji   the short name or the full name, exactly (東京 / 東京都; 北海道 only whole: 道 is part of it)
//   kana    hiragana or katakana of the name, with or without the suffix reading (けん, ふ, と);
//           a long o may be written う, お or ー (とうきょう, トーキョー, とおきょお), but it must be
//           written: とうきょ and おさか are not the names
//   Latin   Hepburn with or without macrons; long ō as o / ou / oo / oh / ô, ū as u / uu;
//           Kunrei and Nihon-shiki (Hukuoka, Tiba, Gihu, Siga, Hukusima); wāpuro (toukyou, oosaka,
//           hokkaidou, gunnma); old Hepburn m before b/m/p (Gumma); English names; case, spaces,
//           hyphens and apostrophes ignored; full-width letters; an optional suffix word: the unit's
//           own (-ken, -fu, -to), 'prefecture' / 'pref', and for Tōkyō 'metropolis' / 'metropolitan'.
//   One typo (Levenshtein ≤ 1) on Latin answers of 6+ letters (after normalising), only when it
//   can be one prefecture alone.

const HIRA = {
  あ: 'a', い: 'i', う: 'u', え: 'e', お: 'o', か: 'ka', き: 'ki', く: 'ku', け: 'ke', こ: 'ko',
  さ: 'sa', し: 'si', す: 'su', せ: 'se', そ: 'so', た: 'ta', ち: 'ti', つ: 'tu', て: 'te', と: 'to',
  な: 'na', に: 'ni', ぬ: 'nu', ね: 'ne', の: 'no', は: 'ha', ひ: 'hi', ふ: 'hu', へ: 'he', ほ: 'ho',
  ま: 'ma', み: 'mi', む: 'mu', め: 'me', も: 'mo', や: 'ya', ゆ: 'yu', よ: 'yo',
  ら: 'ra', り: 'ri', る: 'ru', れ: 're', ろ: 'ro', わ: 'wa', ゐ: 'i', ゑ: 'e', を: 'o', ん: 'n',
  が: 'ga', ぎ: 'gi', ぐ: 'gu', げ: 'ge', ご: 'go', ざ: 'za', じ: 'zi', ず: 'zu', ぜ: 'ze', ぞ: 'zo',
  だ: 'da', ぢ: 'zi', づ: 'zu', で: 'de', ど: 'do', ば: 'ba', び: 'bi', ぶ: 'bu', べ: 'be', ぼ: 'bo',
  ぱ: 'pa', ぴ: 'pi', ぷ: 'pu', ぺ: 'pe', ぽ: 'po', ゔ: 'vu',
  ぁ: 'a', ぃ: 'i', ぅ: 'u', ぇ: 'e', ぉ: 'o', ゎ: 'wa',
};
const SMALL_Y = { ゃ: 'a', ゅ: 'u', ょ: 'o' };

const HAN = /[\u3400-\u9fff\uf900-\ufaff]/;
const KANA = /[\u3041-\u30ff]/;

// Katakana -> hiragana (ー kept).
const toHira = (s) => s.replace(/[\u30a1-\u30f6]/g, (c) => String.fromCharCode(c.charCodeAt(0) - 0x60));

// Kana -> letters (Kunrei-style; the result goes through canon like any typed romaji).
export function kanaToRomaji(kana) {
  let out = '';
  let double = false;
  for (const ch of toHira(String(kana ?? '').normalize('NFKC'))) {
    if (ch === 'っ') { double = true; continue; }
    if (ch === 'ー') { const v = out.match(/[aeiou]$/); if (v) out += v[0]; continue; }
    if (SMALL_Y[ch]) {
      if (/[^aeiou]i$/.test(out)) out = out.slice(0, -1) + 'y' + SMALL_Y[ch];
      else out += SMALL_Y[ch];
      continue;
    }
    let r = HIRA[ch];
    if (r === undefined) continue;            // anything else (spaces, punctuation) is ignored
    if (double && /^[^aeiou]/.test(r)) r = r[0] + r;
    double = false;
    out += r;
  }
  return out;
}

// Typed letters -> one canonical spelling, so every romanisation of a name meets the same string.
// `ohAll` also reads oh before a vowel as a long o (passport spelling: Ohita for Ōita).
export function canon(text, ohAll = false) {
  let s = String(text ?? '').normalize('NFKC').normalize('NFC').toLowerCase();
  s = s.replace(/[āâ]/g, 'aa').replace(/[īî]/g, 'ii').replace(/[ūû]/g, 'uu').replace(/[ēê]/g, 'ee').replace(/[ōô]/g, 'oo');
  s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[^a-z]/g, '');
  s = ohAll ? s.replace(/oh/g, 'o') : s.replace(/oh(?![aeiouy])/g, 'o');   // Hepburn never has h before a consonant
  s = s.replace(/m(?=[bmp])/g, 'n');                                         // Gumma -> Gunma
  s = s.replace(/tch/g, 'tt')
    .replace(/sh([auo])/g, 'sy$1').replace(/shi/g, 'si')
    .replace(/ch([auo])/g, 'ty$1').replace(/chi/g, 'ti')
    .replace(/tsu/g, 'tu').replace(/fu/g, 'hu')
    .replace(/j([auo])/g, 'zy$1').replace(/ji/g, 'zi')
    .replace(/dzu|du/g, 'zu').replace(/di/g, 'zi');
  let prev;
  do { prev = s; s = s.replace(/o[ou]/g, 'o').replace(/uu/g, 'u'); } while (s !== prev);
  return s.replace(/nn/g, 'n');
}

// Kunrei / Nihon-shiki syllables that Hepburn never writes (si, ti, tu, hu, zi, sy-, ty-, zy-).
const looksKunrei = (raw) => /s[iy]|t[iuy]|hu|z[iy]/.test(
  String(raw).normalize('NFKC').toLowerCase().normalize('NFD').replace(/[^a-z]/g, '').replace(/sh|ch|ts/g, ''));

const SUFFIX = { ken: ['ken', 'けん'], fu: ['fu', 'ふ'], to: ['to', 'と', 'metropolis', 'metropolitan'], do: [] };
const GENERIC = ['prefecture', 'pref'];

// Kana compared as letters, keeping long vowels long: ou and ー after o become oo.
const kanaKey = (k) => kanaToRomaji(k).replace(/ou/g, 'oo');

const CACHE = new WeakMap();
// For each units array: kanji -> unit, and canonical letters -> unit. A key two units share is dropped.
function index(units) {
  let ix = CACHE.get(units);
  if (ix) return ix;
  const han = new Map(), kana = new Map(), lat = new Map(), clash = new Set();
  const put = (map, k, u) => {
    if (!k || clash.has(k)) return;
    if (map.has(k) && map.get(k) !== u) { map.delete(k); clash.add(k); return; }
    map.set(k, u);
  };
  for (const u of units) {
    for (const k of [u.ja, u.full]) put(han, String(k ?? '').normalize('NFKC').replace(/\s+/g, ''), u);
    const bases = [u.ro, u.en, kanaToRomaji(u.kana)].filter(Boolean);
    const ends = ['', ...GENERIC, ...(SUFFIX[u.type] || []).map((x) => (KANA.test(x) ? kanaToRomaji(x) : x))];
    for (const b of bases) for (const e of ends) put(lat, canon(b + ' ' + e), u);
    for (const e of ['', ...(SUFFIX[u.type] || []).filter((x) => KANA.test(x))]) put(kana, 'k:' + kanaKey(u.kana + e), u);
  }
  ix = { han, kana, lat };
  CACHE.set(units, ix);
  return ix;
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

const result = (hit, unit, extra = {}) =>
  hit === unit ? { ok: true, other: null, ...extra } : { ok: false, other: hit || null, ...(hit ? extra : {}) };

// Which unit the answer names, or null; with near/kunrei flags.
export function findJP(raw, units) {
  const t = String(raw ?? '').normalize('NFKC').trim();
  if (!t) return null;
  const { han, kana, lat } = index(units);
  if (HAN.test(t)) {
    const hit = han.get(t.replace(/\s+/g, ''));
    return hit ? { unit: hit } : null;
  }
  if (KANA.test(t)) {                                        // the keyboard spells kana: exact, no typo rule
    if (/[a-z]/i.test(t)) return null;                      // kana and letters mixed: not a name
    const hit = kana.get('k:' + kanaKey(t));
    return hit ? { unit: hit } : null;
  }
  const cands = [...new Set([canon(t), canon(t, true)])];
  for (const c of cands) if (lat.has(c)) return { unit: lat.get(c), kunrei: looksKunrei(t) };
  const c = cands[0];
  if (c.length < 6) return null;
  const close = new Set();
  for (const [k, u] of lat) if (k.length >= 6 && cands.some((x) => lev(x, k) <= 1)) close.add(u);
  return close.size === 1 ? { unit: [...close][0], near: true } : null;
}

export function gradeJP(raw, unit, units) {
  const f = findJP(raw, units);
  if (!f) return { ok: false, other: null };
  if (f.near) {
    return f.unit === unit
      ? { ok: true, other: null, near: true, msg: `Right — one letter off: ${unit.ro}` }
      : { ok: false, other: f.unit, near: true };
  }
  if (f.kunrei && f.unit === unit) return { ok: true, other: null, msg: `Right — Kunrei spelling of ${unit.ro}` };
  return result(f.unit, unit);
}
