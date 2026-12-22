#!/usr/bin/env python3
"""Build the map data embedded in index.html (<script id="vn-data">).

Inputs
  vietnam63-base.json  Vietnam's 63 provinces as first built from geoBoundaries (OCHA ROAP /
                             Government of Viet Nam district boundaries, 2020, CC BY 3.0 IGO), in the
                             old Mercator units, with Trường Sa drawn in a 40% inset.
  <world-atlas>/countries-50m.json
                             Natural Earth 1:50m admin-0 countries (public domain). Get it with:
                               npm pack world-atlas@2.0.2 && tar xzf world-atlas-2.0.2.tgz
  ne_50m_admin_1_states_provinces.geojson
                             Natural Earth 1:50m admin-1 states and provinces (public domain), for
                             China's 31 mainland units. Get it with:
                               curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_50m_admin_1_states_provinces.geojson
  china_table.py             China's 34 units: names, pinyin, capitals, 2020 census population.
  ne_10m_admin_1_states_provinces.geojson
                             Natural Earth 1:10m admin-1 (public domain, 40 MB), for Japan's 47
                             prefectures. Get it with:
                               curl -LO https://raw.githubusercontent.com/nvkelso/natural-earth-vector/master/geojson/ne_10m_admin_1_states_provinces.geojson
  japan_table.py             Japan's 47 prefectures: names, kana, rōmaji, capitals, 2020 census population.
  $MAP_KR_DONG               South Korea: Statistics Korea SGIS administrative-dong boundaries as republished
                             by vuski/admdongkor, version 20261001 (CC BY 4.0; KOGL Type 1), one GeoJSON
                             file (HangJeongDong_ver20261001.geojson) with the 'sido' code on every dong.
  $MAP_KP_ADM1, $MAP_KP_ADM2 North Korea: geoBoundaries gbOpen PRK-ADM1.geojson and PRK-ADM2.geojson (OCHA ROAP /
                             WFP, CC BY 3.0 IGO; build of 12 Dec 2023).
  korea_table.py             North Korea's 13 and South Korea's 16 units: names, romanisations, Hanja,
                             capitals, census population, areas. These three files are given in the
                             environment, e.g. MAP_KR_DONG=... MAP_KP_ADM1=... MAP_KP_ADM2=... python3 build_data.py ...
  russia_table.py            Russia's 83 federal subjects: Russian names, BGN/PCGN romanisation, English names,
                             capitals, 2021 census population, Rosstat areas, federal districts. Their shapes
                             come from the Natural Earth 1:10m admin-1 file above.
Requires Python 3.10+ and shapely 2.1+ (pip install shapely).

Usage
  python3 build_data.py path/to/world-atlas/package path/to/ne_50m_admin_1_states_provinces.geojson \
      path/to/ne_10m_admin_1_states_provinces.geojson [path/to/index.html]
  The data is written into index.html next to this script, or into the HTML file given as the fourth
  argument (or in the environment variable MAP_OUT).

What it does
  1. Regions and provinces follow the statistics table of the Atlat Địa lí Việt Nam ("Hành chính"
     page): regions I–VI in the Atlat's order and wording, provinces numbered 1–63 (STT) with the
     table's area (km²) and 2021 population (thousand people; Niên giám thống kê 2021, NXB Thống kê 2022).
  2. Trường Sa is moved out of the 40% inset back to its true position. The inset transform is
     re-derived here from named islands and checked before it is used.
  3. Everything is drawn in an equal-area projection (Albers conic, standard parallels 25.5°N and
     78.5°N, centred on 105°E), so sizes on the map are true everywhere: China is 29 times Vietnam
     on the screen as on the ground. One world unit is about 0.62 km, as in the old Mercator map,
     so the app's zoom limits and line widths are unchanged. Longitudes are taken relative to
     105°E and normalised into (-180°, 180°], so Chukotka east of 180° joins the rest of Russia.
  4. China's 34 provincial-level units (china_table.py) get their shapes from Natural Earth: the
     31 mainland units from the admin-1 layer, Hong Kong, Macau and Taiwan from the country layer.
     Along the Vietnamese border they are trimmed and stretched to meet the app's own Vietnam.
     Their published areas (china_table.py) are checked against the drawn shapes.
  4b. Japan's 47 prefectures (japan_table.py) get their shapes from Natural Earth 1:10m admin-1,
     simplified as one coverage so that neighbouring prefectures keep identical shared edges.
  4c. Russia's 83 federal subjects (russia_table.py) get their shapes from Natural Earth 1:10m admin-1,
     without Crimea and Sevastopol, which are drawn with Ukraine; they are fitted to the drawn China
     and simplified as one coverage. North Korea is fitted to the drawn Russia, and the grey
     neighbours (Ukraine, Kazakhstan, Mongolia, Finland ...) are cut along its edge.
  5. The map is one circle: the smallest that holds Vietnam (with its islands), China, Japan and Russia, with a
     little room, plus the band where the app's mist thickens. The other countries inside it are
     drawn as grey shapes only, each with its capital and sometimes one more city. Beyond the circle
     the app shows only fog, so nothing beyond it is drawn.
  6. Every province of Vietnam and unit of China, Japan, the two Koreas and Russia gets one of eight
     jade tones (used when its country is not the one being learned) so that no two neighbours share
     one, each country taking its tones after the ones before it; each country except Vietnam also
     gets an even five-colouring in the Atlat colours for when it is.
"""
import json, math, os, re, sys
from pathlib import Path

import shapely
from shapely.geometry import LineString, MultiLineString, MultiPolygon, Point, Polygon, box
from shapely.ops import nearest_points, polylabel, unary_union

import china_table
import japan_table
import korea_table
import russia_table

ROOT = Path(__file__).resolve().parent
BASE = ROOT / 'vietnam63-base.json'
INDEX = ROOT / 'index.html'                # or the fourth argument, or $MAP_OUT

# ---------------------------------------------------------------- projections
B = json.loads(BASE.read_text(encoding='utf-8'))
MB = B['meta']['proj']                    # the base file's Mercator: lon0, mtop, s units per degree
def merc(lat): return 180 / math.pi * math.log(math.tan(math.pi / 4 + lat * math.pi / 360))
def imerc(m): return (2 * math.atan(math.exp(m * math.pi / 180)) - math.pi / 2) * 180 / math.pi
def mpx(lon): return (lon - MB['lon0']) * MB['s']
def mpy(lat): return (MB['mtop'] - merc(lat)) * MB['s']
def m_to_ll(x, y): return x / MB['s'] + MB['lon0'], imerc(MB['mtop'] - y / MB['s'])
KM_PER_MERC_UNIT_EQ = 111.32 / MB['s']

# The app's projection: Albers equal-area conic on the sphere, centred on 105°E, with standard
# parallels 25.5°N and 78.5°N. Albers is equal-area whatever the parallels, so these only set the
# shape error; they are the minimax choice over the six countries (Vietnam's Trường Sa at 7.9°N to
# Franz Josef Land at 81.6°N): no point of any of them is drawn with an angular distortion over
# 12.8°, and linear scale stays within 0.90–1.12 (see projection_report()). 105°E is the middle of
# their longitudes (Kaliningrad 19.6°E to Chukotka 169°W = 191°E).
KU = 111.32 / 180                         # km per world unit at the standard parallels
ALB = {'lon0': 105.0, 'lat0': 24.0, 'lat1': 25.5, 'lat2': 78.5, 'R': round(6371.0088 / KU, 3), 'ku': KU}
_rad = math.radians
_N = (math.sin(_rad(ALB['lat1'])) + math.sin(_rad(ALB['lat2']))) / 2
_C = math.cos(_rad(ALB['lat1'])) ** 2 + 2 * _N * math.sin(_rad(ALB['lat1']))
def _rho(lat): return ALB['R'] * math.sqrt(_C - 2 * _N * math.sin(_rad(lat))) / _N
_RHO0 = _rho(ALB['lat0'])
CUT = ALB['lon0'] - 180                   # the meridian opposite lon0 (75°W), where the map is cut
def dlon(lon):
    """lon - lon0, normalised into (-180, 180]: Chukotka east of 180° stays next to the rest of Russia.
    The app's proj() must do the same: d = lon - lon0; d -= 360 * Math.ceil((d - 180) / 360)."""
    d = lon - ALB['lon0']
    return d - 360 * math.ceil((d - 180) / 360)
def proj(lon, lat):
    """lon/lat -> world units (x east, y south)."""
    r, t = _rho(lat), _N * _rad(dlon(lon))
    return r * math.sin(t), r * math.cos(t) - _RHO0
def omega_at(lat):
    """Angular distortion (degrees) and scale along the parallel at a latitude."""
    k = _N * _rho(lat) / (ALB['R'] * math.cos(_rad(lat)))
    return math.degrees(2 * math.asin(abs(1 / k - k) / (1 / k + k))), k
def projection_report():
    """The shape error at the six countries' southern and northern extremes and in between."""
    parts = []
    for lat in (7.9, 25.5, 52.0, 78.5, 81.6):
        w, k = omega_at(lat)
        parts.append(f'{lat}°N {w:.1f}° (scale {k:.3f} along the parallel, {1 / k:.3f} along the meridian)')
    print('projection: angular distortion ' + ', '.join(parts))

def ll_to_world(g):
    """A lon/lat geometry in world units. Pieces on either side of the cut meridian are projected
    apart (nothing the map shows reaches it); pieces split at ±180° (Chukotka) join again."""
    parts = [g.intersection(box(-180, -90, CUT, 90)), g.intersection(box(CUT, -90, 180, 90))] if g.bounds[0] < CUT < g.bounds[2] else [g]
    out = [shapely.transform(q, lambda a: [proj(x, y) for x, y in a]).buffer(0) for q in parts if not q.is_empty]
    return unary_union(out).buffer(0) if len(out) > 1 else (out[0] if out else Polygon())
def P(lon, lat):
    x, y = proj(lon, lat)
    return [round(x), round(y)]
def from_merc(x, y): return proj(*m_to_ll(x, y))
def m_ll_of_world(x, y):
    """The lon/lat of a world point, to 0.5°, for messages."""
    lo, la = min(((lo / 2, la / 2) for lo in range(0, 400) for la in range(0, 180)), key=lambda q: math.dist(proj(*q), (x, y)))
    return f'{lo:.1f}°E {la:.1f}°N'

# ---------------------------------------------------------------- compact path codec
# "M x yl dx dy dx dy ... z" with integer world units; negative numbers carry their own separator.
def parse_rings(d):
    out = []
    for m in re.finditer(r'M(-?\d+) (-?\d+)l([^z]*)z', d):
        x, y = int(m.group(1)), int(m.group(2))
        ring = [(x, y)]
        nums = list(map(int, re.findall(r'-?\d+', m.group(3))))
        for i in range(0, len(nums) - 1, 2):
            x += nums[i]; y += nums[i + 1]; ring.append((x, y))
        out.append(ring)
    return out

def enc_num(n, first=False):
    return str(n) if (n < 0 or first) else ' ' + str(n)

def encode(rings):
    parts = []
    for ring in rings:
        pts = []
        for x, y in ring:
            p = (int(round(x)), int(round(y)))
            if not pts or p != pts[-1]: pts.append(p)
        if len(pts) > 2 and pts[0] == pts[-1]: pts.pop()
        if len(pts) < 2: continue
        s = f'M{pts[0][0]} {pts[0][1]}l'
        first = True
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            s += enc_num(bx - ax, first) + enc_num(by - ay)
            first = False
        parts.append(s + 'z')
    return ''.join(parts)

def ring_area(r):
    return abs(sum(r[i - 1][0] * r[i][1] - r[i][0] * r[i - 1][1] for i in range(len(r)))) / 2

def bbox(points):
    xs = [p[0] for p in points]; ys = [p[1] for p in points]
    return [min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)]

def round_sig(v, n=3):
    if v <= 0: return 0
    d = n - 1 - int(math.floor(math.log10(v)))
    return int(round(v, d)) if d <= 0 else round(v, d)

# ---------------------------------------------------------------- Atlat statistics table
# English names follow the General Statistics Office's own translations; 'short' is for tight spaces.
REGIONS = [
    {'num': 'I', 'vi': 'Đồng bằng sông Hồng', 'en': 'Red River Delta', 'short': 'Red River Delta', 'area': 21278.6, 'pop': 23223.1},
    {'num': 'II', 'vi': 'Trung du và miền núi Bắc Bộ', 'en': 'Northern Midlands and Mountain Areas', 'short': 'Northern Midlands & Mountains', 'area': 95184.2, 'pop': 12925.0},
    {'num': 'III', 'vi': 'Bắc Trung Bộ và Duyên hải miền Trung', 'en': 'North Central and Central Coastal Areas', 'short': 'North Central & Central Coast', 'area': 95847.9, 'pop': 20584.9},
    {'num': 'IV', 'vi': 'Tây Nguyên', 'en': 'Central Highlands', 'short': 'Central Highlands', 'area': 54548.3, 'pop': 6033.8},
    {'num': 'V', 'vi': 'Đông Nam Bộ', 'en': 'Southeast', 'short': 'Southeast', 'area': 23551.4, 'pop': 18315.0},
    {'num': 'VI', 'vi': 'Đồng bằng sông Cửu Long', 'en': 'Mekong River Delta', 'short': 'Mekong River Delta', 'area': 40922.6, 'pop': 17422.6},
]

