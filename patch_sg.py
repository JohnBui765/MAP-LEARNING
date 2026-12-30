#!/usr/bin/env python3
"""Wire Singapore (D.sg, its own flat map) into index.html. Each edit must match exactly once.
Run after build_sg.py has added D.sg to the data."""
import sys
from pathlib import Path

p = Path(sys.argv[1])
s = p.read_text(encoding='utf-8')
n_edits = 0


def rep(old, new, count=1):
    global s, n_edits
    k = s.count(old)
    assert k == count, (k, old[:140])
    s = s.replace(old, new)
    n_edits += 1


# --- header comment
rep("""the United States' 51 units, the United Kingdom's 93 counties and Ireland's 26 counties.""",
    """the United States' 51 units, the United Kingdom's 93 counties, Ireland's 26 counties and Singapore's 55 planning areas.""")

# --- paths: Singapore's keep two decimals (hundredths of a unit); every point is read in whole hundredths,
# so two areas that share a vertex get exactly the same number for it. Whole-number paths read as before.
rep("""function parseRings(d) {
  const rings = [];
  const re = /M(-?\\d+) (-?\\d+)l([^z]*)z/g;
  let m;
  while ((m = re.exec(d))) {
    let x = +m[1], y = +m[2];
    const ring = [[x, y]];
    const nums = m[3].match(/-?\\d+/g) || [];
    for (let i = 0; i + 1 < nums.length; i += 2) { x += +nums[i]; y += +nums[i + 1]; ring.push([x, y]); }
    rings.push(ring);
  }
  return rings;
}""",
"""function parseRings(d) {
  const rings = [];
  const re = /M(-?[\\d.]+) (-?[\\d.]+)l([^z]*)z/g, h = v => Math.round(v * 100);
  let m;
  while ((m = re.exec(d))) {
    let x = h(+m[1]), y = h(+m[2]);
    const ring = [[x / 100, y / 100]];
    const nums = m[3].match(/-?[\\d.]+/g) || [];
    for (let i = 0; i + 1 < nums.length; i += 2) { x += h(+nums[i]); y += h(+nums[i + 1]); ring.push([x / 100, y / 100]); }
    rings.push(ring);
  }
  return rings;
}""")

# --- projection
rep("""const projGB = albersOf(D.gb.frame.proj);""",
    """const projGB = albersOf(D.gb.frame.proj);
// The Singapore frame: Albers with parallels 1.21°N and 1.42°N, so the country is true in size and shape.
const projSG = albersOf(D.sg.frame.proj);""")

# --- units
rep("""const isIE = c => typeof c === 'string' && c.startsWith('ie');
// Which learnable country a code belongs to: 'vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb' or 'ie'.
const ctryOf = c => (isCN(c) ? 'cn' : isJP(c) ? 'jp' : isKP(c) ? 'kp' : isKR(c) ? 'kr' : isRU(c) ? 'ru' : isUS(c) ? 'us' : isGB(c) ? 'gb' : isIE(c) ? 'ie' : 'vn');
const U = c => BY[c] || CBY[c] || JBY[c] || KPBY[c] || KRBY[c] || RUBY[c] || USBY[c] || GBBY[c] || IEBY[c];   // a unit of any learnable country, by code
const LEARN = [...PROV, ...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV];""",
"""const isIE = c => typeof c === 'string' && c.startsWith('ie');
// Singapore's 55 planning areas (URA Master Plan 2019, see sg_table.py), by region; codes get an "sg" prefix
// ('sgAM'). They have a flat map of their own: the whole country is about 50 km across.
const SG = D.sg, SGPROV = SG.units, SGBY = {};
prefix(SGPROV, SGBY, 'sg'); SGPROV.forEach(u => { u.n = u.en; });
const isSG = c => typeof c === 'string' && c.startsWith('sg');
// Which learnable country a code belongs to: 'vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie' or 'sg'.
const ctryOf = c => (isCN(c) ? 'cn' : isJP(c) ? 'jp' : isKP(c) ? 'kp' : isKR(c) ? 'kr' : isRU(c) ? 'ru' : isUS(c) ? 'us' : isGB(c) ? 'gb' : isIE(c) ? 'ie' : isSG(c) ? 'sg' : 'vn');
const U = c => BY[c] || CBY[c] || JBY[c] || KPBY[c] || KRBY[c] || RUBY[c] || USBY[c] || GBBY[c] || IEBY[c] || SGBY[c];   // a unit of any learnable country, by code
const LEARN = [...PROV, ...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV, ...SGPROV];""")
rep("""IEALL = IEPROV.map(u => u.c);""", """IEALL = IEPROV.map(u => u.c), SGALL = SGPROV.map(u => u.c);""")
rep("""  ie: { id: 'ie', units: IEPROV, regions: IE.regions, all: IEALL, n: 26, name: 'Ireland', data: IE },
};
const IDS = ['vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie'];""",
"""  ie: { id: 'ie', units: IEPROV, regions: IE.regions, all: IEALL, n: 26, name: 'Ireland', data: IE },
  sg: { id: 'sg', units: SGPROV, regions: SG.regions, all: SGALL, n: 55, name: 'Singapore', data: SG },
};
const IDS = ['vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie', 'sg'];""")
rep("""gb: 'county', ie: 'county' };""", """gb: 'county', ie: 'county', sg: 'planning area' };""")
rep("""ieScope: 'all', focus: 'vn'""", """ieScope: 'all', sgScope: 'all', focus: 'vn'""")
rep("""for (const id of ['cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie'])""", """for (const id of ['cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie', 'sg'])""")

