#!/usr/bin/env python3
"""Wire the Republic of Ireland (D.ie, in the European frame) into index.html. Each edit must match exactly once.
Run after build_ie.py has added D.ie to the data."""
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
rep("""the United States' 51 units and the United Kingdom's 93 counties.""",
    """the United States' 51 units, the United Kingdom's 93 counties and Ireland's 26 counties.""")

# --- units
rep("""const isGB = c => typeof c === 'string' && c.startsWith('gb');
// Which learnable country a code belongs to: 'vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us' or 'gb'.
const ctryOf = c => (isCN(c) ? 'cn' : isJP(c) ? 'jp' : isKP(c) ? 'kp' : isKR(c) ? 'kr' : isRU(c) ? 'ru' : isUS(c) ? 'us' : isGB(c) ? 'gb' : 'vn');
const U = c => BY[c] || CBY[c] || JBY[c] || KPBY[c] || KRBY[c] || RUBY[c] || USBY[c] || GBBY[c];   // a unit of any learnable country, by code
const LEARN = [...PROV, ...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV];""",
"""const isGB = c => typeof c === 'string' && c.startsWith('gb');
// The Republic of Ireland's 26 counties (see ie_table.py), by province; codes get an "ie" prefix ('ieCOR').
// They share the European frame with the United Kingdom.
const IE = D.ie, IEPROV = IE.units, IEBY = {};
prefix(IEPROV, IEBY, 'ie'); IEPROV.forEach(u => { u.n = u.en; });
const isIE = c => typeof c === 'string' && c.startsWith('ie');
// Which learnable country a code belongs to: 'vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb' or 'ie'.
const ctryOf = c => (isCN(c) ? 'cn' : isJP(c) ? 'jp' : isKP(c) ? 'kp' : isKR(c) ? 'kr' : isRU(c) ? 'ru' : isUS(c) ? 'us' : isGB(c) ? 'gb' : isIE(c) ? 'ie' : 'vn');
const U = c => BY[c] || CBY[c] || JBY[c] || KPBY[c] || KRBY[c] || RUBY[c] || USBY[c] || GBBY[c] || IEBY[c];   // a unit of any learnable country, by code
const LEARN = [...PROV, ...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV];""")
rep("""GBALL = GBPROV.map(u => u.c);""", """GBALL = GBPROV.map(u => u.c), IEALL = IEPROV.map(u => u.c);""")
rep("""  gb: { id: 'gb', units: GBPROV, regions: GB.regions, all: GBALL, n: 93, name: 'the United Kingdom', data: GB },
};
const IDS = ['vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb'];""",
"""  gb: { id: 'gb', units: GBPROV, regions: GB.regions, all: GBALL, n: 93, name: 'the United Kingdom', data: GB },
  ie: { id: 'ie', units: IEPROV, regions: IE.regions, all: IEALL, n: 26, name: 'Ireland', data: IE },
};
const IDS = ['vn', 'cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie'];""")
rep("""us: 'unit', gb: 'county' };""", """us: 'unit', gb: 'county', ie: 'county' };""")
rep("""gbScope: 'all', focus: 'vn'""", """gbScope: 'all', ieScope: 'all', focus: 'vn'""")
rep("""for (const id of ['cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb'])""", """for (const id of ['cn', 'jp', 'kp', 'kr', 'ru', 'us', 'gb', 'ie'])""")

# --- layers
rep("""const GBMESHL = makeLayer(borderMesh(GBPROV).map(l => [l]), false);   // borders between the counties""",
    """const GBMESHL = makeLayer(borderMesh(GBPROV).map(l => [l]), false);   // borders between the counties
const IEMESHL = makeLayer(borderMesh(IEPROV).map(l => [l]), false);   // borders between Ireland's counties""")
rep("""gb: makeLayer(parseRings(GB.outline).map(r => [r]), true) };""",
    """gb: makeLayer(parseRings(GB.outline).map(r => [r]), true), ie: makeLayer(parseRings(IE.outline).map(r => [r]), true) };""")
rep("""gb: makeLayer(regionLines(GBPROV), false) };
const MESH = { vn: MESHL, cn: CMESHL, jp: JMESHL, kp: KPMESHL, kr: KRMESHL, ru: RUMESHL, us: USMESHL, gb: GBMESHL };""",
    """gb: makeLayer(regionLines(GBPROV), false), ie: makeLayer(regionLines(IEPROV), false) };
const MESH = { vn: MESHL, cn: CMESHL, jp: JMESHL, kp: KPMESHL, kr: KRMESHL, ru: RUMESHL, us: USMESHL, gb: GBMESHL, ie: IEMESHL };""")
rep("""const frameOf = id => (id === 'us' ? 'am' : id === 'gb' ? 'eu' : 'asia');""",
    """const frameOf = id => (id === 'us' ? 'am' : id === 'gb' || id === 'ie' ? 'eu' : 'asia');""")
