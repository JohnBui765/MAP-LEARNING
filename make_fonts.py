#!/usr/bin/env python3
"""Make the small fonts the app uses for China's, Japan's, Korea's and Russia's names (dev only; the app ships the result).

    python3 make_fonts.py --noto-sc path/NotoSansSC[wght].ttf --ukai path/ukai.ttc        (China and Singapore)
    python3 make_fonts.py --noto-sc path/NotoSansSC[wght].ttf --sc-only                  (only the print-style files)
    python3 make_fonts.py --noto-jp path/NotoSansJP[wght].ttf --klee path/KleeOne-Regular.ttf  (Japan)
    python3 make_fonts.py --noto-kr path/NotoSansKR[wght].ttf                                (Korea)
    python3 make_fonts.py --noto-ru path/to/@fontsource/noto-sans/package                    (Russia)

Any of the four, or several at once. Needs fontTools and brotli (pip install fonttools brotli).
Sources: China's two fonts are the ones kept in the Hanzi Grid repository
(CHINESE-HANDWRITING-PRACTICE-1/fonts/source/); Japan's come from github.com/google/fonts
(ofl/notosansjp/NotoSansJP[wght].ttf and ofl/kleeone/KleeOne-Regular.ttf), Korea's too
(ofl/notosanskr/NotoSansKR[wght].ttf; Korea has no handwriting font). Writes, next to this
script (or into --out):
  noto-sans-sc-400-subset.woff2   Chinese print style (黑体), Regular weight
  noto-sans-sc-600-subset.woff2   Chinese print style, SemiBold weight (map labels)
      Both cut down to the characters china_table.py uses, plus Latin letters, digits,
      punctuation and the pinyin tone letters.
  ukai-cn-subset.woff2            AR PL UKai CN (楷体, the handwriting style), the Chinese
                                  characters only (the facts panel shows each name in it)
  noto-sans-jp-400-subset.woff2   Japanese print style (ゴシック), Regular weight
  noto-sans-jp-600-subset.woff2   Japanese print style, SemiBold weight (map labels)
      Both cut down to the kanji and kana japan_table.py uses, plus the same Latin set
      (which has the Hepburn long vowels ā ē ī ō ū), and Japanese punctuation.
  klee-one-jp-subset.woff2        Klee One (教科書体, the textbook handwriting style), the kanji
                                  and kana only (the facts panel shows each name in it)
  noto-sans-kr-400-subset.woff2   Korean print style (고딕), Regular weight
  noto-sans-kr-600-subset.woff2   Korean print style, SemiBold weight (map labels)
      Both cut down to the Hangul and Hanja korea_table.py uses (both Koreas), plus the
      Japanese Latin set with the McCune–Reischauer letters ŏ ŭ (Ŏ Ŭ), and punctuation.
  noto-sans-ru-400-subset.woff2   Russian (Cyrillic) print style, Regular weight
  noto-sans-ru-600-subset.woff2   Russian, SemiBold weight (map labels)
      Both hold exactly the Russian alphabet (А–Я, а–я, Ё ё), digits, space, hyphen, dashes,
      parentheses, . , ' and « »: Be Vietnam Pro has no Cyrillic. Load them with a Cyrillic
      unicode-range so Latin text stays in Be Vietnam Pro. Source: the npm package
      @fontsource/noto-sans 5.3.1 (npm pack @fontsource/noto-sans; tarball sha256
      3a2ddff90abcc3ad1099340a63a00af241df743e163427aa066f6f6eb2f1594f), whose files/ folder has
      Noto Sans 2.015 (github.com/notofonts/latin-greek-cyrillic) split by script: the cyrillic
      and latin files of each weight are merged, then cut down. Its LICENSE is OFL-notosans.txt.
  FONTS.txt                       the notice the licences ask for; the entries of fonts not
                                  rebuilt this time are kept as they were
Japan's characters come from japan_table.all_characters() (and any kanji or kana in
japan_table.units()). Until japan_table.py exists, --jp-chars-fixture takes them from the
47-prefecture fixture in jp-check.test.mjs instead (provisional). Korea's likewise come from
korea_table.all_characters() (and any Hangul or Hanja in units_kp() and units_kr()), or with
--kr-chars-fixture from the 29-unit fixture in kr-check.test.mjs (provisional).
Why so small: the full fonts are 9-17 MB each; these are a few tens of KB, so the app stays
quick to install and fits in the offline cache.
"""
import argparse
import datetime
import re
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTCollection, TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parent
TODAY = datetime.date.today().isoformat()
# Latin letters, digits, punctuation and the pinyin tone letters (ā á ǎ à … ǖ ǘ ǚ ǜ); it also has the
# Hepburn macron vowels ā ē ī ō ū and Ā Ē Ī Ō Ū.
LATIN_RANGES = [(0x20, 0x7E), (0xA0, 0xA0), (0xB7, 0xB7), (0xC0, 0xFF), (0x100, 0x101), (0x112, 0x113), (0x12A, 0x12B),
                (0x143, 0x148), (0x14C, 0x14D), (0x16A, 0x16B), (0x1CD, 0x1DC), (0x1F8, 0x1F9), (0x1E3E, 0x1E3F),
                (0x2010, 0x2027), (0x3001, 0x3002)]
