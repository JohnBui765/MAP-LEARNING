// node ie-check.test.mjs   (or node --test, from the work folder; needs python3 for ie_table.py)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';
import { gradeIE, findIE, key } from './ie-check.js';

const here = dirname(fileURLToPath(import.meta.url));
const UNITS = JSON.parse(execFileSync('python3', ['-c', 'import json, ie_table; print(json.dumps(ie_table.units()))'], { cwd: here, encoding: 'utf8' }));
const by = Object.fromEntries(UNITS.map((u) => [u.c, u]));
const ok = (raw, c) => { const g = gradeIE(raw, by[c], UNITS); assert.equal(g.ok, true, `${raw} -> ${c}: ${JSON.stringify(g.other?.c ?? g.msg ?? null)}`); return g; };
const names = (raw) => findIE(raw, UNITS)?.unit?.c ?? null;

test('every county by its English name, Irish name, plate letters and every alt', () => {
  for (const u of UNITS) {
    assert.equal(names(u.en), u.c, u.en);
    assert.equal(names(u.ga), u.c, u.ga);
    assert.equal(names(u.reg), u.c, u.reg);
    for (const a of u.alt) assert.equal(names(a), u.c, a);
  }
});

test('fadas, case, wrappers and the article', () => {
  assert.equal(key('Uíbh Fhailí'), 'uibhfhaili');
  ok('Co. Cork', 'COR'); ok('county kerry', 'KER'); ok('Contae Chiarraí', 'KER') ; ok('Kildare County Council', 'KID');
  ok('Clár', 'CLA'); ok('An Clár', 'CLA'); ok('Mhí', 'MEA'); ok('Laoighis', 'LAO'); ok("Queen's County", 'LAO'); ok('Kings County', 'OFF');
  ok('Tiobraid Arann', 'TIP'); ok('Dun na nGall', 'DON'); ok('Baile Atha Cliath', 'DUB'); ok('ky', 'KER'); ok('d', 'DUB');
});

test('one typo on longer names only', () => {
  assert.equal(ok('Tipperrary', 'TIP').near, true);
  ok('Rosscommon', 'ROS'); ok('Wexfrod', 'WEX');
  assert.equal(names('Kery'), null);
});

test('Northern Ireland, councils and towns get a note, not a grade', () => {
  for (const [t, re] of [['Antrim', /Northern Ireland/], ['Derry', /Northern Ireland/], ['Fingal', /Dublin/], ['Athlone', /Westmeath/], ['Drogheda', /Louth/]]) {
    const g = gradeIE(t, by.DUB, UNITS); assert.equal(g.ok, false); assert.equal(g.other, null); assert.match(g.msg, re, t);
  }
  assert.equal(gradeIE('Munster', by.COR, UNITS).ok, false);
});

test('wrong answers name the other county', () => {
  const g = gradeIE('Galway', by.MAY, UNITS);
  assert.equal(g.ok, false); assert.equal(g.other.c, 'GAL');
  assert.equal(gradeIE('', by.MAY, UNITS).ok, false);
  assert.equal(gradeIE('xyz', by.MAY, UNITS).other, null);
});
