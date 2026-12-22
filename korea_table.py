#!/usr/bin/env python3
"""North Korea's 13 and South Korea's 16 first-level units: the data table used by build_data.py
(and by the Korean font subset). One file for both countries; each is its own learnable country.

Codes. In the data the code is the bare number, as for Japan; the app prefixes the country:
  South: 'kr' + the two-digit administrative code of the Ministry of the Interior and Safety
         (the same numbers as ISO 3166-2:KR, KR-11 Seoul ... KR-50 Jeju). Gangwon (51) and Jeonbuk
         (52) took new codes when they became special self-governing provinces (2023, 2024). The
         merged Jeonnam-Gwangju Integrated Special City (1 July 2026) has the new code 12, as used
         in the boundary data (Statistics Korea SGIS boundaries, vuski/admdongkor ver20261001, whose
         notes say that the province and district codes were revised for the merger). ISO 3166-2 had
         not yet listed it when this was written.
  North: 'kp' + the ISO 3166-2:KP number (KP-01 Pyongyang ... KP-10 Ryanggang, KP-13 Rason,
         KP-14 Nampho, KP-15 Kaesong, added by ISO on 2022-11-29).

Romanisation. 'ro' is what the app shows, the base name without the type word:
  South: Revised Romanization (the official system of the Republic of Korea since 2000).
  North: the DPRK's own official romanization as used in its English-language publications
         (KCNA, Foreign Languages Publishing House), without breves: Phyongyang, Phyongannam,
         Hamgyongbuk, Ryanggang, Nampho. 'en' follows the same spelling (South Phyongan).
  'rr' is the Revised Romanization of the base name for both countries, 'mr' McCune–Reischauer
  with breves and apostrophes, also of the base name: the convention drops the type word
  (-do, -namdo/-bukto become -nam/-buk: Hamgyŏngnam, not Hamgyŏng-namdo). 'alt' holds other accepted Latin spellings (old South spellings
  such as Pusan, Taegu, Inchon, Kwangju, Cheju, Kyonggi; common variants such as Pyongyang);
  'altKo' other accepted Hangul forms.

Hanja. 'hanja' is the full official name in Hanja (matching 'hangul'), 'hanjaBase' the base name;
'' where the name has none (Seoul). 'hv' is the Hán-Việt reading of 'hanjaBase'; uncertain readings
are listed in UNSURE_HV.

Population.
  South: 2020 Population and Housing Census (register-based), 1 November 2020, Statistics Korea
         (KOSTAT), by province as in 2020; check() asserts the official total 51,829,136. The
         merged Jeonnam-Gwangju unit is Gwangju (1,477,573) + South Jeolla (1,788,807). Daegu and
         North Gyeongsang are 2020 figures, before Gunwi County moved from the second to the first
         on 1 July 2023 (noted on both).
  North: 2008 Population Census, 1 October 2008, Central Bureau of Statistics of the DPRK with
         UNFPA (national report, Table 2). The 702,372 people counted in military camps are not
         allocated to provinces; the 23,349,859 civilians are. The census counted Rason, Nampho and
         Kaesong inside North Hamgyong, South Phyongan and North Hwanghae, and Kangnam, Junghwa and
         Sangwon inside Pyongyang. Its own city and county rows are regrouped here to the units as
         drawn (see NK_2008 below); check() asserts that each 2008 province adds up to its census
         total and that the 13 units add up to 23,349,859, and that with the military 24,052,231.

Area (km², as published).
  South: Ministry of Land, Infrastructure and Transport, Cadastral Statistics (지적통계), registered
         land as at 31 December 2024 (published 2025); check() asserts the national 100,459.81.
         Jeonnam-Gwangju = Gwangju 500.95 + South Jeolla 12,363.11. North Gyeongsang and Daegu
         already reflect Gunwi's move.
  North: Statistics Korea, "Major Statistical Indicators of North Korea 2019" (북한의 주요통계지표),
         Table 1-5, area by province in 2018 (source line: the DPRK Central Bureau of Statistics);
         check() asserts the 2018 total 123,214. In 2018 Kaesong was still part of North Hwanghae
         (10,315 km² together), so neither has a published area of its own: both are None, with a note.

Regions.
  South: the six used in the plan and in everyday use: Capital Area (Sudogwon), Gangwon,
         Chungcheong, Honam, Yeongnam, Jeju.
  North: four groups built from the traditional regions of the peninsula (Kwanso, Haeso,
         Kwandong, Kwanbuk and Kwannam), which Korean geography still uses and which the
         Wikipedia/Ministry of Unification province tables give for each province: Kwanso (the
         northwest: Pyongyang, Nampho, the Phyongans, Jagang), Haeso (Hwanghae, with Kaesong, which
         lay in Kyonggi before 1945 but is now bounded by North Hwanghae), Kwandong (Kangwon) and
         the Northeast (Kwannam and Kwanbuk together: South Hamgyong, Ryanggang, North Hamgyong,
         Rason).

Capitals. City-type units (special, metropolitan, directly governed, integrated) have no separate
capital: city=True and cap '', as for China's municipalities. Jeonnam-Gwangju's government works
from three offices (Gwangju, Muan, Suncheon) and its main seat is disputed, which the note says.
capLL: city-centre coordinates written from memory, each checked to lie inside that city's
polygon in the boundary data (SGIS for the South, OCHA for the North).
"""
import unicodedata