# Notes in plain English (province names stay Vietnamese; laws are cited by number).
NOTES = {
    '01': 'Absorbed Hà Tây province, Mê Linh district (from Vĩnh Phúc) and 4 communes of Lương Sơn (from Hòa Bình) on 1 August 2008 (Resolution 15/2008/QH12).',
    '10': 'Than Uyên district moved from Lào Cai to Lai Châu in 2004 (Resolution 22/2003/QH11).',
    '11': 'Created in 2004 from the old Lai Châu province (Resolution 22/2003/QH11).',
    '12': 'Re-created in 2004 from the old Lai Châu province, gaining Than Uyên district from Lào Cai (Resolution 22/2003/QH11).',
    '17': 'Lost 4 communes of Lương Sơn district to Hà Nội on 1 August 2008 (Resolution 15/2008/QH12).',
    '22': 'Includes the Vân Đồn and Cô Tô island districts.',
    '26': 'Lost Mê Linh district to Hà Nội on 1 August 2008 (Resolution 15/2008/QH12).',
    '31': 'Includes the Cát Hải (Cát Bà) and Bạch Long Vĩ island districts.',
    '45': 'Includes Cồn Cỏ island district.',
    '46': 'Listed as Thừa Thiên Huế province in the Atlat. It became Huế, a centrally-run city, on 1 January 2025 (Resolution 175/2024/QH15).',
    '48': 'Includes Hoàng Sa district (the Paracel Islands), 305 km² of the official area.',
    '49': 'Includes the Cù Lao Chàm islands (Hội An).',
    '51': 'Includes Lý Sơn island district.',
    '56': 'Includes Trường Sa district (the Spratly Islands), 496 km² of the official area.',
    '60': 'Includes Phú Quý island district.',
    '67': 'Created in 2004 from Đắk Lắk (Resolution 22/2003/QH11).',
    '77': 'Includes Côn Đảo island district.',
    '79': 'Official name: Thành phố Hồ Chí Minh (Hồ Chí Minh City).',
    '91': 'Includes the Phú Quốc and Kiên Hải islands.',
    '92': 'Centrally-run city since 2004 (Resolution 22/2003/QH11).',
    '93': 'Created in 2004 from the old Cần Thơ province (Resolution 22/2003/QH11).',
    '94': 'Includes Cù Lao Dung island district.',
}

def merged_into_en(to):
    """'tỉnh Tuyên Quang' → 'Tuyên Quang province'; 'Thành phố Huế' → 'Huế city'."""
    if to == 'Thành phố Hồ Chí Minh': return 'Hồ Chí Minh City'
    if to.startswith('Thành phố '): return to[len('Thành phố '):] + ' city'
    if to.startswith('tỉnh '): return to[len('tỉnh '):] + ' province'
    raise ValueError(to)
# STT, province code (QĐ 124/2004), area km², population 2021 (thousand)
TABLE = [
    (1, '01', 3359.8, 8330.8), (2, '22', 6207.9, 1350.8), (3, '26', 1236.0, 1191.8), (4, '27', 822.7, 1462.9),
    (5, '30', 1668.3, 1936.8), (6, '33', 930.2, 1284.6), (7, '31', 1526.5, 2072.4), (8, '35', 861.9, 875.2),
    (9, '34', 1584.6, 1873.9), (10, '37', 1411.8, 1007.6), (11, '36', 1668.8, 1836.3),
    (12, '02', 7927.6, 887.1), (13, '04', 6700.4, 542.2), (14, '12', 9068.7, 478.4), (15, '10', 6364.3, 761.9),
    (16, '11', 9539.9, 625.1), (17, '08', 5868.0, 801.7), (18, '06', 4860.0, 323.7), (19, '20', 8310.2, 796.9),
    (20, '15', 6892.7, 842.7), (21, '14', 14109.8, 1287.7), (22, '19', 3522.0, 1323.2), (23, '25', 3534.6, 1507.5),
    (24, '24', 3895.9, 1875.2), (25, '17', 4590.3, 871.7),
    (26, '38', 11114.7, 3716.4), (27, '40', 16486.5, 3409.8), (28, '42', 5994.5, 1314.1), (29, '44', 7998.8, 910.7),
    (30, '45', 4701.2, 647.8), (31, '46', 4947.1, 1153.8), (32, '48', 1284.7, 1195.5), (33, '49', 10574.9, 1518.5),
    (34, '51', 5155.3, 1244.1), (35, '52', 6066.4, 1508.3), (36, '54', 5026.0, 875.5), (37, '56', 5199.6, 1248.1),
    (38, '58', 3355.7, 596.0), (39, '60', 7942.6, 1246.3),
    (40, '62', 9677.3, 568.8), (41, '64', 15510.1, 1569.7), (42, '66', 13070.4, 1909.0), (43, '67', 6509.3, 664.4),
    (44, '68', 9781.2, 1321.9),
    (45, '70', 6873.6, 1024.3), (46, '72', 4041.7, 1181.9), (47, '75', 5863.6, 3169.1), (48, '74', 2694.6, 2596.8),
    (49, '79', 2095.4, 9166.8), (50, '77', 1982.6, 1176.1),
    (51, '80', 4494.8, 1725.8), (52, '87', 3382.3, 1601.3), (53, '89', 3536.8, 1909.5), (54, '91', 6352.9, 1752.3),
    (55, '82', 2556.4, 1779.4), (56, '92', 1440.4, 1247.0), (57, '86', 1525.7, 1029.0), (58, '83', 2379.7, 1295.7),
    (59, '93', 1622.2, 729.9), (60, '84', 2390.8, 1018.6), (61, '94', 3298.2, 1206.8), (62, '95', 2667.9, 918.5),
    (63, '96', 5274.5, 1208.8),
]
REGION_SPANS = [(1, 11), (12, 25), (26, 39), (40, 44), (45, 50), (51, 63)]

def check_table():
    assert sorted(t[0] for t in TABLE) == list(range(1, 64))
    assert len({t[1] for t in TABLE}) == 63
    for r, (a, b) in zip(REGIONS, REGION_SPANS):
        rows = [t for t in TABLE if a <= t[0] <= b]
        sa, sp = sum(t[2] for t in rows), sum(t[3] for t in rows)
        # The printed totals are rounded independently of the rows.
        assert abs(sa - r['area']) <= 0.35 and abs(sp - r['pop']) <= 0.35, (r['num'], sa, sp)

# ---------------------------------------------------------------- Trường Sa: inset → true position
# Public gazetteer positions (lat, lon) of named features spread across the archipelago.
TS_CONTROL = [
    ('Song Tử Tây', 11.4294, 114.3314), ('Song Tử Đông', 11.452, 114.357), ('Thị Tứ', 11.0547, 114.2847),
    ('Loại Ta', 10.6705, 114.4214), ('Ba Bình', 10.3772, 114.3664), ('Sơn Ca', 10.376, 114.478),
    ('Nam Yết', 10.181, 114.361), ('Sinh Tồn', 9.8833, 114.3167), ('Trường Sa Lớn', 8.6444, 111.9194),
    ('An Bang', 7.8667, 112.9167), ('Phan Vinh', 8.95, 113.683), ('Đá Tây', 8.85, 112.2), ('Thuyền Chài', 8.167, 113.3),
]
TS_SCALE = 0.4  # the inset was drawn at 40%

def fit_inset(inset_rings):
    """inset = t + TS_SCALE * true, in the base file's Mercator units. Vote for t, refine on inliers,
    and check every control point."""
    cents = [(sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)) for r in inset_rings]
    ctrl = [(mpx(lon), mpy(lat)) for _, lat, lon in TS_CONTROL]
    k = TS_SCALE
    def km_off(t):
        return [min(math.dist((t[0] + k * q[0], t[1] + k * q[1]), c) for c in cents) / k * KM_PER_MERC_UNIT_EQ for q in ctrl]
    best = None
    for q in ctrl:
        for c in cents:
            t = (c[0] - k * q[0], c[1] - k * q[1])
            cost = sum(min(v, 15) for v in km_off(t))
            if best is None or cost < best[0]: best = (cost, t)
    t = best[1]
    for _ in range(5):
        pairs = []
        for q in ctrl:
            pr = (t[0] + k * q[0], t[1] + k * q[1])
            c = min(cents, key=lambda c: math.dist(pr, c))
            if math.dist(pr, c) / k * KM_PER_MERC_UNIT_EQ < 8: pairs.append((q, c))
        t = (sum(c[0] - k * q[0] for q, c in pairs) / len(pairs), sum(c[1] - k * q[1] for q, c in pairs) / len(pairs))
    off = km_off(t)
    assert len(pairs) == len(ctrl) and max(off) < 7, off
    return t, off

# ---------------------------------------------------------------- Natural Earth
def topo_decode(path):
    """Natural Earth countries in world units, and each topology arc as a world-unit line (split
    where it crosses the cut meridian), for the borders between neighbours."""
    T = json.loads(Path(path).read_text())
    sc, tr = T['transform']['scale'], T['transform']['translate']
    arcs_ll = []
    for a in T['arcs']:
        x = y = 0; pts = []
        for dx, dy in a:
            x += dx; y += dy
            pts.append((x * sc[0] + tr[0], max(-85.0, min(85.0, y * sc[1] + tr[1]))))
        arcs_ll.append(pts)
    def ring(ix):
        out = []
        for i in ix:
            seg = arcs_ll[i] if i >= 0 else arcs_ll[~i][::-1]
            out.extend(seg if not out else seg[1:])
        return out
    geoms = []
    for g in T['objects']['countries']['geometries']:
        if g['type'] not in ('Polygon', 'MultiPolygon'): continue
        polys = g['arcs'] if g['type'] == 'MultiPolygon' else [g['arcs']]
        shp = []
        for P_ in polys:
            rings = [ring(r) for r in P_]
            if len(rings[0]) >= 4: shp.append(Polygon(rings[0], [r for r in rings[1:] if len(r) >= 4]).buffer(0))
        geoms.append({'name': g['properties']['name'], 'id': g.get('id'), 'geom': ll_to_world(unary_union(shp)),
                      'arcs': [abs(i) if i >= 0 else ~i for P_ in polys for r in P_ for i in r]})
    arcs = []
    for pts in arcs_ll:
        lines, cur = [], []
        for lon, lat in pts:
            if cur and (cur[-1][0] < CUT) != (lon < CUT): lines.append(cur); cur = []
            cur.append((lon, lat))
        lines.append(cur)
        ws = [[proj(*q) for q in l] for l in lines if len(l) >= 2]
        arcs.append(MultiLineString(ws) if ws else LineString())
    return geoms, arcs

# The clear circle reaches this far beyond the farthest point of Vietnam or China, and the mist then
# thickens over MIST_KM; the data reaches a little past that.
ROOM_KM, MIST_KM = 150, 600

def to_polys(geom, min_area=0.0):
    """Each polygon as its list of rings (outer first, then holes), so the app can cull per polygon."""
    out = []
    polys = [geom] if isinstance(geom, Polygon) else list(getattr(geom, 'geoms', []))
    for p in polys:
        if not isinstance(p, Polygon) or p.is_empty or p.area < min_area: continue
        out.append([list(p.exterior.coords)] + [list(h.coords) for h in p.interiors])
    return out

def to_lines(geom):
    if geom.is_empty: return []
    if isinstance(geom, LineString): return [list(geom.coords)]
    out = []
    for g in getattr(geom, 'geoms', []): out.extend(to_lines(g))
    return out

# ---------------------------------------------------------------- China's 34 units
def china_geoms(admin1_path, countries):
    """Each unit's shape in world units: the 31 mainland units from Natural Earth admin-1,
    Hong Kong, Macau and Taiwan from the Natural Earth country layer."""
    G = json.loads(Path(admin1_path).read_text(encoding='utf-8'))
    geoms = {}
    for f in G['features']:
        pr = f['properties']
        if pr.get('adm0_a3') != 'CHN': continue
        code = china_table.NE_ISO[pr['iso_3166_2']]
        g = f['geometry']
        polys = g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]
        shp = []
        for rings in polys:
            pts = [[proj(lon, lat) for lon, lat in r] for r in rings]
            if len(pts[0]) >= 4: shp.append(Polygon(pts[0], [h for h in pts[1:] if len(h) >= 4]))
        geoms[code] = unary_union([p.buffer(0) for p in shp])
    missing = set(china_table.NE_ISO.values()) - set(geoms)
    assert not missing, missing
    by_id = {c['id']: c for c in countries}
    for code, cid in china_table.NE_COUNTRY.items(): geoms[code] = by_id[cid]['geom']
    # Guangdong and the two special administrative regions come from different layers: cut the
    # regions out of Guangdong so that their shared edges are identical.
    geoms['44'] = geoms['44'].difference(geoms['81']).difference(geoms['82']).buffer(0)
    return geoms

