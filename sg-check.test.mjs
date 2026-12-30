// node sg-check.test.mjs   (or node --test, from the work folder; needs python3 for sg_table.py)
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { dirname } from 'node:path';
import { gradeSG, findSG, key, zkey } from './sg-check.js';

const here = dirname(fileURLToPath(import.meta.url));
const UNITS = JSON.parse(execFileSync('python3', ['-c', 'import json, sg_table; print(json.dumps(sg_table.units()))'], { cwd: here, encoding: 'utf8' }));
const by = Object.fromEntries(UNITS.map((u) => [u.c, u]));
const ok = (raw, c) => { const g = gradeSG(raw, by[c], UNITS); assert.equal(g.ok, true, `${raw} -> ${c}: ${JSON.stringify(g.other?.c ?? g.msg ?? null)}`); return g; };
const names = (raw) => findSG(raw, UNITS)?.unit?.c ?? null;

test('every area by its English name, Chinese name, pinyin and every alt', () => {
  assert.equal(UNITS.length, 55);
  for (const u of UNITS) {
    assert.equal(names(u.en), u.c, u.en);
    assert.equal(names(u.zh), u.c, u.zh);
    assert.equal(names(u.py), u.c, u.py);
    for (const a of u.alt) assert.equal(names(a), u.c, a);
  }
});

test('spaces, case, short forms, wrappers and traditional characters', () => {
  ok('angmokio', 'AM'); ok('ANG MO KIO', 'AM'); ok('Ang-Mo-Kio', 'AM'); ok('amk', 'AM'); ok('宏茂橋', 'AM');
  ok('Bt Timah', 'BT'); ok('bukittimah', 'BT'); ok('Sg Kadut', 'SK'); ok('Sungai Kadut', 'SK');
  ok('Toa Payoh New Town', 'TP'); ok('Bedok Planning Area', 'BD'); ok('Queenstown', 'QT'); ok('女皇镇', 'QT');
  ok('后港', 'HG'); ok('後港', 'HG'); ok('hougang', 'HG'); ok('Nee Soon', 'YS'); ok('Choa Chu Kang', 'CK'); ok('CCK', 'CK');
  ok('North Eastern Islands', 'NE'); ok('Shilonggang', 'SG'); ok('bange', 'PG'); ok('Punggol', 'PG');
});

test('one typo on longer names', () => {
  const g = gradeSG('Tampnes', by.TM, UNITS); assert.equal(g.ok, true); assert.equal(g.near, true);
  assert.equal(gradeSG('Sembawan', by.SB, UNITS).ok, true);
  assert.equal(gradeSG('Bedk', by.BD, UNITS).ok, false);   // too short to forgive
});

test('shared names ask, places inside areas get a note, wrong answers name the other area', () => {
  const j = gradeSG('Jurong', by.JE, UNITS); assert.equal(j.ok, false); assert.equal(j.ambiguous, true); assert.equal(j.close, true);
  assert.match(gradeSG('Bukit', by.BM, UNITS).msg, /Four planning areas/);
  assert.match(gradeSG('Sentosa', by.SI, UNITS).msg, /Southern Islands/);
  assert.match(gradeSG('Johor Bahru', by.WD, UNITS).msg, /Malaysia/);
  assert.equal(gradeSG('Tampines', by.BD, UNITS).other.c, 'TM');
  assert.equal(gradeSG('Singapore', by.BD, UNITS).msg, undefined);
  assert.equal(key('Bǎng’é'), 'bange'); assert.equal(zkey('宏 茂 橋'), '宏茂桥');
});

test('no two areas share a key', () => {
  const seen = new Map();
  for (const u of UNITS) for (const k of [key(u.en), zkey(u.zh), key(u.py), ...u.alt.map(key)]) {
    assert.ok(!seen.has(k) || seen.get(k) === u.c, `${k}: ${seen.get(k)} and ${u.c}`); seen.set(k, u.c);
  }
});
