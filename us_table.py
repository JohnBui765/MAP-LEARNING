#!/usr/bin/env python3
"""The United States' 50 states and the District of Columbia: the data table used by build_us.py.

Scope. The 50 states and the District of Columbia (51 units). Puerto Rico and the other
territories are not units here; the map draws them grey.

Codes. 'c' is the two-digit FIPS state code (ANSI INCITS 38), '11' for DC; the app prefixes the
country: 'us06' (California). 'usps' is the USPS two-letter postal code, which the app also accepts
when an answer is typed.

Order. 'r' is the index (0-8) of the Census Bureau division, in the Census Bureau's own order
(New England ... Pacific). 'stt' numbers the 51 units in the app's order: by division in that
order, then alphabetically by English name within the division (DC sorts as "District of Columbia").

Names. 'en' the usual English name; 'alt' other accepted answers (USPS code, the traditional
abbreviation, other forms); 'vi' a Vietnamese name only where one is really established in
Vietnamese writing (school geography for Alaska and Hawaii; the old Sino-Vietnamese names of New
York and Washington); otherwise None and the app shows the English name. See UNSURE.

Population. 2020 Census resident population, 1 April 2020 (U.S. Census Bureau, 2020 Census
Apportionment Results, Table 2 "Resident Population for the 50 States, the District of Columbia,
and Puerto Rico", 26 April 2021), as republished in full by the Maryland Department of Planning
(planning.maryland.gov/MSDC/Documents/Census/Census2020/resident-population.pdf); census.gov's own
files could not be downloaded from here. check() asserts the 51 add up to 331,449,281.

Area (km²). U.S. Census Bureau, "State Area Measurements and Internal Point Coordinates" (2010
Census; census.gov/geographies/reference-files/2010/geo/state-area.html), read directly from
census.gov. 'area' = total area (land + inland, coastal, Great Lakes and territorial water), 'land' =
land area. The table's km² figures are rounded state by state, so the 51 add up to AREA_SUM /
LAND_SUM, a few km² off the published United States totals (AREA_TOTAL 9,833,517 km², LAND_TOTAL
9,147,593 km²); check() asserts the residual is under 10 km² and the app shows the published totals.
These are still the Census Bureau's current published state measurements (no 2020 table exists).

Capitals. capLat/capLon are the positions of the capitol buildings or city centres, to about 0.01°,
written from general reference knowledge and not checked against a gazetteer here; build_us.py
checks that each lies inside its drawn state.
Largest city: by 2020 Census population of incorporated places (Honolulu: the urban Honolulu CDP).
Admission: the year each state joined the Union; the original 13 the year they ratified the
Constitution; 'order' the conventional admission order (North Dakota 39th and South Dakota 40th,
admitted the same day, by alphabet).
"""

# The nine Census Bureau divisions, in the Census Bureau's order.
REGIONS = [
    {'num': '1', 'en': 'New England', 'short': 'New England', 'region': 'Northeast', 'vi': 'New England',
     'note': 'The six northeastern states settled first by the English Puritans.'},
    {'num': '2', 'en': 'Middle Atlantic', 'short': 'Mid-Atlantic', 'region': 'Northeast', 'vi': 'Trung Đại Tây Dương',
     'note': 'New York, New Jersey and Pennsylvania, around the great ports of New York and Philadelphia.'},
    {'num': '3', 'en': 'East North Central', 'short': 'E. North Central', 'region': 'Midwest', 'vi': 'Đông Bắc Trung Bộ',
     'note': 'The Great Lakes states of the old industrial Midwest.'},
    {'num': '4', 'en': 'West North Central', 'short': 'W. North Central', 'region': 'Midwest', 'vi': 'Tây Bắc Trung Bộ',
     'note': 'The farm states of the Great Plains and the upper Mississippi.'},
    {'num': '5', 'en': 'South Atlantic', 'short': 'South Atlantic', 'region': 'South', 'vi': 'Nam Đại Tây Dương',
     'note': 'The Atlantic coast from Delaware to Florida, with the national capital.'},
    {'num': '6', 'en': 'East South Central', 'short': 'E. South Central', 'region': 'South', 'vi': 'Đông Nam Trung Bộ',
     'note': 'The inland South between the Appalachians and the Mississippi.'},
    {'num': '7', 'en': 'West South Central', 'short': 'W. South Central', 'region': 'South', 'vi': 'Tây Nam Trung Bộ',
     'note': 'Texas and its neighbours west of the lower Mississippi.'},
    {'num': '8', 'en': 'Mountain', 'short': 'Mountain', 'region': 'West', 'vi': 'Miền núi',
     'note': 'The Rocky Mountain and desert states, the most thinly peopled division.'},
    {'num': '9', 'en': 'Pacific', 'short': 'Pacific', 'region': 'West', 'vi': 'Thái Bình Dương',
     'note': 'The Pacific coast states, with Alaska and Hawaii.'},
]

