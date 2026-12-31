"""Web fonts for the interface: cut to the characters that are used, saved as WOFF2 in public/assets/ui/fonts.

    .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ui/fonts.py          build
    .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/ui/fonts.py --check  only say which Chinese heading characters are missing

Crimson Pro for titles and Open Sans for text, as in Emory's brand guide (docs/STYLE.md); a light Song face for Chinese titles. Chinese text uses the reader's own
system font. Run it again whenever a Chinese title or place name in src/ui/i18n.ts or data/content changes: song.woff2 only holds the characters that occur in
headings. song-more.woff2 holds the other 3 000 common ones; a browser fetches it only when a heading needs one of them, so a forgotten run costs a download and never
a heading set in two typefaces. Sources (all SIL OFL 1.1) are expected in .cache/font-src; links in docs/credits/interface.md.
"""
import io, json, pathlib, re, sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.cache/tools/ui/py'))  # brotli
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

SRC, OUT = ROOT / '.cache/font-src', ROOT / 'public/assets/ui/fonts'
LATIN = ''.join(map(chr, range(0x20, 0x7F))) + ''.join(map(chr, range(0xA0, 0x180))) + '‘’“”–—…•′″€™−×⁄'
PLAIN = ''.join(map(chr, range(0x20, 0x7F))) + '‘’“”–—…éèêëáàâäãåçñóòôöõúùûü'
# Fields whose Chinese text is set as a heading somewhere: names, titles, labels, artists.
HEADINGS = ('name', 'title', 'label', 'role', 'next', 'rank')


def heading_chars():
    """Every non-Latin character that can appear in a Chinese heading."""
    seen = set('北东南西阿特兰大校园护照')
    table = (ROOT / 'src/ui/i18n.ts').read_text('utf8')
    for en, zh in re.findall(r"\['((?:[^'\\]|\\.)*)', '((?:[^'\\]|\\.)*)'\]", table):
        seen |= set(zh)

    def walk(node, key=''):
        if isinstance(node, dict):
            for k, v in node.items():
                if k == 'zh' and isinstance(v, str) and key in HEADINGS:
                    seen.update(v)
                walk(v, k if k not in ('en', 'zh') else key)
        elif isinstance(node, list):
            for v in node:
                walk(v, key)
    for f in sorted((ROOT / 'data/content').glob('*.json')) if (ROOT / 'data/content').exists() else []:
        walk(json.loads(f.read_text('utf8')))
    names = ROOT / 'public/assets/world/names.json'
    if names.exists():
        for a in json.loads(names.read_text('utf8')).get('areas', []):
            seen |= set(a.get('zh') or '')
    # Lawns, gardens and woods, which the big map writes in the same face.
    for zh in re.findall(r"'([^'\\]*)'", (ROOT / 'src/ui/where.ts').read_text('utf8')):
        seen |= set(zh)
    # Titles, notices and ranks written in the game's own code.
    for f in sorted((ROOT / 'src/play').glob('*.ts')) if (ROOT / 'src/play').exists() else []:
        for zh in re.findall(r"zh: ?'((?:[^'\\]|\\.){1,40})'", f.read_text('utf8')):
            seen |= set(zh)
    # The small games and the drone: names, titles and results, the short ones of their words.
    for f in sorted((ROOT / 'src/play').glob('*/**/*.ts')):
        for zh in re.findall(r"T\('(?:[^'\\]|\\.)*', ?'((?:[^'\\]|\\.){1,8})'\)", f.read_text('utf8')):
            seen |= set(zh)
    # What the figures wear: it stands under the one that the visitor chooses on the first page.
    seen |= set(re.findall(r'[\u3400-\u9fff]', (ROOT / 'public/assets/characters/people.json').read_text('utf8')))
    # The first page, before anything else is there.
    for zh in re.findall(r'[\u3400-\u9fff]{1,12}', (ROOT / 'index.html').read_text('utf8')):
        seen |= set(zh)
    for extra in ('dev/ui.fixture.ts',):
        p = ROOT / extra
        if p.exists():
            for zh in re.findall(r"'([^'\\]{1,24})'", p.read_text('utf8')):
                seen |= set(zh)
    return {c for c in seen if ord(c) > 0x2000} | {'·'}


def common():
    """The first level of GB 2312: 3755 characters that cover ordinary Chinese and every usual transcription of a name."""
    return {bytes((a, b)).decode('gb2312') for a in range(0xB0, 0xD8) for b in range(0xA1, 0xFF) if not (a == 0xD7 and b > 0xF9)}


def trimmed(font, chars, features, flavor=None):
    """The font with only these characters, written and read once more (the subsetter wants an entry for every glyph in every table)."""
    o = subset.Options()
    o.flavor, o.layout_features, o.hinting, o.desubroutinize = flavor, features, False, True
    o.drop_tables += ['FFTM', 'DSIG']
    o.name_IDs, o.notdef_outline, o.recalc_bounds = [0, 1, 2, 5, 13, 14], True, True
    s = subset.Subsetter(o)
    s.populate(text=''.join(chars))
    s.subset(font)
    b = io.BytesIO()
    subset.save_font(font, b, o)
    return b


def save(path, chars, name, features, **axes):
    """Cut to the characters first, which makes fixing or shortening the axes a matter of seconds, and once more for what that leaves over."""
    f = instancer.instantiateVariableFont(TTFont(trimmed(TTFont(SRC / path), chars, features)), axes)
    b = io.BytesIO()
    f.save(b)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_bytes(trimmed(TTFont(b), chars, features, 'woff2').getvalue())
    print(f'{name:32s} {len(chars):5d} chars  {(OUT / name).stat().st_size / 1024:7.1f} KB')


if __name__ == '__main__':
    if '--check' in sys.argv:
        have = set(TTFont(OUT / 'song.woff2').getBestCmap())
        lost = sorted(c for c in heading_chars() if ord(c) not in have)
        print('missing:', ''.join(lost) if lost else 'none')
        sys.exit(1 if lost else 0)
    latin = ['kern', 'liga', 'lnum', 'tnum', 'pnum', 'case', 'mark', 'mkmk', 'ccmp', 'locl', 'rvrn']
    save('crimson/CrimsonPro[wght].ttf', LATIN, 'crimson.woff2', latin, wght=(200, 500))
    save('crimson/CrimsonPro-Italic[wght].ttf', PLAIN, 'crimson-italic.woff2', ['kern', 'liga', 'ccmp', 'locl'], wght=300)
    save('opensans/OpenSans[wdth,wght].ttf', LATIN, 'opensans.woff2', latin, wdth=100, wght=(400, 700))
    few, song = heading_chars(), ['kern', 'locl', 'ccmp', 'halt', 'palt']
    save('NotoSerifSC.ttf', sorted(few), 'song.woff2', song, wght=(300, 500))
    save('NotoSerifSC.ttf', sorted(common() - few), 'song-more.woff2', song, wght=400)
