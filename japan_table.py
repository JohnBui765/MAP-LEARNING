#!/usr/bin/env python3
"""Japan's 47 prefectures: the data table used by build_data.py (and by the Japanese font subset).

Order and codes follow JIS X 0401 (the prefecture codes 01-47 that every Japanese statistic
uses), which runs north to south. The number (stt) is that code, 1-47, like the Atlat number for
Vietnam. In the data the code is the bare two digits ('01'); the app prefixes 'jp' ('jp01'), as
it prefixes 'cn' to China's GB codes.

Regions: the eight regions of the usual school and statistics grouping (地方区分): Hokkaidō,
Tōhoku, Kantō, Chūbu, Kinki (with Mie), Chūgoku, Shikoku, Kyūshū-Okinawa.

Population: the 2020 Population Census of Japan, 1 October 2020, final figures (Statistics
Bureau, Ministry of Internal Affairs and Communications; e-Stat table 0000020203), in persons.
check() verifies that the 47 figures add up to the census total, 126,146,099. The figures were
taken from the census as reproduced in public data sets on GitHub (for example
mixigroup/2023BeginnerTrainingDataBasePublic challenge/pref.csv and munetomoando/r108
data-raw/pref_basic_interim.R, which agree), since e-Stat itself could not be reached; the exact
sum is the check.

Area: km², Geospatial Information Authority of Japan (GSI), "Areas of prefectures, cities, towns
and villages" as at 1 April 2021, as printed in the 71st Japan Statistical Yearbook (2022),
Table 1-3. Where a boundary is undetermined the yearbook prints GSI's reference value, so the 47
add up to the national 377,976 km². Hokkaidō's figure includes the southern Kuril Islands
(the Northern Territories, about 5,000 km²), which Russia administers; the map draws Hokkaidō
without them, as Natural Earth does.

Romanisation: Hepburn with macrons (Tōkyō, Ōsaka, Kyōto, Hyōgo, Kōchi, Ōita); check() derives it
from the kana. English names are the usual ones without macrons. Vietnamese: 'vi' is the name as
Vietnamese media write it (the same Latin spelling as English); 'hv' is the Hán-Việt reading of
the characters, given for reference. Readings that are uncommon or that I could not confirm are
listed in UNSURE_HV; 栃 in 栃木 is a Japanese-made character (kokuji) with no Hán-Việt reading.

Capitals: the prefectural capital (県庁所在地). Tokyo is treated like China's municipalities
(no separate capital: city=True); its government sits in Shinjuku 新宿, one of the 23 special
wards, which is given in 'seat' and in the note, because "the capital of Tokyo is Shinjuku" is
true only in an administrative sense and would make a misleading quiz answer.
"""
import unicodedata

REGIONS = [
    {'num': 'I', 'ja': '北海道', 'kana': 'ほっかいどう', 'ro': 'Hokkaidō', 'en': 'Hokkaido', 'short': 'Hokkaido', 'vi': 'Bắc Hải Đạo',
     'note': 'One prefecture, which is also its own region.'},
    {'num': 'II', 'ja': '東北', 'kana': 'とうほく', 'ro': 'Tōhoku', 'en': 'Tohoku', 'short': 'Tohoku', 'vi': 'Đông Bắc'},
    {'num': 'III', 'ja': '関東', 'kana': 'かんとう', 'ro': 'Kantō', 'en': 'Kanto', 'short': 'Kanto', 'vi': 'Quan Đông'},
    {'num': 'IV', 'ja': '中部', 'kana': 'ちゅうぶ', 'ro': 'Chūbu', 'en': 'Chubu', 'short': 'Chubu', 'vi': 'Trung Bộ'},
    {'num': 'V', 'ja': '近畿', 'kana': 'きんき', 'ro': 'Kinki', 'en': 'Kinki', 'short': 'Kinki', 'vi': 'Cận Kỳ',
     'note': 'Also called Kansai 関西 (Quan Tây).'},
    {'num': 'VI', 'ja': '中国', 'kana': 'ちゅうごく', 'ro': 'Chūgoku', 'en': 'Chugoku', 'short': 'Chugoku', 'vi': 'Trung Quốc',
     'note': 'Written with the same characters as China 中国 (Trung Quốc), but means the “middle provinces” of western Honshu.'},
    {'num': 'VII', 'ja': '四国', 'kana': 'しこく', 'ro': 'Shikoku', 'en': 'Shikoku', 'short': 'Shikoku', 'vi': 'Tứ Quốc'},
    {'num': 'VIII', 'ja': '九州・沖縄', 'kana': 'きゅうしゅう・おきなわ', 'ro': 'Kyūshū-Okinawa', 'en': 'Kyushu and Okinawa',
     'short': 'Kyushu & Okinawa', 'vi': 'Cửu Châu - Xung Thằng'},
]

