#!/usr/bin/env python3
"""Build the American frame (D.us) and the globe data (D.globe) of the map data in index.html.

Inputs
  ne_10m_admin_1_states_provinces.geojson
                       Natural Earth 1:10m admin-1 (public domain), for the 50 states and DC; the
                       same file build_data.py uses for Japan and Russia.
  <world-atlas>/       world-atlas 2.0.2 (npm), Natural Earth 1:10m and 1:50m admin-0 countries as
                       TopoJSON (public domain; ISC-licensed packaging): countries-10m.json for the grey
                       neighbours and their borders, countries-50m.json for the globe.
  ne_10m_lakes.geojson Natural Earth 1:10m lakes (public domain), next to the admin-1 file or in $MAP_LAKES:
                         curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_lakes.geojson
                       Natural Earth's admin-1 states include their shares of the Great Lakes; lakes of
                       at least US_LAKE_KM2 are cut out of the states and the grey countries.
  index.html           the app; its <script id="vn-data"> JSON gets the keys "us" and "globe", and
                       every other key is left byte-identical.
  us_table.py          the 51 units: names, capitals, 2020 census population, Census Bureau areas,
                       Census divisions.
Requires Python 3.10+, shapely 2.1+ and numpy; imports small helpers from build_data.py (which must
sit next to this script with vietnam63-base.json and the other tables).

Usage
  python3 build_us.py path/to/ne_10m_admin_1_states_provinces.geojson path/to/world-atlas/package path/to/index.html

What it does
  1. The American frame is a second flat map in the same world units as the Asian one (D.meta.proj:
     R = 10301.667 units per Earth radius, about 0.618 km per unit at the standard parallels), so a
     state and a Vietnamese province are drawn at the same true scale. Its own Albers equal-area
     conic (US_PROJ) has standard parallels 29.8°N and 67.2°N: the minimax choice over the 51 units,
     Hawaii's Big Island (18.9°N) to Point Barrow (71.4°N), with every unit in its true place (no
     insets, no shrinking). On the sphere an Albers conic's shape error depends on latitude only;
     the worst is 6.3° at both ends and in the middle (48.5°N), linear scale 0.947–1.056.
     lon0 = 100°W only turns the whole map (the lower 48 stand upright); longitudes are taken
     relative to it and normalised into (-180°, 180°], so the Aleutians beyond 180° stay in place.
     The frame is then moved by (dx, dy) whole units so that its circle and extent lie east of the
     Asian extent, far from it: projected point = albers(lon, lat) + (dx, dy).
  2. The 51 units from Natural Earth 1:10m admin-1, islands under US_MIN_ISLET km² dropped, simplified
     as one coverage (neighbours keep identical shared edges) and rounded onto the integer grid
     together, as build_data.py does for Russia. Lakes of at least 300 km² are cut out; drawn areas
     are checked against Census LAND areas (US_AREA_CAUSE explains those more than 3% off).
  3. The other countries inside the frame's circle are grey shapes, cut along the drawn US edge
     (the slivers between them and the states go to the neighbour, what they overlap goes to the
     US), with their land borders, their capitals and labels.
  4. D.globe: every country of Natural Earth 1:50m in plain lon/lat, simplified arc by arc (so that
     neighbours keep shared borders), as delta-coded integer rings (q = 100 per degree), with
     Crimea and Sevastopol drawn with Ukraine as in the flat map, and the world's national capitals.
"""
import json, math, os, re, sys
from pathlib import Path

import numpy as np
import shapely
from shapely.affinity import translate
from shapely.geometry import LineString, MultiLineString, Point, Polygon, box, shape
from shapely.ops import nearest_points, polylabel, unary_union

import build_data as bd
from build_data import encode, parse_rings, bbox, ring_area, segments, colouring, to_polys, to_lines, _polys, _split_to_nearest
import us_table

# ---------------------------------------------------------------- the frame's projection
US_LON0, US_LAT0, US_LAT1, US_LAT2 = -100.0, 45.0, 29.8, 67.2
GAP_MIN = 2000                      # world units between the Asian and the American extents, at least
US_MIN_ISLET = 8.0                  # km²: smaller islands are not drawn
US_SIMPLIFY = 6.0                   # world units ≈ 3.7 km, coverage simplification
US_NEAR = 25                        # world units ≈ 15 km: gaps with the grey neighbours narrower than this are closed
US_AREA_WARN = 0.03
US_LAKE_KM2 = 300.0
GREY_TOL = 4.0                      # world units, simplification of the grey neighbours                 # lakes at least this big are cut out of the states and the grey countries

class Albers:
    """Albers equal-area conic on the sphere in the app's world units (x east, y south), plus (dx, dy)."""
    def __init__(self, lon0, lat0, lat1, lat2, R, ku, dx=0, dy=0):
        r = math.radians
        self.lon0, self.lat0, self.lat1, self.lat2, self.R, self.ku, self.dx, self.dy = lon0, lat0, lat1, lat2, R, ku, dx, dy
        self.n = (math.sin(r(lat1)) + math.sin(r(lat2))) / 2
        self.C = math.cos(r(lat1)) ** 2 + 2 * self.n * math.sin(r(lat1))
        self.rho0 = self.rho(lat0)
        self.cut = lon0 + 180 if lon0 < 0 else lon0 - 180      # the meridian opposite lon0
    def rho(self, lat): return self.R * math.sqrt(self.C - 2 * self.n * math.sin(math.radians(lat))) / self.n
    def dlon(self, lon):
        d = lon - self.lon0
        return d - 360 * math.ceil((d - 180) / 360)
    def __call__(self, lon, lat): return self.at(self.dlon(lon), lat)
    def at(self, d, lat):
        """From a longitude already taken relative to lon0 (not normalised)."""
        rr, t = self.rho(lat), self.n * math.radians(d)
        return rr * math.sin(t) + self.dx, rr * math.cos(t) - self.rho0 + self.dy
    def omega(self, lat):
        k = self.n * self.rho(lat) / (self.R * math.cos(math.radians(lat)))
        return math.degrees(2 * math.asin(abs(1 / k - k) / (1 / k + k))), k
    def meta(self):
        return {'lon0': self.lon0, 'lat0': self.lat0, 'lat1': self.lat1, 'lat2': self.lat2, 'R': self.R, 'ku': self.ku, 'dx': self.dx, 'dy': self.dy}

def ll_to_world(g, pj):
    """A lon/lat geometry in frame units; pieces on either side of the cut meridian are projected apart."""
    c = pj.cut
    parts = [g.intersection(box(-180, -90, c, 90)), g.intersection(box(c, -90, 180, 90))] if g.bounds[0] < c < g.bounds[2] else [g]
    out = [shapely.transform(q, lambda a: [pj(x, y) for x, y in a]).buffer(0) for q in parts if not q.is_empty]
    return unary_union(out).buffer(0) if len(out) > 1 else (out[0] if out else Polygon())

