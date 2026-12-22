#!/usr/bin/env python3
"""Build the European frame (D.gb): the United Kingdom's 93 counties, in the map data of index.html.

Inputs
  ons/lad.geojson      ONS Local Authority Districts (December 2023) Boundaries UK BGC (generalised to
                       20 m, clipped to the coastline), Open Government Licence v3.0, from the ONS Open
                       Geography Portal's feature service, in lon/lat (EPSG:4326):
                         Local_Authority_Districts_December_2023_Boundaries_UK_BGC/FeatureServer/0
  ons/wards_tees.geojson  ONS Wards (December 2023) Boundaries UK BGC around Stockton-on-Tees, to split it
                       along the River Tees (uk_table.SOUTH_OF_TEES).
  osni/counties.geojson  OSNI's Northern Ireland counties (OSNI Open Data, 50K county boundaries, from
                       OpenDataNI, in CRS84; property CountyName), LPS open data licence. They divide
                       Northern Ireland; its coastline and border are the ONS districts', except that
                       Strangford Lough and Larne Lough, which the ONS districts include, are left out as
                       OSNI's counties leave them out.
  <world-atlas>/       world-atlas 2.0.2 (npm): Natural Earth 1:10m countries for the grey neighbours.
  ne_10m_lakes.geojson Natural Earth 1:10m lakes: lakes of at least UK_LAKE_KM2 (Lough Neagh) are cut out.
  index.html           the app; its <script id="vn-data"> JSON gets the key "gb", and in "globe" the United
                       Kingdom and London get the id 'gb'; every other key is left byte-identical.
Requires Python 3.10+, shapely 2.1+, numpy; imports helpers from build_data.py and build_us.py.

Usage
  python3 build_uk.py SRC_DIR WORLD_ATLAS_DIR NE_LAKES index.html
  (SRC_DIR holds ons/ and osni/ as above.)

What it does
  1. The European frame is a third flat map in the same world units (R = 10301.667 units per Earth
     radius, about 0.618 km per unit), so a county, a state and a Vietnamese province compare truly.
     Its Albers equal-area conic is centred on the North Sea (lon0 = 3°E), so France or Germany can join
     it later; its standard parallels, 51.6°N and 59.6°N, are the minimax choice for the United Kingdom
     (49.8°N to 60.9°N), where the shape error then stays under 0.3°. (Chosen for all of Europe, 36°N to
     71°N, they would be 40°N and 67.6°N, with 3.4° of shape error right across Britain; when more
     countries join, the parallels can be chosen again and the frame rebuilt.) The frame is moved by
     whole units (dx, dy) to lie west of the Asian one, far from it.
  2. The 93 counties from the ONS districts (uk_table.py says which go together), Stockton-on-Tees cut
     by its wards, Northern Ireland cut by OSNI's counties; islands under UK_MIN_ISLET km² dropped; then
     simplified as one coverage and rounded onto the integer grid together, as build_us.py does.
     Areas are measured before the simplification, on the equal-area map, Lough Neagh left out.
  3. The other countries inside the frame's circle are grey shapes, cut along the drawn UK edge.
"""
import json, math, os, re, sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon, box, shape
from shapely.ops import nearest_points, polylabel, unary_union

import build_data as bd
from build_data import encode, parse_rings, bbox, ring_area, segments, colouring, to_polys, to_lines, _polys, _split_to_nearest
import build_us as bu
from build_us import Albers, ll_to_world, best_parallels, topo_lonlat, topo_countries, frame_geom, dumps, DATA_RE
import uk_table

GB_LON0, GB_LAT0 = 3.0, 54.0
UK_S, UK_N = 49.8, 60.9              # the latitudes the parallels are chosen for (Scilly to Shetland)
GB_LAT1, GB_LAT2 = 51.6, 59.6        # = uk_parallels(), asserted in main()
GAP_MIN = 2000
UK_MIN_ISLET = 2.0                   # km²: smaller islands are not drawn
UK_SIMPLIFY = 1.6                    # world units ≈ 1 km, coverage simplification
UK_NEAR = 25
UK_LAKE_KM2 = 300.0
GREY_TOL = 3.0