TYPES = {
    'to': {'en': 'Metropolis', 'ja': '都', 'kana': 'と', 'ro': 'to'},
    'do': {'en': 'Circuit', 'ja': '道', 'kana': 'どう', 'ro': 'dō'},
    'fu': {'en': 'Urban prefecture', 'ja': '府', 'kana': 'ふ', 'ro': 'fu'},
    'ken': {'en': 'Prefecture', 'ja': '県', 'kana': 'けん', 'ro': 'ken'},
}

# (JIS code, short name, kana, Hepburn, English, Hán-Việt, type,
#  capital (ja, kana, Hepburn, English, Hán-Việt, lat, lon) or None, population 2020, note)
# Vietnamese 'vi' is the English spelling (Vietnamese media write Tokyo, Osaka, Hokkaido ...).
UNITS = [
    # I. Hokkaidō
    ('01', '北海道', 'ほっかいどう', 'Hokkaidō', 'Hokkaido', 'Bắc Hải Đạo', 'do',
     ('札幌', 'さっぽろ', 'Sapporo', 'Sapporo', 'Trát Hoảng', 43.0642, 141.3469), 5224614,
     'The largest and northernmost prefecture. Its official area includes the southern Kuril Islands, administered by Russia and claimed by Japan; the map draws it without them.'),
    # II. Tōhoku
    ('02', '青森', 'あおもり', 'Aomori', 'Aomori', 'Thanh Sâm', 'ken',
     ('青森', 'あおもり', 'Aomori', 'Aomori', 'Thanh Sâm', 40.8244, 140.7400), 1237984,
     'The northern tip of Honshu, across the Tsugaru Strait from Hokkaido.'),
    ('03', '岩手', 'いわて', 'Iwate', 'Iwate', 'Nham Thủ', 'ken',
     ('盛岡', 'もりおか', 'Morioka', 'Morioka', 'Thịnh Cương', 39.7036, 141.1527), 1210534,
     'The second largest prefecture by area.'),
    ('04', '宮城', 'みやぎ', 'Miyagi', 'Miyagi', 'Cung Thành', 'ken',
     ('仙台', 'せんだい', 'Sendai', 'Sendai', 'Tiên Đài', 38.2682, 140.8694), 2301996, ''),
    ('05', '秋田', 'あきた', 'Akita', 'Akita', 'Thu Điền', 'ken',
     ('秋田', 'あきた', 'Akita', 'Akita', 'Thu Điền', 39.7186, 140.1024), 959502, ''),
    ('06', '山形', 'やまがた', 'Yamagata', 'Yamagata', 'Sơn Hình', 'ken',
     ('山形', 'やまがた', 'Yamagata', 'Yamagata', 'Sơn Hình', 38.2404, 140.3633), 1068027, ''),
    ('07', '福島', 'ふくしま', 'Fukushima', 'Fukushima', 'Phúc Đảo', 'ken',
     ('福島', 'ふくしま', 'Fukushima', 'Fukushima', 'Phúc Đảo', 37.7500, 140.4677), 1833152,
     'The third largest prefecture by area.'),
    # III. Kantō
    ('08', '茨城', 'いばらき', 'Ibaraki', 'Ibaraki', 'Tì Thành', 'ken',
     ('水戸', 'みと', 'Mito', 'Mito', 'Thủy Hộ', 36.3659, 140.4712), 2867009, ''),
    ('09', '栃木', 'とちぎ', 'Tochigi', 'Tochigi', '', 'ken',
     ('宇都宮', 'うつのみや', 'Utsunomiya', 'Utsunomiya', 'Vũ Đô Cung', 36.5551, 139.8828), 1933146,
     '栃 (horse chestnut) is a character made in Japan, so the name has no Hán-Việt reading.'),
    ('10', '群馬', 'ぐんま', 'Gunma', 'Gunma', 'Quần Mã', 'ken',
     ('前橋', 'まえばし', 'Maebashi', 'Maebashi', 'Tiền Kiều', 36.3895, 139.0634), 1939110, ''),
    ('11', '埼玉', 'さいたま', 'Saitama', 'Saitama', 'Kỳ Ngọc', 'ken',
     ('さいたま', 'さいたま', 'Saitama', 'Saitama', '', 35.8617, 139.6455), 7344765,
     'Its capital, Saitama city, writes its name in hiragana (さいたま).'),
    ('12', '千葉', 'ちば', 'Chiba', 'Chiba', 'Thiên Diệp', 'ken',
     ('千葉', 'ちば', 'Chiba', 'Chiba', 'Thiên Diệp', 35.6074, 140.1065), 6284480, ''),
    ('13', '東京', 'とうきょう', 'Tōkyō', 'Tokyo', 'Đông Kinh', 'to', None, 14047594,
     'Capital of Japan and the most populous prefecture. The Metropolitan Government sits in Shinjuku 新宿, one of the 23 special wards. Includes the Izu, Bonin (Ogasawara) and Volcano (Iwo) Islands, and Minamitorishima, which lies beyond the map’s edge.'),
    ('14', '神奈川', 'かながわ', 'Kanagawa', 'Kanagawa', 'Thần Nại Xuyên', 'ken',
     ('横浜', 'よこはま', 'Yokohama', 'Yokohama', 'Hoành Tân', 35.4437, 139.6380), 9237337,
     'The second most populous prefecture.'),
    # IV. Chūbu
    ('15', '新潟', 'にいがた', 'Niigata', 'Niigata', 'Tân Tích', 'ken',
     ('新潟', 'にいがた', 'Niigata', 'Niigata', 'Tân Tích', 37.9161, 139.0364), 2201272,
     'Includes Sado Island.'),
    ('16', '富山', 'とやま', 'Toyama', 'Toyama', 'Phú Sơn', 'ken',
     ('富山', 'とやま', 'Toyama', 'Toyama', 'Phú Sơn', 36.6953, 137.2113), 1034814, ''),
    ('17', '石川', 'いしかわ', 'Ishikawa', 'Ishikawa', 'Thạch Xuyên', 'ken',
     ('金沢', 'かなざわ', 'Kanazawa', 'Kanazawa', 'Kim Trạch', 36.5613, 136.6562), 1132526, ''),
    ('18', '福井', 'ふくい', 'Fukui', 'Fukui', 'Phúc Tỉnh', 'ken',
     ('福井', 'ふくい', 'Fukui', 'Fukui', 'Phúc Tỉnh', 36.0641, 136.2196), 766863, ''),
    ('19', '山梨', 'やまなし', 'Yamanashi', 'Yamanashi', 'Sơn Lê', 'ken',
     ('甲府', 'こうふ', 'Kōfu', 'Kofu', 'Giáp Phủ', 35.6623, 138.5683), 809974,
     'Shares Mount Fuji with Shizuoka.'),
    ('20', '長野', 'ながの', 'Nagano', 'Nagano', 'Trường Dã', 'ken',
     ('長野', 'ながの', 'Nagano', 'Nagano', 'Trường Dã', 36.6485, 138.1950), 2048011,
     'Borders eight prefectures, more than any other.'),
    ('21', '岐阜', 'ぎふ', 'Gifu', 'Gifu', 'Kỳ Phụ', 'ken',
     ('岐阜', 'ぎふ', 'Gifu', 'Gifu', 'Kỳ Phụ', 35.4233, 136.7606), 1978742, ''),
    ('22', '静岡', 'しずおか', 'Shizuoka', 'Shizuoka', 'Tĩnh Cương', 'ken',
     ('静岡', 'しずおか', 'Shizuoka', 'Shizuoka', 'Tĩnh Cương', 34.9756, 138.3828), 3633202,
     'Shares Mount Fuji with Yamanashi.'),
    ('23', '愛知', 'あいち', 'Aichi', 'Aichi', 'Ái Tri', 'ken',
     ('名古屋', 'なごや', 'Nagoya', 'Nagoya', 'Danh Cổ Ốc', 35.1815, 136.9066), 7542415,
     'The fourth most populous prefecture.'),
    # V. Kinki
    ('24', '三重', 'みえ', 'Mie', 'Mie', 'Tam Trùng', 'ken',
     ('津', 'つ', 'Tsu', 'Tsu', 'Tân', 34.7303, 136.5086), 1770254,
     'Counted in Kinki here, as in the usual eight regions; sometimes grouped with Chūbu (Tōkai). Its capital Tsu has the shortest name of any city in Japan.'),
    ('25', '滋賀', 'しが', 'Shiga', 'Shiga', 'Tư Hạ', 'ken',
     ('大津', 'おおつ', 'Ōtsu', 'Otsu', 'Đại Tân', 35.0045, 135.8686), 1413610,
     'Lake Biwa, the largest lake in Japan, fills about a sixth of it.'),
    ('26', '京都', 'きょうと', 'Kyōto', 'Kyoto', 'Kinh Đô', 'fu',
     ('京都', 'きょうと', 'Kyōto', 'Kyoto', 'Kinh Đô', 35.0116, 135.7681), 2578087,
     'Its capital was the seat of the emperor for over a thousand years, until 1869.'),
    ('27', '大阪', 'おおさか', 'Ōsaka', 'Osaka', 'Đại Phản', 'fu',
     ('大阪', 'おおさか', 'Ōsaka', 'Osaka', 'Đại Phản', 34.6937, 135.5023), 8837685,
     'The third most populous prefecture, and the second smallest by area.'),
    ('28', '兵庫', 'ひょうご', 'Hyōgo', 'Hyogo', 'Binh Khố', 'ken',
     ('神戸', 'こうべ', 'Kōbe', 'Kobe', 'Thần Hộ', 34.6901, 135.1955), 5465002,
     'Reaches from the Sea of Japan to the Inland Sea, and includes Awaji Island.'),
    ('29', '奈良', 'なら', 'Nara', 'Nara', 'Nại Lương', 'ken',
     ('奈良', 'なら', 'Nara', 'Nara', 'Nại Lương', 34.6851, 135.8048), 1324473,
     'Its capital was Japan’s capital from 710 to 784.'),
    ('30', '和歌山', 'わかやま', 'Wakayama', 'Wakayama', 'Hòa Ca Sơn', 'ken',
     ('和歌山', 'わかやま', 'Wakayama', 'Wakayama', 'Hòa Ca Sơn', 34.2260, 135.1675), 922584, ''),
    # VI. Chūgoku
    ('31', '鳥取', 'とっとり', 'Tottori', 'Tottori', 'Điểu Thủ', 'ken',
     ('鳥取', 'とっとり', 'Tottori', 'Tottori', 'Điểu Thủ', 35.5011, 134.2351), 553407,
     'The least populous prefecture.'),
    ('32', '島根', 'しまね', 'Shimane', 'Shimane', 'Đảo Căn', 'ken',
     ('松江', 'まつえ', 'Matsue', 'Matsue', 'Tùng Giang', 35.4723, 133.0505), 671126,
     'Claims Takeshima (Dokdo), which South Korea administers; it is not drawn here.'),
    ('33', '岡山', 'おかやま', 'Okayama', 'Okayama', 'Cương Sơn', 'ken',
     ('岡山', 'おかやま', 'Okayama', 'Okayama', 'Cương Sơn', 34.6551, 133.9195), 1888432, ''),
    ('34', '広島', 'ひろしま', 'Hiroshima', 'Hiroshima', 'Quảng Đảo', 'ken',
     ('広島', 'ひろしま', 'Hiroshima', 'Hiroshima', 'Quảng Đảo', 34.3853, 132.4553), 2799702, ''),
    ('35', '山口', 'やまぐち', 'Yamaguchi', 'Yamaguchi', 'Sơn Khẩu', 'ken',
     ('山口', 'やまぐち', 'Yamaguchi', 'Yamaguchi', 'Sơn Khẩu', 34.1859, 131.4714), 1342059,
     'The western tip of Honshu, across the Kanmon Strait from Kyushu.'),
    # VII. Shikoku
    ('36', '徳島', 'とくしま', 'Tokushima', 'Tokushima', 'Đức Đảo', 'ken',
     ('徳島', 'とくしま', 'Tokushima', 'Tokushima', 'Đức Đảo', 34.0703, 134.5548), 719559, ''),
    ('37', '香川', 'かがわ', 'Kagawa', 'Kagawa', 'Hương Xuyên', 'ken',
     ('高松', 'たかまつ', 'Takamatsu', 'Takamatsu', 'Cao Tùng', 34.3428, 134.0466), 950244,
     'The smallest prefecture by area.'),
    ('38', '愛媛', 'えひめ', 'Ehime', 'Ehime', 'Ái Viện', 'ken',
     ('松山', 'まつやま', 'Matsuyama', 'Matsuyama', 'Tùng Sơn', 33.8392, 132.7657), 1334841, ''),
    ('39', '高知', 'こうち', 'Kōchi', 'Kochi', 'Cao Tri', 'ken',
     ('高知', 'こうち', 'Kōchi', 'Kochi', 'Cao Tri', 33.5597, 133.5311), 691527, ''),
    # VIII. Kyūshū-Okinawa
    ('40', '福岡', 'ふくおか', 'Fukuoka', 'Fukuoka', 'Phúc Cương', 'ken',
     ('福岡', 'ふくおか', 'Fukuoka', 'Fukuoka', 'Phúc Cương', 33.5904, 130.4017), 5135214,
     'The most populous prefecture outside Honshu.'),
    ('41', '佐賀', 'さが', 'Saga', 'Saga', 'Tá Hạ', 'ken',
     ('佐賀', 'さが', 'Saga', 'Saga', 'Tá Hạ', 33.2494, 130.2988), 811442, ''),
    ('42', '長崎', 'ながさき', 'Nagasaki', 'Nagasaki', 'Trường Kỳ', 'ken',
     ('長崎', 'ながさき', 'Nagasaki', 'Nagasaki', 'Trường Kỳ', 32.7503, 129.8779), 1312317,
     'Has more islands than any other prefecture, among them Tsushima and the Gotō Islands.'),
    ('43', '熊本', 'くまもと', 'Kumamoto', 'Kumamoto', 'Hùng Bản', 'ken',
     ('熊本', 'くまもと', 'Kumamoto', 'Kumamoto', 'Hùng Bản', 32.8031, 130.7079), 1738301, ''),
    ('44', '大分', 'おおいた', 'Ōita', 'Oita', 'Đại Phân', 'ken',
     ('大分', 'おおいた', 'Ōita', 'Oita', 'Đại Phân', 33.2382, 131.6126), 1123852, ''),
    ('45', '宮崎', 'みやざき', 'Miyazaki', 'Miyazaki', 'Cung Kỳ', 'ken',
     ('宮崎', 'みやざき', 'Miyazaki', 'Miyazaki', 'Cung Kỳ', 31.9077, 131.4202), 1069576, ''),
    ('46', '鹿児島', 'かごしま', 'Kagoshima', 'Kagoshima', 'Lộc Nhi Đảo', 'ken',
     ('鹿児島', 'かごしま', 'Kagoshima', 'Kagoshima', 'Lộc Nhi Đảo', 31.5966, 130.5571), 1588256,
     'Includes Yakushima and the Amami Islands.'),
    ('47', '沖縄', 'おきなわ', 'Okinawa', 'Okinawa', 'Xung Thằng', 'ken',
     ('那覇', 'なは', 'Naha', 'Naha', 'Na Bá', 26.2124, 127.6809), 1467480,
     'The southernmost prefecture: the Ryukyu Islands south of Amami. Includes the Senkaku Islands, which Japan administers and China and Taiwan claim.'),
]
REGION_SPANS = [(1, 1), (2, 7), (8, 14), (15, 23), (24, 30), (31, 35), (36, 39), (40, 47)]
TOTAL = 126146099                    # 2020 census, final: the population of Japan, 1 October 2020