LATIN = [chr(cp) for a, b in LATIN_RANGES for cp in range(a, b + 1)]
# Japanese punctuation and marks beyond 、。: ideographic space, 「」, ・ and the long mark ー.
JA_PUNCT = ['\u3000', '「', '」', '・', 'ー', '々']

is_han = lambda ch: '\u3400' <= ch <= '\u9fff' or '\uf900' <= ch <= '\ufaff'
is_hangul = lambda ch: '\uac00' <= ch <= '\ud7a3'
is_kana = lambda ch: '\u3041' <= ch <= '\u30ff' and ch not in '・'


# Japan's fonts keep only the layout features horizontal text uses: their full sets (aalt, nalt, ruby,
# jp78, trad, vert, hwid …) pull in up to five alternate glyphs per character. China's keep all ('*'),
# as before, so their files come out as they always have.
JP_FEATURES = ['ccmp', 'locl', 'liga', 'calt', 'kern', 'mark', 'mkmk', 'palt', 'halt']
# Japan's Latin: China's set without the pinyin-only letters (ǎ ǐ ǒ ǔ ǖ-ǜ, ń ň, ǹ, ḿ); it keeps ā ē ī ō ū.
JP_LATIN = [ch for ch in LATIN if not (0x143 <= ord(ch) <= 0x148 or 0x1CD <= ord(ch) <= 0x1DC
                                       or 0x1F8 <= ord(ch) <= 0x1F9 or 0x1E3E <= ord(ch) <= 0x1E3F)]


# Korea's Latin: Japan's set plus the McCune–Reischauer breves Ŏ ŏ Ŭ ŭ (the North's names in MR).
KR_LATIN = JP_LATIN + ['\u014e', '\u014f', '\u016c', '\u016d']
# Hangul the app may show beyond the unit names: the two countries' own names.
KR_EXTRA = '대한민국 조선민주주의인민공화국 한국 북한 남한 大韓民國 朝鮮民主主義人民共和國'


def cut_down(font, characters, notice, features=('*',)):
    """Keep only `characters` in `font` and write `notice` into its description (name ID 10)."""
    options = subset.Options()
    options.name_IDs = ['*']           # keep every name record: the licences ask to keep the copyright
    options.name_languages = ['*']
    options.hinting = False
    options.notdef_outline = True
    options.layout_features = list(features)
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=[ord(ch) for ch in characters])
    subsetter.subset(font)
    font['name'].setName(notice, 10, 3, 1, 0x409)
    font.flavor = 'woff2'
    return font


def save(font, chars, notice, out, features=('*',)):
    cut_down(font, chars, notice, features).save(str(out))
    print(f'{out.name}: {out.stat().st_size / 1024:.1f} KB')
    return out.name, notice