# Northern Ireland's districts by the county most of each lies in: used only when OSNI's county
# file is missing (a rough stand-in for testing; the release build asserts OSNI was used).
NI_FALLBACK = {'N09000001': 'ANT', 'N09000011': 'DOW', 'N09000002': 'ARM', 'N09000003': 'ANT', 'N09000004': 'LDY',
               'N09000005': 'LDY', 'N09000006': 'FER', 'N09000007': 'DOW', 'N09000009': 'TYR', 'N09000008': 'ANT', 'N09000010': 'DOW'}
OSNI_NAME = {'ANTRIM': 'ANT', 'ARMAGH': 'ARM', 'DOWN': 'DOW', 'FERMANAGH': 'FER', 'LONDONDERRY': 'LDY', 'TYRONE': 'TYR'}


def uk_parallels():
    """Standard parallels (0.2° steps) that minimise the largest angular distortion over UK_S..UK_N."""
    lats = [UK_S + (UK_N - UK_S) * i / 200 for i in range(201)]
    def worst(a, b):
        A = Albers(0, 45, a, b, 1, 1)
        return max(A.omega(x)[0] for x in lats)
    return min((worst(a / 10, c / 10), a / 10, c / 10) for a in range(480, 560, 2) for c in range(a + 2, 640, 2))


def lonlat_units(src):
    """Each county as a lon/lat geometry, and how Northern Ireland was divided."""
    L = json.loads((Path(src) / 'ons' / 'lad.geojson').read_text(encoding='utf-8'))
    lad = {f['properties']['LAD23CD']: shape(f['geometry']).buffer(0) for f in L['features']}
    units = uk_table.units()
    out = {}
    # Stockton-on-Tees: the wards south of the Tees go to North Yorkshire.
    W = json.loads((Path(src) / 'ons' / 'wards_tees.geojson').read_text(encoding='utf-8'))
    stock = lad['E06000004']
    south_names = set(uk_table.SOUTH_OF_TEES) | {'Ingleby Barwick North', 'Ingleby Barwick South', 'Mandale & Victoria', 'Southern Villages'}
    south = unary_union([shape(f['geometry']).buffer(0) for f in W['features'] if f['properties']['WD23NM'] in south_names
                         and shape(f['geometry']).representative_point().within(stock)])
    south = stock.intersection(south.buffer(0.0005)).buffer(0)       # the wards' edges, snapped to the district
    north = stock.difference(south).buffer(0)
    print(f'Stockton-on-Tees: {south.area / stock.area:.1%} of its area south of the Tees (to North Yorkshire)')
    for u in units:
        if u['lads'] is None: continue
        parts = [lad[c] for c in u['lads'] if c != 'E06000004']
        if 'E06000004' in u['lads']: parts.append(south if u['c'] == 'NYK' else north)
        out[u['c']] = unary_union(parts).buffer(0)
    # Northern Ireland.
    ni = unary_union([g for c, g in lad.items() if c.startswith('N')]).buffer(0)
    op = Path(src) / 'osni' / 'counties.geojson'
    if op.exists():
        O = json.loads(op.read_text(encoding='utf-8'))
        cores = {}
        for f in O['features']:
            nm = next(str(v).upper() for k, v in f['properties'].items() if str(v).upper() in OSNI_NAME)
            cores.setdefault(OSNI_NAME[nm], []).append(shape(f['geometry']).buffer(0))
        cores = {k: unary_union(v).buffer(0) for k, v in cores.items()}
        assert sorted(cores) == sorted(OSNI_NAME.values())
        parts = {k: ni.intersection(g).buffer(0) for k, g in cores.items()}
        rest = ni.difference(unary_union(list(cores.values()))).buffer(0)       # outside OSNI's lines
        # The ONS districts include Strangford Lough and Larne Lough, which OSNI's counties leave out as sea:
        # pieces of 2 km² or more are such sea loughs and are dropped; thinner slivers along the coast go
        # to the nearest county.
        km2 = lambda g: ll_to_world(g, Albers(GB_LON0, GB_LAT0, GB_LAT1, GB_LAT2, 6371.0, 1)).area
        sea = [q for q in _polys(rest) if km2(q) >= 2.0]
        print(f'Northern Ireland: {len(sea)} sea loughs dropped ({sum(km2(q) for q in sea):,.0f} km²) that the ONS districts include')
        rest = unary_union([q for q in _polys(rest) if km2(q) < 2.0])
        if not rest.is_empty:
            for k, v in _split_to_nearest(rest, parts).items(): parts[k] = unary_union([parts[k], v]).buffer(0)
        out.update(parts)
        ni_src = 'osni'
    else:
        print('WARNING: OSNI counties missing: Northern Ireland divided by districts as a stand-in')
        for k in OSNI_NAME.values():
            out[k] = unary_union([lad[c] for c, v in NI_FALLBACK.items() if v == k]).buffer(0) if any(v == k for v in NI_FALLBACK.values()) else Polygon()
        # Tyrone has no district of its own: carve Omagh's half out of Fermanagh and Omagh.
        fo = lad['N09000006']
        cut = box(-7.65, 54.45, -6.9, 54.9)
        out['TYR'] = unary_union([out['TYR'], fo.intersection(cut)]).buffer(0)
        out['FER'] = fo.difference(cut).buffer(0)
        ni_src = 'fallback'
    assert sorted(out) == sorted(u['c'] for u in units)
    return out, ni_src