def segments(rings):
    """Every edge of the rounded rings as an unordered key, for finding shared borders."""
    keys = set()
    for r in rings:
        for i in range(len(r)):
            a, b = r[i], r[(i + 1) % len(r)]
            if a != b: keys.add((a, b) if a < b else (b, a))
    return keys

def colouring(nodes, nb, k, balanced=True, fixed=None):
    """Give each node one of k colours so that no two neighbours share one. Balanced: the least-used
    free colour, so every colour appears about equally. Backtracks if the greedy pass gets stuck.
    fixed: colours already given to other nodes, which count as used and as taken by neighbours."""
    order = sorted(nodes, key=lambda c: (-len(nb[c]), str(c)))
    col, used = dict(fixed or {}), [0] * k
    for x in (fixed or {}).values(): used[x] += 1
    def go(i):
        if i == len(order): return True
        c = order[i]
        taken = {col.get(n) for n in nb[c]}
        for x in sorted((x for x in range(k) if x not in taken), key=lambda x: (used[x], x) if balanced else x):
            col[c] = x; used[x] += 1
            if go(i + 1): return True
            used[x] -= 1; del col[c]
        return False
    assert go(0)
    return {c: col[c] for c in nodes}

def build_china(admin1_path, countries, vn_app, gaps, cores):
    geoms = china_geoms(admin1_path, countries)
    # Along the Vietnamese border, Natural Earth and the app's Vietnam disagree by a few km.
    # Guangxi and Yunnan give up what overlaps Vietnam and take the slivers in between, so that
    # the two countries meet exactly.
    pieces = [] if gaps.is_empty else list(getattr(gaps, 'geoms', [gaps]))
    taken = []
    for code in ('45', '53'):
        g = geoms[code]
        near = [q for q in pieces if q.distance(g) < 1.5]
        taken += near
        if near: g = unary_union([g, *near]).buffer(0)
        geoms[code] = g.difference(vn_app).buffer(0)
    units = china_table.check()
    for u in units:
        g = geoms[u['c']]
        # The published area (china_table.AREA), checked against the drawn shape: on the equal-area
        # map, square world units times KU² are square kilometres.
        drawn = g.area * KU * KU
        if abs(drawn / u['area'] - 1) > 0.10: print(f"  {u['en']}: drawn {drawn:,.0f} km², published {u['area']:,} km²")
        u['d'] = encode([r for poly in to_polys(g) for r in poly])
        rings = parse_rings(u['d'])
        main = max(rings, key=ring_area)
        u['box'] = bbox(main)
        # The label point is the centre of the largest circle that fits inside the main polygon;
        # sz is that circle's diameter (the app shows the name once sz is wide enough on screen).
        poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
        pt = polylabel(poly, tolerance=1.0)
        u['lab'] = [round(pt.x), round(pt.y)]
        u['sz'] = round(2 * poly.boundary.distance(pt), 1)
        u['capXY'] = P(u['capLL'][1], u['capLL'][0]) if u['capLL'] else None
        del u['capLL']
        for poly in to_polys(g):
            assert not any(core.contains(Polygon(poly[0]).representative_point()) for core in cores), u['en']
    # Neighbours share at least one edge. Hong Kong and Macau touch Guangdong by construction.
    segs = {u['c']: segments(parse_rings(u['d'])) for u in units}
    nb = {u['c']: set() for u in units}
    codes = [u['c'] for u in units]
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
    for a, b in china_table.EXTRA_NEIGHBOURS: nb[a].add(b); nb[b].add(a)
    col = colouring(codes, nb, 5)
    by = {u['c']: u for u in units}
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'] = col[u['c']]
    mainland = [u['c'] for u in units if u['c'] not in china_table.NE_COUNTRY]
    shared = set.union(*[segs[a] & segs[b] for a in codes for b in codes if a < b]) if codes else set()
    outline_geom = unary_union([geoms[c] for c in mainland]).buffer(0)
    outline_lines = outline_geom.boundary
    loose = 0
    for c in mainland:
        for (a, b) in segs[c] - shared:
            if LineString([a, b]).distance(outline_lines) > 0.6: loose += 1
    print(f'China: {sum(len(segs[c]) for c in codes):,} edges, {len(shared):,} shared by two units, {loose} inner edges without a twin')
    regions = [dict(r) for r in china_table.REGIONS]
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        r['pop'] = sum(u['pop'] for u in us)
        r['area'] = sum(u['area'] for u in us)
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    mainb = [p for u in units if u['c'] in mainland for r in parse_rings(u['d']) for p in r]
    return {
        'regions': regions, 'units': units, 'area': sum(u['area'] for u in units),
        'outline': encode([r for poly in to_polys(outline_geom) for r in poly]),
        'outline2': encode([r for c in china_table.NE_COUNTRY for poly in to_polys(geoms[c]) for r in poly]),
        'bbox': bbox(allb), 'mainland_bbox': bbox(mainb),
    }, geoms, taken

# ---------------------------------------------------------------- Japan's 47 prefectures
# Natural Earth puts the Amami Islands (Kagoshima) in Okinawa: polygons of JP-47 whose
# representative point lies in this box go back to JP-46.
AMAMI_BOX = (128.3, 27.0, 130.1, 28.6)            # lon0, lat0, lon1, lat1
JP_EAST_LIMIT = 150.0                              # Tokyo's Minamitorishima (154°E) lies beyond the map
# Islets under 1 km² are dropped, except in these boxes: the Bonin (Ogasawara) and Volcano (Iwo)
# Islands, and the Senkaku Islands, kept as Natural Earth draws them.
JP_KEEP_ISLETS = [(140.5, 24.0, 142.6, 27.9), (123.3, 25.6, 124.7, 26.0)]
JP_SIMPLIFY = 1.2                                  # world units, coverage simplification
JP_AREA_WARN = 0.05                                # report drawn areas more than 5% off

def japan_geoms(admin10_path):
    """Each prefecture's shape in world units, from Natural Earth 1:10m admin-1, simplified as one
    coverage so that neighbouring prefectures keep identical shared edges."""
    G = json.loads(Path(admin10_path).read_text(encoding='utf-8'))
    ll = {c: [] for c in japan_table.NE_ISO.values()}
    moved = 0
    for f in G['features']:
        pr = f['properties']
        if pr.get('adm0_a3') != 'JPN': continue
        code = japan_table.NE_ISO[pr['iso_3166_2']]
        g = f['geometry']
        for rings in (g['coordinates'] if g['type'] == 'MultiPolygon' else [g['coordinates']]):
            if len(rings[0]) < 4: continue
            q = Polygon(rings[0], [h for h in rings[1:] if len(h) >= 4]).buffer(0)
            for part in getattr(q, 'geoms', [q]):
                rp = part.representative_point()
                if code == '13' and rp.x > JP_EAST_LIMIT: continue
                c = code
                if code == '47' and AMAMI_BOX[0] <= rp.x <= AMAMI_BOX[2] and AMAMI_BOX[1] <= rp.y <= AMAMI_BOX[3]:
                    c = '46'; moved += 1
                ll[c].append(part)
    missing = [c for c, v in ll.items() if not v]
    assert not missing, missing
    keep = lambda p: any(x0 <= p.representative_point().x <= x1 and y0 <= p.representative_point().y <= y1 for x0, y0, x1, y1 in JP_KEEP_ISLETS)
    to_world = lambda p: Polygon([proj(*xy) for xy in p.exterior.coords], [[proj(*xy) for xy in h.coords] for h in p.interiors]).buffer(0)
    codes = sorted(ll)
    raw, dropped = {}, 0
    for c in codes:
        parts = []
        for p in ll[c]:
            w = to_world(p)
            if w.area * KU * KU < 1.0 and not keep(p): dropped += 1; continue
            parts.append(w)
        raw[c] = unary_union(parts)
    east = max(x for c in codes for p in ll[c] for x, _ in p.exterior.coords)
    print(f'Japan: Amami fix moved {moved} polygons from Okinawa to Kagoshima; dropped {dropped} islets under 1 km²; easternmost point kept {east:.2f}°E')
    print(f'Japan: Natural Earth coverage valid: {bool(shapely.coverage_is_valid(shapely.make_valid(list(raw.values()))))}')
    simp = shapely.coverage_simplify([raw[c] for c in codes], JP_SIMPLIFY)
    return {c: g.buffer(0) if not g.is_valid else g for c, g in zip(codes, simp)}, raw

def build_japan(admin10_path):
    geoms, raw = japan_geoms(admin10_path)
    units = japan_table.check()
    for u in units:
        g = geoms[u['c']]
        drawn = g.area * KU * KU
        if abs(drawn / u['area'] - 1) > JP_AREA_WARN: print(f"  {u['en']}: drawn {drawn:,.0f} km², published {u['area']:,} km²")
        u['d'] = encode([r for poly in to_polys(g) for r in poly])
        rings = parse_rings(u['d'])
        main = max(rings, key=ring_area)
        u['box'] = bbox(main)
        poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
        pt = polylabel(poly, tolerance=1.0)
        u['lab'] = [round(pt.x), round(pt.y)]
        u['sz'] = round(2 * poly.boundary.distance(pt), 1)
        u['capXY'] = P(u['capLL'][1], u['capLL'][0]) if u['capLL'] else None
        del u['capLL']
        if 'seat' in u: u['seat']['xy'] = P(japan_table.TOKYO_SEAT['lon'], japan_table.TOKYO_SEAT['lat'])
    # Neighbours share at least one edge on land; nothing is added across the sea.
    segs = {u['c']: segments(parse_rings(u['d'])) for u in units}
    codes = [u['c'] for u in units]
    nb = {c: set() for c in codes}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
    col = colouring(codes, nb, 5)
    by = {u['c']: u for u in units}
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'] = col[u['c']]
    shared = set.union(*[segs[a] & segs[b] for a in codes for b in codes if a < b])
    outline_geom = unary_union([geoms[c] for c in codes]).buffer(0)
    outline_lines = outline_geom.boundary
    loose = sum(1 for c in codes for (a, b) in segs[c] - shared if LineString([a, b]).distance(outline_lines) > 0.6)
    print(f'Japan: {sum(len(segs[c]) for c in codes):,} edges, {len(shared):,} shared by two units, {loose} inner edges without a twin')
    alone = [by[c]['en'] for c in codes if not nb[c]]
    print(f'Japan: no land neighbour: {", ".join(alone) or "none"}')
    regions = [dict(r) for r in japan_table.REGIONS]
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        r['pop'] = sum(u['pop'] for u in us)
        r['area'] = round(sum(u['area'] for u in us), 2)
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    return {
        'regions': regions, 'units': units, 'area': round(sum(u['area'] for u in units), 2),
        'outline': encode([r for poly in to_polys(outline_geom) for r in poly]), 'outline2': '',
        'bbox': bbox(allb),
    }, geoms

# ---------------------------------------------------------------- North and South Korea
# South: Statistics Korea SGIS administrative-dong boundaries (vuski/admdongkor ver20261001), North:
# OCHA ROAP counties via geoBoundaries (see korea_table.py). The two sources leave a strip along
# the DMZ that is in neither or in both, and the North's border with China does not follow the
# Natural Earth China that the app draws. Each such strip is cut into small cells, and each cell
# goes to the nearest unit; then the 29 units are simplified as one coverage, so that the
# North–South line is one shared edge. China's and Russia's drawn shapes never change: Korea
# gives up what overlaps them and takes the slivers in between.
KO_SIMPLIFY = 1.2                         # world units, as for Japan
KO_NEAR = 12                              # world units ≈ 7 km: gaps narrower than this are closed
KO_CELL = 1.0                             # world units: cell size for splitting contested strips
KO_AREA_WARN = 0.05

def _ll_to_world(g):
    return shapely.transform(g, lambda a: [proj(x, y) for x, y in a]).buffer(0)

def _polys(g):
    return [p for p in getattr(g, 'geoms', [g]) if isinstance(p, Polygon) and not p.is_empty]

def _fill_holes(g, max_km2):
    out = []
    for p in _polys(g):
        out.append(Polygon(p.exterior, [h for h in p.interiors if Polygon(h).area * KU * KU >= max_km2]))
    return unary_union(out)

def _split_to_nearest(region, cores):
    """Cut region into KO_CELL squares on the integer grid and give each piece to the nearest core.
    Returns {key: geometry}."""
    import numpy as np
    out = {}
    keys = list(cores)
    for piece in (p for p in _polys(region) if p.area > 1e-6):
        x0, y0, x1, y1 = piece.bounds
        gx, gy = np.meshgrid(np.arange(math.floor(x0), math.ceil(x1), KO_CELL), np.arange(math.floor(y0), math.ceil(y1), KO_CELL))
        gx, gy = gx.ravel(), gy.ravel()
        cells = shapely.intersection(shapely.box(gx, gy, gx + KO_CELL, gy + KO_CELL), piece)
        cells = cells[~shapely.is_empty(cells) & (shapely.area(cells) > 0)]
        if not len(cells): continue
        pts = shapely.point_on_surface(cells)
        near = [k for k in keys if cores[k].distance(piece) < 2 * KO_NEAR] or keys
        dist = np.array([shapely.distance(cores[k], pts) for k in near])
        for i, c in zip(dist.argmin(axis=0), cells): out.setdefault(near[i], []).append(c)
    return {k: unary_union(v) for k, v in out.items()}