def best_parallels(s, n):
    """Standard parallels (0.1° steps) that minimise the largest angular distortion between s and n."""
    lats = [s + (n - s) * i / 200 for i in range(201)]
    def worst(l1, l2):
        a = Albers(0, 45, l1, l2, 1, 1)
        return max(a.omega(x)[0] for x in lats)
    best = min(((worst(a / 10, c / 10), a / 10, c / 10) for a in range(180, 400, 4) for c in range(a + 4, 720, 4)))
    _, l1, l2 = best
    return min(((worst(a / 10, c / 10), a / 10, c / 10) for a in range(int(l1 * 10) - 4, int(l1 * 10) + 5)
                for c in range(int(l2 * 10) - 4, int(l2 * 10) + 5)))

# ---------------------------------------------------------------- Natural Earth countries (TopoJSON)
def topo_lonlat(path):
    """[(name, id, [[ring lon/lat], ...] per polygon ...)], arcs in lon/lat."""
    T = json.loads(Path(path).read_text())
    sc, tr = T['transform']['scale'], T['transform']['translate']
    arcs = []
    for a in T['arcs']:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy
            pts.append((x * sc[0] + tr[0], y * sc[1] + tr[1]))
        arcs.append(pts)
    return T, arcs

def topo_ring(arcs, ix):
    out = []
    for i in ix:
        seg = arcs[i] if i >= 0 else arcs[~i][::-1]
        out.extend(seg if not out else seg[1:])
    return out

def topo_countries(T, arcs):
    out = []
    for g in T['objects']['countries']['geometries']:
        if g['type'] not in ('Polygon', 'MultiPolygon'): continue
        polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
        out.append({'name': g['properties']['name'], 'id': g.get('id'), 'polys': polys,
                    'arcs': [i if i >= 0 else ~i for P_ in polys for r in P_ for i in r]})
    return out

def frame_geom(arcs, polys, pj):
    """A country of the TopoJSON in frame units, safe across ±180° and the cut meridian: each ring's
    longitudes are taken relative to lon0 and unwrapped (no step over 180°), each polygon is moved by a
    whole turn so that it starts within (-180°, 180°], and what then lies beyond ±180° is cut off and
    moved back by a turn before it is projected."""
    shp = []
    for P_ in polys:
        rings = []
        for r in P_:
            pts, prev = [], None
            for lon, lat in topo_ring(arcs, r):
                d = lon - pj.lon0
                if prev is None: d = d - 360 * math.ceil((d - 180) / 360)
                else:
                    while d - prev > 180: d -= 360
                    while d - prev < -180: d += 360
                pts.append((d, max(-85.0, min(85.0, lat)))); prev = d
            rings.append(pts)
        if len(rings[0]) >= 4: shp.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4]).buffer(0))
    g = unary_union(shp)
    pieces = []
    for k in (-1, 0, 1):
        q = g.intersection(box(-180 + 360 * k, -90, 180 + 360 * k, 90))
        if not q.is_empty: pieces.append(translate(q, -360 * k, 0))
    out = []
    for q in pieces:
        out.append(shapely.transform(q, lambda a: [pj.at(x, y) for x, y in a]).buffer(0))
    return unary_union(out).buffer(0) if out else Polygon()

def lonlat_geom(arcs, polys, lat_clip=-85.0):
    shp = []
    for P_ in polys:
        rings = [[(x, max(lat_clip, min(85.0, y))) for x, y in topo_ring(arcs, r)] for r in P_]
        if len(rings[0]) >= 4: shp.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4]).buffer(0))
    return unary_union(shp)

# ---------------------------------------------------------------- the 51 units
def raw_states(admin10_path):
    G = json.loads(Path(admin10_path).read_text(encoding='utf-8'))
    ll = {}
    for f in G['features']:
        pr = f['properties']
        if pr.get('adm0_a3') != 'USA': continue
        ll.setdefault(pr['iso_3166_2'][3:], []).append(shape(f['geometry']).buffer(0))
    assert sorted(ll) == sorted(u['usps'] for u in us_table.units()), sorted(ll)
    return {k: unary_union(v) for k, v in ll.items()}

def lake_geoms(lakes_path, pj, region):
    """Natural Earth 1:10m lakes of at least US_LAKE_KM2 inside region (world units), as one geometry."""
    G = json.loads(Path(lakes_path).read_text(encoding='utf-8'))
    out, names = [], []
    for f in G['features']:
        g = shape(f['geometry']).buffer(0)
        b = g.bounds
        if b[3] < 0: continue
        w = ll_to_world(g, pj)
        if w.area * pj.ku * pj.ku >= US_LAKE_KM2 and w.intersects(region):
            out.append(w); names.append(f['properties'].get('name') or '?')
    return unary_union(out), names

def state_geoms(ll, pj, lakes):
    KU = pj.ku
    codes = [u['usps'] for u in us_table.units()]
    raw, dropped = {}, 0
    for k in codes:
        g = ll_to_world(ll[k], pj).difference(lakes).buffer(0)
        ps = _polys(g)
        big = max(ps, key=lambda p: p.area)
        keep = [p for p in ps if p.area * KU * KU >= US_MIN_ISLET or p is big]
        dropped += len(ps) - len(keep)
        raw[k] = unary_union([Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area * KU * KU >= 1.0]) for p in keep])
    print(f'US: {dropped} islands under {US_MIN_ISLET:.0f} km² dropped; Alaska in {len(_polys(raw["AK"]))} polygons, '
          f'west to east {raw["AK"].bounds[2] - raw["AK"].bounds[0]:,.0f} units')
    # Node all edges, cut the plane into faces and give each face back to its unit, so that
    # neighbours share exactly the same vertices (coverage simplification needs that).
    units = {k: shapely.set_precision(raw[k], 1e-4) for k in codes}
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in units.values()])])))
    owner = {k: [] for k in codes}
    tree = shapely.STRtree([units[k] for k in codes])
    for f in faces:
        pt = f.point_on_surface()
        hit = [codes[i] for i in tree.query(pt, predicate='intersects')]
        if hit: owner[min(hit, key=lambda k: units[k].distance(pt))].append(f)
    units = {k: unary_union(v) for k, v in owner.items()}
    print(f'US: coverage valid before simplification: {bool(shapely.coverage_is_valid([units[k] for k in codes]))}')
    simp = dict(zip(codes, shapely.coverage_simplify([units[k] for k in codes], US_SIMPLIFY)))
    simp = {k: g.buffer(0) for k, g in simp.items()}
    # Round all the edges together onto the integer grid and give each face back to its unit.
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
    out = {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 1.0 or k == 'DC']) for k, g in out.items()}
    return out