# Tokyo's seat of government (see the docstring): Shinjuku ward.
TOKYO_SEAT = {'ja': '新宿', 'kana': 'しんじゅく', 'ro': 'Shinjuku', 'en': 'Shinjuku', 'hv': 'Tân Túc', 'lat': 35.6895, 'lon': 139.6917}

# Hán-Việt readings that are rare or that could not be confirmed against a dictionary here
# (character: reading used). 栃 has none at all (Tochigi's hv is left empty).
UNSURE_HV = {
    '札幌': 'Trát Hoảng (幌 hoảng)',
    '茨城': 'Tì Thành (茨 tì)',
    '埼玉': 'Kỳ Ngọc (埼, a variant of 崎, read kỳ)',
    '新潟': 'Tân Tích (潟 tích)',
    '愛媛': 'Ái Viện (媛 viện; also read viên)',
    '大阪': 'Đại Phản (阪 phản)',
    '那覇': 'Na Bá (覇 = 霸 bá)',
    '宇都宮': 'Vũ Đô Cung',
    '沖縄': 'Xung Thằng (縄 = 繩 thằng)',
    '鹿児島': 'Lộc Nhi Đảo (児 = 兒 nhi)',
    '新宿': 'Tân Túc (宿 túc)',
}

# Natural Earth admin-1 codes (iso_3166_2) for the 47 prefectures: JP-01 ... JP-47.
NE_ISO = {f'JP-{i:02d}': f'{i:02d}' for i in range(1, 48)}

