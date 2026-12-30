#!/usr/bin/env python3
"""Singapore's 55 planning areas (URA Master Plan 2019) for Map Learning: names, regions, population.

Each unit: c (URA's two-letter planning-area code, as in the boundary data: 'AM' Ang Mo Kio), en, zh (the
Chinese name used in Singapore, simplified characters), py (its Hanyu Pinyin), ipa (an approximate British-style
reading of the name as Singaporeans say it), r (region index), pop (Singapore residents, June 2026, or None
where SingStat shows a dash), origin (where the name comes from, only where that explains it), note (what is
there, for areas with few or no residents), alt (other accepted typed names).

Population: SingStat, "Singapore Residents by Planning Area / Subzone, Age Group, Sex and Floor Area of
Residence, June 2026", read from the table in Wikipedia's "Planning areas of Singapore" that cites it (the
singstat.gov.sg and data.gov.sg sites could not be reached from the build machine). Residents means citizens
and permanent residents, rounded by SingStat to the nearest 10. Chinese names are from the same table.
Origins, IPA and notes are from reference knowledge and were not checked against a source here.
"""

REGIONS = [
    # en, zh, py, vi, ipa
    ('Central', '中区', 'Zhōngqū', 'Vùng Trung tâm', 'ˈsentrəl'),
    ('East', '东区', 'Dōngqū', 'Vùng phía Đông', 'iːst'),
    ('North', '北区', 'Běiqū', 'Vùng phía Bắc', 'nɔːθ'),
    ('North-East', '东北区', 'Dōngběiqū', 'Vùng Đông Bắc', 'ˌnɔːθ ˈiːst'),
    ('West', '西区', 'Xīqū', 'Vùng phía Tây', 'west'),
]

NONE = 'No residents are counted here.'
FEW = 'Very few people live here.'