REGIONS_KR = [
    {'num': 'I', 'hangul': '수도권', 'hanja': '首都圈', 'ro': 'Sudogwon', 'en': 'Capital Area', 'short': 'Capital Area', 'vi': 'Vùng thủ đô',
     'note': 'Seoul, Incheon and Gyeonggi: about half of South Korea’s people.'},
    {'num': 'II', 'hangul': '강원권', 'hanja': '江原圈', 'ro': 'Gangwon', 'en': 'Gangwon', 'short': 'Gangwon', 'vi': 'Gangwon',
     'note': 'One province, which is also its own region.'},
    {'num': 'III', 'hangul': '충청권', 'hanja': '忠淸圈', 'ro': 'Chungcheong', 'en': 'Chungcheong', 'short': 'Chungcheong', 'vi': 'Chungcheong'},
    {'num': 'IV', 'hangul': '호남권', 'hanja': '湖南圈', 'ro': 'Honam', 'en': 'Honam', 'short': 'Honam', 'vi': 'Honam',
     'note': 'The Jeolla provinces, in the southwest.'},
    {'num': 'V', 'hangul': '영남권', 'hanja': '嶺南圈', 'ro': 'Yeongnam', 'en': 'Yeongnam', 'short': 'Yeongnam', 'vi': 'Yeongnam',
     'note': 'The Gyeongsang provinces, in the southeast.'},
    {'num': 'VI', 'hangul': '제주권', 'hanja': '濟州圈', 'ro': 'Jeju', 'en': 'Jeju', 'short': 'Jeju', 'vi': 'Jeju',
     'note': 'One province, which is also its own region.'},
]
REGIONS_KP = [
    {'num': 'I', 'hangul': '관서', 'hanja': '關西', 'ro': 'Kwanso', 'en': 'Northwest (Kwanso)', 'short': 'Northwest', 'vi': 'Tây Bắc (Quan Tây)',
     'note': 'The traditional Kwanso region: Pyongyang, Nampho, the two Phyongan provinces and Jagang.'},
    {'num': 'II', 'hangul': '해서', 'hanja': '海西', 'ro': 'Haeso', 'en': 'Hwanghae (Haeso)', 'short': 'Hwanghae', 'vi': 'Hwanghae (Hải Tây)',
     'note': 'The two Hwanghae provinces, with Kaesong, which lay in Kyonggi province before 1945.'},
    {'num': 'III', 'hangul': '관동', 'hanja': '關東', 'ro': 'Kwandong', 'en': 'Kangwon (Kwandong)', 'short': 'Kangwon', 'vi': 'Kangwon (Quan Đông)',
     'note': 'One province, which is also its own group.'},
    {'num': 'IV', 'hangul': '관북·관남', 'hanja': '關北·關南', 'ro': 'Kwanbuk-Kwannam', 'en': 'Northeast (Kwanbuk and Kwannam)', 'short': 'Northeast',
     'vi': 'Đông Bắc (Quan Bắc, Quan Nam)',
     'note': 'The traditional Kwannam (South Hamgyong, Ryanggang) and Kwanbuk (North Hamgyong, Rason) regions together.'},
]

# Type words: (RR, Hangul, Hanja, English)
TYPES = {
    'teukbyeolsi': ('특별시', '特別市', 'Special City'),
    'gwangyeoksi': ('광역시', '廣域市', 'Metropolitan City'),
    'teukbyeoljachisi': ('특별자치시', '特別自治市', 'Special Self-Governing City'),
    'tonghapteukbyeolsi': ('통합특별시', '統合特別市', 'Integrated Special City'),
    'do': ('도', '道', 'Province'),
    'teukbyeoljachido': ('특별자치도', '特別自治道', 'Special Self-Governing Province'),
    'jikhalsi': ('직할시', '直轄市', 'Directly Governed City'),
}