def lake_geoms(lakes_path, pj, region):
    G = json.loads(Path(lakes_path).read_text(encoding='utf-8'))
    out, names = [], []
    for f in G['features']:
        g = shape(f['geometry']).buffer(0)
        b = g.bounds
        if not (-12 < b[0] < 5 and 49 < b[1] < 62): continue
        w = ll_to_world(g, pj)
        if w.area * pj.ku * pj.ku >= UK_LAKE_KM2 and w.intersects(region):
            out.append(w); names.append(f['properties'].get('name') or '?')
    return unary_union(out), names


def county_geoms(ll, pj, lakes):
    KU = pj.ku
    codes = [u['c'] for u in uk_table.units()]
    raw, dropped, areas = {}, 0, {}
    for k in codes:
        g = ll_to_world(ll[k], pj).difference(lakes).buffer(0)
        areas[k] = g.area * KU * KU
        ps = _polys(g)
        big = max(ps, key=lambda p: p.area)
        keep = [p for p in ps if p.area * KU * KU >= UK_MIN_ISLET or p is big]
        dropped += len(ps) - len(keep)
        raw[k] = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area * KU * KU >= 1.0]) for p in keep])
    print(f'UK: {dropped} islands under {UK_MIN_ISLET:.0f} km² dropped')
    units = {k: shapely.set_precision(raw[k], 1e-4) for k in codes}
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in units.values()])])))
    owner = {k: [] for k in codes}
    tree = shapely.STRtree([units[k] for k in codes])
    for f in faces:
        pt = f.point_on_surface()
        hit = [codes[i] for i in tree.query(pt, predicate='intersects')]
        if hit: owner[min(hit, key=lambda k: units[k].distance(pt))].append(f)
    units = {k: unary_union(v) for k, v in owner.items()}
    print(f'UK: coverage valid before simplification: {bool(shapely.coverage_is_valid([units[k] for k in codes]))}')
    simp = dict(zip(codes, shapely.coverage_simplify([units[k] for k in codes], UK_SIMPLIFY)))
    simp = {k: g.buffer(0) for k, g in simp.items()}
    lines = unary_union(shapely.set_precision(unary_union([g.boundary for g in simp.values()]), 1.0))
    faces = list(shapely.get_parts(shapely.polygonize([lines])))
    owner = {k: [] for k in codes}
    vals = [simp[k] for k in codes]
    tree = shapely.STRtree(vals)
    for f in faces:
        pt = f.point_on_surface()
        hit = [codes[i] for i in tree.query(pt, predicate='intersects')]
        if not hit:
            hit = [codes[i] for i in tree.query(pt, predicate='dwithin', distance=1.0)]
            if not hit: continue
        owner[min(hit, key=lambda k: simp[k].distance(pt))].append(f)
    out = {k: unary_union(v) for k, v in owner.items()}
    out = {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 1.0]) for k, g in out.items()}
    return out, areas


NI_STAND_IN = False


