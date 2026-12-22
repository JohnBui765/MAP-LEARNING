// node ru-check.test.mjs   (or node --test, from the work folder)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { gradeRU, findRU, canon, romanize } from './ru-check.js';

// FIXTURE (from memory, for these tests only; the app's data is russia_table.py):
// the 83 internationally recognised federal subjects (no Crimea, Sevastopol or the 2022 annexations).
// c|ru|rs|en|alt (;-separated)|type|vi
const ROWS = `
ru01|Республика Адыгея (Адыгея)|Адыгея|Republic of Adygea|Adygea;Adygeya;Adygheya|republic|
ru02|Республика Алтай|Алтай|Altai Republic|Republic of Altai;Gorno-Altai Republic|republic|
ru03|Республика Башкортостан|Башкортостан|Republic of Bashkortostan|Bashkortostan;Bashkiria;Башкирия|republic|
ru04|Республика Бурятия|Бурятия|Republic of Buryatia|Buryatia|republic|
ru05|Республика Дагестан|Дагестан|Republic of Dagestan|Dagestan;Daghestan|republic|
ru06|Республика Ингушетия|Ингушетия|Republic of Ingushetia|Ingushetia|republic|
ru07|Кабардино-Балкарская Республика|Кабардино-Балкария|Kabardino-Balkarian Republic|Kabardino-Balkaria|republic|
ru08|Республика Калмыкия|Калмыкия|Republic of Kalmykia|Kalmykia|republic|
ru09|Карачаево-Черкесская Республика|Карачаево-Черкесия|Karachay-Cherkess Republic|Karachay-Cherkessia;Karachayevo-Cherkessia|republic|
ru10|Республика Карелия|Карелия|Republic of Karelia|Karelia|republic|
ru11|Республика Коми|Коми|Komi Republic|Komi|republic|
ru12|Республика Марий Эл|Марий Эл|Mari El Republic|Mari El|republic|
ru13|Республика Мордовия|Мордовия|Republic of Mordovia|Mordovia|republic|
ru14|Республика Саха (Якутия)|Якутия|Sakha Republic|Yakutia;Sakha|republic|
ru15|Республика Северная Осетия — Алания|Северная Осетия|Republic of North Ossetia–Alania|North Ossetia;North Ossetia-Alania;Alania|republic|
ru16|Республика Татарстан|Татарстан|Republic of Tatarstan|Tatarstan;Tataria|republic|
ru17|Республика Тыва|Тыва|Tuva Republic|Tuva;Tyva|republic|
ru18|Удмуртская Республика|Удмуртия|Udmurt Republic|Udmurtia|republic|
ru19|Республика Хакасия|Хакасия|Republic of Khakassia|Khakassia;Khakasia|republic|
ru20|Чеченская Республика|Чечня|Chechen Republic|Chechnya;Chechnia|republic|
ru21|Чувашская Республика — Чувашия|Чувашия|Chuvash Republic|Chuvashia|republic|
ru22|Алтайский край|Алтайский|Altai Krai|Altai Territory|krai|
ru23|Забайкальский край|Забайкальский|Zabaykalsky Krai|Zabaykalye;Transbaikal;Trans-Baikal Territory|krai|
ru24|Камчатский край|Камчатский|Kamchatka Krai|Kamchatka|krai|
ru25|Краснодарский край|Краснодарский|Krasnodar Krai|Kuban|krai|
ru26|Красноярский край|Красноярский|Krasnoyarsk Krai||krai|
ru27|Пермский край|Пермский|Perm Krai||krai|
ru28|Приморский край|Приморский|Primorsky Krai|Primorye;Maritime Krai|krai|
ru29|Ставропольский край|Ставропольский|Stavropol Krai||krai|
ru30|Хабаровский край|Хабаровский|Khabarovsk Krai||krai|
ru31|Амурская область|Амурская|Amur Oblast||oblast|
ru32|Архангельская область|Архангельская|Arkhangelsk Oblast||oblast|
ru33|Астраханская область|Астраханская|Astrakhan Oblast||oblast|
ru34|Белгородская область|Белгородская|Belgorod Oblast||oblast|
ru35|Брянская область|Брянская|Bryansk Oblast||oblast|
ru36|Владимирская область|Владимирская|Vladimir Oblast||oblast|
ru37|Волгоградская область|Волгоградская|Volgograd Oblast||oblast|
ru38|Вологодская область|Вологодская|Vologda Oblast||oblast|
ru39|Воронежская область|Воронежская|Voronezh Oblast||oblast|
ru40|Ивановская область|Ивановская|Ivanovo Oblast||oblast|
ru41|Иркутская область|Иркутская|Irkutsk Oblast||oblast|
ru42|Калининградская область|Калининградская|Kaliningrad Oblast||oblast|
ru43|Калужская область|Калужская|Kaluga Oblast||oblast|
ru44|Кемеровская область — Кузбасс|Кемеровская|Kemerovo Oblast|Kuzbass|oblast|
ru45|Кировская область|Кировская|Kirov Oblast||oblast|
ru46|Костромская область|Костромская|Kostroma Oblast||oblast|
ru47|Курганская область|Курганская|Kurgan Oblast||oblast|
ru48|Курская область|Курская|Kursk Oblast||oblast|
ru49|Ленинградская область|Ленинградская|Leningrad Oblast||oblast|
ru50|Липецкая область|Липецкая|Lipetsk Oblast||oblast|
ru51|Магаданская область|Магаданская|Magadan Oblast||oblast|
ru52|Московская область|Московская|Moscow Oblast|Moscow Region|oblast|
ru53|Мурманская область|Мурманская|Murmansk Oblast||oblast|
ru54|Нижегородская область|Нижегородская|Nizhny Novgorod Oblast||oblast|
ru55|Новгородская область|Новгородская|Novgorod Oblast||oblast|
ru56|Новосибирская область|Новосибирская|Novosibirsk Oblast||oblast|
ru57|Омская область|Омская|Omsk Oblast||oblast|
ru58|Оренбургская область|Оренбургская|Orenburg Oblast||oblast|
ru59|Орловская область|Орловская|Oryol Oblast|Orel Oblast|oblast|
ru60|Пензенская область|Пензенская|Penza Oblast||oblast|
ru61|Псковская область|Псковская|Pskov Oblast||oblast|
ru62|Ростовская область|Ростовская|Rostov Oblast||oblast|
ru63|Рязанская область|Рязанская|Ryazan Oblast||oblast|
ru64|Самарская область|Самарская|Samara Oblast||oblast|
ru65|Саратовская область|Саратовская|Saratov Oblast||oblast|
ru66|Сахалинская область|Сахалинская|Sakhalin Oblast||oblast|
ru67|Свердловская область|Свердловская|Sverdlovsk Oblast||oblast|
ru68|Смоленская область|Смоленская|Smolensk Oblast||oblast|
ru69|Тамбовская область|Тамбовская|Tambov Oblast||oblast|
ru70|Тверская область|Тверская|Tver Oblast||oblast|
ru71|Томская область|Томская|Tomsk Oblast||oblast|
ru72|Тульская область|Тульская|Tula Oblast||oblast|
ru73|Тюменская область|Тюменская|Tyumen Oblast||oblast|
ru74|Ульяновская область|Ульяновская|Ulyanovsk Oblast||oblast|
ru75|Челябинская область|Челябинская|Chelyabinsk Oblast||oblast|
ru76|Ярославская область|Ярославская|Yaroslavl Oblast||oblast|
ru77|Москва|Москва|Moscow|Moskva|federal city|Mát-xcơ-va
ru78|Санкт-Петербург|Петербург|Saint Petersburg|St. Petersburg;Sankt-Peterburg|federal city|Xanh Pê-téc-bua
ru79|Еврейская автономная область|Еврейская|Jewish Autonomous Oblast|Birobidzhan|autonomous oblast|
ru80|Ненецкий автономный округ|Ненецкий|Nenets Autonomous Okrug|Nenetsia|autonomous okrug|
ru81|Ханты-Мансийский автономный округ — Югра|Ханты-Мансийский|Khanty-Mansi Autonomous Okrug|Yugra;Khanty-Mansiysk;Ugra|autonomous okrug|
ru82|Чукотский автономный округ|Чукотский|Chukotka Autonomous Okrug|Chukotka|autonomous okrug|
ru83|Ямало-Ненецкий автономный округ|Ямало-Ненецкий|Yamalo-Nenets Autonomous Okrug|Yamalia|autonomous okrug|`;
export const RU = ROWS.trim().split('\n').map((l) => {
  const [c, ru, rs, en, alt, type, vi] = l.split('|');
  return { c, ru, rs, en, alt: alt ? alt.split(';') : [], type, vi: vi || null };
});
const U = Object.fromEntries(RU.map((u) => [u.c, u]));
const E = (en) => RU.find((u) => u.en === en);
const ok = (raw, u) => {
  const r = gradeRU(raw, u, RU);
  assert.equal(r.ok, true, `${raw} should be ${u.en}: ${JSON.stringify({ ...r, other: r.other?.en, candidates: r.candidates?.map((x) => x.en) })}`);
  return r;
};
const no = (raw, u, other = null) => {
  const r = gradeRU(raw, u, RU);
  assert.equal(r.ok, false, `${raw} should not be ${u.en}`);
  assert.equal(r.other?.c ?? null, other?.c ?? null, `${raw}: other is ${r.other?.en}, expected ${other?.en}`);
  return r;
};
const amb = (raw, codes, list = RU) => {
  const f = findRU(raw, list);
  assert.ok(f && f.ambiguous, `${raw} should be ambiguous: ${JSON.stringify(f?.unit?.en)}`);
  assert.deepEqual(f.ambiguous.map((u) => u.c).sort(), [...codes].sort(), raw);
};
// Names that are, on purpose, equally two units' in Latin letters: a hint, never a silent grade.
const SHARED = new Set(['Altay']);

