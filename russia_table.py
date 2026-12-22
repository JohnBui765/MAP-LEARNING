#!/usr/bin/env python3
"""Russia's 83 federal subjects: the data table used by build_data.py.

Scope. The 83 federal subjects that are internationally recognised: 21 republics, 9 krais,
46 oblasts, 2 federal cities (Moscow, Saint Petersburg), 1 autonomous oblast and 4 autonomous
okrugs. Crimea and Sevastopol, and the Donetsk, Luhansk, Zaporizhzhia and Kherson regions of
Ukraine, are not Russian units here: the map draws them as part of Ukraine.

Codes. As for the two Koreas, the code in the data is a bare two-digit number and the app prefixes
the country: 'ru01' ... 'ru83'. The number is the row in Rosstat's standard order (the order of
the statistical yearbooks "Regions of Russia": by federal district, and within each district
republics, krais, oblasts, federal cities, the autonomous oblast and okrugs as Rosstat lists them,
the Nenets okrug straight after Arkhangelsk Oblast and the Khanty-Mansi and Yamalo-Nenets okrugs
after Tyumen Oblast, which contain them). 'iso' is the ISO 3166-2:RU code.

Names.
  'ru'      the full name as in Article 65 of the Constitution of the Russian Federation, with the
            later renamings (Kemerovo Oblast — Kuzbass, 2019);
  'ruShort' a short form: the usual short name for republics (Якутия, Татарстан), the adjective for
            krais, oblasts and okrugs (Московская, Краснодарский), the city for the federal cities;
  'bgn', 'bgnShort' BGN/PCGN (1947) romanisation of the two, made by bgn() below;
  'en'      the usual English name; 'alt' other accepted English spellings and names;
  'vi'      the Vietnamese name only where an established Vietnamese exonym exists (Mát-xcơ-va,
            Xanh Pê-téc-bua); otherwise None and the app shows the English name.

Population. 2021 All-Russia Population Census, as of 1 October 2021 (Rosstat, final results,
Volume 1), as quoted by Wikipedia's "List of federal subjects of Russia by population" (Rosstat's
own site could not be reached from here). check() asserts the 83 add up to 144,699,673: the census
total 147,182,123 less Crimea (1,934,630) and Sevastopol (547,820). Arkhangelsk and Tyumen oblasts
are given without their autonomous okrugs, so that the 83 add up.

Area (km²). Rosstat, "Regions of Russia" (territory of the subjects), as quoted by Wikipedia's
lists; check() asserts the 83 add up to Rosstat's 17,098,246 km² (the Russian Federation without
Crimea and Sevastopol). Arkhangelsk and Tyumen without their okrugs. Chechnya and Ingushetia:
Wikipedia gives Chechnya 16,165 km² (a newer figure, after the 2018–2019 border agreement), which
does not add up to the Rosstat total; the table keeps the figures that do (15,647 and 3,628), see UNSURE.

Capitals. capLL from Natural Earth 1:10m populated places (GeoNames positions), except Magas
(Wikipedia) and Krasnogorsk (Wikipedia). The federal cities have none (city=True). Moscow Oblast
has no capital in law; its government sits in Krasnogorsk. Leningrad Oblast's administrative
centre has been Gatchina since 2021 (its government still works from Saint Petersburg).
build_data.py checks that every capital lies inside its unit's drawn shape.
"""

# The eight federal districts, in Rosstat's order: (num, Russian, abbreviation, English, short,
# Vietnamese, centre in English, centre in Russian)
REGIONS = [
    {'num': 'I', 'ru': 'Центральный федеральный округ', 'ab': 'ЦФО', 'en': 'Central Federal District', 'short': 'Central',
     'vi': 'Vùng liên bang Trung tâm', 'centre': 'Moscow', 'centreRu': 'Москва',
     'note': 'The most populous district, around Moscow.'},
    {'num': 'II', 'ru': 'Северо-Западный федеральный округ', 'ab': 'СЗФО', 'en': 'Northwestern Federal District', 'short': 'Northwestern',
     'vi': 'Vùng liên bang Tây Bắc', 'centre': 'Saint Petersburg', 'centreRu': 'Санкт-Петербург',
     'note': 'From the Baltic to the Arctic, with the Kaliningrad exclave.'},
    {'num': 'III', 'ru': 'Южный федеральный округ', 'ab': 'ЮФО', 'en': 'Southern Federal District', 'short': 'Southern',
     'vi': 'Vùng liên bang phía Nam', 'centre': 'Rostov-on-Don', 'centreRu': 'Ростов-на-Дону',
     'note': 'Six internationally recognised units, on the Black and Caspian seas and the lower Volga and Don.'},
    {'num': 'IV', 'ru': 'Северо-Кавказский федеральный округ', 'ab': 'СКФО', 'en': 'North Caucasian Federal District', 'short': 'North Caucasian',
     'vi': 'Vùng liên bang Bắc Kavkaz', 'centre': 'Pyatigorsk', 'centreRu': 'Пятигорск',
     'note': 'The smallest district: six republics and Stavropol Krai, along the Caucasus.'},
    {'num': 'V', 'ru': 'Приволжский федеральный округ', 'ab': 'ПФО', 'en': 'Volga Federal District', 'short': 'Volga',
     'vi': 'Vùng liên bang Volga', 'centre': 'Nizhny Novgorod', 'centreRu': 'Нижний Новгород',
     'note': 'The middle Volga and the western Urals; 14 units, the most of any district.'},
    {'num': 'VI', 'ru': 'Уральский федеральный округ', 'ab': 'УФО', 'en': 'Ural Federal District', 'short': 'Ural',
     'vi': 'Vùng liên bang Ural', 'centre': 'Yekaterinburg', 'centreRu': 'Екатеринбург',
     'note': 'The eastern Urals and West Siberia’s oil and gas okrugs.'},
    {'num': 'VII', 'ru': 'Сибирский федеральный округ', 'ab': 'СФО', 'en': 'Siberian Federal District', 'short': 'Siberian',
     'vi': 'Vùng liên bang Siberia', 'centre': 'Novosibirsk', 'centreRu': 'Новосибирск',
     'note': 'Since 2018 without Buryatia and Zabaykalsky Krai, which moved to the Far Eastern district.'},
    {'num': 'VIII', 'ru': 'Дальневосточный федеральный округ', 'ab': 'ДФО', 'en': 'Far Eastern Federal District', 'short': 'Far Eastern',
     'vi': 'Vùng liên bang Viễn Đông', 'centre': 'Vladivostok', 'centreRu': 'Владивосток',
     'note': 'The largest district, over 40% of Russia; its centre moved from Khabarovsk to Vladivostok in 2018.'},
]