# Area in km²: GSI, 1 April 2021 (Japan Statistical Yearbook 2022, Table 1-3). See the docstring.
AREA = {
    '01': 83424.44, '02': 9645.64, '03': 15275.01, '04': 7282.29, '05': 11637.52, '06': 9323.15, '07': 13784.14,
    '08': 6097.39, '09': 6408.09, '10': 6362.28, '11': 3797.75, '12': 5157.50, '13': 2194.05, '14': 2416.10,
    '15': 12583.96, '16': 4247.58, '17': 4186.21, '18': 4190.52, '19': 4465.27, '20': 13561.56, '21': 10621.29,
    '22': 7777.36, '23': 5173.15, '24': 5774.49, '25': 4017.38, '26': 4612.20, '27': 1905.32, '28': 8400.95,
    '29': 3690.94, '30': 4724.65, '31': 3507.14, '32': 6707.89, '33': 7114.33, '34': 8479.22, '35': 6112.55,
    '36': 4146.76, '37': 1876.80, '38': 5676.15, '39': 7103.60, '40': 4986.53, '41': 2440.67, '42': 4130.98,
    '43': 7409.39, '44': 6340.70, '45': 7735.09, '46': 9187.06, '47': 2282.53,
}
AREA_TOTAL = 377976                  # the yearbook's national total, km² (rounded)


