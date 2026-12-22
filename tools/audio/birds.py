"""Bird phrases: cut from field recordings, freed of rumble and hiss, brought to one level."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))  # runs in isolated mode (-I), which hides this folder
import numpy as np
from dsp import SR, active_rms, band, db, fade, gate, level, load, rms, tail, todb

# species: (recording, low Hz, high Hz, noise sample seconds, [phrases in seconds])
B = {
    'cardinal': ('commons_Northern_Cardinal', 1500, 9500, (75.95, 77.3), [(71.05, 73.45), (56.05, 58.55)]),
    'wren': ('commons_Carolina_Wren', 1700, 11000, (22.3, 25.0), [(25.85, 28.0), (31.88, 34.1)]),
    'chickadee': ('commons_Carolina_Chickadee', 2300, 11000, (40.0, 42.4), [(42.62, 45.4)]),
    'chickadee-song': ('commons_Carolina_Chickadee', 2300, 9000, (151.3, 153.0), [(139.95, 141.7), (144.8, 146.6)]),
    'titmouse': ('commons_Tufted_Titmouse', 1500, 9000, (4.6, 6.2), [(0.45, 2.15), (113.95, 115.75)]),
    'robin': ('commons_American_Robin', 1300, 9000, (17.9, 18.8), [(14.7, 16.25), (42.1, 43.95)]),
    'jay': ('commons_Blue_Jay', 1500, 10000, (8.8, 9.7), [(20.1, 21.85), (15.6, 16.2)]),
    'crow': ('commons_American_Crow', 700, 8000, (9.4, 11.4), [(2.15, 5.0), (6.75, 8.4)]),
    'phoebe': ('commons_Eastern_Phoebe', 2300, 11000, (103.7, 105.0), [(102.65, 103.55), (105.25, 106.05), (107.0, 107.95)]),
    'thrush': ('commons_Wood_Thrush', 1450, 9500, (24.3, 25.6), [(22.1, 24.1), (29.75, 31.75), (10.95, 13.0)]),
    'white-throat': ('commons_White-throated_Sparrow', 2300, 9000, (74.0, 75.9), [(76.7, 80.65)]),
    'vireo': ('commons_Red-eyed_Vireo', 2100, 8500, (110.0, 111.1), [(111.5, 112.35), (114.6, 115.35), (116.4, 117.3)]),
    'tanager': ('commons_Summer_Tanager', 1700, 8000, (32.7, 34.1), [(34.2, 39.0)]),
    'chipping': ('commons_Chipping_Sparrow', 3000, 11500, (88.8, 90.4), [(86.15, 88.5)]),
    'pine-warbler': ('commons_Pine_Warbler', 3300, 9500, (26.2, 27.4), [(27.65, 29.95)]),
    'flicker': ('commons_Common_Flicker', 1100, 7500, (4.65, 5.25), [(0.59, 4.3)]),
    'hawk': ('commons_Red-shouldered_Hawk', 900, 9500, (4.4, 5.9), [(6.35, 9.2)]),
    'towhee': ('commons_Eastern_Towhee', 2300, 9000, (46.6, 48.1), [(39.95, 41.35), (45.0, 46.4)]),
    'pewee': ('commons_Eastern_Pewee', 2200, 9500, (3.0, 8.0), [(1.08, 1.98), (29.02, 29.86)]),
    'nighthawk': ('commons_Common_Nighthawk', 1500, 5600, (22.0, 22.8), [(21.35, 21.95), (25.1, 25.75)]),
}


def build(rng):
    out = []
    for name, (rec, lo, hi, quiet, cuts) in B.items():
        hiss = band(load(rec, *quiet), lo, hi)
        for i, (a, b) in enumerate(cuts):
            pre = min(a, .25); x = band(load(rec, a - pre, b + .25), lo, hi); y = gate(x, hiss); y = y[int(pre * SR):len(y) - int(.25 * SR)]
            snr = todb(active_rms(y) / rms(hiss)); y = tail(fade(y, .012, .07), .55, .16, rng, lo * .8, 6000, 7); y = fade(y, .003, .12); out.append((f'{name}-{i + 1}', level(y, -20, -3), {'snr': round(snr, 1)}))
    return out


if __name__ == '__main__':
    import sys
    from scipy.io import wavfile
    for n, x, m in build(np.random.default_rng(3)):
        wavfile.write(f'.cache/audio-work/out/bird_{n}.wav', SR, x.astype(np.float32)); print(f'{n:18s} {len(x) / SR:5.2f} s  above hiss {m["snr"]:5.1f} dB  peak {todb(np.abs(x).max()):5.1f}')
