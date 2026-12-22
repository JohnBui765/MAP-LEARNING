#!/usr/bin/env python3
"""The United Kingdom's 93 counties: the data table used by build_uk.py.

Scope. Two approved counties for all four nations (20 December 2026):
  England    47 ceremonial counties (lieutenancy areas), with the City of London folded into
             Greater London (it is a ceremonial county of its own, 2.9 km², too small to tap);
  Wales       8 preserved counties (in their 2003 form, which follows whole principal areas);
  Scotland   32 council areas;
  N. Ireland  6 counties.
The assessment that Two approved said 94; with the City of London folded in, the count is 93.

Codes. 'c' is a three-letter code (ISO 3166-2:GB where one exists, otherwise made up in the same
style); the app prefixes the country: 'gbKEN' (Kent).

Order. 'r' is the index (0-11) of the ribbon's twelve regions: England's nine ONS regions in the
ONS order, then Wales, Scotland and Northern Ireland. A county that straddles two English regions
goes where most of its people live (North Yorkshire: Yorkshire and the Humber, though Middlesbrough,
Redcar and Cleveland and part of Stockton are in the North East; Lincolnshire: East Midlands, though
North and North East Lincolnshire are in Yorkshire and the Humber). 'stt' numbers the 93 units by
region, then alphabetically by English name.

Members. 'lads' lists the ONS local authority districts (December 2023 codes) that make up each
county. Stockton-on-Tees (E06000004) is split by the River Tees: its six wards south of the river
(SOUTH_OF_TEES) belong to North Yorkshire, the rest to County Durham. Northern Ireland's six
counties come from OSNI's county boundaries.

Names. 'en' the usual English name; 'ipa' its pronunciation in Standard Southern British English
(Scottish names as an English speaker says them; Gaelic and Irish ones in an approximate English
rendering); 'alt' other accepted answers: old abbreviations (Hants, Glos, Oxon, Salop), the
Welsh, Scottish Gaelic, Irish and Cornish names, and other usual forms. 'vi' a Vietnamese name only
where one is established (none for a county except Greater London, Đại Luân Đôn).

Population. Census 2021 (21 March 2021) for England, Wales and Northern Ireland; Scotland's Census
2022 (20 March 2022) for the council areas. England's and Wales's counties are sums of their local
authorities' census figures (Stockton split by its wards' figures), read from tables that cite the
ONS (citypopulation.de), because ons.gov.uk and nomisweb.co.uk could not be reached from here;
Scotland's from a copy of NRS's council area table; Northern Ireland's from NISRA's own Census 2021
table builder, county geography. They add up to within a few people of the published nation
totals (POP_CHECK).

Places. 'town' is the county town or administrative centre (None where the county has none inside
it, as for the metropolitan counties, Greater London, Mid Glamorgan and Aberdeenshire), 'largest'
the largest town or city; townLat/townLon place the dot (the town, else the largest place), to
about 0.01°, from general reference knowledge, not checked against a gazetteer here; build_uk.py
checks that each lies inside its county.
"""

REGIONS = [
    {'num': '1', 'en': 'North East', 'short': 'North East', 'nation': 'England', 'vi': 'Đông Bắc nước Anh'},
    {'num': '2', 'en': 'North West', 'short': 'North West', 'nation': 'England', 'vi': 'Tây Bắc nước Anh'},
    {'num': '3', 'en': 'Yorkshire and the Humber', 'short': 'Yorkshire', 'nation': 'England', 'vi': 'Yorkshire và Humber'},
    {'num': '4', 'en': 'East Midlands', 'short': 'E. Midlands', 'nation': 'England', 'vi': 'Đông Midlands'},
    {'num': '5', 'en': 'West Midlands', 'short': 'W. Midlands', 'nation': 'England', 'vi': 'Tây Midlands'},
    {'num': '6', 'en': 'East of England', 'short': 'East', 'nation': 'England', 'vi': 'Miền Đông nước Anh'},
    {'num': '7', 'en': 'London', 'short': 'London', 'nation': 'England', 'vi': 'Luân Đôn'},
    {'num': '8', 'en': 'South East', 'short': 'South East', 'nation': 'England', 'vi': 'Đông Nam nước Anh'},
    {'num': '9', 'en': 'South West', 'short': 'South West', 'nation': 'England', 'vi': 'Tây Nam nước Anh'},
    {'num': '10', 'en': 'Wales', 'short': 'Wales', 'nation': 'Wales', 'vi': 'Xứ Wales'},
    {'num': '11', 'en': 'Scotland', 'short': 'Scotland', 'nation': 'Scotland', 'vi': 'Scotland (Xcốt-len)'},
    {'num': '12', 'en': 'Northern Ireland', 'short': 'N. Ireland', 'nation': 'Northern Ireland', 'vi': 'Bắc Ireland (Bắc Ai-len)'},
]
NATION_VI = {'England': 'Anh', 'Wales': 'Xứ Wales', 'Scotland': 'Scotland', 'Northern Ireland': 'Bắc Ireland'}