# Why some drawn areas differ from the Census land areas by more than US_AREA_WARN. Natural Earth
# draws as land what the Census Bureau counts as inland or coastal water, except the lakes of at least
# US_LAKE_KM2 cut out here.
US_AREA_CAUSE = {
    'LA': 'coastal marshes and bayous, and Lake Pontchartrain and Lake Maurepas (not in Natural Earth’s lakes) drawn as land (Census water: 11,815 km² inland, 7,460 coastal)',
    'FL': 'thousands of small lakes and the coastal bays and lagoons (Indian River, Florida Bay fringes) drawn as land (13,019 km² inland water)',
    'ME': 'small lakes and the many bays and estuaries of its coast drawn as land (5,992 km² inland, 1,530 coastal water)',
    'MA': 'small lakes and coastal bays (Buzzards Bay, Cape Cod Bay fringes) drawn as land (1,258 km² inland, 3,048 coastal water)',
    'NH': 'lakes under 300 km² (Winnipesaukee, 200 km², and others) drawn as land (849 km² inland water)',
    'DC': 'the Potomac and Anacostia rivers drawn as land (19 km² water) on a unit only about 20 world units across',
    'MN': 'its thousands of lakes under 300 km² drawn as land (12,336 km² inland water)',
    'MI': 'inland lakes and bays under 300 km² drawn as land (5,182 km² inland water)',
    'SC': 'reservoirs (Marion, Moultrie) and coastal marshes drawn as land (2,755 km² inland water)',
    'DE': 'the Delaware River and bay fringes drawn as land, on a small state',
    'NY': 'lakes under 300 km² (Finger Lakes) and the shores of Long Island Sound drawn as land (5,151 km² inland water)',
    'WI': 'lakes under 300 km² and Green Bay’s inner shores drawn as land (5,172 km² inland water)',
    'UT': 'Natural Earth’s Great Salt Lake (4,110 km²) is smaller than the water the Census Bureau counts there, and smaller reservoirs are drawn as land (7,064 km² inland water)',
    'IL': 'rivers and reservoirs drawn as land (2,124 km² inland water)',
    'VT': 'small lakes and the islands and bays of Lake Champlain drawn as land (1,035 km² inland water)',
}

def build_units(geoms, pj):
    KU = pj.ku
    units = us_table.check()
    regions = us_table.regions()
    ratios = []
    for u in units:
        g = geoms[u['usps']]
        drawn = g.area * KU * KU
        u['areaMap'] = round(drawn)
        ratios.append((drawn / u['land'], u['usps'], drawn))
        u['d'] = encode([r for poly in to_polys(g) for r in poly])
        rings = parse_rings(u['d'])
        u['box'] = bbox(max(rings, key=ring_area))
        poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
        pt = polylabel(poly, tolerance=2.0)
        u['lab'] = [round(pt.x), round(pt.y)]
        u['sz'] = round(2 * poly.boundary.distance(pt), 1)
        cpt = Point(pj(u['capLon'], u['capLat']))
        u['capXY'] = [round(cpt.x), round(cpt.y)]
        dist = g.distance(cpt)
        assert dist * KU < 8, (u['usps'], 'capital outside its unit', round(dist * KU, 1), 'km')
        if not g.buffer(-0.5).contains(cpt):
            q = nearest_points(g.buffer(-1.0), cpt)[0]
            u['capXY'] = [round(q.x), round(q.y)]
            print(f"  {u['usps']}: capital {u['cap']} lies {dist * KU:.1f} km outside the drawn shape; its dot is moved inside")
        for k in ('capLat', 'capLon', 'popYear'): u.pop(k)
    ratios.sort()
    print('US: drawn area / Census land area, the 5 lowest: ' + ', '.join(f'{c} {r:.3f}' for r, c, _ in ratios[:5]))
    print('US: drawn area / Census land area, the 5 highest: ' + ', '.join(f'{c} {r:.3f}' for r, c, _ in ratios[-5:][::-1]))
    for r, c, d in ratios:
        if abs(r - 1) > US_AREA_WARN: print(f'  {c}: drawn {d:,.0f} km² vs land {us_table.AREA[c][1]:,} km² ({r - 1:+.1%}): {US_AREA_CAUSE.get(c, "no cause recorded")}')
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
    shared = set.union(*[segs[a] & segs[b] for a in codes for b in codes if a < b])
    outline_geom = unary_union(list(geoms.values())).buffer(0)
    loose = sum(1 for c in codes for (a, b) in segs[c] - shared if LineString([a, b]).distance(outline_geom.boundary) > 0.6)
    print(f'US: {sum(len(segs[c]) for c in codes):,} edges, {len(shared):,} shared by two units, {loose} inner edges without a twin')
    print(f'US: no land neighbour: {", ".join(by[c]["en"] for c in codes if not nb[c]) or "none"}')
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    conus = [p for u in units if u['usps'] not in ('AK', 'HI') for r in parse_rings(u['d']) for p in r]
    key_order = ['c', 'usps', 'en', 'vi', 'alt', 'type', 'cap', 'capEn', 'largest', 'r', 'stt', 'pop', 'area', 'land', 'admitted', 'order',
                 'note', 'd', 'box', 'lab', 'sz', 'capXY', 'nb', 'col', 'jade', 'areaMap']
    units = [{k: (u[k] if u[k] is not None or k != 'note' else '') for k in key_order} for u in units]
    return {'regions': regions, 'units': units, 'area': us_table.AREA_TOTAL,
            'outline': encode([r for poly in to_polys(outline_geom.simplify(1.0)) for r in poly]), 'outline2': '',
            'bbox': bbox(allb), 'conus_bbox': bbox(conus)}, nb

