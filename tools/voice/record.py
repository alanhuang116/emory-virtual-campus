# Records what lines.mjs has listed: two takes of every line, each written down again by a recogniser, measured and compared; the better one is kept, and what fails is spoken again, up to six times.
# The takes lie in the kit, outside of the project. Should they be gone one day, nothing is lost: what has been mixed stays, and only lines that are new or read differently since are spoken.
#   PY=<kit>/venv/Scripts/python.exe        (the kit: see speak.py)
#   nice -n 15 $PY tools/voice/record.py                     everything that is still missing; may be stopped and started again at any moment
#   … record.py --first 200                  a cross-section of all voices first       --only place,walk    only these kinds       --voice en-g,zh-g       --hours 1.5
#   … record.py --again KEY[,KEY]            forget the takes of these lines (the names of their files) and speak them anew; with --voice only those of this voice
#   … record.py --mix                        no card needed: the chosen takes -> .cache/voice/site/<voice>/<key>.mp3, index.<lang>.bin and .cache/voice/review.json (what a person should look at)
#   … record.py --rate 32,40               kbit/s of the people and of the guide (this is what it does without being told)
#   … record.py --table                      how the takes measure, voice by voice
#   … record.py --proof 10                   of every voice ten finished files, taken at random: is the name that of the words, are the words those of the line, is the voice the right one? A table, and .cache/voice/proof.json
#   … record.py --readings                   characters with two readings (行, 长, 供 …) and words like read, live, close: in which of them are they heard? Asks about new takes only, and prints where it is not clearly the usual one
#   … record.py --voice zh-g --by zh-g=zh-g                                the pages of the guide, spoken by the other voice (cast.json: `by` says who has the part, `spare` who could have it)
#   … record.py --mix --voice zh-g --by zh-g=zh-g --site .cache/voice/spare       and put aside. To change the part for good: another name in `by` of the entry zh-g of cast.json, then record.py --mix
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

# ---- what lies there ready ----
HOME = SITE if A.site else CACHE; MADE = os.path.join(HOME, 'made.json')
def ready():
    """(what has been mixed, which lines of it are as they should be now.) The takes lie outside of the project and may be gone one day; whatever has been mixed from them, in the words of today and by whoever speaks the part today, stays, and nobody has to say it again."""
    made = json.load(open(MADE, encoding='utf8')) if os.path.exists(MADE) else {}; files = {f'{v}/{f[:-4]}' for v in {l['voice'] for l in LINES} if os.path.isdir(os.path.join(SITE, v)) for f in os.listdir(os.path.join(SITE, v))}; of = lambda s: [x.split('-')[0] for x in s.split('@')[0].split('+')]
    return made, {n for n in PARTS if n in made and n in files and player(made[n], n) == PARTS[n][0][1] and of(made[n][0]) == [u.split('-', 2)[2] for u, _v, _t in PARTS[n]]}
player = lambda m, n: m[2] if len(m) > 2 else n.split('/')[0]  # who spoke it: usually whoever the part is named after