# One row per unit, in region order. Fields:
# code, hangul base, short, hanja base, ro, rr, mr, alt (Latin), altKo, en, vi, hv, type,
# capital (hangul, hanja, ro, en, hv, capAlt, lon, lat) or None, region index, note
KR = [
    # I. Capital Area
    ('11', '서울', '서울', '', 'Seoul', 'Seoul', 'Sŏul', ['Soul', 'Seoul City'], ['서울시'], 'Seoul', 'Seoul', '', 'teukbyeolsi', None, 0,
     'Capital of South Korea; nearly a fifth of the country’s people live here.'),
    ('28', '인천', '인천', '仁川', 'Incheon', 'Incheon', "Inch'ŏn", ['Inchon', "Inch'on", 'Chemulpo'], ['인천시'], 'Incheon', 'Incheon', 'Nhân Xuyên',
     'gwangyeoksi', None, 0,
     'Includes Incheon International Airport on Yeongjongdo and the islands near the North, among them Baengnyeongdo and Yeonpyeongdo.'),
    ('41', '경기', '경기', '京畿', 'Gyeonggi', 'Gyeonggi', 'Kyŏnggi', ['Kyonggi', 'Kyunggi', 'Gyeonggi-do'], ['경기도'], 'Gyeonggi', 'Gyeonggi', 'Kinh Kỳ',
     'do', ('수원', '水原', 'Suwon', 'Suwon', 'Thủy Nguyên', ['Suweon'], 127.0286, 37.2636), 0,
     'The most populous unit; it surrounds Seoul and most of Incheon. Its government sits in Suwon.'),
    # II. Gangwon
    ('51', '강원', '강원', '江原', 'Gangwon', 'Gangwon', 'Kangwŏn', ['Kangwon', 'Gangwon State', 'Gangwon-do'], ['강원도'], 'Gangwon', 'Gangwon', 'Giang Nguyên',
     'teukbyeoljachido', ('춘천', '春川', 'Chuncheon', 'Chuncheon', 'Xuân Xuyên', ['Chunchon', "Ch'unch'on"], 127.7298, 37.8813), 1,
     'Became Gangwon Special Self-Governing Province (Gangwon State) on 11 June 2023. North Korea has its own Kangwon Province north of the DMZ.'),
    # III. Chungcheong
    ('30', '대전', '대전', '大田', 'Daejeon', 'Daejeon', 'Taejŏn', ['Taejon', 'Daejon'], ['대전시'], 'Daejeon', 'Daejeon', 'Đại Điền',
     'gwangyeoksi', None, 2,
     'A science and research city: Daedeok Innopolis and KAIST are here.'),
    ('36', '세종', '세종', '世宗', 'Sejong', 'Sejong', 'Sejong', ['Sejong City'], ['세종시'], 'Sejong', 'Sejong', 'Thế Tông',
     'teukbyeoljachisi', None, 2,
     'A planned administrative city, created in 2012; many government ministries have moved there.'),
    ('43', '충청북', '충북', '忠淸北', 'Chungcheongbuk', 'Chungcheongbuk', "Ch'ungch'ŏngbuk", ['Chungbuk', 'Chungchongbuk', 'Chungcheongbuk-do'],
     ['충청북도'], 'North Chungcheong', 'Chungcheong Bắc', 'Trung Thanh Bắc',
     'do', ('청주', '淸州', 'Cheongju', 'Cheongju', 'Thanh Châu', ['Chongju', "Ch'ŏngju"], 127.4890, 36.6424), 2,
     'The only province of South Korea with no coast.'),
    ('44', '충청남', '충남', '忠淸南', 'Chungcheongnam', 'Chungcheongnam', "Ch'ungch'ŏngnam", ['Chungnam', 'Chungchongnam', 'Chungcheongnam-do'],
     ['충청남도'], 'South Chungcheong', 'Chungcheong Nam', 'Trung Thanh Nam',
     'do', ('홍성', '洪城', 'Hongseong', 'Hongseong', 'Hồng Thành', ['Hongsong', 'Naepo'], 126.6727, 36.6588), 2,
     'Its government moved from Daejeon to Naepo New Town in Hongseong County in 2013.'),
    # IV. Honam
    ('52', '전북', '전북', '全北', 'Jeonbuk', 'Jeonbuk', 'Chŏnbuk', ['Chonbuk', 'Jeollabuk', 'Chollabuk', 'Jeonbuk State', 'North Jeolla'],
     ['전라북도', '전북도'], 'Jeonbuk', 'Jeonbuk (Jeolla Bắc)', 'Toàn Bắc',
     'teukbyeoljachido', ('전주', '全州', 'Jeonju', 'Jeonju', 'Toàn Châu', ['Chonju', 'Chŏnju'], 127.1480, 35.8242), 3,
     'Formerly North Jeolla Province; became Jeonbuk Special Self-Governing Province (Jeonbuk State) on 18 January 2024.'),
    ('12', '전남광주', '전남광주', '全南光州', 'Jeonnam-Gwangju', 'Jeonnamgwangju', 'Chŏnnam-Kwangju',
     ['Jeonnam Gwangju', 'Chonnam-Kwangju', 'Gwangju', 'Kwangju', 'Jeonnam', 'Jeollanam', 'Chollanam', 'South Jeolla', 'Gwangju Special City'],
     ['광주특별시', '전남광주특별시', '광주', '전남', '전라남도', '광주광역시'], 'Jeonnam-Gwangju', 'Jeonnam-Gwangju', 'Toàn Nam Quang Châu',
     'tonghapteukbyeolsi', None, 3,
     'Formed on 1 July 2026 by merging Gwangju Metropolitan City and South Jeolla Province under the Special Act on the Establishment of the Jeonnam-Gwangju Integrated Special City. Population is Gwangju plus South Jeolla in 2020; its government works from offices in Gwangju, Muan and Suncheon, and the main seat is still disputed.'),
    # V. Yeongnam
    ('26', '부산', '부산', '釜山', 'Busan', 'Busan', 'Pusan', ['Pusan'], ['부산시'], 'Busan', 'Busan', 'Phủ Sơn',
     'gwangyeoksi', None, 4,
     'South Korea’s second-largest city and its busiest port.'),
    ('27', '대구', '대구', '大邱', 'Daegu', 'Daegu', 'Taegu', ['Taegu'], ['대구시'], 'Daegu', 'Daegu', 'Đại Khâu',
     'gwangyeoksi', None, 4,
     'Gunwi County joined it from North Gyeongsang on 1 July 2023, which tripled its area; the 2020 population shown is without Gunwi.'),
    ('31', '울산', '울산', '蔚山', 'Ulsan', 'Ulsan', 'Ulsan', [], ['울산시'], 'Ulsan', 'Ulsan', 'Úy Sơn',
     'gwangyeoksi', None, 4,
     'An industrial city: Hyundai’s main car plant and shipyard are here.'),
    ('47', '경상북', '경북', '慶尙北', 'Gyeongsangbuk', 'Gyeongsangbuk', 'Kyŏngsangbuk', ['Gyeongbuk', 'Kyongsangbuk', 'Kyungsangbuk', 'Gyeongsangbuk-do'],
     ['경상북도'], 'North Gyeongsang', 'Gyeongsang Bắc', 'Khánh Thượng Bắc',
     'do', ('안동', '安東', 'Andong', 'Andong', 'An Đông', [], 128.7294, 36.5684), 4,
     'The largest unit by area. Includes Ulleungdo and Dokdo, which Japan claims as Takeshima; Dokdo is too small to draw. Its 2020 population includes Gunwi, which moved to Daegu in 2023.'),
    ('48', '경상남', '경남', '慶尙南', 'Gyeongsangnam', 'Gyeongsangnam', 'Kyŏngsangnam', ['Gyeongnam', 'Kyongsangnam', 'Kyungsangnam', 'Gyeongsangnam-do'],
     ['경상남도'], 'South Gyeongsang', 'Gyeongsang Nam', 'Khánh Thượng Nam',
     'do', ('창원', '昌原', 'Changwon', 'Changwon', 'Xương Nguyên', ["Ch'angwŏn", 'Changweon'], 128.6811, 35.2280), 4,
     'Its government moved from Busan to Changwon in 1983.'),
    # VI. Jeju
    ('50', '제주', '제주', '濟州', 'Jeju', 'Jeju', 'Cheju', ['Cheju', 'Jeju-do', 'Jeju Island'], ['제주도'], 'Jeju', 'Jeju', 'Tế Châu',
     'teukbyeoljachido', ('제주', '濟州', 'Jeju', 'Jeju City', 'Tế Châu', ['Cheju'], 126.5312, 33.4996), 5,
     'Jeju Island, the largest island of South Korea, with smaller islands such as Udo and Marado, the southernmost point.'),
]

