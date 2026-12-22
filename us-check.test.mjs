// node us-check.test.mjs   (or node --test, from the work folder)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { existsSync } from 'node:fs';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { gradeUS, findUS, key } from './us-check.js';

// FIXTURE (for these tests only; the app's data is us_table.py): the 50 states and DC.
// c|usps|en|type|abbreviations (;-separated, the traditional ones)|vi
const ROWS = `
01|AL|Alabama|state|Ala.|
02|AK|Alaska|state||
04|AZ|Arizona|state|Ariz.|
05|AR|Arkansas|state|Ark.|
06|CA|California|state|Calif.|
08|CO|Colorado|state|Colo.|
09|CT|Connecticut|state|Conn.|
10|DE|Delaware|state|Del.|
11|DC|District of Columbia|district|D.C.|Hoa Thịnh Đốn
12|FL|Florida|state|Fla.|
13|GA|Georgia|state|Ga.|
15|HI|Hawaii|state||Hạ Uy Di
16|ID|Idaho|state||
17|IL|Illinois|state|Ill.|
18|IN|Indiana|state|Ind.|
19|IA|Iowa|state||
20|KS|Kansas|state|Kan.;Kans.|
21|KY|Kentucky|commonwealth|Ky.|
22|LA|Louisiana|state|La.|
23|ME|Maine|state||
24|MD|Maryland|state|Md.|
25|MA|Massachusetts|commonwealth|Mass.|
26|MI|Michigan|state|Mich.|
27|MN|Minnesota|state|Minn.|
28|MS|Mississippi|state|Miss.|
29|MO|Missouri|state|Mo.|
30|MT|Montana|state|Mont.|
31|NE|Nebraska|state|Neb.;Nebr.|
32|NV|Nevada|state|Nev.|
33|NH|New Hampshire|state|N.H.|
34|NJ|New Jersey|state|N.J.|
35|NM|New Mexico|state|N.M.;N.Mex.|
36|NY|New York|state|N.Y.|Nữu Ước
37|NC|North Carolina|state|N.C.|
38|ND|North Dakota|state|N.D.;N.Dak.|
39|OH|Ohio|state||
40|OK|Oklahoma|state|Okla.|
41|OR|Oregon|state|Ore.;Oreg.|
42|PA|Pennsylvania|commonwealth|Pa.;Penn.;Penna.|
44|RI|Rhode Island|state|R.I.|
45|SC|South Carolina|state|S.C.|
46|SD|South Dakota|state|S.D.;S.Dak.|
47|TN|Tennessee|state|Tenn.|
48|TX|Texas|state|Tex.|
49|UT|Utah|state||
50|VT|Vermont|state|Vt.|
51|VA|Virginia|commonwealth|Va.|
53|WA|Washington|state|Wash.|
54|WV|West Virginia|state|W.Va.|
55|WI|Wisconsin|state|Wis.;Wisc.|
56|WY|Wyoming|state|Wyo.|`;
const FIX = ROWS.trim().split('\n').map((l) => {
  const [c, usps, en, type, ab, vi] = l.split('|');
  return { c, usps, en, type, ab: ab ? ab.split(';') : [], vi: vi || null };
});
export const US = FIX.map(({ ab, ...u }) => ({ ...u, alt: [] }));
const AB = Object.fromEntries(FIX.map((u) => [u.usps, u.ab]));
const S = Object.fromEntries(US.map((u) => [u.usps, u]));
const ok = (raw, u, list = US) => {
  const r = gradeUS(raw, u, list);
  assert.equal(r.ok, true, `${raw} should be ${u.en}: ${JSON.stringify({ ...r, other: r.other?.en, candidates: r.candidates?.map((x) => x.en) })}`);
  return r;
};
const no = (raw, u, other = null) => {
  const r = gradeUS(raw, u, US);
  assert.equal(r.ok, false, `${raw} should not be ${u.en}`);
  assert.equal(r.other?.c ?? null, other?.c ?? null, `${raw}: other is ${r.other?.en}, expected ${other?.en}`);
  return r;
};
const nothing = (raw) => assert.equal(findUS(raw, US)?.unit, undefined, `${raw} names no unit`);

test('fixture: 50 states + DC, unique codes and names, the four commonwealths', () => {
  assert.equal(US.length, 51);
  for (const f of ['c', 'usps', 'en']) assert.equal(new Set(US.map((u) => u[f])).size, 51, f);
  assert.deepEqual(US.filter((u) => u.type === 'commonwealth').map((u) => u.usps), ['KY', 'MA', 'PA', 'VA']);
  assert.equal(US.filter((u) => u.type === 'district').length, 1);
});

