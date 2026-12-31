#!/usr/bin/env python3
"""Build the Singapore frame (D.sg): Singapore's 55 planning areas, in the map data of index.html.

Inputs
  SRC_DIR     the five files planningareas-region-{CR,ER,NR,NER,WR}.1.json: URA's Master Plan 2019
              Planning Area Boundary (No Sea), all vertices kept, in lon/lat, as redistributed by
              github.com/joshuaadela/singapore-json-maps (latest/geojson/regions/hires/, built 29 Nov 2026
              from data.gov.sg dataset d_4765db0e87b9c86336792efe8a1f7a66; Singapore Open Data Licence 1.0).
              The feature property adm2_code is URA's planning-area code; sg_table.py keys on it.
  WORLD_ATLAS world-atlas 2.0.2 (npm) folder: Natural Earth 1:10m countries, for grey Malaysia and Indonesia.
  index.html  the app; its vn-data JSON gets the key "sg", and in "globe" Singapore gets the id 'sg'.
              Every other key is left byte-identical.

Usage
  python3 build_sg.py SRC_DIR WORLD_ATLAS index.html

What it does
  1. The Singapore frame is a fourth flat map in the same world units as the others (R = 10301.667 units per
     Earth radius, about 0.618 km per unit), so a planning area compares truly with a Vietnamese province.
     It uses an Albers equal-area conic with standard parallels 1.21°N and 1.42°N (a sixth in from each end
     of 1.16°N–1.47°N), so shapes bend by far less than 0.01°. It is moved by whole hundreds of units to lie
     south of the Asian frame.
  2. Because the whole country is only about 80 units across, its paths keep two decimals (hundredths of a
     unit, about 6 m): index.html's parseRings reads them in whole hundredths, so shared vertices match exactly.
  3. Each area's area is measured on the equal-area map before simplification. Islands under SG_MIN_ISLET km²
     are dropped (the largest piece is always kept); the 55 areas are simplified as one coverage.
  4. Malaysia and Indonesia inside the frame are grey shapes, kept SG_GAP away from Singapore's drawn coast so
     the Strait of Johor shows as water (Natural Earth's coast is far coarser than URA's).
"""
import json, math, sys
import shapely.ops
from pathlib import Path

import shapely
from shapely.geometry import LineString, Point, Polygon, shape
from shapely.ops import polylabel, unary_union

from build_data import colouring, _polys, to_lines, encode
from build_us import Albers, ll_to_world, topo_lonlat, topo_countries, frame_geom, dumps, DATA_RE
import sg_table

SG_LON0, SG_LAT0, SG_LAT1, SG_LAT2 = 103.82, 1.35, 0.0, 3.0
SG_MIN_ISLET = 0.02      # km²: smaller islands are not drawn (about 140 m across)
SG_SIMPLIFY = 0.03       # world units ≈ 19 m, coverage simplification
SG_CLEAR_KM = 1000       # the clear circle around Singapore: Johor to Cà Mau, Sumatra and west Borneo
SG_MIST_KM = 600         # then the mist thickens over this, as on the other frames
SG_NEAR_KM = 110         # within this of Singapore the grey land keeps Natural Earth's full 1:10m detail
GREY_TOL = 3.0           # world units (≈1.9 km): the grey land further out, as on the UK frame
OSM_KM = 300             # within this of Singapore the grey land is OpenStreetMap's (if OSM_LAND is given), not Natural Earth's
OSM_NEAR_TOL = 0.15       # world units (≈90 m): OpenStreetMap land within SG_NEAR_KM
OSM_MID_TOL = 1.0        # world units (≈620 m): OpenStreetMap land between SG_NEAR_KM and OSM_KM
SG_GAP = 0.25            # world units ≈ 150 m between Singapore's coast and the grey neighbours
GAP_MIN = 2000           # units of empty space between this frame and the Asian one
NEAR_K = 1.2             # screen pixels per world unit from which Singapore's own small names show
Q = 100                  # coordinates are kept in hundredths of a unit
# The grey countries of the frame, by Natural Earth's name; Singapore itself is drawn from URA's areas.
GREY = {'Malaysia': 'Malaysia', 'Indonesia': 'Indonesia', 'Brunei': 'Brunei', 'Thailand': 'Thailand', 'Cambodia': 'Cambodia',
        'Vietnam': 'Vietnam', 'Laos': 'Laos', 'Myanmar': 'Myanmar', 'Philippines': 'Philippines', 'Spratly Is.': 'Spratly Islands'}