KP = [
    # I. Kwanso
    ('01', '평양', '평양', '平壤', 'Phyongyang', 'Pyeongyang', "P'yŏngyang", ['Pyongyang', "P'yongyang", 'Pyeongyang'], ['평양시'],
     'Pyongyang', 'Bình Nhưỡng', 'Bình Nhưỡng', 'jikhalsi', None, 0,
     'Capital of North Korea. Population: 2008 census, without Kangnam, Junghwa and Sangwon counties, which moved to North Hwanghae in 2010; a 2012 report says Kangnam later returned, but the boundary data still draws it in North Hwanghae.'),
    ('14', '남포', '남포', '南浦', 'Nampho', 'Nampo', "Namp'o", ['Nampo', "Namp'o", 'Chinnampo'], ['남포시'],
     'Nampho', 'Nampo', 'Nam Phố', 'teukbyeolsi', None, 0,
     'Pyongyang’s port on the Taedong estuary. Became a special city in 2010 with five counties from South Phyongan; population is the 2008 census figures of Nampho city and those counties added together.'),
    ('02', '평안남', '평남', '平安南', 'Phyongannam', 'Pyeongannam', "P'yŏngannam", ['Pyongannam', 'South Pyongan', 'Pyeongannam', 'Pyongan-namdo'],
     ['평안남도'], 'South Phyongan', 'Pyongan Nam', 'Bình An Nam',
     'do', ('평성', '平城', 'Phyongsong', 'Pyongsong', 'Bình Thành', ['Pyongsong', 'Pyeongseong', "P'yŏngsŏng"], 125.9139, 39.2461), 0,
     'The most populous province. Population: 2008 census, without Nampho and the five counties that joined it in 2010.'),
    ('03', '평안북', '평북', '平安北', 'Phyonganbuk', 'Pyeonganbuk', "P'yŏnganbuk", ['Pyonganbuk', 'North Pyongan', 'Pyeonganbuk', 'Pyongan-bukto'],
     ['평안북도'], 'North Phyongan', 'Pyongan Bắc', 'Bình An Bắc',
     'do', ('신의주', '新義州', 'Sinuiju', 'Sinuiju', 'Tân Nghĩa Châu', ['Sinuiju', 'Sineuiju', 'Sinŭiju'], 124.3986, 40.1006), 0,
     'Its capital Sinuiju faces Dandong in China across the Yalu (Amnok) River.'),
    ('04', '자강', '자강', '慈江', 'Jagang', 'Jagang', 'Chagang', ['Chagang', 'Jagang-do'], ['자강도'],
     'Jagang', 'Chagang', 'Từ Giang',
     'do', ('강계', '江界', 'Kanggye', 'Kanggye', 'Giang Giới', ['Ganggye'], 126.5944, 40.9667), 0,
     'A mountainous province on the Yalu River, the border with China.'),
    # II. Haeso
    ('05', '황해남', '황남', '黃海南', 'Hwanghaenam', 'Hwanghaenam', 'Hwanghaenam', ['South Hwanghae', 'Hwanghae-namdo'], ['황해남도'],
     'South Hwanghae', 'Hwanghae Nam', 'Hoàng Hải Nam',
     'do', ('해주', '海州', 'Haeju', 'Haeju', 'Hải Châu', [], 125.7147, 38.0406), 1,
     'North Korea’s main rice-growing province, on the Yellow Sea.'),
    ('06', '황해북', '황북', '黃海北', 'Hwanghaebuk', 'Hwanghaebuk', 'Hwanghaebuk', ['North Hwanghae', 'Hwanghae-bukto'], ['황해북도'],
     'North Hwanghae', 'Hwanghae Bắc', 'Hoàng Hải Bắc',
     'do', ('사리원', '沙里院', 'Sariwon', 'Sariwon', 'Sa Lý Viện', ['Sariweon', 'Sariwŏn'], 125.7558, 38.5072), 1,
     'Gained Kangnam, Junghwa and Sangwon from Pyongyang in 2010 and lost Kaesong in 2019. Population: 2008 census regrouped to today’s boundaries. No area is published for its present extent (10,315 km² in 2018, with Kaesong).'),
    ('15', '개성', '개성', '開城', 'Kaesong', 'Gaeseong', 'Kaesŏng', ['Gaeseong', 'Kaesung', 'Kaesong City'], ['개성시', '개성특급시'],
     'Kaesong', 'Kaesong', 'Khai Thành', 'teukbyeolsi', None, 1,
     'Capital of the Koryo dynasty, next to the DMZ. A special-level city (개성특급시) under North Hwanghae from 2003; left it as a province-level special city in 2019 (the DPRK itself writes 개성시) and later took in Jangphung County; population is the 2008 census figures of Kaesong city and Jangphung added together. No official area has been published for it.'),
    # III. Kwandong
    ('07', '강원', '강원', '江原', 'Kangwon', 'Gangwon', 'Kangwŏn', ['Gangwon', 'Kangwon-do'], ['강원도'],
     'Kangwon', 'Kangwon', 'Giang Nguyên',
     'do', ('원산', '元山', 'Wonsan', 'Wonsan', 'Nguyên Sơn', ['Wŏnsan', 'Weonsan'], 127.4433, 39.1528), 2,
     'Includes Mount Kumgang. South Korea has its own Gangwon, south of the DMZ.'),
    # IV. Northeast
    ('08', '함경남', '함남', '咸鏡南', 'Hamgyongnam', 'Hamgyeongnam', 'Hamgyŏngnam', ['Hamgyeongnam', 'South Hamgyong', 'Hamgyong-namdo'], ['함경남도'],
     'South Hamgyong', 'Hamgyong Nam', 'Hàm Kính Nam',
     'do', ('함흥', '咸興', 'Hamhung', 'Hamhung', 'Hàm Hưng', ['Hamheung', 'Hamhŭng'], 127.5364, 39.9183), 3,
     'The largest unit of North Korea by area; Hamhung is its second-largest city.'),
    ('10', '량강', '량강', '兩江', 'Ryanggang', 'Ryanggang', 'Ryanggang', ['Yanggang', 'Ryanggang-do', 'Yanggang-do'], ['량강도', '양강도', '양강'],
     'Ryanggang', 'Ryanggang', 'Lưỡng Giang',
     'do', ('혜산', '惠山', 'Hyesan', 'Hyesan', 'Huệ Sơn', [], 128.1927, 41.3918), 3,
     'Named for its two rivers, the Yalu and the Tumen. Includes Mount Paektu, the highest peak of Korea; the least populous province. South Korea writes it 양강 (Yanggang).'),
    ('09', '함경북', '함북', '咸鏡北', 'Hamgyongbuk', 'Hamgyeongbuk', 'Hamgyŏngbuk', ['Hamgyeongbuk', 'North Hamgyong', 'Hamgyong-bukto'], ['함경북도'],
     'North Hamgyong', 'Hamgyong Bắc', 'Hàm Kính Bắc',
     'do', ('청진', '淸津', 'Chongjin', 'Chongjin', 'Thanh Tân', ['Cheongjin', "Ch'ŏngjin"], 129.7758, 41.7956), 3,
     'The northernmost province. Population: 2008 census, without Rason, which the census counted in it.'),
    ('13', '라선', '라선', '羅先', 'Rason', 'Raseon', 'Rasŏn', ['Raseon', 'Naseon', 'Najin-Sonbong', 'Rajin-Sonbong'], ['나선', '라선시', '나선시', '라진선봉'],
     'Rason', 'Rason', 'La Tiên', 'teukbyeolsi', None, 3,
     'A special economic zone at the far northeast corner, the only part of North Korea that borders Russia. South Korea writes it 나선 (Naseon).'),
]

