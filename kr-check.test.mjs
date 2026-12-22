// node --test   (from the work folder)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { gradeKR, findKR, canon, romanize } from './kr-check.js';

// FIXTURE (from memory, for these tests only; the app's data is korea_table.py):
// c|hangul|short|hanja|ro|rr|mr|alt (;-separated)|en
const NORTH_ROWS = `
kp01|평양직할시||平壤直轄市|Phyongyang|Pyeongyang|P'yŏngyang|Pyongyang|Pyongyang
kp02|라선특별시||羅先特別市|Rason|Raseon|Rasŏn|Rajin-Sonbong|Rason
kp03|남포특별시||南浦特別市|Nampho|Nampo|Namp'o||Nampo
kp04|개성특급시||開城特級市|Kaesong|Gaeseong|Kaesŏng||Kaesong
kp05|평안남도|평남|平安南道|Phyongannam|Pyeongannam|P'yŏngan-namdo||South Phyongan
kp06|평안북도|평북|平安北道|Phyonganbuk|Pyeonganbuk|P'yŏngan-bukto||North Phyongan
kp07|자강도||慈江道|Jagang|Jagang|Chagang||Chagang
kp08|량강도||兩江道|Ryanggang|Yanggang|Ryanggang||Ryanggang
kp09|함경남도|함남|咸鏡南道|Hamgyongnam|Hamgyeongnam|Hamgyŏng-namdo||South Hamgyong
kp10|함경북도|함북|咸鏡北道|Hamgyongbuk|Hamgyeongbuk|Hamgyŏng-bukto||North Hamgyong
kp11|황해남도|황남|黃海南道|Hwanghaenam|Hwanghaenam|Hwanghae-namdo||South Hwanghae
kp12|황해북도|황북|黃海北道|Hwanghaebuk|Hwanghaebuk|Hwanghae-bukto||North Hwanghae
kp13|강원도||江原道|Kangwon|Gangwon|Kangwŏn||Kangwon`;
const SOUTH_ROWS = `
kr11|서울특별시|||Seoul|Seoul|Sŏul||Seoul
kr21|부산광역시||釜山廣域市|Busan|Busan|Pusan|Pusan|Busan
kr22|대구광역시||大邱廣域市|Daegu|Daegu|Taegu|Taegu|Daegu
kr23|인천광역시||仁川廣域市|Incheon|Incheon|Inch'ŏn|Inchon|Incheon
kr25|대전광역시||大田廣域市|Daejeon|Daejeon|Taejŏn|Taejon|Daejeon
kr26|울산광역시||蔚山廣域市|Ulsan|Ulsan|Ulsan||Ulsan
kr29|세종특별자치시||世宗特別自治市|Sejong|Sejong|Sejong||Sejong
kr31|경기도||京畿道|Gyeonggi|Gyeonggi|Kyŏnggi|Kyonggi|Gyeonggi
kr32|강원특별자치도|강원|江原特別自治道|Gangwon|Gangwon|Kangwŏn|Kangwon;강원도|Gangwon
kr33|충청북도|충북|忠淸北道|Chungcheongbuk|Chungcheongbuk|Ch'ungch'ŏng-bukto|Chungbuk|North Chungcheong
kr34|충청남도|충남|忠淸南道|Chungcheongnam|Chungcheongnam|Ch'ungch'ŏng-namdo|Chungnam|South Chungcheong
kr35|전북특별자치도|전북|全北特別自治道|Jeonbuk|Jeonbuk|Chŏnbuk|전라북도;全羅北道;Jeollabuk-do;Chŏlla-bukto;North Jeolla|Jeonbuk
kr36|전남광주통합특별시|전남광주|全南光州統合特別市|Jeonnam-Gwangju|Jeonnamgwangju|Chŏnnam-Kwangju|전남;광주;전라남도;광주광역시;全羅南道;光州;Jeonnam;Gwangju;Kwangju;Jeollanam-do;Chŏlla-namdo;South Jeolla|Jeonnam-Gwangju
kr37|경상북도|경북|慶尙北道|Gyeongsangbuk|Gyeongsangbuk|Kyŏngsang-bukto|Gyeongbuk|North Gyeongsang
kr38|경상남도|경남|慶尙南道|Gyeongsangnam|Gyeongsangnam|Kyŏngsang-namdo|Gyeongnam|South Gyeongsang
kr39|제주특별자치도|제주|濟州特別自治道|Jeju|Jeju|Cheju|Cheju;제주도|Jeju`;
const parse = (rows) => rows.trim().split('\n').map((l) => {
  const [c, hangul, short, hanja, ro, rr, mr, alt, en] = l.split('|');
  return { c, hangul, short, hanja, ro, rr, mr, alt: alt ? alt.split(';') : [], en };
});
export const KP = parse(NORTH_ROWS), KR = parse(SOUTH_ROWS);
const by = (list) => Object.fromEntries(list.map((u) => [u.c, u]));
const N = by(KP), S = by(KR);
const unitsOf = (u) => (KP.includes(u) ? KP : KR);
const ok = (raw, u) => { const r = gradeKR(raw, u, unitsOf(u)); assert.equal(r.ok, true, `${raw} should be ${u.en}: ${JSON.stringify({ ...r, other: r.other?.en, candidates: undefined })}`); return r; };
const no = (raw, u, other = null) => {
  const r = gradeKR(raw, u, unitsOf(u));
  assert.equal(r.ok, false, `${raw} should not be ${u.en}`);
  assert.equal(r.other?.c ?? null, other?.c ?? null, `${raw}: other`);
  return r;
};
const amb = (raw, list, codes) => {
  const f = findKR(raw, list);
  assert.ok(f && f.ambiguous, `${raw} should be ambiguous: ${JSON.stringify(f?.unit?.en)}`);
  assert.deepEqual(f.ambiguous.map((u) => u.c).sort(), codes.sort(), raw);
};