SOUTH_OF_TEES = ['Ingleby Barwick East', 'Ingleby Barwick West', 'Mandale and Victoria', 'Stainsby Hill', 'Village', 'Yarm']

# (code, English, IPA, kind, region index, county town, largest place, lat, lon of the dot,
#  alternative answers, LAD23CD members (None for NI), note)
E = 'Ceremonial county'
M = 'Metropolitan county'
W = 'Preserved county'
S = 'Council area'
N = 'County'
UK = [
    # 1 North East
    ('DUR', 'County Durham', 'ˌkaʊnti ˈdʌrəm', E, 0, 'Durham', 'Darlington', 54.776, -1.575, ['Durham', 'Co Durham', 'Co. Durham'],
     ['E06000047', 'E06000005', 'E06000001', 'E06000004'], 'Includes Stockton-on-Tees north of the River Tees.'),
    ('NBL', 'Northumberland', 'nɔːˈθʌmbələnd', E, 0, 'Morpeth', 'Blyth', 55.168, -1.689, ['Northd', 'Northumb', 'Northumbs'],
     ['E06000057'], ''),
    ('TWR', 'Tyne and Wear', 'ˌtaɪn ən ˈwɪə', M, 0, None, 'Newcastle upon Tyne', 54.973, -1.614, ['Tyne & Wear', 'T&W'],
     ['E08000021', 'E08000022', 'E08000023', 'E08000024', 'E08000037'], ''),
    # 2 North West
    ('CHS', 'Cheshire', 'ˈtʃeʃə', E, 1, 'Chester', 'Warrington', 53.190, -2.890, ['Ches', 'Chesh'],
     ['E06000049', 'E06000050', 'E06000006', 'E06000007'], ''),
    ('CMA', 'Cumbria', 'ˈkʌmbriə', E, 1, 'Carlisle', 'Carlisle', 54.892, -2.932, ['Cumb'],
     ['E06000063', 'E06000064'], ''),
    ('GTM', 'Greater Manchester', 'ˌɡreɪtə ˈmæntʃɪstə', M, 1, None, 'Manchester', 53.480, -2.243, ['Gtr Manchester', 'Manchester'],
     ['E08000001', 'E08000002', 'E08000003', 'E08000004', 'E08000005', 'E08000006', 'E08000007', 'E08000008', 'E08000009', 'E08000010'], ''),
    ('LAN', 'Lancashire', 'ˈlæŋkəʃə', E, 1, 'Preston', 'Preston', 53.759, -2.699, ['Lancs'],
     ['E07000117', 'E07000118', 'E07000119', 'E07000120', 'E07000121', 'E07000122', 'E07000123', 'E07000124', 'E07000125',
      'E07000126', 'E07000127', 'E07000128', 'E06000008', 'E06000009'], 'Lancaster is the historic county town; the county council sits in Preston.'),
    ('MSY', 'Merseyside', 'ˈmɜːzisaɪd', M, 1, None, 'Liverpool', 53.408, -2.991, [],
     ['E08000011', 'E08000012', 'E08000013', 'E08000014', 'E08000015'], ''),
    # 3 Yorkshire and the Humber
    ('ERY', 'East Riding of Yorkshire', 'ˌiːst ˈraɪdɪŋ əv ˈjɔːkʃə', E, 2, 'Beverley', 'Kingston upon Hull', 53.842, -0.435,
     ['East Riding', 'E Yorks', 'East Yorkshire', 'ER Yorks'], ['E06000011', 'E06000010'], ''),
    ('NYK', 'North Yorkshire', 'ˌnɔːθ ˈjɔːkʃə', E, 2, 'Northallerton', 'York', 54.339, -1.433, ['N Yorks', 'North Yorks'],
     ['E06000065', 'E06000014', 'E06000002', 'E06000003', 'E06000004'],
     'The largest ceremonial county in England. It includes Middlesbrough, Redcar and Cleveland and Stockton-on-Tees south of the River Tees, which belong to the North East region.'),
    ('SYK', 'South Yorkshire', 'ˌsaʊθ ˈjɔːkʃə', M, 2, None, 'Sheffield', 53.381, -1.470, ['S Yorks', 'South Yorks'],
     ['E08000016', 'E08000017', 'E08000018', 'E08000019'], ''),
    ('WYK', 'West Yorkshire', 'ˌwest ˈjɔːkʃə', M, 2, None, 'Leeds', 53.797, -1.546, ['W Yorks', 'West Yorks'],
     ['E08000032', 'E08000033', 'E08000034', 'E08000035', 'E08000036'], ''),
    # 4 East Midlands
    ('DBY', 'Derbyshire', 'ˈdɑːbiʃə', E, 3, 'Matlock', 'Derby', 53.138, -1.555, ['Derbys'],
     ['E07000032', 'E07000033', 'E07000034', 'E07000035', 'E07000036', 'E07000037', 'E07000038', 'E07000039', 'E06000015'],
     'Derby is the historic county town; the county council sits in Matlock.'),
    ('LEC', 'Leicestershire', 'ˈlestəʃə', E, 3, 'Leicester', 'Leicester', 52.636, -1.133, ['Leics'],
     ['E07000129', 'E07000130', 'E07000131', 'E07000132', 'E07000133', 'E07000134', 'E07000135', 'E06000016'], ''),
    ('LIN', 'Lincolnshire', 'ˈlɪŋkənʃə', E, 3, 'Lincoln', 'Lincoln', 53.234, -0.538, ['Lincs'],
     ['E07000136', 'E07000137', 'E07000138', 'E07000139', 'E07000140', 'E07000141', 'E07000142', 'E06000012', 'E06000013'],
     'Includes North and North East Lincolnshire, which belong to the Yorkshire and the Humber region.'),
    ('NTH', 'Northamptonshire', 'nɔːˈθæmptənʃə', E, 3, 'Northampton', 'Northampton', 52.237, -0.894, ['Northants'],
     ['E06000061', 'E06000062'], ''),
    ('NTT', 'Nottinghamshire', 'ˈnɒtɪŋəmʃə', E, 3, 'Nottingham', 'Nottingham', 52.954, -1.150, ['Notts'],
     ['E07000170', 'E07000171', 'E07000172', 'E07000173', 'E07000174', 'E07000175', 'E07000176', 'E06000018'], ''),
    ('RUT', 'Rutland', 'ˈrʌtlənd', E, 3, 'Oakham', 'Oakham', 52.670, -0.727, ['Rut'], ['E06000017'],
     'The smallest historic county of England.'),
    # 5 West Midlands
    ('HEF', 'Herefordshire', 'ˈherɪfədʃə', E, 4, 'Hereford', 'Hereford', 52.056, -2.716, ['Herefs'], ['E06000019'], ''),
    ('SHR', 'Shropshire', 'ˈʃrɒpʃə', E, 4, 'Shrewsbury', 'Telford', 52.708, -2.754, ['Salop', 'Shrops'], ['E06000051', 'E06000020'], ''),
    ('STS', 'Staffordshire', 'ˈstæfədʃə', E, 4, 'Stafford', 'Stoke-on-Trent', 52.806, -2.117, ['Staffs'],
     ['E07000192', 'E07000193', 'E07000194', 'E07000195', 'E07000196', 'E07000197', 'E07000198', 'E07000199', 'E06000021'], ''),
    ('WAR', 'Warwickshire', 'ˈwɒrɪkʃə', E, 4, 'Warwick', 'Nuneaton', 52.282, -1.585, ['Warks', 'Warwicks'],
     ['E07000218', 'E07000219', 'E07000220', 'E07000221', 'E07000222'], ''),
    ('WMD', 'West Midlands', 'ˌwest ˈmɪdləndz', M, 4, None, 'Birmingham', 52.480, -1.903, ['W Midlands'],
     ['E08000025', 'E08000026', 'E08000027', 'E08000028', 'E08000029', 'E08000030', 'E08000031'],
     'The county shares its name with the wider West Midlands region.'),
    ('WOR', 'Worcestershire', 'ˈwʊstəʃə', E, 4, 'Worcester', 'Worcester', 52.193, -2.221, ['Worcs'],
     ['E07000234', 'E07000235', 'E07000236', 'E07000237', 'E07000238', 'E07000239'], ''),
    # 6 East of England
    ('BDF', 'Bedfordshire', 'ˈbedfədʃə', E, 5, 'Bedford', 'Luton', 52.136, -0.467, ['Beds'], ['E06000055', 'E06000056', 'E06000032'], ''),
    ('CAM', 'Cambridgeshire', 'ˈkeɪmbrɪdʒʃə', E, 5, 'Cambridge', 'Peterborough', 52.205, 0.122, ['Cambs'],
     ['E07000008', 'E07000009', 'E07000010', 'E07000011', 'E07000012', 'E06000031'], ''),
    ('ESS', 'Essex', 'ˈesɪks', E, 5, 'Chelmsford', 'Southend-on-Sea', 51.736, 0.469, ['Ess'],
     ['E07000066', 'E07000067', 'E07000068', 'E07000069', 'E07000070', 'E07000071', 'E07000072', 'E07000073', 'E07000074',
      'E07000075', 'E07000076', 'E07000077', 'E06000033', 'E06000034'], ''),
    ('HRT', 'Hertfordshire', 'ˈhɑːfədʃə', E, 5, 'Hertford', 'Watford', 51.796, -0.078, ['Herts'],
     ['E07000095', 'E07000096', 'E07000098', 'E07000099', 'E07000102', 'E07000103', 'E07000240', 'E07000241', 'E07000242', 'E07000243'], ''),
    ('NFK', 'Norfolk', 'ˈnɔːfək', E, 5, 'Norwich', 'Norwich', 52.630, 1.297, ['Norf'],
     ['E07000143', 'E07000144', 'E07000145', 'E07000146', 'E07000147', 'E07000148', 'E07000149'], ''),
    ('SFK', 'Suffolk', 'ˈsʌfək', E, 5, 'Ipswich', 'Ipswich', 52.057, 1.148, ['Suff'],
     ['E07000200', 'E07000202', 'E07000203', 'E07000244', 'E07000245'], ''),
    # 7 London
    ('LND', 'Greater London', 'ˌɡreɪtə ˈlʌndən', E, 6, None, 'London', 51.507, -0.128, ['London', 'Gtr London', 'Luân Đôn', 'Đại Luân Đôn', 'City of London'],
     ['E09000001', 'E09000002', 'E09000003', 'E09000004', 'E09000005', 'E09000006', 'E09000007', 'E09000008', 'E09000009',
      'E09000010', 'E09000011', 'E09000012', 'E09000013', 'E09000014', 'E09000015', 'E09000016', 'E09000017', 'E09000018',
      'E09000019', 'E09000020', 'E09000021', 'E09000022', 'E09000023', 'E09000024', 'E09000025', 'E09000026', 'E09000027',
      'E09000028', 'E09000029', 'E09000030', 'E09000031', 'E09000032', 'E09000033'],
     'The 32 London boroughs and the City of London. The City is a ceremonial county of its own (2.9 km²), drawn here as part of Greater London.'),
    # 8 South East
    ('BRK', 'Berkshire', 'ˈbɑːkʃə', E, 7, 'Reading', 'Reading', 51.454, -0.973, ['Berks'],
     ['E06000036', 'E06000037', 'E06000038', 'E06000039', 'E06000040', 'E06000041'], ''),
    ('BKM', 'Buckinghamshire', 'ˈbʌkɪŋəmʃə', E, 7, 'Aylesbury', 'Milton Keynes', 51.816, -0.812, ['Bucks'], ['E06000060', 'E06000042'], ''),
    ('ESX', 'East Sussex', 'ˌiːst ˈsʌsɪks', E, 7, 'Lewes', 'Brighton and Hove', 50.873, 0.009, ['E Sussex'],
     ['E07000061', 'E07000062', 'E07000063', 'E07000064', 'E07000065', 'E06000043'], ''),
    ('HAM', 'Hampshire', 'ˈhæmpʃə', E, 7, 'Winchester', 'Southampton', 51.063, -1.308, ['Hants'],
     ['E07000084', 'E07000085', 'E07000086', 'E07000087', 'E07000088', 'E07000089', 'E07000090', 'E07000091', 'E07000092',
      'E07000093', 'E07000094', 'E06000044', 'E06000045'], ''),
    ('IOW', 'Isle of Wight', 'ˌaɪl əv ˈwaɪt', E, 7, 'Newport', 'Newport', 50.700, -1.293, ['IoW', 'IOW', 'Wight'], ['E06000046'], ''),
    ('KEN', 'Kent', 'kent', E, 7, 'Maidstone', 'Maidstone', 51.272, 0.529, [],
     ['E07000105', 'E07000106', 'E07000107', 'E07000108', 'E07000109', 'E07000110', 'E07000111', 'E07000112', 'E07000113',
      'E07000114', 'E07000115', 'E07000116', 'E06000035'], ''),
    ('OXF', 'Oxfordshire', 'ˈɒksfədʃə', E, 7, 'Oxford', 'Oxford', 51.752, -1.258, ['Oxon'],
     ['E07000177', 'E07000178', 'E07000179', 'E07000180', 'E07000181'], ''),
    ('SRY', 'Surrey', 'ˈsʌri', E, 7, 'Guildford', 'Woking', 51.236, -0.570, ['Sy'],
     ['E07000207', 'E07000208', 'E07000209', 'E07000210', 'E07000211', 'E07000212', 'E07000213', 'E07000214', 'E07000215',
      'E07000216', 'E07000217'], 'Guildford is the traditional county town; the county council sits in Reigate.'),
    ('WSX', 'West Sussex', 'ˌwest ˈsʌsɪks', E, 7, 'Chichester', 'Crawley', 50.837, -0.780, ['W Sussex'],
     ['E07000223', 'E07000224', 'E07000225', 'E07000226', 'E07000227', 'E07000228', 'E07000229'], ''),
    # 9 South West
    ('BST', 'Bristol', 'ˈbrɪstl', E, 8, 'Bristol', 'Bristol', 51.454, -2.597, ['City of Bristol'], ['E06000023'],
     'A city and a county of its own since 1373.'),
    ('CON', 'Cornwall', 'ˈkɔːnwɔːl', E, 8, 'Truro', None, 50.263, -5.051, ['Corn', 'Kernow'], ['E06000052', 'E06000053'],
     'Includes the Isles of Scilly.'),
    ('DEV', 'Devon', 'ˈdevn', E, 8, 'Exeter', 'Plymouth', 50.722, -3.531, ['Devonshire'], ['E07000040', 'E07000041', 'E07000042',
     'E07000043', 'E07000044', 'E07000045', 'E07000046', 'E07000047', 'E06000026', 'E06000027'], ''),
    ('DOR', 'Dorset', 'ˈdɔːsɪt', E, 8, 'Dorchester', 'Bournemouth', 50.715, -2.437, ['Dors'], ['E06000059', 'E06000058'], ''),
    ('GLS', 'Gloucestershire', 'ˈɡlɒstəʃə', E, 8, 'Gloucester', 'Gloucester', 51.864, -2.244, ['Glos'],
     ['E07000078', 'E07000079', 'E07000080', 'E07000081', 'E07000082', 'E07000083', 'E06000025'], ''),
    ('SOM', 'Somerset', 'ˈsʌməsət', E, 8, 'Taunton', 'Bath', 51.015, -3.103, ['Som', 'Somt'], ['E06000066', 'E06000022', 'E06000024'], ''),
    ('WIL', 'Wiltshire', 'ˈwɪltʃə', E, 8, 'Trowbridge', 'Swindon', 51.320, -2.208, ['Wilts'], ['E06000054', 'E06000030'], ''),
    # 10 Wales: the eight preserved counties
    ('CWD', 'Clwyd', 'ˈkluːɪd', W, 9, 'Mold', 'Wrexham', 53.167, -3.141, [], ['W06000003', 'W06000004', 'W06000005', 'W06000006'], ''),
    ('DFD', 'Dyfed', 'ˈdʌvɪd', W, 9, 'Carmarthen', 'Llanelli', 51.857, -4.311, [], ['W06000008', 'W06000009', 'W06000010'], ''),
    ('GNT', 'Gwent', 'ɡwent', W, 9, 'Cwmbran', 'Newport', 51.653, -3.021, ['Monmouthshire'],
     ['W06000019', 'W06000018', 'W06000021', 'W06000022', 'W06000020'], 'Mostly the old county of Monmouthshire.'),
    ('GWN', 'Gwynedd', 'ˈɡwɪneð', W, 9, 'Caernarfon', 'Bangor', 53.140, -4.273, [], ['W06000002', 'W06000001'],
     'The preserved county includes Anglesey (Ynys Môn).'),
    ('MGM', 'Mid Glamorgan', 'ˌmɪd ɡləˈmɔːɡən', W, 9, None, 'Bridgend', 51.504, -3.577, ['Morgannwg Ganol', 'Mid Glam'],
     ['W06000013', 'W06000024', 'W06000016'], ''),
    ('POW', 'Powys', 'ˈpaʊɪs', W, 9, 'Llandrindod Wells', 'Newtown', 52.242, -3.379, [], ['W06000023'], ''),
    ('SGM', 'South Glamorgan', 'ˌsaʊθ ɡləˈmɔːɡən', W, 9, 'Cardiff', 'Cardiff', 51.481, -3.179, ['De Morgannwg', 'S Glam', 'South Glam'],
     ['W06000015', 'W06000014'], 'Cardiff (Caerdydd), the capital of Wales, is here.'),
    ('WGM', 'West Glamorgan', 'ˌwest ɡləˈmɔːɡən', W, 9, 'Swansea', 'Swansea', 51.621, -3.944, ['Gorllewin Morgannwg', 'W Glam', 'West Glam'],
     ['W06000011', 'W06000012'], ''),
    # 11 Scotland: the 32 council areas
    ('ABE', 'Aberdeen City', 'ˌæbəˈdiːn ˈsɪti', S, 10, 'Aberdeen', 'Aberdeen', 57.149, -2.094, ['Aberdeen', 'Obar Dheathain'], ['S12000033'], ''),
    ('ABD', 'Aberdeenshire', 'ˌæbəˈdiːnʃə', S, 10, None, 'Peterhead', 57.505, -1.796, ['Siorrachd Obar Dheathain'], ['S12000034'],
     'The council sits in Aberdeen, outside its own area.'),
    ('ANS', 'Angus', 'ˈæŋɡəs', S, 10, 'Forfar', 'Arbroath', 56.643, -2.889, ['Aonghas'], ['S12000041'], ''),
    ('AGB', 'Argyll and Bute', 'ɑːˌɡaɪl ən ˈbjuːt', S, 10, 'Lochgilphead', 'Helensburgh', 56.038, -5.433, ['Argyll & Bute', 'Earra-Ghàidheal agus Bòd'],
     ['S12000035'], ''),
    ('CLK', 'Clackmannanshire', 'klækˈmænənʃə', S, 10, 'Alloa', 'Alloa', 56.116, -3.793, ['Clacks', 'Siorrachd Chlach Mhanainn'], ['S12000005'],
     'The smallest council area outside the cities.'),
    ('DGY', 'Dumfries and Galloway', 'dʌmˌfriːs ən ˈɡæləweɪ', S, 10, 'Dumfries', 'Dumfries', 55.070, -3.605,
     ['Dumfries & Galloway', 'Dùn Phris is Gall-Ghàidhealaibh'], ['S12000006'], ''),
    ('DND', 'Dundee City', 'dʌnˈdiː ˈsɪti', S, 10, 'Dundee', 'Dundee', 56.462, -2.971, ['Dundee', 'Dùn Dè'], ['S12000042'], ''),
    ('EAY', 'East Ayrshire', 'ˌiːst ˈeəʃə', S, 10, 'Kilmarnock', 'Kilmarnock', 55.611, -4.496, ['Siorrachd Àir an Ear'], ['S12000008'], ''),
    ('EDU', 'East Dunbartonshire', 'ˌiːst dʌnˈbɑːtnʃə', S, 10, 'Kirkintilloch', 'Bearsden', 55.939, -4.153, ['Siorrachd Dhùn Bhreatainn an Ear'],
     ['S12000045'], ''),
    ('ELN', 'East Lothian', 'ˌiːst ˈləʊðiən', S, 10, 'Haddington', 'Musselburgh', 55.956, -2.781, ['Lodainn an Ear'], ['S12000010'], ''),
    ('ERW', 'East Renfrewshire', 'ˌiːst ˈrenfruːʃə', S, 10, 'Giffnock', 'Newton Mearns', 55.804, -4.293, ['Siorrachd Rinn Friù an Ear'],
     ['S12000011'], ''),
    ('EDH', 'City of Edinburgh', 'ˌsɪti əv ˈedɪnbərə', S, 10, 'Edinburgh', 'Edinburgh', 55.953, -3.189, ['Edinburgh', 'Dùn Èideann', 'Dun Eideann'],
     ['S12000036'], 'Edinburgh is the capital of Scotland.'),
    ('ELS', 'Na h-Eileanan Siar', 'nə ˈhelənən ˈʃiər', S, 10, 'Stornoway', 'Stornoway', 58.209, -6.389,
     ['Western Isles', 'Outer Hebrides', 'Eilean Siar', 'Comhairle nan Eilean Siar'], ['S12000013'],
     'Gaelic for the Western Isles: the Outer Hebrides, from Lewis and Harris to Barra.'),
    ('FAL', 'Falkirk', 'ˈfɔːlkɜːk', S, 10, 'Falkirk', 'Falkirk', 56.002, -3.784, ['An Eaglais Bhreac'], ['S12000014'], ''),
    ('FIF', 'Fife', 'faɪf', S, 10, 'Glenrothes', 'Dunfermline', 56.195, -3.172, ['Fìobha', 'Kingdom of Fife'], ['S12000047'], ''),
    ('GLG', 'Glasgow City', 'ˈɡlæzɡəʊ ˈsɪti', S, 10, 'Glasgow', 'Glasgow', 55.861, -4.250, ['Glasgow', 'Glaschu'], ['S12000049'],
     'Scotland’s largest city.'),
    ('HLD', 'Highland', 'ˈhaɪlənd', S, 10, 'Inverness', 'Inverness', 57.478, -4.224, ['Highlands', "A' Ghàidhealtachd", 'A Ghaidhealtachd'], ['S12000017'],
     'The largest council area in the United Kingdom.'),
    ('IVC', 'Inverclyde', 'ˌɪnvəˈklaɪd', S, 10, 'Greenock', 'Greenock', 55.948, -4.765, ['Inbhir Chluaidh'], ['S12000018'], ''),
    ('MLN', 'Midlothian', 'mɪdˈləʊðiən', S, 10, 'Dalkeith', None, 55.894, -3.067, ['Meadhan Lodainn'], ['S12000019'], ''),
    ('MRY', 'Moray', 'ˈmʌri', S, 10, 'Elgin', 'Elgin', 57.649, -3.318, ['Moireibh'], ['S12000020'], ''),
    ('NAY', 'North Ayrshire', 'ˌnɔːθ ˈeəʃə', S, 10, 'Irvine', 'Irvine', 55.612, -4.669, ['Siorrachd Àir a Tuath'], ['S12000021'],
     'Includes the islands of Arran and Cumbrae.'),
    ('NLK', 'North Lanarkshire', 'ˌnɔːθ ˈlænəkʃə', S, 10, 'Motherwell', 'Cumbernauld', 55.789, -3.991, ['Siorrachd Lannraig a Tuath'], ['S12000050'], ''),
    ('ORK', 'Orkney Islands', 'ˈɔːkni ˈaɪləndz', S, 10, 'Kirkwall', 'Kirkwall', 58.981, -2.960, ['Orkney', 'Arcaibh'], ['S12000023'], ''),
    ('PKN', 'Perth and Kinross', 'ˌpɜːθ ən kɪnˈrɒs', S, 10, 'Perth', 'Perth', 56.395, -3.431, ['Perth & Kinross', 'Peairt agus Ceann Rois'], ['S12000048'], ''),
    ('RFW', 'Renfrewshire', 'ˈrenfruːʃə', S, 10, 'Paisley', 'Paisley', 55.846, -4.424, ['Siorrachd Rinn Friù'], ['S12000038'], ''),
    ('SCB', 'Scottish Borders', 'ˌskɒtɪʃ ˈbɔːdəz', S, 10, 'Newtown St Boswells', 'Hawick', 55.576, -2.668, ['Borders', 'The Borders', 'Crìochan na h-Alba'],
     ['S12000026'], ''),
    ('ZET', 'Shetland Islands', 'ˈʃetlənd ˈaɪləndz', S, 10, 'Lerwick', 'Lerwick', 60.155, -1.145, ['Shetland', 'Sealtainn', 'Zetland'], ['S12000027'],
     'The United Kingdom’s northernmost land.'),
    ('SAY', 'South Ayrshire', 'ˌsaʊθ ˈeəʃə', S, 10, 'Ayr', 'Ayr', 55.458, -4.629, ['Siorrachd Àir a Deas'], ['S12000028'], ''),
    ('SLK', 'South Lanarkshire', 'ˌsaʊθ ˈlænəkʃə', S, 10, 'Hamilton', 'East Kilbride', 55.773, -4.040, ['Siorrachd Lannraig a Deas'], ['S12000029'], ''),
    ('STG', 'Stirling', 'ˈstɜːlɪŋ', S, 10, 'Stirling', 'Stirling', 56.117, -3.937, ['Sruighlea'], ['S12000030'], ''),
    ('WDU', 'West Dunbartonshire', 'ˌwest dʌnˈbɑːtnʃə', S, 10, 'Dumbarton', 'Clydebank', 55.944, -4.570, ['Siorrachd Dhùn Bhreatainn an Iar'],
     ['S12000039'], ''),
    ('WLN', 'West Lothian', 'ˌwest ˈləʊðiən', S, 10, 'Livingston', 'Livingston', 55.886, -3.523, ['Lodainn an Iar'], ['S12000040'], ''),
    # 12 Northern Ireland: the six counties
    ('ANT', 'Antrim', 'ˈæntrɪm', N, 11, 'Antrim', 'Belfast', 54.716, -6.214, ['County Antrim', 'Co Antrim', 'Aontroim'], None,
     'Most of Belfast, the capital of Northern Ireland, is in County Antrim; its south-east is in County Down.'),
    ('ARM', 'Armagh', 'ɑːˈmɑː', N, 11, 'Armagh', 'Portadown', 54.350, -6.653, ['County Armagh', 'Co Armagh', 'Ard Mhacha'], None, ''),
    ('DOW', 'Down', 'daʊn', N, 11, 'Downpatrick', 'Bangor', 54.328, -5.716, ['County Down', 'Co Down', 'An Dún', 'An Dun'], None, ''),
    ('FER', 'Fermanagh', 'fəˈmænə', N, 11, 'Enniskillen', 'Enniskillen', 54.344, -7.632, ['County Fermanagh', 'Co Fermanagh', 'Fear Manach'], None, ''),
    ('LDY', 'Londonderry', 'ˈlʌndənderi', N, 11, 'Coleraine', 'Derry', 55.133, -6.668, ['Derry', 'County Londonderry', 'County Derry', 'Co Londonderry',
     'Co Derry', 'Doire'], None, 'Also called County Derry; the city is Derry or Londonderry.'),
    ('TYR', 'Tyrone', 'tɪˈrəʊn', N, 11, 'Omagh', 'Omagh', 54.600, -7.300, ['County Tyrone', 'Co Tyrone', 'Tír Eoghain', 'Tir Eoghain'], None, ''),
]