# (fips, usps, English, abbreviation(s), type, capital, capLat, capLon, largest city, division index,
#  admitted, order, vi, extra alt names, note)
US = [
    ('09', 'CT', 'Connecticut', ['Conn.'], 'state', 'Hartford', 41.7637, -72.6825, 'Bridgeport', 0, 1788, 5, None, [], None),
    ('23', 'ME', 'Maine', ['Me.'], 'state', 'Augusta', 44.3072, -69.7817, 'Portland', 0, 1820, 23, None, [], 'Part of Massachusetts until 1820.'),
    ('25', 'MA', 'Massachusetts', ['Mass.'], 'commonwealth', 'Boston', 42.3582, -71.0637, 'Boston', 0, 1788, 6, None, [], None),
    ('33', 'NH', 'New Hampshire', ['N.H.'], 'state', 'Concord', 43.2067, -71.5381, 'Manchester', 0, 1788, 9, None, [], None),
    ('44', 'RI', 'Rhode Island', ['R.I.'], 'state', 'Providence', 41.8309, -71.4148, 'Providence', 0, 1790, 13, None, [], 'The smallest state by area.'),
    ('50', 'VT', 'Vermont', ['Vt.'], 'state', 'Montpelier', 44.2624, -72.5806, 'Burlington', 0, 1791, 14, None, [], None),
    ('34', 'NJ', 'New Jersey', ['N.J.'], 'state', 'Trenton', 40.2206, -74.7700, 'Newark', 1, 1787, 3, None, [], 'The most densely populated state.'),
    ('36', 'NY', 'New York', ['N.Y.'], 'state', 'Albany', 42.6526, -73.7572, 'New York City', 1, 1788, 11, 'Nữu Ước', ['New York State'], None),
    ('42', 'PA', 'Pennsylvania', ['Pa.', 'Penn.'], 'commonwealth', 'Harrisburg', 40.2645, -76.8836, 'Philadelphia', 1, 1787, 2, None, [], None),
    ('17', 'IL', 'Illinois', ['Ill.'], 'state', 'Springfield', 39.7983, -89.6544, 'Chicago', 2, 1818, 21, None, [], None),
    ('18', 'IN', 'Indiana', ['Ind.'], 'state', 'Indianapolis', 39.7684, -86.1627, 'Indianapolis', 2, 1816, 19, None, [], None),
    ('26', 'MI', 'Michigan', ['Mich.'], 'state', 'Lansing', 42.7335, -84.5555, 'Detroit', 2, 1837, 26, None, [], 'Two peninsulas; the map shows its land only, without its share of the Great Lakes.'),
    ('39', 'OH', 'Ohio', [], 'state', 'Columbus', 39.9612, -82.9988, 'Columbus', 2, 1803, 17, None, [], None),
    ('55', 'WI', 'Wisconsin', ['Wis.', 'Wisc.'], 'state', 'Madison', 43.0747, -89.3841, 'Milwaukee', 2, 1848, 30, None, [], None),
    ('19', 'IA', 'Iowa', [], 'state', 'Des Moines', 41.5911, -93.6037, 'Des Moines', 3, 1846, 29, None, [], None),
    ('20', 'KS', 'Kansas', ['Kan.', 'Kans.'], 'state', 'Topeka', 39.0483, -95.6780, 'Wichita', 3, 1861, 34, None, [], None),
    ('27', 'MN', 'Minnesota', ['Minn.'], 'state', 'Saint Paul', 44.9551, -93.1022, 'Minneapolis', 3, 1858, 32, None, [], None),
    ('29', 'MO', 'Missouri', ['Mo.'], 'state', 'Jefferson City', 38.5791, -92.1729, 'Kansas City', 3, 1821, 24, None, [], None),
    ('31', 'NE', 'Nebraska', ['Neb.', 'Nebr.'], 'state', 'Lincoln', 40.8081, -96.6997, 'Omaha', 3, 1867, 37, None, [], 'The only state with a one-house legislature.'),
    ('38', 'ND', 'North Dakota', ['N.D.', 'N. Dak.'], 'state', 'Bismarck', 46.8208, -100.7827, 'Fargo', 3, 1889, 39, None, [], None),
    ('46', 'SD', 'South Dakota', ['S.D.', 'S. Dak.'], 'state', 'Pierre', 44.3672, -100.3464, 'Sioux Falls', 3, 1889, 40, None, [], None),
    ('10', 'DE', 'Delaware', ['Del.'], 'state', 'Dover', 39.1572, -75.5197, 'Wilmington', 4, 1787, 1, None, [], 'The First State: the first to ratify the Constitution.'),
    ('11', 'DC', 'District of Columbia', [], 'district', 'Washington', 38.8899, -77.0091, 'Washington', 4, None, None, 'Hoa Thịnh Đốn',
     ['Washington, D.C.', 'Washington D.C.', 'Washington DC', 'D.C.'], 'The national capital: a federal district, not a state.'),
    ('12', 'FL', 'Florida', ['Fla.'], 'state', 'Tallahassee', 30.4381, -84.2816, 'Jacksonville', 4, 1845, 27, None, [], None),
    ('13', 'GA', 'Georgia', ['Ga.'], 'state', 'Atlanta', 33.7490, -84.3880, 'Atlanta', 4, 1788, 4, None, [], None),
    ('24', 'MD', 'Maryland', ['Md.'], 'state', 'Annapolis', 38.9786, -76.4908, 'Baltimore', 4, 1788, 7, None, [], None),
    ('37', 'NC', 'North Carolina', ['N.C.'], 'state', 'Raleigh', 35.7804, -78.6391, 'Charlotte', 4, 1789, 12, None, [], None),
    ('45', 'SC', 'South Carolina', ['S.C.'], 'state', 'Columbia', 34.0004, -81.0331, 'Charleston', 4, 1788, 8, None, [], None),
    ('51', 'VA', 'Virginia', ['Va.'], 'commonwealth', 'Richmond', 37.5385, -77.4343, 'Virginia Beach', 4, 1788, 10, None, [], None),
    ('54', 'WV', 'West Virginia', ['W.Va.', 'W. Va.'], 'state', 'Charleston', 38.3363, -81.6122, 'Charleston', 4, 1863, 35, None, [], 'Split from Virginia during the Civil War.'),
    ('01', 'AL', 'Alabama', ['Ala.'], 'state', 'Montgomery', 32.3777, -86.3006, 'Huntsville', 5, 1819, 22, None, [], None),
    ('21', 'KY', 'Kentucky', ['Ky.'], 'commonwealth', 'Frankfort', 38.1867, -84.8753, 'Louisville', 5, 1792, 15, None, [], None),
    ('28', 'MS', 'Mississippi', ['Miss.'], 'state', 'Jackson', 32.3033, -90.1821, 'Jackson', 5, 1817, 20, None, [], None),
    ('47', 'TN', 'Tennessee', ['Tenn.'], 'state', 'Nashville', 36.1659, -86.7844, 'Nashville', 5, 1796, 16, None, [], None),
    ('05', 'AR', 'Arkansas', ['Ark.'], 'state', 'Little Rock', 34.7469, -92.2896, 'Little Rock', 6, 1836, 25, None, [], None),
    ('22', 'LA', 'Louisiana', ['La.'], 'state', 'Baton Rouge', 30.4571, -91.1874, 'New Orleans', 6, 1812, 18, None, [], 'Divided into parishes, not counties.'),
    ('40', 'OK', 'Oklahoma', ['Okla.'], 'state', 'Oklahoma City', 35.4922, -97.5034, 'Oklahoma City', 6, 1907, 46, None, [], None),
    ('48', 'TX', 'Texas', ['Tex.'], 'state', 'Austin', 30.2747, -97.7404, 'Houston', 6, 1845, 28, None, [], 'The largest of the lower 48 states.'),
    ('04', 'AZ', 'Arizona', ['Ariz.'], 'state', 'Phoenix', 33.4482, -112.0970, 'Phoenix', 7, 1912, 48, None, [], None),
    ('08', 'CO', 'Colorado', ['Colo.'], 'state', 'Denver', 39.7393, -104.9848, 'Denver', 7, 1876, 38, None, [], None),
    ('16', 'ID', 'Idaho', [], 'state', 'Boise', 43.6178, -116.1997, 'Boise', 7, 1890, 43, None, [], None),
    ('30', 'MT', 'Montana', ['Mont.'], 'state', 'Helena', 46.5857, -112.0184, 'Billings', 7, 1889, 41, None, [], None),
    ('32', 'NV', 'Nevada', ['Nev.'], 'state', 'Carson City', 39.1638, -119.7664, 'Las Vegas', 7, 1864, 36, None, [], None),
    ('35', 'NM', 'New Mexico', ['N.M.', 'N. Mex.'], 'state', 'Santa Fe', 35.6824, -105.9397, 'Albuquerque', 7, 1912, 47, None, [], None),
    ('49', 'UT', 'Utah', [], 'state', 'Salt Lake City', 40.7774, -111.8882, 'Salt Lake City', 7, 1896, 45, None, [], None),
    ('56', 'WY', 'Wyoming', ['Wyo.'], 'state', 'Cheyenne', 41.1400, -104.8202, 'Cheyenne', 7, 1890, 44, None, [], 'The least populous state.'),
    ('02', 'AK', 'Alaska', [], 'state', 'Juneau', 58.3019, -134.4197, 'Anchorage', 8, 1959, 49, 'A-la-xca', [], 'The largest state; bought from Russia in 1867.'),
    ('06', 'CA', 'California', ['Calif.', 'Cal.'], 'state', 'Sacramento', 38.5767, -121.4934, 'Los Angeles', 8, 1850, 31, None, [], 'The most populous state.'),
    ('15', 'HI', 'Hawaii', [], 'state', 'Honolulu', 21.3074, -157.8574, 'Honolulu', 8, 1959, 50, 'Ha-oai', ["Hawai'i", 'Hạ Uy Di'], 'The only state made up entirely of islands.'),
    ('41', 'OR', 'Oregon', ['Ore.', 'Oreg.'], 'state', 'Salem', 44.9386, -123.0302, 'Portland', 8, 1859, 33, None, [], None),
    ('53', 'WA', 'Washington', ['Wash.', 'Washington State'], 'state', 'Olympia', 47.0358, -122.9050, 'Seattle', 8, 1889, 42, None, [], None),
]