# Type words: key -> (Russian, English)
TYPES = {
    'republic': ('республика', 'Republic'),
    'krai': ('край', 'Krai'),
    'oblast': ('область', 'Oblast'),
    'federal city': ('город федерального значения', 'Federal city'),
    'autonomous oblast': ('автономная область', 'Autonomous oblast'),
    'autonomous okrug': ('автономный округ', 'Autonomous okrug'),
}

# One row per unit, in Rosstat's order. Fields:
# iso, Russian full name, Russian short, English, alt (English), type,
# capital (English, Russian, lon, lat) or None, federal district index, Vietnamese or None, note
RU = [
    # I. Central
    ('RU-BEL', 'Белгородская область', 'Белгородская', 'Belgorod Oblast', ['Belgorod'], 'oblast', ('Belgorod', 'Белгород', 36.5999, 50.63), 0, None, ''),
    ('RU-BRY', 'Брянская область', 'Брянская', 'Bryansk Oblast', ['Bryansk'], 'oblast', ('Bryansk', 'Брянск', 34.43, 53.26), 0, None, ''),
    ('RU-VLA', 'Владимирская область', 'Владимирская', 'Vladimir Oblast', ['Vladimir'], 'oblast', ('Vladimir', 'Владимир', 40.4099, 56.13), 0, None, ''),
    ('RU-VOR', 'Воронежская область', 'Воронежская', 'Voronezh Oblast', ['Voronezh'], 'oblast', ('Voronezh', 'Воронеж', 39.2681, 51.7319), 0, None, ''),
    ('RU-IVA', 'Ивановская область', 'Ивановская', 'Ivanovo Oblast', ['Ivanovo'], 'oblast', ('Ivanovo', 'Иваново', 41.01, 57.01), 0, None, ''),
    ('RU-KLU', 'Калужская область', 'Калужская', 'Kaluga Oblast', ['Kaluga'], 'oblast', ('Kaluga', 'Калуга', 36.27, 54.5204), 0, None, ''),
    ('RU-KOS', 'Костромская область', 'Костромская', 'Kostroma Oblast', ['Kostroma'], 'oblast', ('Kostroma', 'Кострома', 40.94, 57.77), 0, None, ''),
    ('RU-KRS', 'Курская область', 'Курская', 'Kursk Oblast', ['Kursk'], 'oblast', ('Kursk', 'Курск', 36.19, 51.74), 0, None, ''),
    ('RU-LIP', 'Липецкая область', 'Липецкая', 'Lipetsk Oblast', ['Lipetsk'], 'oblast', ('Lipetsk', 'Липецк', 39.64, 52.62), 0, None, ''),
    ('RU-MOS', 'Московская область', 'Московская', 'Moscow Oblast', ['Moskovskaya Oblast', 'Podmoskovye'], 'oblast', ('Krasnogorsk', 'Красногорск', 37.3386, 55.8217), 0, None,
     'Surrounds Moscow but is a separate unit. It has no capital in law; its government sits in Krasnogorsk.'),
    ('RU-ORL', 'Орловская область', 'Орловская', 'Oryol Oblast', ['Orel Oblast', 'Oryol', 'Orel'], 'oblast', ('Oryol', 'Орёл', 36.07, 52.97), 0, None, ''),
    ('RU-RYA', 'Рязанская область', 'Рязанская', 'Ryazan Oblast', ['Ryazan'], 'oblast', ('Ryazan', 'Рязань', 39.72, 54.62), 0, None, ''),
    ('RU-SMO', 'Смоленская область', 'Смоленская', 'Smolensk Oblast', ['Smolensk'], 'oblast', ('Smolensk', 'Смоленск', 32.0473, 54.7827), 0, None, ''),
    ('RU-TAM', 'Тамбовская область', 'Тамбовская', 'Tambov Oblast', ['Tambov'], 'oblast', ('Tambov', 'Тамбов', 41.43, 52.73), 0, None, ''),
    ('RU-TVE', 'Тверская область', 'Тверская', 'Tver Oblast', ['Tver'], 'oblast', ('Tver', 'Тверь', 35.89, 56.86), 0, None, ''),
    ('RU-TUL', 'Тульская область', 'Тульская', 'Tula Oblast', ['Tula'], 'oblast', ('Tula', 'Тула', 37.6299, 54.2), 0, None, ''),
    ('RU-YAR', 'Ярославская область', 'Ярославская', 'Yaroslavl Oblast', ['Yaroslavl'], 'oblast', ('Yaroslavl', 'Ярославль', 39.87, 57.62), 0, None, ''),
    ('RU-MOW', 'Москва', 'Москва', 'Moscow', ['Moskva', 'Moscow City'], 'federal city', None, 0, 'Mát-xcơ-va',
     'Capital of Russia. Includes New Moscow, added from Moscow Oblast in 2012.'),
    # II. Northwestern
    ('RU-KR', 'Республика Карелия', 'Карелия', 'Karelia', ['Republic of Karelia'], 'republic', ('Petrozavodsk', 'Петрозаводск', 34.28, 61.85), 1, None, ''),
    ('RU-KO', 'Республика Коми', 'Коми', 'Komi Republic', ['Komi'], 'republic', ('Syktyvkar', 'Сыктывкар', 50.82, 61.66), 1, None, ''),
    ('RU-ARK', 'Архангельская область', 'Архангельская', 'Arkhangelsk Oblast', ['Archangel Oblast', 'Arkhangelsk', 'Archangel'], 'oblast', ('Arkhangelsk', 'Архангельск', 40.545, 64.575), 1, None,
     'Includes Novaya Zemlya and Franz Josef Land. The Nenets Autonomous Okrug lies within it but is a separate unit; area and population here are without it.'),
    ('RU-NEN', 'Ненецкий автономный округ', 'Ненецкий', 'Nenets Autonomous Okrug', ['Nenets', 'Nenetsia'], 'autonomous okrug', ('Naryan-Mar', 'Нарьян-Мар', 53.0574, 67.6474), 1, None,
     'Part of Arkhangelsk Oblast and at the same time a federal subject of its own; the least populous unit.'),
    ('RU-VLG', 'Вологодская область', 'Вологодская', 'Vologda Oblast', ['Vologda'], 'oblast', ('Vologda', 'Вологда', 39.92, 59.21), 1, None, ''),
    ('RU-KGD', 'Калининградская область', 'Калининградская', 'Kaliningrad Oblast', ['Kaliningrad'], 'oblast', ('Kaliningrad', 'Калининград', 20.4973, 54.7), 1, None,
     'An exclave on the Baltic between Poland and Lithuania; formerly the north of East Prussia (Königsberg).'),
    ('RU-LEN', 'Ленинградская область', 'Ленинградская', 'Leningrad Oblast', ['Leningrad'], 'oblast', ('Gatchina', 'Гатчина', 30.1333, 59.5707), 1, None,
     'Surrounds Saint Petersburg but is a separate unit. Gatchina has been its administrative centre since 2021; its government still works from Saint Petersburg.'),
    ('RU-MUR', 'Мурманская область', 'Мурманская', 'Murmansk Oblast', ['Murmansk'], 'oblast', ('Murmansk', 'Мурманск', 33.1, 68.97), 1, None, ''),
    ('RU-NGR', 'Новгородская область', 'Новгородская', 'Novgorod Oblast', ['Novgorod'], 'oblast', ('Veliky Novgorod', 'Великий Новгород', 31.33, 58.5), 1, None, ''),
    ('RU-PSK', 'Псковская область', 'Псковская', 'Pskov Oblast', ['Pskov'], 'oblast', ('Pskov', 'Псков', 28.3299, 57.83), 1, None, ''),
    ('RU-SPE', 'Санкт-Петербург', 'Санкт-Петербург', 'Saint Petersburg', ['St Petersburg', 'St. Petersburg', 'Petersburg', 'Sankt-Peterburg'], 'federal city', None, 1, 'Xanh Pê-téc-bua',
     'Russia’s second city, the capital from 1712 to 1918; called Leningrad from 1924 to 1991.'),
    # III. Southern
    ('RU-AD', 'Республика Адыгея (Адыгея)', 'Адыгея', 'Adygea', ['Republic of Adygea', 'Adygeya'], 'republic', ('Maykop', 'Майкоп', 40.12, 44.61), 2, None,
     'Entirely surrounded by Krasnodar Krai.'),
    ('RU-KL', 'Республика Калмыкия', 'Калмыкия', 'Kalmykia', ['Republic of Kalmykia'], 'republic', ('Elista', 'Элиста', 44.2087, 46.3287), 2, None,
     'The only Buddhist-majority region of Europe.'),
    ('RU-KDA', 'Краснодарский край', 'Краснодарский', 'Krasnodar Krai', ['Krasnodar', 'Kuban'], 'krai', ('Krasnodar', 'Краснодар', 39.0, 45.02), 2, None, ''),
    ('RU-AST', 'Астраханская область', 'Астраханская', 'Astrakhan Oblast', ['Astrakhan'], 'oblast', ('Astrakhan', 'Астрахань', 48.055, 46.3487), 2, None, ''),
    ('RU-VGG', 'Волгоградская область', 'Волгоградская', 'Volgograd Oblast', ['Volgograd'], 'oblast', ('Volgograd', 'Волгоград', 44.498, 48.712), 2, None, ''),
    ('RU-ROS', 'Ростовская область', 'Ростовская', 'Rostov Oblast', ['Rostov'], 'oblast', ('Rostov-on-Don', 'Ростов-на-Дону', 39.7107, 47.2366), 2, None, ''),
    # IV. North Caucasian
    ('RU-DA', 'Республика Дагестан', 'Дагестан', 'Dagestan', ['Daghestan', 'Republic of Dagestan'], 'republic', ('Makhachkala', 'Махачкала', 47.5, 42.98), 3, None, ''),
    ('RU-IN', 'Республика Ингушетия', 'Ингушетия', 'Ingushetia', ['Republic of Ingushetia'], 'republic', ('Magas', 'Магас', 44.8, 43.167), 3, None,
     'The smallest republic. Its capital Magas, built from 1995, is a small town; Nazran is the largest city.'),
    ('RU-KB', 'Кабардино-Балкарская Республика', 'Кабардино-Балкария', 'Kabardino-Balkaria', ['Kabardino-Balkar Republic', 'Kabardino-Balkariya'], 'republic', ('Nalchik', 'Нальчик', 43.6179, 43.4981), 3, None, ''),
    ('RU-KC', 'Карачаево-Черкесская Республика', 'Карачаево-Черкесия', 'Karachay-Cherkessia', ['Karachay-Cherkess Republic', 'Karachayevo-Cherkesiya'], 'republic', ('Cherkessk', 'Черкесск', 42.06, 44.2904), 3, None, ''),
    ('RU-SE', 'Республика Северная Осетия — Алания', 'Северная Осетия', 'North Ossetia–Alania', ['North Ossetia', 'Alania', 'North Ossetia-Alania'], 'republic', ('Vladikavkaz', 'Владикавказ', 44.67, 43.0504), 3, None, ''),
    ('RU-CE', 'Чеченская Республика', 'Чечня', 'Chechnya', ['Chechen Republic', 'Chechnia'], 'republic', ('Grozny', 'Грозный', 45.6987, 43.3187), 3, None, ''),
    ('RU-STA', 'Ставропольский край', 'Ставропольский', 'Stavropol Krai', ['Stavropol'], 'krai', ('Stavropol', 'Ставрополь', 41.98, 45.05), 3, None, ''),
    # V. Volga
    ('RU-BA', 'Республика Башкортостан', 'Башкортостан', 'Bashkortostan', ['Bashkiria', 'Republic of Bashkortostan'], 'republic', ('Ufa', 'Уфа', 56.0381, 54.7919), 4, None, ''),
    ('RU-ME', 'Республика Марий Эл', 'Марий Эл', 'Mari El', ['Mari El Republic', 'Mari Republic'], 'republic', ('Yoshkar-Ola', 'Йошкар-Ола', 47.8749, 56.6354), 4, None, ''),
    ('RU-MO', 'Республика Мордовия', 'Мордовия', 'Mordovia', ['Republic of Mordovia'], 'republic', ('Saransk', 'Саранск', 45.18, 54.1704), 4, None, ''),
    ('RU-TA', 'Республика Татарстан (Татарстан)', 'Татарстан', 'Tatarstan', ['Republic of Tatarstan', 'Tataria'], 'republic', ('Kazan', 'Казань', 49.1244, 55.7519), 4, None, ''),
    ('RU-UD', 'Удмуртская Республика', 'Удмуртия', 'Udmurtia', ['Udmurt Republic'], 'republic', ('Izhevsk', 'Ижевск', 53.23, 56.85), 4, None, ''),
    ('RU-CU', 'Чувашская Республика — Чувашия', 'Чувашия', 'Chuvashia', ['Chuvash Republic'], 'republic', ('Cheboksary', 'Чебоксары', 47.25, 56.13), 4, None, ''),
    ('RU-PER', 'Пермский край', 'Пермский', 'Perm Krai', ['Perm'], 'krai', ('Perm', 'Пермь', 56.248, 58.0019), 4, None,
     'Formed in 2005 by merging Perm Oblast and the Komi-Permyak Autonomous Okrug.'),
    ('RU-KIR', 'Кировская область', 'Кировская', 'Kirov Oblast', ['Kirov', 'Vyatka'], 'oblast', ('Kirov', 'Киров', 49.67, 58.5901), 4, None, ''),
    ('RU-NIZ', 'Нижегородская область', 'Нижегородская', 'Nizhny Novgorod Oblast', ['Nizhny Novgorod', 'Nizhegorodskaya Oblast'], 'oblast', ('Nizhny Novgorod', 'Нижний Новгород', 43.9981, 56.335), 4, None, ''),
    ('RU-ORE', 'Оренбургская область', 'Оренбургская', 'Orenburg Oblast', ['Orenburg'], 'oblast', ('Orenburg', 'Оренбург', 55.11, 51.78), 4, None, ''),
    ('RU-PNZ', 'Пензенская область', 'Пензенская', 'Penza Oblast', ['Penza'], 'oblast', ('Penza', 'Пенза', 45.0, 53.18), 4, None, ''),
    ('RU-SAM', 'Самарская область', 'Самарская', 'Samara Oblast', ['Samara'], 'oblast', ('Samara', 'Самара', 50.1493, 53.197), 4, None, ''),
    ('RU-SAR', 'Саратовская область', 'Саратовская', 'Saratov Oblast', ['Saratov'], 'oblast', ('Saratov', 'Саратов', 46.0281, 51.5819), 4, None, ''),
    ('RU-ULY', 'Ульяновская область', 'Ульяновская', 'Ulyanovsk Oblast', ['Ulyanovsk'], 'oblast', ('Ulyanovsk', 'Ульяновск', 48.41, 54.33), 4, None, ''),
    # VI. Ural
    ('RU-KGN', 'Курганская область', 'Курганская', 'Kurgan Oblast', ['Kurgan'], 'oblast', ('Kurgan', 'Курган', 65.345, 55.46), 5, None, ''),
    ('RU-SVE', 'Свердловская область', 'Свердловская', 'Sverdlovsk Oblast', ['Sverdlovsk'], 'oblast', ('Yekaterinburg', 'Екатеринбург', 60.598, 56.852), 5, None,
     'Named after the Soviet name of its capital, Yekaterinburg (Sverdlovsk, 1924–1991).'),
    ('RU-TYU', 'Тюменская область', 'Тюменская', 'Tyumen Oblast', ['Tyumen'], 'oblast', ('Tyumen', 'Тюмень', 65.53, 57.14), 5, None,
     'The Khanty-Mansi and Yamalo-Nenets autonomous okrugs lie within it but are separate units; area and population here are without them.'),
    ('RU-KHM', 'Ханты-Мансийский автономный округ — Югра', 'Ханты-Мансийский', 'Khanty-Mansi Autonomous Okrug – Yugra', ['Khanty-Mansi', 'Yugra', 'Khanty-Mansia', 'Ugra'], 'autonomous okrug', ('Khanty-Mansiysk', 'Ханты-Мансийск', 69.0015, 61.0015), 5, None,
     'Part of Tyumen Oblast and at the same time a federal subject of its own; Russia’s main oil-producing region.'),
    ('RU-YAN', 'Ямало-Ненецкий автономный округ', 'Ямало-Ненецкий', 'Yamalo-Nenets Autonomous Okrug', ['Yamalo-Nenets', 'Yamal-Nenets', 'Yamalia', 'Yamal'], 'autonomous okrug', ('Salekhard', 'Салехард', 66.61, 66.535), 5, None,
     'Part of Tyumen Oblast and at the same time a federal subject of its own; most of Russia’s natural gas comes from here.'),
    ('RU-CHE', 'Челябинская область', 'Челябинская', 'Chelyabinsk Oblast', ['Chelyabinsk'], 'oblast', ('Chelyabinsk', 'Челябинск', 61.4367, 55.1569), 5, None, ''),
    # VII. Siberian
    ('RU-AL', 'Республика Алтай', 'Алтай', 'Altai Republic', ['Gorno-Altai', 'Gorny Altai', 'Altay Republic'], 'republic', ('Gorno-Altaysk', 'Горно-Алтайск', 85.9577, 51.9613), 6, None,
     'Not to be confused with Altai Krai, its neighbour to the north.'),
    ('RU-TY', 'Республика Тыва', 'Тыва', 'Tuva', ['Tyva', 'Tuvan Republic', 'Tuva Republic'], 'republic', ('Kyzyl', 'Кызыл', 94.3831, 51.7067), 6, None, ''),
    ('RU-KK', 'Республика Хакасия', 'Хакасия', 'Khakassia', ['Khakasia', 'Republic of Khakassia'], 'republic', ('Abakan', 'Абакан', 91.445, 53.7037), 6, None, ''),
    ('RU-ALT', 'Алтайский край', 'Алтайский', 'Altai Krai', ['Altay Krai'], 'krai', ('Barnaul', 'Барнаул', 83.745, 53.355), 6, None, ''),
    ('RU-KYA', 'Красноярский край', 'Красноярский', 'Krasnoyarsk Krai', ['Krasnoyarsk'], 'krai', ('Krasnoyarsk', 'Красноярск', 92.8641, 56.0159), 6, None,
     'The second-largest unit, from the Sayan Mountains to the Arctic; includes Taymyr and Evenkia, merged into it in 2007.'),
    ('RU-IRK', 'Иркутская область', 'Иркутская', 'Irkutsk Oblast', ['Irkutsk'], 'oblast', ('Irkutsk', 'Иркутск', 104.245, 52.32), 6, None, ''),
    ('RU-KEM', 'Кемеровская область — Кузбасс', 'Кемеровская', 'Kemerovo Oblast', ['Kuzbass', 'Kemerovo Oblast – Kuzbass', 'Kemerovo'], 'oblast', ('Kemerovo', 'Кемерово', 86.09, 55.34), 6, None,
     'Officially Kemerovo Oblast – Kuzbass since 2019, after the Kuznetsk coal basin.'),
    ('RU-NVS', 'Новосибирская область', 'Новосибирская', 'Novosibirsk Oblast', ['Novosibirsk'], 'oblast', ('Novosibirsk', 'Новосибирск', 82.9581, 55.0319), 6, None, ''),
    ('RU-OMS', 'Омская область', 'Омская', 'Omsk Oblast', ['Omsk'], 'oblast', ('Omsk', 'Омск', 73.398, 54.9919), 6, None, ''),
    ('RU-TOM', 'Томская область', 'Томская', 'Tomsk Oblast', ['Tomsk'], 'oblast', ('Tomsk', 'Томск', 84.975, 56.495), 6, None, ''),
    # VIII. Far Eastern
    ('RU-BU', 'Республика Бурятия', 'Бурятия', 'Buryatia', ['Republic of Buryatia', 'Buryat Republic'], 'republic', ('Ulan-Ude', 'Улан-Удэ', 107.625, 51.825), 7, None, ''),
    ('RU-SA', 'Республика Саха (Якутия)', 'Якутия', 'Sakha Republic', ['Yakutia', 'Sakha', 'Sakha (Yakutia)'], 'republic', ('Yakutsk', 'Якутск', 129.735, 62.035), 7, None,
     'The largest unit of Russia, almost the size of India; short names Якутия and Саха.'),
    ('RU-ZAB', 'Забайкальский край', 'Забайкальский', 'Zabaykalsky Krai', ['Zabaykalye', 'Transbaikal Krai', 'Trans-Baikal Krai', 'Zabaikalsky Krai'], 'krai', ('Chita', 'Чита', 113.465, 52.055), 7, None,
     'Formed in 2008 by merging Chita Oblast and the Agin-Buryat Autonomous Okrug.'),
    ('RU-KAM', 'Камчатский край', 'Камчатский', 'Kamchatka Krai', ['Kamchatka'], 'krai', ('Petropavlovsk-Kamchatsky', 'Петропавловск-Камчатский', 158.623, 53.062), 7, None, ''),
    ('RU-PRI', 'Приморский край', 'Приморский', 'Primorsky Krai', ['Primorye', 'Maritime Krai', 'Primorskiy Krai'], 'krai', ('Vladivostok', 'Владивосток', 131.91, 43.13), 7, None, ''),
    ('RU-KHA', 'Хабаровский край', 'Хабаровский', 'Khabarovsk Krai', ['Khabarovsk'], 'krai', ('Khabarovsk', 'Хабаровск', 135.12, 48.455), 7, None, ''),
    ('RU-AMU', 'Амурская область', 'Амурская', 'Amur Oblast', ['Amur'], 'oblast', ('Blagoveshchensk', 'Благовещенск', 127.5333, 50.2666), 7, None,
     'Its capital Blagoveshchensk faces Heihe in China across the Amur.'),
    ('RU-MAG', 'Магаданская область', 'Магаданская', 'Magadan Oblast', ['Magadan'], 'oblast', ('Magadan', 'Магадан', 150.81, 59.575), 7, None, ''),
    ('RU-SAK', 'Сахалинская область', 'Сахалинская', 'Sakhalin Oblast', ['Sakhalin'], 'oblast', ('Yuzhno-Sakhalinsk', 'Южно-Сахалинск', 142.74, 46.965), 7, None,
     'Sakhalin and the Kuril Islands; Japan claims the four southernmost Kurils as its Northern Territories.'),
    ('RU-YEV', 'Еврейская автономная область', 'Еврейская', 'Jewish Autonomous Oblast', ['Birobidzhan', 'Yevreyskaya'], 'autonomous oblast', ('Birobidzhan', 'Биробиджан', 132.9508, 48.7974), 7, None,
     'Russia’s only autonomous oblast, set up in 1934.'),
    ('RU-CHU', 'Чукотский автономный округ', 'Чукотский', 'Chukotka Autonomous Okrug', ['Chukotka', 'Chukchi Autonomous Okrug'], 'autonomous okrug', ('Anadyr', 'Анадырь', 177.475, 64.737), 7, None,
     'The far northeast; it reaches across the 180th meridian into the Western Hemisphere, facing Alaska across the Bering Strait.'),
]

