#!/usr/bin/env python3
"""v19: the help text for OpenStreetMap's land around Singapore (after build_sg.py with OSM_LAND and patch_sg2.py).
Usage: python3 patch_sg3.py index.html"""
import sys
from pathlib import Path
A = "<p><b>Around Singapore:</b> the neighbouring countries and their land borders are Natural Earth 1:10m (public domain), at full detail within 110 km of Singapore and simplified to about 2 km further out, so the coasts of Johor, Batam and Bintan are rougher than Singapore’s own. The capital and town dots are placed from reference coordinates, to within about a kilometre.</p>"
B = "<p><b>Around Singapore:</b> within 300 km of Singapore (Johor, Batam, Bintan and the Riau Islands, the coast of Sumatra) the land is OpenStreetMap’s land polygons, © OpenStreetMap contributors, available under the Open Database License (ODbL), via osmdata.openstreetmap.de (data of 30 December 2026), drawn to about 90 m within 110 km and about 600 m beyond. Further out, the neighbouring countries and their land borders are Natural Earth 1:10m (public domain), simplified to about 2 km; which country each piece of OpenStreetMap land belongs to is taken from Natural Earth. The capital and town dots are placed from reference coordinates, to within about a kilometre.</p>"
p = Path(sys.argv[1]); s = p.read_text(encoding='utf-8')
if s.count(A) != 1: sys.exit('help paragraph not found once')
p.write_text(s.replace(A, B), encoding='utf-8'); print('1 edit')