def noto_weights(path, label, chars, latin_extra, what, licence, out_dir, stem, latin=None, features=None):
    """The 400 and 600 instances of a Noto Sans CJK variable font, cut down. latin/features default to
    China's (LATIN, all features) or, for noto-sans-jp, Japan's (JP_LATIN + JA_PUNCT, JP_FEATURES)."""
    made = []
    for weight, style in ((400, 'Regular'), (600, 'SemiBold')):
        noto = instancer.instantiateVariableFont(TTFont(path), {'wght': weight}, updateFontNames=True)
        have = {chr(cp) for cp in noto.getBestCmap()}
        missing = [ch for ch in chars if ch not in have]
        if missing: print(f'  {label} {weight} is missing {"".join(missing)}')
        notice = (f'Modified version of {label} for Map Learning: the {style} ({weight}) weight of the variable font, '
                  f'reduced on {TODAY} with fontTools to {what} plus Latin, {latin_extra} and punctuation; hinting '
                  f'removed; saved as WOFF2. Licensed under the SIL Open Font License 1.1 (see {licence}).')
        jp = stem == 'noto-sans-jp'
        lat = latin if latin is not None else (JP_LATIN + JA_PUNCT if jp else LATIN)
        feats = features if features is not None else (JP_FEATURES if jp else ('*',))
        wanted = [ch for ch in chars + lat if ch in have]
        out = out_dir / f'{stem}-{weight}-subset.woff2'
        made.append(save(noto, wanted, notice, out, feats))
        check = {chr(cp) for cp in TTFont(str(out)).getBestCmap()}
        lost = [ch for ch in chars + lat if ch in have and ch not in check]
        print(f'  {out.name}: {len(check)} characters mapped; {"all kept" if not lost else "LOST " + "".join(lost)}')
    return made


def sc_chars():
    """The print-style Chinese font holds China's characters and Singapore's (sg_table.py)."""
    import china_table, sg_table
    cn = china_table.all_characters()
    return list(cn) + [ch for ch in sg_table.all_characters() if ch not in cn]


def build_sc(noto_path, out_dir):
    """Only the two Noto Sans SC weights (China + Singapore); the KaiTi file is left as it is."""
    hanzi = sc_chars()
    what = f'{len(hanzi)} Chinese characters (China’s provinces, capitals and abbreviations, and Singapore’s planning areas)'
    made = noto_weights(noto_path, 'Noto Sans SC', hanzi, 'pinyin', what, 'OFL-notosanssc.txt', out_dir, 'noto-sans-sc')
    print(f'{len(hanzi)} Chinese characters in the print style')
    return made


def build_cn(noto_path, ukai_path, out_dir):
    import china_table
    hanzi = china_table.all_characters()
    what = f'{len(hanzi)} Chinese characters (China’s provinces, capitals and abbreviations)'
    made = build_sc(noto_path, out_dir)
    kai = TTCollection(ukai_path).fonts[0]       # face 0 is "AR PL UKai CN"
    have = {chr(cp) for cp in kai.getBestCmap()}
    missing = [ch for ch in hanzi if ch not in have]
    if missing: print(f'  AR PL UKai CN is missing {"".join(missing)}')
    notice = (f'Modified version of AR PL UKai CN for Map Learning: reduced on {TODAY} with fontTools to {what}; '
              'hinting removed; saved as WOFF2. Licensed under the Arphic Public License (see LICENSE-ukai.txt).')
    made.append(save(kai, [ch for ch in hanzi if ch in have], notice, out_dir / 'ukai-cn-subset.woff2'))
    print(f'{len(hanzi)} Chinese characters: {"".join(hanzi)}')
    return made


def fixture_chars():
    """Provisional: the kanji and kana of the 47-prefecture fixture in jp-check.test.mjs."""
    text = (ROOT / 'jp-check.test.mjs').read_text(encoding='utf-8')
    rows = re.search(r'const ROWS = `(.*?)`', text, re.S).group(1)
    return sorted({ch for ch in rows + '日本都道府県' if is_han(ch) or is_kana(ch)})