# 2021 All-Russia Population Census, 1 October 2021 (see the docstring).
POP_2021 = {
    'RU-MOW': 13010112, 'RU-MOS': 8524665, 'RU-KDA': 5838273, 'RU-SPE': 5601911, 'RU-SVE': 4268998, 'RU-ROS': 4200729,
    'RU-BA': 4091423, 'RU-TA': 4004809, 'RU-CHE': 3431224, 'RU-DA': 3182054, 'RU-SAM': 3172925, 'RU-NIZ': 3119115,
    'RU-STA': 2907593, 'RU-KYA': 2856971, 'RU-NVS': 2797176, 'RU-KEM': 2600923, 'RU-PER': 2532405, 'RU-VGG': 2500781,
    'RU-SAR': 2442575, 'RU-IRK': 2370102, 'RU-VOR': 2308792, 'RU-ALT': 2163693, 'RU-LEN': 2000997, 'RU-ORE': 1862767,
    'RU-OMS': 1858798, 'RU-PRI': 1845165, 'RU-KHM': 1711480, 'RU-TYU': 1601940, 'RU-CE': 1510824, 'RU-BEL': 1540486,
    'RU-TUL': 1501214, 'RU-UD': 1452914, 'RU-VLA': 1348134, 'RU-KHA': 1292944, 'RU-PNZ': 1266348, 'RU-TVE': 1230171,
    'RU-YAR': 1209811, 'RU-ULY': 1196745, 'RU-CU': 1186909, 'RU-BRY': 1169161, 'RU-KIR': 1153680, 'RU-VLG': 1142827,
    'RU-LIP': 1143224, 'RU-RYA': 1102810, 'RU-KLU': 1069904, 'RU-KRS': 1082458, 'RU-TOM': 1062666, 'RU-KGD': 1029966,
    'RU-SA': 995686, 'RU-ZAB': 1004125, 'RU-BU': 978588, 'RU-ARK': 978873, 'RU-TAM': 982991, 'RU-AST': 960142,
    'RU-KB': 904200, 'RU-IVA': 927828, 'RU-SMO': 888421, 'RU-MO': 783552, 'RU-AMU': 766912, 'RU-KGN': 776661,
    'RU-KO': 737853, 'RU-ORL': 713374, 'RU-SE': 687357, 'RU-ME': 677097, 'RU-MUR': 667744, 'RU-PSK': 599084,
    'RU-NGR': 583387, 'RU-KOS': 580976, 'RU-IN': 509541, 'RU-KK': 534795, 'RU-YAN': 510490, 'RU-KR': 533121,
    'RU-AD': 496934, 'RU-KC': 469865, 'RU-SAK': 466609, 'RU-TY': 336651, 'RU-KAM': 291705, 'RU-KL': 267133,
    'RU-AL': 210924, 'RU-YEV': 150453, 'RU-MAG': 136085, 'RU-CHU': 47490, 'RU-NEN': 41434,
}
POP_TOTAL = 144699673              # the census total 147,182,123 without Crimea and Sevastopol
POP_CENSUS_TOTAL = 147182123
POP_CRIMEA, POP_SEVASTOPOL = 1934630, 547820

