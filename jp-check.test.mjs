// node --test   (from the work folder)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { gradeJP, findJP, canon, kanaToRomaji } from './jp-check.js';

// All 47 prefectures, north to south (JIS order). ja, full, kana (short name), ro (Hepburn), en, type.
const ROWS = `
北海道|北海道|ほっかいどう|Hokkaidō|Hokkaido|do
青森|青森県|あおもり|Aomori|Aomori|ken
岩手|岩手県|いわて|Iwate|Iwate|ken
宮城|宮城県|みやぎ|Miyagi|Miyagi|ken
秋田|秋田県|あきた|Akita|Akita|ken
山形|山形県|やまがた|Yamagata|Yamagata|ken
福島|福島県|ふくしま|Fukushima|Fukushima|ken
茨城|茨城県|いばらき|Ibaraki|Ibaraki|ken
栃木|栃木県|とちぎ|Tochigi|Tochigi|ken
群馬|群馬県|ぐんま|Gunma|Gunma|ken
埼玉|埼玉県|さいたま|Saitama|Saitama|ken
千葉|千葉県|ちば|Chiba|Chiba|ken
東京|東京都|とうきょう|Tōkyō|Tokyo|to
神奈川|神奈川県|かながわ|Kanagawa|Kanagawa|ken
新潟|新潟県|にいがた|Niigata|Niigata|ken
富山|富山県|とやま|Toyama|Toyama|ken
石川|石川県|いしかわ|Ishikawa|Ishikawa|ken
福井|福井県|ふくい|Fukui|Fukui|ken
山梨|山梨県|やまなし|Yamanashi|Yamanashi|ken
長野|長野県|ながの|Nagano|Nagano|ken
岐阜|岐阜県|ぎふ|Gifu|Gifu|ken
静岡|静岡県|しずおか|Shizuoka|Shizuoka|ken
愛知|愛知県|あいち|Aichi|Aichi|ken
三重|三重県|みえ|Mie|Mie|ken
滋賀|滋賀県|しが|Shiga|Shiga|ken
京都|京都府|きょうと|Kyōto|Kyoto|fu
大阪|大阪府|おおさか|Ōsaka|Osaka|fu
兵庫|兵庫県|ひょうご|Hyōgo|Hyogo|ken
奈良|奈良県|なら|Nara|Nara|ken
和歌山|和歌山県|わかやま|Wakayama|Wakayama|ken
鳥取|鳥取県|とっとり|Tottori|Tottori|ken
島根|島根県|しまね|Shimane|Shimane|ken
岡山|岡山県|おかやま|Okayama|Okayama|ken
広島|広島県|ひろしま|Hiroshima|Hiroshima|ken
山口|山口県|やまぐち|Yamaguchi|Yamaguchi|ken
徳島|徳島県|とくしま|Tokushima|Tokushima|ken
香川|香川県|かがわ|Kagawa|Kagawa|ken
愛媛|愛媛県|えひめ|Ehime|Ehime|ken
高知|高知県|こうち|Kōchi|Kochi|ken
福岡|福岡県|ふくおか|Fukuoka|Fukuoka|ken
佐賀|佐賀県|さが|Saga|Saga|ken
長崎|長崎県|ながさき|Nagasaki|Nagasaki|ken
熊本|熊本県|くまもと|Kumamoto|Kumamoto|ken
大分|大分県|おおいた|Ōita|Oita|ken
宮崎|宮崎県|みやざき|Miyazaki|Miyazaki|ken
鹿児島|鹿児島県|かごしま|Kagoshima|Kagoshima|ken
沖縄|沖縄県|おきなわ|Okinawa|Okinawa|ken`;
export const UNITS = ROWS.trim().split('\n').map((l) => {
  const [ja, full, kana, ro, en, type] = l.split('|');
  return { ja, full, kana, ro, en, type };
});
const U = Object.fromEntries(UNITS.map((u) => [u.en, u]));
const g = (raw, en) => gradeJP(raw, U[en], UNITS);
const ok = (raw, en) => { const r = g(raw, en); assert.equal(r.ok, true, `${raw} should be ${en}: ${JSON.stringify(r)}`); return r; };
const names = (raw) => findJP(raw, UNITS)?.unit.en ?? null;
const no = (raw, en, other = null) => {
  const r = g(raw, en);
  assert.equal(r.ok, false, `${raw} should not be ${en}`);
  assert.equal(r.other?.en ?? null, other, `${raw}: other`);
};

