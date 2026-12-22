// node uk-check.test.mjs   (or node --test, from the work folder; needs python3 for uk_table.py)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';
import { gradeGB, findGB, key } from './uk-check.js';

const here = dirname(fileURLToPath(import.meta.url));
const UNITS = JSON.parse(execFileSync('python3', ['-c', 'import json, uk_table; print(json.dumps(uk_table.units()))'], { cwd: here, encoding: 'utf8' }));
const by = Object.fromEntries(UNITS.map((u) => [u.c, u]));
const ok = (raw, c) => { const g = gradeGB(raw, by[c], UNITS); assert.equal(g.ok, true, `${raw} -> ${c}: ${JSON.stringify(g.other?.c ?? g.msg ?? null)}`); return g; };
const names = (raw) => findGB(raw, UNITS)?.unit?.c ?? null;

test('every unit is found by its own English name and every alt', () => {
  for (const u of UNITS) {
    assert.equal(names(u.en), u.c, u.en);
    for (const a of u.alt) {
      const f = findGB(a, UNITS);
      assert.ok(f && (f.unit === u || (f.ambiguous && f.ambiguous.includes(u))), `${a} -> ${u.c}: ${JSON.stringify(f)}`);
    }
  }
});

test('keys ignore case, accents, dots, spaces and &', () => {
  assert.equal(key('Dùn Èideann'), 'duneideann');
  assert.equal(key('Argyll & Bute'), key('argyll and bute'));
  assert.equal(key("A' Ghàidhealtachd"), 'aghaidhealtachd');
});

test('old abbreviations', () => {
  for (const [a, c] of [['Hants', 'HAM'], ['Glos', 'GLS'], ['Oxon', 'OXF'], ['Bucks', 'BKM'], ['Salop', 'SHR'], ['Northants', 'NTH'],
    ['Lancs', 'LAN'], ['Leics', 'LEC'], ['Worcs', 'WOR'], ['Herts', 'HRT'], ['Berks', 'BRK'], ['Cambs', 'CAM'], ['Notts', 'NTT'],
    ['Staffs', 'STS'], ['Wilts', 'WIL'], ['Beds', 'BDF'], ['Derbys', 'DBY'], ['N. Yorks', 'NYK'], ['E Sussex', 'ESX'], ['W. Lothian', 'WLN']]) ok(a, c);
});

test('Welsh, Gaelic, Irish and Cornish names', () => {
  for (const [a, c] of [['Dùn Èideann', 'EDH'], ['Dun Eideann', 'EDH'], ['Glaschu', 'GLG'], ['Morgannwg Ganol', 'MGM'], ['Kernow', 'CON'],
    ['Tír Eoghain', 'TYR'], ['Doire', 'LDY'], ['Western Isles', 'ELS'], ['Outer Hebrides', 'ELS'], ['Fìobha', 'FIF'], ['Arcaibh', 'ORK']]) ok(a, c);
});

test('wrappers and short forms', () => {
  ok('County Durham', 'DUR'); ok('Durham', 'DUR'); ok('Co. Antrim', 'ANT'); ok('County Tyrone', 'TYR'); ok('Kent County', 'KEN');
  ok('Edinburgh', 'EDH'); ok('Aberdeen', 'ABE'); ok('Aberdeenshire', 'ABD'); ok('Orkney', 'ORK'); ok('Shetland', 'ZET');
  ok('Derry', 'LDY'); ok('London', 'LND'); ok('Greater London', 'LND'); ok('Manchester', 'GTM'); ok('The Borders', 'SCB');
  ok('Highland Council', 'HLD'); ok('perth & kinross', 'PKN'); ok('isle of wight', 'IOW');
});

test('shared parts ask which one', () => {
  const g = gradeGB('Yorkshire', by.WYK, UNITS);
  assert.equal(g.ok, false); assert.equal(g.ambiguous, true); assert.equal(g.close, true); assert.equal(g.candidates.length, 4);
  assert.match(g.msg, /^Four counties share that name/);
  const s = gradeGB('Sussex', by.KEN, UNITS);
  assert.equal(s.ambiguous, true); assert.equal(s.close, false);
  for (const w of ['Glamorgan', 'Lothian', 'Ayrshire', 'Lanarkshire', 'Dunbartonshire']) assert.equal(gradeGB(w, by.KEN, UNITS).ambiguous, true, w);
  ok('Renfrewshire', 'RFW');
  assert.equal(names('East Renfrewshire'), 'ERW');
});

test('cities and old counties get a note, not a grade', () => {
  const c = gradeGB('Cardiff', by.SGM, UNITS);
  assert.equal(c.ok, false); assert.equal(c.other, null); assert.match(c.msg, /South Glamorgan/);
  assert.match(gradeGB('Belfast', by.ANT, UNITS).msg, /Antrim/);
  assert.match(gradeGB('Cumberland', by.CMA, UNITS).msg, /Cumbria/);
  assert.equal(gradeGB('Scotland', by.FIF, UNITS).ok, false);
});

test('one typo on longer names, never on short ones', () => {
  const g = ok('Northumberlnd', 'NBL'); assert.equal(g.near, true);
  ok('Worchestershire', 'WOR') ; // one letter extra
  ok('Glouchestershire', 'GLS');
  assert.equal(names('Kemt'), null);           // 4 letters: no typo allowed
  assert.equal(gradeGB('Somersett', by.SOM, UNITS).ok, true);
});

test('wrong answers name the other unit', () => {
  const g = gradeGB('Essex', by.KEN, UNITS);
  assert.equal(g.ok, false); assert.equal(g.other.c, 'ESS');
  assert.equal(gradeGB('', by.KEN, UNITS).ok, false);
  assert.equal(gradeGB('xyz', by.KEN, UNITS).other, null);
});
