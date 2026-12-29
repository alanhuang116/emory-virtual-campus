# The voices speak: Qwen3-TTS (Base, 1.7 B, Apache-2.0) reads a text in the manner of a short recording. The recordings of the cast were themselves made from written descriptions; nobody real is imitated.
# The model's own loop asks the general machinery of `transformers` sixteen times for every 80 ms of speech and spends nearly all of its time there. The loop below does the same sums (python speak.py --same compares the two, code by code)
# with memory laid out beforehand, several times as fast and with half of the memory on the card.
import ctypes, json, math, os, sys, time, types, warnings
for d in ('vcruntime140_1', 'msvcp140', 'msvcp140_1', 'msvcp140_2', 'concrt140'):  # Python for Windows may bring old ones along, with which onnxruntime falls
    try: ctypes.CDLL(rf'C:\Windows\System32\{d}.dll')
    except (OSError, AttributeError): pass
warnings.filterwarnings('ignore'); os.environ.setdefault('TRANSFORMERS_VERBOSITY', 'error'); os.environ['HF_HUB_OFFLINE'] = '1'
import numpy as np, torch, torch.nn.functional as F
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')); CACHE = os.path.join(ROOT, '.cache', 'voice')
# The kit: models and Python packages are large (20 GB) and live in a folder outside of the project; .cache/voice/kit.txt says where. In it `venv` (Python 3.11 with torch and torchaudio 2.8.0 for CUDA 12.8, qwen-tts 0.1.1, transformers 4.57.3, accelerate,
# safetensors, soundfile, soxr, scipy, pypinyin), `models/base` (Qwen/Qwen3-TTS-12Hz-1.7B-Base from huggingface.co), `models/whisper` (openai/whisper-large-v3-turbo), only for designing new voices `models/design` (Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign), and `takes`, filled by record.py.
KIT = os.environ.get('VOICE_KIT') or (open(os.path.join(CACHE, 'kit.txt'), encoding='utf8').read().strip() if os.path.exists(os.path.join(CACHE, 'kit.txt')) else os.path.join(CACHE, 'kit')); model = lambda n: os.path.join(KIT, 'models', n)
CAST = json.load(open(os.path.join(ROOT, 'tools', 'voice', 'cast.json'), encoding='utf8'))
LANG = {'en': 'English', 'zh': 'Chinese'}