test('fixture: 47 prefectures, 1 to, 1 do, 2 fu, 43 ken, unique names', () => {
  assert.equal(UNITS.length, 47);
  const n = (t) => UNITS.filter((u) => u.type === t).length;
  assert.deepEqual([n('to'), n('do'), n('fu'), n('ken')], [1, 1, 2, 43]);
  for (const f of ['ja', 'full', 'kana', 'ro', 'en']) assert.equal(new Set(UNITS.map((u) => u[f])).size, 47, f);
  for (const u of UNITS) {
    const sfx = { to: '都', fu: '府', ken: '県', do: '' }[u.type];
    assert.equal(u.full, u.ja + sfx, u.en);
  }
});

test('every unit: ro, en, kana, its kana romanised, ja and full all name it, and nothing else', () => {
  for (const u of UNITS) {
    for (const f of [u.ro, u.en, u.kana, u.ja, u.full, u.ro.toUpperCase(), u.en.toLowerCase()]) {
      const r = gradeJP(f, u, UNITS);
      assert.equal(r.ok, true, `${f} -> ${u.en}`);
      assert.equal(r.msg, undefined, `${f} has no note`);
    }
    assert.equal(canon(kanaToRomaji(u.kana)), canon(u.ro), `kana and ro meet for ${u.en}`);
    assert.equal(canon(u.en), canon(u.ro), `en and ro meet for ${u.en}`);
  }
  assert.equal(new Set(UNITS.map((u) => canon(u.ro))).size, 47, 'canonical spellings are distinct');
});

test('kanji: with or without the suffix, exact only', () => {
  ok('東京', 'Tokyo'); ok('東京都', 'Tokyo'); ok('大阪府', 'Osaka'); ok('青森県', 'Aomori'); ok(' 京都 府 ', 'Kyoto');
  ok('北海道', 'Hokkaido');
  no('北海', 'Hokkaido');                      // 道 is part of the name
  no('東京県', 'Tokyo'); no('大阪都', 'Osaka');   // the wrong suffix is not the name
  no('大坂', 'Osaka');                          // old spelling, not accepted
  no('京都', 'Tokyo', 'Kyoto'); no('東京', 'Kyoto', 'Tokyo');
  no('京都市', 'Kyoto');                        // the city, not the prefecture
  no('神奈', 'Kanagawa');
  ok('ｈｏｋｋａｉｄｏ', 'Hokkaido');             // full-width letters
});

test('kana: hiragana, katakana, suffix reading, long marks', () => {
  ok('ほっかいどう', 'Hokkaido'); ok('ホッカイドウ', 'Hokkaido'); ok('ホッカイドー', 'Hokkaido');
  ok('とうきょう', 'Tokyo'); ok('とうきょうと', 'Tokyo'); ok('トーキョー', 'Tokyo'); ok('トウキョウト', 'Tokyo');
  ok('きょうと', 'Kyoto'); ok('きょうとふ', 'Kyoto'); ok('おおさかふ', 'Osaka'); ok('オオサカ', 'Osaka');
  ok('あおもりけん', 'Aomori'); ok('ひょうごけん', 'Hyogo'); ok('とっとり', 'Tottori'); ok('ぐんまけん', 'Gunma');
  ok('にいがた', 'Niigata'); ok('こうち', 'Kochi'); ok('おおいた', 'Oita'); ok('しが', 'Shiga'); ok('さが', 'Saga');
  ok('ﾄｳｷｮｳ', 'Tokyo');                          // half-width katakana (NFKC)
  ok('とおきょお', 'Tokyo'); ok('おうさか', 'Osaka');   // long o as お or う either way
  no('ほっかい', 'Hokkaido'); no('とうきょ', 'Tokyo'); no('おさか', 'Osaka'); no('きょと', 'Kyoto'); no('にがた', 'Niigata');
  no('ほっかいどうけん', 'Hokkaido'); no('おおさかけん', 'Osaka');
  no('きょうと', 'Tokyo', 'Kyoto'); no('とうきょう', 'Kyoto', 'Tokyo');
  no('しが', 'Saga', 'Shiga'); no('さが', 'Shiga', 'Saga');
  no('とうきょうさ', 'Tokyo');                    // no typo rule for kana
});