# Area, km² (Rosstat; see the docstring).
AREA = {
    'RU-MOW': 2561, 'RU-MOS': 44329, 'RU-KDA': 75485, 'RU-SPE': 1403, 'RU-SVE': 194307, 'RU-ROS': 100967,
    'RU-BA': 142947, 'RU-TA': 67847, 'RU-CHE': 88529, 'RU-DA': 50270, 'RU-SAM': 53565, 'RU-NIZ': 76624,
    'RU-STA': 66160, 'RU-KYA': 2366797, 'RU-NVS': 177756, 'RU-KEM': 95725, 'RU-PER': 160236, 'RU-VGG': 112877,
    'RU-SAR': 101240, 'RU-IRK': 774846, 'RU-VOR': 52216, 'RU-ALT': 167996, 'RU-LEN': 83908, 'RU-ORE': 123702,
    'RU-OMS': 141140, 'RU-PRI': 164673, 'RU-KHM': 534801, 'RU-TYU': 160122, 'RU-CE': 15647, 'RU-BEL': 27134,
    'RU-TUL': 25679, 'RU-UD': 42061, 'RU-VLA': 29084, 'RU-KHA': 787633, 'RU-PNZ': 43352, 'RU-TVE': 84201,
    'RU-YAR': 36177, 'RU-ULY': 37181, 'RU-CU': 18343, 'RU-BRY': 34857, 'RU-KIR': 120374, 'RU-VLG': 144527,
    'RU-LIP': 24047, 'RU-RYA': 39605, 'RU-KLU': 29777, 'RU-KRS': 29997, 'RU-TOM': 314391, 'RU-KGD': 15125,
    'RU-SA': 3083523, 'RU-ZAB': 431892, 'RU-BU': 351334, 'RU-ARK': 413103, 'RU-TAM': 34462, 'RU-AST': 49024,
    'RU-KB': 12470, 'RU-IVA': 21437, 'RU-SMO': 49779, 'RU-MO': 26128, 'RU-AMU': 361908, 'RU-KGN': 71488,
    'RU-KO': 416774, 'RU-ORL': 24652, 'RU-SE': 7987, 'RU-ME': 23375, 'RU-MUR': 144902, 'RU-PSK': 55399,
    'RU-NGR': 54501, 'RU-KOS': 60211, 'RU-IN': 3628, 'RU-KK': 61569, 'RU-YAN': 769250, 'RU-KR': 180520,
    'RU-AD': 7792, 'RU-KC': 14277, 'RU-SAK': 87101, 'RU-TY': 168604, 'RU-KAM': 464275, 'RU-KL': 74731,
    'RU-AL': 92903, 'RU-YEV': 36271, 'RU-MAG': 462464, 'RU-CHU': 721481, 'RU-NEN': 176810,
}
AREA_TOTAL = 17098246