def japan_chars(use_fixture):
    if use_fixture:
        print('PROVISIONAL: Japan characters from the jp-check.test.mjs fixture, not japan_table.py')
        return fixture_chars(), 'provisional'
    import japan_table
    chars = set(japan_table.all_characters())
    if hasattr(japan_table, 'units'):            # any kanji or kana the table holds, in case
        for u in japan_table.units():            # all_characters() lists the kanji alone
            for v in (u.values() if isinstance(u, dict) else []):
                if isinstance(v, str): chars.update(ch for ch in v if is_han(ch) or is_kana(ch))
    return sorted(ch for ch in chars if is_han(ch) or is_kana(ch)), 'japan_table'


def build_jp(noto_path, klee_path, out_dir, use_fixture):
    chars, source = japan_chars(use_fixture)
    kanji = [ch for ch in chars if is_han(ch)]
    kana = [ch for ch in chars if is_kana(ch)]
    if not kana: print('  WARNING: no kana among the characters')
    what = f'{len(kanji)} kanji and {len(kana)} kana (Japan’s prefectures and capitals)'
    made = noto_weights(noto_path, 'Noto Sans JP', chars, 'Hepburn long vowels', what, 'OFL-notosansjp.txt',
                        out_dir, 'noto-sans-jp')
    klee = TTFont(klee_path)
    have = {chr(cp) for cp in klee.getBestCmap()}
    missing = [ch for ch in chars if ch not in have]
    print(f'  Klee One is missing {"".join(missing) or "nothing"}')
    notice = (f'Modified version of Klee One for Map Learning: the Regular weight, reduced on {TODAY} with fontTools '
              f'to {what}; hinting removed; saved as WOFF2. Licensed under the SIL Open Font License 1.1 '
              '(see OFL-kleeone.txt).')
    made.append(save(klee, [ch for ch in chars + JA_PUNCT if ch in have], notice, out_dir / 'klee-one-jp-subset.woff2',
                     JP_FEATURES))
    print(f'{len(chars)} Japanese characters ({source}): {"".join(chars)}')
    return made


def fixture_kr_chars():
    """Provisional: the Hangul and Hanja of the 29-unit fixture in kr-check.test.mjs."""
    text = (ROOT / 'kr-check.test.mjs').read_text(encoding='utf-8')
    rows = ''.join(re.findall(r'_ROWS = `(.*?)`', text, re.S))
    return sorted({ch for ch in rows + KR_EXTRA if is_han(ch) or is_hangul(ch)})


def korea_chars(use_fixture):
    if use_fixture:
        print('PROVISIONAL: Korea characters from the kr-check.test.mjs fixture, not korea_table.py')
        return fixture_kr_chars(), 'provisional'
    sys.path.insert(0, str(ROOT))
    import korea_table
    chars = set(korea_table.all_characters()) | set(KR_EXTRA)
    for fn in ('units_kp', 'units_kr', 'units'):
        for u in (getattr(korea_table, fn)() if hasattr(korea_table, fn) else []):
            for v in (u.values() if isinstance(u, dict) else []):
                for x in (v if isinstance(v, (list, tuple)) else [v]):
                    if isinstance(x, str): chars.update(x)
    return sorted(ch for ch in chars if is_han(ch) or is_hangul(ch)), 'korea_table'


def build_kr(noto_path, out_dir, use_fixture):
    chars, source = korea_chars(use_fixture)
    hangul = [ch for ch in chars if is_hangul(ch)]
    hanja = [ch for ch in chars if is_han(ch)]
    what = f'{len(hangul)} Hangul syllables and {len(hanja)} Hanja (North and South Korea’s provincial-level units)'
    made = noto_weights(noto_path, 'Noto Sans KR', chars, 'McCune–Reischauer ŏ ŭ', what, 'OFL-notosanskr.txt',
                        out_dir, 'noto-sans-kr', latin=KR_LATIN + JA_PUNCT, features=JP_FEATURES)
    print(f'{len(chars)} Korean characters ({source}): {"".join(chars)}')
    return made