rep("""  for (const p of [...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV]) {""",
    """  for (const p of [...CPROV, ...JPROV, ...KPPROV, ...KRPROV, ...RUPROV, ...USPROV, ...GBPROV, ...IEPROV]) {""")

# --- labels
rep("""NAT.gb = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => (p.ipa ? `/${p.ipa}/` : ''), font: F.prov, rf: `400 10.5px ${FONT}`, cf: F.ncap };""",
"""NAT.gb = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => (p.ipa ? `/${p.ipa}/` : ''), font: F.prov, rf: `400 10.5px ${FONT}`, cf: F.ncap };
// Ireland: the English name on the map, with its pronunciation under it once there is room, as for the UK.
NAT.ie = { cls: 'en', lang: 'en', plain: true, n: p => p.en, r: p => (p.ipa ? `/${p.ipa}/` : ''), font: F.prov, rf: `400 10.5px ${FONT}`, cf: F.ncap };""")
rep("""'UNITED KINGDOM': 'gb' };""", """'UNITED KINGDOM': 'gb', IRELAND: 'ie' };""")

# --- country controls
rep("""aria-label="United Kingdom 93">UK 93</button></div>`;""",
    """aria-label="United Kingdom 93">UK 93</button><button type="button" data-cf="ie" aria-pressed="${focus === 'ie'}" aria-label="Ireland 26">Ireland 26</button></div>`;""")
rep("""  gb: { b: 'UK', cls: '', nat: '<span lang="vi">Vương quốc Anh</span>', en: 'United Kingdom', what: 'counties' } };""",
    """  gb: { b: 'UK', cls: '', nat: '<span lang="vi">Vương quốc Anh</span>', en: 'United Kingdom', what: 'counties' },
  ie: { b: 'IE', cls: '', nat: '<span lang="ga">Éire</span> · <span lang="vi">Ai-len</span>', en: 'Ireland', what: 'counties' } };""")
rep("""us: 'United States', gb: 'United Kingdom' },""", """us: 'United States', gb: 'United Kingdom', ie: 'Ireland' },""")
rep("""const regionSub = r => (focus === 'cn' ?""", """const regionSub = r => (focus === 'ie' ? `<span lang="ga">${esc(r.ga)}</span>` : focus === 'cn' ?""")

# --- cards
rep("""const HEAD = { vn: provHead, cn: cnHead, jp: jpHead, kp: koHead, kr: koHead, ru: ruHead, us: usHead, gb: gbHead };
const FACTS = { vn: factsHTML, cn: cnFactsHTML, jp: jpFactsHTML, kp: koFactsHTML, kr: koFactsHTML, ru: ruFactsHTML, us: usFactsHTML, gb: gbFactsHTML };""",
"""// Ireland: the English name with its pronunciation, the Irish name, and the facts. Counties have no
// established Vietnamese names.
const ieHead = (p, closeAttrs) => `<div class="row drag-row"><div class="grow"><h2>${esc(p.en)}</h2>
  <div class="sub"><span class="ipa">/${esc(p.ipa)}/</span> · <span lang="ga">${esc(p.ga)}</span> · No. ${p.stt} of 26 · County</div></div>${closeBtn(closeAttrs)}</div>`;
function ieFactsHTML(p) {
  const r = IE.regions[p.r], across = (p.nbOther || []).filter(U);
  const other = (p.alt || []).filter(a => a !== p.en);
  return `<dl class="facts">
    <dt>Irish</dt><dd><span lang="ga">${esc(p.ga)}</span><div class="sub">The county’s name in Irish (Gaeilge)</div></dd>
    <dt>Vietnamese</dt><dd>${esc(p.en)}<div class="sub">No established Vietnamese name: the English one is used</div></dd>
    <dt>Province</dt><dd>${esc(r.num)}. ${esc(r.en)} <span class="py ipa">/${esc(r.ipa)}/</span><div class="sub"><span lang="ga">${esc(r.ga)}</span></div></dd>
    <dt>County town</dt><dd>${esc(p.town)}${p.largest && p.largest !== p.town ? `<div class="sub">Largest town: ${esc(p.largest)}</div>` : '<div class="sub">Also the largest town</div>'}</dd>
    <dt>Population</dt><dd>${fmtInt(p.pop)}<div class="sub">Census 2022 (3 April 2022)</div></dd>
    <dt>Area</dt><dd>${fmtInt(Math.round(p.area))} km²<div class="sub">Lakes included · ${sizeLine(p.area)}</div></dd>
    <dt>Number plates</dt><dd>${esc(p.reg)}<div class="sub">The county’s letters on Irish car registrations</div></dd>
    ${other.length ? `<dt>Also typed as</dt><dd>${other.map(esc).join(' · ')}</dd>` : ''}
  </dl>
  ${p.note ? `<p class="small">${esc(p.note)}</p>` : ''}
  <h3>Neighbours (${p.nb.length})</h3><div class="nbs">${p.nb.map(koChip).join('') || '<span class="small">None on land</span>'}</div>
  ${across.length ? `<h3>Across the border</h3><div class="nbs">${across.map(koChip).join('')}</div>` : ''}`;
}
const HEAD = { vn: provHead, cn: cnHead, jp: jpHead, kp: koHead, kr: koHead, ru: ruHead, us: usHead, gb: gbHead, ie: ieHead };
const FACTS = { vn: factsHTML, cn: cnFactsHTML, jp: jpFactsHTML, kp: koFactsHTML, kr: koFactsHTML, ru: ruFactsHTML, us: usFactsHTML, gb: gbFactsHTML, ie: ieFactsHTML };""")
rep("""${focus === 'gb' ? 'Towns' : 'Capitals'}</label>""", """${focus === 'gb' || focus === 'ie' ? 'Towns' : 'Capitals'}</label>""")