test('fixture: 83 subjects, 21 + 9 + 46 + 2 + 1 + 4 by type, unique fields', () => {
  assert.equal(RU.length, 83);
  const n = (t) => RU.filter((u) => u.type === t).length;
  assert.deepEqual([n('republic'), n('krai'), n('oblast'), n('federal city'), n('autonomous oblast'), n('autonomous okrug')], [21, 9, 46, 2, 1, 4]);
  for (const f of ['c', 'ru', 'rs', 'en']) assert.equal(new Set(RU.map((u) => u[f])).size, 83, f);
});

test('every unit: ru, rs, en, romanized rs (BGN), romanized ru, alts and vi name it, and no other unit', () => {
  for (const u of RU) {
    const names = [u.ru, u.rs, u.en, romanize(u.rs), romanize(u.ru), romanize(u.rs, { signs: true }), ...u.alt, u.vi,
      u.ru.toUpperCase(), u.rs.toLowerCase(), u.en.toLowerCase(), u.en.toUpperCase()].filter(Boolean);
    for (const f of names) {
      if (SHARED.has(f)) continue;
      const r = gradeRU(f, u, RU);
      assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify({ other: r.other?.en, amb: r.candidates?.map((x) => x.en) })}`);
      assert.equal(r.msg, undefined, `${f} has no note`);
      for (const o of RU) if (o !== u) assert.equal(gradeRU(f, o, RU).ok, false, `${f} must not be ${o.en}`);
    }
  }
  // The one shared name: BGN of Алтай is Altay, which reads as both Altais.
  assert.deepEqual(romanize('Алтай'), 'Altay');
  const r = gradeRU('Altay', U.ru02, RU);
  assert.equal(r.ok, false); assert.equal(r.ambiguous, true); assert.equal(r.close, true);
});

test('romanize: Cyrillic to BGN/PCGN', () => {
  assert.equal(romanize('Челябинская'), 'Chelyabinskaya');
  assert.equal(romanize('Еврейская'), 'Yevreyskaya');
  assert.equal(romanize('Приморье'), 'Primorye');
  assert.equal(romanize('Приморье', { signs: true }), 'Primorʹye');
  assert.equal(romanize('Адыгея'), 'Adygeya');
  assert.equal(romanize('Хабаровский'), 'Khabarovskiy');
  assert.equal(romanize('Щёлково'), 'Shchëlkovo');
  assert.equal(romanize('Ханты-Мансийский'), 'Khanty-Mansiyskiy');
  assert.equal(romanize('Ульяновская'), 'Ulyanovskaya');
  assert.equal(romanize('Тверь', { signs: true }), 'Tverʹ');
  assert.equal(romanize('Республика Саха (Якутия)'), 'Respublika Sakha (Yakutiya)');
});

test('canon: BGN, ISO 9, scientific and loose spellings meet', () => {
  const same = (...xs) => assert.equal(new Set(xs.map((x) => canon(x))).size, 1, xs.join(' / '));
  same('Chelyabinsk', 'Čeljabinsk', 'Cheliabinsk', 'Челябинск', 'CHELYABINSK');
  same('Yakutiya', 'Jakutija', 'Iakutiia', 'Yakutia', 'Якутия', 'Âkutiâ');
  same('Khabarovsk', 'Habarovsk', 'Xabarovsk', 'Хабаровск');
  same('Shchelkovo', 'Ščelkovo', 'Schelkovo', 'Ŝëlkovo', 'Щёлково', 'Щелково');
  same('Tsaritsyn', 'Caricyn', 'Царицын');
  same('Ulyanovsk', "Ul'yanovsk", 'Uljanovsk', 'Ulianovsk', 'Ulʹânovsk');
  same('Khanty-Mansiysk', 'Khanty Mansiisk', 'Hanty-Mansijsk');
  same('Yevreyskaya', 'Evreiskaya', 'Jevrejskaja', 'Еврейская');
  same('Adygeya', 'Adygea', 'Adygeja');
  same('Primorye', "Primor'ye", 'Primorie', 'Primorʹe');
  same('Zhukovsky', 'Žukovskij', 'Zhukovskii', 'Zhukovskiy');
  same('Yuzhno', 'Južno', 'Iuzhno', 'Ûžno');
  same('Saint Petersburg', 'St. Petersburg', 'St Petersburg');
  same('Moskva', 'Moskwa');
});

test('Cyrillic: full, short, any case, ё, type words before or after, dash and bracket parts', () => {
  for (const s of ['Московская область', 'Московская', 'московская обл.', 'МОСКОВСКАЯ ОБЛАСТЬ', 'Московская обл']) ok(s, U.ru52);
  for (const s of ['Москва', 'г. Москва', 'город Москва', 'москва']) ok(s, U.ru77);
  for (const s of ['Республика Саха (Якутия)', 'Якутия', 'Саха', 'Республика Саха', 'Саха (Якутия)', 'республика саха якутия']) ok(s, U.ru14);
  for (const s of ['Ханты-Мансийский автономный округ — Югра', 'Ханты-Мансийский АО', 'Ханты Мансийский', 'Югра']) ok(s, U.ru81);
  for (const s of ['Кемеровская область — Кузбасс', 'Кузбасс', 'Кемеровская область']) ok(s, U.ru44);
  for (const s of ['Северная Осетия', 'Алания', 'Республика Северная Осетия — Алания', 'Северная Осетия-Алания']) ok(s, U.ru15);
  for (const s of ['Чувашия', 'Чувашская Республика', 'Чувашская Республика — Чувашия']) ok(s, U.ru21);
  for (const s of ['Еврейская АО', 'Еврейская автономная область', 'Еврейская']) ok(s, U.ru79);
  ok('Орловская', U.ru59); ok('Орловская обл.', U.ru59);
  ok('Тюменская', U.ru73); ok('Ямало-Ненецкий АО', U.ru83); ok('Ненецкий АО', U.ru80);
  ok('Mосква', U.ru77);                              // a Latin M among Cyrillic letters
  ok('Алтайский край', U.ru22); ok('Алтайский', U.ru22); ok('Алтай край', U.ru22);
  ok('Алтай', U.ru02); ok('Республика Алтай', U.ru02);
  ok('Краснодар', U.ru25);                           // the capital's name, as English uses it
  no('Москва', U.ru52, U.ru77); no('Московская', U.ru77, U.ru52);
  no('Ненецкий', U.ru83, U.ru80); no('Ямало-Ненецкий', U.ru80, U.ru83);
});

test('Latin: BGN, ISO 9, scientific, simple ASCII, with or without type words', () => {
  for (const s of ['Chelyabinsk Oblast', 'Chelyabinsk', 'Cheliabinsk', 'Čeljabinsk', 'Chelyabinskaya oblast', "Chelyabinskaya oblast'",
    'Čeljabinskaja oblastʹ', 'Chelyabinskaya', 'Chelyabinsk Region', 'chelyabinsk province']) ok(s, U.ru75);
  for (const s of ['Moscow Oblast', 'Moskovskaya oblast', 'Moskovskaya', 'Moskovskaja', 'Moscow Region', 'Moscow Province', 'Moskovskaia oblast']) ok(s, U.ru52);
  for (const s of ['Moscow', 'Moskva', 'Moscow City', 'City of Moscow', 'Gorod Moskva', 'Moskwa']) ok(s, U.ru77);
  for (const s of ['Sakha', 'Yakutia', 'Yakutiya', 'Jakutija', 'Sakha Republic', 'Republic of Sakha', 'Republic of Sakha (Yakutia)', 'Respublika Sakha (Yakutiya)', 'Saha']) ok(s, U.ru14);
  for (const s of ['Khabarovsk Krai', 'Khabarovsk', 'Habarovsk', 'Khabarovskiy kray', 'Khabarovsky Krai', 'Habarovskij kraj', 'Khabarovsk Territory']) ok(s, U.ru30);
  for (const s of ['Krasnoyarsk Krai', 'Krasnojarsk', 'Krasnoiarsk', 'Krasnoyarskiy kray', 'Krasnoyarsky']) ok(s, U.ru26);
  for (const s of ['Krasnodar Krai', 'Krasnodar', 'Krasnodarskiy kray', 'Krasnodarsky', 'Kuban']) ok(s, U.ru25);
  for (const s of ['Tatarstan', 'Republic of Tatarstan', 'Respublika Tatarstan', 'Tatarstan Republic', 'tatarstan respublika']) ok(s, U.ru16);
  for (const s of ['Nenets Autonomous Okrug', 'Nenets AO', 'Nenets', 'Nenetskiy avtonomnyy okrug', 'Nenetsky AO', 'Nenec']) ok(s, U.ru80);
  for (const s of ['Khanty-Mansi', 'Khanty-Mansi AO', 'Khanty-Mansiysk', 'Yugra', 'Ugra', 'Khanty-Mansiyskiy avtonomnyy okrug – Yugra', 'Hanty-Mansijskij']) ok(s, U.ru81);
  for (const s of ['Jewish Autonomous Oblast', 'Jewish AO', 'Jewish Oblast', 'Yevreyskaya avtonomnaya oblast', 'Evreiskaya', 'Jevrejskaja']) ok(s, U.ru79);
  for (const s of ['Primorsky Krai', 'Primorsky', 'Primorskiy kray', 'Primorye', "Primor'ye", 'Primorie']) ok(s, U.ru28);
  for (const s of ['Ulyanovsk Oblast', 'Ulyanovsk', "Ul'yanovskaya oblast'", 'Uljanovskaja', 'Ulianovsk']) ok(s, U.ru74);
  for (const s of ['Tver Oblast', "Tver'", 'Tverskaya', 'Tverskaja oblastʹ']) ok(s, U.ru70);
  for (const s of ['Oryol Oblast', 'Oryol', 'Orel', 'Orlovskaya oblast', 'Orjol']) ok(s, U.ru59);
  for (const s of ['Zabaykalsky Krai', 'Zabaykalsky', 'Zabaikalsky', "Zabaykal'skiy kray", 'Transbaikal', 'Zabaykalye']) ok(s, U.ru23);
  for (const s of ['Nizhny Novgorod Oblast', 'Nizhny Novgorod', 'Nizhniy Novgorod', 'Nizhegorodskaya oblast', 'Nizhegorodskaja']) ok(s, U.ru54);
  for (const s of ['Novgorod Oblast', 'Novgorod', 'Novgorodskaya']) ok(s, U.ru55);
  for (const s of ['Chuvash Republic', 'Chuvashia', 'Chuvashiya', 'Čuvašija', 'Chuvash']) ok(s, U.ru21);
  for (const s of ['North Ossetia', 'North Ossetia-Alania', 'North Ossetia–Alania', 'Alania', 'Severnaya Osetiya', 'Republic of North Ossetia']) ok(s, U.ru15);
  for (const s of ['Kabardino-Balkaria', 'Kabardino-Balkariya', 'Kabardino Balkarian Republic', 'Kabardino-Balkarskaya Respublika']) ok(s, U.ru07);
  for (const s of ['Karachay-Cherkessia', 'Karachay-Cherkess Republic', 'Karachayevo-Cherkesiya', 'Karačaevo-Čerkesija']) ok(s, U.ru09);
  for (const s of ['Adygea', 'Adygeya', 'Republic of Adygea', 'Adygeja']) ok(s, U.ru01);
  for (const s of ['Mari El', 'Mariy El', 'Mari-El', 'Mari El Republic', 'Marij El']) ok(s, U.ru12);
  for (const s of ['Tuva', 'Tyva', 'Tuva Republic', 'Respublika Tyva']) ok(s, U.ru17);
  for (const s of ['Chechnya', 'Chechen Republic', 'Chechenskaya Respublika', 'Čečnja']) ok(s, U.ru20);
  for (const s of ['Arkhangelsk Oblast', 'Arkhangelsk', 'Arhangelsk', "Arkhangel'skaya oblast'", 'Arxangelsk']) ok(s, U.ru32);
  for (const s of ['Tyumen Oblast', 'Tyumen', 'Tjumen', 'Tiumen', 'Tyumenskaya oblast']) ok(s, U.ru73);
  for (const s of ['Yaroslavl Oblast', 'Yaroslavl', 'Jaroslavl', 'Iaroslavl', "Yaroslavskaya oblast'"]) ok(s, U.ru76);
});

test('English and alternatives, Saint / St.', () => {
  for (const s of ['Saint Petersburg', 'St. Petersburg', 'St Petersburg', 'Sankt-Peterburg', 'Sankt Peterburg', 'Peterburg', 'St. Petersburg City']) ok(s, U.ru78);
  ok('Kemerovo Oblast — Kuzbass', U.ru44); ok('Sakha (Yakutia)', U.ru14); ok('Khanty-Mansi AO – Yugra', U.ru81);
  assert.equal(findRU('Altai (Kuzbass)', RU), null);
  ok('Bashkiria', U.ru03); ok('Bashkortostan', U.ru03); ok('Башкирия', U.ru03);
  ok('Kamchatka', U.ru24); ok('Chukotka', U.ru82); ok('Yamalia', U.ru83); ok('Kuzbass', U.ru44); ok('Udmurtia', U.ru18);
});

test('Vietnamese names, with or without diacritics', () => {
  for (const s of ['Mát-xcơ-va', 'Mat-xco-va', 'matxcova', 'MÁT XCƠ VA', 'Thành phố Mát-xcơ-va']) ok(s, U.ru77);
  for (const s of ['Xanh Pê-téc-bua', 'Xanh Pe-tec-bua', 'xanh pe tec bua']) ok(s, U.ru78);
  no('Mát-xcơ-va', U.ru52, U.ru77);
  no('Tỉnh Mát-xcơ-va', U.ru52);       // the province isn't the city, and the city isn't a tỉnh
});

test('look-alike and parent/child pairs never cross', () => {
  no('Moscow', U.ru52, U.ru77); no('Moscow Oblast', U.ru77, U.ru52); no('Moskva', U.ru52, U.ru77); no('Moskovskaya', U.ru77, U.ru52);
  no('Moscow Region', U.ru77, U.ru52); no('Moscow City', U.ru52, U.ru77);
  no('Saint Petersburg', U.ru49, U.ru78); no('Leningrad Oblast', U.ru78, U.ru49); no('Leningrad', U.ru78, U.ru49); no('Leningradskaya', U.ru78, U.ru49);
  no('Tyumen Oblast', U.ru81, U.ru73); no('Khanty-Mansi', U.ru73, U.ru81); no('Yamalo-Nenets', U.ru73, U.ru83);
  no('Arkhangelsk', U.ru80, U.ru32); no('Nenets', U.ru32, U.ru80); no('Nenets', U.ru83, U.ru80); no('Yamalo-Nenets', U.ru80, U.ru83);
  no('Altai Republic', U.ru22, U.ru02); no('Altai Krai', U.ru02, U.ru22); no('Altaysky Krai', U.ru02, U.ru22); no('Republic of Altai', U.ru22, U.ru02);
  no('Kabardino-Balkaria', U.ru09, U.ru07); no('Karachay-Cherkessia', U.ru07, U.ru09);
  no('North Ossetia', U.ru06, U.ru15); no('Ingushetia', U.ru15, U.ru06);
  no('Jewish Autonomous Oblast', U.ru30, U.ru79); no('Chuvashia', U.ru16, U.ru21); no('Sakha', U.ru66, U.ru14); no('Sakhalin', U.ru14, U.ru66);
  no('Khabarovsk', U.ru26, U.ru30); no('Krasnoyarsk', U.ru25, U.ru26); no('Krasnodar', U.ru26, U.ru25); no('Krasnodar', U.ru30, U.ru25);
  no('Nizhny Novgorod', U.ru55, U.ru54); no('Novgorod', U.ru54, U.ru55);
  no('Kursk', U.ru47, U.ru48); no('Kurgan', U.ru48, U.ru47); no('Omsk', U.ru71, U.ru57); no('Tomsk', U.ru57, U.ru71);
});

test('a type word must fit the unit', () => {
  no('Leningrad City', U.ru78); no('Leningrad City', U.ru49);
  no('Moskva oblast', U.ru77);          // no oblast is called Moskva; the city is no oblast
  no('Tatarstan Oblast', U.ru16); no('Kursk Krai', U.ru48);
  ok('Jewish Region', U.ru79); ok('Altai Territory', U.ru22); ok('Altai Region', U.ru22);
});

test('Altai alone is ambiguous: a hint, not ok', () => {
  for (const s of ['Altai', 'Altay', 'Altaj', 'ALTAI']) amb(s, ['ru02', 'ru22']);
  const r = gradeRU('Altai', U.ru02, RU);
  assert.equal(r.ok, false); assert.equal(r.other, null); assert.equal(r.ambiguous, true); assert.equal(r.close, true);
  assert.match(r.msg, /Altai Republic/); assert.match(r.msg, /Altai Krai/);
  assert.equal(gradeRU('Altai', U.ru77, RU).close, false);
  assert.equal(gradeRU('Altai', U.ru22, RU).close, true);
});

test('one typo on 6+ letters, only when one unit fits', () => {
  const r = ok('Chelyabinks', U.ru75); assert.equal(r.near, true); assert.match(r.msg, /one letter off/);
  ok('Krasnoyrsk', U.ru26); ok('Novosibrsk', U.ru56); ok('Vologda Oblst', U.ru38);
  const o = gradeRU('Krasnoyrsk', U.ru25, RU); assert.equal(o.ok, false); assert.equal(o.other, U.ru26); assert.equal(o.near, true);
  assert.equal(findRU('Omks', RU), null);          // under 6 letters
  assert.equal(findRU('Tul', RU), null);
});

test('rubbish names nothing; missing fields do not crash', () => {
  for (const s of ['', '  ', 'Russia', 'Oblast', 'Krai', 'Republic', 'область', 'край', '123', 'Siberia', 'Ossetia', 'Москв', 'Novo'])
    assert.equal(findRU(s, RU), null, JSON.stringify(s));
  assert.deepEqual(gradeRU('', U.ru01, RU), { ok: false, other: null });
  const thin = [{ c: 'x1', ru: 'Тульская область' }, { c: 'x2', en: 'Tver Oblast' }, { c: 'x3', rs: 'Омская', alt: null, vi: undefined }];
  assert.equal(gradeRU('Tulskaya', thin[0], thin).ok, true); assert.equal(gradeRU('Тульская', thin[0], thin).ok, true);
  assert.equal(gradeRU('Тверская', thin[1], thin).ok, false);
  assert.equal(gradeRU('Tver', thin[1], thin).ok, true);
  assert.equal(gradeRU('Omskaya', thin[2], thin).ok, true);
  assert.deepEqual(gradeRU('Tula', thin[0], null), { ok: false, other: null });
});

test('index is memoised per units array and works on a copy', () => {
  const copy = RU.map((u) => ({ ...u }));
  assert.equal(gradeRU('Moscow', copy[76], copy).ok, true);
  assert.equal(gradeRU('Moscow', U.ru77, copy).ok, false);
});

// The real table, when russia_table.py and python3 are there: the same rules on the app's own data.
const TABLE = (() => {
  const dir = fileURLToPath(new URL('.', import.meta.url));
  if (!existsSync(dir + 'russia_table.py')) return null;
  try {
    const py = `import json,sys; sys.path.insert(0, ${JSON.stringify(dir)}); import russia_table as t
f = getattr(t, 'units_ru', None) or getattr(t, 'units', None)
print(json.dumps(f(), ensure_ascii=False, default=str))`;
    const out = JSON.parse(execFileSync('python3', ['-I', '-c', py], { encoding: 'utf8' }));
    return Array.isArray(out) && out.length ? out : null;
  } catch { return null; }
})();
test('russia_table.py: every name of every unit grades ok and no other; Altai is a hint', { skip: !TABLE && 'russia_table.py (units() / units_ru()) or python3 not available' }, () => {
  assert.equal(TABLE.length, 83);
  for (const u of TABLE) {
    const names = [u.ru, u.rs, u.en, u.rs && romanize(u.rs), u.ru && romanize(u.ru), ...(u.alt || []), u.vi].filter(Boolean);
    for (const f of names) {
      if (SHARED.has(f)) continue;
      const r = gradeRU(f, u, TABLE);
      assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify({ other: r.other?.en, amb: r.candidates?.map((x) => x.en) })}`);
      for (const o of TABLE) if (o !== u) assert.equal(gradeRU(f, o, TABLE).ok, false, `${f} must not be ${o.en}`);
    }
  }
  assert.ok(findRU('Altai', TABLE)?.ambiguous, 'Altai is ambiguous');
});
