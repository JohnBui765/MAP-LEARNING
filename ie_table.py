#!/usr/bin/env python3
"""The Republic of Ireland's 26 counties: the data table used by build_ie.py.

Scope. Two approved the 26 traditional counties (21 December 2026). Local government has 31 councils:
Dublin is run by four (Dublin City, Fingal, South Dublin, Dún Laoghaire–Rathdown) and Cork and Galway
each by a city and a county council; the cards say so. Northern Ireland's six counties stay in the
United Kingdom ('gb').

Codes. 'c' is a three-letter code made up in the style of the UK's; the app prefixes the country:
'ieCOR' (Cork). 'reg' is the county's vehicle registration index mark (C, CE, D, KY …), accepted as a
typed answer like the US postal codes.

Order. 'r' is the index (0-3) of the ribbon's four provinces: Leinster, Munster, Connacht, Ulster.
'stt' numbers the 26 counties by province, then alphabetically.

Names. 'en' the English name; 'ga' the Irish name (logainm.ie forms); 'ipa' the English pronunciation
as an Irish or British speaker says it (approximate for Irish-derived names); 'alt' other accepted
answers (old names such as Queen's County, other spellings).

Population. Census 2022 (3 April 2022), CSO, county totals (Dublin, Cork and Galway as sums of their
councils), read from a table that cites the CSO (the CSO's own statistics site could not be reached);
they add up to the published State total, 5,149,139 (asserted).

Towns. 'town' the county town (seat of the county council; Tipperary's council sits in Nenagh and
Clonmel, Clonmel is given), 'largest' the largest town or city where it differs. Positions from
reference knowledge, not checked against a source here (UNSURE lists the doubtful ones).
"""

REGIONS = [
    {'num': '1', 'en': 'Leinster', 'short': 'Leinster', 'ga': 'Laighin', 'ipa': 'ˈlɛnstə', 'vi': 'Leinster'},
    {'num': '2', 'en': 'Munster', 'short': 'Munster', 'ga': 'An Mhumhain', 'ipa': 'ˈmʌnstə', 'vi': 'Munster'},
    {'num': '3', 'en': 'Connacht', 'short': 'Connacht', 'ga': 'Connachta', 'ipa': 'ˈkɒnɔːt', 'vi': 'Connacht'},
    {'num': '4', 'en': 'Ulster', 'short': 'Ulster', 'ga': 'Ulaidh', 'ipa': 'ˈʌlstə', 'vi': 'Ulster'},
]