# Capitals and large towns of the region (latitude, longitude, from reference knowledge, not from a survey file).
FRAME_CITIES = [('Johor Bahru', 1.4655, 103.7578), ('Batam', 1.1301, 104.0529), ('Tanjung Pinang', 0.9186, 104.4554),
                ('Kuala Lumpur', 3.1390, 101.6869), ('Malacca', 2.1896, 102.2501), ('Kuantan', 3.8077, 103.3260),
                ('George Town', 5.4141, 100.3288), ('Kota Bharu', 6.1254, 102.2381), ('Hat Yai', 7.0086, 100.4747),
                ('Medan', 3.5952, 98.6722), ('Pekanbaru', 0.5071, 101.4478), ('Padang', -0.9471, 100.4172),
                ('Jambi', -1.6101, 103.6131), ('Palembang', -2.9761, 104.7754), ('Bandar Lampung', -5.3971, 105.2668),
                ('Jakarta', -6.2088, 106.8456), ('Pontianak', -0.0263, 109.3425), ('Kuching', 1.5535, 110.3593),
                ('Bandar Seri Begawan', 4.9031, 114.9398), ('Phnom Penh', 11.5564, 104.9282), ('Bangkok', 13.7563, 100.5018),
                ('Hồ Chí Minh City', 10.7769, 106.7009), ('Cà Mau', 9.1769, 105.1524), ('Cần Thơ', 10.0452, 105.7469)]


def fmt(v):
    """An integer number of hundredths as a decimal string: 250 -> '2.5', -5 -> '-0.05', 0 -> '0'."""
    s = f'{abs(v) // Q}' + (f'.{abs(v) % Q:02d}'.rstrip('0') if abs(v) % Q else '')
    return ('-' if v < 0 else '') + s


def q_ring(coords):
    pts = []
    for x, y in coords:
        p = (int(round(x * Q)), int(round(y * Q)))
        if not pts or p != pts[-1]: pts.append(p)
    if len(pts) > 2 and pts[0] == pts[-1]: pts.pop()
    return pts


def encode_q(rings):
    """Like build_data.encode, in hundredths: 'M12.5 -3.25l0.5-1 ...z'; positives after the first get a space."""
    out = []
    for r in rings:
        pts = q_ring(r)
        if len(pts) < 3: continue
        s = f'M{fmt(pts[0][0])} {fmt(pts[0][1])}l'
        for i, ((ax, ay), (bx, by)) in enumerate(zip(pts, pts[1:])):
            for j, v in enumerate((bx - ax, by - ay)):
                s += fmt(v) if (v < 0 or (i == 0 and j == 0)) else ' ' + fmt(v)
        out.append(s + 'z')
    return ''.join(out)


def decode_q(d):
    """The rings of encode_q, in whole hundredths (what index.html's parseRings works in)."""
    import re
    rings = []
    for m in re.finditer(r'M(-?[\d.]+) (-?[\d.]+)l([^z]*)z', d):
        x, y = round(float(m.group(1)) * Q), round(float(m.group(2)) * Q)
        ring = [(x, y)]
        nums = re.findall(r'-?[\d.]+', m.group(3))
        for i in range(0, len(nums) - 1, 2):
            x += round(float(nums[i]) * Q); y += round(float(nums[i + 1]) * Q); ring.append((x, y))
        rings.append(ring)
    return rings


def rings_of(g):
    return [r for p in _polys(g) for r in [list(p.exterior.coords)] + [list(h.coords) for h in p.interiors]]


