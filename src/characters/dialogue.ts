/** What people say.  Lines come from data/content/dialogue.json ({ id, tags[], en, zh }); a few plain ones are built in for when it is missing. */
export interface Line { id: string; tags: string[]; en: string; zh: string }

const BUILT_IN: Line[] = [
  { id: 'hi-1', tags: ['any'], en: 'Hey! Visiting for the day? Walk slowly, the marble looks different every hour.', zh: '嗨！今天来参观吗？慢慢走，这些大理石每个钟头看起来都不一样。' },
  { id: 'hi-2', tags: ['any'], en: 'If you are looking for the Quad, just follow the brick and marble. You cannot miss it.', zh: '要是在找 Quad，顺着红砖和大理石走就到了，不会错过的。' },
  { id: 'hi-3', tags: ['student'], en: 'I am between classes. Ask me anything, but quickly!', zh: '我正赶下一节课。想问什么尽管问，不过要快！' },
  { id: 'hi-4', tags: ['student'], en: 'Try the hills once and you will understand why everybody here has good calves.', zh: '爬一次这里的坡，你就明白为什么大家小腿都很结实了。' },
  { id: 'walk-1', tags: ['any', 'morning'], en: 'Good morning! It is nice and quiet at this hour.', zh: '早上好！这个时间特别安静。' },
  { id: 'eve-1', tags: ['any', 'evening'], en: 'The light on the roofs is best right about now.', zh: '这会儿屋顶上的光线最好看。' },
  { id: 'night-1', tags: ['any', 'night'], en: 'Heading home. The library windows are still lit, as always.', zh: '准备回去了。图书馆的灯还亮着，一向如此。' },
  { id: 'rain-1', tags: ['any', 'rain'], en: 'Atlanta rain. Give it twenty minutes and it may be gone.', zh: '亚特兰大的雨就是这样，等二十分钟说不定就停了。' },
  { id: 'snow-1', tags: ['any', 'snow'], en: 'Snow! That hardly ever happens here. Take a picture.', zh: '下雪了！这里很少下雪的，快拍张照片。' },
  { id: 'fall-1', tags: ['any', 'autumn'], en: 'You picked a good season. The trees are putting on a show.', zh: '你挑了个好季节，树叶正好看。' },
  { id: 'spring-1', tags: ['any', 'spring'], en: 'When the dogwoods bloom, half of my photos are just trees.', zh: '山茱萸开花的时候，我手机里一半照片都是树。' },
  { id: 'phone-1', tags: ['any', 'phone'], en: 'Sorry, one second. Okay, what were you asking?', zh: '不好意思，稍等一下。好了，你刚才说什么？' },
  { id: 'fac-1', tags: ['faculty'], en: 'Office hours start in ten minutes, but I always have time for a visitor.', zh: '十分钟后就是我的答疑时间，不过访客我总是有空的。' },
  { id: 'sit-1', tags: ['any', 'sit'], en: 'Best bench on campus, in my opinion. There is room if you want to sit.', zh: '我觉得这是全校最好的长椅。想坐的话还有位置。' },
];
/** Tags that depend on the moment: a line that carries one is only said when it holds. All other unknown tags name a place or a topic. */
const MOMENT = new Set(['morning', 'noon', 'afternoon', 'evening', 'night', 'day', 'spring', 'summer', 'autumn', 'fall', 'winter', 'clear', 'partly', 'overcast', 'rain', 'storm', 'fog', 'snow', 'student', 'faculty', 'staff', 'visitor', 'sit', 'sitting', 'walk', 'walking', 'phone', 'group', 'run', 'running', 'lawn', 'weekend', 'weekday']);
const FILE = import.meta.glob('/data/content/dialogue.json', { import: 'default' }) as Record<string, () => Promise<unknown>>;

export class Dialogue {
  private lines = BUILT_IN; private said: string[] = [];
  async load(): Promise<void> {
    const f = Object.values(FILE)[0]; if (!f) return;
    try { const d = await f(), l = (Array.isArray(d) ? d : (d as { lines?: unknown }).lines) as Partial<Line>[] | undefined; const ok = (l ?? []).filter((x): x is Line => !!x && typeof x.en === 'string' && x.en.length > 0).map((x, i) => ({ id: x.id ?? String(i), tags: Array.isArray(x.tags) ? x.tags.map(String) : [], en: x.en, zh: x.zh || x.en })); if (ok.length) this.lines = ok; } catch (e) { console.warn('dialogue', e); }
  }
  /** `now`: tags that hold at this moment, `place`: ids and categories of places within sight, `not`: words (in English) that would be out of place here. */
  pick(now: ReadonlySet<string>, place: ReadonlySet<string>, rnd: () => number, lang: 'en' | 'zh', not: RegExp | null = null): string {
    let best: Line | null = null, top = -1;
    for (const l of this.lines) {
      if (not?.test(l.en)) continue; let s = 1; for (const t of l.tags) { if (MOMENT.has(t)) { if (now.has(t)) s += 1.2; else { s = 0; break; } } else if (place.has(t)) s += 4; else if (t.startsWith('place:') || t.startsWith('at:') || t.startsWith('poi:')) { if (place.has(t.slice(t.indexOf(':') + 1))) s += 4; else { s = 0; break; } } }
      if (s === 0) continue; const seen = this.said.lastIndexOf(l.id); if (seen >= 0) s *= 0.02 + 0.3 * (1 - (seen + 1) / this.said.length); const v = Math.pow(rnd(), 1 / s); if (v > top) { top = v; best = l; }
    }
    if (!best) return ''; this.said.push(best.id); if (this.said.length > Math.min(24, this.lines.length - 1)) this.said.shift(); return best[lang] || best.en;
  }
}