# Census population (see the docstring): Census 2021 for England, Wales and Northern Ireland,
# Scotland's Census 2022 for the council areas.
POP = {
    'NBL': 320567, 'TWR': 1127190, 'DUR': 860362, 'CMA': 499846, 'LAN': 1531129, 'GTM': 2867765, 'MSY': 1423285, 'CHS': 1095374,
    'NYK': 1157205, 'WYK': 2351582, 'SYK': 1375006, 'ERY': 609229, 'LIN': 1095010, 'DBY': 1056000, 'NTT': 1148454, 'LEC': 1080938,
    'RUT': 41049, 'NTH': 785247, 'HEF': 187034, 'SHR': 509147, 'STS': 1134473, 'WAR': 596773, 'WMD': 2919654, 'WOR': 603676,
    'BDF': 704739, 'CAM': 894522, 'ESS': 1860207, 'HRT': 1198798, 'NFK': 916120, 'SFK': 760688, 'LND': 8799728, 'BRK': 949776,
    'BKM': 840138, 'ESX': 822950, 'HAM': 1857824, 'IOW': 140459, 'KEN': 1855842, 'OXF': 725291, 'SRY': 1203108, 'WSX': 882676,
    'BST': 472465, 'CON': 572359, 'DEV': 1215659, 'DOR': 779775, 'GLS': 935500, 'SOM': 981684, 'WIL': 743740,
    'CWD': 500638, 'DFD': 382732, 'GNT': 587676, 'GWN': 186271, 'MGM': 441978, 'POW': 133169, 'SGM': 494249, 'WGM': 380779,
    'ABE': 224021, 'ABD': 263723, 'ANS': 114342, 'AGB': 85970, 'CLK': 51778, 'DGY': 145895, 'DND': 148697, 'EAY': 120324,
    'EDU': 108937, 'ELN': 112284, 'ERW': 96817, 'EDH': 514543, 'ELS': 26140, 'FAL': 158404, 'FIF': 371781, 'GLG': 620756,
    'HLD': 235351, 'IVC': 78426, 'MLN': 96527, 'MRY': 93293, 'NAY': 133413, 'NLK': 340973, 'ORK': 21958, 'PKN': 150953,
    'RFW': 183874, 'SCB': 116821, 'ZET': 22986, 'SAY': 111519, 'SLK': 327056, 'STG': 92604, 'WDU': 88399, 'WLN': 181278,
    'ANT': 651321, 'ARM': 194394, 'DOW': 553261, 'FER': 63585, 'LDY': 252231, 'TYR': 188383,
}
# Published totals and how far the sums fall from them (census disclosure control).
POP_CHECK = {'England': (56490048, 10), 'Wales': (3107494, 10), 'Scotland': (5439842, 10), 'Northern Ireland': (1903175, 0)}