def segs(rings):
    keys = set()
    for r in rings:
        for i in range(len(r)):
            a, b = r[i], r[(i + 1) % len(r)]
            if a != b: keys.add((a, b) if a < b else (b, a))
    return keys


def rnd(v): return round(v, 2)


URA_KM2 = {}            # the source's own area per planning area (area_km2), filled by read_areas


def read_areas(src):
    ll = {}
    for reg in ('CR', 'ER', 'NR', 'NER', 'WR'):
        G = json.loads((Path(src) / f'planningareas-region-{reg}.1.json').read_text(encoding='utf-8'))
        for f in G['features']:
            c = f['properties']['adm2_code']
            ll.setdefault(c, []).append(shape(f['geometry']).buffer(0))
            URA_KM2[c] = URA_KM2.get(c, 0) + f['properties']['area_km2']
    codes = {u['c'] for u in sg_table.units()}
    assert set(ll) == codes, sorted(codes ^ set(ll))
    return {k: unary_union(v).buffer(0) for k, v in ll.items()}


def clean_coverage(vals, KU):
    """Make the areas a clean coverage: every face of their borders goes to one area, and slivers of gap
    between two areas (under SLIVER_M2) go to the nearest. URA's file has a few of each, of a few m²."""
    SLIVER_M2 = 2000
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in vals])])))
    tree = shapely.STRtree(vals)
    owner = [[] for _ in vals]
    over = gaps = 0
    for f in faces:
        pt = f.point_on_surface()
        hit = list(tree.query(pt, predicate='intersects'))
        if len(hit) > 1: over += f.area
        if not hit:
            if f.area * KU * KU * 1e6 > SLIVER_M2: continue        # a real hole (a lake, or the sea in a bay)
            hit = list(tree.query(f, predicate='dwithin', distance=0.05))
            if len(hit) < 2: continue
            gaps += f.area
        owner[min(hit, key=lambda i: vals[i].distance(pt))].append(f)
    print(f'coverage: {over * KU * KU * 1e6:,.0f} m² claimed twice, {gaps * KU * KU * 1e6:,.0f} m² of gap filled')
    return [shapely.set_precision(unary_union(o), 1 / Q) for o in owner]


def osm_pieces(osm_path, pj, centre, cs, arcs):
    """OpenStreetMap's land within OSM_KM of Singapore, cut into pieces, each given to the Natural Earth country it
    overlaps most (or, if none, the nearest). Pieces that fall to Singapore are dropped: URA draws Singapore."""
    KU = pj.ku
    G = json.loads(Path(osm_path).read_text(encoding='utf-8'))
    land = ll_to_world(shape(G['geometry']).buffer(0), pj).intersection(Point(centre).buffer(OSM_KM / KU, 256)).buffer(0)
    who = {c['name']: frame_geom(arcs, c['polys'], pj).buffer(0) for c in cs if c['name'] in ('Malaysia', 'Indonesia', 'Singapore')}
    near = {n: g.buffer(1.6) for n, g in who.items()}
    out = {n: [] for n in who}
    for q in _polys(land):
        ov = {n: q.intersection(g).area for n, g in near.items()}
        n = max(ov, key=ov.get) if max(ov.values()) > 0 else min(who, key=lambda n: who[n].distance(q))
        out[n].append(q)
    print('OSM land: ' + ', '.join(f'{n} {len(v)} pieces {sum(x.area for x in v) * KU * KU:,.0f} km²' for n, v in out.items()))
    return {n: unary_union(v) for n, v in out.items() if n != 'Singapore'}