test('romaji: macrons optional, long vowels as o/ou/oo/oh/ô, uu', () => {
  for (const s of ['Tōkyō', 'Tokyo', 'TOKYO', 'tokyo', 'Toukyou', 'Tookyoo', 'Tohkyoh', 'Tôkyô', 'to-kyo', 'tou kyou']) ok(s, 'Tokyo');
  for (const s of ['Ōsaka', 'Osaka', 'Oosaka', 'Ohsaka', 'Ôsaka']) ok(s, 'Osaka');
  for (const s of ['Hokkaidō', 'Hokkaido', 'Hokkaidou', 'Hokkaidoh', 'hokkai-do', 'HOKKAIDO']) ok(s, 'Hokkaido');
  for (const s of ['Kyōto', 'Kyouto', 'Kyooto']) ok(s, 'Kyoto');
  for (const s of ['Hyōgo', 'Hyougo', 'Hyohgo']) ok(s, 'Hyogo');
  for (const s of ['Ōita', 'Oita', 'Ooita', 'Ohita']) ok(s, 'Oita');      // Ohita: passport spelling
  for (const s of ['Kōchi', 'Kouchi', 'Kohchi', 'Kochi']) ok(s, 'Kochi');
  ok('Nīgata', 'Niigata'); ok('Niigata', 'Niigata');
  ok('Ｔōｋｙō', 'Tokyo');                         // full-width letters with macrons
  ok('To\u0304kyo\u0304', 'Tokyo');                // combining macrons
});

test('romaji: suffix words', () => {
  ok('Aomori-ken', 'Aomori'); ok('Aomori ken', 'Aomori'); ok('Aomori Prefecture', 'Aomori'); ok('aomori pref.', 'Aomori');
  ok('Ōsaka-fu', 'Osaka'); ok('Kyoto fu', 'Kyoto'); ok('Kyoto Prefecture', 'Kyoto');
  ok('Tōkyō-to', 'Tokyo'); ok('Tokyo Metropolis', 'Tokyo'); ok('Tokyo Metropolitan', 'Tokyo'); ok('Tokyo prefecture', 'Tokyo');
  ok('Hokkaido Prefecture', 'Hokkaido');
  no('Osaka-ken', 'Osaka'); no('Aomori-fu', 'Aomori');   // another type's suffix
  no('Kyoto City', 'Kyoto');
});

test('Kunrei and Nihon-shiki spellings, with a note', () => {
  const k = (raw, en) => assert.match(ok(raw, en).msg, /Kunrei/, raw);
  k('Hukuoka', 'Fukuoka'); k('Tiba', 'Chiba'); k('Gihu', 'Gifu'); k('Siga', 'Shiga'); k('Hukusima', 'Fukushima');
  k('Hukui', 'Fukui'); k('Sizuoka', 'Shizuoka'); k('Totigi', 'Tochigi'); k('Hirosima', 'Hiroshima');
  k('Yamanasi', 'Yamanashi'); k('Yamaguti', 'Yamaguchi'); k('Kagosima', 'Kagoshima'); k('Tokusima', 'Tokushima');
  k('Isikawa', 'Ishikawa'); k('Simane', 'Shimane'); k('Aiti', 'Aichi'); k('Kôti', 'Kochi'); k('Kouti', 'Kochi');
});

test('Hepburn answers carry no note', () => {
  for (const s of ['Fukushima', 'Chiba', 'Shizuoka', 'Tochigi', 'Tottori', 'Nagasaki-ken', 'Kagoshima'])
    assert.equal(names(s) && g(s, names(s)).msg, undefined, s);
});

test('wāpuro romaji (Latin mode on a Japanese keyboard)', () => {
  ok('toukyou', 'Tokyo'); ok('oosaka', 'Osaka'); ok('hokkaidou', 'Hokkaido'); ok('kyouto', 'Kyoto'); ok('hyougo', 'Hyogo');
  ok('gunnma', 'Gunma'); ok('ooita', 'Oita'); ok('kouti', 'Kochi'); ok('toukyouto', 'Tokyo'); ok('oosakahu', 'Osaka');
  ok('Gumma', 'Gunma');                                   // old Hepburn
});