# --- layers
rep("""const CTRS = [...D.countries, ...US.countries, ...GB.countries].map(""", """const CTRS = [...D.countries, ...US.countries, ...GB.countries, ...SG.countries].map(""")
rep("""const IEMESHL = makeLayer(borderMesh(IEPROV).map(l => [l]), false);   // borders between Ireland's counties""",
    """const IEMESHL = makeLayer(borderMesh(IEPROV).map(l => [l]), false);   // borders between Ireland's counties
const SGMESHL = makeLayer(borderMesh(SGPROV).map(l => [l]), false);   // borders between Singapore's planning areas""")
rep("""ie: makeLayer(parseRings(IE.outline).map(r => [r]), true) };""",
    """ie: makeLayer(parseRings(IE.outline).map(r => [r]), true), sg: makeLayer(parseRings(SG.outline).map(r => [r]), true) };""")
rep("""ie: makeLayer(regionLines(IEPROV), false) };
const MESH = { vn: MESHL, cn: CMESHL, jp: JMESHL, kp: KPMESHL, kr: KRMESHL, ru: RUMESHL, us: USMESHL, gb: GBMESHL, ie: IEMESHL };""",
    """ie: makeLayer(regionLines(IEPROV), false), sg: makeLayer(regionLines(SGPROV), false) };
const MESH = { vn: MESHL, cn: CMESHL, jp: JMESHL, kp: KPMESHL, kr: KRMESHL, ru: RUMESHL, us: USMESHL, gb: GBMESHL, ie: IEMESHL, sg: SGMESHL };""")
rep("""// The three frames: Asia (Vietnam to Russia), America and Europe.""", """// The four frames: Asia (Vietnam to Russia), America, Europe and Singapore.""")
rep("""  eu: { id: 'eu', proj: projGB, lon0: D.gb.frame.proj.lon0, ext: D.gb.frame.extent, circle: D.gb.frame.circle, mist: D.gb.frame.mist_km, deco: D.gb.deco },
};
const frameOf = id => (id === 'us' ? 'am' : id === 'gb' || id === 'ie' ? 'eu' : 'asia');""",
"""  eu: { id: 'eu', proj: projGB, lon0: D.gb.frame.proj.lon0, ext: D.gb.frame.extent, circle: D.gb.frame.circle, mist: D.gb.frame.mist_km, deco: D.gb.deco },
  // Singapore's window is small, so its soft backdrop can be sharper (rb: backdrop pixels per world unit at most).
  sg: { id: 'sg', proj: projSG, lon0: D.sg.frame.proj.lon0, ext: D.sg.frame.extent, circle: D.sg.frame.circle, mist: D.sg.frame.mist_km, deco: D.sg.deco, rb: 9, fu: 0.4 },
};
const frameOf = id => (id === 'us' ? 'am' : id === 'gb' || id === 'ie' ? 'eu' : id === 'sg' ? 'sg' : 'asia');""")
rep("""  RB = Math.min(0.3, Math.sqrt(6e6 / (EXT[2] * EXT[3])));""", """  RB = Math.min(FR.rb || 0.3, Math.sqrt(6e6 / (EXT[2] * EXT[3])));""")
rep("""  for (const p of [...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV]) {""",
    """  for (const p of [...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV, ...SGPROV]) {""")