# ---------------------------------------------------------------- the grey neighbours
COUNTRY_NAMES = {
    'Canada': 'Canada', 'Mexico': 'Mexico', 'Cuba': 'Cuba', 'Bahamas': 'Bahamas', 'Guatemala': 'Guatemala', 'Belize': 'Belize',
    'Honduras': 'Honduras', 'El Salvador': 'El Salvador', 'Nicaragua': 'Nicaragua', 'Costa Rica': 'Costa Rica', 'Panama': 'Panama',
    'Jamaica': 'Jamaica', 'Haiti': 'Haiti', 'Dominican Rep.': 'Dominican Republic', 'Puerto Rico': 'Puerto Rico',
    'U.S. Virgin Is.': 'U.S. Virgin Islands', 'British Virgin Is.': 'British Virgin Islands', 'Cayman Is.': 'Cayman Islands',
    'Turks and Caicos Is.': 'Turks and Caicos Islands', 'Bermuda': 'Bermuda', 'Greenland': 'Greenland', 'Russia': 'Russia',
    'St. Pierre and Miquelon': 'Saint Pierre and Miquelon', 'Iceland': 'Iceland', 'Colombia': 'Colombia', 'Venezuela': 'Venezuela',
    'Ecuador': 'Ecuador', 'Japan': 'Japan', 'Anguilla': 'Anguilla', 'Antigua and Barb.': 'Antigua and Barbuda',
    'St. Kitts and Nevis': 'Saint Kitts and Nevis', 'Montserrat': 'Montserrat', 'Dominica': 'Dominica', 'Saint Lucia': 'Saint Lucia',
    'St. Vin. and Gren.': 'Saint Vincent and the Grenadines', 'Barbados': 'Barbados', 'Grenada': 'Grenada',
    'Trinidad and Tobago': 'Trinidad and Tobago', 'Aruba': 'Aruba', 'Curaçao': 'Curaçao', 'Sint Maarten': 'Sint Maarten',
    'St-Martin': 'Saint Martin', 'St-Barthélemy': 'Saint Barthélemy', 'France': 'France', 'Netherlands': 'Netherlands',
    'United Kingdom': 'United Kingdom', 'Kiribati': 'Kiribati', 'Marshall Is.': 'Marshall Islands', 'N. Mariana Is.': 'Northern Mariana Islands',
    'Guam': 'Guam', 'Micronesia': 'Micronesia', 'Peru': 'Peru', 'Brazil': 'Brazil', 'Guyana': 'Guyana', 'Suriname': 'Suriname',
    'Faeroe Is.': 'Faroe Islands', 'Norway': 'Norway', 'Ireland': 'Ireland',
    'U.S. Minor Outlying Is.': 'U.S. Minor Outlying Islands', 'USNB Guantanamo Bay': 'Cuba',   # the leased base is drawn with Cuba
}
# National capitals of the countries the frame may reach (name, lat, lon); kept only inside the circle.
FRAME_CITIES = [
    ('Ottawa', 45.4215, -75.6972), ('Mexico City', 19.4326, -99.1332), ('Havana', 23.1136, -82.3666), ('Nassau', 25.0443, -77.3504),
    ('Belmopan', 17.2510, -88.7590), ('Guatemala City', 14.6349, -90.5069), ('San Salvador', 13.6929, -89.2182),
    ('Tegucigalpa', 14.0723, -87.1921), ('Managua', 12.1150, -86.2362), ('San José', 9.9281, -84.0907), ('Panama City', 8.9824, -79.5199),
    ('Kingston', 17.9714, -76.7920), ('Port-au-Prince', 18.5944, -72.3074), ('Santo Domingo', 18.4861, -69.9312),
    ('San Juan', 18.4655, -66.1057), ('Nuuk', 64.1814, -51.6941), ('Reykjavík', 64.1466, -21.9426), ('Hamilton', 32.2949, -64.7814),
    ('Bogotá', 4.7110, -74.0721), ('Caracas', 10.4806, -66.9036), ('Quito', -0.1807, -78.4678), ('Tokyo', 35.6762, 139.6503),
    ('Moscow', 55.7558, 37.6173),
]

def build_countries(world_dir, pj, us_drawn, circle, cr, lakes):
    KU = pj.ku
    T, arcs = topo_lonlat(Path(world_dir) / 'countries-10m.json')
    cs = topo_countries(T, arcs)
    vis = Point(circle).buffer(cr + (bd.MIST_KM + 60) / KU, 128)
    # The circle's reach in lon/lat, to skip countries that cannot reach it.
    inv = [(lo, la) for lo in range(-180, 180, 1) for la in range(-89, 90, 1) if vis.contains(Point(pj(lo, la)))]
    la_min = min(la for _, la in inv) - 1
    print(f'frame circle reaches {la_min + 1}°N at its southernmost')
    geoms = []
    for c in cs:
        if c['id'] == '840': continue
        if max(y for P_ in c['polys'] for i in P_[0] for _, y in (arcs[i] if i >= 0 else arcs[~i])) < la_min: continue
        w = frame_geom(arcs, c['polys'], pj)
        if w.intersects(vis): geoms.append(dict(c, geom=w))
    unnamed = sorted(c['name'] for c in geoms if c['name'] not in COUNTRY_NAMES)
    if unnamed: print('frame: not drawn (no name in COUNTRY_NAMES):', ', '.join(unnamed))
    # Countries shown under one name (Cuba and the Guantánamo base) become one shape.
    merged = {}
    for c in geoms:
        if c['name'] not in COUNTRY_NAMES: continue
        n = COUNTRY_NAMES[c['name']]
        if n in merged: merged[n]['geom'] = unary_union([merged[n]['geom'], c['geom']]).buffer(0)
        else: merged[n] = dict(c, name=n, geom=c['geom'])
    shown = list(merged.values())
    clipped = {c['name']: c['geom'].intersection(vis).difference(lakes).buffer(0) for c in shown}
    us_ne = frame_geom(arcs, next(c for c in cs if c['id'] == '840')['polys'], pj).difference(lakes)
    land = unary_union([us_ne] + list(clipped.values()))
    greys = unary_union(list(clipped.values()))
    gap = us_drawn.buffer(US_NEAR).intersection(greys.buffer(US_NEAR)).intersection(land).difference(us_drawn).difference(greys)
    gap = unary_union([q for q in _polys(gap) if q.distance(us_drawn) < 0.5 and q.distance(greys) < 0.5])
    print(f'US–grey neighbours: {greys.intersection(us_drawn).area * KU * KU:,.0f} km² claimed by both (given to the US), '
          f'{gap.area * KU * KU:,.0f} km² claimed by neither (given to the neighbour)')
    near = {n for n, g in clipped.items() if g.distance(us_drawn) < US_NEAR}
    if not gap.is_empty:
        for n, v in _split_to_nearest(gap, {n: clipped[n] for n in near}).items(): clipped[n] = unary_union([clipped[n], v]).buffer(0)
    # Each neighbour is grown under the US by more than the simplification can move its edge, then
    # simplified and cut along the drawn US, so that it meets the states exactly.
    for n in near:
        g = clipped[n]
        clipped[n] = unary_union([g.difference(us_drawn), us_drawn.intersection(g.buffer(GREY_TOL + 3))]).buffer(0)
    out = []
    for c in shown:
        n = c['name']
        g = clipped[n]
        tol, min_area = (GREY_TOL, 6) if n in near else (GREY_TOL, 60)
        g = g.simplify(tol, preserve_topology=True)
        if n in near: g = g.buffer(0).difference(us_drawn)
        if n in near:      # islets off the US coast stay; elsewhere only islands over 60 units² (23 km²)
            g = unary_union([q for q in _polys(g) if q.area >= 60 or (q.area >= min_area and q.distance(us_drawn) < 30)])
        polys = to_polys(g, min_area=min_area)
        if not polys: continue
        out.append({'n': n, 'd': encode([r for poly in polys for r in poly]), 'geom': g})
    print(f'frame: grey countries: {", ".join(c["n"] for c in out)}')
    # Checks: overlap with the drawn US, and gaps along its land borders.
    drawn_grey = unary_union([unary_union([Polygon(r).buffer(0) for r in parse_rings(c['d']) if len(r) >= 3]) for c in out])
    ovg = drawn_grey.intersection(us_drawn)
    wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(ovg)] or [0])
    print(f'US–grey: overlap {ovg.area * KU * KU:,.2f} km², widest sliver {2 * wide * KU:.2f} km (whole-unit rounding)')
    assert 2 * wide < 1.0
    hole = us_drawn.buffer(3).intersection(drawn_grey.buffer(3)).difference(us_drawn).difference(drawn_grey).intersection(land)
    wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(hole)] or [0])
    print(f'US: gaps along its land borders: {hole.area * KU * KU:,.2f} km² in all, the widest {2 * wide * KU:.2f} km across')
    # International land borders between the grey countries.
    users = {}
    for ci, c in enumerate(cs):
        for a in set(c['arcs']): users.setdefault(a, set()).add(ci)
    us_i = next(i for i, c in enumerate(cs) if c['id'] == '840')
    shown_i = {i for i, c in enumerate(cs) if COUNTRY_NAMES.get(c['name']) in clipped}
    border_lines = []
    for a, us in users.items():
        if len(us) >= 2 and us_i not in us and us & shown_i:
            pts = arcs[a]
            pieces, cur = [], []
            for lon, lat in pts:
                if cur and (cur[-1][0] < pj.cut) != (lon < pj.cut): pieces.append(cur); cur = []
                cur.append((lon, lat))
            pieces.append(cur)
            for p in pieces:
                if len(p) < 2: continue
                ln = LineString([pj(*q) for q in p]).intersection(vis)
                border_lines.extend(to_lines(ln.simplify(2.0)))
    for c in out: del c['geom']
    return out, encode(border_lines), vis