def build_countries(world_dir, pj, sg_drawn, sg_centre, vis, osm_path=None):
    """The grey countries inside the frame, and the land borders between them. Within SG_NEAR_KM of Singapore the land
    keeps full detail and stays SG_GAP off Singapore's drawn coast (so the Strait of Johor shows); further out it is
    simplified, as on the UK frame. With OSM_LAND, the land within OSM_KM is OpenStreetMap's (sharper than Natural
    Earth 1:10m) and Natural Earth's starts just inside that circle, so no seam opens between them."""
    KU = pj.ku
    T, arcs = topo_lonlat(Path(world_dir) / 'countries-10m.json')
    cs = topo_countries(T, arcs)
    near = Point(sg_centre).buffer(SG_NEAR_KM / KU, 128)
    near_in = Point(sg_centre).buffer(SG_NEAR_KM / KU - 2, 128)
    osm = osm_pieces(osm_path, pj, sg_centre, cs, arcs) if osm_path else {}
    osm_in = Point(sg_centre).buffer(OSM_KM / KU - 2, 256)
    keep_off = sg_drawn.buffer(SG_GAP)
    out, shown_i = [], set()
    for ci, c in enumerate(cs):
        if c['name'] not in GREY: continue
        lats = [y for P_ in c['polys'] for i in P_[0] for _, y in (arcs[i] if i >= 0 else arcs[~i])]
        if max(lats) < -20 or min(lats) > 25: continue
        g = frame_geom(arcs, c['polys'], pj).intersection(vis).buffer(0)
        if g.is_empty: continue
        if c['name'] in osm:
            o = osm[c['name']]
            fine = o.intersection(near).difference(keep_off).buffer(0).simplify(OSM_NEAR_TOL, preserve_topology=True).buffer(0)
            mid = o.difference(near_in).buffer(0).simplify(OSM_MID_TOL, preserve_topology=True).buffer(0)
            fine = unary_union([q for q in _polys(fine) if q.area >= 0.25])
            mid = unary_union([q for q in _polys(mid) if q.area >= 1.5])
            g = g.difference(osm_in).buffer(0)
        else:
            fine = g.intersection(near).difference(keep_off).buffer(0).simplify(0.08, preserve_topology=True).buffer(0)
            fine = unary_union([q for q in _polys(fine) if q.area >= 0.05])
            mid = None
            g = g.difference(near_in).buffer(0)
        coarse = g.simplify(GREY_TOL, preserve_topology=True).buffer(0)
        coarse = unary_union([q for q in _polys(coarse) if q.area >= 4 or (c['name'] == 'Spratly Is.' and q.area >= 0.05)])
        g = unary_union([x for x in (fine, mid, coarse) if x is not None]).buffer(0).difference(keep_off).buffer(0)
        g = shapely.set_precision(g, 1 / Q)
        if g.is_empty: continue
        shown_i.add(ci)
        out.append({'n': GREY[c['name']], 'd': encode_q(rings_of(g)), 'geom': g})
    print('frame: grey countries:', ', '.join(f"{c['n']} ({len(c['d']) / 1024:.0f} KB)" for c in out))
    users = {}
    for ci, c in enumerate(cs):
        for a in set(c['arcs']): users.setdefault(a, set()).add(ci)
    lines = []
    for a, us in users.items():
        if len(us) >= 2 and us <= shown_i:
            ln = LineString([pj(*q) for q in arcs[a]]).intersection(vis)
            lines.extend(to_lines(ln.simplify(1.5)))
    print(f'frame: {len(lines)} land-border lines')
    return out, encode(lines)