def half(x): a, b = x.chunk(2, -1); return torch.cat((-b, a), -1)
class Loop:
    """`generate` of the talker: prompt in, codes out."""
    def __init__(s, talker):
        s.t = talker; s.p = talker.code_predictor; s.big = [(l.input_layernorm, l.self_attn, l.post_attention_layernorm, l.mlp) for l in talker.model.layers]; s.small = [(l.input_layernorm, l.self_attn, l.post_attention_layernorm, l.mlp) for l in s.p.model.layers]; s.dev = talker.device; s.dt = talker.dtype
        s.groups = talker.config.num_code_groups; s.f0 = talker.model.rotary_emb.inv_freq.float(), s.p.model.rotary_emb.inv_freq.float(); s.none = torch.zeros(0)
    def turn(s, f, pos): a = pos.float()[..., None] * f.to(s.dev); a = torch.cat((a, a), -1); return a.cos().to(s.dt), a.sin().to(s.dt)
    def pass_(s, layers, x, cos, sin, K, V, at, mask, causal=False):
        B, L, _ = x.shape; n = at + L
        for i, (n1, a, n2, mlp) in enumerate(layers):
            h = n1(x); d = a.head_dim; q = a.q_norm(a.q_proj(h).view(B, L, -1, d)).transpose(1, 2); k = a.k_norm(a.k_proj(h).view(B, L, -1, d)).transpose(1, 2); K[i][:, :, at:n] = k * cos + half(k) * sin; V[i][:, :, at:n] = a.v_proj(h).view(B, L, -1, d).transpose(1, 2); q = q * cos + half(q) * sin
            g = a.num_key_value_groups; k, v = K[i][:, :, :n], V[i][:, :, :n]; k = k[:, :, None].expand(-1, -1, g, -1, -1).reshape(B, -1, n, d); v = v[:, :, None].expand(-1, -1, g, -1, -1).reshape(B, -1, n, d)
            x = x + a.o_proj(F.scaled_dot_product_attention(q, k, v, attn_mask=mask, is_causal=causal).transpose(1, 2).reshape(B, L, -1)); x = x + mlp(n2(x))
        return x
    def draw(s, logits, heat, k, sample):
        if not sample: return logits.argmax(-1, keepdim=True)
        v, i = torch.topk(logits.float() / heat, k, -1); return i.gather(-1, torch.multinomial(torch.softmax(v, -1), 1))
    def rest(s, past, first, heat, k, sample, K, V, cos, sin):
        """The fifteen finer codes of one frame."""
        p = s.p; out = []; x = p.small_to_mtp_projection(torch.cat((past, first), 1)); at = 0
        for j in range(s.groups - 1):
            L = x.shape[1]; h = s.pass_(s.small, x, cos[:, :, at:at + L], sin[:, :, at:at + L], K, V, at, None, L > 1); at += L; c = s.draw(p.lm_head[j](p.model.norm(h[:, -1])), heat, k, sample); out.append(c)
            e = p.model.codec_embedding[j](c); first = first + e
            if j < s.groups - 2: x = p.small_to_mtp_projection(e)
        return torch.cat(out, 1), first
    @torch.inference_mode()
    def __call__(s, inputs_embeds, attention_mask, trailing_text_hidden, tts_pad_embed, max_new_tokens, eos_token_id, suppress_tokens, do_sample=True, top_k=50, temperature=.9, repetition_penalty=1.05, subtalker_dosample=True, subtalker_top_k=50, subtalker_temperature=.9, **_):
        t, dev = s.t, s.dev; B, L, _d = inputs_embeds.shape; N = L + max_new_tokens; a = s.big[0][1]; kv = lambda n, b, m, at: [torch.empty(b, at.k_proj.out_features // at.head_dim, m, at.head_dim, device=dev, dtype=s.dt) for _ in range(n)]; K, V = kv(len(s.big), B, N, a), kv(len(s.big), B, N, a); q = s.small[0][1]; k2, v2 = kv(len(s.small), B, s.groups + 1, q), kv(len(s.small), B, s.groups + 1, q)
        cos2, sin2 = (x[None, None] for x in s.turn(s.f0[1], torch.arange(s.groups + 1, device=dev))); real = attention_mask.bool(); pos = attention_mask.cumsum(-1) - 1; pos = pos.masked_fill(~real, 1); cos, sin = (x[:, None] for x in s.turn(s.f0[0], pos)); after = attention_mask.sum(-1)
        see = torch.ones(L, L, device=dev, dtype=torch.bool).tril()[None, None] & real[:, None, None] | torch.eye(L, device=dev, dtype=torch.bool)[None, None]; x = t.model.norm(torch.cat([s.pass_(s.big, inputs_embeds[b:b + 12].to(s.dt), cos[b:b + 12], sin[b:b + 12], [z[b:b + 12] for z in K], [z[b:b + 12] for z in V], 0, see[b:b + 12])[:, -1:] for b in range(0, B, 12)]))  # the examples a few at a time: that is where the memory goes
        shut = torch.zeros(t.config.vocab_size, device=dev, dtype=torch.bool); shut[suppress_tokens] = True; seen = torch.zeros(B, t.config.vocab_size, device=dev, dtype=torch.bool); row = torch.arange(B, device=dev); codes = torch.full((B, max_new_tokens, s.groups), eos_token_id, device=dev, dtype=torch.long); left = torch.cat((real, torch.ones(B, max_new_tokens, device=dev, dtype=torch.bool)), 1); trail = trailing_text_hidden; done = torch.zeros(B, device=dev, dtype=torch.bool); n = 0
        for i in range(max_new_tokens):
            g = t.codec_head(x[:, 0]).float(); g = torch.where(seen, torch.where(g > 0, g / repetition_penalty, g * repetition_penalty), g); g = g.masked_fill(shut, -math.inf)
            if i < 2: g[:, eos_token_id] = -math.inf
            c = s.draw(g, temperature, top_k, do_sample); done = done | (c[:, 0] == eos_token_id); seen.scatter_(1, c, True)
            if i % 8 == 7: # those who have finished make room
                m = int(done.sum()); b = len(row)
                if m == b: break
                if m >= b * .2: stay = (~done).nonzero()[:, 0]; K, V = [z[stay] for z in K], [z[stay] for z in V]; k2, v2 = [z[stay] for z in k2], [z[stay] for z in v2]; x, c, seen, row, left, trail, after, done = x[stay], c[stay], seen[stay], row[stay], left[stay], trail[stay], after[stay], done[stay]
            fine, e = s.rest(x, t.model.codec_embedding(c), subtalker_temperature, subtalker_top_k, subtalker_dosample, k2, v2, cos2, sin2); codes[row, i] = torch.where(done[:, None], codes[row, i], torch.cat((c, fine), 1)); n = i + 1
            e = e + (trail[:, i:i + 1] if i < trail.shape[1] else tts_pad_embed); at = L + i; cs, sn = (z[:, None] for z in s.turn(s.f0[0], (after + i)[:, None])); x = t.model.norm(s.pass_(s.big, e.to(s.dt), cs, sn, K, V, at, left[:, None, None, :at + 1]))
        return types.SimpleNamespace(hidden_states=[((torch.zeros(B, 1, 1, device=dev),), codes[:, i]) for i in range(max(n, 1))])

class Speaker:
    def __init__(s, gb=8.0, voices=None):
        torch.cuda.set_per_process_memory_fraction(gb * 1024 ** 3 / torch.cuda.get_device_properties(0).total_memory); import librosa, soundfile as sf; from qwen_tts import Qwen3TTSModel; s.lib = librosa; s.sf = sf
        s.m = Qwen3TTSModel.from_pretrained(model('base'), device_map='cuda:0', dtype=torch.bfloat16, attn_implementation='sdpa'); s.slow = s.m.model.talker.generate; s.loop = Loop(s.m.model.talker); s.m.model.talker.generate = s.loop; s.sheets = {}
        for v in voices or CAST: x, sr = sf.read(os.path.join(CACHE, 'cast', f'{v}.wav'), dtype='float32'); s.sheets[v] = s.m.create_voice_clone_prompt(ref_audio=(x, sr), ref_text=CAST[v]['says'], x_vector_only_mode=False)[0]
    @torch.inference_mode()
    def say(s, jobs, seed, seconds, **k):
        """jobs: (text, voice) → waves of 24 kHz. `seconds`: longer than this nobody speaks; whoever has not finished by then is cut off, and falls through the check."""
        torch.manual_seed(seed); m = s.m; items = [s.sheets[v] for _, v in jobs]; prompt = m._prompt_items_to_voice_clone_prompt(items); ids = m._tokenize_texts([m._build_assistant_text(t) for t, _ in jobs]); refs = [m._tokenize_texts([m._build_ref_text(i.ref_text)])[0] for i in items]
        codes, _ = m.model.generate(input_ids=ids, ref_ids=refs, voice_clone_prompt=prompt, languages=[LANG[v[:2]] for _, v in jobs], non_streaming_mode=False, **m._merge_generate_kwargs(max_new_tokens=int(12.5 * seconds), **k)); out = []
        for c, i in zip(codes, items): # one after the other, behind the end of the example, so that the first word has something before it
            r = i.ref_code[-38:].to(c.device); w = m.model.speech_tokenizer.decode([{'audio_codes': torch.cat((r, c), 0)}])[0][0]; out.append(np.asarray(w[int(round(len(r) / (len(r) + len(c)) * len(w))):], np.float32))
        return out
    @torch.inference_mode()
    def mark(s, x, sr=24000):
        """The speaker's vector."""
        return s.m.model.extract_speaker_embedding(audio=x if sr == 24000 else s.lib.resample(x, orig_sr=sr, target_sr=24000), sr=24000).float().flatten().cpu().numpy()

if __name__ == '__main__' and '--same' in sys.argv:
    s = Speaker(12); s.m.model.talker.float(); s.loop.dt = torch.float32  # in full precision: rounding alone would lead the two apart after a few frames
    T = [('Hi there!', 'en-f1'), ('See you around!', 'en-m2'), ('从这儿往左，朝那边走。', 'zh-m1')]; own = s.m.model.talker.generate; k = dict(do_sample=False, subtalker_dosample=False)
    def codes(g): s.m.model.talker.generate = g; m = s.m; items = [s.sheets[v] for _, v in T]; t0 = time.time(); c, _ = m.model.generate(input_ids=m._tokenize_texts([m._build_assistant_text(t) for t, _ in T]), ref_ids=[m._tokenize_texts([m._build_ref_text(i.ref_text)])[0] for i in items], voice_clone_prompt=m._prompt_items_to_voice_clone_prompt(items), languages=[LANG[v[:2]] for _, v in T], non_streaming_mode=False, **m._merge_generate_kwargs(max_new_tokens=60, **k)); torch.cuda.synchronize(); return [x.cpu() for x in c], time.time() - t0
    (a, ta), (b, tb) = codes(s.slow), codes(own); print('seconds', round(ta, 1), round(tb, 1))
    for (t, v), x, y in zip(T, a, b): n = min(len(x), len(y)); d = (x[:n] != y[:n]).any(1).nonzero(); print(v, t, 'frames', len(x), len(y), 'first difference at frame', int(d[0]) if len(d) else None, 'equal codes', round(float((x[:n] == y[:n]).float().mean()), 3))