# ---------------------------------------------------------------- the globe
GLOBE_Q = 100                       # integer units per degree
GLOBE_TOL = 0.12                   # degrees, Douglas–Peucker tolerance per arc
GLOBE_STEP = 2.0                    # degrees: longest step in a ring
GLOBE_MIN_RING = 0.02              # deg²: smaller rings go, except each country's largest
GLOBE_IDS = {'704': 'vn', '156': 'cn', '344': 'cn', '446': 'cn', '158': 'cn', '392': 'jp', '408': 'kp', '410': 'kr', '643': 'ru', '840': 'us', '826': 'gb'}
CRIMEA_BOX = (32.3, 44.2, 36.8, 46.3)   # lon0, lat0, lon1, lat1: Russia's polygons here go to Ukraine

def dp(pts, tol):
    """Douglas–Peucker on a list of (x, y), keeping both ends."""
    if len(pts) < 3: return pts
    keep = [False] * len(pts); keep[0] = keep[-1] = True
    stack = [(0, len(pts) - 1)]
    a = np.asarray(pts, float)
    while stack:
        i, j = stack.pop()
        if j <= i + 1: continue
        p, q = a[i], a[j]
        seg = a[i + 1:j]
        d = q - p
        L = math.hypot(*d)
        if L == 0: dist = np.hypot(*(seg - p).T)
        else: dist = np.abs(d[0] * (seg[:, 1] - p[1]) - d[1] * (seg[:, 0] - p[0])) / L
        k = int(dist.argmax())
        if dist[k] > tol:
            m = i + 1 + k; keep[m] = True
            stack += [(i, m), (m, j)]
    return [pt for pt, k in zip(pts, keep) if k]

def globe_encode(ring):
    out = [ring[0][0], ring[0][1]]
    for (ax, ay), (bx, by) in zip(ring, ring[1:]): out += [bx - ax, by - ay]
    return out

def globe_decode(flat):
    x, y = flat[0], flat[1]; pts = [(x, y)]
    for i in range(2, len(flat), 2):
        x += flat[i]; y += flat[i + 1]; pts.append((x, y))
    return pts

def ring_area_ll(r):
    return abs(sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))) / 2 / GLOBE_Q / GLOBE_Q

def build_globe(world_dir):
    T, arcs = topo_lonlat(Path(world_dir) / 'countries-50m.json')
    q = GLOBE_Q
    def densify(pts):
        # A long straight step in lon/lat (the 49th parallel, Antarctica's edge) is a curve on the globe:
        # split it so that no step is longer than GLOBE_STEP degrees.
        out = [pts[0]]
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            k = max(1, math.ceil(max(abs(bx - ax), abs(by - ay)) / GLOBE_STEP)) if abs(bx - ax) <= 180 else 1
            out += [(ax + (bx - ax) * i / k, ay + (by - ay) * i / k) for i in range(1, k + 1)]
        return out
    sarcs = [[(round(x * q), round(y * q)) for x, y in densify(dp(a, GLOBE_TOL))] for a in arcs]
    qarcs = [[(round(x * q), round(y * q)) for x, y in a] for a in arcs]     # unsimplified, for rings that would collapse
    countries = []
    crimea = []
    for c in topo_countries(T, arcs):
        polys = []
        for P_ in c['polys']:
            rings = []
            for r in P_:
                for src in (sarcs, qarcs):
                    ring = []
                    for x, y in topo_ring(src, r):
                        if ring:
                            px = ring[-1][0]
                            while x - px > 180 * q: x -= 360 * q
                            while x - px < -180 * q: x += 360 * q
                        if not ring or (x, y) != ring[-1]: ring.append((x, y))
                    while len(ring) > 1 and (ring[-1][0] - ring[0][0]) % (360 * q) == 0 and ring[-1][1] == ring[0][1]: ring.pop()
                    if len(ring) >= 3: break
                if len(ring) >= 3: rings.append(ring)
            if rings: polys.append(rings)
        if c['name'] == 'Russia':
            lo0, la0, lo1, la1 = CRIMEA_BOX
            def in_crimea(P_):
                xs = [x / q for x, _ in P_[0]]; ys = [y / q for _, y in P_[0]]
                return lo0 < sum(xs) / len(xs) < lo1 and la0 < sum(ys) / len(ys) < la1
            crimea = [P_ for P_ in polys if in_crimea(P_)]
            polys = [P_ for P_ in polys if not in_crimea(P_)]
            print(f'globe: {len(crimea)} polygon(s) of Crimea moved from Russia to Ukraine')
        countries.append({'n': c['name'], 'id': GLOBE_IDS.get(c['id']), 'polys': polys, 'nid': c['id']})
    for c in countries:
        if c['n'] == 'Ukraine': c['polys'] += crimea
    out, dropped = [], 0
    for c in countries:
        rings = [r for P_ in c['polys'] for r in P_]
        if not rings: continue
        big = max(rings, key=ring_area_ll)
        keep = [r for r in rings if r is big or ring_area_ll(r) >= GLOBE_MIN_RING]
        dropped += len(rings) - len(keep)
        out.append({'n': GLOBE_NAMES.get(c['n'], c['n']), 'id': c['id'], 'p': [globe_encode(r) for r in keep]})
    cities = []
    for n, country, lat, lon, cap in GLOBE_CITIES:
        cities.append({'n': n, 'lon': round(lon, 3), 'lat': round(lat, 3), 'id': country, 'cap': cap})
    return {'q': q, 'countries': out, 'cities': cities}, dropped