# --- labels: the English name, with the Chinese name under it once there is room
rep("""NAT.ie = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => (p.ipa ? `/${p.ipa}/` : ''), font: F.prov, rf: `400 10.5px ${FONT}`, cf: F.ncap };""",
"""NAT.ie = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => (p.ipa ? `/${p.ipa}/` : ''), font: F.prov, rf: `400 10.5px ${FONT}`, cf: F.ncap };
// Singapore: the English name on the map, with the Chinese name used in Singapore under it once there is room.
NAT.sg = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => p.zh, font: F.prov, rf: `400 11px ${CNFONT}`, cf: F.ncap };""")
rep("""'UNITED KINGDOM': 'gb', IRELAND: 'ie' };""", """'UNITED KINGDOM': 'gb', IRELAND: 'ie', SINGAPORE: 'sg' };""")

# --- country controls
rep("""aria-label="Ireland 26">Ireland 26</button></div>`;""",
    """aria-label="Ireland 26">Ireland 26</button><button type="button" data-cf="sg" aria-pressed="${focus === 'sg'}" aria-label="Singapore 55">Singapore 55</button></div>`;""")
rep("""  ie: { b: 'IE', cls: '', nat: '<span lang="ga">Éire</span> · <span lang="vi">Ai-len</span>', en: 'Ireland', what: 'counties' } };""",
    """  ie: { b: 'IE', cls: '', nat: '<span lang="ga">Éire</span> · <span lang="vi">Ai-len</span>', en: 'Ireland', what: 'counties' },
  sg: { b: 'SG', cls: '', nat: '<span lang="vi">Xin-ga-po</span> · <span lang="vi">Tân Gia Ba</span>', en: 'Singapore', what: 'planning areas' } };""")
rep("""gb: 'United Kingdom', ie: 'Ireland' },""", """gb: 'United Kingdom', ie: 'Ireland', sg: 'Singapore' },""")
rep("""Asia, America and Europe are three flat maps, each true to size.""", """Asia, America, Europe and Singapore are four flat maps, each true to size.""")
rep("""const regionSub = r => (focus === 'ie' ?""", """const regionSub = r => (focus === 'sg' ? `<span class="zh" lang="zh">${esc(r.zh)}</span> ${esc(r.py)}` : focus === 'ie' ?""")