# Population, 2020 census (South, 2020 provinces) and the regrouped 2008 census (North).
POP_KR_2020 = {
    '11': 9586195, '26': 3349016, '27': 2410700, '28': 2945454, 'gwangju': 1477573, '30': 1488435, '31': 1135423,
    '36': 353933, '41': 13511676, '51': 1521763, '43': 1632088, '44': 2176636, '52': 1802766, 'jeonnam': 1788807,
    '47': 2644757, '48': 3333056, '50': 670858,
}
TOTAL_KR = 51829136                     # 2020 Population and Housing Census, 1 November 2020

# The 2008 census (national report, Table 2), by the provinces of 2008, and the rows that moved.
NK_2008_PROV = {
    '01': 3255288, '02': 4051696, '03': 2728662, '04': 1299830, '05': 2310485, '06': 2113672, '07': 1477582,
    '08': 3066013, '09': 2327362, '10': 719269,
}
NK_2008_MOVED = {                       # census row: (2008 province, unit it is drawn in now, population)
    'Nampho City': ('02', '14', 366815), 'Kangso': ('02', '14', 191356), 'Taean': ('02', '14', 77219),
    'Onchon': ('02', '14', 149851), 'Ryonggang': ('02', '14', 58930), 'Chollima': ('02', '14', 139489),
    'Kaesong City': ('06', '15', 308440), 'Jangphung': ('06', '15', 69104),
    'Rason City': ('09', '13', 196954),
    'Kangnam': ('01', '06', 69279), 'Junghwa': ('01', '06', 77367), 'Sangwon': ('01', '06', 92831),
}
# Every row of the three provinces that gave or took the most, for the province sums in check().
NK_2008_ROWS = {
    '06': [307764, 128831, 308440, 69104, 155215, 73032, 124745, 110988, 73626, 100887, 76890, 66568, 63727, 120693,
           78573, 123646, 68216, 62727],
    '09': [196954, 207299, 153532, 64924, 136659, 104007, 82765, 146973, 112343, 20258, 139932, 67677, 65797, 99557,
           87757, 105909, 37876, 123721, 48958, 127893, 107327, 89244],
    '01': [131333, 321690, 148209, 181142, 143561, 195891, 47569, 115739, 143404, 147138, 105180, 207081, 140869,
           160032, 91791, 62790, 85624, 82548, 282681, 69279, 77367, 92831, 221539],
}
NK_CIVIL = 23349859                     # in households and institutions
NK_MILITARY = 702372                    # in military camps, not allocated to provinces
NK_TOTAL = 24052231