def korea_geoms(kr_dong_path, kp_adm1_path, kp_adm2_path, foreign, land):
    """Each unit's shape in world units, keyed ('kp', code) or ('kr', code).
    foreign: the drawn China and Russia, which Korea must meet but never cover. land: Natural
    Earth's land of the two Koreas, China and Russia, so that gap filling never spills into the sea."""
    raw = {}
    dropped = []
    G = json.loads(Path(kr_dong_path).read_text(encoding='utf-8'))
    by = {}
    for f in G['features']:
        by.setdefault(f['properties']['sido'], []).append(shapely.geometry.shape(f['geometry']).buffer(0))
    for code, parts in by.items(): raw[('kr', code)] = _ll_to_world(unary_union(parts))
    A1 = json.loads(Path(kp_adm1_path).read_text(encoding='utf-8'))
    A2 = json.loads(Path(kp_adm2_path).read_text(encoding='utf-8'))
    prov = {korea_table.OCHA_ADM1[f['properties']['shapeName']]: shapely.geometry.shape(f['geometry']).buffer(0) for f in A1['features']}
    kp_parts, nampho = {}, set()
    for f in A2['features']:
        n, g = f['properties']['shapeName'], shapely.geometry.shape(f['geometry']).buffer(0)
        code = korea_table.OCHA_ADM2_UNIT.get(n) or max(prov, key=lambda c: prov[c].intersection(g).area)
        if code == '14': nampho.add(n)
        kp_parts.setdefault(code, []).append(g)
    assert nampho == korea_table.NAMPHO_COUNTIES, nampho
    for code, parts in kp_parts.items(): raw[('kp', code)] = _ll_to_world(unary_union(parts))
    # Islets under 1 km² go (Dokdo, 0.19 km², among them); lakes and closed bays under 1 km² are filled.
    for k, g in raw.items():
        keep = [p for p in _polys(g) if p.area * KU * KU >= 1.0]
        dropped.append(len(_polys(g)) - len(keep))
        raw[k] = _fill_holes(unary_union(keep), 1.0)
    keys = sorted(raw)
    kp_u = unary_union([raw[k] for k in keys if k[0] == 'kp']); kr_u = unary_union([raw[k] for k in keys if k[0] == 'kr'])
    all_u = unary_union([kp_u, kr_u])
    # Cores: what exactly one unit claims, minus China and Russia.
    cores = {}
    for k in keys:
        others = unary_union([raw[j] for j in keys if j != k and raw[j].distance(raw[k]) < 1])
        cores[k] = raw[k].difference(others).difference(foreign).buffer(0)
    overlap = all_u.difference(unary_union(list(cores.values()))).difference(foreign)
    dmz = kp_u.buffer(KO_NEAR).intersection(kr_u.buffer(KO_NEAR)).intersection(land).difference(all_u)
    border = kp_u.buffer(KO_NEAR).intersection(foreign.buffer(KO_NEAR)).intersection(land).difference(all_u).difference(foreign)
    holes = unary_union([Polygon(h) for p in _polys(all_u) for h in p.interiors]).difference(all_u)
    # Only the pieces that touch Korea (and, for the border, China or Russia) are filled.
    touch = lambda g, *others: unary_union([p for p in _polys(g) if all(p.distance(o) < 0.5 for o in others)])
    contested = unary_union([overlap, touch(dmz, kp_u, kr_u), touch(border, kp_u, foreign),
                             unary_union([p for p in _polys(holes) if p.area * KU * KU < 1.0])])
    print(f'Korea: contested strips {overlap.area * KU * KU:,.0f} km² claimed twice, '
          f'{touch(dmz, kp_u, kr_u).area * KU * KU:,.0f} km² along the DMZ and '
          f'{touch(border, kp_u, foreign).area * KU * KU:,.0f} km² along China and Russia claimed by neither; '
          f'{sum(dropped)} islets under 1 km² dropped')
    extra = _split_to_nearest(contested, cores)
    units, acc = {}, Polygon()
    for k in keys:
        g = unary_union([cores[k], extra.get(k, Polygon())]).buffer(0).difference(acc).buffer(0)
        g = unary_union([p for p in _polys(g) if p.area > 0.05])
        units[k] = g; acc = unary_union([acc, g])
    # The differences above leave shared edges whose vertices do not quite match, which coverage
    # simplification cannot handle. Node all the edges together, cut the plane into faces and give
    # each face back to the unit that holds it, so that neighbours share exactly the same vertices.
    units = {k: shapely.set_precision(g, 1e-4) for k, g in units.items()}
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in units.values()])])))
    owner = {k: [] for k in keys}
    tree = shapely.STRtree(list(units.values()))
    for f in faces:
        pt = f.point_on_surface()
        hit = [keys[i] for i in tree.query(pt, predicate='intersects')]
        if hit: owner[min(hit, key=lambda k: units[k].distance(pt))].append(f)
    units = {k: unary_union(v) if v else Polygon() for k, v in owner.items()}
    print(f'Korea: coverage valid before simplification: {bool(shapely.coverage_is_valid(list(units.values())))}')
    simp = dict(zip(keys, shapely.coverage_simplify([units[k] for k in keys], KO_SIMPLIFY)))
    # Simplification moves the border with China and Russia by up to a unit: give up what now
    # overlaps them and take back the thin gaps, so that Korea meets their drawn edges exactly.
    for k in keys: simp[k] = simp[k].buffer(0).difference(foreign).buffer(0)
    ku = unary_union(list(simp.values()))
    gap = ku.buffer(3).intersection(foreign.buffer(3)).difference(ku).difference(foreign)
    gap = touch(gap, ku, foreign)
    gap = unary_union([p for p in _polys(gap) if p.area * KU * KU < 5])
    if not gap.is_empty:
        cores2 = {k: v for k, v in simp.items() if k[0] == 'kp'}
        for k, v in _split_to_nearest(gap, cores2).items():
            simp[k] = unary_union([simp[k], v.difference(unary_union([simp[j] for j in keys if j != k]))]).buffer(0)
    simp = {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 0.3]) for k, g in simp.items()}
    # The app stores whole world units. Rounding each unit on its own can fold a narrow edge over a
    # neighbour's, so all the edges, with China's and Russia's nearby, are rounded together onto the
    # integer grid, the plane is cut into faces again, and each face goes back to its unit.
    ku = unary_union(list(simp.values()))
    lines = unary_union([g.boundary for g in simp.values()] + [foreign.boundary.intersection(ku.buffer(6))])
    lines = unary_union(shapely.set_precision(lines, 1.0))
    faces = list(shapely.get_parts(shapely.polygonize([lines])))
    owner = {k: [] for k in keys}
    vals = [simp[k] for k in keys]
    tree = shapely.STRtree(vals)
    for f in faces:
        pt = f.point_on_surface()
        if foreign.intersects(pt): continue          # China and Russia keep every face of theirs
        hit = [keys[i] for i in tree.query(pt, predicate='intersects')]
        if not hit:
            near = [keys[i] for i in tree.query(pt, predicate='dwithin', distance=1.0)]
            if not near: continue
            hit = near
        owner[min(hit, key=lambda k: simp[k].distance(pt))].append(f)
    out = {k: unary_union(v) for k, v in owner.items()}
    return {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 0.3]) for k, g in out.items()}

def build_korea(kr_dong_path, kp_adm1_path, kp_adm2_path, foreign, land):
    geoms = korea_geoms(kr_dong_path, kp_adm1_path, kp_adm2_path, foreign, land)
    korea_table.check()
    out = {}
    segs_all = {}
    for cc, units, regions, total_area in (('kp', korea_table.units_kp(), korea_table.regions_kp(), korea_table.AREA_KP_TOTAL),
                                           ('kr', korea_table.units_kr(), korea_table.regions_kr(), korea_table.AREA_KR_TOTAL)):
        for u in units:
            g = geoms[(cc, u['c'])]
            drawn = g.area * KU * KU
            u['areaMap'] = round(drawn)
            if u['area'] is None: print(f"  {cc}{u['c']} {u['en']}: drawn {drawn:,.0f} km², no published area")
            elif abs(drawn / u['area'] - 1) > KO_AREA_WARN: print(f"  {cc}{u['c']} {u['en']}: drawn {drawn:,.0f} km², published {u['area']:,} km² ({drawn / u['area'] - 1:+.1%})")
            u['d'] = encode([r for poly in to_polys(g) for r in poly])
            rings = parse_rings(u['d'])
            u['box'] = bbox(max(rings, key=ring_area))
            poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
            pt = polylabel(poly, tolerance=1.0)
            u['lab'] = [round(pt.x), round(pt.y)]
            u['sz'] = round(2 * poly.boundary.distance(pt), 1)
            u['capXY'] = P(*u['capLL']) if u['capLL'] else None
            if u['capLL']: assert g.distance(Point(proj(*u['capLL']))) < 2, (cc, u['c'], 'capital outside its unit')
            del u['capLL']
            segs_all[(cc, u['c'])] = segments(parse_rings(u['d']))
        codes = [u['c'] for u in units]
        segs = {c: segs_all[(cc, c)] for c in codes}
        nb = {c: set() for c in codes}
        for i, a in enumerate(codes):
            for b in codes[i + 1:]:
                if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
        col = colouring(codes, nb, 5)
        by = {u['c']: u for u in units}
        for u in units:
            u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
            u['col'] = col[u['c']]
        for r in regions:
            i = regions.index(r)
            us = [u for u in units if u['r'] == i]
            x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
            x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
            r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
        outline_geom = unary_union([geoms[(cc, c)] for c in codes]).buffer(0)
        allb = [p for u in units for r in parse_rings(u['d']) for p in r]
        out[cc] = {'regions': regions, 'units': units, 'area': total_area,
                   'outline': encode([r for poly in to_polys(outline_geom) for r in poly]), 'outline2': '', 'bbox': bbox(allb)}
    # Shared edges: every edge inside Korea must have a twin; those on the coast or along China and
    # Russia lie on the outline of the two countries together.
    keys = list(segs_all)
    shared = set()
    for i, a in enumerate(keys):
        for b in keys[i + 1:]: shared |= segs_all[a] & segs_all[b]
    ko_lines = unary_union(list(geoms.values())).buffer(0).boundary
    loose = sum(1 for k in keys for (a, b) in segs_all[k] - shared if LineString([a, b]).distance(ko_lines) > 0.6)
    ns = segs_all and set().union(*[segs_all[k] for k in keys if k[0] == 'kp']) & set().union(*[segs_all[k] for k in keys if k[0] == 'kr'])
    print(f'Korea: {sum(len(s) for s in segs_all.values()):,} edges, {len(shared):,} shared by two units '
          f'({len(ns)} on the North–South line), {loose} inner edges without a twin')
    for cc in ('kp', 'kr'):
        alone = [u['en'] for u in out[cc]['units'] if not u['nb']]
        print(f'{cc.upper()}: no land neighbour: {", ".join(alone) or "none"}')
    return out, geoms, segs_all

# ---------------------------------------------------------------- Russia's 83 federal subjects
# Natural Earth 1:10m admin-1. Natural Earth files Crimea (UA-43) and Sevastopol (UA-40) under
# Russia: they are left out here and drawn with Ukraine. Its ISO codes for Moscow city and Moscow
# Oblast are swapped, and a small island in the Gulf of Ob has no code; both are put right below.
# The drawn China and Japan never change: Russia gives up what overlaps them and takes the slivers
# between Russia and China, as Korea does; Korea is then fitted to the drawn Russia.
RU_NE_ISO = {'RU-MOS': 'RU-MOW', 'RU-MOW': 'RU-MOS', 'RU-X01~': 'RU-YAN'}
RU_NE_NAME = {'RU-MOS': 'Москва', 'RU-MOW': 'Московская область'}       # Natural Earth's name_ru, to check the swap
RU_NOT_RUSSIA = {'UA-43', 'UA-40'}        # Crimea and Sevastopol: Ukraine
RU_SIMPLIFY = 10.0                        # world units ≈ 6.2 km, coverage simplification
RU_MIN_ISLET = 40.0                       # km²: smaller islands are not drawn
RU_NEAR = 25                              # world units ≈ 15 km: gaps with China and the grey neighbours narrower than this are closed
RU_AREA_WARN = 0.05