# ---- the book of takes ----
USUAL = os.path.join(CACHE, 'cast', 'usual.json')  # pace, pitch and likeness of every voice, for the day when there are no old takes to learn them from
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
sure = lambda r: 'clear' in r and r['clear'][0] >= 3 and r['clear'][1] <= 4  # see Ear.which
def judge(T):
    """What counts as good depends on how this voice usually is: its pace, its pitch. Gives every take a list of faults (`bad`) and a number, the smaller the better."""
    by = {}; [by.setdefault(r['v'], []).append(r) for t in T.values() for r in t]; known = json.load(open(USUAL)) if os.path.exists(USUAL) else {}
    for v, R in by.items():
        ok = [r for r in R if r['err'] <= .05 and r['n'] >= 6] or R; much = (lambda r: r['n']) if v[:2] == 'zh' else (lambda r: (r['n'] + len(re.sub('[^A-Za-z]', '', r['text'])) / 4.4) / 2); pace = lambda r: much(r) / max(.25, r['sec'] - r['still']); mid = statistics.median(map(pace, ok)); f0 = statistics.median([r['f0'] for r in ok if r['f0']] or [1]); like = statistics.median(r['same'] for r in ok)
        if len(ok) < 40 and v in known: mid, f0, like = known[v]
        judge.usual[v] = [round(mid, 3), round(f0, 1), round(like, 3)]
        for r in R:
            few = r['n'] < 6; p = np.log2(pace(r) / mid); q = abs(12 * np.log2(max(r['f0'], 1) / f0)) if r['f0'] else 0; bad = []
            r['miss'] = .4 if sure(r) else r['err'] * r['n']
            if r['err'] > .05 and not sure(r): bad.append('words')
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
judge.usual = {}; best = lambda t: min(t, key=lambda r: r['score'])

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
            for i in range(0, len(ids), 32):
                q = ids[i:i + 32]; n = max(map(len, q)); a = t.tensor([x + [end] * (n - len(x)) for x in q], device='cuda:0'); m = t.tensor([[4 <= j < len(x) for j in range(1, n)] for x in q], device='cuda:0'); h = s.m.model.decoder(input_ids=a[:, :-1], encoder_hidden_states=e.expand(len(q), -1, -1)).last_hidden_state; p += (s.m.proj_out(h).float().log_softmax(-1).gather(-1, a[:, 1:, None])[..., 0] * m).sum(1).tolist()
        if getattr(s, 'off', False): s.m.to('cpu'); s.t.cuda.empty_cache()
        return p
    def which(s, wave, lang, text, few, said):
        """Two or three words out of the blue are too little to guess at freely (a building's name is not in any dictionary). So the other question: of all the short lines there are, which one is it? By how much the right one is ahead of the next, and by how much the recogniser likes its own spelling better."""
        plain = lambda x: re.sub('[，。！？、：；…—（）《》“”·,.!?]+', ' ', x).strip(); ways = (lambda x: [x, plain(x)]) if lang == 'en' else (lambda x: [w + q for w in (plain(x), script(plain(x), True)) for q in ('', '?')]); c = len(ways('a')); p = s.odds(wave, lang, [w for x in few for w in ways(x)] + [said]); b = [max(p[i * c:i * c + c]) for i in range(len(few))]; i = few.index(text); return [round(b[i] - max(b[:i] + b[i + 1:]), 1), round(p[-1] - b[i], 1)]
def brief(): return {z: sorted({t for P in PARTS.values() for _u, v, t in P if v[:2] == z and len(units(t, z == 'zh')) < 8}) for z in ('en', 'zh')}
def script(s, old):
    """In the older Chinese characters, which the recogniser sometimes prefers, or in those of today."""
    if os.name != 'nt' or not s: return s
    b = ctypes.create_unicode_buffer(2 * len(s) + 4); n = ctypes.windll.kernel32.LCMapStringEx('zh-CN', 0x04000000 if old else 0x02000000, s, len(s), b, len(b), None, None, 0); return b.value[:n] if n else s
# A greeting or a name on its own is nothing for a voice to hold on to: it squeals or drones, and half a second does not tell who is speaking. So whatever has no more than three words is also said in front of a sentence, and cut off there.
TAIL = {'en': ('Nice to meet you.', 'I know where that is.'), 'zh': ('很高兴认识你。', '我知道在哪儿。')}; tiny = lambda v, t: len(units(t, v[:2] == 'zh')) <= 3
def front(x, n):
    """The first `n` words of a take, up to the longest pause that can be the one behind them."""
    l = level(x, SR); r = runs(l > np.percentile(l, 95) - 30); g = [(b - a, a) for (_, a), (b, _) in zip(r, r[1:]) if b - a >= 16 and .1 < (a - r[0][0]) * .005 < .5 + .35 * n]
    if not g: return x
    d, a = max(g); return x[:int((a + min(.8 * d, 30)) * .005 * SR)]