# What could not be verified from here, or is a judgement call.
UNSURE = {
    'towns': 'county towns, largest places and the dots’ positions are from general reference knowledge',
    'ipa': 'IPA written from general knowledge (Standard Southern British); Gaelic and Irish names only approximated',
    'DUR/NYK': 'the Stockton-on-Tees split is by its 2021 wards, which follow the Tees closely but not exactly',
    'CON': 'no single largest town given: Cornwall’s towns are close in size',
    'MLN': 'no single largest town given',
    'vi': 'Vietnamese names of the regions are descriptive translations, not established names',
}


def units():
    out = []
    order = sorted(UK, key=lambda t: (t[4], t[1]))
    for stt, (c, en, ipa, kind, r, town, largest, lat, lon, alt, lads, note) in enumerate(order, 1):
        nation = REGIONS[r]['nation']
        out.append({
            'c': c, 'en': en, 'ipa': ipa, 'vi': 'Đại Luân Đôn' if c == 'LND' else None, 'alt': list(alt), 'kind': kind,
            'nation': nation, 'cap': town or largest, 'capKind': 'town' if town else 'largest',
            'town': town, 'largest': largest, 'capLat': lat, 'capLon': lon,
            'r': r, 'stt': stt, 'pop': POP[c], 'popYear': 2022 if nation == 'Scotland' else 2021,
            'lads': lads, 'note': note,
        })
    return out


def regions(us=None):
    us = us or units()
    out = []
    for i, r in enumerate(REGIONS):
        rr = dict(r)
        mine = [u for u in us if u['r'] == i]
        rr['pop'] = sum(u['pop'] for u in mine)
        out.append(rr)
    return out


def check():
    us = units()
    assert len(us) == 93 and len({u['c'] for u in us}) == 93
    assert set(POP) == {u['c'] for u in us}
    counts = [sum(1 for u in us if u['r'] == i) for i in range(12)]
    assert counts == [3, 5, 4, 6, 6, 6, 1, 9, 7, 8, 32, 6], counts
    for nation, (tot, tol) in POP_CHECK.items():
        s = sum(u['pop'] for u in us if u['nation'] == nation)
        assert abs(s - tot) <= tol, (nation, s, tot)
    lads = [l for u in us for l in (u['lads'] or [])]
    assert len(lads) == len(set(lads)) + 1, 'only Stockton-on-Tees is shared'
    for u in us:
        assert 49.8 < u['capLat'] < 61 and -8.5 < u['capLon'] < 2, u['c']
        assert u['cap'], u['c']
    return us


if __name__ == '__main__':
    us = check()
    print(f'United Kingdom: {len(us)} units, population {sum(u["pop"] for u in us):,}')