# --- cards
rep("""const HEAD = { vn: provHead, cn: cnHead, jp: jpHead, kp: koHead, kr: koHead, ru: ruHead, us: usHead, gb: gbHead, ie: ieHead };
const FACTS = { vn: factsHTML, cn: cnFactsHTML, jp: jpFactsHTML, kp: koFactsHTML, kr: koFactsHTML, ru: ruFactsHTML, us: usFactsHTML, gb: gbFactsHTML, ie: ieFactsHTML };""",
"""// Singapore: the English name with its pronunciation, the Chinese name and its pinyin, and the facts.
// Planning areas have no established Vietnamese names.
const sgHead = (p, closeAttrs) => `<div class="row drag-row"><div class="grow"><h2>${esc(p.en)}</h2>
  <div class="sub"><span class="ipa">/${esc(p.ipa)}/</span> · <span class="zh" lang="zh">${esc(p.zh)}</span> ${esc(p.py)} · No. ${p.stt} of 55 · Planning area</div></div>${closeBtn(closeAttrs)}</div>`;
const km2 = v => v.toLocaleString('en-GB', { minimumFractionDigits: v < 10 ? 2 : 1, maximumFractionDigits: v < 10 ? 2 : 1 });
function sgFactsHTML(p) {
  const r = SG.regions[p.r];
  return `<dl class="facts">
    <dt>Chinese</dt><dd><span class="zh" lang="zh">${esc(p.zh)}</span> <span class="py">${esc(p.py)}</span><div class="sub">The name used in Singapore, in simplified characters</div></dd>
    <dt>Vietnamese</dt><dd>${esc(p.en)}<div class="sub">No established Vietnamese name: the English one is used</div></dd>
    <dt>Region</dt><dd>${esc(r.num)}. ${esc(r.en)} <span class="py ipa">/${esc(r.ipa)}/</span><div class="sub"><span class="zh" lang="zh">${esc(r.zh)}</span> ${esc(r.py)} · <span lang="vi">${esc(r.vi)}</span></div></dd>
    ${p.origin ? `<dt>The name</dt><dd>${esc(p.origin)}</dd>` : ''}
    <dt>Residents</dt><dd>${p.pop == null ? 'None counted' : fmtInt(p.pop)}<div class="sub">SingStat, June ${p.popYear}: citizens and permanent residents, rounded to the nearest 10</div></dd>
    <dt>Area</dt><dd>${km2(p.area)} km²<div class="sub">URA Master Plan 2019, land only · ${sizeLine(p.area)}</div></dd>
    ${(p.alt || []).length ? `<dt>Also typed as</dt><dd>${p.alt.map(esc).join(' · ')}</dd>` : ''}
  </dl>
  ${p.note ? `<p class="small">${esc(p.note)}</p>` : ''}
  <h3>Neighbours (${p.nb.length})</h3><div class="nbs">${p.nb.map(koChip).join('') || '<span class="small">None on land: an island group</span>'}</div>`;
}
const HEAD = { vn: provHead, cn: cnHead, jp: jpHead, kp: koHead, kr: koHead, ru: ruHead, us: usHead, gb: gbHead, ie: ieHead, sg: sgHead };
const FACTS = { vn: factsHTML, cn: cnFactsHTML, jp: jpFactsHTML, kp: koFactsHTML, kr: koFactsHTML, ru: ruFactsHTML, us: usFactsHTML, gb: gbFactsHTML, ie: ieFactsHTML, sg: sgFactsHTML };""")

# --- table
rep("""const TABLE = { vn: () => tableHTML(), cn: () => cnTableHTML(), jp: () => jpTableHTML(), kp: () => koTableHTML('kp'), kr: () => koTableHTML('kr'), ru: () => ruTableHTML(), us: () => usTableHTML(), gb: () => gbTableHTML(), ie: () => ieTableHTML() };""",
"""// Singapore's table: the 55 planning areas by region, with the residents and the area.
function sgTableHTML() {
  const body = SG.regions.map((r, i) => `<tbody>
    <tr class="rh"><th colspan="2"><b>${r.num}</b>${esc(r.en)}<span class="vi"><span class="zh" lang="zh">${esc(r.zh)}</span> ${esc(r.py)} · <span lang="vi">${esc(r.vi)}</span></span></th><td>${fmt1(r.area)}</td><td>${fmt1(r.pop / 1000)}</td></tr>
    ${SGPROV.filter(p => p.r === i).map(p => `<tr data-c="${p.c}" tabindex="0" aria-selected="${p.c === selected}"><td>${p.stt}</td><td>${esc(p.en)} <span class="py ipa">/${esc(p.ipa)}/</span><span class="pyn"><span class="zh" lang="zh">${esc(p.zh)}</span> ${esc(p.py)}</span></td><td>${km2(p.area)}</td><td>${p.pop == null ? '–' : fmt1(p.pop / 1000)}</td></tr>`).join('')}
  </tbody>`).join('');
  return `<div class="row drag-row"><div class="grow"><h2>Planning areas</h2><div class="sub">Singapore’s 55 planning areas (URA Master Plan 2019) in its five regions. Tap a row to find it on the map.</div></div></div>${tableSeg()}
    <p class="small" style="margin-top:10px">${fmt1(SG.area)} km² of land in all: about ${fmtInt(Math.round(VN_AREA / SG.area))} Singapores would fill Vietnam (${fmtInt(Math.round(VN_AREA))} km²). The map is drawn true to size, so it shows the difference as it is.</p>
    <table class="stats"><thead><tr><th>No.</th><th>Planning area</th><th>Area<br>km²</th><th>Residents<br>June 2026, thousand</th></tr></thead>${body}</table>
    <p class="small" style="margin-top:12px">Residents (citizens and permanent residents) from SingStat, June 2026; a dash means none are counted. Areas from URA’s Master Plan 2019 boundaries, land only. Numbered by region, then alphabetically.</p>`;
}
const TABLE = { vn: () => tableHTML(), cn: () => cnTableHTML(), jp: () => jpTableHTML(), kp: () => koTableHTML('kp'), kr: () => koTableHTML('kr'), ru: () => ruTableHTML(), us: () => usTableHTML(), gb: () => gbTableHTML(), ie: () => ieTableHTML(), sg: () => sgTableHTML() };""")