# c, en, ga, ipa, reg, r, town, largest, lat, lon (of the town), alt, note
IE = [
    ('CAR', 'Carlow', 'Ceatharlach', 'ˈkɑːləʊ', 'CW', 0, 'Carlow', None, 52.8365, -6.9341, [], ''),
    ('DUB', 'Dublin', 'Baile Átha Cliath', 'ˈdʌblɪn', 'D', 0, 'Dublin', None, 53.3498, -6.2603, [],
     'Dublin is the capital of Ireland. Since 1994 the county has had no county council: four councils run it, '
     'Dublin City (592,713 people), Fingal (330,506), South Dublin (301,075) and Dún Laoghaire–Rathdown (233,860).'),
    ('KID', 'Kildare', 'Cill Dara', 'kɪlˈdɛə', 'KE', 0, 'Naas', None, 53.2159, -6.6669, [], ''),
    ('KIK', 'Kilkenny', 'Cill Chainnigh', 'kɪlˈkɛni', 'KK', 0, 'Kilkenny', None, 52.6541, -7.2448, [], ''),
    ('LAO', 'Laois', 'Laois', 'liːʃ', 'LS', 0, 'Portlaoise', None, 53.0344, -7.2998, ['Leix', 'Laoighis', "Queen's County", 'Queens County'],
     'Called Queen’s County until 1922.'),
    ('LOG', 'Longford', 'An Longfort', 'ˈlɒŋfəd', 'LD', 0, 'Longford', None, 53.7276, -7.7932, [], ''),
    ('LOU', 'Louth', 'Lú', 'laʊð', 'LH', 0, 'Dundalk', 'Drogheda', 54.0090, -6.4049, [], 'The smallest county in Ireland.'),
    ('MEA', 'Meath', 'An Mhí', 'miːð', 'MH', 0, 'Navan', None, 53.6528, -6.6814, [], ''),
    ('OFF', 'Offaly', 'Uíbh Fhailí', 'ˈɒfəli', 'OY', 0, 'Tullamore', None, 53.2739, -7.4889, ["King's County", 'Kings County'],
     'Called King’s County until 1922.'),
    ('WES', 'Westmeath', 'An Iarmhí', 'wɛstˈmiːð', 'WH', 0, 'Mullingar', 'Athlone', 53.5259, -7.3381, [], ''),
    ('WEX', 'Wexford', 'Loch Garman', 'ˈwɛksfəd', 'WX', 0, 'Wexford', None, 52.3369, -6.4633, [], ''),
    ('WIC', 'Wicklow', 'Cill Mhantáin', 'ˈwɪkləʊ', 'WW', 0, 'Wicklow', 'Bray', 52.9808, -6.0446, [], ''),
    ('CLA', 'Clare', 'An Clár', 'klɛə', 'CE', 1, 'Ennis', None, 52.8436, -8.9864, [], ''),
    ('COR', 'Cork', 'Corcaigh', 'kɔːk', 'C', 1, 'Cork', None, 51.8985, -8.4756, [],
     'The largest county in Ireland. Two councils run it: Cork City Council and Cork County Council.'),
    ('KER', 'Kerry', 'Ciarraí', 'ˈkɛri', 'KY', 1, 'Tralee', None, 52.2713, -9.6999, [], ''),
    ('LIM', 'Limerick', 'Luimneach', 'ˈlɪmərɪk', 'L', 1, 'Limerick', None, 52.6638, -8.6267, [],
     'Its city and county councils merged in 2014.'),
    ('TIP', 'Tipperary', 'Tiobraid Árann', 'ˌtɪpəˈrɛəri', 'T', 1, 'Clonmel', None, 52.3550, -7.7039, ['Tipp', 'North Tipperary', 'South Tipperary'],
     'North Tipperary and South Tipperary had separate councils until 2014; the county council now sits in Nenagh and Clonmel.'),
    ('WAT', 'Waterford', 'Port Láirge', 'ˈwɔːtəfəd', 'W', 1, 'Waterford', None, 52.2593, -7.1101, [],
     'Its city and county councils merged in 2014.'),
    ('GAL', 'Galway', 'Gaillimh', 'ˈɡɔːlweɪ', 'G', 2, 'Galway', None, 53.2707, -9.0568, [],
     'Two councils run it: Galway City Council and Galway County Council.'),
    ('LEI', 'Leitrim', 'Liatroim', 'ˈliːtrɪm', 'LM', 2, 'Carrick-on-Shannon', None, 53.9469, -8.0900, [], 'The county with the fewest people.'),
    ('MAY', 'Mayo', 'Maigh Eo', 'meɪˈəʊ', 'MO', 2, 'Castlebar', None, 53.8550, -9.2988, [], ''),
    ('ROS', 'Roscommon', 'Ros Comáin', 'rɒsˈkɒmən', 'RN', 2, 'Roscommon', None, 53.6312, -8.1898, [], ''),
    ('SLI', 'Sligo', 'Sligeach', 'ˈslaɪɡəʊ', 'SO', 2, 'Sligo', None, 54.2766, -8.4761, [], ''),
    ('CAV', 'Cavan', 'An Cabhán', 'ˈkævən', 'CN', 3, 'Cavan', None, 53.9908, -7.3606, [], ''),
    ('DON', 'Donegal', 'Dún na nGall', 'ˌdʌnɪˈɡɔːl', 'DL', 3, 'Lifford', 'Letterkenny', 54.8336, -7.4775, ['Tyrconnell'], ''),
    ('MON', 'Monaghan', 'Muineachán', 'ˈmɒnəhən', 'MN', 3, 'Monaghan', None, 54.2492, -6.9683, [], ''),
]

