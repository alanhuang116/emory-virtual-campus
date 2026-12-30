"""Renders every sound and packs it into public/assets/audio/*.mp3 with src/audio/sounds.json.
   python -I -X utf8 tools/audio/build.py [pack ...]      (recordings must have been decoded with tools/audio/decode.mjs first)

One file holds many sounds. Each file begins with a short burst at a known time: decoders disagree about the delay an MP3 encoder adds, the game finds the burst
and corrects. Loops carry a margin on both sides, so that the jump from loopEnd to loopStart always lands inside the same periodic sound."""
import json, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from scipy.io import wavfile
import birds, drone, nature, steps, taps, things, town
from dsp import SR, active_rms, rms, todb

FFMPEG = str(Path('.cache/tools/audio/node_modules/ffmpeg-static/ffmpeg.exe').resolve()); OUT = Path('public/assets/audio'); TMP = Path('.cache/audio-work/pack'); META = Path('src/audio/sounds.json')
BURST, HEAD, GAP, MARGIN = .05, .3, .12, .25
R = lambda n: np.random.default_rng(n); loops = lambda mod, names, seed: lambda: [(k, mod.LOOPS[k](R(seed + i)), True) for i, k in enumerate(names)]; shots = lambda mod, seed: lambda: [(k, x, False) for k, x, _ in mod.build(R(seed))]
PACKS = {  # name: (sounds, sample rate, kbit/s)
    'birds': (shots(birds, 3), 32000, 56), 'steps': (shots(steps, 5), 32000, 64), 'taps': (shots(taps, 31), 32000, 64), 'things': (shots(things, 61), 32000, 56),
    'wind': (loops(nature, ('leaves', 'air'), 41), 32000, 56), 'rain': (loops(nature, ('rain-leaves', 'rain-hard'), 43), 32000, 64), 'night': (loops(nature, ('crickets', 'chorus'), 45), 32000, 64), 'day': (loops(nature, ('cicadas',), 47), 32000, 56),
    'town': (loops(town, ('murmur', 'traffic', 'brook'), 49), 24000, 40), 'thunder': (lambda: [(k, x, False) for k, x, _ in nature.thunder(R(12))], 16000, 32),
    'drone': (loops(drone, ('rotor',), 51), 32000, 64),
}


def burst():
    t = np.arange(int(HEAD * SR)) / SR - BURST; return .5 * np.cos(2 * np.pi * 3000 * t) * np.exp(-.5 * (t / .0012) ** 2)


def pack(name):
    make, rate, kbps = PACKS[name]; parts, items, at = [burst()], {}, HEAD
    for k, x, is_loop in make():
        if is_loop: m = int(MARGIN * SR); parts.append(np.concatenate([x[-m:], x, x[:m]])); items[k] = [round(at + MARGIN, 5), round(at + MARGIN + len(x) / SR, 5), 1]
        else: parts.append(x); items[k] = [round(at, 5), round(len(x) / SR, 5)]
        parts.append(np.zeros(int(GAP * SR))); at += (len(parts[-2]) + len(parts[-1])) / SR
    y = np.concatenate(parts).astype(np.float32); TMP.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True); w = TMP / f'{name}.wav'; wavfile.write(w, SR, y); f = OUT / f'{name}.mp3'
    subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', str(w), '-ac', '1', '-ar', str(rate), '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-compression_level', '0', '-map_metadata', '-1', '-fflags', '+bitexact', '-flags:a', '+bitexact', str(f)], check=True)
    return {'file': f'audio/{name}.mp3', 'rate': rate, 'burst': BURST, 'items': items}, len(y) / SR, f.stat().st_size


def check(name, info):
    """Decode the finished file again and measure what the game will play."""
    w = TMP / f'{name}.check.wav'; subprocess.run([FFMPEG, '-v', 'error', '-y', '-i', str(OUT / f'{name}.mp3'), '-ar', str(SR), '-c:a', 'pcm_f32le', str(w)], check=True); _, x = wavfile.read(w); off = int(np.argmax(np.abs(x[:int(.25 * SR)]))) / SR - BURST; row = []
    for k, v in info['items'].items():
        a = int((v[0] + off) * SR)
        if len(v) == 3:
            b = int((v[1] + off) * SR); q = x[a:b]; j = int(.02 * SR); d = x[a - j:a + j] - x[b - j:b + j]; row.append(f'{k}: rms {todb(rms(q)):.1f} peak {todb(np.abs(q).max()):.1f} join error {todb(rms(d) / rms(x[a - j:a + j])):.0f} dB, step {np.abs(x[b] - x[a]) / np.abs(np.diff(q)).mean():.1f}x mean step')
        else: q = x[a:a + int(v[1] * SR)]; row.append(f'{k} {todb(active_rms(q)):.0f}/{todb(np.abs(q).max()):.0f}')
    return off, row


if __name__ == '__main__':
    names = sys.argv[1:] or list(PACKS); meta = json.loads(META.read_text('utf8')) if META.exists() else {}; total = 0
    for n in names:
        t = time.time(); info, sec, size = pack(n); meta[n] = info; off, row = check(n, info); print(f'{n}: {sec:.1f} s, {size / 1000:.0f} kB, offset {off * 1000:.1f} ms, {time.time() - t:.1f} s\n   ' + '\n   '.join(row if info["items"] and len(next(iter(info["items"].values()))) == 3 else [' '.join(row)]))
    META.parent.mkdir(parents=True, exist_ok=True); META.write_text(json.dumps({k: meta[k] for k in PACKS if k in meta}, separators=(',', ':')).replace('},"', '},\n"').replace('],"', '], "') + '\n', 'utf8'); print('total', round(sum(f.stat().st_size for f in OUT.glob('*.mp3')) / 1e6, 2), 'MB')