# Natural Earth's short names -> the names shown on the globe.
GLOBE_NAMES = {
    'United States of America': 'United States', 'Dem. Rep. Congo': 'Democratic Republic of the Congo', 'Central African Rep.': 'Central African Republic',
    'S. Sudan': 'South Sudan', 'Eq. Guinea': 'Equatorial Guinea', 'Bosnia and Herz.': 'Bosnia and Herzegovina', 'Macedonia': 'North Macedonia',
    'Dominican Rep.': 'Dominican Republic', 'Solomon Is.': 'Solomon Islands', 'Marshall Is.': 'Marshall Islands', 'N. Mariana Is.': 'Northern Mariana Islands',
    'U.S. Virgin Is.': 'U.S. Virgin Islands', 'British Virgin Is.': 'British Virgin Islands', 'Cayman Is.': 'Cayman Islands', 'Falkland Is.': 'Falkland Islands',
    'Turks and Caicos Is.': 'Turks and Caicos Islands', 'Faeroe Is.': 'Faroe Islands', 'Fr. Polynesia': 'French Polynesia', 'Cook Is.': 'Cook Islands',
    'Pitcairn Is.': 'Pitcairn Islands', 'Wallis and Futuna Is.': 'Wallis and Futuna', 'St. Vin. and Gren.': 'Saint Vincent and the Grenadines',
    'St. Kitts and Nevis': 'Saint Kitts and Nevis', 'Antigua and Barb.': 'Antigua and Barbuda', 'St. Pierre and Miquelon': 'Saint Pierre and Miquelon',
    'S. Geo. and the Is.': 'South Georgia and the South Sandwich Islands', 'Fr. S. Antarctic Lands': 'French Southern and Antarctic Lands',
    'Br. Indian Ocean Ter.': 'British Indian Ocean Territory', 'Heard I. and McDonald Is.': 'Heard Island and McDonald Islands',
    'Indian Ocean Ter.': 'Australian Indian Ocean Territories', 'Ashmore and Cartier Is.': 'Ashmore and Cartier Islands', 'W. Sahara': 'Western Sahara',
    'N. Cyprus': 'Northern Cyprus', 'eSwatini': 'Eswatini', 'St-Martin': 'Saint Martin', 'St-Barthélemy': 'Saint Barthélemy', 'Åland': 'Åland Islands',
}

# National capitals (name, country id for the learnable countries or None, lat, lon, cap) and a few big
# cities of the learnable countries. Positions from general reference knowledge, to about 0.05°.
# Disputed capitals (Jerusalem, Ramallah) are left out, as in the flat map.
_CAPS = """Kabul 34.53 69.17;Tirana 41.33 19.82;Algiers 36.75 3.06;Andorra la Vella 42.51 1.52;Luanda -8.84 13.23;Saint John's 17.12 -61.85;
Buenos Aires -34.60 -58.38;Yerevan 40.18 44.51;Canberra -35.28 149.13;Vienna 48.21 16.37;Baku 40.41 49.87;Nassau 25.04 -77.35;Manama 26.23 50.59;
Dhaka 23.81 90.41;Bridgetown 13.10 -59.62;Minsk 53.90 27.56;Brussels 50.85 4.35;Belmopan 17.25 -88.76;Porto-Novo 6.50 2.60;Thimphu 27.47 89.64;
Sucre -19.05 -65.26;Sarajevo 43.86 18.41;Gaborone -24.63 25.92;Brasília -15.79 -47.88;Bandar Seri Begawan 4.90 114.94;Sofia 42.70 23.32;
Ouagadougou 12.37 -1.52;Gitega -3.43 29.93;Praia 14.93 -23.51;Phnom Penh 11.56 104.93;Yaoundé 3.85 11.50;Ottawa 45.42 -75.70;Bangui 4.39 18.56;
N'Djamena 12.13 15.06;Santiago -33.45 -70.67;Bogotá 4.71 -74.07;Moroni -11.70 43.26;Brazzaville -4.26 15.24;Kinshasa -4.44 15.27;
San José 9.93 -84.09;Yamoussoukro 6.83 -5.29;Zagreb 45.81 15.98;Havana 23.11 -82.37;Nicosia 35.19 33.38;Prague 50.08 14.44;Copenhagen 55.68 12.57;
Djibouti 11.59 43.15;Roseau 15.30 -61.39;Santo Domingo 18.49 -69.93;Dili -8.56 125.57;Quito -0.18 -78.47;Cairo 30.04 31.24;San Salvador 13.69 -89.22;
Malabo 3.75 8.78;Asmara 15.32 38.93;Tallinn 59.44 24.75;Mbabane -26.31 31.14;Addis Ababa 9.03 38.74;Suva -18.14 178.44;Helsinki 60.17 24.94;
Paris 48.86 2.35;Libreville 0.42 9.47;Banjul 13.45 -16.58;Tbilisi 41.72 44.79;Berlin 52.52 13.40;Accra 5.60 -0.19;Athens 37.98 23.73;
Saint George's 12.06 -61.75;Guatemala City 14.63 -90.51;Conakry 9.64 -13.58;Bissau 11.86 -15.60;Georgetown 6.80 -58.16;Port-au-Prince 18.59 -72.31;
Tegucigalpa 14.07 -87.19;Budapest 47.50 19.04;Reykjavík 64.15 -21.94;New Delhi 28.61 77.21;Jakarta -6.21 106.85;Tehran 35.69 51.39;
Baghdad 33.31 44.36;Dublin 53.35 -6.26;Rome 41.90 12.50;Kingston 17.97 -76.79;Amman 31.95 35.93;Astana 51.17 71.45;Nairobi -1.29 36.82;
Tarawa 1.45 172.98;Pristina 42.66 21.17;Kuwait City 29.38 47.99;Bishkek 42.87 74.59;Vientiane 17.98 102.63;Riga 56.95 24.11;Beirut 33.89 35.50;
Maseru -29.31 27.48;Monrovia 6.31 -10.80;Tripoli 32.89 13.19;Vaduz 47.14 9.52;Vilnius 54.69 25.28;Luxembourg 49.61 6.13;Antananarivo -18.88 47.51;
Lilongwe -13.96 33.79;Kuala Lumpur 3.14 101.69;Malé 4.18 73.51;Bamako 12.64 -8.00;Valletta 35.90 14.51;Majuro 7.09 171.38;Nouakchott 18.08 -15.98;
Port Louis -20.16 57.50;Mexico City 19.43 -99.13;Palikir 6.92 158.16;Chișinău 47.01 28.86;Monaco 43.74 7.42;Ulaanbaatar 47.89 106.91;
Podgorica 42.44 19.26;Rabat 34.02 -6.83;Maputo -25.97 32.57;Naypyidaw 19.76 96.08;Windhoek -22.56 17.08;Yaren -0.55 166.92;Kathmandu 27.72 85.32;
Amsterdam 52.37 4.90;Wellington -41.29 174.78;Managua 12.11 -86.24;Niamey 13.51 2.13;Abuja 9.08 7.40;Skopje 42.00 21.43;Oslo 59.91 10.75;
Muscat 23.59 58.41;Islamabad 33.68 73.05;Ngerulmud 7.50 134.62;Panama City 8.98 -79.52;Port Moresby -9.44 147.18;Asunción -25.26 -57.58;
Lima -12.05 -77.04;Manila 14.60 120.98;Warsaw 52.23 21.01;Lisbon 38.72 -9.14;Doha 25.29 51.53;Bucharest 44.43 26.10;Kigali -1.94 30.06;
Basseterre 17.30 -62.73;Castries 14.01 -60.99;Kingstown 13.16 -61.22;Apia -13.83 -171.76;San Marino 43.94 12.45;São Tomé 0.34 6.73;
Riyadh 24.71 46.68;Dakar 14.72 -17.47;Belgrade 44.79 20.45;Victoria -4.62 55.45;Freetown 8.47 -13.23;Singapore 1.29 103.85;Bratislava 48.15 17.11;
Ljubljana 46.06 14.51;Honiara -9.43 159.95;Mogadishu 2.05 45.32;Pretoria -25.75 28.19;Juba 4.85 31.58;Madrid 40.42 -3.70;Colombo 6.93 79.86;
Khartoum 15.50 32.56;Paramaribo 5.85 -55.20;Stockholm 59.33 18.07;Bern 46.95 7.45;Damascus 33.51 36.29;Dushanbe 38.56 68.79;Dodoma -6.16 35.75;
Bangkok 13.76 100.50;Lomé 6.13 1.22;Nukuʻalofa -21.14 -175.20;Port of Spain 10.65 -61.51;Tunis 36.81 10.18;Ankara 39.93 32.86;Ashgabat 37.96 58.33;
Funafuti -8.52 179.20;Kampala 0.35 32.58;Kyiv 50.45 30.52;Abu Dhabi 24.45 54.38;London 51.51 -0.13;Montevideo -34.90 -56.16;Tashkent 41.30 69.24;
Port Vila -17.73 168.32;Vatican City 41.90 12.45;Caracas 10.48 -66.90;Sanaa 15.37 44.19;Lusaka -15.39 28.32;Harare -17.83 31.05;La Paz -16.50 -68.15;
Nuuk 64.18 -51.69;San Juan 18.47 -66.11"""
GLOBE_CITIES = [('Hà Nội', 'vn', 21.0285, 105.8542, True), ('Washington, D.C.', 'us', 38.8951, -77.0364, True),
                ('Beijing', 'cn', 39.9042, 116.4074, True), ('Tokyo', 'jp', 35.6762, 139.6503, True), ('Pyongyang', 'kp', 39.0392, 125.7625, True),
                ('Seoul', 'kr', 37.5665, 126.9780, True), ('Moscow', 'ru', 55.7558, 37.6173, True)]