# Area, km² (see the docstring).
AREA_KR_2024 = {
    '11': 605.21, '26': 771.33, '28': 1069.51, '27': 1499.49, '30': 539.75, 'gwangju': 500.95, '31': 1062.90,
    '36': 465.01, '41': 10201.22, '51': 16830.76, '43': 7406.94, '44': 8247.73, '52': 8074.99, 'jeonnam': 12363.11,
    '47': 18428.07, '48': 10542.60, '50': 1850.24,
}
AREA_KR_TOTAL = 100459.81
AREA_KP_2018 = {                        # '06+15': North Hwanghae with Kaesong, as in 2018
    '01': 1849, '13': 904, '14': 1295, '02': 11497, '03': 12654, '08': 18601, '09': 15830, '05': 8494,
    '06+15': 10315, '07': 11097, '04': 16741, '10': 13937,
}
AREA_KP_TOTAL = 123214

# Hán-Việt readings that are uncommon or that could not be confirmed against a dictionary here.
UNSURE_HV = {
    '蔚山': 'Úy Sơn (蔚 úy; also read uất)',
    '京畿': 'Kinh Kỳ (畿 kỳ)',
    '慈江': 'Từ Giang (慈 từ)',
    '羅先': 'La Tiên (先 tiên); 羅先 joins the first syllables of 羅津 and 先鋒',
    '沙里院': 'Sa Lý Viện (里 lý)',
    '洪城': 'Hồng Thành',
    '全南光州': 'Toàn Nam Quang Châu (a new name, no settled Vietnamese form)',
}
# Vietnamese everyday names that follow Vietnamese Wikipedia's pattern (Pyongan Nam, Gyeongsang Bắc)
# rather than a source checked here.
UNSURE_VI = ['Chungcheong Bắc', 'Chungcheong Nam', 'Gyeongsang Bắc', 'Gyeongsang Nam', 'Jeonbuk (Jeolla Bắc)', 'Jeonnam-Gwangju',
             'Pyongan Nam', 'Pyongan Bắc', 'Hwanghae Nam', 'Hwanghae Bắc', 'Hamgyong Nam', 'Hamgyong Bắc']