# 2020 Census resident population (see the docstring).
POP_2020 = {
    'AL': 5024279, 'AK': 733391, 'AZ': 7151502, 'AR': 3011524, 'CA': 39538223, 'CO': 5773714, 'CT': 3605944,
    'DE': 989948, 'DC': 689545, 'FL': 21538187, 'GA': 10711908, 'HI': 1455271, 'ID': 1839106, 'IL': 12812508,
    'IN': 6785528, 'IA': 3190369, 'KS': 2937880, 'KY': 4505836, 'LA': 4657757, 'ME': 1362359, 'MD': 6177224,
    'MA': 7029917, 'MI': 10077331, 'MN': 5706494, 'MS': 2961279, 'MO': 6154913, 'MT': 1084225, 'NE': 1961504,
    'NV': 3104614, 'NH': 1377529, 'NJ': 9288994, 'NM': 2117522, 'NY': 20201249, 'NC': 10439388, 'ND': 779094,
    'OH': 11799448, 'OK': 3959353, 'OR': 4237256, 'PA': 13002700, 'RI': 1097379, 'SC': 5118425, 'SD': 886667,
    'TN': 6910840, 'TX': 29145505, 'UT': 3271616, 'VT': 643077, 'VA': 8631393, 'WA': 7705281, 'WV': 1793716,
    'WI': 5893718, 'WY': 576851,
}
POP_TOTAL = 331449281