ORDER = ['noto-sans-sc-400-subset.woff2', 'noto-sans-sc-600-subset.woff2', 'ukai-cn-subset.woff2',
         'noto-sans-jp-400-subset.woff2', 'noto-sans-jp-600-subset.woff2', 'klee-one-jp-subset.woff2',
         'noto-sans-kr-400-subset.woff2', 'noto-sans-kr-600-subset.woff2',
         'noto-sans-ru-400-subset.woff2', 'noto-sans-ru-600-subset.woff2']


# Russia: the whole Russian alphabet (not only the letters of today's names, so a new name or a
# Cyrillic alternative never falls back to another font), and what Russian names are written with.
RU_LETTERS = [chr(cp) for cp in range(0x410, 0x450)] + ['\u0401', '\u0451']
RU_OTHER = list(' \u00a0-()0123456789.,\'\u2013\u2014\u00ab\u00bb')


def build_ru(pkg_dir, out_dir):
    """Noto Sans 400 and 600 from the @fontsource/noto-sans package: its cyrillic and latin
    WOFF2 files of each weight merged into one font, then cut down to RU_LETTERS + RU_OTHER."""
    import io
    from fontTools.merge import Merger
    files = Path(pkg_dir) / 'files'
    made = []
    for weight, style in ((400, 'Regular'), (600, 'SemiBold')):
        parts = []
        for script in ('cyrillic', 'latin'):
            f = TTFont(str(files / f'noto-sans-{script}-{weight}-normal.woff2'))
            f.flavor = None
            buf = io.BytesIO(); f.save(buf); buf.seek(0)
            parts.append(buf)
        noto = Merger().merge(parts)
        have = {chr(cp) for cp in noto.getBestCmap()}
        chars = RU_LETTERS + RU_OTHER
        missing = [ch for ch in chars if ch not in have]
        if missing: print(f'  Noto Sans {weight} is missing {"".join(missing)!r}')
        what = f'the {len(RU_LETTERS)} letters of the Russian alphabet'
        notice = (f'Modified version of Noto Sans for Map Learning: the {style} ({weight}) weight (Noto Sans 2.015 as '
                  f'packaged by @fontsource/noto-sans 5.3.1, its cyrillic and latin files merged), reduced on {TODAY} '
                  f'with fontTools to {what} plus digits, space, hyphen, dashes, parentheses and Russian punctuation; '
                  'hinting removed; saved as WOFF2. Licensed under the SIL Open Font License 1.1 (see OFL-notosans.txt).')
        out = out_dir / f'noto-sans-ru-{weight}-subset.woff2'
        wanted = [ch for ch in chars if ch in have]
        made.append(save(noto, wanted, notice, out, JP_FEATURES))
        check = {chr(cp) for cp in TTFont(str(out)).getBestCmap()}
        lost = [ch for ch in chars if ch not in check]
        extra = sorted(check - set(chars))
        print(f'  {out.name}: {len(check)} characters mapped; '
              f'{"all kept" if not lost else "LOST " + "".join(lost)}{"; extra " + "".join(extra) if extra else ""}')
    return made


