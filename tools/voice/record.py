# Records what lines.mjs has listed: two takes of every line, each written down again by a recogniser, measured and compared; the better one is kept, and what fails is spoken again, up to six times.
#   PY=<kit>/venv/Scripts/python.exe        (the kit: see speak.py)
#   nice -n 15 $PY tools/voice/record.py                     everything that is still missing; may be stopped and started again at any moment
#   … record.py --first 200                  a cross-section of all voices first       --only place,walk    only these kinds       --voice en-g,zh-g       --hours 1.5
#   … record.py --again KEY[,KEY]            forget the takes of these lines (the names of their files) and speak them anew
#   … record.py --mix                        no card needed: the chosen takes -> .cache/voice/site/<voice>/<key>.mp3, index.<lang>.bin and .cache/voice/review.json (what a person should look at)
#   … record.py --rate 32,40               kbit/s of the people and of the guide (this is what it does without being told)
#   … record.py --table                      how the takes measure, voice by voice
#   … record.py --proof 10                   of every voice ten finished files, taken at random: is the name that of the words, are the words those of the line, is the voice the right one? A table, and .cache/voice/proof.json
#   … record.py --readings                   Chinese: characters with two readings (行, 长, 乐 …): in which of them are they heard? Prints where it is not clearly the one of the dictionary
#   … record.py --voice zh-g --by zh-g=zh-g2                               the pages of the guide, spoken by his understudy (cast.json: whoever has `spare`)
#   … record.py --mix --voice zh-g --by zh-g=zh-g2 --site .cache/voice/spare      and put aside. To give her the part for good: "by": "zh-g2" in the entry zh-g of cast.json, then record.py --mix
import argparse, ctypes, hashlib, json, os, random, statistics, struct, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
A = argparse.ArgumentParser(); [A.add_argument(f'--{n}', **k) for n, k in dict(first=dict(type=int), only=dict(default=''), voice=dict(default=''), hours=dict(type=float, default=99), again=dict(default=''), mix=dict(action='store_true'), table=dict(action='store_true'), readings=dict(action='store_true'), tries=dict(type=int, default=6), gb=dict(type=float, default=9.5), rate=dict(default=''), show=dict(default=''), proof=dict(type=int), by=dict(default=''), site=dict(default='')).items()]; A = A.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); os.environ.setdefault('OMP_NUM_THREADS', '4')
for d in ('vcruntime140_1', 'msvcp140', 'msvcp140_1', 'msvcp140_2', 'concrt140') if os.name == 'nt' else (): ctypes.CDLL(rf'C:\Windows\System32\{d}.dll')  # before numpy: see speak.py
if os.name == 'nt': # somebody works at this machine: everybody else comes first; but Windows would also slow the clock down for such a guest, and then the card waits for the processor nearly all of the time
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40); ctypes.windll.kernel32.SetProcessInformation(ctypes.c_void_p(-1), 4, (ctypes.c_ulong * 3)(1, 1, 0), 12)
import numpy as np, soundfile as sf, scipy.signal as sig, scipy.ndimage as nd, soxr
from hear import error, units, measure, lufs, level, runs
ROOT = os.path.abspath(os.path.join(HERE, '..', '..')); CACHE = os.path.join(ROOT, '.cache', 'voice'); KIT = os.environ.get('VOICE_KIT') or open(os.path.join(CACHE, 'kit.txt'), encoding='utf8').read().strip(); TAKES = os.path.join(KIT, 'takes'); BOOK = os.path.join(TAKES, 'book.jsonl'); SITE = os.path.abspath(A.site) if A.site else os.path.join(CACHE, 'site'); os.makedirs(TAKES, exist_ok=True)
LINES = json.load(open(os.path.join(CACHE, 'lines.json'), encoding='utf8')); ORDER = ['place', 'walk', 'art', 'door', 'thing', 'phrase', 'line', 'story', 'way', 'more']; SEATS = ['f1', 'f2', 'm1', 'm2', 'p1', 'p2', 'g']; SR = 24000