# Census Bureau State Area Measurements (2010): (total area km², land area km²).
AREA = {
    'AL': (135767, 131171), 'AK': (1723337, 1477953), 'AZ': (295234, 294207), 'AR': (137732, 134771),
    'CA': (423967, 403466), 'CO': (269601, 268431), 'CT': (14357, 12542), 'DE': (6446, 5047), 'DC': (177, 158),
    'FL': (170312, 138887), 'GA': (153910, 148959), 'HI': (28313, 16635), 'ID': (216443, 214045),
    'IL': (149995, 143793), 'IN': (94326, 92789), 'IA': (145746, 144669), 'KS': (213100, 211754),
    'KY': (104656, 102269), 'LA': (135659, 111898), 'ME': (91633, 79883), 'MD': (32131, 25142),
    'MA': (27336, 20202), 'MI': (250487, 146435), 'MN': (225163, 206232), 'MS': (125438, 121531),
    'MO': (180540, 178040), 'MT': (380831, 376962), 'NE': (200330, 198974), 'NV': (286380, 284332),
    'NH': (24214, 23187), 'NJ': (22591, 19047), 'NM': (314917, 314161), 'NY': (141297, 122057),
    'NC': (139391, 125920), 'ND': (183108, 178711), 'OH': (116098, 105829), 'OK': (181037, 177660),
    'OR': (254799, 248608), 'PA': (119280, 115883), 'RI': (4001, 2678), 'SC': (82933, 77857),
    'SD': (199729, 196350), 'TN': (109153, 106798), 'TX': (695662, 676587), 'UT': (219882, 212818),
    'VT': (24906, 23871), 'VA': (110787, 102279), 'WA': (184661, 172119), 'WV': (62756, 62259),
    'WI': (169635, 140268), 'WY': (253335, 251470),
}
AREA_TOTAL = 9833517          # published total area, 50 states + DC (km²)
LAND_TOTAL = 9147593          # published land area, 50 states + DC (km²)
AREA_SUM = sum(a for a, _ in AREA.values())
LAND_SUM = sum(l for _, l in AREA.values())