def main(src, world_dir, index_path, osm_path=None):
    html = Path(index_path).read_text(encoding='utf-8')
    m = DATA_RE.search(html)
    D = json.loads(m.group(2))
    if dumps(D) != m.group(2): sys.exit('the vn-data JSON does not re-serialise byte for byte; refusing to splice')
    mp = D['meta']['proj']
    R, KU = mp['R'], mp['ku']
    ll = read_areas(src)

    # Where the frame goes: south of the Asian frame, with GAP_MIN units between.
    pj0 = Albers(SG_LON0, SG_LAT0, SG_LAT1, SG_LAT2, R, KU)
    rough = unary_union([ll_to_world(g, pj0) for g in ll.values()])
    c0 = shapely.minimum_bounding_circle(rough).centroid
    cr = SG_CLEAR_KM / KU
    rv = cr + (SG_MIST_KM + 60) / KU
    ax0, ay0, aw, ah = D['meta']['extent']
    dx = int(round(-c0.x / 100) * 100)
    dy = int(math.ceil((ay0 + ah + GAP_MIN + rv - c0.y) / 100) * 100)
    pj = Albers(SG_LON0, SG_LAT0, SG_LAT1, SG_LAT2, R, KU, dx, dy)
    om = [pj.omega(1.15 + 0.33 * i / 100)[0] for i in range(101)]
    om2 = [pj.omega(-9 + 18.2 * i / 200)[0] for i in range(201)]
    print(f'projection: worst angular distortion over Singapore {max(om):.5f}°, over the clear circle (9°S–9°N) {max(om2):.2f}°')

    units = sg_table.check()
    codes = [u['c'] for u in units]
    w = {k: ll_to_world(ll[k], pj) for k in codes}
    areas, raw, dropped = {}, {}, 0
    for k in codes:
        g = w[k]
        areas[k] = g.area * KU * KU
        ps = _polys(g)
        big = max(ps, key=lambda p: p.area)
        keep = [p for p in ps if p.area * KU * KU >= SG_MIN_ISLET or p is big]
        dropped += len(ps) - len(keep)
        raw[k] = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area * KU * KU >= SG_MIN_ISLET]) for p in keep])
    print(f'Singapore: {dropped} islands under {SG_MIN_ISLET} km² dropped; area on the sphere {sum(areas.values()):,.1f} km², URA {sum(URA_KM2.values()):,.1f} km²')
    worst = max(abs(areas[k] / URA_KM2[k] - 1) for k in codes)
    print(f'  sphere / URA per area: {min(areas[k] / URA_KM2[k] for k in codes):.4f}–{max(areas[k] / URA_KM2[k] for k in codes):.4f}')
    vals = clean_coverage([shapely.set_precision(raw[k], 1 / Q) for k in codes], KU)
    print('coverage valid before simplification:', bool(shapely.coverage_is_valid(vals)))
    simp = list(shapely.coverage_simplify(vals, SG_SIMPLIFY))
    geoms = {k: shapely.set_precision(g, 1 / Q).buffer(0) for k, g in zip(codes, simp)}

    sg_drawn = unary_union(list(geoms.values())).buffer(0)
    circle = shapely.minimum_bounding_circle(sg_drawn).centroid
    cr = SG_CLEAR_KM / KU
    vis = Point(circle).buffer(cr + (SG_MIST_KM + 60) / KU, 128)
    ex0, ey0, ex1, ey1 = vis.bounds
    extent = [math.floor(ex0), math.floor(ey0), math.ceil(ex1 - ex0), math.ceil(ey1 - ey0)]
    gap = extent[1] - (ay0 + ah)
    print(f'frame: dx={dx}, dy={dy}; circle ({circle.x:.1f}, {circle.y:.1f}) radius {cr * KU:.1f} km; extent {extent}; gap below Asia {gap} units')
    assert gap >= GAP_MIN
    for k in ('us', 'gb'):
        e = D[k]['frame']['extent']
        assert extent[0] > e[0] + e[2] or e[0] > extent[0] + extent[2] or extent[1] > e[1] + e[3] or e[1] > extent[1] + extent[3], k

    regions = sg_table.regions(units)
    ratios = []
    for u in units:
        g = geoms[u['c']]
        rings = rings_of(g)
        u['d'] = encode_q(rings)
        qr = decode_q(u['d'])
        assert all(len(r) >= 3 for r in qr)
        big = max(_polys(g), key=lambda p: p.area)
        b = big.bounds
        u['box'] = [rnd(b[0]), rnd(b[1]), rnd(b[2] - b[0]), rnd(b[3] - b[1])]
        pt = polylabel(big, tolerance=0.02)
        u['lab'] = [rnd(pt.x), rnd(pt.y)]
        u['sz'] = rnd(2 * big.boundary.distance(pt))
        u['area'] = round(URA_KM2[u['c']], 2)       # URA's own figure (on the ellipsoid); areas[] is the sphere's
        u['areaMap'] = round(g.area * KU * KU, 2)
        ratios.append((g.area * KU * KU / areas[u['c']], u['c']))
        u['cap'], u['capXY'] = '', None
        u['_segs'] = segs(qr)
    ratios.sort()
    print('drawn / measured area, lowest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[:4]) +
          '; highest: ' + ', '.join(f'{c} {r:.3f}' for r, c in ratios[-4:][::-1]))
    nb = {c: set() for c in codes}
    by = {u['c']: u for u in units}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if by[a]['_segs'] & by[b]['_segs']: nb[a].add(b); nb[b].add(a)
    col = colouring(codes, nb, 5)
    jade = colouring(codes, nb, 8)
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'], u['jade'] = col[u['c']], jade[u['c']]
        del u['_segs']
    alone = [u['en'] for u in units if not u['nb']]
    print('no land neighbour:', ', '.join(alone) or 'none')
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        r['area'] = round(sum(u['area'] for u in us), 1)
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        # A region's box covers all of its pieces, not only each unit's biggest one.
        rg = unary_union([geoms[u['c']] for u in us]).bounds
        r['bbox'] = [rnd(rg[0]), rnd(rg[1]), rnd(rg[2] - rg[0]), rnd(rg[3] - rg[1])]
    key_order = ['c', 'en', 'zh', 'py', 'ipa', 'alt', 'r', 'stt', 'pop', 'popYear', 'area', 'origin', 'note', 'cap', 'capXY',
                 'd', 'box', 'lab', 'sz', 'nb', 'col', 'jade', 'areaMap']
    units = [{k: u[k] for k in key_order} for u in units]
    allb = sg_drawn.bounds
    outline = encode_q(rings_of(sg_drawn.simplify(0.02).buffer(0)))
    countries, borders = build_countries(world_dir, pj, sg_drawn, (circle.x, circle.y), vis, osm_path)

    land = unary_union([sg_drawn] + [c.pop('geom') for c in countries])
    P = lambda lon, lat: [rnd(v) for v in pj(lon, lat)]
    in_vis = lambda lon, lat: vis.contains(Point(pj(lon, lat)))
    sea = vis.difference(land.buffer(0.8))
    def at_sea(t, lon, lat):
        """The label's point, or the nearest point at least 0.8 units (500 m) out to sea."""
        p = Point(pj(lon, lat))
        if sea.contains(p): return [rnd(p.x), rnd(p.y)]
        q = shapely.ops.nearest_points(sea, p)[0]
        print(f'  water label {t}: moved {p.distance(q) * KU:.1f} km out to sea')
        return [rnd(q.x), rnd(q.y)]
    near_names = ('Pulau Ubin', 'Pulau Tekong', 'Sentosa', 'Jurong Island', 'Strait of Johor', 'Singapore Strait')
    big = ('East Sea', 'Java Sea', 'Strait of Malacca', 'Gulf of Thailand', 'Andaman Sea')
    deco = {
        # Country names are plain (not the faint big kind, which only shows below zoom 0.1, never reached here).
        'countries': [{'t': t, 'at': P(lo, la)} for t, lo, la in (
            ('MALAYSIA', 103.66, 1.60), ('MALAYSIA', 102.30, 3.90), ('MALAYSIA', 113.30, 2.60), ('INDONESIA', 103.90, 0.80),
            ('INDONESIA', 102.60, -1.60), ('INDONESIA', 112.00, -1.30), ('BRUNEI', 114.70, 4.55), ('THAILAND', 99.90, 8.10),
            ('CAMBODIA', 104.90, 12.30), ('VIỆT NAM', 106.80, 11.70), ('MYANMAR', 98.90, 11.80), ('LAOS', 106.00, 14.90),
            ('PHILIPPINES', 118.60, 9.40)) if in_vis(lo, la)],
        # Singapore's own islands and the Strait of Johor are named only from zoom NEAR_K in (min), so they don't crowd the region.
        'islands': [dict({'t': t, 'at': P(lo, la)}, **({'min': NEAR_K} if t in near_names else {})) for t, lo, la in (
            ('Pulau Ubin', 103.960, 1.418), ('Pulau Tekong', 104.040, 1.418), ('Sentosa', 103.830, 1.2555),
            ('Jurong Island', 103.700, 1.262), ('Batam', 104.03, 1.06), ('Bintan', 104.42, 1.09), ('Karimun', 103.40, 1.05),
            ('Sumatra', 100.60, 0.60), ('Borneo', 113.80, 0.80), ('Bangka', 106.10, -2.20), ('Belitung', 107.90, -2.85),
            ('Lingga', 104.60, -0.20), ('Tioman', 104.17, 2.80), ('Anambas Islands', 106.25, 3.20), ('Natuna Islands', 108.20, 3.90),
            ('Phú Quốc', 103.95, 10.25), ('Côn Đảo', 106.60, 8.68), ('Spratly Islands', 114.30, 10.10)) if in_vis(lo, la)],
        'water': [dict({'t': t, 'at': at_sea(t, lo, la)}, **({'big': True} if t in big else {}), **({'min': NEAR_K} if t in near_names else {})) for t, lo, la in (
            ('Singapore Strait', 103.86, 1.19), ('Strait of Johor', 103.640, 1.400), ('Strait of Johor', 103.985, 1.445),
            ('East Sea', 108.80, 6.00), ('Java Sea', 109.50, -4.80), ('Strait of Malacca', 100.70, 3.10),
            ('Gulf of Thailand', 102.00, 9.40), ('Karimata Strait', 108.70, -1.70), ('Andaman Sea', 97.40, 9.00),
            ('Equator', 106.40, 0.0), ('Sulu Sea', 120.50, 8.50)) if in_vis(lo, la)],
        'capitals': [{'t': t, 'at': P(lon, lat)} for t, lat, lon in FRAME_CITIES if in_vis(lon, lat)],
    }
    inv_lat = [la for lo in range(80, 130, 2) for la in range(-30, 31, 2) if in_vis(lo, la)]
    deco['grid'] = {'lon': list(range(-180, 180, 2)), 'lat': list(range(min(inv_lat) - 2, max(inv_lat) + 4, 2)), 'tropic': 23.4367}
    sg = {'regions': regions, 'units': units, 'area': round(sum(URA_KM2.values()), 1),
          'outline': outline, 'outline2': '', 'bbox': [rnd(allb[0]), rnd(allb[1]), rnd(allb[2] - allb[0]), rnd(allb[3] - allb[1])],
          'frame': {'proj': pj.meta(), 'circle': [round(circle.x, 1), round(circle.y, 1), round(cr, 1)], 'mist_km': SG_MIST_KM, 'extent': extent},
          'countries': countries, 'borders': borders, 'deco': deco, 'source': 'ura-mp2019-via-github', 'land_source': 'osm-land-polygons' if osm_path else 'natural-earth-10m'}

    # The globe: Singapore and its city get the id 'sg'.
    G = D['globe']
    for c in G['countries']:
        if c['n'] == 'Singapore': c['id'] = 'sg'
    for c in G['cities']:
        if c['n'] == 'Singapore': c['id'] = 'sg'
    assert sum(c['id'] == 'sg' for c in G['countries']) == 1 and sum(c['id'] == 'sg' for c in G['cities']) == 1
    D.pop('sg', None)
    D['sg'] = sg
    new_text = dumps(D)
    Path(index_path).write_text(html[:m.start(2)] + new_text + html[m.end(2):], encoding='utf-8')
    print(f'D.sg: {len(dumps(sg).encode()) / 1024:.1f} KB (paths {sum(len(u["d"]) for u in units):,} chars, '
          f'countries {sum(len(c["d"]) for c in countries):,}); vn-data {len(m.group(2)):,} -> {len(new_text):,} characters')


if __name__ == '__main__':
    main(*sys.argv[1:5])