GLOBE_CITIES += [(n.strip(), None, float(la), float(lo), n.strip() not in ('Nuuk', 'San Juan'))
                 for n, la, lo in (re.match(r'(.+?) (-?[\d.]+) (-?[\d.]+)$', s.strip()).groups() for s in _CAPS.replace('\n', '').split(';'))]
GLOBE_CITIES += [('Ho Chi Minh City', 'vn', 10.7769, 106.7009, False), ('Shanghai', 'cn', 31.2304, 121.4737, False),
                 ('Taipei', 'cn', 25.0330, 121.5654, False), ('New York', 'us', 40.7128, -74.0060, False),
                 ('Los Angeles', 'us', 34.0522, -118.2437, False), ('Anchorage', 'us', 61.2181, -149.9003, False),
                 ('Honolulu', 'us', 21.3069, -157.8583, False), ('Saint Petersburg', 'ru', 59.9311, 30.3609, False),
                 ('Busan', 'kr', 35.1796, 129.0756, False), ('Vladivostok', 'ru', 43.1155, 131.8855, False)]
GLOBE_CITIES = [(n, 'gb' if n == 'London' else c, la, lo, cap) for n, c, la, lo, cap in GLOBE_CITIES]   # the United Kingdom (build_uk.py)

# ---------------------------------------------------------------- splicing into index.html
DATA_RE = re.compile(r'(<script id="vn-data" type="application/json">)(.*?)(</script>)', re.S)
def dumps(v): return json.dumps(v, ensure_ascii=False, separators=(',', ':'))

def splice(html, us, globe):
    m = DATA_RE.search(html)
    old_text = m.group(2)
    D = json.loads(old_text)
    if dumps(D) != old_text: sys.exit('the vn-data JSON does not re-serialise byte for byte; refusing to splice')
    rest = {k: v for k, v in D.items() if k not in ('us', 'globe')}
    base = dumps(rest)
    if 'us' not in D and 'globe' not in D: assert base == old_text
    new_text = base[:-1] + ',"us":' + dumps(us) + ',"globe":' + dumps(globe) + '}'
    # Every other key byte-identical:
    N = json.loads(new_text)
    assert list(N)[:len(rest)] == list(rest) and all(dumps(N[k]) == dumps(D[k]) for k in rest)
    assert new_text.startswith(base[:-1])
    return html[:m.start(2)] + new_text + html[m.end(2):], len(old_text), len(new_text)

