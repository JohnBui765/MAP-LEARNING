#!/usr/bin/env python3
"""Add the Republic of Ireland's 26 counties (D.ie) to the European frame in index.html.

Inputs
  COUNTIES   a GeoJSON of Ireland's counties in lon/lat. The release uses Tailte Éireann's
             "Counties - National Statutory Boundaries - Ungeneralised - 2024" (CC BY 4.0, from its
             ArcGIS feature service); a feature's county is found from any property whose value names
             one (ie_table.SRC_NAME), so council areas (Fingal, Cork City …) fold into their county.
             With --stand-in, Natural Earth 1:10m admin-1 (public domain) is accepted for testing.
  index.html the app, already holding the United Kingdom (D.gb) and so the European frame. D.ie is
             added; in D.gb the grey Ireland and the Dublin capital dot are taken out; in D.globe
             Ireland and Dublin get the id 'ie'. Every other key is left byte-identical.
Requires Python 3.10+, shapely 2.1+, numpy; imports helpers from build_data.py, build_us.py, build_uk.py.

Usage
  python3 build_ie.py COUNTIES.geojson index.html [--stand-in]

What it does
  1. Projects the counties with the European frame's own Albers projection (equal-area, so a county
     compares truly with a Vietnamese province).
  2. Meets Northern Ireland as the UK's counties are drawn: Ireland gives up what overlaps them and
     takes the narrow gaps in between, so the border is one line.
  3. Measures each county's area on the equal-area map before simplification (land and inland
     water, to the high-water mark, as Tailte Éireann's boundaries are drawn).
  4. Drops islands under IE_MIN_ISLET km², simplifies the 26 counties as one coverage, puts them on
     the integer grid and finds their neighbours, within Ireland and across the border.
"""
import json, math, re, sys
from pathlib import Path

import shapely
from shapely.geometry import Point, Polygon, shape
from shapely.ops import nearest_points, polylabel, unary_union

import build_data as bd
from build_data import encode, parse_rings, bbox, ring_area, segments, colouring, to_polys, _polys, _split_to_nearest
from build_us import Albers, ll_to_world, dumps, DATA_RE
import ie_table

IE_MIN_ISLET = 2.0     # km²: smaller islands are not drawn
IE_SIMPLIFY = 1.6      # world units ≈ 1 km, as for the UK
MIN_DEG2 = 1e-4       # deg² ≈ 0.7 km² at 53°N: smaller source polygons are skipped on reading
BORDER_GAP = 3.0       # world units: gaps with Northern Ireland narrower than about 2 km are closed


def county_lonlat(path):
    G = json.loads(Path(path).read_text(encoding='utf-8'))
    parts = {}
    for f in G['features']:
        vals = [str(v).strip().upper() for v in f['properties'].values() if isinstance(v, str)]
        vals += [re.sub(r'^(COUNTY|CO\.?)\s+', '', v) for v in vals]
        code = next((ie_table.SRC_NAME[v] for v in vals if v in ie_table.SRC_NAME), None)
        if code is None:
            sys.exit(f'no county for feature {f["properties"]}')
        g = shape(f['geometry'])
        if g.area < MIN_DEG2: continue          # islets far under IE_MIN_ISLET: never drawn, skipped early
        parts.setdefault(code, []).append(g.buffer(0))
    codes = {u['c'] for u in ie_table.units()}
    assert set(parts) == codes, sorted(codes ^ set(parts))
    return {k: unary_union(v).buffer(0) for k, v in parts.items()}


def uk_drawn_geom(GB):
    polys = []
    for u in GB['units']:
        for r in parse_rings(u['d']):
            if len(r) >= 3: polys.append(Polygon(r).buffer(0))
    return unary_union(polys).buffer(0)


def uk_units(GB):
    return {u['c']: unary_union([Polygon(r).buffer(0) for r in parse_rings(u['d']) if len(r) >= 3]).buffer(0)
            for u in GB['units'] if u['nation'] == 'Northern Ireland'}