# Facts that could not be confirmed against a primary source here.
UNSURE = {
    'population': 'All 83 figures are the 2021 census as quoted by Wikipedia (Rosstat unreachable); they add up exactly to 147,182,123 less Crimea and Sevastopol.',
    'area': 'Rosstat areas as quoted by Wikipedia (Rosstat unreachable); the year of the Rosstat release is not stated there.',
    'RU-CE/RU-IN area': 'Chechnya 15,647 and Ingushetia 3,628 km² are the older Rosstat figures that add up to 17,098,246; Wikipedia gives Chechnya 16,165, and other sources Ingushetia 3,123 and Chechnya 16,171 after the 2018–2019 border agreement.',
    'RU-MOS capital': 'Moscow Oblast has no capital in law; Krasnogorsk (seat of its government) is shown.',
    'RU-LEN capital': 'Gatchina (administrative centre by a 2021 regional law; the government still works from Saint Petersburg).',
    'capLL Magas, Krasnogorsk': 'from Wikipedia; the other 79 from Natural Earth populated places.',
    'regions vi': 'Vietnamese names of the federal districts follow Vietnamese Wikipedia’s pattern (Vùng liên bang ...), not a checked source.',
}

# ---------------------------------------------------------------- BGN/PCGN (1947) romanisation
_BGN = {
    'а': 'a', 'б': 'b', 'в': 'v', 'г': 'g', 'д': 'd', 'ж': 'zh', 'з': 'z', 'и': 'i', 'й': 'y', 'к': 'k', 'л': 'l',
    'м': 'm', 'н': 'n', 'о': 'o', 'п': 'p', 'р': 'r', 'с': 's', 'т': 't', 'у': 'u', 'ф': 'f', 'х': 'kh', 'ц': 'ts',
    'ч': 'ch', 'ш': 'sh', 'щ': 'shch', 'ъ': 'ʺ', 'ы': 'y', 'ь': 'ʹ', 'э': 'e', 'ю': 'yu', 'я': 'ya',
}
_VOWELS = set('аеёиоуыэюяйъь')