# ---- pieces: a page of the guide is spoken in groups of sentences, a line by somebody on the campus in one breath ----
import re
def pieces(say, lang):
    s = [x for x in (re.split(r'(?<=[。！？])(?![”」』）])|(?<=[。！？][”」』）])', say) if lang == 'zh' else re.split(r'(?:(?<=[.!?])(?<![A-Z]\.)|(?<=[.!?][”"’)]))\s+(?=[A-Z“"‘0-9])', say)) if x and x.strip()]; most = 78 if lang == 'zh' else 235; s = [y for x in s for y in ([x] if len(x) < most * 1.25 else re.split('(?<=；)' if lang == 'zh' else r'(?<=;)\s+', x)) if y.strip()]; total = sum(map(len, s)); k = max(1, -(-total // most)); out = ['']
    for x in s:
        want = total / k
        if out[-1] and (len(out[-1]) + len(x) / 2 > want): out.append('')
        out[-1] += ('' if lang == 'zh' or not out[-1] else ' ') + x
    return [x.strip() for x in out]
uid = lambda voice, text: f'{voice}-{hashlib.sha1(text.encode()).hexdigest()[:12]}'; SPEED = {'zh': 4.4, 'en': 14.3}; guess = lambda voice, text: len(text) / SPEED[voice[:2]] * (1.12 if voice.endswith('-g') else 1) + .3
# Who speaks a part: usually whoever it is named after.
PLAYS = {v: c.get('by', v) for v, c in json.load(open(os.path.join(HERE, 'cast.json'), encoding='utf8')).items()}; PLAYS.update(x.split('=') for x in A.by.split(',') if x)
PARTS = {f"{l['voice']}/{l['key']}": [(uid(PLAYS[l['voice']], p), PLAYS[l['voice']], p) for p in pieces(l['say'], l['lang'])] for l in LINES}

# ---- the book of takes ----
def book():
    T = {}
    if os.path.exists(BOOK):
        for r in open(BOOK, encoding='utf8'):
            try: r = json.loads(r)
            except ValueError: continue  # cut off when somebody stopped the work
            if r.get('gone'): T.pop(r['u'], None); continue
            if r['err']: r['err'] = round(error(r['text'], r['said'], r['v'][:2] == 'zh'), 3)  # by the rules of today: hear.py may have learnt something since
            T.setdefault(r['u'], {})[r['k']] = r  # (one file, one record: the last)
    return {u: list(t.values()) for u, t in T.items()}
REF = {}
def judge(T):
    """What counts as good depends on how this voice usually is: its pace, its pitch. Gives every take a list of faults (`bad`) and a number, the smaller the better."""
    by = {}; [by.setdefault(r['v'], []).append(r) for t in T.values() for r in t]
    for v, R in by.items():
        ok = [r for r in R if r['err'] <= .05 and r['n'] >= 6] or R; pace = lambda r: r['n'] / max(.25, r['sec'] - r['still']); mid = statistics.median(map(pace, ok)); f0 = statistics.median([r['f0'] for r in ok if r['f0']] or [1]); like = statistics.median(r['same'] for r in ok)
        for r in R:
            few = r['n'] < 6; p = np.log2(pace(r) / mid); q = abs(12 * np.log2(max(r['f0'], 1) / f0)) if r['f0'] else 0; bad = []
            sure = 'clear' in r and r['clear'][0] >= 3 and r['clear'][1] <= 4; r['miss'] = .4 if sure else r['err'] * r['n']
            if not sure and r['err'] > .05: bad.append('words')
            if abs(p) > (.95 if few else .5): bad.append('pace')
            if q > (7 if few else 4.5): bad.append('pitch')
            if r['clip'] > 3: bad.append('clipped')
            if r['clicks'] > 2 + r['sec'] / 4: bad.append('clicks')
            if r['cut'] > -16: bad.append('cut')
            if r['gap'] > (1.6 if v.endswith('-g') else 1.3): bad.append('pause')
            if r['floor'] > -30 and r['sec'] > 1.5: bad.append('noise')
            if r['same'] < like - (.45 if r['sec'] < 1.5 else .3 if r['sec'] < 4 else .22): bad.append('voice')
            if r.get('halves') is not None and r['halves'] < .3: bad.append('changes')
            r['bad'] = bad; r['score'] = min(1.4, .35 * r['miss']) + abs(p) * .8 + q * .04 + (like - r['same']) * 1.2 + .15 * r['clicks'] / max(1, r['sec']) + 1.5 * len(bad) + (.3 if r['span'] < 5 and r['sec'] > 3 else 0)
    return T
best = lambda t: min(t, key=lambda r: r['score'])

# ---- speaking --------------------------------------------------------------------------------------------------------------------
def chosen():
    kinds, voices = [x for x in A.only.split(',') if x], [x for x in A.voice.split(',') if x]; L = [l for l in LINES if (not kinds or l['kind'] in kinds) and (not voices or l['voice'] in voices)]
    if A.first: # of every voice the same number, of every kind and length some
        random.seed(3); by = {}; [by.setdefault(l['voice'], []).append(l) for l in L]; L = []
        for v, ls in by.items(): ls.sort(key=lambda l: len(l['say'])); k = min(len(ls), -(-A.first // len(by))); L += [ls[int((i + random.random()) * len(ls) / k)] for i in range(k)]
    seen, out = set(), []
    for l in sorted(L, key=lambda l: ORDER.index(l['kind'])):
        for p in PARTS[f"{l['voice']}/{l['key']}"]:
            if p[0] not in seen: seen.add(p[0]); out.append((*p, ORDER.index(l['kind']) // 5))
    return out
class Ear:
    def __init__(s):
        import torch; from transformers import WhisperForConditionalGeneration, WhisperProcessor; p = os.path.join(KIT, 'models', 'whisper'); s.t = torch; s.p = WhisperProcessor.from_pretrained(p); s.m = WhisperForConditionalGeneration.from_pretrained(p, dtype=torch.float16, use_safetensors=True, attn_implementation='sdpa').to('cuda:0').eval()
    def away(s, off):
        if off != getattr(s, 'off', False): s.off = off; s.m.to('cpu' if off else 'cuda:0'); s.t.cuda.empty_cache()
    def __call__(s, waves, langs, n=16):
        s.m.to('cuda:0'); y = [np.pad(soxr.resample(w, SR, 16000), (4800, 8000)) for w in waves]; out = [''] * len(y)
        for lang in ('en', 'zh'):
            I = sorted((i for i in range(len(y)) if langs[i] == lang), key=lambda i: len(y[i]))
            for b in range(0, len(I), n):
                J = I[b:b + n]; f = s.p([y[k] for k in J], sampling_rate=16000, return_tensors='pt'); g = s.m.generate(f.input_features.to('cuda:0', s.t.float16), language=lang, task='transcribe', max_new_tokens=200, num_beams=1, do_sample=False)
                for k, w in zip(J, s.p.batch_decode(g, skip_special_tokens=True)): out[k] = w.strip()
        if getattr(s, 'off', False): s.m.to('cpu'); s.t.cuda.empty_cache()
        return out
    def odds(s, wave, lang, texts):
        """How likely it is, by the recogniser's own measure (logarithms), that these are the words, for each of the texts."""
        t, k = s.t, s.p.tokenizer; no = k.convert_tokens_to_ids; end = no('<|endoftext|>'); s.m.to('cuda:0'); f = s.p([np.pad(soxr.resample(wave, SR, 16000), (4800, 8000))], sampling_rate=16000, return_tensors='pt').input_features.to('cuda:0', t.float16); ids = [[no('<|startoftranscript|>'), no(f'<|{lang}|>'), no('<|transcribe|>'), no('<|notimestamps|>')] + k.encode(' ' + x if lang == 'en' else x, add_special_tokens=False) + [end] for x in texts]; p = []
        with t.inference_mode():
            e = s.m.model.encoder(f).last_hidden_state
            for i in range(0, len(ids), 64):
                q = ids[i:i + 64]; n = max(map(len, q)); a = t.tensor([x + [end] * (n - len(x)) for x in q], device='cuda:0'); m = t.tensor([[4 <= j < len(x) for j in range(1, n)] for x in q], device='cuda:0'); h = s.m.model.decoder(input_ids=a[:, :-1], encoder_hidden_states=e.expand(len(q), -1, -1)).last_hidden_state; p += (s.m.proj_out(h).float().log_softmax(-1).gather(-1, a[:, 1:, None])[..., 0] * m).sum(1).tolist()
        if getattr(s, 'off', False): s.m.to('cpu'); s.t.cuda.empty_cache()
        return p
    def which(s, wave, lang, text, few, said):
        """Two or three words out of the blue are too little to guess at freely (a building's name is not in any dictionary). So the other question: of all the short lines there are, which one is it? By how much the right one is ahead of the next, and by how much the recogniser likes its own spelling better."""
        plain = lambda x: re.sub('[，。！？、：；…—（）《》“”·,.!?]+', ' ', x).strip(); ways = (lambda x: [x, plain(x)]) if lang == 'en' else (lambda x: [w + q for w in (plain(x), script(plain(x), True)) for q in ('', '?')]); c = len(ways('a')); p = s.odds(wave, lang, [w for x in few for w in ways(x)] + [said]); b = [max(p[i * c:i * c + c]) for i in range(len(few))]; i = few.index(text); return [round(b[i] - max(b[:i] + b[i + 1:]), 1), round(p[-1] - b[i], 1)]
def script(s, old):
    """In the older Chinese characters, which the recogniser sometimes prefers, or in those of today."""
    if os.name != 'nt' or not s: return s
    b = ctypes.create_unicode_buffer(2 * len(s) + 4); n = ctypes.windll.kernel32.LCMapStringEx('zh-CN', 0x04000000 if old else 0x02000000, s, len(s), b, len(b), None, None, 0); return b.value[:n] if n else s
def speak():
    import torch; from speak import Speaker, CAST; start = time.time(); todo = chosen(); S = Speaker(A.gb); ear = Ear(); T = judge(book()); pool = ThreadPoolExecutor(6); ref = {v: S.mark(sf.read(os.path.join(CACHE, 'cast', f'{v}.wav'), dtype='float32')[0]) for v in CAST}; mid = np.mean([x for v, x in ref.items() if not CAST[v].get('spare')], 0); unit = lambda x: (x - mid) / np.linalg.norm(x - mid); ref = {v: unit(x) for v, x in ref.items()}; out = open(BOOK, 'a', encoding='utf8'); spoken = made = 0; short = lambda r: r['n'] < 8 and r['err'] * r['n'] > .5 and 'clear' not in r; few = {z: sorted({t for P in PARTS.values() for _u, v, t in P if v[:2] == z and len(units(t, z == 'zh')) < 8}) for z in ('en', 'zh')}
    for r in [r for t in T.values() for r in t if short(r) and r['text'] in few[r['v'][:2]]]: # those from before there was this question
        f = os.path.join(TAKES, r['v'], r['k'] + '.flac')
        if os.path.exists(f): r['clear'] = ear.which(sf.read(f, dtype='float32')[0], r['v'][:2], r['text'], few[r['v'][:2]], r['said']); out.write(json.dumps({q: z for q, z in r.items() if q not in ('bad', 'score', 'miss')}, ensure_ascii=False) + '\n')
    out.flush()
    def job(batch, seed, **how):
        nonlocal spoken, made; free = torch.cuda.mem_get_info()[0] / 1e9; ear.away(free < (8.5 if getattr(ear, 'off', False) else 6))  # others need the card too: then the recogniser is on it only while it listens
        try: W = S.say([(t, v) for _, v, t in batch], seed, max(guess(v, t) for _, v, t in batch) * 1.9 + 2, **how)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if len(batch) == 1: raise
            m = len(batch) // 2; job(batch[:m], seed, **how); job(batch[m:], seed + 1, **how); return
        M = list(pool.map(lambda w: measure(w, SR), W)); Y = [w[m['a']:m['b']] for w, m in zip(W, M)]; said = ear([y if len(y) > 400 else np.zeros(2400, np.float32) for y in Y], [v[:2] for _, v, _t in batch])
        for i, ((u, v, t), w, y, m, h) in enumerate(zip(batch, W, Y, M, said)):
            zh = v[:2] == 'zh'; k = f'{u}-{seed:x}-{i}'; x = np.pad(y, (0, max(0, SR // 2 - len(y)))); e = unit(S.mark(x)); r = dict(u=u, v=v, k=k, n=len(units(t, zh)), err=round(error(t, h, zh), 3), same=round(float(e @ ref[v]), 3), other=round(max(float(e @ ref[o]) for o in ref if o != v and o[:2] == v[:2]), 3), **{q: z for q, z in m.items() if q not in 'ab'}, said=h, text=t)
            if m['sec'] > 7: c = len(y) // 2; r['halves'] = round(float(unit(S.mark(y[:c])) @ unit(S.mark(y[c:]))), 3)
            if short(r): r['clear'] = ear.which(x, v[:2], t, few[v[:2]], h)
            os.makedirs(os.path.join(TAKES, v), exist_ok=True); sf.write(os.path.join(TAKES, v, f'{k}.flac'), y, SR, subtype='PCM_16'); out.write(json.dumps(r, ensure_ascii=False) + '\n'); T.setdefault(u, []).append(r); spoken += len(y) / SR; made += 1
        out.flush()
    for turn in range(A.tries // 2):
        judge(T); need = [(*p, 2 - len(T.get(p[0], [])) if turn == 0 else 2 if all(r['bad'] or r['miss'] > .5 for r in T.get(p[0], [])) and len(T.get(p[0], [])) < A.tries else 0) for p in todo]; need = [(u, v, t, o) for u, v, t, o, n in need for _ in range(max(0, n))]; print(f'turn {turn + 1}: {len(need)} takes of {len(set(p[0] for p in need))} pieces, about {sum(guess(v, t) for _, v, t, _o in need) / 60:.0f} minutes of speech', flush=True)
        for o in sorted({p[3] for p in need}):
            Q = sorted((p[:3] for p in need if p[3] == o), key=lambda p: guess(p[1], p[2])); B, i = [], 0
            while i < len(Q): # alike in length; the longer, the fewer
                n = 1
                while i + n < len(Q) and n < 44 and (n + 1) * (240 + 12.5 * (guess(*Q[i + n][1:]) * 1.9 + 2)) < 14000: n += 1
                B.append(Q[i:i + n]); i += n
            random.seed(turn); random.shuffle(B)
            for j, b in enumerate(B):
                job(b, random.randrange(1 << 30), **({'temperature': (.75, .6)[min(turn, 2) - 1]} if turn else {})); t = time.time() - start  # (whoever was not understood speaks with less abandon)
                if j % 10 == 9 or j == len(B) - 1: print(f'  {time.strftime("%H:%M")}  {j + 1}/{len(B)} batches, {made} takes, {spoken / 60:.0f} min of speech in {t / 60:.0f} min, card {torch.cuda.max_memory_reserved() / 1e9:.1f} GB', flush=True)
                if t > A.hours * 3600: print('time is up'); return
    print('ready')

# ---- mixing ------------------------------------------------------------------------------------------------------------------------
HIGH = sig.butter(2, 55, 'high', fs=SR, output='sos')
def tidy(x, most):
    """No rumble, no pause longer than `most`, loud as all others."""
    x = sig.sosfiltfilt(HIGH, np.pad(x.astype(np.float64), 2400))[2400:-2400]; l = level(x, SR); q = l < np.percentile(l, 95) - 34; keep, at = [], 0
    for a, b in runs(q):
        if a > 4 and b < len(q) - 4 and (b - a) * .005 > most: mid, over = (a + b) * .0025 * SR, ((b - a) * .005 - most) * SR; keep.append(x[at:int(mid - over / 2)]); at = int(mid + over / 2)
    keep.append(x[at:]); y = keep[0]; n = int(.012 * SR); r = .5 - .5 * np.cos(np.linspace(0, np.pi, n))
    for z in keep[1:]: y = np.concatenate((y[:-n], y[-n:] * r[::-1] + z[:n] * r, z[n:])) if min(len(y), len(z)) > n else np.concatenate((y, z))
    if len(y) > 2 * n: y[:n] *= r; y[-n:] *= r[::-1]
    return y * 10 ** ((-18 - lufs(y, SR)) / 20)
def limit(x, top=.84):
    n = int(.004 * SR); g = np.minimum(1, top / np.maximum(1e-9, nd.maximum_filter1d(np.abs(x), 2 * n + 1))); g = nd.gaussian_filter1d(nd.minimum_filter1d(g, 2 * n + 1), n / 2) if g.min() < 1 else g; return x * np.minimum(g, 1)
FF = os.path.join(ROOT, '.cache', 'tools', 'audio', 'node_modules', 'ffmpeg-static', 'ffmpeg.exe')
def mix():
    home = SITE if A.site else CACHE; os.makedirs(SITE, exist_ok=True); T = judge(book()); made = os.path.join(home, 'made.json'); old = json.load(open(made, encoding='utf8')) if os.path.exists(made) else {}; rate = lambda v: int((A.rate or '32,40').split(',')[-1 if v.endswith('-g') else 0]); new, look, missing = {}, [], 0
    def one(l):
        n = f"{l['voice']}/{l['key']}"; P = PARTS[n]; t = [best(T[u]) if u in T else None for u, _, _t in P]
        if None in t: return n, None, None
        s = '+'.join(r['k'].split('-', 2)[2] for r in t) + f'@{rate(l["voice"])}'; f = os.path.join(SITE, *n.split('/')) + '.mp3'
        if not (n in old and old[n][0] == s and os.path.exists(f)):
            g = l['voice'].endswith('-g'); w = [tidy(sf.read(os.path.join(TAKES, r['v'], r['k'] + '.flac'))[0], .85 if g else .6) for r in t]; gap = np.zeros(int((.42 if g else .28) * SR)); x = limit(np.concatenate([z for i, y in enumerate(w) for z in ((gap, y) if i else (y,))])); os.makedirs(os.path.dirname(f), exist_ok=True)
            subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-map_metadata', '-1', '-id3v2_version', '0', '-c:a', 'libmp3lame', '-b:a', f'{rate(l["voice"])}k', '-compression_level', '0', f], input=(x * 32767).astype('<i2').tobytes(), check=True, creationflags=0x4000 if os.name == 'nt' else 0); old[n] = [s, len(x) / SR]
        bad = [f"{r['k']}: {', '.join(r['bad'])} | to say: {r['text']} | heard: {r['said']}" for r in t if r['bad']]; return n, [s, round(old[n][1], 2)], dict(line=n, id=f"{l['kind']} {l['id']}", takes=[len(T[u]) for u, _, _t in P], faults=bad) if bad else None
    with ThreadPoolExecutor(6) as ex:
        for i, (n, m, bad) in enumerate(ex.map(one, [l for l in LINES if not A.voice or l['voice'] in A.voice.split(',')])):
            if m is None: missing += 1; continue
            new[n] = m
            if bad: look.append(bad)
    json.dump({**(old if A.voice and not A.site else {}), **new}, open(made, 'w', encoding='utf8')); json.dump(look, open(os.path.join(home, 'review.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); size = 0
    for v in os.listdir(SITE) if A.site or not A.voice else (): # what no line asks for any more
        if os.path.isdir(os.path.join(SITE, v)):
            for f in os.listdir(os.path.join(SITE, v)):
                if f'{v}/{f[:-4]}' not in new: os.remove(os.path.join(SITE, v, f))
                else: size += os.path.getsize(os.path.join(SITE, v, f))
    for lang in ('en', 'zh') if not A.voice else (): # for every voice: how many, the lower half of the names (ascending), the lengths in hundredths of a second
        b = b''
        for s in SEATS: q = sorted((int(n.split('/')[1], 36) & 0xffffffff, round(m[1] * 100)) for n, m in new.items() if n.startswith(f'{lang}-{s}/')); b += struct.pack('<I', len(q)) + struct.pack(f'<{len(q)}I', *(k for k, _ in q)) + struct.pack(f'<{len(q) + len(q) % 2}H', *(c for _, c in q), *([0] if len(q) % 2 else []))
        open(os.path.join(SITE, f'index.{lang}.bin'), 'wb').write(b)
    print(f'{len(new)} of {len(LINES)} lines, {sum(m[1] for m in new.values()) / 60:.0f} minutes, {size / 1e6:.1f} MB; {missing} not spoken yet; {len(look)} to look at (.cache/voice/review.json)')
def key(s):
    """The name of a recording, worked out once more: src/audio/voices.ts does the same."""
    a, b, M = 0xdeadbeef, 0x41c6ce57, 0xffffffff; w = s.strip().encode('utf-16-le')
    for i in range(0, len(w), 2): c = w[i] | w[i + 1] << 8; a = (a ^ c) * 2654435761 & M; b = (b ^ c) * 1597334677 & M
    a, b = ((a ^ a >> 16) * 2246822507 & M) ^ ((b ^ b >> 13) * 3266489909 & M), b; b = ((b ^ b >> 16) * 2246822507 & M) ^ ((a ^ a >> 13) * 3266489909 & M); n = 4294967296 * (2097151 & b) + a; t = ''
    while n: n, r = divmod(n, 36); t = '0123456789abcdefghijklmnopqrstuvwxyz'[r] + t
    return t or '0'
def proof(n):
    """From the other end: the files as the visitor gets them, against the list of lines. Nothing of what was measured before is used."""
    import torch; from speak import Speaker, CAST; made = json.load(open(os.path.join(SITE if A.site else CACHE, 'made.json'), encoding='utf8')); by = {}; [by.setdefault(l['voice'], []).append(l) for l in LINES if f"{l['voice']}/{l['key']}" in made and (not A.voice or l['voice'] in A.voice.split(','))]; rnd = random.Random(time.time()); L = [l for v in sorted(by) for l in rnd.sample(by[v], min(n, len(by[v])))]
    def wave(l): return np.frombuffer(subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-i', os.path.join(SITE, l['voice'], l['key'] + '.mp3'), '-f', 'f32le', '-ac', '1', '-ar', str(SR), 'pipe:1'], capture_output=True, check=True, creationflags=0x4000 if os.name == 'nt' else 0).stdout, np.float32)
    with ThreadPoolExecutor(6) as ex: W = list(ex.map(wave, L))
    S = Speaker(A.gb, [next(iter(CAST))]); ear = Ear(); said = ear(W, [l['lang'] for l in L], 8); ref = {v: S.mark(sf.read(os.path.join(CACHE, 'cast', f'{v}.wav'), dtype='float32')[0]) for v in CAST}; mid = np.mean([x for v, x in ref.items() if not CAST[v].get('spare')], 0); unit = lambda x: (x - mid) / np.linalg.norm(x - mid); ref = {v: unit(x) for v, x in ref.items()}; out = []
    for l, w, h in zip(L, W, said):
        e = unit(S.mark(np.pad(w, (0, max(0, SR // 2 - len(w)))))); near = sorted(((round(float(e @ x), 2), v) for v, x in ref.items() if v[:2] == l['lang']), reverse=True); m = measure(w, SR); q = level(w, SR); loud = np.nonzero(q > np.percentile(q, 95) - 30)[0]
        out.append(dict(voice=l['voice'], key=l['key'], id=f"{l['kind']} {l['id']}", name=key(l['text']) == l['key'], err=round(error(l['say'], h, l['lang'] == 'zh'), 3), n=len(units(l['say'], l['lang'] == 'zh')), heard_as=near[0][1], like=near[0][0], next=near[1], sec=round(len(w) / SR, 2), listed=made[f"{l['voice']}/{l['key']}"][1], lufs=round(float(lufs(w, SR)), 1), peak=round(20 * np.log10(np.abs(w).max() + 1e-9), 1), before=round(loud[0] * .005, 2), after=round((len(q) - 1 - loud[-1]) * .005, 2), f0=m['f0'], text=l['text'], heard=h))
    json.dump(out, open(os.path.join(SITE if A.site else CACHE, 'proof.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); print('voice    n  name  words err (all, worst)  right voice  like  LUFS            peak   before after   pitch')
    for v in sorted(by): R = [r for r in out if r['voice'] == v]; m = lambda k: statistics.median(r[k] for r in R); print(f"{v:6s} {len(R):3d}  {sum(r['name'] for r in R):3d}   {100 * sum(r['err'] * r['n'] for r in R) / sum(r['n'] for r in R):4.1f} %  {100 * max(r['err'] for r in R):4.0f} %       {sum(r['heard_as'] == PLAYS[v] for r in R):3d}        {m('like'):.2f}  {min(r['lufs'] for r in R):5.1f} … {max(r['lufs'] for r in R):5.1f}  {max(r['peak'] for r in R):5.1f}   {max(r['before'] for r in R):.2f}  {max(r['after'] for r in R):.2f}   {m('f0'):4.0f}")
    for r in out:
        if not r['name'] or r['err'] > .05 or r['heard_as'] != PLAYS[r['voice']] or abs(r['sec'] - r['listed']) > .06: print(f"  {r['voice']}/{r['key']}  {r['id']}  err {r['err']}  {r['heard_as']} {r['like']}, then {r['next'][1]} {r['next'][0]}  {r['sec']} s, listed {r['listed']}\n     {r['text']!r}\n     {r['heard']!r}")
# Characters that are read in two ways. What the recogniser writes is the same for both, so it is asked again, with a character in its place that can only be read in one way.
TWO = {c: r.split('/') for c, r in (x.split(':') for x in '行:xing2/hang2 长:chang2/zhang3 重:zhong4/chong2 朝:chao2/zhao1 传:chuan2/zhuan4 藏:cang2/zang4 调:diao4/tiao2 乐:le4/yue4 还:hai2/huan2 似:si4/shi4 模:mo2/mu2 泊:po1/bo2 便:bian4/pian2 扎:zha1/za1 宿:su4/xiu3 塞:sai1/se4 曾:ceng2/zeng1 参:can1/shen1 差:cha4/chai1 觉:jue2/jiao4 降:jiang4/xiang2 露:lu4/lou4 都:dou1/du1 奇:qi2/ji1 阿:a1/e1 勒:le4/lei1 校:xiao4/jiao4 系:xi4/ji4 角:jiao3/jue2 卡:ka3/qia3 什:shi2/shen2 尾:wei3/yi3 熟:shu2/shou2 夹:jia1/ga1 落:luo4/la4 盛:sheng4/cheng2 单:dan1/shan4 解:jie3/xie4 查:cha2/zha1 柏:bai3/bo2 伯:bo2/bai3 堡:bao3/pu4 巷:xiang4/hang4 血:xue4/xie3 琢:zhuo2/zuo2 朴:pu3/piao2 秘:mi4/bi4 栅:zha4/shan1 莎:sha1/suo1 爪:zhao3/zhua3 择:ze2/zhai2 缪:miao4/mou2 陆:lu4/liu4 给:gei3/ji3 地:de5/di4 没:mei2/mo4 咖:ka1/ga1 仔:zi3/zai3 石:shi2/dan4 膊:bo2/pu4 幢:zhuang4/chuang2 率:lv4/shuai4 薄:bao2/bo2 壳:ke2/qiao4 铂:bo2/bai2 粘:zhan1/nian2 虹:hong2/gang4 吓:xia4/he4 载:zai4/zhai1 弹:dan4/tan2'.split())}
def readings():
    import torch; from pypinyin import Style, pinyin; ear = Ear(); T = judge(book()); say = lambda s, h=False: pinyin(s, style=Style.TONE3, heteronym=h, neutral_tone_with_five=True); like = {}; bare = lambda r: r.rstrip('12345')
    for a in range(0xB0, 0xD8):
        for b in range(0xA1, 0xFF):
            try: c = bytes((a, b)).decode('gb2312')
            except UnicodeDecodeError: continue
            r = say(c, True)[0]
            if len({bare(x) for x in r}) == 1 and c not in TWO: like.setdefault(r[0], []).append(c); like.setdefault(bare(r[0]), []).append(c)
    for r, c in dict(le='了', yue='月越悦阅', a='啊', e='俄鹅饿', lei='雷类泪', qia='恰洽', ka='咔喀', ga='嘎').items(): like.setdefault(r, list(c))  # no character has only this reading; with these nobody thinks of another
    stand = lambda r: (like.get(r) or like.get(bare(r)) or [])[:4]; seen = set(); n = 0; print({c: r for c, r in TWO.items() if not stand(r[0]) or not stand(r[1])}, 'cannot be asked for')
    for l in LINES:
        for u, v, t in PARTS[f"{l['voice']}/{l['key']}"] if l['lang'] == 'zh' and (not A.voice or l['voice'] in A.voice.split(',')) else ():
            if u in seen or u not in T: continue
            seen.add(u); r = best(T[u]); s = script(r['said'], False); ask = []; at = 0
            for run in re.finditer('[\u4e00-\u9fff]+', s): # as it is read there
                for i, (c, q) in enumerate(zip(run[0], say(run[0])), run.start()):
                    if c in TWO and c in t: k = [bare(x) for x in TWO[c]]; w = k.index(bare(q[0])) if bare(q[0]) in k else 0; a, b = stand(TWO[c][w]), stand(TWO[c][1 - w]); ask += [(i, c, TWO[c][w], TWO[c][1 - w], a, b)] if a and b else []
            if not ask: continue
            p = ear.odds(sf.read(os.path.join(TAKES, r['v'], r['k'] + '.flac'), dtype='float32')[0], 'zh', [s[:i] + x + s[i + 1:] for i, _c, _a, _b, a, b in ask for x in a + b])
            for i, c, ra, rb, a, b in ask:
                one, two = max(p[at:at + len(a)]), max(p[at + len(a):at + len(a) + len(b)]); at += len(a) + len(b); n += 1
                if one - two < 1: print(f"{l['voice']}/{l['key']}  {one - two:6.1f}  {c}: {rb} rather than {ra}   …{s[max(0, i - 6):i]}[{c}]{s[i + 1:i + 7]}…", flush=True)
    print(n, 'places asked for')
def table():
    T = judge(book()); print('voice   pieces takes  good  err%  words/s  pitch  span  like  other  LUFS… '); by = {}; [by.setdefault(r['v'], []).append(r) for t in T.values() for r in t]
    for v in sorted(by): R = by[v]; B = [best(T[u]) for u in {r['u'] for r in R}]; m = lambda k, R=B: statistics.median(r[k] for r in R); print(f"{v}  {len(B):5d} {len(R):5d}  {100 * sum(not r['bad'] for r in B) / len(B):4.0f}%  {100 * sum(r['err'] * r['n'] for r in B) / sum(r['n'] for r in B):4.1f}  {m('n') / max(.1, m('sec') - m('still')):5.2f}  {m('f0'):6.0f}  {m('span'):4.1f}  {m('same'):.2f}  {m('other'):.2f}   first takes good {100 * sum(not r['bad'] for r in R) / len(R):.0f}%   faults {dict(sorted(__import__('collections').Counter(b for r in R for b in r['bad']).items(), key=lambda q: -q[1]))}")
if A.again:
    T = book(); L = {l['key']: 1 for l in LINES}; keys = set(A.again.split(',')); us = {p[0] for n, P in PARTS.items() if n.split('/')[1] in keys for p in P}; out = open(BOOK, 'a', encoding='utf8'); [out.write(json.dumps(dict(u=u, gone=1)) + '\n') for u in us]; out.close(); LINES = [l for l in LINES if l['key'] in keys]; print(f'{len(us)} pieces of {len(LINES)} lines anew'); speak()
elif A.mix: