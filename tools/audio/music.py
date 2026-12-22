"""Fetches the background music, trims and levels it, and writes public/assets/audio/music/*.mp3 with src/audio/music.json.
   .cache/tools/venv/Scripts/python.exe -I -X utf8 tools/audio/music.py [id ...]        (--check: only measure the finished files)

Every recording is CC0 or CC BY, checked on the page of its author. This also writes docs/credits/music.md, which the game shows to visitors. What happens to the music here:
beginning and end are cut to the music, a slow fader ride brings loud and quiet passages closer together, both ends are faded, the whole is set to -20 LUFS and
written as MP3 with a variable bit rate. Steel strings are much brighter than the other recordings, so their treble is softened a little. No other tempo, no other
pitch. The first piece of the list greets a new visitor."""
import json, math, subprocess, sys, time, urllib.request
from pathlib import Path
import numpy as np
from scipy.signal import lfilter, resample_poly

ROOT = Path(__file__).resolve().parents[2]; FFMPEG = str(ROOT / '.cache/tools/audio/node_modules/ffmpeg-static/ffmpeg.exe'); SRC = ROOT / '.cache/audio-work/music/src'; OUT = ROOT / 'public/assets/audio/music'; META = ROOT / 'src/audio/music.json'; CREDITS = ROOT / 'docs/credits/music.md'
SR, LUFS, PEAK = 44100, -20.0, -2.5
BY = ('CC BY 4.0', 'https://creativecommons.org/licenses/by/4.0/'); SB = 'https://www.scottbuckley.com.au/library/'; FMA = 'https://freemusicarchive.org/music/'; FILE = 'https://files.freemusicarchive.org/storage-freemusicarchive-org/'; SBL = "Music by Scott Buckley, released under CC BY 4.0, https://www.scottbuckley.com.au"

# id, title, author, licence, page that states the licence, sound file, calm enough for evening and night, mood, seconds kept (None: to the end), fades, strength of the fader ride (0 none, 1 flat), VBR step of LAME, treble in dB, day of the check, credit line asked for
P = lambda id, title, author, licence, page, url, calm, mood, cut=(0, None), fades=(.05, 4), ride=.5, vbr=7, tone=0, checked='22 December 2026', line='': dict(id=id, title=title, author=author, licence=licence[0], licenceUrl=licence[1], source=page, url=url, calm=calm, mood=mood, cut=cut, fades=fades, ride=ride, vbr=vbr, tone=tone, checked=checked, line=line)
PIECES = [
    P('simplicity', 'Simplicity', 'Scott Buckley', BY, SB + 'simplicity/', SB + 'wp-content/uploads/2024/03/Simplicity.mp3', False, 'light, warm: piano, fiddle, guitar, mandolin, brushed drums, bass', vbr=6, line=SBL),
    P('live-a-simple-life', 'Live A Simple Life', 'Doctor Turtle', BY, FMA + 'Doctor_Turtle/are-you-there-invisible-woman/live-a-simple-life/', FILE + 'tracks/7ugcGpIvU3nuqB6FT22WCLFMbeJSdZUfZfjNs5Yk.mp3', False, 'content, easy: steel-string guitar alone', tone=-6),
    P('castles-in-the-sky', 'Castles in the Sky', 'Scott Buckley', BY, SB + 'castles-in-the-sky/', SB + 'wp-content/uploads/2021/11/sb_castlesinthesky.mp3', False, 'dreamy, strolling: piano, vibraphone', line=SBL),
    P('it-ebbs-and-it-flows', 'It Ebbs and It Flows, But It Never Quite Goes', 'Doctor Turtle', BY, FMA + 'Doctor_Turtle/why-dont-birds-sing/it-ebbs-and-it-flows-but-it-never-quite-goes/', FILE + 'tracks/c4AhquuSlxLyQZBLkmXUBt1UF9RszrYrzvdyoSyd.mp3', False, 'warm, unhurried: steel-string guitar alone', tone=-6),
    P('the-long-way-home', 'The Long Way Home', 'Scott Buckley', BY, SB + 'the-long-way-home/', SB + 'wp-content/uploads/2021/05/sb_thelongwayhome.mp3', True, 'soft, almost a lullaby: piano, soft strings', vbr=6, line=SBL),
    P('peaceful', 'Peaceful', 'Yakov Golman', BY, FMA + 'Yakov_Golman/Piano_album_1/Yakov_Golman_-_Peaceful/', FILE + 'music/ccCommunity/Yakov_Golman/Piano_album_1/Yakov_Golman_-_06_-_Peaceful.mp3', True, 'tender, flowing: piano alone'),
    P('moonlight', 'Moonlight', 'Scott Buckley', BY, SB + 'moonlight/', SB + 'wp-content/uploads/2022/07/Moonlight.mp3', True, 'slow, nostalgic: piano, strings', line=SBL),
]


def fetch(p):
    f = SRC / f"{p['id']}.mp3"
    if not f.exists():
        SRC.mkdir(parents=True, exist_ok=True); b = urllib.request.urlopen(urllib.request.Request(p['url'], headers={'User-Agent': 'campus-research-script/1.0'}), timeout=60).read()
        if len(b) < 5e5: raise RuntimeError(f"{p['id']}: only {len(b)} bytes")
        f.write_bytes(b)
    return f


def decode(f):
    b = subprocess.run([FFMPEG, '-v', 'error', '-i', str(f), '-map', '0:a:0', '-f', 'f32le', '-ac', '2', '-ar', str(SR), '-'], capture_output=True, check=True).stdout; return np.frombuffer(b, np.float32).reshape(-1, 2).astype(np.float64)


# ---- loudness (ITU-R BS.1770-4) --------------------------------------------------------------------------------------
def kweight(x):
    f0, g, q = 1681.974450955533, 3.999843853973347, .7071752369554196; k = math.tan(math.pi * f0 / SR); vh = 10 ** (g / 20); vb = vh ** .4996667741545416; a0 = 1 + k / q + k * k
    x = lfilter([(vh + vb * k / q + k * k) / a0, 2 * (k * k - vh) / a0, (vh - vb * k / q + k * k) / a0], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0], x, axis=0)
    f0, q = 38.13547087602444, .5003270373238773; k = math.tan(math.pi * f0 / SR); a0 = 1 + k / q + k * k; return lfilter([1, -2, 1], [1, 2 * (k * k - 1) / a0, (1 - k / q + k * k) / a0], x, axis=0)


L = lambda p: -.691 + 10 * np.log10(np.maximum(p, 1e-12))
def windows(x, sec, hop):
    c = np.concatenate([[0], np.cumsum((kweight(x) ** 2).sum(1))]); w, h = int(sec * SR), int(hop * SR); i = np.arange(0, len(x) - w + 1, h); return (c[i + w] - c[i]) / w
def loudness(x):
    m = windows(x, .4, .1); g = m[L(m) > -70]; g = g[L(g) > L(g.mean()) - 10]; s = windows(x, 3, .1); s = s[L(s) > -70]; s = L(s[L(s) > L(s.mean()) - 20]); return float(L(g.mean())), float(np.percentile(s, 95) - np.percentile(s, 10))
truepeak = lambda x: 20 * math.log10(max(np.abs(resample_poly(x[:, c], 4, 1)).max() for c in (0, 1)) + 1e-9)


# ---- the work --------------------------------------------------------------------------------------------------------
def bounds(x):
    """Where the music begins and ends: silence before the first note and after the last echo is left out."""
    m = L(windows(x, .1, .02)); on = np.where(m > loudness(x)[0] - 38)[0]; return max(0, on[0] * .02 - .06), min(len(x) / SR, on[-1] * .02 + .5)


def ride(x, k):
    """What a hand on the fader does: follows the loudness of some seconds, never faster, and gives back only a part of the difference. Echoes at the end are left alone."""
    if not k: return x
    hop = .1; s = L(windows(np.concatenate([np.zeros((int(1.5 * SR), 2)), x, np.zeros((int(1.5 * SR), 2))]), 3, hop)); ref = loudness(x)[0]; d = np.clip((ref - s) * k, -6, 4.5); d[s < ref - 18] = np.nan
    ok = np.where(~np.isnan(d))[0]; d = np.interp(np.arange(len(d)), ok, d[ok]); last = len(d) - int(9 / hop); d[last:] = np.minimum(d[last:], d[last]); w = np.hanning(int(7 / hop) | 1); w /= w.sum(); h = len(w) // 2; d = np.convolve(np.pad(d, h, 'edge'), w, 'valid')
    return x * 10 ** (np.interp(np.arange(len(x)) / SR, np.arange(len(d)) * hop, d) / 20)[:, None]


def soften(x, d):
    """A shelf that begins at 700 Hz and reaches `d` decibels at 4 kHz, without shifting anything in time."""
    if not d: return x
    n = len(x) + SR; f = np.fft.rfftfreq(n, 1 / SR); s = np.clip(np.log(np.maximum(f, 1) / 700) / np.log(4000 / 700), 0, 1); return np.fft.irfft(np.fft.rfft(x, n, axis=0) * (10 ** (d * s * s * (3 - 2 * s) / 20))[:, None], n, axis=0)[:len(x)]