# --- typing
rep("""TYPED.ie = { grade: gradeIE, form: () => gbForm(), wire: inp => { loadIE(); wireIME(inp); } };""",
"""TYPED.ie = { grade: gradeIE, form: () => gbForm(), wire: inp => { loadIE(); wireIME(inp); } };
// Singapore's answers: sg-check.js (English name, Chinese name or pinyin). Until it loads, exact English names only.
let SGC = null;
const loadSG = () => (SGC ? Promise.resolve(SGC) : import('./sg-check.js').then(m => (SGC = m), () => null));
function gradeSG(raw, p) {
  const t = raw.trim();
  if (SGC) { const g = SGC.gradeSG(t, p, SGPROV); return { ok: g.ok, other: g.other || null, msg: g.msg, near: !!g.near, close: !!(g.ambiguous && g.close) }; }
  const s = t.toLowerCase().replace(/[^a-z]/g, ''), hit = SGPROV.find(u => [u.en, ...(u.alt || [])].some(k => k.toLowerCase().replace(/[^a-z]/g, '') === s));
  return hit === p ? { ok: true } : { ok: false, other: hit || null };
}
TYPED.sg = { grade: gradeSG, form: () => gbForm('Planning area').replace('aria-label="County name"', 'aria-label="Planning area name"'), wire: inp => { loadSG(); wireIME(inp); } };""")
rep("""gb: 'County name', ie: 'County name' };""", """gb: 'County name', ie: 'County name', sg: 'Planning area' };""")
rep("""focus === 'us' || focus === 'gb' || focus === 'ie' ? '' : `<label class="sw">""", """focus === 'us' || focus === 'gb' || focus === 'ie' || focus === 'sg' ? '' : `<label class="sw">""")
rep("""      : focus === 'ie' ? 'Ireland’s counties are typed""",
    """      : focus === 'sg' ? 'Singapore’s planning areas are typed in English (case, hyphens and spaces don’t matter, so Angmokio and Ang Mo Kio both count; one small typo is forgiven in longer names; Bt for Bukit and Sg for Sungei), in Chinese characters, simplified or traditional (宏茂桥, 宏茂橋), or in pinyin with or without tones (Hongmaoqiao). Planning Area and New Town are optional. Jurong, Marina and Bukit alone ask which one you mean.'
      : focus === 'ie' ? 'Ireland’s counties are typed""")

# --- the new-unit card: Singapore shows the Chinese name and its region's Chinese name
rep("""    <div class="small">${cn ? (K.plain ? (p.vi ? `${esc(p.vi)} · ${esc(p.en)}. ` : '') :""",
    """    <div class="small">${cn ? (K.plain ? (isSG(p.c) ? `<span class="zh" lang="zh">${esc(p.zh)}</span> ${esc(p.py)} · /${esc(p.ipa)}/. ` : p.vi ? `${esc(p.vi)} · ${esc(p.en)}. ` : '') :""")
rep("""isIE(p.c) ? `<span lang="ga">${esc(r.ga)}</span>` : `<span lang="vi">${esc(r.vi)}</span>`})""",
    """isIE(p.c) ? `<span lang="ga">${esc(r.ga)}</span>` : isSG(p.c) ? `<span class="zh" lang="zh">${esc(r.zh)}</span>` : `<span lang="vi">${esc(r.vi)}</span>`})""")