test('every unit: name, USPS code, abbreviations and vi name it, and no other unit', () => {
  for (const u of US) {
    const forms = [u.en, u.en.toUpperCase(), u.en.toLowerCase(), u.en.replace(/ /g, ''), ` ${u.en}. `,
      u.usps, u.usps.toLowerCase(), u.usps.split('').join('.') + '.', u.usps[0] + ' ' + u.usps[1],
      ...AB[u.usps], ...AB[u.usps].map((a) => a.replace(/\./g, '')), ...AB[u.usps].map((a) => a.toUpperCase()),
      u.vi, u.vi && key(u.vi)].filter(Boolean);
    for (const f of forms) {
      const r = gradeUS(f, u, US);
      assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify({ other: r.other?.en, amb: r.candidates?.map((x) => x.en) })}`);
      assert.equal(r.msg, undefined, `${f} has no note`);
      assert.equal(r.near, undefined, `${f} is exact`);
      for (const o of US) if (o !== u) assert.equal(gradeUS(f, o, US).ok, false, `${f} must not be ${o.en}`);
    }
  }
});

test('the traditional abbreviations, one by one', () => {
  const T = { AL: 'Ala.', AZ: 'Ariz.', AR: 'Ark.', CA: 'Calif.', CO: 'Colo.', CT: 'Conn.', DE: 'Del.', FL: 'Fla.', GA: 'Ga.',
    IL: 'Ill.', IN: 'Ind.', KS: 'Kan.', KY: 'Ky.', LA: 'La.', MD: 'Md.', MA: 'Mass.', MI: 'Mich.', MN: 'Minn.', MS: 'Miss.',
    MO: 'Mo.', MT: 'Mont.', NE: 'Neb.', NV: 'Nev.', NH: 'N.H.', NJ: 'N.J.', NM: 'N.M.', NY: 'N.Y.', NC: 'N.C.', ND: 'N.D.',
    OK: 'Okla.', OR: 'Ore.', PA: 'Pa.', RI: 'R.I.', SC: 'S.C.', SD: 'S.D.', TN: 'Tenn.', TX: 'Tex.', VT: 'Vt.', VA: 'Va.',
    WA: 'Wash.', WV: 'W.Va.', WI: 'Wis.', WY: 'Wyo.' };
  for (const [c, a] of Object.entries(T)) ok(a, S[c]);
  for (const [a, c] of [['Kans.', 'KS'], ['Nebr.', 'NE'], ['N.Mex.', 'NM'], ['N. Mex.', 'NM'], ['N.Dak.', 'ND'], ['S.Dak.', 'SD'],
    ['Oreg.', 'OR'], ['Penn.', 'PA'], ['Penna.', 'PA'], ['Wisc.', 'WI'], ['W. Va.', 'WV'], ['W Va', 'WV'], ['wva', 'WV'],
    ['N. Carolina', 'NC'], ['S. Carolina', 'SC'], ['N. Dakota', 'ND'], ['S Dakota', 'SD'], ['W. Virginia', 'WV'], ['Calif', 'CA']]) ok(a, S[c]);
  // without a table's help: abbreviations work from the USPS code alone
  ok('Mass', S.MA); ok('miss.', S.MS); ok('Wash', S.WA); ok('Ind', S.IN); ok('ILL.', S.IL);
});

test('wrappers: State of, Commonwealth of, … State, Bang / Tiểu bang', () => {
  for (const s of ['State of California', 'the State of California', 'California State', 'Bang California', 'Tiểu bang California',
    'tieu bang california', 'Bang Calif.']) ok(s, S.CA);
  for (const s of ['New York State', 'State of New York', 'Tiểu bang New York', 'Bang Nữu Ước', 'NY State']) ok(s, S.NY);
  for (const s of ['Washington State', 'State of Washington', 'Tiểu bang Washington']) ok(s, S.WA);
  for (const s of ['Commonwealth of Virginia', 'Commonwealth of Massachusetts', 'The Commonwealth of Pennsylvania', 'Kentucky Commonwealth'])
    assert.equal(gradeUS(s, US.find((u) => s.includes(u.en)), US).ok, true, s);
  no('State of Virginia', S.WV, S.VA);
});

test('DC: every way of writing it; plain Washington is the state, with a note both ways', () => {
  for (const s of ['Washington DC', 'Washington, D.C.', 'Washington D.C.', 'washington dc', 'D.C.', 'DC', 'd c', 'District of Columbia',
    'district of columbia', 'Hoa Thịnh Đốn', 'Hoa Thinh Don', 'hoa thinh don', 'Washington, District of Columbia']) ok(s, S.DC);
  const r = no('Washington', S.DC, S.WA);
  assert.match(r.msg, /Washington, D\.C\./);
  const r2 = no('Washington DC', S.WA, S.DC);
  assert.match(r2.msg, /plain Washington/);
  ok('Washington', S.WA); ok('WA', S.WA);
  no('Washington State', S.DC, S.WA);
  // DC names come from the code even when the table calls it something else
  const thin = US.map((u) => (u.usps === 'DC' ? { c: '11', usps: 'DC', en: 'Washington, D.C.', type: 'district' } : u));
  for (const s of ['District of Columbia', 'DC', 'Washington, D.C.', 'Hoa Thinh Don']) ok(s, thin.find((u) => u.usps === 'DC'), thin);
});

test('Virginia never West Virginia; look-alikes never cross', () => {
  no('Virginia', S.WV, S.VA); no('VA', S.WV, S.VA); no('Va.', S.WV, S.VA);
  no('West Virginia', S.VA, S.WV); no('WV', S.VA, S.WV);
  no('Kansas', S.AR, S.KS); no('Arkansas', S.KS, S.AR); no('Kan.', S.AR, S.KS); no('Ark.', S.KS, S.AR);
  no('Iowa', S.OH, S.IA); no('Ohio', S.IA, S.OH); no('Idaho', S.IA, S.ID); no('Utah', S.ID, S.UT);
  no('Maine', S.MD, S.ME); no('MA', S.ME, S.MA); no('ME', S.MA, S.ME); no('MI', S.MN, S.MI); no('MS', S.MO, S.MS);
  no('Missouri', S.MS, S.MO); no('Mississippi', S.MO, S.MS); no('Michigan', S.MN, S.MI); no('Minnesota', S.MI, S.MN);
  no('North Carolina', S.SC, S.NC); no('South Dakota', S.ND, S.SD); no('Nevada', S.NE, S.NV); no('NE', S.NV, S.NE);
  no('New York', S.NJ, S.NY); no('Nữu Ước', S.NJ, S.NY); no('Hạ Uy Di', S.AK, S.HI); no('AK', S.AR, S.AK); no('AR', S.AK, S.AR);
  no('Alabama', S.AK, S.AL); no('Alaska', S.AL, S.AK);
});

test('halves: Carolina and Dakota are hints; Jersey, Hampshire, York, Mexico name nothing', () => {
  let r = gradeUS('Carolina', S.NC, US);
  assert.equal(r.ok, false); assert.equal(r.other, null); assert.equal(r.ambiguous, true); assert.equal(r.close, true);
  assert.deepEqual(r.candidates.map((u) => u.usps).sort(), ['NC', 'SC']);
  r = gradeUS('carolina', S.GA, US); assert.equal(r.ambiguous, true); assert.equal(r.close, false);
  r = gradeUS('Dakota', S.SD, US); assert.equal(r.ambiguous, true); assert.equal(r.close, true);
  assert.deepEqual(r.candidates.map((u) => u.usps).sort(), ['ND', 'SD']);
  for (const s of ['Jersey', 'Hampshire', 'York', 'jersey', 'New York City']) {
    const g = gradeUS(s, S.NJ, US); assert.deepEqual([g.ok, g.other, g.ambiguous], [false, null, undefined], s);
  }
  r = gradeUS('Mexico', S.NM, US);
  assert.equal(r.ok, false); assert.equal(r.other, null); assert.match(r.msg, /country/);
  assert.equal(gradeUS('Virginia', S.VA, US).ambiguous, undefined);
});

test('one typo on 6+ letters, only when one unit fits; codes never fuzzy', () => {
  for (const [s, c] of [['Californa', 'CA'], ['Califronia', 'CA'], ['Mississipi', 'MS'], ['Pensylvania', 'PA'], ['Conneticut', 'CT'],
    ['Massachusets', 'MA'], ['Tennesee', 'TN'], ['Illnois', 'IL'], ['Virgnia', 'VA'], ['West Virgina', 'WV'], ['Wisconson', 'WI'],
    ['Lousiana', 'LA'], ['Arizonna', 'AZ'], ['Nebraksa', 'NE'], ['Kentuky', 'KY'], ['New Hamshire', 'NH'], ['Rhode Iland', 'RI'],
    ['State of Ilinois', 'IL'], ['Hawaai', 'HI'], ['Missisippi', 'MS'], ['Texass', 'TX'], ['Mainee', 'ME'], ['Washingtn', 'WA'],
    ['Washington DD', 'DC'], ['Arkansaw', 'AR']]) {
    const r = ok(s, S[c]); assert.equal(r.near, true, s); assert.match(r.msg, /one letter off/);
  }
  const w = gradeUS('Kansass', S.AR, US); assert.equal(w.ok, false); assert.equal(w.other, S.KS); assert.equal(w.near, true);
  for (const s of ['Ohoi', 'Iowo', 'Utha', 'Idahoo', 'Texsa', 'Kansa', 'Mexicoo']) {
    const f = findUS(s, US);
    if (s === 'Idahoo') { assert.equal(f.unit, S.ID); continue; }  // 6 letters, one name 5 letters away by one
    assert.equal(f, null, s);
  }
  for (const s of ['CX', 'Cq', 'XA', 'TC', 'NW', 'WS', 'C.', 'Z']) nothing(s);
  nothing('Kansas Arkansas'); nothing('Carolinas'); nothing('Virginiaa Virginia');
});

test('Vietnamese names and prefixes, with or without diacritics', () => {
  for (const s of ['Hạ Uy Di', 'Ha Uy Di', 'hauydi', 'Tiểu bang Hạ Uy Di']) ok(s, S.HI);
  for (const s of ['Nữu Ước', 'Nuu Uoc', 'NỮU ƯỚC']) ok(s, S.NY);
  ok('Bang Texas', S.TX); ok('Tiểu bang Ohio', S.OH); ok('Bang Hoa Thịnh Đốn', S.DC);
});

test('alt names count; rubbish names nothing; missing fields do not crash', () => {
  const withAlt = US.map((u) => (u.usps === 'HI' ? { ...u, alt: ['Hawaiʻi', 'Sandwich Islands'] } : u));
  ok('Hawaiʻi', withAlt.find((u) => u.usps === 'HI'), withAlt); ok("Hawai'i", S.HI); ok('Sandwich Islands', withAlt.find((u) => u.usps === 'HI'), withAlt);
  for (const s of ['', '   ', '...', '123', 'Canada', 'Puerto Rico', 'Guam', 'America', 'USA', '北京']) nothing(s);
  assert.deepEqual(gradeUS('', S.CA, US), { ok: false, other: null });
  assert.deepEqual(gradeUS('Texas', S.TX, null), { ok: false, other: null });
  const thin = [{ en: 'Texas' }, { usps: 'ok' }, null, { c: '99' }];
  assert.equal(gradeUS('Texas', thin[0], thin).ok, true);
  assert.equal(gradeUS('OK', thin[1], thin).ok, true);
  assert.equal(gradeUS('Okla.', thin[1], thin).ok, true);
});

test('index is memoised per units array and works on a copy', () => {
  const copy = US.map((u) => ({ ...u }));
  assert.equal(gradeUS('Texas', copy.find((u) => u.usps === 'TX'), copy).ok, true);
  assert.equal(gradeUS('Texas', S.TX, copy).ok, false);
});

// The real table, when us_table.py and python3 are there: the same rules on the app's own data.
const TABLE = (() => {
  const dir = fileURLToPath(new URL('.', import.meta.url));
  if (!existsSync(dir + 'us_table.py')) return null;
  try {
    const py = `import json,sys; sys.path.insert(0, ${JSON.stringify(dir)}); import us_table as t
f = getattr(t, 'units_us', None) or getattr(t, 'units', None)
print(json.dumps(f(), ensure_ascii=False, default=str))`;
    const out = JSON.parse(execFileSync('python3', ['-I', '-c', py], { encoding: 'utf8' }));
    return Array.isArray(out) && out.length ? out : null;
  } catch { return null; }
})();
test('us_table.py: every name, code and alt of every unit grades ok and no other', { skip: !TABLE && 'us_table.py (units() / units_us()) or python3 not available' }, () => {
  assert.equal(TABLE.length, 51);
  for (const u of TABLE) {
    // an alt that is another unit's own name goes to that unit (Washington, listed for DC, is the state)
    const own = (f) => TABLE.some((o) => o !== u && key(o.en) === key(f));
    const names = [u.en, u.usps, u.vi, ...(u.alt || [])].filter((f) => f && !own(f));
    for (const f of names) {
      const r = gradeUS(f, u, TABLE);
      assert.equal(r.ok, true, `${f} -> ${u.en}: ${JSON.stringify({ other: r.other?.en, amb: r.candidates?.map((x) => x.en) })}`);
      for (const o of TABLE) if (o !== u) assert.equal(gradeUS(f, o, TABLE).ok, false, `${f} must not be ${o.en}`);
    }
  }
  assert.ok(findUS('Carolina', TABLE)?.ambiguous, 'Carolina is ambiguous');
  const dc = TABLE.find((u) => u.usps === 'DC'), wa = TABLE.find((u) => u.usps === 'WA');
  assert.equal(gradeUS('Washington', wa, TABLE).ok, true);
  assert.equal(gradeUS('Washington', dc, TABLE).other, wa);
});