def bgn(s):
    """BGN/PCGN romanisation: е → ye and ё → yë at the start of a word and after a vowel, й, ъ or ь,
    else e and ë; ъ → ʺ, ь → ʹ."""
    out = []
    for i, ch in enumerate(s):
        lo = ch.lower()
        prev = s[i - 1].lower() if i else ' '
        if lo in 'её':
            base = 'e' if lo == 'е' else 'ë'
            r = ('y' + base) if (not prev.isalpha() or prev in _VOWELS) else base
        elif lo in _BGN:
            r = _BGN[lo]
        else:
            out.append(ch); continue
        if ch != lo and r: r = r[0].upper() + r[1:]
        out.append(r)
    return ''.join(out)


def units():
    out = []
    for stt, (iso, ru, short, en, alt, kind, cap, r, vi, note) in enumerate(RU, 1):
        t_ru, t_en = TYPES[kind]
        out.append({
            'c': f'{stt:02d}', 'iso': iso, 'ru': ru, 'ruShort': short, 'bgn': bgn(ru), 'bgnShort': bgn(short),
            'en': en, 'alt': list(alt), 'vi': vi,
            'type': kind, 'typeEn': t_en, 'typeRu': t_ru, 'city': cap is None,
            'cap': cap[1] if cap else '', 'capRo': bgn(cap[1]) if cap else '', 'capEn': cap[0] if cap else '',
            'capLL': [cap[2], cap[3]] if cap else None,
            'natCap': iso == 'RU-MOW',
            'r': r, 'stt': stt, 'pop': POP_2021[iso], 'popYear': 2021, 'area': AREA[iso], 'note': note,
        })
    return out