def meet_uk(geoms, uk, ku):
    """Ireland gives up what overlaps the UK's drawn counties and takes the thin gaps in between."""
    land = unary_union(list(geoms.values()))
    over = land.intersection(uk).area * ku * ku
    geoms = {k: g.difference(uk).buffer(0) for k, g in geoms.items()}
    land = unary_union(list(geoms.values()))
    both = land.union(uk)
    near_border = land.buffer(BORDER_GAP * 1.5).intersection(uk.buffer(BORDER_GAP * 1.5))
    touches = lambda q: q.intersects(near_border) and q.distance(land) < 0.5 and q.distance(uk) < 0.5
    # Gaps enclosed by land on all sides (holes in Ireland + the UK) along the border are given to Ireland.
    holes = [Polygon(h) for p in _polys(both) for h in p.interiors]
    gap = [q for q in holes if touches(q)]
    # Open slivers that reach the sea (at Lough Foyle and Carlingford Lough) only where under 1 km²: the
    # sea loughs themselves stay sea.
    closed = both.buffer(BORDER_GAP, join_style='mitre').buffer(-BORDER_GAP, join_style='mitre')
    gap += [q for q in _polys(closed.difference(both).difference(unary_union(holes))) if touches(q) and q.area * ku * ku < 1.0]
    gap = unary_union(gap)
    print(f'Ireland–UK border: {over:,.1f} km² claimed by both (left to the UK), {gap.area * ku * ku:,.1f} km² claimed by neither (given to Ireland)')
    if not gap.is_empty:
        bd.KO_CELL, bd.KO_NEAR = 1, 10
        for k, v in _split_to_nearest(gap, geoms).items():
            geoms[k] = unary_union([geoms[k], v]).buffer(0)
    return geoms


def simplify_coverage(raw, codes, uk, ku):
    units = {k: shapely.set_precision(raw[k], 1e-4) for k in codes}
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in units.values()])])))
    owner = {k: [] for k in codes}
    tree = shapely.STRtree([units[k] for k in codes])
    for f in faces:
        pt = f.point_on_surface()
        hit = [codes[i] for i in tree.query(pt, predicate='intersects')]
        if hit: owner[min(hit, key=lambda k: units[k].distance(pt))].append(f)
    units = {k: unary_union(v) for k, v in owner.items()}
    print(f'Ireland: coverage valid before simplification: {bool(shapely.coverage_is_valid([units[k] for k in codes]))}')
    simp = dict(zip(codes, shapely.coverage_simplify([units[k] for k in codes], IE_SIMPLIFY)))
    simp = {k: g.buffer(0).difference(uk).buffer(0) for k, g in simp.items()}
    # Simplification moves the border with Northern Ireland a little: give back the gaps it opens.
    simp = meet_uk(simp, uk, ku)
    lines = unary_union(shapely.set_precision(unary_union([g.boundary for g in simp.values()]), 1.0))
    faces = list(shapely.get_parts(shapely.polygonize([lines])))
    owner = {k: [] for k in codes}
    vals = [simp[k] for k in codes]
    tree = shapely.STRtree(vals)
    for f in faces:
        pt = f.point_on_surface()
        if uk.contains(pt): continue
        hit = [codes[i] for i in tree.query(pt, predicate='intersects')]
        if not hit:
            hit = [codes[i] for i in tree.query(pt, predicate='dwithin', distance=1.0)]
            if not hit: continue
        owner[min(hit, key=lambda k: simp[k].distance(pt))].append(f)
    out = {k: unary_union(v) for k, v in owner.items()}
    return {k: unary_union([p for p in _polys(g) if p.area * ku * ku >= 1.0]) for k, g in out.items()}