# ---------------------------------------------------------------- boundary sources (used by build_data.py)
# South: Statistics Korea SGIS administrative-dong boundaries as republished by vuski/admdongkor
# (HangJeongDong_ver20261001.geojson, CC BY 4.0, from SGIS under KOGL Type 1); the 'sido' property
# is the unit code above.
# North: OCHA ROAP / WFP DPRK boundaries via geoBoundaries gbOpen (CC BY 3.0 IGO): ADM2 counties
# (2019, 179 units) grouped by the ADM1 province (2018, 11 units) that holds each, except the
# counties below, which belong to units that the ADM1 layer lacks (Rason) or that are newer than
# it (Kaesong special city, 2019, with Jangphung county). Nampho is in the ADM1 layer already.
OCHA_ADM1 = {
    'Pyongyang': '01', 'South Pyongan': '02', 'North Pyongan': '03', 'Jagang': '04', 'South Hwanghae': '05',
    'North Hwanghae': '06', 'Kangwon': '07', 'South Hamgyong': '08', 'North Hamgyong': '09', 'Ryanggang': '10',
    'Nampo': '14',
}
OCHA_ADM2_UNIT = {'Rason City': '13', 'Kaesong City': '15', 'Jangphung': '15'}
# Counties of Nampho in OCHA's ADM1 layer, checked by build_data.py against the 2010 change
# (Nampho city with Kangso, Taean, Onchon, Ryonggang and Chollima counties).
NAMPHO_COUNTIES = {'Nampo City', 'Kangso', 'Taean', 'Onchon', 'Ryonggang', 'Chollima'}


def _unit(row, stt, country):
    code, base, short, hanja, ro, rr, mr, alt, alt_ko, en, vi, hv, kind, cap, r, note = row
    t_hangul, t_hanja, t_en = TYPES[kind]
    hangul = base + t_hangul
    if country == 'kr':
        key = {'12': ('gwangju', 'jeonnam')}.get(code, (code,))
        pop = sum(POP_KR_2020[k] for k in key)
        area = round(sum(AREA_KR_2024[k] for k in key), 2)
        pop_year = 2020
    else:
        pop = kp_population()[code]
        area = AREA_KP_2018.get(code)
        pop_year = 2008
    u = {
        'c': code, 'hangul': hangul, 'short': short,
        'hanja': (hanja + t_hanja) if hanja else '', 'hanjaBase': hanja,
        'ro': ro, 'rr': rr, 'mr': mr, 'alt': list(alt), 'altKo': list(alt_ko), 'en': en, 'vi': vi, 'hv': hv,
        'type': kind, 'typeEn': t_en, 'typeKo': t_hangul, 'city': cap is None,
        'cap': cap[0] if cap else '', 'capHanja': cap[1] if cap else '', 'capRo': cap[2] if cap else '',
        'capEn': cap[3] if cap else '', 'capHv': cap[4] if cap else '', 'capAlt': list(cap[5]) if cap else [],
        'capLL': [cap[6], cap[7]] if cap else None,
        'natCap': code == ('11' if country == 'kr' else '01'),
        'r': r, 'stt': stt, 'pop': pop, 'popYear': pop_year, 'area': area, 'note': note,
    }
    return u


def kp_population():
    """The 2008 census regrouped to the 13 units as drawn (see NK_2008_MOVED)."""
    pop = dict(NK_2008_PROV)
    for frm, to, n in NK_2008_MOVED.values():
        pop[frm] -= n
        pop[to] = pop.get(to, 0) + n
    return pop


def units_kr():
    return [_unit(row, i, 'kr') for i, row in enumerate(KR, 1)]


def units_kp():
    return [_unit(row, i, 'kp') for i, row in enumerate(KP, 1)]


def _regions(regions, us):
    out = []
    for i, r in enumerate(regions):
        rr = dict(r)
        mine = [u for u in us if u['r'] == i]
        rr['pop'] = sum(u['pop'] for u in mine)
        rr['area'] = round(sum(u['area'] for u in mine), 2) if all(u['area'] is not None for u in mine) else None
        out.append(rr)
    return out


def regions_kr():
    """The six regions with their population and area (sums of their units)."""
    return _regions(REGIONS_KR, units_kr())


def regions_kp():
    """The four groups with their population and area (None where a unit has no published area)."""
    return _regions(REGIONS_KP, units_kp())


def all_characters():
    """Every Hangul syllable and Hanja the app shows for either Korea (names, short forms,
    capitals, regions, type words, country names), for the Korean font subset."""
    text = ['대한민국', '조선민주주의인민공화국', '한국', '조선', '북한', '남한', '韓國', '朝鮮', '大韓民國', '朝鮮民主主義人民共和國',
            '특별시', '광역시', '도', '시']
    for u in units_kr() + units_kp():
        text += [u['hangul'], u['short'], u['hanja'], u['hanjaBase'], u['cap'], u['capHanja'], u['typeKo'], *u['altKo'], u['note']]
    for r in REGIONS_KR + REGIONS_KP: text += [r['hangul'], r['hanja']]
    for t in TYPES.values(): text += [t[0], t[1]]
    chars = set(''.join(text))
    keep = lambda ch: '\uac00' <= ch <= '\ud7a3' or '\u4e00' <= ch <= '\u9fff' or ch == '·'
    return sorted(ch for ch in chars if keep(ch))