def speak():
    import torch; from speak import Speaker, CAST; start = time.time(); todo = chosen(); T = judge(book()); _, there = ready(); want = {p[0] for n, P in PARTS.items() if n not in there for p in P}; todo = [p for p in todo if A.again or p[0] in T or p[0] in want]; S = Speaker(A.gb); ear = Ear(); pool = ThreadPoolExecutor(6); ref = {v: S.mark(sf.read(os.path.join(CACHE, 'cast', f'{v}.wav'), dtype='float32')[0]) for v in CAST}; mid = np.mean([x for v, x in ref.items() if not CAST[v].get('spare')], 0); unit = lambda x: (x - mid) / np.linalg.norm(x - mid); ref = {v: unit(x) for v, x in ref.items()}; out = open(BOOK, 'a', encoding='utf8'); spoken = made = 0; short = lambda r: r['n'] < 8 and r['err'] * r['n'] > .5 and 'clear' not in r; few = brief()
    for r in [r for t in T.values() for r in t if short(r) and r['text'] in few[r['v'][:2]]]: # those from before there was this question
        f = os.path.join(TAKES, r['v'], r['k'] + '.flac')
        if os.path.exists(f): r['clear'] = ear.which(sf.read(f, dtype='float32')[0], r['v'][:2], r['text'], few[r['v'][:2]], r['said']); out.write(json.dumps({q: z for q, z in r.items() if q not in ('bad', 'score', 'miss')}, ensure_ascii=False) + '\n')
    out.flush()
    def job(batch, seed, carry=False, **how):
        nonlocal spoken, made; free = torch.cuda.mem_get_info()[0] / 1e9; ear.away(free < (8.5 if getattr(ear, 'off', False) else 6))  # others need the card too: then the recogniser is on it only while it listens
        try: W = S.say([(f"{t}{'……' if v[:2] == 'zh' else ' … '}{TAIL[v[:2]][t[-1] in '?？']}" if carry else t, v) for _, v, t in batch], seed, max(guess(v, t) for _, v, t in batch) * 1.9 + (5 if carry else 2), **how)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if len(batch) == 1: raise
            m = len(batch) // 2; job(batch[:m], seed, carry, **how); job(batch[m:], seed + 1, carry, **how); return
        full = W; W = [front(w, len(units(t, v[:2] == 'zh'))) for w, (_, v, t) in zip(W, batch)] if carry else W; M = list(pool.map(lambda w: measure(w, SR), W)); Y = [w[m['a']:m['b']] for w, m in zip(W, M)]; said = ear([y if len(y) > 400 else np.zeros(2400, np.float32) for y in Y], [v[:2] for _, v, _t in batch])
        for i, ((u, v, t), w, y, m, h) in enumerate(zip(batch, W, Y, M, said)):
            zh = v[:2] == 'zh'; k = f'{u}-{seed:x}-{i}'; x = np.pad(y, (0, max(0, SR // 2 - len(y)))); e = unit(S.mark(full[i] if carry else x)); r = dict(u=u, v=v, k=k, **({'carry': 1} if carry else {}), n=len(units(t, zh)), err=round(error(t, h, zh), 3), same=round(float(e @ ref[v]), 3), other=round(max(float(e @ ref[o]) for o in ref if o != v and o[:2] == v[:2]), 3), **{q: z for q, z in m.items() if q not in 'ab'}, said=h, text=t)
            if m['sec'] > 7: c = len(y) // 2; r['halves'] = round(float(unit(S.mark(y[:c])) @ unit(S.mark(y[c:]))), 3)
            if short(r): r['clear'] = ear.which(x, v[:2], t, few[v[:2]], h)
            os.makedirs(os.path.join(TAKES, v), exist_ok=True); sf.write(os.path.join(TAKES, v, f'{k}.flac'), y, SR, subtype='PCM_16'); out.write(json.dumps(r, ensure_ascii=False) + '\n'); T.setdefault(u, []).append(r); spoken += len(y) / SR; made += 1
        out.flush()
    for turn in range(A.tries // 2):
        judge(T); need = []
        for u, v, t, o in todo:
            t0 = T.get(u, []); c = tiny(v, t); done = sum('carry' in r for r in t0)
            if turn == 0: need += [(u, v, t, o, False)] * (2 - len(t0) + done) + [(u, v, t, o, True)] * (2 * c - done)
            elif all(r['bad'] or r['miss'] > .5 for r in t0) and (done if c else len(t0)) < A.tries: need += [(u, v, t, o, c)] * 2
        print(f'turn {turn + 1}: {len(need)} takes of {len(set(p[0] for p in need))} pieces, about {sum(guess(v, t) for _, v, t, *_ in need) / 60:.0f} minutes of speech', flush=True)
        for o, c in sorted({p[3:] for p in need}):
            Q = sorted((p[:3] for p in need if p[3:] == (o, c)), key=lambda p: guess(p[1], p[2])); B, i = [], 0
            while i < len(Q): # alike in length; the longer, the fewer
                n = 1
                while i + n < len(Q) and n < 44 and (n + 1) * (240 + 12.5 * (guess(*Q[i + n][1:]) * 1.9 + (5 if c else 2))) < 14000: n += 1
                B.append(Q[i:i + n]); i += n
            random.seed(turn); random.shuffle(B)
            for j, b in enumerate(B):
                job(b, random.randrange(1 << 30), c, **({'temperature': (.75, .6)[min(turn, 2) - 1]} if turn else {})); t = time.time() - start  # (whoever was not understood speaks with less abandon)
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
    os.makedirs(SITE, exist_ok=True); T = judge(book()); old, there = ready(); rate = lambda v: int((A.rate or '32,40').split(',')[-1 if v.endswith('-g') else 0]); new, look, missing = {}, [], 0
    def one(l):
        n = f"{l['voice']}/{l['key']}"; P = PARTS[n]; t = [best(T[u]) if u in T else None for u, _, _t in P]
        if None in t: return n, (old[n] if n in there else None), None
        s = '+'.join(r['k'].split('-', 2)[2] for r in t) + f'@{rate(l["voice"])}'; f = os.path.join(SITE, *n.split('/')) + '.mp3'
        if not (n in old and old[n][0] == s and player(old[n], n) == PLAYS[l['voice']] and os.path.exists(f)):
            g = l['voice'].endswith('-g'); w = [tidy(sf.read(os.path.join(TAKES, r['v'], r['k'] + '.flac'))[0], .85 if g else .6) for r in t]; gap = np.zeros(int((.42 if g else .28) * SR)); x = limit(np.concatenate([z for i, y in enumerate(w) for z in ((gap, y) if i else (y,))])); os.makedirs(os.path.dirname(f), exist_ok=True)
            subprocess.run([FF, '-hide_banner', '-loglevel', 'error', '-y', '-f', 's16le', '-ar', str(SR), '-ac', '1', '-i', 'pipe:0', '-map_metadata', '-1', '-id3v2_version', '0', '-c:a', 'libmp3lame', '-b:a', f'{rate(l["voice"])}k', '-compression_level', '0', f], input=(x * 32767).astype('<i2').tobytes(), check=True, creationflags=0x4000 if os.name == 'nt' else 0); old[n] = [s, len(x) / SR]
        bad = [f"{r['k']}: {', '.join(r['bad'])} | to say: {r['text']} | heard: {r['said']}" for r in t if r['bad']]; return n, [s, round(old[n][1], 2)] + [PLAYS[l['voice']]] * (PLAYS[l['voice']] != l['voice']), dict(line=n, id=f"{l['kind']} {l['id']}", takes=[len(T[u]) for u, _, _t in P], faults=bad) if bad else None
    with ThreadPoolExecutor(6) as ex:
        for i, (n, m, bad) in enumerate(ex.map(one, [l for l in LINES if not A.voice or l['voice'] in A.voice.split(',')])):
            if m is None: missing += 1; continue
            new[n] = m
            if bad: look.append(bad)
    json.dump({**(old if A.voice and not A.site else {}), **new}, open(MADE, 'w', encoding='utf8')); json.dump(look, open(os.path.join(HOME, 'review.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1); known = json.load(open(USUAL)) if os.path.exists(USUAL) else {}; json.dump({**known, **judge.usual}, open(USUAL, 'w')); size = 0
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
    def cut(w): # the recogniser hears no more than thirty seconds at a time
        if len(w) < 28 * SR: return [w]
        q = nd.uniform_filter1d(level(w, SR), 60); n = len(w) / SR; a, b = (int(x / .005) for x in (max(.3 * n, n - 28), min(.7 * n, 28))); i = int((a + np.argmin(q[a:b])) * .005 * SR); return [w[:i], w[i:]]
    with ThreadPoolExecutor(6) as ex: W = list(ex.map(wave, L))
    S = Speaker(A.gb, [next(iter(CAST))]); ear = Ear(); Q = [(i, x) for i, w in enumerate(W) for x in cut(w)]; said = [''] * len(L)
    for (i, _), h in zip(Q, ear([x for _, x in Q], [L[i]['lang'] for i, _ in Q], 8)): said[i] = f'{said[i]} {h}'.strip()
    ref = {v: S.mark(sf.read(os.path.join(CACHE, 'cast', f'{v}.wav'), dtype='float32')[0]) for v in CAST}; mid = np.mean([x for v, x in ref.items() if not CAST[v].get('spare')], 0); unit = lambda x: (x - mid) / np.linalg.norm(x - mid); ref = {v: unit(x) for v, x in ref.items()}; out = []; few = brief()
    for l, w, h in zip(L, W, said):
        e = unit(S.mark(np.pad(w, (0, max(0, SR // 2 - len(w)))))); near = sorted(((round(float(e @ x), 2), v) for v, x in ref.items() if v[:2] == l['lang']), reverse=True); m = measure(w, SR); q = level(w, SR); loud = np.nonzero(q > np.percentile(q, 95) - 30)[0]
        out.append(dict(voice=l['voice'], key=l['key'], id=f"{l['kind']} {l['id']}", name=key(l['text']) == l['key'], err=round(error(l['say'], h, l['lang'] == 'zh'), 3), n=len(units(l['say'], l['lang'] == 'zh')), heard_as=near[0][1], like=near[0][0], next=near[1], sec=round(len(w) / SR, 2), listed=made[f"{l['voice']}/{l['key']}"][1], lufs=round(float(lufs(w, SR)), 1), peak=round(20 * np.log10(np.abs(w).max() + 1e-9), 1), before=round(loud[0] * .005, 2), after=round((len(q) - 1 - loud[-1]) * .005, 2), f0=m['f0'], text=l['text'], heard=h))
        if out[-1]['n'] < 8 and out[-1]['err'] * out[-1]['n'] > .5: out[-1]['clear'] = ear.which(w, l['lang'], l['say'], few[l['lang']], h)
    json.dump(out, open(os.path.join(SITE if A.site else CACHE, 'proof.json'), 'w', encoding='utf8'), ensure_ascii=False, indent=1, default=float); print('voice    n  name  words err (all, worst)  right voice  like  LUFS            peak   before after   pitch')
    for v in sorted(by): R = [r for r in out if r['voice'] == v]; m = lambda k: statistics.median(r[k] for r in R); print(f"{v:6s} {len(R):3d}  {sum(r['name'] for r in R):3d}   {100 * sum(r['err'] * r['n'] for r in R) / sum(r['n'] for r in R):4.1f} %  {100 * max(r['err'] for r in R):4.0f} %       {sum(r['heard_as'] == PLAYS[v] for r in R):3d}        {m('like'):.2f}  {min(r['lufs'] for r in R):5.1f} … {max(r['lufs'] for r in R):5.1f}  {max(r['peak'] for r in R):5.1f}   {max(r['before'] for r in R):.2f}  {max(r['after'] for r in R):.2f}   {m('f0'):4.0f}")
    for r in out:
        if not r['name'] or r['err'] > .05 and not sure(r) or r['heard_as'] != PLAYS[r['voice']] or abs(r['sec'] - r['listed']) > .06: print(f"  {r['voice']}/{r['key']}  {r['id']}  err {r['err']} {r.get('clear', '')}  {r['heard_as']} {r['like']}, then {r['next'][1]} {r['next'][0]}  {r['sec']} s, listed {r['listed']}\n     {r['text']!r}\n     {r['heard']!r}")
# Characters that are read in two ways: first those with two syllables, then those with one in two tones. And the English words of that kind, spelt as they sound (the usual one first).
TWIN = {'read': ('reed', 'red'), 'live': ('liv', 'lyve'), 'close': ('cloce', 'cloze'), 'lead': ('leed', 'led'), 'does': ('duz', 'doze')}
TWO = {c: r.split('/') for c, r in (x.split(':') for x in ('行:xing2/hang2 长:chang2/zhang3 重:zhong4/chong2 朝:chao2/zhao1 传:chuan2/zhuan4 藏:cang2/zang4 调:diao4/tiao2 乐:le4/yue4 还:hai2/huan2 似:si4/shi4 模:mo2/mu2 泊:po1/bo2 便:bian4/pian2 扎:zha1/za1 宿:su4/xiu3 塞:sai1/se4 曾:ceng2/zeng1 参:can1/shen1 差:cha4/chai1 觉:jue2/jiao4 降:jiang4/xiang2 露:lu4/lou4 都:dou1/du1 奇:qi2/ji1 阿:a1/e1 勒:le4/lei1 校:xiao4/jiao4 系:xi4/ji4 角:jiao3/jue2 卡:ka3/qia3 什:shi2/shen2 尾:wei3/yi3 熟:shu2/shou2 夹:jia1/ga1 落:luo4/la4 盛:sheng4/cheng2 单:dan1/shan4 解:jie3/xie4 查:cha2/zha1 柏:bai3/bo2 伯:bo2/bai3 堡:bao3/pu4 巷:xiang4/hang4 血:xue4/xie3 琢:zhuo2/zuo2 朴:pu3/piao2 秘:mi4/bi4 栅:zha4/shan1 莎:sha1/suo1 爪:zhao3/zhua3 择:ze2/zhai2 缪:miao4/mou2 陆:lu4/liu4 给:gei3/ji3 地:de5/di4 没:mei2/mo4 咖:ka1/ga1 仔:zi3/zai3 石:shi2/dan4 膊:bo2/pu4 幢:zhuang4/chuang2 率:lv4/shuai4 薄:bao2/bo2 壳:ke2/qiao4 铂:bo2/bai2 粘:zhan1/nian2 虹:hong2/gang4 吓:xia4/he4 弹:dan4/tan2 '
    '背:bei1/bei4 种:zhong3/zhong4 为:wei2/wei4 中:zhong1/zhong4 当:dang1/dang4 倒:dao3/dao4 分:fen1/fen4 间:jian1/jian4 教:jiao1/jiao4 难:nan2/nan4 干:gan1/gan4 应:ying1/ying4 空:kong1/kong4 兴:xing1/xing4 数:shu3/shu4 占:zhan1/zhan4 挑:tiao1/tiao3 铺:pu1/pu4 冲:chong1/chong4 处:chu3/chu4 假:jia3/jia4 转:zhuan3/zhuan4 磨:mo2/mo4 更:geng1/geng4 将:jiang1/jiang4 卷:juan3/juan4 散:san3/san4 扇:shan1/shan4 舍:she3/she4 挨:ai1/ai2 少:shao3/shao4 几:ji1/ji3 供:gong1/gong4 相:xiang1/xiang4 量:liang2/liang4 切:qie1/qie4 冠:guan1/guan4 观:guan1/guan4 荷:he2/he4 看:kan1/kan4 号:hao2/hao4 结:jie1/jie2 论:lun2/lun4 创:chuang1/chuang4 缝:feng2/feng4 圈:quan1/juan4 只:zhi1/zhi3 闷:men1/men4 晕:yun1/yun4 禁:jin1/jin4 劲:jin4/jing4 钉:ding1/ding4 泡:pao1/pao4 尽:jin3/jin4 强:qiang2/qiang3 曲:qu1/qu3 撒:sa1/sa3 吐:tu3/tu4 压:ya1/ya4 要:yao1/yao4 正:zheng1/zheng4 济:ji3/ji4 着:zhe5/zhao2 担:dan1/dan4 载:zai3/zai4 答:da1/da2 涨:zhang3/zhang4 饮:yin3/yin4 奔:ben1/ben4 炸:zha2/zha4 累:lei3/lei4 令:ling2/ling4 横:heng2/heng4 燕:yan1/yan4 鲜:xian1/xian3 称:cheng1/chen4 凉:liang2/liang4').split())}
def readings():
    """What the recogniser writes is the same for both readings, so it is asked again, with characters in its place (or a spelling) that can only be read in one way. Where that leaves a doubt the same voice says the sentence twice more, once with each of these, and the recording is held against the two. A take is asked about only once (KIT/readings.jsonl). The dictionary is not always right either: what is printed here is for a person to judge, and a wrong reading is put right in say.json, by a character or a spelling that can only be read in the right way."""
    import torch; from pypinyin import Style, pinyin; from speak import Speaker; torch.cuda.set_per_process_memory_fraction(min(.95, (A.gb + 4) * 1024 ** 3 / torch.cuda.get_device_properties(0).total_memory)); ear = Ear(); T = judge(book()); say = lambda s, h=False: pinyin(s, style=Style.TONE3, heteronym=h, neutral_tone_with_five=True); bare = lambda r: r.rstrip('12345'); one, near = {}, {}
    for a in range(0xB0, 0xD8):
        for b in range(0xA1, 0xFF):
            try: c = bytes((a, b)).decode('gb2312')
            except UnicodeDecodeError: continue
            r = say(c, True)[0]
            if c not in TWO and len(set(r)) == 1: one.setdefault(r[0], []).append(c)
            if c not in TWO and len({bare(x) for x in r}) == 1: near.setdefault(bare(r[0]), []).append(c)
    for r, c in dict(le='了', yue='月越悦阅', a='啊', e='俄鹅饿', lei='雷类泪', qia='恰洽', ka='咔喀', ga='嘎').items(): near.setdefault(r, list(c))  # no character has only this reading; with these nobody thinks of another
    for r, c in dict(zhe5='这遮', zhao2='找照招').items(): one.setdefault(r, list(c))
    stand = lambda r, o: (one.get(r) or ([] if bare(r) == bare(o) else near.get(bare(r))) or [])[:4]; book2 = os.path.join(KIT, 'readings.jsonl'); had, open_ = set(), {}
    for q in (json.loads(x) for x in (open(book2, encoding='utf8') if os.path.exists(book2) else ())):
        had.add(q['k'])
        if 'c' in q: (open_.pop if 'A' in q and 'B' in q or q['m'] >= 3 and q['v'][:2] == 'zh' else open_.setdefault)((q['k'], q['i'], q['c']), q)
    out = open(book2, 'a', encoding='utf8'); note = lambda q: out.write(json.dumps(q, ensure_ascii=False) + '\n'); live = set(); n = 0
    def ask(x, q): p = ear.odds(x, q['v'][:2], [q['s'][:q['i']] + z + q['s'][q['i'] + len(q['c']):] for z in q['a'] + q['b']]); return round(max(p[:len(q['a'])]) - max(p[len(q['a']):]), 2)
    def places(t, s, zh):
        if not zh: return [(m.start(), m[0], *TWIN[m[0].lower()], *([x] for x in TWIN[m[0].lower()])) for m in re.finditer(r'(?i)\b(' + '|'.join(TWIN) + r')\b', s)]
        o = []
        for run in re.finditer('[\u4e00-\u9fff]+', s): # as it is read there
            for i, (c, q) in enumerate(zip(run[0], say(run[0])), run.start()):
                if c not in TWO or c not in t: continue
                k = TWO[c]; w = k.index(q[0]) if q[0] in k else [bare(x) for x in k].index(bare(q[0])) if bare(q[0]) in map(bare, k) else 0; o.append((i, c, k[w], k[1 - w], stand(k[w], k[1 - w]), stand(k[1 - w], k[w])))
        return [x for x in o if x[4] and x[5]]
    for l in LINES:
        for u, v, t in PARTS[f"{l['voice']}/{l['key']}"] if not A.voice or l['voice'] in A.voice.split(',') else ():
            if u not in T: continue
            r = best(T[u]); zh = v[:2] == 'zh'; s = script(r['said'], False) if zh else r['said']; live.add(r['k'])
            if r['k'] in had: continue
            had.add(r['k']); note(dict(k=r['k'])); wave = sf.read(os.path.join(TAKES, r['v'], r['k'] + '.flac'), dtype='float32')[0]
            for i, c, ra, rb, a, b in places(t, s, zh):
                q = dict(line=f"{l['voice']}/{l['key']}", v=v, k=r['k'], t=t, s=s, i=i, c=c, ra=ra, rb=rb, a=a, b=b); q['m'] = ask(wave, q); note(q); n += 1
                if q['m'] < 3 or not zh: open_[q['k'], q['i'], q['c']] = q
            out.flush()
    J = []
    for q in open_.values():
        w = q['c'] if q['v'][:2] == 'zh' else rf"(?i)\b{q['c']}\b"; m, o = ([x.start() for x in re.finditer(w, x)] for x in (q['t'], q['s']))
        if q['k'] in live and len(m) == len(o): at = m[o.index(q['i'])]; J += [(q, w, q['t'][:at] + q[w.lower()][0] + q['t'][at + len(q['c']):]) for w in 'AB']
    print(f'{n} places asked about, {len(J) // 2} of them in doubt', flush=True); J.sort(key=lambda x: guess(x[0]['v'], x[2])); S = Speaker(A.gb) if J else None; at = 0
    while at < len(J):
        n = 1
        while at + n < len(J) and n < 40 and (n + 1) * (240 + 12.5 * (guess(J[at + n][0]['v'], J[at + n][2]) * 1.9 + 2)) < 12500: n += 1
        B = J[at:at + n]; at += n
        for (q, w, _t), x in zip(B, S.say([(t, q['v']) for q, _w, t in B], 77 + at, max(guess(q['v'], t) for q, _w, t in B) * 1.9 + 2, temperature=.6)): m = measure(x, SR); y = x[m['a']:m['b']]; q[w] = ask(y, q) if len(y) > 2400 else 0
        for q in {id(q): q for q, _w, _t in B if 'A' in q and 'B' in q}.values(): note(q)  # whatever stops this, only what is open is spoken again
        out.flush(); print(f'  {time.strftime("%H:%M")}  {at} of {len(J)} compared', flush=True)
    for q in sorted({id(q): q for q, _w, _t in J}.values(), key=lambda q: (q['c'], q['line'])):
        share = (q['m'] - q['B']) / (q['A'] - q['B']) if q['A'] - q['B'] > (2.5 if q['v'][:2] == 'zh' else 1) else None
        if share is None or share < .5: print(f"{q['line']:20s} {q['c']}  {'cannot tell' if share is None else ('rather ' if share > .4 else '') + q['rb'] + ', not ' + q['ra']:24s} {q['m']:6.1f}  ({q['ra']} {q['A']}, {q['rb']} {q['B']})   …{q['s'][max(0, q['i'] - (7 if q['v'][:2] == 'zh' else 26)):q['i']]}[{q['c']}]{q['s'][q['i'] + len(q['c']):][:6 if q['v'][:2] == 'zh' else 22]}…")
    out.close()
def table():
    T = judge(book()); print('voice   pieces takes  good  err%  words/s  pitch  span  like  other  LUFS… '); by = {}; [by.setdefault(r['v'], []).append(r) for t in T.values() for r in t]
    for v in sorted(by): R = by[v]; B = [best(T[u]) for u in {r['u'] for r in R}]; m = lambda k, R=B: statistics.median(r[k] for r in R); print(f"{v}  {len(B):5d} {len(R):5d}  {100 * sum(not r['bad'] for r in B) / len(B):4.0f}%  {100 * sum(r['err'] * r['n'] for r in B) / sum(r['n'] for r in B):4.1f}  {m('n') / max(.1, m('sec') - m('still')):5.2f}  {m('f0'):6.0f}  {m('span'):4.1f}  {m('same'):.2f}  {m('other'):.2f}   first takes good {100 * sum(not r['bad'] for r in R) / len(R):.0f}%   faults {dict(sorted(__import__('collections').Counter(b for r in R for b in r['bad']).items(), key=lambda q: -q[1]))}")
if A.again:
    T = book(); L = {l['key']: 1 for l in LINES}; keys = set(A.again.split(',')); us = {p[0] for n, P in PARTS.items() if n.split('/')[1] in keys and (not A.voice or n.split('/')[0] in A.voice.split(',')) for p in P}; out = open(BOOK, 'a', encoding='utf8'); [out.write(json.dumps(dict(u=u, gone=1)) + '\n') for u in us]; out.close(); LINES = [l for l in LINES if l['key'] in keys]; print(f'{len(us)} pieces of {len(LINES)} lines anew'); speak()
elif A.mix: mix()
elif A.table: table()
elif A.readings: readings()
elif A.proof: proof(A.proof)
elif A.show: [print(json.dumps(r, ensure_ascii=False)) for t in judge(book()).values() for r in t if A.show in r['k'] or A.show in r['bad']]
else: speak()