# --- table
rep("""const TABLE = { vn: () => tableHTML(), cn: () => cnTableHTML(), jp: () => jpTableHTML(), kp: () => koTableHTML('kp'), kr: () => koTableHTML('kr'), ru: () => ruTableHTML(), us: () => usTableHTML(), gb: () => gbTableHTML() };""",
"""// Ireland's table: the 26 counties by province, with the census and the area.
function ieTableHTML() {
  const body = IE.regions.map((r, i) => `<tbody>
    <tr class="rh"><th colspan="2"><b>${r.num}</b>${esc(r.en)}<span class="vi"><span lang="ga">${esc(r.ga)}</span></span></th><td>${fmtInt(r.area)}</td><td>${fmt1(r.pop / 1000)}</td></tr>
    ${IEPROV.filter(p => p.r === i).map(p => `<tr data-c="${p.c}" tabindex="0" aria-selected="${p.c === selected}"><td>${p.stt}</td><td>${esc(p.en)} <span class="py ipa">/${esc(p.ipa)}/</span><span class="pyn"><span lang="ga">${esc(p.ga)}</span> · ${esc(p.town)}</span></td><td>${fmtInt(Math.round(p.area))}</td><td>${fmt1(p.pop / 1000)}</td></tr>`).join('')}
  </tbody>`).join('');
  return `<div class="row drag-row"><div class="grow"><h2>Counties</h2><div class="sub">Ireland’s 26 counties in its four provinces. Ulster’s other six counties are in Northern Ireland (UK). Tap a row to find it on the map.</div></div></div>${tableSeg()}
    <p class="small" style="margin-top:10px">${fmtInt(Math.round(IE.area))} km² in all: ${(IE.area / VN_AREA).toFixed(2)} times Vietnam (${fmtInt(Math.round(VN_AREA))} km²). The map is drawn true to size, so it shows the difference as it is.</p>
    <table class="stats"><thead><tr><th>No.</th><th>County</th><th>Area<br>km²</th><th>Population<br>census, thousand</th></tr></thead>${body}</table>
    <p class="small" style="margin-top:12px">Population from Census 2022 (3 April 2022); area measured on Tailte Éireann’s statutory county boundaries, lakes included. Numbered by province, then alphabetically.</p>`;
}
const TABLE = { vn: () => tableHTML(), cn: () => cnTableHTML(), jp: () => jpTableHTML(), kp: () => koTableHTML('kp'), kr: () => koTableHTML('kr'), ru: () => ruTableHTML(), us: () => usTableHTML(), gb: () => gbTableHTML(), ie: () => ieTableHTML() };""")