def russia_geoms(admin10_path, china, japan, land, ukraine):
    """Each federal subject's shape in world units, keyed by ISO code. china, japan: the drawn
    shapes, which Russia meets but never covers; ukraine: Ukraine in Natural Earth 1:10m with Crimea
    and Sevastopol, which Russia never covers either. land: Natural Earth's land of Russia and China,
    so that gap filling never spills into a river or the sea."""
    G = json.loads(Path(admin10_path).read_text(encoding='utf-8'))
    ll = {}
    for f in G['features']:
        pr = f['properties']
        if pr.get('adm0_a3') != 'RUS' or pr['iso_3166_2'] in RU_NOT_RUSSIA: continue
        ne = pr['iso_3166_2']
        if ne in RU_NE_NAME: assert pr['name_ru'] == RU_NE_NAME[ne], (ne, pr['name_ru'])
        ll.setdefault(RU_NE_ISO.get(ne, ne), []).append(shapely.geometry.shape(f['geometry']).buffer(0))
    isos = [u['iso'] for u in russia_table.units()]
    assert sorted(ll) == sorted(isos), set(ll) ^ set(isos)
    raw, dropped, kept_area = {}, 0, 0.0
    for k in isos:
        g = ll_to_world(unary_union(ll[k]))
        keep = [p for p in _polys(g) if p.area * KU * KU >= RU_MIN_ISLET]
        dropped += len(_polys(g)) - len(keep)
        raw[k] = _fill_holes(unary_union(keep), 1.0)
        kept_area += raw[k].area
    chu = raw['RU-CHU']
    print(f'Russia: {dropped} islands under {RU_MIN_ISLET:.0f} km² dropped; Chukotka in {len(_polys(chu))} polygons after joining at 180°, '
          f'largest {max(p.area for p in _polys(chu)) * KU * KU:,.0f} km²')
    foreign = unary_union([china, japan, ukraine])
    ru_u = unary_union(list(raw.values()))
    over = ru_u.intersection(foreign)
    touch = lambda g, *others: unary_union([p for p in _polys(g) if all(p.distance(o) < 0.5 for o in others)])
    gap = ru_u.buffer(RU_NEAR).intersection(china.buffer(RU_NEAR)).intersection(land).difference(ru_u).difference(china)
    gap = touch(gap, ru_u, china)
    print(f'Russia–China: {over.area * KU * KU:,.0f} km² claimed by both (given to China), {gap.area * KU * KU:,.0f} km² claimed by neither (given to Russia)')
    cores = {k: raw[k].difference(foreign).buffer(0) for k in isos}
    extra = _split_to_nearest(gap, cores) if not gap.is_empty else {}
    units, acc = {}, Polygon()
    for k in isos:
        g = unary_union([cores[k], extra.get(k, Polygon())]).buffer(0).difference(acc).buffer(0)
        g = unary_union([p for p in _polys(g) if p.area > 0.05])
        units[k] = g; acc = unary_union([acc, g])
    # Node all edges, cut the plane into faces and give each face back to its unit, so that
    # neighbours share exactly the same vertices (coverage simplification needs that).
    units = {k: shapely.set_precision(g, 1e-4) for k, g in units.items()}
    faces = list(shapely.get_parts(shapely.polygonize([unary_union([g.boundary for g in units.values()])])))
    owner = {k: [] for k in isos}
    tree = shapely.STRtree([units[k] for k in isos])
    for f in faces:
        pt = f.point_on_surface()
        hit = [isos[i] for i in tree.query(pt, predicate='intersects')]
        if hit: owner[min(hit, key=lambda k: units[k].distance(pt))].append(f)
    units = {k: unary_union(v) if v else Polygon() for k, v in owner.items()}
    print(f'Russia: coverage valid before simplification: {bool(shapely.coverage_is_valid([units[k] for k in isos]))}')
    simp = dict(zip(isos, shapely.coverage_simplify([units[k] for k in isos], RU_SIMPLIFY)))
    # Simplification moves the border with China by up to RU_SIMPLIFY: give up what now overlaps
    # China (and Japan) and take back the thin gaps, then round all the edges together onto the
    # integer grid, as for Korea.
    for k in isos: simp[k] = simp[k].buffer(0).difference(foreign).buffer(0)
    ku = unary_union(list(simp.values()))
    gap = ku.buffer(RU_SIMPLIFY + 2).intersection(china.buffer(RU_SIMPLIFY + 2)).difference(ku).difference(foreign)
    gap = touch(gap, ku, china)
    gap = unary_union([p for p in _polys(gap) if p.area * KU * KU < 60])
    if not gap.is_empty:
        for k, v in _split_to_nearest(gap, simp).items():
            simp[k] = unary_union([simp[k], v.difference(unary_union([simp[j] for j in isos if j != k]))]).buffer(0)
    simp = {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 1.0]) for k, g in simp.items()}
    ku = unary_union(list(simp.values()))
    lines = unary_union([g.boundary for g in simp.values()] + [foreign.boundary.intersection(ku.buffer(6))])
    lines = unary_union(shapely.set_precision(lines, 1.0))
    faces = list(shapely.get_parts(shapely.polygonize([lines])))
    owner = {k: [] for k in isos}
    vals = [simp[k] for k in isos]
    tree = shapely.STRtree(vals)
    for f in faces:
        pt = f.point_on_surface()
        if foreign.intersects(pt): continue          # China and Japan keep every face of theirs
        hit = [isos[i] for i in tree.query(pt, predicate='intersects')]
        if not hit:
            near = [isos[i] for i in tree.query(pt, predicate='dwithin', distance=1.0)]
            if not near: continue
            hit = near
        owner[min(hit, key=lambda k: simp[k].distance(pt))].append(f)
    out = {k: unary_union(v) for k, v in owner.items()}
    return {k: unary_union([p for p in _polys(g) if p.area * KU * KU >= 1.0]) for k, g in out.items()}

# Why some drawn areas differ from the published ones by more than RU_AREA_WARN.
RU_AREA_CAUSE = {
    'RU-SPE': 'Natural Earth draws the city larger than its boundary (a coarse line through the Gulf of Finland and the suburbs)',
    'RU-MOW': 'a unit of 2,561 km² drawn from a coarse Natural Earth line; simplification adds a few km',
    'RU-IVA': 'Natural Earth’s line with Vladimir, Kostroma and Nizhny Novgorod gives Ivanovo more than its share',
    'RU-KGD': 'the official area includes the Russian parts of the Curonian and Vistula lagoons, drawn as water',
    'RU-YAN': 'the official area includes inland waters, among them much of the Gulf of Ob and Taz Estuary, drawn as sea',
    'RU-AST': 'the official area includes Volga delta waters and part of the Caspian shore drawn as sea',
    'RU-IN': 'the published area is the pre-2019 figure; after the border agreement with Chechnya other sources give 3,123 km²',
    'RU-CE': 'the published area is the pre-2019 figure; Chechnya gained land from Ingushetia in the 2018–2019 border agreement',
}

def build_russia(geoms):
    units = russia_table.check()
    regions = russia_table.regions()
    for u in units:
        g = geoms[u['iso']]
        drawn = g.area * KU * KU
        u['areaMap'] = round(drawn)
        if abs(drawn / u['area'] - 1) > RU_AREA_WARN:
            print(f"  ru{u['c']} {u['en']}: drawn {drawn:,.0f} km², published {u['area']:,} km² ({drawn / u['area'] - 1:+.1%}): {RU_AREA_CAUSE.get(u['iso'], 'no cause found')}")
        u['d'] = encode([r for poly in to_polys(g) for r in poly])
        rings = parse_rings(u['d'])
        u['box'] = bbox(max(rings, key=ring_area))
        poly = max((Polygon(q[0], q[1:]) for q in to_polys(g)), key=lambda q: q.area)
        pt = polylabel(poly, tolerance=2.0)
        u['lab'] = [round(pt.x), round(pt.y)]
        u['sz'] = round(2 * poly.boundary.distance(pt), 1)
        u['capXY'] = P(*u['capLL']) if u['capLL'] else None
        if u['capLL']:
            # A capital on a border river (Abakan on the Yenisei) can fall just outside Natural
            # Earth's line: its dot is moved to the nearest point a unit inside, and reported.
            pt = Point(proj(*u['capLL']))
            dist = g.distance(pt)
            assert dist * KU < 8, (u['iso'], 'capital outside its unit', round(dist * KU, 1), 'km')
            if not g.buffer(-0.5).contains(pt):
                q = nearest_points(g.buffer(-1.0), pt)[0]
                u['capXY'] = [round(q.x), round(q.y)]
                assert g.contains(Point(u['capXY'])), u['iso']
                print(f"  ru{u['c']} {u['en']}: capital {u['capEn']} lies {dist * KU:.1f} km outside the drawn shape; its dot is moved inside")
        del u['capLL']
    segs = {u['c']: segments(parse_rings(u['d'])) for u in units}
    codes = [u['c'] for u in units]
    nb = {c: set() for c in codes}
    for i, a in enumerate(codes):
        for b in codes[i + 1:]:
            if segs[a] & segs[b]: nb[a].add(b); nb[b].add(a)
    col = colouring(codes, nb, 5)
    by = {u['c']: u for u in units}
    for u in units:
        u['nb'] = sorted(nb[u['c']], key=lambda c: by[c]['stt'])
        u['col'] = col[u['c']]
    shared = set.union(*[segs[a] & segs[b] for a in codes for b in codes if a < b])
    outline_geom = unary_union([geoms[u['iso']] for u in units]).buffer(0)
    outline_lines = outline_geom.boundary
    loose = sum(1 for c in codes for (a, b) in segs[c] - shared if LineString([a, b]).distance(outline_lines) > 0.6)
    print(f'Russia: {sum(len(segs[c]) for c in codes):,} edges, {len(shared):,} shared by two units, {loose} inner edges without a twin')
    alone = [by[c]['en'] for c in codes if not nb[c]]
    print(f'Russia: no land neighbour: {", ".join(alone) or "none"}')
    for i, r in enumerate(regions):
        us = [u for u in units if u['r'] == i]
        x0 = min(u['box'][0] for u in us); y0 = min(u['box'][1] for u in us)
        x1 = max(u['box'][0] + u['box'][2] for u in us); y1 = max(u['box'][1] + u['box'][3] for u in us)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    allb = [p for u in units for r in parse_rings(u['d']) for p in r]
    return {'regions': regions, 'units': units, 'area': russia_table.AREA_TOTAL,
            'outline': encode([r for poly in to_polys(outline_geom.simplify(1.0)) for r in poly]), 'outline2': '', 'bbox': bbox(allb)}, segs