def master(x, p):
    a, b = bounds(x); a, b = max(a, p['cut'][0]) if p['cut'][0] else a, min(b, p['cut'][1]) if p['cut'][1] else b; y = ride(soften(x[int(a * SR):int(b * SR)], p.get('tone', 0)), p['ride']).copy(); i, o = (int(f * SR) for f in p['fades'])
    y[:i] *= np.sin(np.linspace(0, np.pi / 2, i))[:, None] ** 2; y[-o:] *= np.cos(np.linspace(0, np.pi / 2, o))[:, None] ** 2; y *= 10 ** ((LUFS - loudness(y)[0]) / 20); t = truepeak(y)
    if t > PEAK: # rarely: a few loud notes are held back by a fast and smooth gain, about 5 ms wide
        lim = 10 ** ((PEAK - .3) / 20); n = int(.005 * SR) | 1; e = np.abs(y).max(1); from_ = np.minimum(1, lim / np.maximum(e, 1e-9)); m = np.lib.stride_tricks.sliding_window_view(np.pad(from_, n // 2, 'edge'), n).min(1); w = np.hanning(n + 2)[1:-1]; y *= np.convolve(np.pad(m, n // 2, 'edge'), w / w.sum(), 'valid')[:, None]
    return y, (a, b)


def encode(y, f, vbr):
    OUT.mkdir(parents=True, exist_ok=True); subprocess.run([FFMPEG, '-v', 'error', '-y', '-f', 'f32le', '-ar', str(SR), '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-q:a', str(vbr), '-compression_level', '0', '-map_metadata', '-1', '-id3v2_version', '0', '-write_xing', '1', '-fflags', '+bitexact', '-flags:a', '+bitexact', str(f)], input=y.astype('<f4').tobytes(), check=True)


def check(p):
    f = OUT / f"{p['id']}.mp3"; x = decode(f); i, r = loudness(x); sec = len(x) / SR; return dict(seconds=round(sec, 1), bytes=f.stat().st_size), f"{p['id']:22s} {sec:6.1f} s {f.stat().st_size / 1e6:5.2f} MB {f.stat().st_size * 8 / sec / 1000:4.0f} kbit/s  {i:6.1f} LUFS  LRA {r:4.1f}  true peak {truepeak(x):5.1f} dB  first 50 ms {20 * math.log10(np.abs(x[:2205]).max() + 1e-9):4.0f} dB  last 50 ms {20 * math.log10(np.abs(x[-2205:]).max() + 1e-9):4.0f} dB"


def credits(made):
    """The page for visitors: who wrote what, under which licence, and what was changed."""
    row = lambda p, m: f"| {p['title']} | {p['author']} | [{p['licence']}]({p['licenceUrl']}) | {p['source']} | {p['checked']} | {'shortened, ' if p['cut'][0] or p['cut'][1] else ''}levelled, faded, {'treble softened, ' if p['tone'] else ''}converted | `{p['id']}.mp3`, {int(m['seconds'] // 60)}:{int(m['seconds'] % 60):02d} |"
    who = sorted({(p['author'], p['line']) for p, _ in made if p['line']}); CREDITS.write_bytes('\n'.join(['# Music', '', 'Now and then a piece of light music is heard on the campus. Every piece was published by its author, on the author\'s own site or on the Free Music Archive, under a licence that lets everybody use and change it as long as the author is named. Our thanks to the musicians. None of them has anything to do with this project or endorses it.', '',
        '| Title | Author | Licence | Source | Checked | Changes | File |', '|---|---|---|---|---|---|---|', *[row(p, m) for p, m in made], '',
        'What the changes are: silence at both ends was removed, loud and quiet passages were brought closer together by a slow change of level, both ends were faded, all pieces were set to the same loudness (-20 LUFS) and saved as smaller MP3 files (`tools/audio/music.py`). Of the guitar pieces the treble was softened a little. Tempo and pitch were not touched.', '', *([ 'As the authors ask to be named:', '', *[f'* {l}' for _, l in who], ''] if who else [])]).encode('utf8'))


if __name__ == '__main__':
    only = [a for a in sys.argv[1:] if not a.startswith('-')]; out, made, total = [], [], 0
    for p in PIECES:
        t = time.time()
        if '--check' not in sys.argv and (not only or p['id'] in only): x = decode(fetch(p)); y, (a, b) = master(x, p); encode(y, OUT / f"{p['id']}.mp3", p['vbr']); print(f"{p['id']}: source {len(x) / SR:.1f} s, {loudness(x)[0]:.1f} LUFS, LRA {loudness(x)[1]:.1f}; kept {a:.1f} to {b:.1f} s ({time.time() - t:.0f} s)")
        elif not (OUT / f"{p['id']}.mp3").exists(): continue
        m, line = check(p); print(line, flush=True); total += m['bytes']; made.append((p, m)); out.append({'id': p['id'], 'file': f"audio/music/{p['id']}.mp3", **{k: p[k] for k in ('title', 'author', 'licence', 'licenceUrl', 'source')}, **m, 'calm': p['calm'], 'mood': p['mood']})
    META.write_bytes(('{ "pieces": [\n' + ',\n'.join('  ' + json.dumps(q, ensure_ascii=False) for q in out) + '\n] }\n').encode('utf8')); credits(made); print('total', round(total / 1e6, 2), 'MB')