def full_name(ja, kind):
    """北海道 stays 北海道; the others add 都, 府 or 県."""
    return ja if kind == 'do' else ja + TYPES[kind]['ja']


def units():
    """The table as a list of dicts, numbered 1-47 and grouped into the eight regions."""
    out = []
    for i, row in enumerate(UNITS, 1):
        code, ja, kana, ro, en, hv, kind, cap, pop, note = row
        r = next(k for k, (a, b) in enumerate(REGION_SPANS) if a <= i <= b)
        t = TYPES[kind]
        u = {
            'c': code, 'ja': ja, 'full': full_name(ja, kind), 'kana': kana,
            'fullKana': kana if kind == 'do' else kana + t['kana'],
            'ro': ro, 'fullRo': ro if kind == 'do' else f"{ro}-{t['ro']}",
            'en': en, 'vi': en, 'hv': hv,
            'type': kind, 'typeEn': t['en'], 'city': cap is None,
            'cap': cap[0] if cap else '', 'capKana': cap[1] if cap else '', 'capRo': cap[2] if cap else '',
            'capEn': cap[3] if cap else '', 'capHv': cap[4] if cap else '',
            'capLL': [cap[5], cap[6]] if cap else None,
            'r': r, 'stt': i, 'pop': pop, 'area': AREA[code], 'note': note,
        }
        if code == '13': u['seat'] = {k: v for k, v in TOKYO_SEAT.items() if k not in ('lat', 'lon')}
        out.append(u)
    return out