# What could not be verified from here, or is a judgement call.
UNSURE = {
    'capitals': 'capLat/capLon written from general reference knowledge (about 0.01°), not checked against a gazetteer; build_us.py only checks that each lies inside its drawn state.',
    'largest': 'largest cities from memory of the 2020 Census place counts (close calls: Huntsville over Birmingham AL, Charleston over Columbia SC, Nashville over Memphis TN, Charleston over Huntington WV); not re-checked against census.gov here.',
    'admitted': 'admission years and order from general reference knowledge, not checked against a source here.',
    'vi:AK': "'A-la-xca' is the transliteration of Vietnamese school geography (Địa lí 11); spelling not checked against the current textbook.",
    'vi:HI': "'Ha-oai' (school geography) chosen over the old Sino-Vietnamese 'Hạ Uy Di', which is kept as an accepted answer; both are rare in today's press, which writes 'Hawaii'.",
    'vi:NY': "'Nữu Ước' is the old Sino-Vietnamese name, established historically but little used today ('New York').",
    'vi:DC': "'Hoa Thịnh Đốn' names the city of Washington; used for the District here.",
    'vi:not included': "Left out as not clearly established: 'Ca-li' / 'Ca-li-phoóc-ni-a' (California), 'Tếch-dát' (Texas), 'Phlo-ri-đa' (Florida), 'Cựu Kim Sơn' (San Francisco, a city).",
    'regions:vi': 'Vietnamese renderings of the nine division names are my own translations, not an established usage.',
    'area': 'state km² figures are the Census Bureau table rounded state by state; their sums differ from the published totals by a few km² (see AREA_SUM / LAND_SUM).',
}