test('one typo on 6+ letters, only when one prefecture fits', () => {
  const r = ok('Hokaido', 'Hokkaido'); assert.equal(r.near, true); assert.match(r.msg, /one letter off/);
  ok('Ibaragi', 'Ibaraki'); ok('Kanagwa', 'Kanagawa'); ok('Nigata', 'Niigata'); ok('Kumamto', 'Kumamoto'); ok('Fukuoca', 'Fukuoka');
  assert.equal(names('Fukuoak'), null);    // a swap is two edits, as in the app's matchName
  const o = g('Hokaido', 'Aomori'); assert.equal(o.ok, false); assert.equal(o.other.en, 'Hokkaido'); assert.equal(o.near, true);
  assert.equal(names('Tokio'), null);       // under 6 letters: no typo rule
  assert.equal(names('Toyko'), null);
  assert.equal(names('Osaca'), null);
  assert.equal(names('Gunmaa'), null);      // canon 'gunmaa' is 6 letters but 'gunma' is too short to be a typo target
});

test('ambiguities', () => {
  // Kyōto / Tōkyō
  no('Kyoto', 'Tokyo', 'Kyoto'); no('Tokyo', 'Kyoto', 'Tokyo'); no('Kyouto', 'Tokyo', 'Kyoto'); no('Toukyou', 'Kyoto', 'Tokyo');
  no('Kyoto-fu', 'Tokyo', 'Kyoto'); no('Tokyo-to', 'Kyoto', 'Tokyo');
  // Shiga / Saga
  no('Shiga', 'Saga', 'Shiga'); no('Saga', 'Shiga', 'Saga'); no('Siga', 'Saga', 'Shiga'); no('Shiga-ken', 'Saga', 'Shiga');
  // Gifu / Gunma
  no('Gifu', 'Gunma', 'Gifu'); no('Gunma', 'Gifu', 'Gunma'); no('Gihu', 'Gunma', 'Gifu');
  // Ōita / Ōsaka
  no('Oita', 'Osaka', 'Oita'); no('Osaka', 'Oita', 'Osaka'); no('Ooita', 'Osaka', 'Oita'); no('Oosaka', 'Oita', 'Osaka');
  // Kagawa / Kanagawa
  no('Kagawa', 'Kanagawa', 'Kagawa'); no('Kanagawa', 'Kagawa', 'Kanagawa');
  no('Kangawa', 'Kagawa'); no('Kangawa', 'Kanagawa');   // one letter off both: names neither
  // Fukui / Fukuoka / Fukushima
  no('Fukui', 'Fukuoka', 'Fukui'); no('Fukuoka', 'Fukui', 'Fukuoka'); no('Fukushima', 'Fukuoka', 'Fukushima');
  no('Fuku', 'Fukui'); no('Fukuok', 'Fukui', 'Fukuoka');
  // Ishikawa / Ibaraki
  no('Ishikawa', 'Ibaraki', 'Ishikawa'); no('Ibaraki', 'Ishikawa', 'Ibaraki'); no('Isikawa', 'Ibaraki', 'Ishikawa');
  // Yamanashi / Yamaguchi / Yamagata
  no('Yamanashi', 'Yamaguchi', 'Yamanashi'); no('Yamaguchi', 'Yamagata', 'Yamaguchi'); no('Yamagata', 'Yamanashi', 'Yamagata');
  assert.equal(names('Yamagachi'), null);   // canon yamagati: one off yamaguti AND yamagata, so neither
  assert.equal(names('Yama'), null);
});

test('rubbish and mixtures name nothing', () => {
  for (const s of ['', '   ', 'Japan', 'ken', 'prefecture', 'to', '県', '都', 'ほっかいdo', '123', 'Edo', 'Nihon'])
    assert.equal(names(s), null, JSON.stringify(s));
  assert.deepEqual(g('', 'Tokyo'), { ok: false, other: null });
});

test('index is memoised per units array and works on a copy', () => {
  const copy = UNITS.map((u) => ({ ...u }));
  assert.equal(gradeJP('Tokyo', copy[12], copy).ok, true);
  assert.equal(gradeJP('Tokyo', U.Tokyo, copy).ok, false);   // a different record is a different unit
});