# ---------------------------------------------------------------- the other countries: shape and one or two cities
# Natural Earth names -> the names shown, for the countries near enough to be seen.
COUNTRY_NAMES = {
    'Laos': 'Laos', 'Cambodia': 'Cambodia', 'Thailand': 'Thailand', 'Myanmar': 'Myanmar', 'Malaysia': 'Malaysia',
    'Singapore': 'Singapore', 'Brunei': 'Brunei', 'Indonesia': 'Indonesia', 'Philippines': 'Philippines',
    'Mongolia': 'Mongolia', 'Russia': 'Russia', 'Kazakhstan': 'Kazakhstan', 'Kyrgyzstan': 'Kyrgyzstan',
    'Tajikistan': 'Tajikistan', 'Uzbekistan': 'Uzbekistan', 'Afghanistan': 'Afghanistan', 'Pakistan': 'Pakistan',
    'India': 'India', 'Nepal': 'Nepal', 'Bhutan': 'Bhutan', 'Bangladesh': 'Bangladesh', 'Sri Lanka': 'Sri Lanka',
    'North Korea': 'North Korea', 'South Korea': 'South Korea', 'Japan': 'Japan', 'Iran': 'Iran',
    'Turkmenistan': 'Turkmenistan', 'Siachen Glacier': 'Siachen Glacier',
    # Reached once Russia joined the map: Europe, the Caucasus, the Middle East and Alaska.
    'Ukraine': 'Ukraine', 'Belarus': 'Belarus', 'Moldova': 'Moldova', 'Lithuania': 'Lithuania', 'Latvia': 'Latvia',
    'Estonia': 'Estonia', 'Finland': 'Finland', 'Åland': 'Finland', 'Norway': 'Norway', 'Sweden': 'Sweden', 'Poland': 'Poland',
    'Georgia': 'Georgia', 'Armenia': 'Armenia', 'Azerbaijan': 'Azerbaijan', 'Turkey': 'Turkey', 'Iraq': 'Iraq', 'Syria': 'Syria',
    'Lebanon': 'Lebanon', 'Israel': 'Israel', 'Palestine': 'Palestine', 'Jordan': 'Jordan', 'Saudi Arabia': 'Saudi Arabia',
    'Kuwait': 'Kuwait', 'Bahrain': 'Bahrain', 'Qatar': 'Qatar', 'United Arab Emirates': 'United Arab Emirates', 'Oman': 'Oman',
    'Yemen': 'Yemen', 'Egypt': 'Egypt', 'Cyprus': 'Cyprus', 'N. Cyprus': 'Cyprus', 'Greece': 'Greece', 'Bulgaria': 'Bulgaria',
    'Romania': 'Romania', 'Serbia': 'Serbia', 'Kosovo': 'Kosovo', 'Hungary': 'Hungary', 'Slovakia': 'Slovakia', 'Czechia': 'Czechia',
    'Austria': 'Austria', 'Germany': 'Germany', 'Denmark': 'Denmark', 'Netherlands': 'Netherlands', 'United Kingdom': 'United Kingdom',
    'Slovenia': 'Slovenia', 'Croatia': 'Croatia', 'Bosnia and Herz.': 'Bosnia and Herzegovina', 'Montenegro': 'Montenegro',
    'Albania': 'Albania', 'Macedonia': 'North Macedonia', 'Italy': 'Italy', 'Maldives': 'Maldives', 'Palau': 'Palau',
    'Micronesia': 'Micronesia', 'Guam': 'Guam', 'N. Mariana Is.': 'Northern Mariana Islands', 'Greenland': 'Greenland',
    'United States of America': 'United States',
}
# Each country's capital, and for some one more city (name, lat, lon). Kept only where the map reaches.
CITIES = [
    ('Vientiane', 17.9757, 102.6331), ('Luang Prabang', 19.8856, 102.1347),
    ('Phnom Penh', 11.5564, 104.9282), ('Siem Reap', 13.3671, 103.8448),
    ('Bangkok', 13.7563, 100.5018), ('Chiang Mai', 18.7883, 98.9853),
    ('Naypyidaw', 19.7633, 96.0785), ('Yangon', 16.8409, 96.1735),
    ('Kuala Lumpur', 3.1390, 101.6869), ('Kota Kinabalu', 5.9804, 116.0735),
    ('Singapore', 1.3521, 103.8198), ('Bandar Seri Begawan', 4.9031, 114.9398),
    ('Manila', 14.5995, 120.9842), ('Davao', 7.1907, 125.4553),
    ('Medan', 3.5952, 98.6722), ('Pontianak', -0.0263, 109.3425),
    ('Ulaanbaatar', 47.8864, 106.9057),
    ('Astana', 51.1694, 71.4491), ('Almaty', 43.2220, 76.8512),
    ('Bishkek', 42.8746, 74.5698), ('Dushanbe', 38.5598, 68.7870), ('Tashkent', 41.2995, 69.2401),
    ('Kabul', 34.5553, 69.2075), ('Islamabad', 33.6844, 73.0479), ('Lahore', 31.5204, 74.3587),
    ('New Delhi', 28.6139, 77.2090), ('Kolkata', 22.5726, 88.3639),
    ('Kathmandu', 27.7172, 85.3240), ('Thimphu', 27.4728, 89.6390), ('Dhaka', 23.8103, 90.4125),
    ('Colombo', 6.9271, 79.8612), ('Ashgabat', 37.9601, 58.3261), ('Mashhad', 36.2605, 59.6168),
    # From Natural Earth 1:10m populated places (admin-0 capitals). Israel's and Palestine's are left
    # out, being disputed; Anchorage stands for the United States, whose capital is far off the map.
    ('Kyiv', 50.4353, 30.5147), ('Minsk', 53.9019, 27.5647), ('Chișinău', 47.005, 28.8577), ('Vilnius', 54.6834, 25.3166),
    ('Riga', 56.95, 24.1), ('Tallinn', 59.4339, 24.728), ('Helsinki', 60.1775, 24.9322), ('Oslo', 59.9186, 10.748),
    ('Stockholm', 59.3527, 18.0954), ('Warsaw', 52.2519, 20.9981), ('Tbilisi', 41.727, 44.7888), ('Yerevan', 40.1831, 44.5116),
    ('Baku', 40.3972, 49.8603), ('Ankara', 39.9292, 32.8624), ('Baghdad', 33.3406, 44.3919), ('Damascus', 33.502, 36.2981),
    ('Beirut', 33.8739, 35.5078), ('Amman', 31.952, 35.9314), ('Riyadh', 24.6428, 46.7708), ('Kuwait City', 29.3717, 47.9764),
    ('Manama', 26.2361, 50.5831), ('Doha', 25.2866, 51.533), ('Abu Dhabi', 24.4667, 54.3666), ('Muscat', 23.6133, 58.5933),
    ('Sanaa', 15.3567, 44.2046), ('Cairo', 30.0519, 31.248), ('Nicosia', 35.1667, 33.3666), ('Athens', 37.9853, 23.7314),
    ('Sofia', 42.6853, 23.3147), ('Bucharest', 44.4353, 26.098), ('Belgrade', 44.8206, 20.466), ('Pristina', 42.6667, 21.166),
    ('Budapest', 47.502, 19.0814), ('Bratislava', 48.15, 17.117), ('Prague', 50.0853, 14.464), ('Vienna', 48.202, 16.3647),
    ('Berlin', 52.5238, 13.3996), ('Copenhagen', 55.6805, 12.5615), ('Amsterdam', 52.3519, 4.9147), ('London', 51.5019, -0.1187),
    ('Ljubljana', 46.0553, 14.515), ('Zagreb', 45.8, 16.0), ('Sarajevo', 43.85, 18.383), ('Podgorica', 42.466, 19.2663),
    ('Tirana', 41.3275, 19.8189), ('Skopje', 42.0, 21.4335), ('Rome', 41.8979, 12.4813), ('Malé', 4.1667, 73.4999),
    ('Melekeok', 7.4874, 134.6265), ('Palikir', 6.9166, 158.15), ('Capitol Hill', 15.2113, 145.7506), ('Nuuk', 64.1983, -51.7327),
    ('Anchorage', 61.22, -149.9002),
]

# ---------------------------------------------------------------- main build
def korea_inputs():
    """The three Korean boundary files, from the environment (see the docstring)."""
    names = ('MAP_KR_DONG', 'MAP_KP_ADM1', 'MAP_KP_ADM2')
    missing = [n for n in names if not os.environ.get(n)]
    if missing: sys.exit('set ' + ', '.join(missing) + ' (the Korean boundary files; see the docstring)')
    return [os.environ[n] for n in names]