# c, en, zh, py, ipa, region, pop, origin, note, alt
_U = [
    # ---- Central (22)
    ('BS', 'Bishan', '碧山', 'Bìshān', 'ˈbiːʃɑːn', 0, 87810, 'From Peck San Theng, a Cantonese burial ground that once covered the area; 碧山 means "jade hill".', '', []),
    ('BM', 'Bukit Merah', '红山', 'Hóngshān', 'ˌbʊkɪt ˈmeɪrə', 0, 144690, 'Malay bukit "hill" + merah "red": "red hill", which is also what the Chinese name says.', '', ['Bt Merah', 'Redhill']),
    ('BT', 'Bukit Timah', '武吉知马', 'Wǔjí Zhīmǎ', 'ˌbʊkɪt ˈtiːmɑː', 0, 86720, 'Malay bukit "hill" + timah "tin": "tin hill".', '', ['Bt Timah']),
    ('DT', 'Downtown Core', '市中心', 'Shìzhōngxīn', 'ˌdaʊntaʊn ˈkɔː', 0, 6230, '', 'The city centre: Raffles Place, the Central Business District and Marina Bay’s towers.', ['Downtown', 'CBD']),
    ('GL', 'Geylang', '芽笼', 'Yálóng', 'ˈɡeɪlæŋ', 0, 121350, '', '', []),
    ('KL', 'Kallang', '加冷', 'Jiālěng', 'ˈkɑːlɑːŋ', 0, 102550, 'After the Orang Kallang, sea people who lived along the Kallang River.', '', []),
    ('ME', 'Marina East', '滨海东', 'Bīnhǎi Dōng', 'məˌriːnə ˈiːst', 0, None, '', 'Land reclaimed from the sea, kept as parkland for now.', []),
    ('MP', 'Marine Parade', '马林百列', 'Mǎlín Bǎiliè', 'məˌriːn pəˈreɪd', 0, 48490, 'After the seaside road that ran along the old coast before land was reclaimed from the sea.', '', []),
    ('MS', 'Marina South', '滨海南', 'Bīnhǎi Nán', 'məˌriːnə ˈsaʊθ', 0, None, '', 'Land reclaimed from the sea, south of Marina Bay.', []),
    ('MU', 'Museum', '博物馆', 'Bówùguǎn', 'mjuːˈziːəm', 0, 860, 'After the National Museum of Singapore and the other museums in the civic district.', 'The civic district around Fort Canning: museums, schools and parks, few homes.', []),
    ('NT', 'Newton', '纽顿', 'Niǔdùn', 'ˈnjuːtən', 0, 10390, '', '', []),
    ('NV', 'Novena', '诺维娜', 'Nuòwéinà', 'nəʊˈviːnə', 0, 53930, 'After Novena Church, known for its weekly novena prayers.', '', []),
    ('OR', 'Orchard', '乌节', 'Wūjié', 'ˈɔːtʃəd', 0, 1550, 'After the nutmeg and pepper orchards that lined Orchard Road in the 1800s.', 'The shopping street, Orchard Road: shops and hotels, few homes.', ['Orchard Road']),
    ('OT', 'Outram', '欧南', 'Ōunán', 'ˈuːtrəm', 0, 17010, 'After Sir James Outram, a British general in India.', '', []),
    ('QT', 'Queenstown', '女皇镇', 'Nǚhuángzhèn', 'ˈkwiːnztaʊn', 0, 101970, 'Named in 1953 for Queen Elizabeth II’s coronation; Singapore’s first satellite town.', '', ['Queens Town']),
    ('RV', 'River Valley', '里峇峇利', 'Lǐbābālì', 'ˌrɪvə ˈvæli', 0, 13350, '', '', []),
    ('RC', 'Rochor', '梧槽', 'Wúcáo', 'ˈrəʊtʃɔː', 0, 12640, '', '', []),
    ('SR', 'Singapore River', '新加坡河', 'Xīnjiāpō Hé', 'ˌsɪŋəpɔː ˈrɪvə', 0, 4770, '', 'The old riverside quays: Boat Quay, Clarke Quay and Robertson Quay.', []),
    ('SI', 'Southern Islands', '南部群岛', 'Nánbù Qúndǎo', 'ˌsʌðən ˈaɪləndz', 0, 2840, '', 'Sentosa and the small islands south of the main island.', []),
    ('SV', 'Straits View', '海峡景', 'Hǎixiá Jǐng', 'ˌstreɪts ˈvjuː', 0, None, '', 'Land reclaimed from the sea beside Marina Bay.', []),
    ('TN', 'Tanglin', '东陵', 'Dōnglíng', 'ˈtæŋlɪn', 0, 25190, '', 'Home of the Singapore Botanic Gardens and many embassies.', []),
    ('TP', 'Toa Payoh', '大巴窑', 'Dàbāyáo', 'ˌtəʊə ˈpɑːjəʊ', 0, 148940, 'Hokkien toa "big" + Malay paya "swamp": "big swamp".', '', ['Toa Payo']),
    # ---- East (6)
    ('BD', 'Bedok', '勿洛', 'Wùluò', 'bəˈdɒk', 1, 272120, '', '', []),
    ('CH', 'Changi', '樟宜', 'Zhāngyí', 'ˈtʃɑːŋi', 1, 1950, '', 'Mostly Changi Airport.', []),
    ('CB', 'Changi Bay', '樟宜湾', 'Zhāngyí Wān', 'ˌtʃɑːŋi ˈbeɪ', 1, None, '', 'Land reclaimed from the sea beside Changi Airport.', []),
    ('PR', 'Pasir Ris', '巴西立', 'Bāxīlì', 'ˌpɑːsɪə ˈrɪs', 1, 145050, 'Malay pasir "sand": the town lies along a sandy beach.', '', []),
    ('PL', 'Paya Lebar', '巴耶利峇', 'Bāyēlìbā', 'ˌpɑːjə ˈlebɑː', 1, 20, 'Malay paya "swamp" + lebar "wide": "wide swamp".', 'Mostly Paya Lebar Air Base.', []),
    ('TM', 'Tampines', '淡滨尼', 'Dànbīnní', 'ˈtæmpɪniːz', 1, 296060, 'After the tempinis, a hardwood tree that grew there.', '', []),
    # ---- North (8)
    ('CC', 'Central Water Catchment', '中央集水区', 'Zhōngyāng Jíshuǐqū', 'ˌsentrəl ˈwɔːtə ˌkætʃmənt', 2, None, '', 'Reservoirs and nature reserves in the middle of the island.', ['Central Catchment']),
    ('LK', 'Lim Chu Kang', '林厝港', 'Líncuògǎng', 'ˌlɪm tʃuː ˈkɑːŋ', 2, 20, 'Hokkien "the Lim family’s river settlement", from the 1800s gambier and pepper planters.', 'Farms, cemeteries and military training land.', ['LCK']),
    ('MD', 'Mandai', '万礼', 'Wànlǐ', 'ˈmʌndaɪ', 2, 2030, '', 'Forest and the zoo, Night Safari and Bird Paradise.', []),
    ('SB', 'Sembawang', '三巴旺', 'Sānbāwàng', 'səmˈbɑːwɑːŋ', 2, 115270, 'After the sembawang tree.', '', []),
    ('SM', 'Simpang', '新邦', 'Xīnbāng', 'ˈsɪmpɑːŋ', 2, None, 'Malay simpang "a fork in the road".', 'Undeveloped land kept for the future.', []),
    ('SK', 'Sungei Kadut', '双溪加株', 'Shuāngxī Jiāzhū', 'ˌsʊŋaɪ ˈkɑːdʊt', 2, 700, 'Malay sungei (sungai) "river": named after the Sungei Kadut river.', 'Mostly an industrial estate.', ['Sungai Kadut']),
    ('WD', 'Woodlands', '兀兰', 'Wùlán', 'ˈwʊdləndz', 2, 255280, '', 'The Causeway to Johor Bahru, Malaysia, starts here.', []),
    ('YS', 'Yishun', '义顺', 'Yìshùn', 'ˈiːʃʊn', 2, 231030, 'After Lim Nee Soon, a rubber and pineapple planter; 义顺 is his given name in Mandarin.', '', ['Nee Soon']),
    # ---- North-East (7)
    ('AM', 'Ang Mo Kio', '宏茂桥', 'Hóngmàoqiáo', 'ˌæŋ məʊ ˈkiːəʊ', 3, 159330, 'Hokkien "red-haired man’s bridge" (红毛桥), a bridge linked to Europeans; the official Chinese name keeps the sound with other characters.', '', ['Angmokio', 'AMK']),
    ('HG', 'Hougang', '后港', 'Hòugǎng', 'ˈhaʊɡæŋ', 3, 226100, '"Rear port" (Teochew Au Kang), the upper end of the Serangoon River.', '', ['Aukang']),
    ('NE', 'North-Eastern Islands', '东北群岛', 'Dōngběi Qúndǎo', 'ˌnɔːθ ˌiːstən ˈaɪləndz', 3, 30, '', 'Pulau Ubin and Pulau Tekong.', ['North Eastern Islands', 'NE Islands']),
    ('PG', 'Punggol', '榜鹅', 'Bǎng’é', 'ˈpʌŋɡɒl', 3, 204490, '', '', ['Ponggol']),
    ('SE', 'Sengkang', '盛港', 'Shènggǎng', 'ˈseŋkɑːŋ', 3, 265830, '"Prosperous port", a name chosen for the new town after the old riverside settlements.', '', []),
    ('SL', 'Seletar', '实里达', 'Shílǐdá', 'səˈletɑː', 3, 300, 'After the Orang Seletar, sea people of the Johor Strait.', 'Seletar Airport and its aerospace park.', []),
    ('SG', 'Serangoon', '实龙岗', 'Shílónggǎng', 'ˈserəŋɡuːn', 3, 115860, '', '', []),
    # ---- West (12)
    ('BL', 'Boon Lay', '文礼', 'Wénlǐ', 'ˌbuːn ˈleɪ', 4, 30, 'After Chew Boon Lay, a planter of the early 1900s.', 'Mostly industrial land.', []),
    ('BK', 'Bukit Batok', '武吉巴督', 'Wǔjí Bādū', 'ˌbʊkɪt ˈbɑːtɒk', 4, 165680, 'Malay bukit "hill" + batok.', '', ['Bt Batok']),
    ('BP', 'Bukit Panjang', '武吉班让', 'Wǔjí Bānràng', 'ˌbʊkɪt ˈpɑːndʒɑːŋ', 4, 135110, 'Malay bukit "hill" + panjang "long": "long hill".', '', ['Bt Panjang']),
    ('CK', 'Choa Chu Kang', '蔡厝港', 'Càicuògǎng', 'ˌtʃɔːə tʃuː ˈkɑːŋ', 4, 185520, 'Hokkien "the Choa (Cai) family’s river settlement", like Lim Chu Kang.', '', ['CCK', 'Chua Chu Kang']),
    ('CL', 'Clementi', '金文泰', 'Jīnwéntài', 'kləˈmenti', 4, 104350, 'After Sir Cecil Clementi, governor of the Straits Settlements in 1930–34; 金文泰 is his Chinese name.', '', []),
    ('JE', 'Jurong East', '裕廊东', 'Yùláng Dōng', 'ˌdʒʊərɒŋ ˈiːst', 4, 72160, '', '', []),
    ('JW', 'Jurong West', '裕廊西', 'Yùláng Xī', 'ˌdʒʊərɒŋ ˈwest', 4, 250890, '', '', []),
    ('PN', 'Pioneer', '先驱', 'Xiānqū', 'ˌpaɪəˈnɪə', 4, 50, '', 'Mostly industrial land.', []),
    ('TH', 'Tengah', '登加', 'Dēngjiā', 'ˈteŋɑː', 4, 34340, 'Malay tengah "middle".', 'Singapore’s newest town, built from the 2010s on former forest.', []),
    ('TS', 'Tuas', '大士', 'Dàshì', 'ˈtuːɑːs', 4, 80, '', 'Industry and the new Tuas port.', []),
    ('WC', 'Western Water Catchment', '西部集水区', 'Xībù Jíshuǐqū', 'ˌwestən ˈwɔːtə ˌkætʃmənt', 4, 590, '', 'Reservoirs and military training land.', ['Western Catchment']),
    ('WI', 'Western Islands', '西部群岛', 'Xībù Qúndǎo', 'ˌwestən ˈaɪləndz', 4, None, '', 'Jurong Island’s refineries and chemical plants, and smaller islands.', []),
]