def build_units(geoms, areas, pj):
    KU = pj.ku
    units = uk_table.check()
    regions = uk_table.regions(units)
    ratios = []
    for u in units:
        g = geoms[u['c']]
        drawn = g.area * KU * KU
        u['area'] = round(areas[u['c']], 1)
        u['areaMap'] = round(drawn)
        ratios.append((drawn / areas[u['c']], u['c']))
        u['d'] = encode([r for poly in to_polys(g) for r in poly])
        rings = parse_rings(u['d'])
        u['box'] = bbox(max(rings, key=ring_area))
        poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
        pt = polylabel(poly, tolerance=1.0)
        u['lab'] = [round(pt.x), round(pt.y)]
        u['sz'] = round(2 * poly.boundary.distance(pt), 1)
        cpt = Point(pj(u['capLon'], u['capLat']))
        u['capXY'] = [round(cpt.x), round(cpt.y)]
        dist = g.distance(cpt)
        assert dist * KU < 8, (u['c'], 'town outside its county', round(dist * KU, 1), 'km')
        if not g.buffer(-0.5).contains(cpt):
            q = nearest_points(g.buffer(-0.8), cpt)[0]
            u['capXY'] = [round(q.x), round(q.y)]
            print(f"  {u['c']}: {u['cap']} lies {dist * KU:.1f} km outside the drawn shape; its dot is moved inside")
        for k in ('capLat', 'capLon', 'lads'): u.pop(k)
        if NI_STAND_IN and u['nation'] == 'Northern Ireland':
            u['note'] = (u['note'] + ' ' if u['note'] else '') + ('Its border on this map is a rough stand-in drawn from district lines, '
                         'because OSNI’s county map could not be reached; the population is NISRA’s county figure.')
    ratios.sort()
    print('UK: drawn / measured area, lowest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[:5]) +
          '; highest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[-5:][::-1]))
    for i, r in enumerate(regions):
        r['area'] = round(sum(u['area'] for u in units if u['r'] == i))
    segs = {u['c']: segments(parse_rings(u['d'])) for u in units}
    codes = [u['c'] for u in units]
    nb = {c: set() for c in codes}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
    col = colouring(codes, nb, 5)
    jade = colouring(codes, nb, 8)
    by = {u['c']: u for u in units}
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'] = col[u['c']]
        u['jade'] = jade[u['c']]
    print(f'UK: no land neighbour: {", ".join(by[c]["en"] for c in codes if not nb[c]) or "none"}')
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    outline_geom = unary_union(list(geoms.values())).buffer(0)
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    key_order = ['c', 'en', 'ipa', 'vi', 'alt', 'kind', 'nation', 'cap', 'capKind', 'town', 'largest', 'r', 'stt', 'pop', 'popYear',
                 'area', 'note', 'd', 'box', 'lab', 'sz', 'capXY', 'nb', 'col', 'jade', 'areaMap']
    units = [{k: u[k] for k in key_order} for u in units]
    total = round(sum(u['area'] for u in units))
    return {'regions': regions, 'units': units, 'area': total,
            'outline': encode([r for poly in to_polys(outline_geom.simplify(1.0)) for r in poly]), 'outline2': '',
            'bbox': bbox(allb)}, nb, outline_geom


COUNTRY_NAMES = {
    'Ireland': 'Ireland', 'Isle of Man': 'Isle of Man', 'Jersey': 'Jersey', 'Guernsey': 'Guernsey', 'France': 'France',
    'Belgium': 'Belgium', 'Netherlands': 'Netherlands', 'Luxembourg': 'Luxembourg', 'Germany': 'Germany', 'Denmark': 'Denmark',
    'Norway': 'Norway', 'Sweden': 'Sweden', 'Faeroe Is.': 'Faroe Islands', 'Iceland': 'Iceland', 'Switzerland': 'Switzerland',
    'Spain': 'Spain', 'Andorra': 'Andorra', 'Italy': 'Italy', 'Austria': 'Austria', 'Liechtenstein': 'Liechtenstein',
    'Czechia': 'Czechia', 'Poland': 'Poland', 'Monaco': 'Monaco', 'Portugal': 'Portugal', 'Finland': 'Finland',
}
FRAME_CITIES = [('Dublin', 53.3498, -6.2603), ('Paris', 48.8566, 2.3522), ('Brussels', 50.8503, 4.3517), ('Amsterdam', 52.3676, 4.9041),
                ('Luxembourg', 49.6116, 6.1319), ('Oslo', 59.9139, 10.7522), ('Copenhagen', 55.6761, 12.5683), ('Berlin', 52.5200, 13.4050),
                ('Tórshavn', 62.0107, -6.7741), ('Douglas', 54.1523, -4.4861), ('Saint Helier', 49.1868, -2.1065),
                ('Saint Peter Port', 49.4555, -2.5368), ('Bern', 46.9480, 7.4474), ('Reykjavík', 64.1466, -21.9426)]


def build_countries(world_dir, pj, uk_drawn, circle, cr, lakes):
    KU = pj.ku
    T, arcs = topo_lonlat(Path(world_dir) / 'countries-10m.json')
    cs = topo_countries(T, arcs)
    vis = Point(circle).buffer(cr + (bd.MIST_KM + 60) / KU, 128)
    geoms = []
    for c in cs:
        if c['id'] == '826': continue
        lats = [y for P_ in c['polys'] for i in P_[0] for _, y in (arcs[i] if i >= 0 else arcs[~i])]
        if max(lats) < 25 or min(lats) > 80: continue
        w = frame_geom(arcs, c['polys'], pj)
        if w.intersects(vis): geoms.append(dict(c, geom=w))
    unnamed = sorted(c['name'] for c in geoms if c['name'] not in COUNTRY_NAMES)
    if unnamed: print('frame: not drawn (no name in COUNTRY_NAMES):', ', '.join(unnamed))
    shown = [dict(c, name=COUNTRY_NAMES[c['name']]) for c in geoms if c['name'] in COUNTRY_NAMES]
    clipped = {c['name']: c['geom'].intersection(vis).difference(lakes).buffer(0) for c in shown}
    uk_ne = frame_geom(arcs, next(c for c in cs if c['id'] == '826')['polys'], pj).difference(lakes)
    land = unary_union([uk_ne] + list(clipped.values()))
    greys = unary_union(list(clipped.values()))
    gap = uk_drawn.buffer(UK_NEAR).intersection(greys.buffer(UK_NEAR)).intersection(land).difference(uk_drawn).difference(greys)
    gap = unary_union([q for q in _polys(gap) if q.distance(uk_drawn) < 0.5 and q.distance(greys) < 0.5])
    print(f'UK–grey neighbours: {greys.intersection(uk_drawn).area * KU * KU:,.0f} km² claimed by both (given to the UK), '
          f'{gap.area * KU * KU:,.0f} km² claimed by neither (given to the neighbour)')
    near = {n for n, g in clipped.items() if g.distance(uk_drawn) < UK_NEAR}
    if not gap.is_empty:
        for n, v in _split_to_nearest(gap, {n: clipped[n] for n in near}).items(): clipped[n] = unary_union([clipped[n], v]).buffer(0)
    for n in near:
        g = clipped[n]
        clipped[n] = unary_union([g.difference(uk_drawn), uk_drawn.intersection(g.buffer(GREY_TOL + 3))]).buffer(0)
    out = []
    for c in shown:
        n = c['name']
        g = clipped[n].simplify(GREY_TOL, preserve_topology=True)
        if n in near: g = g.buffer(0).difference(uk_drawn)
        min_area = 6 if n in near else 30
        g = unary_union([q for q in _polys(g) if q.area >= 30 or (q.area >= min_area and q.distance(uk_drawn) < 30) or n in ('Jersey', 'Guernsey')])
        polys = to_polys(g, min_area=0 if n in ('Jersey', 'Guernsey') else min_area)
        if not polys: continue
        out.append({'n': n, 'd': encode([r for poly in polys for r in poly]), 'geom': g})
    print(f'frame: grey countries: {", ".join(c["n"] for c in out)}')
    drawn_grey = unary_union([unary_union([Polygon(r).buffer(0) for r in parse_rings(c['d']) if len(r) >= 3]) for c in out])
    ovg = drawn_grey.intersection(uk_drawn)
    wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(ovg)] or [0])
    print(f'UK–grey: overlap {ovg.area * KU * KU:,.2f} km², widest sliver {2 * wide * KU:.2f} km')
    assert 2 * wide < 1.0
    users = {}
    for ci, c in enumerate(cs):
        for a in set(c['arcs']): users.setdefault(a, set()).add(ci)
    uk_i = next(i for i, c in enumerate(cs) if c['id'] == '826')
    shown_i = {i for i, c in enumerate(cs) if COUNTRY_NAMES.get(c['name']) in clipped}
    border_lines = []
    for a, us in users.items():
        if len(us) >= 2 and uk_i not in us and us & shown_i:
            ln = LineString([pj(*q) for q in arcs[a]]).intersection(vis)
            border_lines.extend(to_lines(ln.simplify(1.5)))
    for c in out: del c['geom']
    return out, encode(border_lines), vis