# ---------------------------------------------------------------- main
def main(admin10_path, world_dir, index_path):
    html = Path(index_path).read_text(encoding='utf-8')
    D = json.loads(DATA_RE.search(html).group(2))
    mp = D['meta']['proj']
    R, KU = mp['R'], mp['ku']
    asia_ext = D['meta']['extent']
    ll = raw_states(admin10_path)
    lakes_path = os.environ.get('MAP_LAKES') or str(Path(admin10_path).with_name('ne_10m_lakes.geojson'))
    s = min(g.bounds[1] for g in ll.values()); n = max(g.bounds[3] for g in ll.values())
    w, l1, l2 = best_parallels(s, n)
    print(f'parallels: minimax over {s:.2f}°N–{n:.2f}°N gives {l1}°N and {l2}°N, worst {w:.2f}° (US_PROJ uses {US_LAT1}, {US_LAT2})')
    assert (l1, l2) == (US_LAT1, US_LAT2)
    pj0 = Albers(US_LON0, US_LAT0, US_LAT1, US_LAT2, R, KU)
    lats = [s + (n - s) * i / 400 for i in range(401)]
    om = [pj0.omega(x) for x in lats]
    w_max = max(o[0] for o in om)
    print(f'projection: worst angular distortion over the 51 units {w_max:.2f}° (at {lats[max(range(401), key=lambda i: om[i][0])]:.1f}°N); '
          f'scale along parallels {min(o[1] for o in om):.3f}–{max(o[1] for o in om):.3f}')
    # Placement: the frame's circle from the rough states, then whole-unit (dx, dy) east of Asia.
    rough = unary_union([ll_to_world(g, pj0) for g in ll.values()])
    c0 = shapely.minimum_bounding_circle(rough).centroid
    cr = shapely.minimum_bounding_radius(rough) + bd.ROOM_KM / KU
    rv = cr + (bd.MIST_KM + 60) / KU
    ax0, ay0, aw, ah = asia_ext
    acx, acy = D['meta']['circle'][:2]
    want_cx = ax0 + aw + GAP_MIN + 1000 + rv            # 1000 units more than the minimum gap
    dx = int(math.ceil((want_cx - c0.x) / 100) * 100)
    dy = int(round((acy - c0.y) / 100) * 100)
    pj = Albers(US_LON0, US_LAT0, US_LAT1, US_LAT2, R, KU, dx, dy)
    reach = Point(pj(-100, 45)).buffer(20000)
    lakes, lake_names = lake_geoms(lakes_path, pj, reach)
    print(f'lakes: {len(lake_names)} of at least {US_LAKE_KM2:.0f} km² cut out ({lakes.area * KU * KU:,.0f} km²)')
    geoms = state_geoms(ll, pj, lakes)
    us_drawn = unary_union(list(geoms.values()))
    circle = shapely.minimum_bounding_circle(us_drawn).centroid
    cr = shapely.minimum_bounding_radius(us_drawn) + bd.ROOM_KM / KU
    print(f'frame: dx={dx}, dy={dy}; circle centre ({circle.x:.0f}, {circle.y:.0f}), radius {cr * KU:,.0f} km')
    data, nb = build_units(geoms, pj)
    countries, borders, vis = build_countries(world_dir, pj, us_drawn, (circle.x, circle.y), cr, lakes)
    ex0, ey0, ex1, ey1 = vis.bounds
    extent = [math.floor(ex0), math.floor(ey0), math.ceil(ex1 - ex0), math.ceil(ey1 - ey0)]
    gap_x = extent[0] - (ax0 + aw)
    overlap = not (extent[0] > ax0 + aw or ax0 > extent[0] + extent[2] or extent[1] > ay0 + ah or ay0 > extent[1] + extent[3])
    print(f'frame: extent {extent}; Asia extent {asia_ext}; overlap {overlap}; gap {gap_x:,} units ({gap_x * KU:,.0f} km)')
    assert not overlap and gap_x >= GAP_MIN
    P = lambda lon, lat: [round(v) for v in pj(lon, lat)]
    in_vis = lambda lon, lat: vis.contains(Point(pj(lon, lat)))
    labels = [('CANADA', -105.0, 58.0, True), ('MEXICO', -102.5, 24.0, True), ('CUBA', -79.5, 21.9), ('BAHAMAS', -76.6, 24.6),
              ('GUATEMALA', -90.3, 15.6), ('BELIZE', -88.7, 17.2), ('HONDURAS', -86.6, 14.8), ('EL SALVADOR', -88.9, 13.75),
              ('NICARAGUA', -85.0, 12.9), ('COSTA RICA', -84.1, 10.0), ('PANAMA', -80.3, 8.5), ('JAMAICA', -77.3, 18.1),
              ('HAITI', -72.7, 19.1), ('DOMINICAN REP.', -70.5, 18.9), ('PUERTO RICO', -66.5, 18.25), ('GREENLAND', -41.0, 74.0, True),
              ('RUSSIA', 165.0, 66.0, True), ('ICELAND', -18.6, 64.9), ('COLOMBIA', -73.0, 4.5), ('VENEZUELA', -66.0, 7.5),
              ('JAPAN', 140.0, 37.5), ('UNITED STATES', -98.5, 39.5, True)]
    deco = {
        'countries': [dict({'t': t, 'at': P(lo, la)}, **({'big': True} if rest and rest[0] else {})) for t, lo, la, *rest in labels if in_vis(lo, la)],
        'islands': [{'t': t, 'at': P(lo, la)} for t, lo, la in (('Aleutian Islands', -176.0, 51.0), ('Hawaiian Islands', -157.5, 20.0),
                    ('Baffin Island', -71.0, 68.5), ('Victoria Island', -110.0, 71.0), ('Newfoundland', -56.0, 48.8),
                    ('Vancouver Island', -125.8, 49.7), ('Kodiak Island', -153.5, 57.5), ('Long Island', -72.9, 40.85)) if in_vis(lo, la)],
        'water': [dict({'t': t, 'at': P(lo, la)}, **({'big': True} if big else {})) for t, lo, la, big in (
            ('Pacific Ocean', -140.0, 35.0, True), ('Atlantic Ocean', -55.0, 32.0, True), ('Arctic Ocean', -150.0, 78.0, True),
            ('Gulf of Mexico', -90.0, 25.3, False), ('Caribbean Sea', -75.0, 15.0, False), ('Bering Sea', -178.0, 58.0, False),
            ('Gulf of Alaska', -145.0, 57.5, False), ('Hudson Bay', -86.0, 59.5, False), ('Beaufort Sea', -140.0, 72.0, False),
            ('Chukchi Sea', -168.0, 69.5, False), ('Labrador Sea', -56.0, 58.5, False), ('Gulf of California', -110.6, 27.0, False),
            ('Lake Superior', -87.5, 47.6, False), ('Lake Michigan', -87.0, 43.9, False), ('Lake Huron', -82.3, 44.9, False),
            ('Lake Erie', -81.2, 42.2, False), ('Lake Ontario', -77.8, 43.6, False), ('Great Salt Lake', -112.5, 41.15, False),
            ('Gulf of St. Lawrence', -62.0, 48.3, False), ('Sea of Okhotsk', 150.0, 55.0, False), ('Baffin Bay', -65.0, 73.5, False)) if in_vis(lo, la)],
        'capitals': [{'t': t, 'at': P(lon, lat)} for t, lat, lon in FRAME_CITIES if in_vis(lon, lat)],
    }
    inv_lat = [la for lo in range(-180, 180, 2) for la in range(-90, 91, 2) if in_vis(lo, la)]
    deco['grid'] = {'lon': list(range(-180, 180, 2)), 'lat': list(range(min(inv_lat) - 2, 90, 2)), 'tropic': 23.4367, 'arctic': 66.5634}
    data.update({
        'frame': {'proj': pj.meta(), 'circle': [round(circle.x), round(circle.y), round(cr)], 'mist_km': bd.MIST_KM, 'extent': extent},
        'countries': countries, 'borders': borders, 'deco': deco,
    })
    globe, gdropped = build_globe(world_dir)
    gsize = len(dumps(globe).encode())
    nrings = sum(len(c['p']) for c in globe['countries'])
    # Round trip: decode every ring and encode again.
    assert all(globe_encode(globe_decode(r)) == r for c in globe['countries'] for r in c['p'])
    jumps = max(abs(r[i]) for c in globe['countries'] for r in c['p'] for i in range(2, len(r), 2))
    assert jumps <= 180 * GLOBE_Q
    print(f'globe: {len(globe["countries"])} countries, {nrings} rings ({gdropped} tiny rings dropped), {len(globe["cities"])} cities, '
          f'{gsize / 1024:.1f} KB; round trip ok; largest longitude step {jumps / GLOBE_Q:.2f}°')
    new_html, ol, nl = splice(html, data, globe)
    Path(index_path).write_text(new_html, encoding='utf-8')
    us_size = len(dumps(data).encode())
    print(f'wrote "us" ({us_size / 1024:.1f} KB: paths {sum(len(u["d"]) for u in data["units"]):,} chars, outline {len(data["outline"]):,}, '
          f'countries {sum(len(c["d"]) for c in countries):,}, borders {len(borders):,}) and "globe" ({gsize / 1024:.1f} KB); '
          f'vn-data {ol:,} -> {nl:,} bytes; other keys byte-identical -> {index_path}')

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])