# --- help text
rep("""  <h3>World globe</h3>""",
"""  <h3>Singapore</h3>
  <p>Singapore’s 55 planning areas, the units of URA’s Master Plan 2019, in its five regions: Central (22), East (6), North (8), North-East (7) and West (12). The whole country is about 50 km from east to west, so it has a flat map of its own (Albers equal-area, parallels 1.21°N and 1.42°N), at the same scale as every other map: zoom in and it fills the screen, true to size. Malaysia (Johor) and Indonesia (the Riau Islands) are drawn in grey around it.</p>
  <p><b>Residents:</b> SingStat, Singapore Residents by Planning Area, June 2026 (citizens and permanent residents, rounded to the nearest 10; ${fmtInt(SGPROV.reduce((a, p) => a + (p.pop || 0), 0))} in all). Seven areas have no residents counted and ten have fewer than 1,000: reservoirs, reclaimed land, airports, industry and islands, and their cards say what is there. The figures were read from a table that cites SingStat, because its own site could not be reached.</p>
  <p><b>Boundaries and area:</b> URA, Master Plan 2019 Planning Area Boundary (No Sea), from data.gov.sg, made available under the Singapore Open Data Licence version 1.0; read from an unchanged copy on GitHub (joshuaadela/singapore-json-maps), because data.gov.sg could not be reached. The boundaries are indicative only. Areas are URA’s, land only, including reservoirs; islands under 0.02 km² are not drawn. Paths keep two decimals (about 6 m) so the smallest areas, Museum and Orchard, keep their shape.</p>
  <p><b>Names and answers:</b> English names with an approximate pronunciation in IPA, and the Chinese names used in Singapore, with pinyin. Planning areas have no established Vietnamese names; Singapore is Xin-ga-po (or Tân Gia Ba). Typed answers are checked by sg-check.js. Where a name comes from, and what is in the areas with few residents, is from reference knowledge and was not checked against a source here.</p>
  <h3>World globe</h3>""")

# --- the fallback fog picture (no WebGL): a finer grid for the small Singapore frame
rep("""const FU = 18;                                          // world units per pixel of the fallback picture""",
    """let FU = 18;                                            // world units per pixel of the fallback picture (FR.fu for small frames)""")
rep("""  FW = Math.ceil(EXT[2] / FU); FH = Math.ceil(EXT[3] / FU);""", """  FU = FR.fu || 18; FW = Math.ceil(EXT[2] / FU); FH = Math.ceil(EXT[3] / FU);""")

# --- Learn: Singapore's planning areas have no capitals, so the switch is left out
rep("""      <label class="sw" style="margin-left:12px"><input type="checkbox" switch id="tgCaps" ${store.set.caps ? 'checked' : ''}> ${focus === 'gb' || focus === 'ie' ? 'Towns' : 'Capitals'}</label></div>`);""",
    """      ${focus === 'sg' ? '' : `<label class="sw" style="margin-left:12px"><input type="checkbox" switch id="tgCaps" ${store.set.caps ? 'checked' : ''}> ${focus === 'gb' || focus === 'ie' ? 'Towns' : 'Capitals'}</label>`}</div>`);""")
rep("""  $('tgCaps').onchange = e => { store.set.caps = e.target.checked; mapOpt.caps = store.set.caps; save(); invalidate(); };""",
    """  if ($('tgCaps')) $('tgCaps').onchange = e => { store.set.caps = e.target.checked; mapOpt.caps = store.set.caps; save(); invalidate(); };""")
# --- the fallback fog (no WebGL): a frame switch while the first picture is still being built used to
# leave the old frame's picture laid out at the new frame's scale (stripes). Each build now has a number,
# a newer build cancels an older one, and a frame switch always rebuilds when the pictures are in use.
rep("""function buildFogPictures(done) {
  fogA.width = fogB.width = FW;""", """let fogGen = 0;
function buildFogPictures(done) {
  const gen = ++fogGen;
  fogA.width = fogB.width = FW;""")
rep("""  const slice = () => {
    const t0 = performance.now();
    for (; j < FH && performance.now() - t0 < 7; j++)""", """  const slice = () => {
    if (gen !== fogGen) return;
    const t0 = performance.now();
    for (; j < FH && performance.now() - t0 < 7; j++)""")
rep("""  if (fogGL && fogGL.init()) { fogW.style.display = 'none'; fogDraw(); fogGL.show(); fogStart(); return; }""",
    """  if (fogGL && fogGL.init()) { fogGen++; fogW.style.display = 'none'; fogDraw(); fogGL.show(); fogStart(); return; }""")
rep("""  else if (fogField || fogBuilding) { fogField = null; fogBuilding = true;""", """  else if (fogField || fogBuilding || fogGen) { fogField = null; fogBuilding = true;""")

p.write_text(s, encoding='utf-8')
print(f'{n_edits} edits applied to {p}')