# --- typing
rep("""TYPED.gb = { grade: gradeGB, form: () => gbForm(), wire: inp => { loadGB(); wireIME(inp); } };""",
"""TYPED.gb = { grade: gradeGB, form: () => gbForm(), wire: inp => { loadGB(); wireIME(inp); } };
// Ireland's answers: ie-check.js (English or Irish name, number-plate letters). Until it loads, exact names only.
let IEC = null;
const loadIE = () => (IEC ? Promise.resolve(IEC) : import('./ie-check.js').then(m => (IEC = m), () => null));
function gradeIE(raw, p) {
  const t = raw.trim();
  if (IEC) { const g = IEC.gradeIE(t, p, IEPROV); return { ok: g.ok, other: g.other || null, msg: g.msg, near: !!g.near, close: false }; }
  const s = t.toLowerCase().replace(/[^a-z]/g, ''), hit = IEPROV.find(u => [u.en, ...(u.alt || [])].some(k => k.toLowerCase().replace(/[^a-z]/g, '') === s));
  return hit === p ? { ok: true } : { ok: false, other: hit || null };
}
TYPED.ie = { grade: gradeIE, form: () => gbForm(), wire: inp => { loadIE(); wireIME(inp); } };""")
rep("""gb: 'County name' };""", """gb: 'County name', ie: 'County name' };""")
rep("""focus === 'us' || focus === 'gb' ? '' : `<label class="sw">""", """focus === 'us' || focus === 'gb' || focus === 'ie' ? '' : `<label class="sw">""")
rep("""      : focus === 'jp' ? 'Japan’s names are typed:""",
    """      : focus === 'ie' ? 'Ireland’s counties are typed in English or in Irish (fadas, case, dots and spaces don’t matter, one small typo is forgiven in longer names; Corcaigh, Gaillimh, Clár or An Clár), or as their number-plate letters (C, D, KY, DL). County, Co. and Contae are optional. Laois and Offaly also take their old names, Queen’s County and King’s County.'
      : focus === 'jp' ? 'Japan’s names are typed:""")

# --- the new-unit card: Ireland says county town, and its province's Irish name
rep("""${isGB(p.c) ? (p.capKind === 'largest' ? 'Largest place' : 'County town') : 'Capital'}""",
    """${isGB(p.c) || isIE(p.c) ? (p.capKind === 'largest' ? 'Largest place' : 'County town') : 'Capital'}""")
rep("""(${cn && !K.plain ? zh(K.rn ? K.rn(r) : K.n(r)) : `<span lang="vi">${esc(r.vi)}</span>`})""",
    """(${cn && !K.plain ? zh(K.rn ? K.rn(r) : K.n(r)) : isIE(p.c) ? `<span lang="ga">${esc(r.ga)}</span>` : `<span lang="vi">${esc(r.vi)}</span>`})""")

# --- help text
rep("""  <h3>World globe</h3>""",
"""  <h3>Ireland</h3>
  <p>The Republic of Ireland’s 26 counties, in its four provinces: Leinster (12), Munster (6), Connacht (5) and Ulster (3). Ulster’s other six counties are Northern Ireland’s, under the United Kingdom. Ireland shares the European flat map with the UK, at the same scale as every other map. Local government has 31 councils: Dublin is run by four (Dublin City, Fingal, South Dublin, Dún Laoghaire–Rathdown), Cork and Galway by a city and a county council each; the cards say so.</p>
  <p><b>Population:</b> Census 2022 (3 April 2022), CSO; the 26 counties add up to the State’s 5,149,139. The figures were read from a table that cites the CSO.</p>
  <p><b>Boundaries and area:</b> ${IE.source === 'tailte' ? 'Tailte Éireann, Counties – National Statutory Boundaries – Ungeneralised – 2024 (© Tailte Éireann, CC BY 4.0).' : 'a stand-in from Natural Earth, because Tailte Éireann’s county boundaries could not be reached.'} Areas are measured on these shapes before they are simplified for the map, lakes included; islands under 2 km² are not drawn. Where Ireland meets Northern Ireland, the UK’s line (OSNI) is used, so the border is drawn once.</p>
  <p><b>Names and answers:</b> English names with their pronunciation in IPA, and the Irish names. Counties have no established Vietnamese names; Ireland is Ai-len (or Ái Nhĩ Lan). Typed answers are checked by ie-check.js. County towns, largest towns and their positions are from reference knowledge and were not checked against a source here.</p>
  <h3>World globe</h3>""")

# --- "6 new countys": the plural of the unit word in the mode descriptions
rep("m.desc.replace(/province/g, unitWord(1)) : m.desc}", "m.desc.replace(/provinces/g, unitWord(2)).replace(/province/g, unitWord(1)) : m.desc}")

p.write_text(s, encoding='utf-8')
print(f'{n_edits} edits applied to {p}')