def check():
    kr, kp = units_kr(), units_kp()
    assert len(kr) == 16 and len({u['c'] for u in kr}) == 16
    assert len(kp) == 13 and len({u['c'] for u in kp}) == 13
    assert {u['c'] for u in kp} == {f'{i:02d}' for i in (*range(1, 11), 13, 14, 15)}
    assert {u['c'] for u in kr} == {'11', '12', '26', '27', '28', '30', '31', '36', '41', '43', '44', '47', '48', '50', '51', '52'}
    # South: the 2020 census total and the cadastral area total.
    assert sum(POP_KR_2020.values()) == TOTAL_KR, sum(POP_KR_2020.values())
    assert sum(u['pop'] for u in kr) == TOTAL_KR
    assert round(sum(AREA_KR_2024.values()), 2) == AREA_KR_TOTAL, sum(AREA_KR_2024.values())
    assert round(sum(u['area'] for u in kr), 2) == AREA_KR_TOTAL
    # North: each 2008 province's own rows add up to it, the provinces to the civilian total, and
    # with the military to the national total; the regrouping keeps the sum.
    for p, rows in NK_2008_ROWS.items(): assert sum(rows) == NK_2008_PROV[p], (p, sum(rows))
    for name, (frm, to, n) in NK_2008_MOVED.items():
        if frm in NK_2008_ROWS: assert n in NK_2008_ROWS[frm], name
    assert sum(NK_2008_PROV.values()) == NK_CIVIL and NK_CIVIL + NK_MILITARY == NK_TOTAL
    assert sum(u['pop'] for u in kp) == NK_CIVIL
    assert all(u['pop'] > 0 for u in kp)
    assert sum(AREA_KP_2018.values()) == AREA_KP_TOTAL
    assert [u['c'] for u in kp if u['area'] is None] == ['06', '15']
    for us, regs in ((kr, REGIONS_KR), (kp, REGIONS_KP)):
        rs = [u['r'] for u in us]
        assert rs == sorted(rs) and set(rs) == set(range(len(regs))), rs      # units run in region order
        for u in us:
            assert u['hangul'] and u['ro'] and u['rr'] and u['mr'] and u['en'] and u['vi'] and u['note'], u['c']
            assert u['city'] == (u['type'] not in ('do', 'teukbyeoljachido')), u['c']
            assert all('\uac00' <= ch <= '\ud7a3' for ch in u['hangul'] + u['short']), u['c']
            assert not u['hanja'] or all('\u4e00' <= ch <= '\u9fff' for ch in u['hanja']), u['c']
            assert bool(u['hanjaBase']) == bool(u['hv']) or u['c'] == '11', u['c']
            assert len(u['hanjaBase']) == len(u['hv'].split()) or not u['hanjaBase'], (u['c'], u['hanjaBase'], u['hv'])
            assert u['ro'].isascii() and u['rr'].isascii() and u['en'].isascii(), u['c']
            if u['cap']:
                lon, lat = u['capLL']
                assert 124 < lon < 131 and 33 < lat < 43, u['c']
                assert len(u['capHanja']) == len(u['capHv'].split()), u['c']
            # 'mr' without breves and apostrophes reads like an old spelling that 'alt' should accept
            plain = unicodedata.normalize('NFD', u['mr']).encode('ascii', 'ignore').decode().replace("'", '')
            assert plain.lower().replace('-', '') in [a.lower().replace('-', '').replace(' ', '') for a in [u['ro'], u['rr'], *u['alt']]] or plain.lower() in u['ro'].lower(), (u['c'], plain)
    assert sum(1 for u in kr if u['city']) == 8 and sum(1 for u in kp if u['city']) == 4
    return kr, kp


if __name__ == '__main__':
    kr, kp = check()
    print(f'South Korea: {len(kr)} units, 2020 population {TOTAL_KR:,}, area {AREA_KR_TOTAL:,.2f} km²')
    print(f'North Korea: {len(kp)} units, 2008 civilian population {NK_CIVIL:,} (+{NK_MILITARY:,} military = {NK_TOTAL:,}), 2018 area {AREA_KP_TOTAL:,} km²')
    print(f'{len(all_characters())} distinct Hangul/Hanja characters:', ''.join(all_characters()))
    for cc, us, regs in (('kr', kr, REGIONS_KR), ('kp', kp, REGIONS_KP)):
        for u in us:
            area = f"{u['area']:>10,.2f}" if u['area'] is not None else '      None'
            print(f"{u['stt']:>2} {cc}{u['c']} {regs[u['r']]['num']:<4} {u['hangul']:　<9} {u['short']:　<4} {u['hanja']:　<9} {u['ro']:<16} "
                  f"{u['mr']:<17} {u['en']:<18} {u['hv']:<20} {u['cap'] or '-':　<4} {u['capRo'] or '-':<11} {u['pop']:>11,} {area}")
        for r in (regions_kr() if cc == 'kr' else regions_kp()):
            print(f"   region {r['num']:<4} {r['hangul']:　<6} {r['en']:<32} {r['pop']:>11,} {r['area']}")
    print('unsure Hán-Việt:', '; '.join(f'{k} {v}' for k, v in UNSURE_HV.items()))