def main(world_atlas_dir, admin1_path, admin10_path, out_path=None):
    check_table()
    projection_report()
    korea_paths = korea_inputs()
    D = json.loads(BASE.read_text(encoding='utf-8'))
    BY = {p['c']: p for p in D['provinces']}

    # 1. Regions in Atlat order: old 0 (TD&MN) ↔ old 1 (ĐBSH) swap places; the rest keep their index.
    remap = {0: 1, 1: 0, 2: 2, 3: 3, 4: 4, 5: 5}
    for p in D['provinces']: p['r'] = remap[p['r']]
    for stt, code, area, pop in TABLE:
        p = BY[code]; p['stt'], p['area'], p['pop'] = stt, area, pop
    for i, (a, b) in enumerate(REGION_SPANS):
        assert all(BY[code]['r'] == i for stt, code, *_ in TABLE if a <= stt <= b), i
    D['provinces'].sort(key=lambda p: p['stt'])

    # Names as in the Atlat table.
    hue = BY['46']
    hue.update({'n': 'Thừa Thiên Huế', 'alt': ['Huế', 'Thừa Thiên - Huế', 'TT Huế', 'Thành phố Huế'], 'city': False, 'cap': 'Huế'})
    hcm = BY['79']
    hcm.update({'n': 'TP. Hồ Chí Minh', 'alt': ['Hồ Chí Minh', 'Hồ Chí Minh City', 'Thành phố Hồ Chí Minh', 'TP HCM']})
    for p in D['provinces']:
        p['note'] = NOTES.get(p['c'], '')
        p['to'] = merged_into_en(p['to'])
        p.pop('k', None)

    # 2. Trường Sa back to its true position, still in the base file's Mercator units.
    ts = next(i for i in D['insets'] if i['kind'] == 'ts')
    fx, fy, fw, fh = ts['frame']
    inside = lambda r: all(fx <= x <= fx + fw and fy <= y <= fy + fh for x, y in r)
    kh_rings = parse_rings(BY['56']['d'])
    t, off = fit_inset([r for r in kh_rings if inside(r)])
    print(f'Trường Sa inset: t=({t[0]:.1f}, {t[1]:.1f}), control points within {min(off):.1f}–{max(off):.1f} km')
    untransform = lambda r: [((x - t[0]) / TS_SCALE, (y - t[1]) / TS_SCALE) for x, y in r] if inside(r) else r
    ts_mask = [inside(r) for r in kh_rings]
    BY['56']['d'] = encode([untransform(r) for r in kh_rings])
    D['outline'] = encode([untransform(r) for r in parse_rings(D['outline'])])
    hs = next(i for i in D['insets'] if i['kind'] == 'hs')
    hx, hy, hw, hh = hs['frame']
    in_hs = lambda pt: hx <= pt[0] <= hx + hw and hy <= pt[1] <= hy + hh
    hs_pts_m = [p for r in parse_rings(BY['48']['d']) for p in r if in_hs(p)]
    mainland_m = [p for q in D['provinces'] for i, r in enumerate(parse_rings(q['d']))
                  if not (q['c'] == '56' and ts_mask[i]) and not all(in_hs(v) for v in r) for p in r]

    # 3. Everything into the equal-area projection. Shared vertices stay shared, so neighbours still
    #    meet exactly; label sizes are scaled by how much each province's area changed.
    conv = lambda r: [from_merc(x, y) for x, y in r]
    for p in D['provinces']:
        old = parse_rings(p['d'])
        new = [conv(r) for r in old]
        p['d'] = encode(new)
        mo, mn = max(old, key=ring_area), max(parse_rings(p['d']), key=ring_area)
        p['sz'] = round(p['sz'] * math.sqrt(ring_area(mn) / max(ring_area(mo), 1e-9)), 1)
        p['lab'] = [round(v) for v in from_merc(*p['lab'])]
        if p.get('capXY'): p['capXY'] = [round(v) for v in from_merc(*p['capXY'])]
    hue['capXY'] = P(107.5905, 16.4637)
    D['outline'] = encode([conv(r) for r in parse_rings(D['outline'])])
    kh_new = parse_rings(BY['56']['d'])
    ts_box = bbox([p for r, m in zip(kh_new, ts_mask) if m for p in r])
    hs_box = bbox([P(*m_to_ll(*p)) for p in hs_pts_m])
    country_box = bbox([from_merc(*p) for p in mainland_m])
    D['archipelagos'] = [
        {'code': '48', 'name': 'Hoàng Sa Archipelago', 'en': 'Paracel Islands', 'of': 'Đà Nẵng', 'box': hs_box},
        {'code': '56', 'name': 'Trường Sa Archipelago', 'en': 'Spratly Islands', 'of': 'Khánh Hòa', 'box': ts_box},
    ]
    del D['insets']
    for p in D['provinces']:
        p['box'] = bbox(max(parse_rings(p['d']), key=ring_area))
    for i, r in enumerate(REGIONS):
        boxes = [p['box'] for p in D['provinces'] if p['r'] == i]
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
        x1 = max(b[0] + b[2] for b in boxes); y1 = max(b[1] + b[3] for b in boxes)
        r['bbox'] = [x0, y0, x1 - x0, y1 - y0]
    D['regions'] = REGIONS

    # 4. The neighbourhood, inside the circle.
    countries, arcs = topo_decode(Path(world_atlas_dir) / 'countries-50m.json')
    by_id = {c['id']: c for c in countries}
    vn_app = unary_union([Polygon(r).buffer(0) for p in D['provinces'] for r in parse_rings(p['d']) if len(r) >= 3])
    # Japan's prefectures first: they are part of the circle's core.
    D['japan'], jgeoms = build_japan(admin10_path)
    jp_app = unary_union(list(jgeoms.values()))
    # Russia's 83 subjects as Natural Earth draws them (without Crimea and Sevastopol), for the circle.
    G10 = json.loads(Path(admin10_path).read_text(encoding='utf-8'))
    ru_rough = unary_union([ll_to_world(shapely.geometry.shape(f['geometry']).buffer(0)) for f in G10['features']
                            if f['properties'].get('adm0_a3') == 'RUS' and f['properties']['iso_3166_2'] not in RU_NOT_RUSSIA])
    # Ukraine's Crimea and Sevastopol, and the four regions Russia claims, from the same layer.
    ua_ne = {f['properties']['iso_3166_2']: ll_to_world(shapely.geometry.shape(f['geometry']).buffer(0)) for f in G10['features']
             if f['properties']['iso_3166_2'].startswith('UA-')}
    del G10
    core = unary_union([vn_app, by_id['156']['geom'], by_id['158']['geom'], jp_app, ru_rough])
    circle = shapely.minimum_bounding_circle(core).centroid
    cr = shapely.minimum_bounding_radius(core) + ROOM_KM / KU
    print(f'circle: centre {m_ll_of_world(circle.x, circle.y)}, radius {cr * KU:,.0f} km')
    vis = Point(circle.x, circle.y).buffer(cr + (MIST_KM + 60) / KU, 128)
    vn_ne = next(c for c in countries if c['name'] == 'Vietnam')
    others = [c for c in countries if c['name'] != 'Vietnam' and c['geom'].intersects(vis)]
    neigh = unary_union([c['geom'].intersection(vis) for c in others])
    # Guard: no foreign polygon may sit on Hoàng Sa or Trường Sa (Palawan and Borneo lie just east
    # and south of Trường Sa, so test the archipelagos' cores, not their bounding boxes).
    llbox = lambda lo0, la0, lo1, la1: Polygon([proj(lo0, la0), proj(lo1, la0), proj(lo1, la1), proj(lo0, la1)])
    cores = [llbox(111.0, 17.3, 113.0, 15.6), llbox(111.5, 11.6, 116.5, 7.4)]
    for c in others:
        for g in getattr(c['geom'], 'geoms', [c['geom']]):
            assert not any(core.contains(g.representative_point()) for core in cores), c['name']
    # Fill the slivers where Natural Earth's border and Vietnam's own border disagree, without
    # spilling into the sea: only where Natural Earth has land, close to both Vietnam and a neighbour.
    near = 12  # world units ≈ 7 km
    filler = vn_app.buffer(near).intersection(neigh.buffer(near)).intersection(unary_union([neigh, vn_ne['geom']]))
    gaps = filler.difference(vn_app).difference(neigh)
    print(f'border sliver filler: {gaps.area * KU * KU:.0f} km² before simplification')

    # 4b. China's 34 units.
    D['china'], cgeoms, taken = build_china(admin1_path, countries, vn_app, gaps, cores)
    china_ids = {'156', *china_table.NE_COUNTRY.values()}
    japan_ids = {'392'}
    korea_ids = {'408', '410'}                           # North and South Korea: drawn from korea_table
    russia_ids = {'643'}                                 # Russia: drawn from russia_table
    D['japan'] = D.pop('japan')                          # after China in the data

    # 4b'. Russia's 83 federal subjects, which meet the drawn China exactly and never cover Japan.
    china_drawn = unary_union([Polygon(r).buffer(0) for u in D['china']['units'] for r in parse_rings(u['d']) if len(r) >= 3])
    rgeoms = russia_geoms(admin10_path, china_drawn, jp_app, unary_union([by_id['643']['geom'], by_id['156']['geom']]), unary_union(list(ua_ne.values())))
    D['ru'], rsegs = build_russia(rgeoms)
    russia_drawn = unary_union(list(rgeoms.values()))
    far = Point(circle.x, circle.y).hausdorff_distance(russia_drawn.convex_hull.boundary)
    assert far <= cr - ROOM_KM / KU + 1, f'Russia reaches {far * KU:,.0f} km from the centre'
    for iso in ('UA-43', 'UA-40', 'UA-14', 'UA-09', 'UA-23', 'UA-65'):
        ovg = ua_ne[iso].intersection(russia_drawn)
        ov = ovg.area * KU * KU
        wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(ovg)] or [0])
        print(f'  Ukraine {iso}: {ov:.2f} km² inside the drawn Russia (whole-unit rounding of the shared line; widest sliver {2 * wide * KU:.2f} km)')
        assert 2 * wide < 1.0, iso          # narrower than one world unit: rounding only
    print(f'Russia–China: overlap {russia_drawn.intersection(china_drawn).area * KU * KU:.2f} km², with Japan {russia_drawn.intersection(jp_app).area * KU * KU:.2f} km²')

    # 4c. The other countries, as shapes. Slivers along Vietnam's border go to the nearest one.
    drawn_ids = china_ids | japan_ids | korea_ids | russia_ids
    unnamed = sorted(c['name'] for c in others if c['id'] not in drawn_ids and c['name'] not in COUNTRY_NAMES)
    if unnamed: print('not drawn (no name in COUNTRY_NAMES):', ', '.join(unnamed))
    shown = [c for c in others if c['id'] not in drawn_ids and c['name'] in COUNTRY_NAMES]
    clipped = {c['id']: c['geom'].intersection(vis) for c in shown}
    for q in (getattr(gaps, 'geoms', [gaps]) if not gaps.is_empty else []):
        if any(q.equals(x) for x in taken): continue
        cid = min(clipped, key=lambda i: clipped[i].distance(q))
        clipped[cid] = unary_union([clipped[cid], q])
    # Crimea and Sevastopol are Ukraine's (Natural Earth's country layer puts them in Russia).
    clipped['804'] = unary_union([clipped['804'], ua_ne['UA-43'], ua_ne['UA-40']]).intersection(vis).buffer(0)
    # Along Russia, the grey countries meet the drawn Russia exactly: each gives up what overlaps it,
    # the slivers between them go to the nearest grey country, and after simplification each is cut
    # along Russia's own edge (it is first grown a little under Russia, so that no gap opens).
    ru_land = unary_union([by_id[i]['geom'] for i in ('643', *clipped)]).intersection(vis)
    greys = unary_union(list(clipped.values()))
    rgap = russia_drawn.buffer(RU_NEAR).intersection(greys.buffer(RU_NEAR)).intersection(ru_land).difference(russia_drawn).difference(greys)
    rgap = unary_union([q for q in _polys(rgap) if q.distance(russia_drawn) < 0.5 and q.distance(greys) < 0.5])
    print(f'Russia–grey neighbours: {greys.intersection(russia_drawn).area * KU * KU:,.0f} km² claimed by both (given to Russia), '
          f'{rgap.area * KU * KU:,.0f} km² claimed by neither (given to the neighbour)')
    near_ru = {i for i, g in clipped.items() if g.distance(russia_drawn) < RU_NEAR}
    if not rgap.is_empty:
        for i, v in _split_to_nearest(rgap, {i: clipped[i] for i in near_ru}).items(): clipped[i] = unary_union([clipped[i], v]).buffer(0)
    for i in near_ru:
        g = clipped[i]
        clipped[i] = unary_union([g.difference(russia_drawn), russia_drawn.intersection(g.buffer(4))]).buffer(0)
    core_drawn = unary_union([vn_app, by_id['156']['geom'], russia_drawn])
    touches_core = lambda g: g.distance(core_drawn) < 50
    out_countries = []
    for c in shown:
        g = clipped[c['id']]
        tol, min_area = (1.2, 3) if touches_core(g) else (2.5, 40)
        g = g.simplify(tol, preserve_topology=True)
        if c['id'] in near_ru: g = g.buffer(0).difference(russia_drawn)
        polys = to_polys(g, min_area=min_area)
        if not polys: continue
        out_countries.append({'n': COUNTRY_NAMES[c['name']], 'id': c['id'], 'd': encode([r for poly in polys for r in poly]), 'geom': g})
    # 4d. North and South Korea, which meet the drawn China and Russia exactly.
    land = unary_union([by_id[i]['geom'] for i in ('408', '410', '156', '643')]).intersection(llbox(120.0, 32.0, 133.0, 44.0))
    kdata, kgeoms, ksegs = build_korea(*korea_paths, unary_union([china_drawn, russia_drawn]), land)
    D['kp'], D['kr'] = kdata['kp'], kdata['kr']
    D['ru'] = D.pop('ru')                                # after the Koreas in the data
    ko_app = unary_union(list(kgeoms.values()))
    # Korea meets China's own edges: count the edges of China's units that Korea shares.
    cn_segs = set().union(*[segments(parse_rings(u['d'])) for u in D['china']['units'] if u['c'] in ('21', '22')])
    ko_segs = set().union(*ksegs.values())
    print(f'Korea–China: {len(cn_segs & ko_segs):,} edges shared with Liaoning and Jilin exactly; '
          f'overlap with the drawn China {ko_app.intersection(china_drawn).area * KU * KU:.2f} km², with Russia {ko_app.intersection(russia_drawn).area * KU * KU:.2f} km²')
    # Guard: no grey country may lie over the drawn Japan (Russia's Kurils lie just off Hokkaido),
    # nor over either Korea.
    for c in out_countries:
        drawn = unary_union([Polygon(r).buffer(0) for r in parse_rings(c['d']) if len(r) >= 3])
        ov = drawn.intersection(ko_app).area * KU * KU
        if ov > 0.05: print(f"  overlap: {c['n']} covers {ov:,.2f} km² of the drawn Korea")
        assert ov < 1, c['n']
    for c in out_countries:
        drawn = unary_union([Polygon(r).buffer(0) for r in parse_rings(c['d']) if len(r) >= 3])
        ov = drawn.intersection(jp_app).area * KU * KU
        if ov > 0.5: print(f"  overlap: {c['n']} covers {ov:,.1f} km² of the drawn Japan")
        assert ov < 5, c['n']
        ovg = drawn.intersection(russia_drawn)
        ov = ovg.area * KU * KU
        wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(ovg)] or [0])
        if ov > 0.5: print(f"  overlap: {c['n']} covers {ov:,.1f} km² of the drawn Russia, in slivers at most {2 * wide * KU:.2f} km wide (whole-unit rounding)")
        assert 2 * wide < 1.0, c['n']
    # Gaps along Russia's land borders: land (Natural Earth) within 2 km of both Russia and a
    # neighbour that no shape covers.
    nbrs = unary_union([china_drawn, ko_app] + [unary_union([Polygon(r).buffer(0) for r in parse_rings(c['d']) if len(r) >= 3]) for c in out_countries])
    hole = russia_drawn.buffer(3).intersection(nbrs.buffer(3)).difference(russia_drawn).difference(nbrs).difference(jp_app).intersection(ru_land)
    wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(hole)] or [0])
    print(f'Russia: gaps along its land borders: {hole.area * KU * KU:,.2f} km² in all, the widest {2 * wide * KU:.2f} km across')
    ov = russia_drawn.intersection(china_drawn)
    wide = max([shapely.maximum_inscribed_circle(q, 0.05).length for q in _polys(ov)] or [0])
    print(f'Russia–China: overlap {ov.area * KU * KU:,.2f} km², the widest {2 * wide * KU:.2f} km across')
    # International borders between the neighbours (arcs shared by two countries other than
    # Vietnam and China, whose own outlines the app draws).
    users = {}
    for ci, c in enumerate(countries):
        for a in set(c['arcs']): users.setdefault(a, set()).add(ci)
    skip = {countries.index(vn_ne)} | {i for i, c in enumerate(countries) if c['id'] in drawn_ids}
    border_lines = []
    for a, us in users.items():
        if len(us) >= 2 and not (us & skip) and any(countries[u] in others for u in us):
            ln = arcs[a].intersection(vis)
            border_lines.extend(to_lines(ln.simplify(1.5)))

    # 5. Jade tones: one of eight for every province and unit, never shared by two neighbours (also
    #    across the border), for whichever of the two countries is not being learned.
    nodes, geo = [], {}
    for p in D['provinces']: nodes.append(('v', p['c'])); geo[('v', p['c'])] = unary_union([Polygon(r).buffer(0) for r in parse_rings(p['d']) if len(r) >= 3])
    for u in D['china']['units']: nodes.append(('c', u['c'])); geo[('c', u['c'])] = cgeoms[u['c']]
    for u in D['japan']['units']: nodes.append(('j', u['c'])); geo[('j', u['c'])] = jgeoms[u['c']]
    for cc, tag in (('kp', 'p'), ('kr', 'k')):
        for u in D[cc]['units']: nodes.append((tag, u['c'])); geo[(tag, u['c'])] = kgeoms[(cc, u['c'])]
    for u in D['ru']['units']: nodes.append(('r', u['c'])); geo[('r', u['c'])] = rgeoms[u['iso']]
    nbj = {n: set() for n in nodes}
    for p in D['provinces']:
        for q in p['nb']: nbj[('v', p['c'])].add(('v', q))
    for u in D['china']['units']:
        for q in u['nb']: nbj[('c', u['c'])].add(('c', q))
    for u in D['japan']['units']:
        for q in u['nb']: nbj[('j', u['c'])].add(('j', q))
    for cc, tag in (('kp', 'p'), ('kr', 'k')):
        for u in D[cc]['units']:
            for q in u['nb']: nbj[(tag, u['c'])].add((tag, q))
    for u in D['ru']['units']:
        for q in u['nb']: nbj[('r', u['c'])].add(('r', q))
    simp = {n: geo[n].simplify(2) for n in nodes}
    grown = {n: simp[n].buffer(3) for n in nodes}
    bb = {n: grown[n].bounds for n in nodes}
    for i, a in enumerate(nodes):
        for b in nodes[i + 1:]:
            if a[0] == b[0]: continue                           # already known from the tables
            A, Q = bb[a], bb[b]
            if A[2] < Q[0] or Q[2] < A[0] or A[3] < Q[1] or Q[3] < A[1]: continue
            if grown[a].intersects(simp[b]): nbj[a].add(b); nbj[b].add(a)
    # Vietnam and China keep the tones they had before Japan was added; Japan's units then take the
    # least-used tones, never one of a neighbour's.
    first = [n for n in nodes if n[0] in 'vc']
    jade = colouring(first, {n: {m for m in nbj[n] if m[0] in 'vc'} for n in first}, 8)
    jade.update(colouring([n for n in nodes if n[0] == 'j'], {n: {m for m in nbj[n] if m[0] in 'vcj'} for n in nodes}, 8, fixed=jade))
    # The two Koreas come after Japan, which keeps its tones.
    jade.update(colouring([n for n in nodes if n[0] in 'pk'], {n: {m for m in nbj[n] if m[0] != 'r'} for n in nodes}, 8, fixed=jade))
    # Russia last; every other country keeps its tones.
    jade.update(colouring([n for n in nodes if n[0] == 'r'], nbj, 8, fixed=jade))
    for p in D['provinces']: p['jade'] = jade[('v', p['c'])]
    for u in D['china']['units']: u['jade'] = jade[('c', u['c'])]
    for u in D['japan']['units']: u['jade'] = jade[('j', u['c'])]
    tagname = {'v': 'vn', 'c': 'cn', 'j': 'jp', 'p': 'kp', 'k': 'kr', 'r': 'ru'}
    for cc, tag in (('kp', 'p'), ('kr', 'k'), ('ru', 'r')):
        for u in D[cc]['units']:
            u['jade'] = jade[(tag, u['c'])]
            # Neighbours in another country, as app ids ('cn21', 'kr41'), for facts.
            u['nbOther'] = sorted(tagname[m[0]] + m[1] for m in nbj[(tag, u['c'])] if m[0] != tag)
    jt = [jade[n] for n in nodes if n[0] in 'pk']
    print('Korea jade tones used:', {t: jt.count(t) for t in range(8)})
    jt = [jade[n] for n in nodes if n[0] == 'r']
    print('Russia jade tones used:', {t: jt.count(t) for t in range(8)})
    for c in out_countries: del c['geom'], c['id']

    # 6. Labels and decoration. Everything outside Vietnam uses standard English names; the sea
    #    Vietnam calls Biển Đông uses Vietnam's official English name, East Sea.
    in_vis = lambda lon, lat: vis.contains(Point(proj(lon, lat)))
    labels = [
        ('CHINA', 104.5, 37.6, True), ('LAOS', 103.1, 19.7), ('CAMBODIA', 104.8, 12.9), ('THAILAND', 101.4, 15.7),
        ('MYANMAR', 96.2, 21.6), ('MALAYSIA', 102.2, 4.6), ('MALAYSIA', 116.6, 5.4), ('BRUNEI', 114.5, 4.35),
        ('PHILIPPINES', 121.6, 16.7), ('INDONESIA', 113.6, -0.9), ('INDIA', 79.5, 22.5), ('INDIA', 93.4, 25.6),
        ('MONGOLIA', 103.5, 46.5), ('RUSSIA', 95.0, 62.0, True), ('KAZAKHSTAN', 76.5, 47.2),
        ('KYRGYZSTAN', 74.8, 41.6), ('TAJIKISTAN', 71.0, 38.8), ('UZBEKISTAN', 64.5, 41.6), ('AFGHANISTAN', 66.0, 34.2),
        ('PAKISTAN', 69.8, 29.6), ('TURKMENISTAN', 59.6, 39.0), ('IRAN', 59.4, 33.2), ('NEPAL', 84.0, 28.3), ('BHUTAN', 90.4, 27.45), ('BANGLADESH', 89.6, 24.6),
        ('SRI LANKA', 80.7, 7.8), ('UKRAINE', 31.5, 49.0), ('BELARUS', 28.0, 53.5), ('POLAND', 19.5, 52.0), ('LITHUANIA', 23.9, 55.3),
        ('LATVIA', 25.5, 56.9), ('ESTONIA', 25.8, 58.7), ('FINLAND', 26.0, 63.5), ('SWEDEN', 16.0, 63.0), ('NORWAY', 14.5, 66.5),
        ('MOLDOVA', 28.5, 47.2), ('ROMANIA', 25.0, 45.9), ('GEORGIA', 43.5, 42.2), ('ARMENIA', 44.9, 40.2), ('AZERBAIJAN', 47.8, 40.4),
        ('TURKEY', 34.0, 39.0), ('SYRIA', 38.5, 35.0), ('IRAQ', 43.5, 33.0), ('SAUDI ARABIA', 45.0, 24.5), ('UNITED STATES', -152.0, 64.5),
        ('NORTH KOREA', 126.9, 40.4, True), ('SOUTH KOREA', 128.0, 36.4, True), ('JAPAN', 133.6, 35.2, True),
    ]
    D['deco'] = {
        'countries': [dict({'t': t, 'at': P(lo, la)}, **({'big': True} if big else {})) for t, lo, la, *rest in labels for big in [bool(rest and rest[0])] if in_vis(lo, la)],
        'islands': [{'t': 'Borneo', 'at': P(113.4, 1.4)}],
        'water': [
            {'t': 'East Sea', 'at': P(113.3, 13.6), 'big': True}, {'t': 'Gulf of Tonkin', 'at': P(108.1, 20.25)},
            {'t': 'Gulf of Thailand', 'at': P(101.75, 10.4)}, {'t': 'Andaman Sea', 'at': P(96.6, 11.6)},
            {'t': 'Sulu Sea', 'at': P(120.0, 8.6)}, {'t': 'Pacific Ocean', 'at': P(129.5, 14.0), 'big': True},
            {'t': 'Philippine Sea', 'at': P(127.5, 21.5)},
            {'t': 'Yellow Sea', 'at': P(123.2, 35.4)}, {'t': 'East China Sea', 'at': P(125.0, 28.6)},
            {'t': 'Sea of Japan', 'at': P(134.6, 40.2)}, {'t': 'Bay of Bengal', 'at': P(88.0, 15.5)},
            {'t': 'Taiwan Strait', 'at': P(119.4, 24.6)},
            {'t': 'Arctic Ocean', 'at': P(100.0, 80.5), 'big': True}, {'t': 'Barents Sea', 'at': P(40.0, 72.5)},
            {'t': 'Kara Sea', 'at': P(70.0, 74.5)}, {'t': 'Laptev Sea', 'at': P(125.0, 76.0)},
            {'t': 'East Siberian Sea', 'at': P(160.0, 73.5)}, {'t': 'Bering Sea', 'at': P(178.0, 58.5)},
            {'t': 'Sea of Okhotsk', 'at': P(148.0, 54.0)}, {'t': 'Caspian Sea', 'at': P(50.5, 42.0)},
            {'t': 'Black Sea', 'at': P(34.5, 43.3)}, {'t': 'Baltic Sea', 'at': P(19.5, 56.5)},
        ],
        'capitals': [{'t': t, 'at': P(lon, lat)} for t, lat, lon in CITIES if in_vis(lon, lat)],
        'grid': {'lon': list(range(-180, 180, 2)), 'lat': list(range(-12, 90, 2)), 'tropic': 23.4367, 'arctic': 66.5634},
    }

    tb = [min(country_box[0], hs_box[0], ts_box[0]), min(country_box[1], hs_box[1], ts_box[1])]
    tb += [max(country_box[0] + country_box[2], hs_box[0] + hs_box[2], ts_box[0] + ts_box[2]) - tb[0],
           max(country_box[1] + country_box[3], hs_box[1] + hs_box[3], ts_box[1] + ts_box[3]) - tb[1]]
    ex0, ey0, ex1, ey1 = vis.bounds
    vn_area = round(sum(r['area'] for r in REGIONS), 1)
    D['meta'].update({
        'built': B['meta'].get('built'),
        'snapshot': 'The 63 provincial-level units, grouped and numbered as in the statistics table of the Atlat Địa lí Việt Nam',
        'stats': 'Area and 2021 population from the Atlat table (Niên giám thống kê 2021, NXB Thống kê 2022)',
        'china_snapshot': 'China’s 34 provincial-level units, numbered and grouped as in the China Statistical Yearbook',
        'china_stats': 'Population from the Seventh National Population Census, 1 November 2020 (NBS Communiqué No. 3); Hong Kong, Macau and Taiwan as quoted there. Areas as published by each provincial government and statistics office.',
        'china_boundaries': 'Natural Earth 1:50m admin-1 (public domain); Hong Kong, Macau and Taiwan from Natural Earth 1:50m countries',
        'japan_snapshot': 'Japan’s 47 prefectures, numbered by their JIS codes and grouped in the eight regions',
        'japan_stats': 'Population from the 2020 Population Census of Japan, 1 October 2020, final figures (Statistics Bureau of Japan). Areas from the Geospatial Information Authority of Japan as at 1 April 2021 (Japan Statistical Yearbook 2022); Hokkaidō’s includes the southern Kuril Islands.',
        'japan_boundaries': 'Natural Earth 1:10m admin-1 (public domain), simplified; the Amami Islands returned from Okinawa to Kagoshima',
        'kp_snapshot': 'North Korea’s 13 provincial-level units (9 provinces, 1 directly governed city, 3 special cities), numbered within four traditional regions',
        'kp_stats': 'Population from the 2008 Population Census of the DPRK, 1 October 2008 (Central Bureau of Statistics with UNFPA), city and county figures regrouped to today’s units; 702,372 people in military camps are not allocated to provinces. Areas for 2018 from Statistics Korea, Major Statistical Indicators of North Korea 2019; none is published for Kaesong or for North Hwanghae without it.',
        'kp_boundaries': 'OCHA ROAP / WFP county boundaries (2019) via geoBoundaries (CC BY 3.0 IGO), grouped into today’s units: Rason and Kaesong (with Jangphung) from their counties; simplified, and joined to South Korea, China and Russia',
        'kr_snapshot': 'South Korea’s 16 first-level units since the Gwangju–South Jeolla merger of 1 July 2026, grouped in six regions',
        'kr_stats': 'Population from the 2020 Population and Housing Census, 1 November 2020 (Statistics Korea), by the provinces of 2020; Jeonnam-Gwangju = Gwangju + South Jeolla. Areas from the Cadastral Statistics of the Ministry of Land, Infrastructure and Transport, as at 31 December 2024.',
        'kr_boundaries': 'Statistics Korea SGIS administrative-dong boundaries, version of 1 October 2026, via vuski/admdongkor (CC BY 4.0; KOGL Type 1), dissolved into the 16 units and simplified; Dokdo is too small to draw',
        'ru_snapshot': 'Russia’s 83 federal subjects (21 republics, 9 krais, 46 oblasts, 2 federal cities, 1 autonomous oblast, 4 autonomous okrugs), numbered in Rosstat’s order and grouped in the eight federal districts',
        'ru_stats': 'Population from the 2021 All-Russia Population Census, 1 October 2021 (Rosstat), 144,699,673 without Crimea and Sevastopol. Areas from Rosstat, 17,098,246 km² in all. Arkhangelsk and Tyumen oblasts without the autonomous okrugs inside them.',
        'ru_boundaries': 'Natural Earth 1:10m admin-1 (public domain), simplified, and joined to China, North Korea and the neighbouring countries',
        'ru_territory': 'Crimea and Sevastopol, annexed by Russia in 2014, and the Donetsk, Luhansk, Zaporizhzhia and Kherson regions, which Russia claimed in 2022, are drawn as part of Ukraine, as the United Nations recognises them.',
        'proj': ALB, 'vn_area': vn_area, 'circle': [round(circle.x), round(circle.y), round(cr)], 'mist_km': MIST_KM,
        'country_bbox': [round(v) for v in country_box],
        'territory_bbox': [round(v) for v in tb],
        'extent': [math.floor(ex0), math.floor(ey0), math.ceil(ex1 - ex0), math.ceil(ey1 - ey0)],
    })
    for k in ('w', 'h'): D['meta'].pop(k, None)
    D['countries'] = out_countries
    D['borders'] = encode(border_lines)
    D.pop('others', None); D.pop('land', None)

    blob = json.dumps(D, ensure_ascii=False, separators=(',', ':'))
    out = Path(out_path or os.environ.get('MAP_OUT') or INDEX)
    html = out.read_text(encoding='utf-8')
    new, n = re.subn(r'(<script id="vn-data" type="application/json">).*?(</script>)',
                     lambda m: m.group(1) + blob + m.group(2), html, count=1, flags=re.S)
    assert n == 1
    out.write_text(new, encoding='utf-8')
    ca = D['china']['area']
    print(f'China: {ca:,} km² = {ca / vn_area:.1f} × Vietnam ({vn_area:,} km², Atlat)')
    print(f'wrote {len(blob):,} bytes of map data: provinces {sum(len(p["d"]) for p in D["provinces"]):,}, '
          f'China {sum(len(u["d"]) for u in D["china"]["units"]):,} + outline {len(D["china"]["outline"]) + len(D["china"]["outline2"]):,}, '
          f'Japan {sum(len(u["d"]) for u in D["japan"]["units"]):,} + outline {len(D["japan"]["outline"]):,} '
          f'(all Japan {len(json.dumps(D["japan"], ensure_ascii=False, separators=(",", ":")).encode()):,} bytes), '
          f'Russia {len(json.dumps(D["ru"], ensure_ascii=False, separators=(",", ":")).encode()):,} bytes (paths {sum(len(u["d"]) for u in D["ru"]["units"]):,}, outline {len(D["ru"]["outline"]):,}), '
          f'Korea {len(json.dumps([D["kp"], D["kr"]], ensure_ascii=False, separators=(",", ":")).encode()):,} bytes (North {len(json.dumps(D["kp"], ensure_ascii=False, separators=(",", ":")).encode()):,}, South {len(json.dumps(D["kr"], ensure_ascii=False, separators=(",", ":")).encode()):,}), '
          f'countries {sum(len(c["d"]) for c in out_countries):,} ({len(out_countries)}), borders {len(D["borders"]):,} ({len(border_lines)} lines), '
          f'cities {len(D["deco"]["capitals"])} -> {out}')

if __name__ == '__main__':
    if len(sys.argv) not in (4, 5): sys.exit(__doc__)
    main(*sys.argv[1:])