def build(counties_path, D, stand_in):
    GB = D['gb']
    pj = Albers(**GB['frame']['proj'])
    ku = pj.ku
    ll = county_lonlat(counties_path)
    uk = uk_drawn_geom(GB)
    codes = [u['c'] for u in ie_table.units()]
    w = {k: ll_to_world(ll[k], pj) for k in codes}
    w = meet_uk(w, uk, ku)
    areas, raw, dropped = {}, {}, 0
    for k in codes:
        g = w[k]
        areas[k] = g.area * ku * ku
        ps = _polys(g)
        big = max(ps, key=lambda p: p.area)
        keep = [p for p in ps if p.area * ku * ku >= IE_MIN_ISLET or p is big]
        dropped += len(ps) - len(keep)
        raw[k] = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area * ku * ku >= 1.0]) for p in keep])
    print(f'Ireland: {dropped} islands under {IE_MIN_ISLET:.0f} km² dropped; area {sum(areas.values()):,.0f} km²')
    geoms = simplify_coverage(raw, codes, uk, ku)

    # The frame: is Ireland inside the frame's clear circle?
    cx, cy, cr = GB['frame']['circle']
    allg = unary_union(list(geoms.values()))
    far = max(Point(cx, cy).distance(Point(p)) for q in _polys(allg) for p in q.exterior.coords)
    print(f'frame: Ireland reaches {far * ku:,.0f} km from the circle centre; circle radius {cr * ku:,.0f} km')
    assert far < cr, 'Ireland leaves the frame circle'

    units = ie_table.check()
    regions = ie_table.regions(units)
    ratios = []
    for u in units:
        g = geoms[u['c']]
        drawn = g.area * ku * ku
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
        assert dist * ku < 8, (u['c'], 'town outside its county', round(dist * ku, 1), 'km')
        if not g.buffer(-0.5).contains(cpt):
            q = nearest_points(g.buffer(-0.8), cpt)[0]
            u['capXY'] = [round(q.x), round(q.y)]
            print(f"  {u['c']}: {u['cap']} lies {dist * ku:.1f} km outside the drawn shape; its dot is moved inside")
        for k in ('capLat', 'capLon'): u.pop(k)
        if stand_in:
            u['note'] = (u['note'] + ' ' if u['note'] else '') + ('Its border on this map is a stand-in from Natural Earth, '
                         'because Tailte Éireann’s county boundaries could not be reached.')
    ratios.sort()
    print('Ireland: drawn / measured area, lowest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[:4]) +
          '; highest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[-4:][::-1]))
    for i, r in enumerate(regions):
        r['area'] = round(sum(u['area'] for u in units if u['r'] == i))
    segs = {u['c']: segments(parse_rings(u['d'])) for u in units}
    nb = {c: set() for c in codes}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
    # Across the border: Northern Ireland's counties that the county touches.
    ni = uk_units(GB)
    by = {u['c']: u for u in units}
    for u in units:
        g = geoms[u['c']]
        u['nbOther'] = sorted(('gb' + c for c, h in ni.items() if g.distance(h) < 1.0 and g.buffer(1.0).intersection(h).area > 2),
                              key=lambda c: c)
    col = colouring(codes, nb, 5)
    jade = colouring(codes, nb, 8)
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'] = col[u['c']]
        u['jade'] = jade[u['c']]
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    key_order = ['c', 'en', 'ga', 'ipa', 'reg', 'vi', 'alt', 'kind', 'cap', 'capKind', 'town', 'largest', 'r', 'stt', 'pop', 'popYear',
                 'area', 'note', 'd', 'box', 'lab', 'sz', 'capXY', 'nb', 'nbOther', 'col', 'jade', 'areaMap']
    units = [{k: u[k] for k in key_order} for u in units]
    print('across the border: ' + ', '.join(f"{u['en']}: {'/'.join(c[2:] for c in u['nbOther'])}" for u in units if u['nbOther']))
    outline = unary_union(list(geoms.values())).buffer(0)
    return {'regions': regions, 'units': units, 'area': round(sum(u['area'] for u in units)),
            'outline': encode([r for poly in to_polys(outline.simplify(1.0)) for r in poly]), 'outline2': '',
            'bbox': bbox(allb), 'source': 'naturalearth' if stand_in else 'tailte'}


def splice(html, ie):
    m = DATA_RE.search(html)
    old_text = m.group(2)
    D = json.loads(old_text)
    if dumps(D) != old_text: sys.exit('the vn-data JSON does not re-serialise byte for byte; refusing to splice')
    GB = D['gb']
    n0 = len(GB['countries'])
    GB['countries'] = [c for c in GB['countries'] if c['n'] != 'Ireland']
    GB['deco']['capitals'] = [c for c in GB['deco']['capitals'] if c['t'] != 'Dublin']
    assert len(GB['countries']) == n0 - 1
    G = D['globe']
    for c in G['countries']:
        if c['n'] == 'Ireland': c['id'] = 'ie'
    for c in G['cities']:
        if c['n'] == 'Dublin': c['id'] = 'ie'
    assert sum(c['id'] == 'ie' for c in G['countries']) == 1 and sum(c['id'] == 'ie' for c in G['cities']) == 1
    D.pop('ie', None)
    D['ie'] = ie
    new_text = dumps(D)
    return html[:m.start(2)] + new_text + html[m.end(2):], len(old_text), len(new_text)


def main(counties_path, index_path, stand_in=False):
    html = Path(index_path).read_text(encoding='utf-8')
    D = json.loads(DATA_RE.search(html).group(2))
    ie = build(counties_path, D, stand_in)
    new_html, ol, nl = splice(html, ie)
    Path(index_path).write_text(new_html, encoding='utf-8')
    print(f'D.ie: {len(dumps(ie).encode()):,} bytes; vn-data {ol:,} -> {nl:,} characters')


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    main(a[0], a[1], '--stand-in' in sys.argv)