def write_notice(out_dir, made):
    """FONTS.txt: one entry per font; the entries of fonts not rebuilt now are kept as they were."""
    path = out_dir / 'FONTS.txt'
    old = path.read_text(encoding='utf-8') if path.exists() else ''
    entries = dict(re.findall(r'^(\S+\.woff2)\n  (.+)$', old, re.M))
    entries.update(made)
    title = 'Fonts used by Map Learning for China’s, Japan’s, Korea’s and Russia’s names'
    text = [title, '=' * len(title), '',
            'The map labels and the table use Be Vietnam Pro (OFL.txt) for Vietnamese and English, the two',
            'Noto Sans SC files below for Chinese characters and pinyin, and the two Noto Sans JP files for',
            'Japanese kanji, kana and Hepburn romaji, and the two Noto Sans KR files for Korean Hangul and',
            'Hanja (North and South), and the two Noto Sans RU files for Russian (Cyrillic). The facts panel shows each Chinese name in the KaiTi',
            '(handwriting) style of AR PL UKai CN, the font Hanzi Grid prints its practice sheets with, and each',
            'Japanese name in Klee One, a textbook (kyōkasho-tai) handwriting style.',
            'All are MODIFIED (cut-down) copies, made by make_fonts.py (earlier make_cn_fonts.py) from the full',
            'fonts: the KaiTi one kept in the Hanzi Grid repository (CHINESE-HANDWRITING-PRACTICE-1/fonts/source/), Noto Sans SC from github.com/google/fonts (ofl/notosanssc),',
            'the Japanese and Korean ones from github.com/google/fonts (ofl/notosansjp, ofl/kleeone, ofl/notosanskr).',
            'The same notice is written into each file’s "Description" name record.', '']
    for name in ORDER + sorted(set(entries) - set(ORDER)):
        if name in entries: text += [name, '  ' + entries[name], '']
    text += ['Noto Sans SC: Copyright 2014-2021 Adobe (https://github.com/notofonts/noto-cjk), SIL Open Font License 1.1',
             '  (OFL-notosanssc.txt). The name does not use the Reserved Font Name "Source".',
             'AR PL UKai CN: Copyright 1999 Arphic Technology Co., Ltd., Arphic Public License (LICENSE-ukai.txt, unchanged).',
             'Noto Sans JP: Copyright 2014-2021 Adobe (https://github.com/notofonts/noto-cjk), SIL Open Font License 1.1',
             '  (OFL-notosansjp.txt). The name does not use the Reserved Font Name "Source".',
             'Klee One: Copyright 2020 The Klee Project Authors (https://github.com/fontworks-fonts/Klee), SIL Open Font',
             '  License 1.1 (OFL-kleeone.txt).',
             'Noto Sans KR: Copyright 2014-2021 Adobe (https://github.com/notofonts/noto-cjk), SIL Open Font License 1.1',
             '  (OFL-notosanskr.txt). The name does not use the Reserved Font Name "Source".',
             'Noto Sans (Russian): Copyright 2022 The Noto Project Authors (https://github.com/notofonts/latin-greek-cyrillic),',
             '  SIL Open Font License 1.1 (OFL-notosans.txt), from the npm package @fontsource/noto-sans 5.3.1.', '']
    path.write_text('\n'.join(text), encoding='utf-8')
    print(f'{path.name} written')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--noto-sc'); ap.add_argument('--ukai')
    ap.add_argument('--sc-only', action='store_true', help='with --noto-sc and no --ukai: rebuild only the two Noto Sans SC files')
    ap.add_argument('--noto-jp'); ap.add_argument('--klee'); ap.add_argument('--noto-kr')
    ap.add_argument('--noto-ru', help='the unpacked @fontsource/noto-sans package folder (the one holding files/)')
    ap.add_argument('--jp-chars-fixture', action='store_true',
                    help='take Japan’s characters from the jp-check.test.mjs fixture (provisional, before japan_table.py)')
    ap.add_argument('--kr-chars-fixture', action='store_true',
                    help='take Korea’s characters from the kr-check.test.mjs fixture (provisional, before korea_table.py)')
    ap.add_argument('--out', default=str(ROOT), help='folder to write into (default: next to this script)')
    a = ap.parse_args()
    if (bool(a.noto_sc) != bool(a.ukai) and not (a.sc_only and a.noto_sc)) or bool(a.noto_jp) != bool(a.klee) or not (a.noto_sc or a.noto_jp or a.noto_kr or a.noto_ru):
        sys.exit('Give --noto-sc with --ukai, and/or --noto-jp with --klee, and/or --noto-kr, and/or --noto-ru.')
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    made = []
    if a.noto_sc: made += build_sc(a.noto_sc, out) if a.sc_only and not a.ukai else build_cn(a.noto_sc, a.ukai, out)
    if a.noto_jp: made += build_jp(a.noto_jp, a.klee, out, a.jp_chars_fixture)
    if a.noto_kr: made += build_kr(a.noto_kr, out, a.kr_chars_fixture)
    if a.noto_ru: made += build_ru(a.noto_ru, out)
    write_notice(out, made)


if __name__ == '__main__':
    main()