# ---------------------------------------------------------------- kana -> Hepburn, for check()
_K = {}
for row, cons in (('あいうえお', ''), ('かきくけこ', 'k'), ('さしすせそ', 's'), ('たちつてと', 't'), ('なにぬねの', 'n'),
                  ('はひふへほ', 'h'), ('まみむめも', 'm'), ('らりるれろ', 'r'), ('がぎぐげご', 'g'), ('ざじずぜぞ', 'z'),
                  ('だぢづでど', 'd'), ('ばびぶべぼ', 'b'), ('ぱぴぷぺぽ', 'p')):
    for ch, v in zip(row, 'aiueo'): _K[ch] = cons + v
_K.update({'し': 'shi', 'ち': 'chi', 'つ': 'tsu', 'ふ': 'fu', 'じ': 'ji', 'ぢ': 'ji', 'づ': 'zu',
           'や': 'ya', 'ゆ': 'yu', 'よ': 'yo', 'わ': 'wa', 'を': 'o', 'ん': 'n'})
_SMALL = {'ゃ': 'a', 'ゅ': 'u', 'ょ': 'o'}


def hepburn(kana):
    """Hiragana → Hepburn with macrons for ō (おう, おお) and ū (うう). Enough for these names."""
    syl = []
    i = 0
    while i < len(kana):
        ch = kana[i]
        if ch in '・-': syl.append('-'); i += 1; continue
        if ch == 'っ': syl.append('Q'); i += 1; continue
        s = _K[ch]
        if i + 1 < len(kana) and kana[i + 1] in _SMALL:
            base = {'し': 'sh', 'ち': 'ch', 'じ': 'j'}.get(ch, s[:-1] + 'y')
            s = base + _SMALL[kana[i + 1]]; i += 1
        syl.append(s); i += 1
    out = ''
    for j, s in enumerate(syl):
        if s == 'Q': continue
        if j and syl[j - 1] == 'Q': s = ('t' if s.startswith('ch') else s[0]) + s
        if out.endswith('o') and s in ('u', 'o') and not out.endswith('-'): out = out[:-1] + 'ō'; continue
        if out.endswith('u') and s == 'u': out = out[:-1] + 'ū'; continue
        out += s
    return out