ULSTER_NOTE = 'One of Ulster’s three counties in Ireland; its other six are in Northern Ireland, part of the United Kingdom.'

# Census 2022 (3 April 2022), CSO.
POP = {
    'DUB': 1458154, 'COR': 584156, 'GAL': 277737, 'KID': 247774, 'MEA': 220826, 'LIM': 209536, 'TIP': 167895, 'DON': 167084,
    'WEX': 163919, 'KER': 156458, 'WIC': 155851, 'LOU': 139703, 'MAY': 137970, 'CLA': 127938, 'WAT': 127363, 'KIK': 104160,
    'WES': 96221, 'LAO': 91877, 'OFF': 83150, 'CAV': 81704, 'ROS': 70259, 'SLI': 70198, 'MON': 65288, 'CAR': 61968,
    'LOG': 46751, 'LEI': 35199,
}
STATE_POP = 5149139

# Names in the Tailte Éireann county file (property COUNTY or ENGLISH), upper case, to codes.
SRC_NAME = {u[1].upper(): u[0] for u in IE}
SRC_NAME.update({'LAOIGHIS': 'LAO', 'LAOIS': 'LAO', 'NORTH TIPPERARY': 'TIP', 'SOUTH TIPPERARY': 'TIP', 'DÚN LAOGHAIRE–RATHDOWN': 'DUB',
                 'DUN LAOGHAIRE-RATHDOWN': 'DUB', 'DÚN LAOGHAIRE-RATHDOWN': 'DUB', 'FINGAL': 'DUB', 'SOUTH DUBLIN': 'DUB', 'DUBLIN CITY': 'DUB',
                 'CORK CITY': 'COR', 'CORK COUNTY': 'COR', 'GALWAY CITY': 'GAL', 'GALWAY COUNTY': 'GAL'})

UNSURE = {
    'WES': 'Athlone (22,869 in 2022) and Mullingar (about 22,700) are close in size; part of Athlone lies in Roscommon',
    'LEI': 'Carrick-on-Shannon straddles the Leitrim–Roscommon line',
    'DON': 'Lifford sits on the border with Strabane (Northern Ireland)',
    'ipa': 'pronunciations are from reference knowledge, in a British-style notation',
    'coords': 'town positions are from reference knowledge, not checked against a source here',
}


def units():
    out = []
    order = sorted(IE, key=lambda t: (t[5], t[1]))
    for stt, (c, en, ga, ipa, reg, r, town, largest, lat, lon, alt, note) in enumerate(order, 1):
        if r == 3: note = (note + ' ' if note else '') + ULSTER_NOTE
        out.append({
            'c': c, 'en': en, 'ga': ga, 'ipa': ipa, 'reg': reg, 'vi': None, 'alt': list(alt), 'kind': 'County',
            'cap': town, 'capKind': 'town', 'town': town, 'largest': largest or town, 'capLat': lat, 'capLon': lon,
            'r': r, 'stt': stt, 'pop': POP[c], 'popYear': 2022, 'note': note,
        })
    return out


def regions(us=None):
    us = us or units()
    out = []
    for i, r in enumerate(REGIONS):
        rr = dict(r)
        rr['pop'] = sum(u['pop'] for u in us if u['r'] == i)
        out.append(rr)
    return out


def check():
    us = units()
    assert len(us) == 26 and len({u['c'] for u in us}) == 26 and len({u['reg'] for u in us}) == 26
    assert set(POP) == {u['c'] for u in us}
    assert [sum(1 for u in us if u['r'] == i) for i in range(4)] == [12, 6, 5, 3]
    assert sum(POP.values()) == STATE_POP, sum(POP.values())
    for u in us:
        assert 51.4 < u['capLat'] < 55.4 and -10.5 < u['capLon'] < -6.0, u['c']
    return us


if __name__ == '__main__':
    us = check()
    print(f'Ireland: {len(us)} counties, population {sum(u["pop"] for u in us):,}')