def units():
    out = []
    for stt, (c, usps, en, abbr, kind, cap, lat, lon, largest, r, adm, order, vi, alt2, note) in enumerate(US, 1):
        area, land = AREA[usps]
        alt = [usps] + list(abbr) + list(alt2)
        out.append({
            'c': c, 'usps': usps, 'en': en, 'vi': vi, 'alt': alt, 'type': kind,
            'cap': cap, 'capEn': cap, 'capLat': lat, 'capLon': lon, 'largest': largest,
            'r': r, 'stt': stt, 'pop': POP_2020[usps], 'popYear': 2020, 'area': area, 'land': land,
            'admitted': adm, 'order': order, 'note': note,
        })
    return out


def regions():
    us = units()
    out = []
    for i, r in enumerate(REGIONS):
        rr = dict(r)
        mine = [u for u in us if u['r'] == i]
        rr['pop'] = sum(u['pop'] for u in mine)
        rr['area'] = sum(u['area'] for u in mine)
        out.append(rr)
    return out


def check():
    us = units()
    assert len(us) == 51 and len({u['c'] for u in us}) == 51 and len({u['usps'] for u in us}) == 51
    assert set(POP_2020) == set(AREA) == {u['usps'] for u in us}
    assert sum(u['pop'] for u in us) == POP_TOTAL, sum(u['pop'] for u in us)
    assert abs(AREA_SUM - AREA_TOTAL) < 10 and abs(LAND_SUM - LAND_TOTAL) < 10, (AREA_SUM, LAND_SUM)
    rs = [u['r'] for u in us]
    assert rs == sorted(rs) and [rs.count(i) for i in range(9)] == [6, 3, 5, 7, 9, 4, 4, 8, 5]
    for i in range(9):          # alphabetical within each division
        names = [u['en'] for u in us if u['r'] == i]
        assert names == sorted(names), names
    assert sorted(u['order'] for u in us if u['order']) == list(range(1, 51))
    assert [u['type'] for u in us].count('commonwealth') == 4 and [u['type'] for u in us].count('district') == 1
    for u in us:
        assert u['land'] <= u['area'] and u['en'].isascii()
        assert 18 < u['capLat'] < 72 and -180 < u['capLon'] < -66, u['c']
        assert (u['admitted'] is None) == (u['c'] == '11')
    # the original 13 ratified 1787-1790; order follows the year
    for a in us:
        for b in us:
            if a['order'] and b['order'] and a['order'] < b['order']: assert a['admitted'] <= b['admitted'], (a['en'], b['en'])
    regs = regions()
    assert sum(r['pop'] for r in regs) == POP_TOTAL
    return us


if __name__ == '__main__':
    us = check()
    print(f'United States: {len(us)} units, 2020 census population {POP_TOTAL:,}; area: table sum {AREA_SUM:,} km² '
          f'(published {AREA_TOTAL:,}), land {LAND_SUM:,} km² (published {LAND_TOTAL:,})')