LOW = 1000      # areas with fewer residents get the "few people" line


def units():
    out = []
    counts = {}
    for c, en, zh, py, ipa, r, pop, origin, note, alt in _U:
        counts[r] = counts.get(r, 0) + 1
        if pop is None: lead = NONE
        elif pop < LOW: lead = FEW
        else: lead = ''
        out.append({'c': c, 'en': en, 'zh': zh, 'py': py, 'ipa': ipa, 'r': r, 'pop': pop, 'popYear': 2026,
                    'origin': origin, 'note': (lead + ' ' + note).strip() if lead else note, 'alt': alt})
    # Numbered by region, then alphabetically by English name.
    out.sort(key=lambda u: (u['r'], u['en']))
    for i, u in enumerate(out): u['stt'] = i + 1
    return out


def regions(us=None):
    us = us or units()
    out = []
    for i, (en, zh, py, vi, ipa) in enumerate(REGIONS):
        mine = [u for u in us if u['r'] == i]
        out.append({'num': str(i + 1), 'en': en, 'short': en, 'zh': zh, 'py': py, 'vi': vi, 'ipa': ipa,
                    'pop': sum(u['pop'] or 0 for u in mine), 'n': len(mine)})
    return out


def check():
    us = units()
    assert len(us) == 55, len(us)
    assert len({u['c'] for u in us}) == 55
    assert [sum(1 for u in us if u['r'] == i) for i in range(5)] == [22, 6, 8, 7, 12]
    assert len({u['zh'] for u in us}) == 55
    return us


def all_characters():
    s = set()
    for u in units(): s |= set(u['zh'])
    for r in REGIONS: s |= set(r[1])
    s |= set('新加坡')
    return ''.join(sorted(c for c in s if ord(c) > 0x2E80))


if __name__ == '__main__':
    us = check()
    print(len(us), 'units; residents', f"{sum(u['pop'] or 0 for u in us):,}")
    for r in regions(us): print(r['num'], r['en'], r['n'], f"{r['pop']:,}")
    print(len(all_characters()), 'Chinese characters:', all_characters())