test('fixture: 13 + 16 units, unique fields', () => {
  assert.equal(KP.length, 13); assert.equal(KR.length, 16);
  for (const list of [KP, KR]) for (const f of ['c', 'hangul', 'ro', 'en'])
    assert.equal(new Set(list.map((u) => u[f])).size, list.length, f);
});

test('every unit: each field and alt names it, and nothing else in its country', () => {
  for (const list of [KP, KR]) for (const u of list) {
    for (const f of [u.hangul, u.short, u.hanja, u.ro, u.rr, u.mr, u.en, ...u.alt, u.ro.toUpperCase(), u.en.toLowerCase()].filter(Boolean)) {
      const r = gradeKR(f, u, list);
      assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify(r.other?.en)}`);
      assert.equal(r.msg, undefined, `${f} has no note`);
    }
    for (const o of list) if (o !== u) assert.equal(gradeKR(u.hangul, o, list).other, u, `${u.hangul} is other for ${o.en}`);
  }
  for (const list of [KP, KR]) assert.equal(new Set(list.map((u) => canon(u.rr))).size, list.length, 'canonical spellings are distinct');
});

test('romanize: Hangul to RR', () => {
  assert.equal(romanize('경상북'), 'gyeongsangbuk'); assert.equal(romanize('전라'), 'jeolla'); assert.equal(romanize('서울'), 'seoul');
  assert.equal(romanize('강원'), 'gangwon'); assert.equal(romanize('량강'), 'ryanggang'); assert.equal(romanize('충청'), 'chungcheong');
  assert.equal(romanize('제주'), 'jeju'); assert.equal(romanize('인천'), 'incheon');
});

test('canon: RR, MR and DPRK spellings meet', () => {
  const same = (...xs) => assert.equal(new Set(xs.map(canon)).size, 1, xs.join(' / '));
  same('Pyeongyang', "P'yŏngyang", 'Phyongyang', 'Pyongyang', 'P’yŏngyang');
  same('Gyeongsangbuk-do', 'Kyŏngsang-bukto', 'Kyongsang-pukto', 'gyeongsang bukdo');
  same('Chungcheongnam-do', "Ch'ungch'ŏng-namdo", 'Chungchongnamdo');
  same('Jeollanam-do', 'Chŏlla-namdo', 'Chollanamdo');
  same('Busan', 'Pusan'); same('Daegu', 'Taegu'); same('Incheon', "Inch'ŏn", 'Inchon'); same('Daejeon', 'Taejŏn', 'Taejon');
  same('Gwangju', 'Kwangju'); same('Jeju', 'Cheju'); same('Gyeonggi', 'Kyŏnggi', 'Kyonggi'); same('Seoul', 'Sŏul');
  same('Hamgyeong', 'Hamgyŏng', 'Hamgyong'); same('Nampo', 'Nampho', "Namp'o"); same('Gaeseong', 'Kaesŏng', 'Kaesong');
});

test('Hangul: full, without suffix, short, short + 도/시, spaces', () => {
  ok('경상북도', S.kr37); ok('경상북', S.kr37); ok('경북', S.kr37); ok('경북도', S.kr37); ok('경 상 북 도', S.kr37);
  ok('서울특별시', S.kr11); ok('서울', S.kr11); ok('서울시', S.kr11);
  ok('부산', S.kr21); ok('부산광역시', S.kr21); ok('부산시', S.kr21);
  ok('세종', S.kr29); ok('세종특별자치시', S.kr29); ok('세종시', S.kr29);
  ok('강원특별자치도', S.kr32); ok('강원', S.kr32); ok('강원도', S.kr32);
  ok('제주', S.kr39); ok('제주도', S.kr39); ok('제주특별자치도', S.kr39);
  ok('전북', S.kr35); ok('전라북도', S.kr35); ok('전북특별자치도', S.kr35); ok('전북도', S.kr35);
  ok('평양', N.kp01); ok('평양직할시', N.kp01); ok('평양시', N.kp01);
  ok('라선', N.kp02); ok('나선', N.kp02); ok('나선특별시', N.kp02); ok('라선시', N.kp02);
  ok('개성', N.kp04); ok('개성특급시', N.kp04); ok('개성시', N.kp04);
  ok('평남', N.kp05); ok('평안남도', N.kp05); ok('평북', N.kp06); ok('함북', N.kp10); ok('황남', N.kp11);
  ok('량강도', N.kp08); ok('양강도', N.kp08); ok('양강', N.kp08);
  ok('강원도', N.kp13); ok('강원', N.kp13);
  no('서울도', S.kr11); no('경북시', S.kr37);     // a suffix of the other kind
  no('경상', S.kr37); no('경상북도', S.kr38, S.kr37); no('경남', S.kr37, S.kr38);
  no('ㄱㅕㅇ', S.kr37);                              // loose jamo
});

test('Hanja: with or without suffix, short, variants', () => {
  ok('慶尙北道', S.kr37); ok('慶尙北', S.kr37); ok('慶北', S.kr37); ok('慶尚北道', S.kr37);   // 尚 / 尙
  ok('忠淸南道', S.kr34); ok('忠清南道', S.kr34); ok('忠南', S.kr34);
  ok('釜山', S.kr21); ok('釜山廣域市', S.kr21); ok('釜山広域市', S.kr21); ok('釜山市', S.kr21);
  ok('濟州', S.kr39); ok('済州', S.kr39); ok('濟州道', S.kr39);
  ok('平壤', N.kp01); ok('平壌', N.kp01); ok('平壤直轄市', N.kp01);
  ok('黃海南道', N.kp11); ok('黄海南道', N.kp11); ok('黃南', N.kp11);
  ok('兩江道', N.kp08); ok('両江道', N.kp08); ok('江原道', N.kp13); ok('江原', S.kr32);
  ok('全南光州', S.kr36); ok('光州', S.kr36); ok('全羅南道', S.kr36); ok('全羅北道', S.kr35);
  ok('羅先', N.kp02); ok('\uF90F先', N.kp02);       // compatibility ideograph 羅
  no('慶北', S.kr38, S.kr37); no('慶尙', S.kr37);
});

test('Latin: RR, MR, DPRK, with or without -do / -si, case, hyphens, spaces', () => {
  for (const s of ['Gyeongsangbuk-do', 'Gyeongsangbuk', 'gyeongsang-bukdo', 'Kyŏngsang-bukto', 'Kyongsangbukto', 'GYEONGSANGBUK-DO',
    'Gyeongbuk', 'North Gyeongsang', 'north gyeongsang province', 'Gyeongsang North', 'Gyeongsangbuk-do Province', 'Kyongbuk'])
    ok(s, S.kr37);
  for (const s of ['Phyongannam', 'Pyeongannam-do', "P'yŏngan-namdo", 'South Phyongan', 'South Pyongan', 'Pyongannamdo', 'Phyongnam', 'Pyeongnam'])
    ok(s, N.kp05);
  for (const s of ['Seoul', 'Seoul-si', 'Seoul City', 'Seoul Special City', 'Seoul Teukbyeolsi', 'Sŏul', 'seoul-teukbyeol-si'])
    ok(s, S.kr11);
  for (const s of ['Busan Metropolitan City', 'Busan-gwangyeoksi', 'Pusan', 'Pusan-si']) ok(s, S.kr21);
  for (const s of ['Pyongyang', 'Phyongyang', "P'yŏngyang", 'Pyeongyang', 'Pyongyang Directly Governed City', 'Pyongyang-si']) ok(s, N.kp01);
  for (const s of ['Jeju', 'Jeju-do', 'Cheju', 'Cheju-do', 'Jeju Special Self-Governing Province', 'Jeju Province']) ok(s, S.kr39);
  for (const s of ['Gangwon', 'Gangwon-do', 'Kangwon', "Kangwŏn-do", 'Gangwon State']) ok(s, S.kr32);
  for (const s of ['Kangwon', 'Gangwon-do', 'Kangwon Province']) ok(s, N.kp13);
  for (const s of ['Ryanggang', 'Yanggang', 'Ryanggang-do']) ok(s, N.kp08);
  for (const s of ['Jagang', 'Chagang', 'Chagang-do']) ok(s, N.kp07);
  for (const s of ['Nampho', 'Nampo', 'Namp’o']) ok(s, N.kp03);
  for (const s of ['Sejong', 'Sejong City', 'Sejong Special Self-Governing City']) ok(s, S.kr29);
  no('Seoul-do', S.kr11); no('Gyeonggi City', S.kr31);   // a suffix of the other kind
});

test('old spellings', () => {
  ok('Pusan', S.kr21); ok('Taegu', S.kr22); ok('Inchon', S.kr23); ok('Taejon', S.kr25); ok('Kwangju', S.kr36);
  ok('Cheju', S.kr39); ok('Kyonggi', S.kr31); ok('Kyonggi-do', S.kr31); ok('Chollabukto', S.kr35); ok('Chungchongbuk-do', S.kr33);
});

test('Jeonnam-Gwangju: the merged unit takes either half', () => {
  const u = S.kr36;
  for (const s of ['Jeonnam', 'Gwangju', '전남', '광주', 'South Jeolla', 'Jeollanam-do', 'Jeonnam-Gwangju', 'Jeonnam Gwangju',
    '전남광주', '전남광주통합특별시', '광주광역시', '전라남도', '전남도', 'Kwangju', 'Gwangju City', 'Jeonnam-do', 'Chŏlla-namdo', 'Chonnam'])
    ok(s, u);
  no('Jeonbuk', u, S.kr35); no('North Jeolla', u, S.kr35); no('전북', u, S.kr35);
  no('Gwangju', S.kr35, u); no('전남', S.kr35, u);
});

test('North/South pairs never cross-accept', () => {
  const pairs = [[N.kp06, N.kp05, 'Phyongan', 'Pyeongan'], [N.kp10, N.kp09, 'Hamgyong', 'Hamgyeong'], [N.kp12, N.kp11, 'Hwanghae', 'Hwanghae'],
    [S.kr37, S.kr38, 'Gyeongsang', 'Kyongsang'], [S.kr33, S.kr34, 'Chungcheong', "Ch'ungch'ŏng"], [S.kr35, S.kr36, 'Jeolla', 'Cholla']];
  for (const [n, s, a, b] of pairs) {
    for (const st of [a, b]) {
      no(`North ${st}`, s, n); no(`South ${st}`, n, s);
      no(`${st}buk-do`, s, n); no(`${st}nam-do`, n, s);
      no(`${st} North`, s, n);
    }
    no(n.hangul, s, n); no(s.hangul, n, s);
    if (n.short && s.short) { no(n.short, s, n); no(s.short, n, s); }
  }
});

test('a bare pair name is ambiguous: a hint, not ok', () => {
  amb('Hamgyong', KP, ['kp09', 'kp10']); amb('Hamgyeong-do', KP, ['kp09', 'kp10']); amb('함경', KP, ['kp09', 'kp10']); amb('함경도', KP, ['kp09', 'kp10']);
  amb('咸鏡', KP, ['kp09', 'kp10']); amb('咸鏡道', KP, ['kp09', 'kp10']);
  amb('Phyongan', KP, ['kp05', 'kp06']); amb('평안도', KP, ['kp05', 'kp06']); amb('Hwanghae', KP, ['kp11', 'kp12']); amb('황해도', KP, ['kp11', 'kp12']);
  amb('Gyeongsang', KR, ['kr37', 'kr38']); amb('Gyeongsang-do', KR, ['kr37', 'kr38']); amb('경상도', KR, ['kr37', 'kr38']);
  amb('Chungcheong', KR, ['kr33', 'kr34']); amb('충청도', KR, ['kr33', 'kr34']); amb('Jeolla', KR, ['kr35', 'kr36']); amb('전라도', KR, ['kr35', 'kr36']);
  const r = gradeKR('Hamgyong', N.kp09, KP);
  assert.equal(r.ok, false); assert.equal(r.other, null); assert.equal(r.ambiguous, true); assert.equal(r.close, true);
  assert.match(r.msg, /South Hamgyong/); assert.match(r.msg, /North Hamgyong/);
  assert.equal(gradeKR('Hamgyong', N.kp01, KP).close, false);
});

test('one typo on 6+ letters, only when one unit fits', () => {
  const r = ok('Gyeongsanbuk', S.kr37); assert.equal(r.near, true); assert.match(r.msg, /one letter off/);
  ok('Chungchongbuk', S.kr33); ok('Incheonn', S.kr23); ok('Ryangang', N.kp08);
  const o = gradeKR('Gyeongsanbuk', S.kr38, KR); assert.equal(o.ok, false); assert.equal(o.other, S.kr37); assert.equal(o.near, true);
  assert.equal(findKR('Busn', KR), null);      // under 6 letters
  assert.equal(findKR('Seol', KR), null);
});

test('rubbish and mixtures name nothing', () => {
  for (const s of ['', '  ', 'Korea', 'North', 'South', 'do', 'province', '도', '시', '道', '서울seoul', '釜山부산', '123', 'Chosŏn'])
    assert.equal(findKR(s, KR), null, JSON.stringify(s));
  for (const s of ['Seoul', 'Busan', '서울', 'Jeju', 'Gyeongbuk']) assert.equal(findKR(s, KP), null, `${s} is not in the North`);
  for (const s of ['Pyongyang', 'Rason', '평양', 'Hamgyong']) assert.equal(findKR(s, KR), null, `${s} is not in the South`);
  assert.deepEqual(gradeKR('', S.kr11, KR), { ok: false, other: null });
});

test('index is memoised per units array and works on a copy', () => {
  const copy = KR.map((u) => ({ ...u }));
  assert.equal(gradeKR('Seoul', copy[0], copy).ok, true);
  assert.equal(gradeKR('Seoul', S.kr11, copy).ok, false);
});

// The real table, when korea_table.py and python3 are there: the same rules on the app's own data.
const TABLE = (() => {
  const dir = fileURLToPath(new URL('.', import.meta.url));
  if (!existsSync(dir + 'korea_table.py')) return null;
  try {
    const py = `import json,sys; sys.path.insert(0, ${JSON.stringify(dir)}); import korea_table as t; print(json.dumps({'kp': t.units_kp(), 'kr': t.units_kr()}, ensure_ascii=False, default=str))`;
    return JSON.parse(execFileSync('python3', ['-I', '-c', py], { encoding: 'utf8' }));
  } catch { return null; }
})();
test('korea_table.py: every name of every unit grades ok, pairs never cross, stems are hints', { skip: !TABLE && 'korea_table.py or python3 not available' }, () => {
  for (const list of [TABLE.kp, TABLE.kr]) {
    for (const u of list) {
      const names = [u.hangul, u.short, u.hanja, u.hanjaBase, u.ro, u.rr, u.mr, u.en, ...(u.alt || []), ...(u.altKo || [])].filter(Boolean);
      for (const f of names) {
        const r = gradeKR(f, u, list);
        assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify({ other: r.other?.en, msg: r.msg })}`);
        assert.equal(r.msg, undefined, `${f}: no note`);
        for (const o of list) if (o !== u) assert.equal(gradeKR(f, o, list).ok, false, `${f} must not be ${o.en}`);
      }
    }
  }
  const E = (list, en) => list.find((u) => u.en === en);
  for (const [list, st] of [[TABLE.kp, 'Phyongan'], [TABLE.kp, 'Hamgyong'], [TABLE.kp, 'Hwanghae'], [TABLE.kr, 'Gyeongsang'], [TABLE.kr, 'Chungcheong']]) {
    const n = E(list, `North ${st}`), s = E(list, `South ${st}`);
    assert.ok(n && s, st);
    assert.equal(gradeKR(`North ${st}`, s, list).other, n); assert.equal(gradeKR(`South ${st}`, n, list).other, s);
    assert.ok(findKR(st, list)?.ambiguous, `${st} is ambiguous`);
  }
  const jg = TABLE.kr.find((u) => u.hangul.startsWith('전남광주')), jb = TABLE.kr.find((u) => u.hangul.startsWith('전북'));
  for (const s of ['Jeonnam', 'Gwangju', '전남', '광주', 'South Jeolla']) assert.equal(gradeKR(s, jg, TABLE.kr).ok, true, s);
  assert.equal(gradeKR('North Jeolla', jg, TABLE.kr).other, jb); assert.equal(gradeKR('South Jeolla', jb, TABLE.kr).other, jg);
  assert.ok(findKR('Jeolla', TABLE.kr)?.ambiguous); assert.ok(findKR('전라도', TABLE.kr)?.ambiguous);
});