def regions():
    """The eight federal districts with their population and area (sums of their units) and the
    BGN romanisation of their Russian names."""
    us = units()
    out = []
    for i, r in enumerate(REGIONS):
        rr = dict(r)
        rr['ro'] = bgn(r['ru'])
        mine = [u for u in us if u['r'] == i]
        rr['pop'] = sum(u['pop'] for u in mine)
        rr['area'] = sum(u['area'] for u in mine)
        out.append(rr)
    return out


def check():
    us = units()
    assert len(us) == 83 and len({u['iso'] for u in us}) == 83
    assert set(POP_2021) == set(AREA) == {u['iso'] for u in us}
    assert POP_CENSUS_TOTAL - POP_CRIMEA - POP_SEVASTOPOL == POP_TOTAL
    assert sum(u['pop'] for u in us) == POP_TOTAL, sum(u['pop'] for u in us)
    assert sum(u['area'] for u in us) == AREA_TOTAL, sum(u['area'] for u in us)
    rs = [u['r'] for u in us]
    assert rs == sorted(rs) and set(rs) == set(range(8))
    # Units per district: Central 18, Northwestern 11, Southern 6 (without Crimea and Sevastopol),
    # North Caucasian 7, Volga 14, Ural 6, Siberian 10, Far Eastern 11.
    assert [rs.count(i) for i in range(8)] == [18, 11, 6, 7, 14, 6, 10, 11], [rs.count(i) for i in range(8)]
    kinds = [u['type'] for u in us]
    assert [kinds.count(k) for k in TYPES] == [21, 9, 46, 2, 1, 4], [kinds.count(k) for k in TYPES]
    for u in us:
        assert u['ru'] and u['ruShort'] and u['en'] and u['en'].replace('–', '-').isascii(), u['c']
        assert all(('\u0400' <= ch <= '\u04ff') or ch in ' -—()' for ch in u['ru'] + u['ruShort']), u['c']
        assert u['city'] == (u['type'] == 'federal city'), u['c']
        if u['capLL']:
            lon, lat = u['capLL']
            assert 19 < lon < 180 and 41 < lat < 70, u['c']
    assert sum(1 for u in us if u['vi']) == 2
    regs = regions()
    assert sum(r['pop'] for r in regs) == POP_TOTAL and sum(r['area'] for r in regs) == AREA_TOTAL
    return us


if __name__ == '__main__':
    us = check()
    print(f'Russia: {len(us)} federal subjects, 2021 census population {POP_TOTAL:,}, area {AREA_TOTAL:,} km²')
    for u in us:
        print(f"{u['stt']:>2} ru{u['c']} {u['iso']:<7} {REGIONS[u['r']]['ab']:<5} {u['ru']:<42} {u['ruShort']:<20} {u['bgn']:<44} "
              f"{u['en']:<38} {u['cap'] or '-':<26} {u['pop']:>11,} {u['area']:>10,}")
    for r in regions():
        print(f"   district {r['num']:<5} {r['ab']:<5} {r['en']:<34} {r['ro']:<42} {r['pop']:>12,} {r['area']:>12,}")
    print('unsure:'); [print('  ', k, '—', v) for k, v in UNSURE.items()]
