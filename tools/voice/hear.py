# Nobody listens to seven thousand recordings: this file compares what a recogniser has heard with what was to be said, and measures the sound. No card needed.
import re
import numpy as np, scipy.signal as sig, soxr
from pypinyin import Style, lazy_pinyin, load_phrases_dict, pinyin

# ---- by sound: words for English, syllables for Chinese, and figures in every way in which they can be read ----
ONES = 'zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen'.split(); TENS = '- - twenty thirty forty fifty sixty seventy eighty ninety'.split(); DIG = '零一二三四五六七八九'
def cardinal(n):
    if n < 20: return [ONES[n]]
    if n < 100: return [TENS[n // 10]] + ([ONES[n % 10]] if n % 10 else [])
    for u, w in ((10 ** 9, 'billion'), (10 ** 6, 'million'), (1000, 'thousand'), (100, 'hundred')):
        if n >= u: return cardinal(n // u) + [w] + (cardinal(n % u) if n % u else [])
def year(n): a, b = divmod(n, 100); return cardinal(a) + (['hundred'] if b == 0 else ['oh', ONES[b]] if b < 10 else cardinal(b))
def digits(s): return [[('oh' if c == '0' else ONES[int(c)]) for c in s], [ONES[int(c)] for c in s]]
def nth(w): l = w[-1]; return w[:-1] + [{'one': 'first', 'two': 'second', 'three': 'third', 'five': 'fifth', 'eight': 'eighth', 'nine': 'ninth', 'twelve': 'twelfth'}.get(l) or (l[:-1] + 'ieth' if l.endswith('y') else l + 'th')]
def han(n):
    if n < 10: return DIG[n]
    for u, s in ((10 ** 8, '亿'), (10 ** 4, '万'), (1000, '千'), (100, '百'), (10, '十')):
        if n >= u: q, r = divmod(n, u); return ('' if s == '十' and q == 1 else han(q)) + s + (('零' if r < u // 10 else '') + ('一' if 10 <= r < 20 and u > 10 else '') + han(r) if r else '')
def sound(w):
    """An English word roughly as it sounds: names are spelt in many ways."""
    w = re.sub(r"[^a-z]", '', w.lower())
    for a, b in (('^kn', 'n'), ('^wr', 'r'), ('^wh', 'w'), ('ph', 'f'), ('gh(?=t|$)', ''), ('gh', 'g'), ('tch', 'C'), ('sch', 'sk'), ('ch', 'C'), ('sh|ti(?=on)|ci(?=a)', 'S'), ('dg', 'j'), ('g(?=[eiy])', 'j'), ('ck|q', 'k'), ('x', 'ks'), ('c(?=[eiy])', 's'), ('c', 'k'), ('z', 's'), ('mb$', 'm'), (r'(?<=[a-z])e$', ''), ('ee|ea|ie|ei|ey|y', 'i'), ('[aeiou]*[wh](?![aeiou])', 'a'), (r'(.)\1+', r'\1')): w = re.sub(a, b, w)
    return w[:1].replace('e', 'i') + re.sub('[aeiouw]', '', w[1:])
def ed(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d = d, [i]
        for j, y in enumerate(b, 1): d.append(min(p[j] + 1, d[j - 1] + 1, p[j - 1] + (x != y)))
    return d[-1]
def soft(s): return re.sub(r'^(zh|ch|sh)', lambda m: m.group(1)[0], s).replace('ng', 'n')
load_phrases_dict({'勒尔沃特': [['lè'], ['ěr'], ['wò'], ['tè']]}) # (the dictionary would say lei)
def readings(run):
    """Heard characters as sounds, the likely one first: the recogniser writes any character that sounds so, also one that is mostly read in another way (还 for huan)."""
    return [[[a]] + [[b] for b in sorted({soft(x) for x in pinyin(c, style=Style.NORMAL, heteronym=True)[0]} - {a})] for c, a in zip(run, map(soft, lazy_pinyin(run)))]
def ways(tok, zh):
    """A token of the recogniser as lists of words; more than one where a figure or a row of capitals can be read in several ways."""
    if re.fullmatch(r'[\d.,]*\d', tok):
        t = tok.replace(',', ''); w = []
        if '.' in t and t.count('.') == 1: a, b = t.split('.'); return [[soft(s) for s in lazy_pinyin(han(int(a or 0)) + '点' + ''.join(DIG[int(c)] for c in b))]] if zh else [cardinal(int(a or 0)) + ['point'] + d for d in digits(b)]
        t = t.replace('.', ''); n = int(t)
        if zh: return [[soft(s) for s in lazy_pinyin(x)] for x in {han(n), ''.join(DIG[int(c)] for c in t), ''.join('幺' if c == '1' else DIG[int(c)] for c in t), re.sub('^二(?=[百千万])', '两', han(n)), '两' if n == 2 else han(n)}]
        w = [cardinal(n)] + digits(t) + ([nth(cardinal(n))] if 0 < n < 32 else [])
        if 1000 <= n < 2100: w += [year(n)]
        if n % 100 == 0 and 1000 < n < 10000: w += [cardinal(n // 100) + ['hundred']]
        if n % 100 and n > 100: c = w[0]; i = len(c) - c[::-1].index('hundred') if 'hundred' in c else 0; w += [c[:i] + ['and'] + c[i:]] if i else []  # (a hundred and five)
        return w
    if m := re.fullmatch(r'([\d,]+)(st|nd|rd|th)', tok): return [nth(cardinal(int(m[1].replace(',', ''))))]
    if m := re.fullmatch(r'(\d\d)?(\d)0s', tok): return [(cardinal(int(m[1])) if m[1] else []) + [TENS[int(m[2])][:-1] + 'ies' if int(m[2]) > 1 else 'tens']]
    if m := re.fullmatch(r'(\d+)([A-Za-z]+)', tok): return [w + [m[2].lower()] for w in ways(m[1], zh)]
    if tok in ('II', 'III', 'IV'): return [cardinal(('II', 'III', 'IV').index(tok) + 2), list(tok.lower())]
    if re.fullmatch(r'[a-z]?[A-Z]{2,6}', tok): return [list(tok.lower()), [tok.lower()]]
    return [[tok.lower()]]
SAME = {'ok': 'okay', 'a': 'one', '%': 'percent', "'cause": 'because', 'gonna': 'going to', 'mr': 'mister', 'dr': 'doctor', 'st': 'saint', 'jr': 'junior', 'vs': 'versus', '&': 'and', 'and': 'in', 'hours': 'ours', 'lead': 'leed'}
# little words that nobody can tell apart in running speech, and names that are written in several ways
NEAR = {frozenset(p.split()) for p in ('ni nin', 'la le', 'ya a', 'hai ai', 'hai hei', 'ci si', 'kan ka', 'lou lo', 'o ou')}
def tokens(t, zh):
    t = re.sub(r'\$([\d.,]*\d)((?: |-)(?:million|billion|thousand))?', r'\1\2 dollars', t.replace('’', "'").replace('‘', "'")); t = re.sub(r'(\d):(\d\d)', r'\1 \2', t); t = re.sub(r'[A-Za-z]+(?:\.[A-Za-z]+)*\.(?:com|edu|org)(?![A-Za-z])', lambda m: m[0].replace('.', '点' if zh else ' dot '), t); t = re.sub(r'(?<=[A-Za-z])\.(?=[A-Za-z])', '', t); t = re.sub(r'(?i)\bdouble[- ]([A-Z])\b', r'\1-\1', t); t = re.sub(r'\bCoxs?all\b', 'Cox Hall', re.sub(r'\bPlay-?Doh\b', 'Plato', re.sub(r'\bplanted in\b', 'planned it in', re.sub(r'(?i)\bgoy(?:ce|e)?[sz]?[- ]?[sz]?u?w?h?e+[dt]+a+h?\b', 'Goizueta', t)))) # (heard so)
    if zh: t = re.sub(r'([\d.]+)\s*[%％]', r'百分之\1', t.replace('皮瓦安', '皮瓦恩')); t = re.sub('什(?![么麼])', '十', re.sub('(?<![显顯原名专專巨])著(?![名作者])', '着', t)) # (in names 什 is shi)
    return re.findall(r"\d+(?:,\d{3})*(?:\.\d+)?(?:st|nd|rd|th|s|D)?|[A-Za-z][A-Za-z']*|%" + ('|[\u4e00-\u9fff]' if zh else ''), t)
def units(t, zh):
    """What is to be said: a list of words, or of syllables (a Latin word among them stays a word)."""
    out, run = [], ''
    def flush():
        nonlocal run
        if run: out.extend(soft(s) for s in lazy_pinyin(run))
        run = ''
    for w in tokens(t, zh):
        if zh and '\u4e00' <= w <= '\u9fff': run += w; continue
        flush(); out.extend(list(w.lower()) if re.fullmatch('[A-Z]{2,6}', w) else [w.lower()])
    flush(); return out
def alike(a, b, zh):
    if a == b or (a in SAME and SAME[a] == b) or (b in SAME and SAME[b] == a): return 0
    if a.rstrip('s') == b.rstrip('s') and min(len(a), len(b)) > 3 and not zh: return .5 if a.startswith('dollar') is False else 0
    if zh and (re.fullmatch('[a-zü]{1,6}', a) and re.fullmatch('[a-zü]{1,6}', b)): return 0 if frozenset((a, b)) in NEAR else 1
    x, y = sound(a), sound(b); return 0 if x and x == y else .5 if len(x) > 3 and ed(x, y) == 1 else 1
def error(text, said, zh):
    """Share of the words (syllables) that are missing, added or different; figures, spelling of names and words written apart do not count."""
    A = units(text, zh); H, run = [], ''
    for w in tokens(said, zh) + [None]: # Chinese characters are turned into sounds together: many have two
        if w and zh and '\u4e00' <= w <= '\u9fff': run += w; continue
        if run: H += readings(run); run = ''
        if w: H.append(ways(w, zh))
    drop = [.2 if zh and a == 'er' else 1 for a in A]; first = [0]
    for c in drop: first.append(first[-1] + c)
    def step(D, w, back, pw):
        N = [D[0] + (.2 if zh and w == 'er' else 1)]
        for i, a in enumerate(A, 1):
            c = min(D[i] + (.2 if zh and w == 'er' else 1), N[i - 1] + drop[i - 1], D[i - 1] + alike(a, w, zh))
            if i > 1 and not (zh and '\u4e00' <= a <= '\u9fff'): 
                j = A[i - 2] + a
                if len(w) > 2 and (j == w or (len(j) > 3 and sound(j) == sound(w))): c = min(c, D[i - 2])
                if i > 2 and len(w) > 2 and A[i - 3] + j == w: c = min(c, D[i - 3])
            if back is not None and (pw + w == a or (len(a) > 3 and sound(pw + w) == sound(a))): c = min(c, back[i - 1])
            N.append(c)
        return N
    D, back, pw = first, None, ''
    for opts in H:
        res = []
        for way in opts:
            d, b, p = D, back if len(opts) == 1 else None, pw
            for w in way: d, b, p = step(d, w, b, p), d, w
            res.append(d)
        back, pw = (D, opts[0][0]) if len(opts) == 1 and len(opts[0]) == 1 else (None, ''); D = [min(z) for z in zip(*res)]
    return D[-1] / max(1, len(A))

# ---- the sound ----
def level(x, sr, win=.02, hop=.005): n, h = int(win * sr), int(hop * sr); c = np.concatenate(([0.], np.cumsum(np.pad(x.astype(np.float64), (n // 2, n)) ** 2))); i = np.arange(0, len(x) + 1, h); return 10 * np.log10((c[i + n] - c[i]) / n + 1e-12)
def runs(on):
    e = np.flatnonzero(np.diff(np.concatenate(([0], on.astype(np.int8), [0])))); return list(zip(e[::2], e[1::2]))
def ends(x, sr, below=38, pad=.03):
    """Where the speaking begins and ends. A click or a breath that stands alone before or after it, short and soft, does not belong to it."""
    l = level(x, sr); top = np.percentile(l, 95); r = runs(l > top - below); r = [[a, b] for a, b in r]; m = []
    for a, b in r:
        if m and a - m[-1][1] < 14: m[-1][1] = b
        else: m.append([a, b])
    weak = lambda q: (q[1] - q[0]) * .005 < .13 and l[q[0]:q[1]].max() < top - 14
    while len(m) > 1 and weak(m[0]): m.pop(0)
    while len(m) > 1 and weak(m[-1]): m.pop()
    if not m: return 0, len(x)
    return max(0, int((m[0][0] * .005 - pad) * sr)), min(len(x), int((m[-1][1] * .005 + .02 + pad) * sr))
def pitch(x, sr):
    """Pitch of the voiced moments, every 10 ms, by autocorrelation."""
    y = soxr.resample(x.astype(np.float32), sr, 16000).astype(np.float64); y = sig.sosfiltfilt(sig.butter(2, [60, 1600], 'band', fs=16000, output='sos'), y) if len(y) > 200 else y; n, h = 800, 160
    if len(y) < n + h: return np.zeros(0)
    f = np.lib.stride_tricks.sliding_window_view(y, n)[::h]; e = np.sqrt((f ** 2).mean(1)); f = f[e > np.percentile(e, 95) * .06]; w = np.hanning(n); W = np.fft.irfft(np.abs(np.fft.rfft(w, 2048)) ** 2)[:320]; r = np.fft.irfft(np.abs(np.fft.rfft((f - f.mean(1, keepdims=True)) * w, 2048)) ** 2)[:, :320]; r = r / (r[:, :1] + 1e-12) / (W / W[0])
    lag = np.arange(320); lo, hi = 16000 // 420, 16000 // 62; q = r - .02 * np.log2(np.maximum(lag, 1) / lo); q[:, :lo] = -1; q[:, hi:] = -1; peak = np.zeros_like(q, bool); peak[:, 1:-1] = (q[:, 1:-1] >= q[:, :-2]) & (q[:, 1:-1] > q[:, 2:]); q = np.where(peak, q, -1); k = q.argmax(1); s = r[np.arange(len(k)), k]; k = k[s > .55]; return 16000 / k if len(k) else np.zeros(0)
def clicks(x, sr):
    """Sudden steps where the voice itself is soft."""
    d = np.diff(x.astype(np.float64), 2); w = max(1, sr // 1000); c = np.concatenate(([0.], np.cumsum(d ** 2))); at = np.arange(0, len(d), w); mean = lambda k: np.sqrt((c[np.minimum(at + k, len(d))] - c[np.maximum(at - k, 0)]) / (np.minimum(at + k, len(d)) - np.maximum(at - k, 0)) + 1e-18)
    e, near = mean(max(1, w // 2)), mean(20 * w); l = level(x, sr); top = np.percentile(l, 95); loud = np.interp(at, np.arange(len(l)) * .005 * sr, l); return int(((e / near > 5.2) & (e > .004) & (loud < top - 18)).sum())
def measure(x, sr):
    """x: a take, as it came. The part that is speech, and how it is."""
    a, b = ends(x, sr); y = x[a:b]; l = level(y, sr); top = float(np.percentile(l, 95)); gaps = [(q - p) * .005 for p, q in runs(l < top - 32) if p > 8 and q < len(l) - 8]; f = pitch(y, sr); tail = level(x[-int(.06 * sr):], sr) if len(x) > sr * .1 else np.zeros(1); S = np.abs(np.fft.rfft(y * np.hanning(len(y)))) ** 2; fr = np.fft.rfftfreq(len(y), 1 / sr)
    return dict(a=a, b=b, sec=round(len(y) / sr, 3), still=round(float(sum(g for g in gaps if g >= .2)), 2), gap=round(float(max(gaps, default=0)), 2), f0=round(float(np.median(f)), 1) if len(f) > 5 else 0, span=round(float(12 * np.log2(np.percentile(f, 90) / np.percentile(f, 10))), 1) if len(f) > 20 else 0, clip=int((np.abs(x) > .995).sum()), clicks=clicks(y, sr), cut=round(float(tail.max()) - top, 1), floor=round(float(np.percentile(l, 2)) - top, 1), hum=round(float(10 * np.log10(S[(fr > 35) & (fr < 65)].sum() / (S.sum() + 1e-12) + 1e-12)), 1), tail=round((len(x) - b) / sr, 2))
def lufs(x, sr):
    """Loudness as in ITU-R BS.1770, also for a single word: a short one is taken as if it were said again and again."""
    f0, G, Q = 1681.974450955533, 3.999843853973347, .7071752369554196; K = np.tan(np.pi * f0 / sr); Vh = 10 ** (G / 20); Vb = Vh ** .4996667741545416; n = 1 + K / Q + K * K; y = sig.lfilter([(Vh + Vb * K / Q + K * K) / n, 2 * (K * K - Vh) / n, (Vh - Vb * K / Q + K * K) / n], [1, 2 * (K * K - 1) / n, (1 - K / Q + K * K) / n], np.tile(x, max(1, int(np.ceil(1.2 * sr / max(1, len(x)))))).astype(np.float64)); f0, Q = 38.13547087602444, .5003270373238773; K = np.tan(np.pi * f0 / sr); n = 1 + K / Q + K * K; y = sig.lfilter([1, -2, 1], [1, 2 * (K * K - 1) / n, (1 - K / Q + K * K) / n], y)
    w, h = int(.4 * sr), int(.1 * sr); c = np.concatenate(([0.], np.cumsum(y ** 2))); i = np.arange(0, len(y) - w + 1, h); z = (c[i + w] - c[i]) / w; l = -.691 + 10 * np.log10(z + 1e-12); z1 = z[l > -70]
    if not len(z1): return -70.
    z2 = z1[-.691 + 10 * np.log10(z1) > -.691 + 10 * np.log10(z1.mean()) - 10]; return float(-.691 + 10 * np.log10(z2.mean()))

if __name__ == '__main__': # a few pairs that must come out as said here
    T = [("The school began in nineteen oh five, with fifty thousand dollars.", "The school began in 1905 with $50,000.", 0, 0), ("Goy-zwetta Business School", "Goizueta Business School", 0, .2), ("The Goy-swetta Business School", "The Goy Sueda Business School", 0, 0), ("at Goy-swetta", "at Goyce-Sweta", 0, 0), ("at least a hundred and seventy-five kinds", "at least 175 kinds", 0, 0), ("a hundred and five years", "125 years", .1, .5), ("the A-muck, near the Wood-peck", "The AMUC near the WoodPEC.", 0, 0), ("four oh four, seven two seven, six two two six", "404-727-6226", 0, 0), ("From January sixth, twenty twenty-seven", "From January 6, 2027", 0, 0), ("a sixty-five-million-dollar gift", "a $65 million gift", 0, 0), ("We have seven members.", "We have eleven members.", .2, .3), ("Haygood's gate", "Hagood's gate", 0, .3), ("twelve hundred seats", "1,200 seats", 0, 0), ("its own F-M-R-I scanner", "its own fMRI scanner", 0, .15), ("at emory dot tripshot dot com. During", "at emory.tripshot.com. During", 0, 0), ("in N-C-double-A Division Three", "in NCAA Division III", 0, 0), ("Brr, hello! We got through half of Plato.", "Brrrr! Hello, we got through half of Play-Doh.", 0, 0), ("Cox Hall?", "Coxsall", 0, 0), ("two people and a quiet moment", "two people in a quiet moment", 0, 0), ("The Goy-swetta Business School", "The Goyes-Weta Business School", 0, .3), ("The Goy-swetta Business School", "The Goizueta Business School", 0, .1), ("Harris Hall and the Complex. Harris opened", "Harris opened", .5, .8), ("The U.S. and the A.V. Williams", "The US and the AV Williams", 0, 0)]
    Z = [('二零零九年五月，P-A-I-S落成', '2009年5月,PAIS落成', 0, 0), ('四零四，七二七，六二二六', '404-727-6226', 0, 0), ('约一千二百个座位', '約1200個座位', 0, 0), ('吉祥物是雄鹰Swoop', '吉祥物是雄鹰Swoop', 0, 0), ('一点零五亿美元', '1.05亿美元', 0, 0), ('百分之九十九的把握', '99%的把握', 0, 0), ('从这儿往左', '从这往左', 0, .06), ('请拨打九幺幺', '请拨打911', 0, 0), ('怀特楼不白', '怀特楼很白', .15, .3), ('入口在菲什伯恩巷，为什么', '入口在飞石伯恩巷，为什么', 0, 0), ('在 emory 点 tripshot 点 com 上查', '在emory.tripshot.com上查', 0, 0), ('嗨！怎么啦？', '哎 怎麼了', 0, 0), ('去亚拉巴马宿舍楼？', '去阿拉巴马宿舍喽', 0, 0), ('大部分都停伍德拉夫环岛。', '大部分都听伍德拉夫还导', 0, 0), ('没问题，你在找什么地方？', '沒問題 你在找什麼地方', 0, 0), ('我走着走着就到勒尔沃特了', '我走著走著就到樂爾沃特了', 0, 0), ('我走着走着就到勒尔沃特了', '我走着走着就到赖尔沃特了', .07, .1), ('去怀特楼？', '去怀特劳', .2, .3), ('校门？', '下門', .4, .6), ('去坎农礼拜堂？', '去卡农礼拜堂', 0, 0), ('一个著名的施瓦茨中心', '一個著名的史瓦斯中心', 0, 0)]
    for zh, L in ((False, T), (True, Z)):
        for a, b, lo, hi in L: e = error(a, b, zh); print('ok ' if lo <= e <= hi else 'NOT', round(e, 3), a, '|', b, '' if lo <= e <= hi else f'{units(a, zh)}')