def all_characters():
    """Every character the app shows for Japan that the Latin font may lack: kanji, kana, the
    middle dot and the Latin letters with macrons (for the Japanese font subset)."""
    text = []
    for u in units():
        text += [u['ja'], u['full'], u['kana'], u['fullKana'], u['ro'], u['fullRo'], u['cap'], u['capKana'], u['capRo'], u['note']]
    for r in REGIONS: text += [r['ja'], r['kana'], r['ro'], r.get('note', '')]
    for t in TYPES.values(): text += [t['ja'], t['kana'], t['ro']]
    text += list(TOKYO_SEAT.values())[:3] + ['日本', 'にほん', '都道府県', 'とどうふけん', '地方']
    chars = set(''.join(str(x) for x in text))
    keep = lambda ch: ('\u3040' <= ch <= '\u30ff' or '\u4e00' <= ch <= '\u9fff' or ch in '・々'
                       or (ch.isalpha() and unicodedata.decomposition(ch).endswith(' 0304')))
    return sorted(ch for ch in chars if keep(ch))


def check():
    us = units()
    assert len(us) == 47 and len({u['c'] for u in us}) == 47
    assert [u['c'] for u in us] == [f'{i:02d}' for i in range(1, 48)]
    assert sum(u['pop'] for u in us) == TOTAL, sum(u['pop'] for u in us)
    assert set(NE_ISO.values()) == {u['c'] for u in us}
    assert set(AREA) == {u['c'] for u in us}
    assert round(sum(AREA.values())) == AREA_TOTAL, sum(AREA.values())
    assert REGION_SPANS[0][0] == 1 and REGION_SPANS[-1][1] == 47 and len(REGION_SPANS) == len(REGIONS)
    assert all(a[1] + 1 == b[0] for a, b in zip(REGION_SPANS, REGION_SPANS[1:]))
    for u in us:
        assert u['kana'] and u['fullKana'] and u['ja'] and u['en'], u['c']
        assert hepburn(u['kana']).lower() == u['ro'].lower(), (u['kana'], hepburn(u['kana']), u['ro'])
        assert hepburn(u['fullKana']).lower() == u['fullRo'].lower().replace('-', ''), (u['fullKana'], u['fullRo'])
        if u['cap']:
            assert u['capKana'] and hepburn(u['capKana']).lower() == u['capRo'].lower(), (u['capKana'], u['capRo'])
            assert u['capLL'] and 24 < u['capLL'][0] < 46 and 122 < u['capLL'][1] < 146
        else:
            assert u['type'] == 'to'
        assert u['en'] == unicodedata.normalize('NFD', u['ro']).encode('ascii', 'ignore').decode().replace('ō', 'o'), u['en']
    for r in REGIONS: assert r['kana'] and hepburn(r['kana']).lower() == r['ro'].lower(), (r['kana'], r['ro'])
    for t in TYPES.values(): assert hepburn(t['kana']) == t['ro'], t
    capitals_differ = [u['capRo'] for u in us if u['cap'] and u['capRo'] != u['ro']]
    assert len(capitals_differ) == 17, capitals_differ
    return us


if __name__ == '__main__':
    us = check()
    print(f'{len(us)} prefectures, total {TOTAL:,}, area {sum(AREA.values()):,.2f} km², {len(all_characters())} distinct characters')
    print('characters:', ''.join(all_characters()))
    for u in us:
        cap = f"{u['cap']} {u['capRo']}" if u['cap'] else '(Shinjuku)'
        print(f"{u['stt']:>2} jp{u['c']} {REGIONS[u['r']]['num']:<4} {u['full']:　<5} {u['fullKana']:　<9} {u['fullRo']:<15} {u['en']:<10} "
              f"{u['hv']:<15} {cap:<16} {u['pop']:>12,} {u['area']:>10,.2f}")
    print('unsure Hán-Việt:', '; '.join(f'{k} {v}' for k, v in UNSURE_HV.items()))