def splice(html, gb):
    m = DATA_RE.search(html)
    old_text = m.group(2)
    D = json.loads(old_text)
    if dumps(D) != old_text: sys.exit('the vn-data JSON does not re-serialise byte for byte; refusing to splice')
    # The globe: the United Kingdom and London get the id 'gb'.
    G = D['globe']
    for c in G['countries']:
        if c['n'] == 'United Kingdom': c['id'] = 'gb'
    for c in G['cities']:
        if c['n'] == 'London': c['id'] = 'gb'
    assert sum(c['id'] == 'gb' for c in G['countries']) == 1 and sum(c['id'] == 'gb' for c in G['cities']) == 1
    rest = {k: v for k, v in D.items() if k != 'gb'}
    new_text = dumps(rest)[:-1] + ',"gb":' + dumps(gb) + '}'
    N = json.loads(new_text)
    assert all(dumps(N[k]) == dumps(D[k]) for k in rest)
    return html[:m.start(2)] + new_text + html[m.end(2):], len(old_text), len(new_text)


def main(src, world_dir, lakes_path, index_path):
    html = Path(index_path).read_text(encoding='utf-8')
    D = json.loads(DATA_RE.search(html).group(2))
    mp = D['meta']['proj']
    R, KU = mp['R'], mp['ku']
    w, l1, l2 = uk_parallels()
    print(f'parallels: minimax over {UK_S}°N–{UK_N}°N gives {l1}°N and {l2}°N, worst {w:.2f}°')
    assert (l1, l2) == (GB_LAT1, GB_LAT2), (l1, l2)
    pj0 = Albers(GB_LON0, GB_LAT0, GB_LAT1, GB_LAT2, R, KU)
    ll, ni_src = lonlat_units(src)
    global NI_STAND_IN
    NI_STAND_IN = ni_src != 'osni'
    s = min(g.bounds[1] for g in ll.values()); n = max(g.bounds[3] for g in ll.values())
    om = [pj0.omega(s + (n - s) * i / 200) for i in range(201)]
    print(f'projection over the UK ({s:.2f}°N–{n:.2f}°N): worst angular distortion {max(o[0] for o in om):.2f}°, '
          f'scale along parallels {min(o[1] for o in om):.3f}–{max(o[1] for o in om):.3f}')
    rough = unary_union([ll_to_world(g, pj0) for g in ll.values()])
    c0 = shapely.minimum_bounding_circle(rough).centroid
    cr = shapely.minimum_bounding_radius(rough) + bd.ROOM_KM / KU
    rv = cr + (bd.MIST_KM + 60) / KU
    ax0, ay0, aw, ah = D['meta']['extent']
    acx, acy = D['meta']['circle'][:2]
    want_cx = ax0 - GAP_MIN - 1000 - rv
    dx = int(math.floor((want_cx - c0.x) / 100) * 100)
    dy = int(round((acy - c0.y) / 100) * 100)
    pj = Albers(GB_LON0, GB_LAT0, GB_LAT1, GB_LAT2, R, KU, dx, dy)
    reach = Point(pj(-3, 55)).buffer(3000)
    lakes, lake_names = lake_geoms(lakes_path, pj, reach)
    print(f'lakes cut out: {", ".join(lake_names) or "none"} ({lakes.area * KU * KU:,.0f} km²)')
    geoms, areas = county_geoms(ll, pj, lakes)
    uk_drawn = unary_union(list(geoms.values()))
    circle = shapely.minimum_bounding_circle(uk_drawn).centroid
    cr = shapely.minimum_bounding_radius(uk_drawn) + bd.ROOM_KM / KU
    print(f'frame: dx={dx}, dy={dy}; circle centre ({circle.x:.0f}, {circle.y:.0f}), radius {cr * KU:,.0f} km')
    data, nb, outline_geom = build_units(geoms, areas, pj)
    countries, borders, vis = build_countries(world_dir, pj, uk_drawn, (circle.x, circle.y), cr, lakes)
    ex0, ey0, ex1, ey1 = vis.bounds
    extent = [math.floor(ex0), math.floor(ey0), math.ceil(ex1 - ex0), math.ceil(ey1 - ey0)]
    gap_x = ax0 - (extent[0] + extent[2])
    overlap = not (extent[0] > ax0 + aw or ax0 > extent[0] + extent[2] or extent[1] > ay0 + ah or ay0 > extent[1] + extent[3])
    print(f'frame: extent {extent}; Asia extent {D["meta"]["extent"]}; overlap {overlap}; gap {gap_x:,} units ({gap_x * KU:,.0f} km)')
    assert not overlap and gap_x >= GAP_MIN
    P = lambda lon, lat: [round(v) for v in pj(lon, lat)]
    in_vis = lambda lon, lat: vis.contains(Point(pj(lon, lat)))
    labels = [('IRELAND', -8.0, 53.2, True), ('FRANCE', 1.5, 48.6, True), ('BELGIUM', 4.6, 50.6), ('NETHERLANDS', 5.6, 52.3),
              ('GERMANY', 9.5, 52.5, True), ('DENMARK', 9.2, 56.0), ('NORWAY', 8.5, 61.0, True), ('SWEDEN', 13.5, 59.5, True),
              ('FAROE ISLANDS', -6.9, 61.9), ('ISLE OF MAN', -4.55, 54.23), ('LUXEMBOURG', 6.1, 49.8), ('UNITED KINGDOM', -1.6, 52.9, True)]
    deco = {
        'countries': [dict({'t': t, 'at': P(lo, la)}, **({'big': True} if rest and rest[0] else {})) for t, lo, la, *rest in labels if in_vis(lo, la)],
        'islands': [{'t': t, 'at': P(lo, la)} for t, lo, la in (('Outer Hebrides', -7.2, 57.9), ('Inner Hebrides', -6.3, 56.9),
                    ('Orkney', -2.9, 59.2), ('Shetland', -1.25, 60.5), ('Anglesey', -4.35, 53.28), ('Isle of Wight', -1.3, 50.68),
                    ('Isles of Scilly', -6.32, 49.93), ('Channel Islands', -2.4, 49.35)) if in_vis(lo, la)],
        'water': [dict({'t': t, 'at': P(lo, la)}, **({'big': True} if big else {})) for t, lo, la, big in (
            ('North Sea', 3.0, 56.0, True), ('Atlantic Ocean', -13.5, 55.0, True), ('Irish Sea', -5.1, 53.7, False),
            ('English Channel', -2.0, 50.1, False), ('Celtic Sea', -7.0, 50.8, False), ('Bristol Channel', -3.9, 51.35, False),
            ('North Channel', -5.6, 55.15, False), ('The Minch', -5.9, 58.05, False), ('Firth of Forth', -2.9, 56.08, False),
            ('Moray Firth', -3.4, 57.75, False), ('The Wash', 0.3, 52.93, False), ('Norwegian Sea', 2.0, 63.5, True),
            ('Skagerrak', 9.0, 57.9, False), ('Bay of Biscay', -4.5, 46.0, False), ('Lough Neagh', -6.45, 54.6, False)) if in_vis(lo, la)],
        'capitals': [{'t': t, 'at': P(lon, lat)} for t, lat, lon in FRAME_CITIES if in_vis(lon, lat)],
    }
    inv_lat = [la for lo in range(-60, 60, 2) for la in range(20, 91, 2) if in_vis(lo, la)]
    deco['grid'] = {'lon': list(range(-180, 180, 2)), 'lat': list(range(min(inv_lat) - 2, 90, 2)), 'tropic': 23.4367, 'arctic': 66.5634}
    data.update({
        'frame': {'proj': pj.meta(), 'circle': [round(circle.x), round(circle.y), round(cr)], 'mist_km': bd.MIST_KM, 'extent': extent},
        'countries': countries, 'borders': borders, 'deco': deco, 'ni_source': ni_src,
    })
    new_html, ol, nl = splice(html, data)
    Path(index_path).write_text(new_html, encoding='utf-8')
    size = len(dumps(data).encode())
    print(f'wrote "gb" ({size / 1024:.1f} KB: paths {sum(len(u["d"]) for u in data["units"]):,} chars, outline {len(data["outline"]):,}, '
          f'countries {sum(len(c["d"]) for c in countries):,}, borders {len(borders):,}); vn-data {ol:,} -> {nl:,} bytes -> {index_path}')
    if ni_src != 'osni': print('WARNING: Northern Ireland used the district stand-in, not OSNI counties')


if __name__ == '__main__':
    if len(sys.argv) != 5: sys.exit(__doc__)
    main(*sys.argv[1:])
