#!/usr/bin/env python3
"""The regional Singapore frame (cache v18), on top of the v17 index.html after build_sg.py has rebuilt D.sg.
Usage: python3 patch_sg2.py index.html"""
import sys
from pathlib import Path

EDITS = [
    ("// The Singapore frame: Albers with parallels 1.21°N and 1.42°N, so the country is true in size and shape.",
     "// The Singapore frame: Southeast Asia around Singapore, Albers with parallels 0° and 3°N, so Singapore is true in size\n"
     "// and shape (0.04°) and the region around it bends by under 2° inside the clear circle."),
    ("  // Singapore's window is small, so its soft backdrop can be sharper (rb: backdrop pixels per world unit at most).\n"
     "  sg: { id: 'sg', proj: projSG, lon0: D.sg.frame.proj.lon0, ext: D.sg.frame.extent, circle: D.sg.frame.circle, mist: D.sg.frame.mist_km, deco: D.sg.deco, rb: 9, fu: 0.4 },",
     "  sg: { id: 'sg', proj: projSG, lon0: D.sg.frame.proj.lon0, ext: D.sg.frame.extent, circle: D.sg.frame.circle, mist: D.sg.frame.mist_km, deco: D.sg.deco },"),
    ("const BORDL = makeLayer([...parseRings(D.borders), ...parseRings(US.borders), ...parseRings(GB.borders)].map(r => [r]), false);",
     "const BORDL = makeLayer([...parseRings(D.borders), ...parseRings(US.borders), ...parseRings(GB.borders), ...parseRings(SG.borders)].map(r => [r]), false);"),
    ("function handleMapTap(w) {",
     "// Tapping a learnable country that has a map of its own opens that map: Singapore on the Asian map, Việt Nam on\n"
     "// Singapore's. Singapore is a speck on the Asian map, so near it a fingertip's width counts.\n"
     "const FRAME_LINKS = { asia: { Singapore: 'sg' }, sg: { Vietnam: 'vn' } };\n"
     "function frameLinkAt(w) {\n"
     "  const L = FRAME_LINKS[FR.id], r = 16 / cam.k;\n"
     "  if (!L || w[0] < EXT[0] || w[1] < EXT[1] || w[0] > EXT[0] + EXT[2] || w[1] > EXT[1] + EXT[3]) return null;\n"
     "  for (const t of CTRS) {\n"
     "    const to = L[t.n];\n"
     "    if (!to || w[0] < t.fb[0] - r || w[1] < t.fb[1] - r || w[0] > t.fb[2] + r || w[1] > t.fb[3] + r) continue;\n"
     "    if ((t.fb[2] - t.fb[0]) * cam.k < 24 || measure.isPointInPath(t.path, w[0], w[1], 'evenodd')) return to;\n"
     "  }\n"
     "  return null;\n"
     "}\n"
     "function handleMapTap(w) {"),
    ("  let code = provinceAt(w);\n  if (code && !inFocus(code)) {",
     "  let code = provinceAt(w);\n"
     "  if (!code && view === 'learn' && !session) { const to = frameLinkAt(w); if (to) return setFocus(to, false); }\n"
     "  if (code && !inFocus(code)) {"),
    ("so it has a flat map of its own (Albers equal-area, parallels 1.21°N and 1.42°N), at the same scale as every other map: zoom in and it fills the screen, true to size. Malaysia (Johor) and Indonesia (the Riau Islands) are drawn in grey around it.</p>",
     "so it has a flat map of its own: Southeast Asia around Singapore (Albers equal-area, parallels 0° and 3°N, so Singapore keeps its true size and shape), at the same scale as every other map. Zoom in and Singapore fills the screen; zoom out and the region appears, from Johor and the Riau Islands to Kuala Lumpur, Sumatra, Borneo, Jakarta and southern Việt Nam, inside a clear circle 1,000 km around Singapore that fades into the mist. Tap Việt Nam there to open the Vietnam map, and tap Singapore on the Asian map to come here.</p>\n"
     "  <p><b>Around Singapore:</b> the neighbouring countries and their land borders are Natural Earth 1:10m (public domain), at full detail within 110 km of Singapore and simplified to about 2 km further out, so the coasts of Johor, Batam and Bintan are rougher than Singapore’s own. The capital and town dots are placed from reference coordinates, to within about a kilometre.</p>"),
    ("  for (const w of FR.deco.water) put(",
     "  for (const w of FR.deco.water) if (!(w.min > k)) put("),
    ("  for (const i of FR.deco.islands) put(",
     "  for (const i of FR.deco.islands) if (!(i.min > k)) put("),
]


def main(path):
    p = Path(path); s = p.read_text(encoding='utf-8')
    for i, (a, b) in enumerate(EDITS):
        n = s.count(a)
        if n != 1: sys.exit(f'edit {i}: found {n} times: {a[:80]!r}')
        s = s.replace(a, b)
    p.write_text(s, encoding='utf-8')
    print(f'{len(EDITS)} edits')


if __name__ == '__main__':
    main(sys.argv[1])
