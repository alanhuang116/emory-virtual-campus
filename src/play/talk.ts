import { Vector3 } from 'three';
import type { Text } from '../ui/host.ts';
import type { Actor, Move, PlayerControl, Role, Spot3, TalkView } from './contracts.ts';
import type { About, Core } from './play.ts';
import { climbs, planRoute, spoken, tellWay } from './directions.ts';
import { front } from './doors.ts';

/** Whoever speaks: somebody with a body, or a thing that has something to tell. */
export interface Voice { name: Text; role?: Text; /** Eye height, live. */ head(): Spot3 | null; readonly actor?: Actor | null }
type Answer = { text: Text; leave?: boolean };
/** `by`: who says it, when several people stand together; the first of them if left out. */
export interface Dialog {
  /** One line; resolves when the visitor goes on. */ say(line: Text, by?: Voice): Promise<void>;
  /** A line with one to four answers; resolves with the index of the chosen one. */ ask(line: Text, choices: readonly Answer[], by?: Voice): Promise<number>;
  /** The last line: the visitor is free at once and it fades by itself. */ bye(line: Text, by?: Voice): void;
}
export interface TalkHost { lang(): 'en' | 'zh'; now(): number; position: Spot3; player: Partial<PlayerControl>; /** Reduced motion. */ calm(): boolean; changed(): void }

/** Time to read a line, a little generous: nobody can ask for it to be repeated. */
export const seconds = (t: Text, lang: 'en' | 'zh'): number => Math.min(13, Math.max(2.6, lang === 'zh' ? 1.5 + t.zh.length * 0.17 : 1.5 + t.en.length * 0.06));
/** A place one can look at. Bodies are drawn, seated and swapped by others, and a head that is NaN for a single frame would leave the view black for good: such a head counts as none. */
export const sound = <P extends Spot3>(p: P | null | undefined): P | null => (p && Number.isFinite(p.x + p.y + p.z) ? p : null);
/** Thrown into a script when the visitor has walked away; nothing else needs to know. */
const LEFT = Symbol('left');

/**
 * Conversations. A script is an ordinary async function: `await d.say(…)`, `const i = await d.ask(…)`. Walking away, a jump to another place or another conversation
 * ends it at that point; the script simply does not come back, and `converse` answers false.
 */
export class Talk {
  view: TalkView | null = null; private n = 0; private turn = 0; private held = false; private at = 0; private ok: ((i: number) => void) | null = null; private no: ((e: unknown) => void) | null = null;
  private voice: Voice | null = null; private from = { x: 0, z: 0, d: 0 }; private tail = 0; private spot: Spot3 | null = null; private until = 0;
  constructor(private host: TalkHost) {}
  /** A conversation that holds the visitor. */
  get open(): boolean { return this.held; }

  async converse(who: Voice | readonly Voice[], script: (d: Dialog) => Promise<void>): Promise<boolean> {
    this.stop(); const all = Array.isArray(who) ? (who as readonly Voice[]) : [who as Voice], first = all[0], me = ++this.turn, p = this.host.position, h = sound(first.head()), last = { x: h?.x ?? 0, y: h?.y ?? 0, z: h?.z ?? 0 }, check = () => { if (me !== this.turn || !this.held) throw LEFT; };
    this.held = true; this.voice = first; this.from.x = p.x; this.from.z = p.z; this.from.d = h ? Math.hypot(h.x - p.x, h.z - p.z) : 0; for (const { actor: a } of all) if (a) { void a.goTo(a.position.x, a.position.z); /* stands still */ a.face('player'); }
    this.host.player.hold?.(true, () => this.leave()); if (h) this.host.player.attend?.(() => { const t = this.spot && this.host.now() < this.until ? this.spot : sound(this.voice?.head()); if (t) { last.x = t.x; last.y = t.y; last.z = t.z; } return last; });
    const wait = (line: Text, choices: readonly Answer[], by = first) => { check(); this.show(by, line, choices, false); return new Promise<number>((ok, no) => { this.ok = ok; this.no = no; }); };
    let whole = false; try { await script({ say: async (l, by) => { await wait(l, [], by); }, ask: (l, c, by) => wait(l, c.slice(0, 4), by), bye: (l, by = first) => { check(); this.release(); this.remark(by, l); } }); whole = true; } catch (e) { if (e !== LEFT) console.warn('talk', e); }
    if (me === this.turn && this.held) { this.release(); this.clear(); } return whole;
  }
  /** The eyes go over to something that is spoken of, and back to the speaker. If the visitor has taken the view meanwhile, it stays theirs. */
  glance(at: Spot3, s: number): void { if (!this.held || this.host.calm() || !sound(at)) return; this.spot = at; this.until = this.host.now() + s; }
  /** One line in passing, by somebody the visitor has just dealt with. Never into a conversation. */
  remark(v: Voice, l: Text): void { if (this.held) return; this.show(v, l, [], true); this.tail = seconds(l, this.host.lang()); }
  /** The interface: an answer, or "go on" with 0. The key that opened the talk must not answer its first line as well. */
  choose(i: number): void {
    if (!this.view || this.host.now() - this.at < 0.12) return; const c = this.view.choices; if (c.length && (i < 0 || i >= c.length)) return;
    if (this.held) { const f = this.ok; this.ok = this.no = null; f?.(i); } else if (this.tail > 0) this.fade();
  }
  /** The visitor walked away. */
  leave(): void { if (!this.held) return; const f = this.no; this.ok = this.no = null; this.release(); this.clear(); this.turn++; f?.(LEFT); }
  /** Silence, at once. */
  stop(): void { this.leave(); this.fade(); }

  update(dt: number, playing: boolean): void {
    if (this.held) { const p = this.host.position, h = sound(this.voice?.head()), d = h ? Math.hypot(h.x - p.x, h.z - p.z) : Math.hypot(p.x - this.from.x, p.z - this.from.z); if (d > (h ? Math.max(3.6, this.from.d + 1.4) : 3)) this.leave(); return; }
    if (playing && this.tail > 0 && (this.tail -= dt) <= 0) this.fade();
  }
  private show(v: Voice, line: Text, choices: readonly Answer[], aside: boolean): void {
    this.voice = v; this.at = this.host.now(); this.view = { id: ++this.n, who: v.name, ...(v.role ? { role: v.role } : {}), line, choices: choices as TalkView['choices'], at: () => sound(v.head()), ...(aside ? { aside: true } : {}) }; v.actor?.speak(seconds(line, this.host.lang()) - 1.3); this.host.changed();
  }
  private clear(): void { if (this.view) { this.view = null; this.host.changed(); } }
  private release(): void { this.held = false; this.spot = null; this.host.player.hold?.(false); this.host.player.attend?.(null); }
  private fade(): void { this.tail = 0; this.clear(); }
}

// ---- anybody on campus ----------------------------------------------------------------------------------------------
const T = (en: string, zh: string): Text => ({ en, zh });
export const ROLE: Record<Role, Text> = { student: T('Student', '学生'), faculty: T('Professor', '老师'), staff: T('Staff', '工作人员'), visitor: T('Visitor', '访客') };
type Use = 'greeting' | 'farewell' | 'what' | 'like' | 'talk';
/** data/content/dialogue.json. `use` is the first of its tags that says what the line is for, `place` the one place it belongs to. */
interface Line { id: string; use: Use; place: string | null; /** Goes with it: a laugh, a shrug. */ act: Move | null; tags: readonly string[]; en: string; zh: string }
/** Tags that must hold at that moment. All others name a topic. */
const MOMENT = new Set(['morning', 'noon', 'afternoon', 'evening', 'night', 'day', 'spring', 'summer', 'autumn', 'winter', 'clear', 'partly', 'overcast', 'rain', 'storm', 'fog', 'snow', 'student', 'faculty', 'staff', 'visitor', 'sit', 'lawn', 'walk', 'run', 'phone', 'group']), ROLES = new Set<string>(Object.keys(ROLE));
const WEATHER = /^(morning|noon|afternoon|evening|night|day|spring|summer|autumn|winter|clear|partly|overcast|rain|storm|fog|snow|sit|lawn|walk|run|phone|group)$/;
const line = (id: string, tags: readonly string[], en: string, zh: string): Line => { const place = tags.find((t) => t.startsWith('place:')); const act = tags.find((t) => /^do:(laugh|shrug|nod|shake|wave|clap|cheer|point)$/.test(t)); return { id, use: (['greeting', 'farewell', 'what', 'like'] as const).find((u) => tags.includes(u)) ?? 'talk', place: place ? place.slice(6) : null, act: act ? (act.slice(3) as Move) : null, tags: tags.filter((t) => !/^(greeting|farewell|what|like|(place|do):.*)$/.test(t)), en, zh }; };
/** When there is no file. Small talk only: nothing here is a statement about Emory. */
const PLAIN: Line[] = [
  line('p1', ['greeting'], 'Hi there!', '你好！'), line('p2', ['greeting', 'morning'], 'Good morning!', '早上好！'), line('p3', ['greeting', 'evening'], 'Good evening!', '晚上好！'), line('p4', ['greeting', 'rain', 'do:laugh'], 'Hi! Lovely weather, if you are a duck.', '你好！这天气，鸭子应该很喜欢。'),
  line('p5', ['like'], 'A bench in the sun. One is enough.', '晒得到太阳的长椅，有一张就够了。'), line('p6', ['like'], 'Walking without a plan. You find more that way.', '随便走走，不做计划，反而看到得更多。'), line('p7', ['like'], 'The long way. It has better trees.', '绕远的那条路，树更好看。'), line('p10', ['day'], 'Slow, in the best way. I have nowhere to be.', '慢悠悠的，挺好。今天哪儿都不用赶。'),
  line('p8', ['farewell'], 'See you around!', '回头见！'), line('p9', ['farewell'], 'Enjoy the walk!', '慢慢逛！'),
];
/** Short words that may come again: nobody minds a second "Hi". */
const HELLO = [T('Hi there!', '你好！'), T('Hello!', '你好呀！'), T('Hey!', '嘿！'), T('Oh, hi!', '哎，你好！'), T('Hi! What’s up?', '嗨！怎么啦？')], AGAIN = [T('Back already? Ask away.', '这么快又见面了，问吧。'), T('Yes? What else?', '嗯？还想问什么？'), T('You again! What can I do for you?', '又是你呀！还想知道什么？')];
const GOODBYE = [T('See you around!', '回头见！'), T('Take care!', '慢走啊！'), T('Bye! Have a good one.', '拜拜！玩得开心。'), T('See you!', '再见！'), T('Enjoy your walk!', '慢慢逛！')], OFF = [T('Okay, see you!', '好，那回头见！'), T('Bye then!', '那再见啦！'), T('See you!', '拜拜！')];
const ELSE = [T('Sure, what else?', '好啊，还想问什么？'), T('Of course. Go ahead.', '没问题，问吧。')], SURE = [T('Sure. Where do you want to go?', '好啊，你想去哪儿？'), T('Of course. What are you looking for?', '没问题，你在找什么地方？')], THERE = [T('There you go. You can’t miss it.', '好了，顺着走就能看到。'), T('Good, just follow it. Enjoy the walk!', '好，跟着走就行。慢慢逛！')];

/** What people look for on a campus they do not know. Several places: the nearest answers. `wish`: how likely somebody wants it at that hour. */
interface Want { at: readonly string[]; /** When it is not asked for by its name. */ ask?: Text; /** Said instead of the name, one for each place. */ answer?: readonly Text[]; /** Nobody has to be told what it looks like. */ known?: boolean; wish: number | ((h: number) => number) }
const when = (from: number, to: number, yes: number, no: number) => (h: number): number => (h >= from && h < to ? yes : no);
const WANTS: Want[] = [
  { at: ['cox-hall', 'emory-student-center', 'emory-village'], ask: T('… something to eat?', '……吃饭的地方？'), answer: [T('Cox Hall has a food market.', '考克斯楼有个美食广场。'), T('There is a big dining hall in the Student Center.', '学生中心里有个大食堂。'), T('There are a few restaurants in Emory Village.', '埃默里村有几家餐馆。')], wish: (h) => ((h > 10.5 && h < 14) || (h > 16.5 && h < 20) ? 5 : 3.2) },
  { at: ['depot', 'oxford-road-building'], ask: T('… a coffee?', '……喝咖啡的地方？'), answer: [T('The old train station does coffee.', '老火车站那儿卖咖啡。'), T('There is a coffee shop in the Oxford Road Building.', '牛津路大楼里有家咖啡店。')], wish: when(7, 17, 2.6, 0.8) },
  { at: ['oxford-road-building'], ask: T('… the bookstore?', '……校园书店？'), answer: [T('That is in the Oxford Road Building.', '在牛津路大楼里。')], wish: when(9, 18, 3, 1.2) }, { at: ['oxford-road-building'], ask: T('… the admission office?', '……招生办公室？'), answer: [T('That is in the Oxford Road Building.', '在牛津路大楼里。')], wish: when(8.5, 17, 2.8, 0.8) },
  { at: ['baker-woodland', 'lullwater-entrance'], ask: T('… somewhere green and quiet?', '……清静、有树林的地方？'), answer: [T('Baker Woodland, nothing but trees.', '贝克林地，全是树。'), T('Lullwater. Woods, a meadow and a lake.', '勒尔沃特，有树林、草地，还有湖。')], wish: when(7, 18, 2.9, 0) },
  { at: ['woodruff-circle'], ask: T('… the shuttles?', '……坐校车的地方？'), answer: [T('Most of them stop at Woodruff Circle.', '大部分都停伍德拉夫环岛。')], wish: 2.2 }, { at: ['oxford-road-parking-deck', 'fishburne-parking-deck', 'peavine-parking-lot'], ask: T('… visitor parking?', '……访客停车的地方？'), answer: [T('The deck on Oxford Road takes visitors.', '牛津路停车楼，访客可以停。'), T('The Fishburne deck takes visitors.', '菲什伯恩停车楼，访客可以停。'), T('The Peavine lot takes visitors.', '皮瓦恩停车场，访客可以停。')], wish: 1.8 },
  { at: ['quadrangle'], wish: 3.6 }, { at: ['carlos-museum'], wish: when(10, 17, 3.8, 2) }, { at: ['dooley-statue'], wish: 3.2 }, { at: ['emory-student-center'], wish: 3 }, { at: ['woodruff-library'], wish: 3 }, { at: ['haygood-hopkins-gate'], wish: 2.6 }, { at: ['cox-hall'], ask: T('… the clock tower?', '……钟楼？'), answer: [T('The tower is at Cox Hall.', '钟楼就在考克斯楼。')], known: true, wish: 2.4 }, { at: ['candler-library'], wish: 2.4 },
  { at: ['schwartz-center'], wish: when(16, 21, 2.8, 1.9) }, { at: ['cannon-chapel'], wish: 2 }, { at: ['whisper-chair'], wish: 2 }, { at: ['lullwater-entrance'], wish: when(7, 18, 1.8, 0) }, { at: ['emory-village'], wish: 1.6 }, { at: ['goizueta-business-school'], wish: 1.6 }, { at: ['school-of-medicine'], wish: 1.5 }, { at: ['emory-university-hospital'], wish: 1.5 },
  { at: ['woodruff-pe-center'], wish: 1.4 }, { at: ['math-and-science-center'], wish: 1.3 }, { at: ['rollins-school-of-public-health'], wish: 1.3 }, { at: ['candler-school-of-theology'], wish: 1.2 }, { at: ['gambrell-hall'], wish: 1.2 }, { at: ['atwood-chemistry-center'], wish: 1.1 }, { at: ['school-of-nursing'], wish: 1 },
];
interface Goal { id: string; name: Text; ask: Text; answer?: Text; known?: boolean; x: number; y: number; d: number }
/** What a line is an answer to. Nobody answers "What is it like to study here?" with the weather, so the line is chosen first and then the question that leads to it. */
type Kind = 'like' | 'story' | 'life' | 'day';
/** The first time and the second; after that it is enough. */
const ASKS: Record<Kind, readonly [Text, Text]> = {
  like: [T('What do you like here?', '你喜欢这儿的什么？'), T('What else do you like?', '还喜欢什么？')], story: [T('Any stories about this place?', '这儿有什么故事吗？'), T('Any other stories?', '还有别的故事吗？')],
  life: [T('What is it like to study here?', '在这儿念书是什么感觉？'), T('Tell me more about life here.', '再讲讲这儿的生活吧。')], day: [T('How is your day going?', '今天过得怎么样？'), T('What else is new?', '还有什么新鲜事？')],
};
/** The same question to everybody else: not every one of them studies. */
const LIFE: Partial<Record<Role, Text>> = { faculty: T('What is it like to teach here?', '在这儿教书是什么感觉？'), staff: T('What is it like to work here?', '在这儿工作怎么样？'), visitor: T('What brings you here?', '你怎么会来这儿？') };
/** To the next one in a group, after the first has answered. */
const YOU = [T('And you?', '你呢？'), T('What about you?', '那你呢？')];
/** Metres that a wave needs. */
const ROOM = 2.4;
interface Idea { l: Line; kind: Kind; by: Voice }

/**
 * What happens when the visitor says hello to somebody. Nobody here ever asks for anything: a greeting that fits the moment, then up to four things to ask them, where things
 * are, what stands here, what they like, goodbye. No line is heard twice in a visit. People who stand together take turns.
 */
export class People {
  private lines: Line[] = PLAIN; private said = new Set<string>(); private told = new Map<string, number>(); private shown = new Set<string>(); private met = { id: -1, t: -1e9 }; private spin = 0; /** What the last line of this conversation was about: study, food … */ private topic = ''; private things = new Map<string, Text>();
  constructor(private core: Core) {}
  /** One line about a kind of thing, if the file has it: a blue-light phone, a notice board. */
  thing(kind: string): Text | null { return this.things.get(kind) ?? null; }
  use(raw: unknown): void {
    const l = (Array.isArray(raw) ? raw : (raw as { lines?: unknown } | undefined)?.lines) as Partial<Line>[] | undefined, ok = (l ?? []).filter((x) => x && typeof x.en === 'string' && x.en && !x.tags?.includes('directions')).map((x, i) => line(String(x.id ?? i), Array.isArray(x.tags) ? x.tags.map(String) : [], x.en!, x.zh || x.en!)); for (const x of ok) for (const t of x.tags) if (t.startsWith('thing:')) this.things.set(t.slice(6), x); const say = ok.filter((x) => !x.tags.some((t) => t.startsWith('thing:'))); if (say.some((x) => x.use === 'greeting')) this.lines = say;
  }
  private next(l: readonly Text[]): Text { return l[this.spin++ % l.length]; }

  // ---- what they say --------------------------------------------------------------------------------------------------
  /** All that is true at this moment and that a line may depend on. */
  private moment(role: Role, about: About | null): Set<string> {
    const e = this.core.ctx.env, h = e.hour, s = new Set<string>([role, e.season, e.weather, h < 5 || h >= 20.5 ? 'night' : h < 11 ? 'morning' : h < 13.5 ? 'noon' : h < 17.5 ? 'afternoon' : 'evening']); if (e.night < 0.5) s.add('day'); if (e.weather === 'storm') s.add('rain');
    if (about) { if (about.doing !== 'stand') s.add(about.doing); if (about.phone) s.add('phone'); if (about.with.length > 1) s.add('group'); } return s;
  }
  /** The line that fits this moment and place best and has not been heard yet. What was heard on an earlier visit comes last, and chance has its say, or everybody would say the same. */
  private find(use: Use, now: ReadonlySet<string>, near: readonly string[], fits?: (l: Line) => boolean): Line | null {
    let best: Line | null = null, top = -1;
    for (const l of this.lines) {
      if (l.use !== use || this.said.has(l.id) || (fits && !fits(l))) continue; let s = 1; if (l.place) { const i = near.indexOf(l.place); if (i < 0) continue; s += Math.max(2, 5 - i); }
      for (const t of l.tags) if (MOMENT.has(t)) { if (!now.has(t)) { s = 0; break; } s += ROLES.has(t) ? 0.4 : 1.6; } else if (near.includes(t)) s += 2; if (!s) continue; if (this.core.save.knew(l.id)) s *= 0.15; if (this.topic && l.tags.includes(this.topic)) s *= 0.2; const v = this.core.rnd() ** (1 / s); if (v > top) { top = v; best = l; }
    } return best;
  }
  private tell(l: Line, near: readonly string[]): Line { this.hear(l.id); this.topic = l.tags.find((t) => !MOMENT.has(t) && !near.includes(t)) ?? ''; return l; }
  private pick(use: Use, now: ReadonlySet<string>, near: readonly string[]): Line | null { const l = this.find(use, now, near); return l && this.tell(l, near); }
  /** The weather or the hour, unless it is about their work or about them: that is what life here is like. */
  private kind(l: Line, near: readonly string[]): Kind { const has = (re: RegExp) => l.tags.some((t) => re.test(t)); return l.use === 'like' ? 'like' : l.place || l.tags.some((t) => near.includes(t)) ? 'story' : has(/^(study|life|tradition|visitor)$/) || (has(/^(student|faculty|staff)$/) && !has(WEATHER)) ? 'life' : 'day'; }
  /** What somebody would tell next. In a group the same question goes round before there is a new one; alone, what they like and how they are take turns. */
  private idea(by: Voice, now: ReadonlySet<string>, near: readonly string[], asked: ReadonlyMap<Kind, number>, last: Kind | null, round: boolean): Idea | null {
    const open = (l: Line) => { const k = this.kind(l, near); return (asked.get(k) ?? 0) < (k === 'life' && now.has('visitor') ? 1 : 2); }, same = round && last ? this.find(last === 'like' ? 'like' : 'talk', now, near, (l) => this.kind(l, near) === last) : null, first: Use = last ? (last === 'like' ? 'talk' : 'like') : this.core.rnd() < 0.6 ? 'like' : 'talk';
    const l = same ?? this.find(first, now, near, open) ?? this.find(first === 'like' ? 'talk' : 'like', now, near, open); return l && { l, kind: this.kind(l, near), by };
  }
  private hear(id: string): void { this.said.add(id); this.core.save.hear(id); }
  /** All there is to say about a place, in this order: the lines written for it, or else its summary; then the advice for visitors. */
  private story(id: string): readonly Text[] {
    const p = this.core.places.get(id); if (!p) return []; const own = this.lines.filter((l) => l.use === 'what' && l.place === id), n = spoken(p), s = p.summary.en.charAt(0).toLowerCase() + p.summary.en.slice(1);
    return [...(own.length ? own : [T(/^(The|A|An|Two|One|Once) /.test(p.summary.en) && !p.summary.en.includes(':') ? `That’s ${n.en}: ${s}` : `That’s ${n.en}. ${p.summary.en}`, `那是${/^[A-Za-z]/.test(n.zh) ? ' ' : ''}${n.zh}。${p.summary.zh}`)]), ...(p.visitorTip ? pages(p.visitorTip) : [])];
  }
  private more(id: string): boolean { return (this.told.get(id) ?? 0) < this.story(id).length; }

  // ---- a conversation ---------------------------------------------------------------------------------------------------
  /** E on somebody of the crowd. */
  async with(id: number): Promise<void> {
    const c = this.core, crowd = c.deps.crowd, n = crowd?.nearest?.(c.ctx.player.position, 4), about = crowd?.about?.(id) ?? null, all = [id, ...(about?.with ?? []).filter((i) => i !== id)].slice(0, 3), cast = all.map((i) => crowd?.hire?.(i)).filter((a): a is Actor => !!a); if (!cast.length) { crowd?.startTalk?.(id); return; }
    const stay = ++this.stays, free = (s: number): void => c.later(s, () => { for (const a of cast) if (this.kept.get(a) === stay) a.release(); }); for (const a of cast) this.kept.set(a, stay);
    const role: Role = cast[0].role ?? n?.role ?? 'student', voices = cast.map((a): Voice => { const v = new Vector3(); return { name: ROLE[a.role ?? role], actor: a, head: () => (a.alive ? a.head(v) : null) }; }), near = c.nearPlaces(70).map((p) => p.id), places = c.nearPlaces(70, true), nows = cast.map((a) => this.moment(a.role ?? role, about)), nowOf = (v: Voice) => nows[Math.max(0, voices.indexOf(v))]; this.topic = '';
    const again = this.met.id === id && c.ctx.time.now - this.met.t < 90, hello = again ? this.next(AGAIN) : this.pick('greeting', nows[0], near) ?? this.next(HELLO), asked = new Map<Kind, number>(); let k = 0, by = voices[0], say: Text = hello, subject: string | null = null, idea: Idea | null = null, last: Kind | null = null, round = 0; const turn = (): Voice => (by = voices[++k % voices.length]);
    const whole = await c.speech.converse(voices, async (d) => {
      if (!again) { void c.deps.player?.gesture?.(this.hail(by)); c.later(0.5, () => { if (c.speech.open) void by.actor?.move(c.rnd() < 0.4 ? this.hail(by) : 'nod'); }); }
      for (;;) {
        const menu: (Answer & { go(): Promise<Text | null> | Text | null })[] = [{ text: T('Where is …?', '请问……怎么走？'), go: () => { round = 0; const v = turn(); return this.where(d, v, nowOf(v), near); } }], more = subject !== null && this.more(subject), it = more ? subject : places.find((p) => this.more(p.id))?.id ?? null, then = voices[(k + 1) % voices.length], on = round > 0 && round < voices.length; if (!idea || idea.by !== then || on) idea = this.idea(then, nowOf(then), near, asked, last, on); const tip = idea;
        if (it) menu.push({ text: more ? T('Tell me more.', '再讲讲吧。') : this.question(it), go: () => { round = 0; subject = it; return this.what(turn(), it, more); } });
        if (tip) {
          const n = asked.get(tip.kind) ?? 0, you = on && tip.kind === last, who = cast[voices.indexOf(tip.by)].role ?? role;
          menu.push({ text: you ? YOU[(round - 1) % YOU.length] : n ? ASKS[tip.kind][1] : (tip.kind === 'life' && LIFE[who]) || ASKS[tip.kind][0], go: () => { if (you) round++; else { round = 1; asked.set(tip.kind, n + 1); } last = tip.kind; idea = null; const v = turn(); if (tip.l.place) this.show(v, tip.l.place); return this.tell(tip.l, near); } });
        }
        menu.push({ text: T('Thanks, bye!', '谢谢，再见！'), leave: true, go: () => { d.bye(this.pick('farewell', nowOf(by), near) ?? this.next(GOODBYE), by); return null; } });
        this.perform(say, by, voices); const next = await menu[await d.ask(say, menu.map((m) => ({ text: m.text, ...(m.leave ? { leave: true } : {}) })), by)].go(); if (!next) return; say = next;
      }
    });
    const shows = this.pointing; this.pointing = false; this.met = { id, t: c.ctx.time.now }; if (whole ? shows : c.speech.open || !this.close(by)) { free(shows ? 3.4 : 1.6); return; }
    if (whole) void c.deps.player?.gesture?.(this.hail(by)); else c.speech.remark(by, this.next(OFF)); const after = (n: number): void => { if (this.close(by, ROOM)) { if (n) c.later(0.4, () => after(n - 1)); else free(0); } else if (this.close(by)) { void by.actor?.move('wave'); free(2.4); } else free(0); }; if (this.close(by, ROOM)) void by.actor?.move('nod'); after(4); // he walks off: an arm goes up after him
  }
  /** Which conversation somebody belongs to: whoever is spoken to again at once is not let go by the one before. */
  private kept = new WeakMap<Actor, number>(); private stays = 0;
  /** What the bodies do meanwhile: the gesture that belongs to the line, and those who stand beside look at whoever speaks and laugh along. */
  private perform(say: Text, by: Voice, all: readonly Voice[]): void {
    const c = this.core, act = (say as Partial<Line>).act, me = ++this.scene, soon = (s: number, f: () => void) => c.later(s, () => { if (me === this.scene && c.speech.open) f(); }), punch = seconds(say, c.deps.lang()) * 0.6; by.actor?.face('player'); if (act) soon(act === 'laugh' ? punch : 0.35, () => void by.actor?.move(act));
    for (const o of all) if (o !== by && o.actor) { const h = sound(by.head()); if (h && c.rnd() < 0.7) { o.actor.face({ x: h.x, y: h.y, z: h.z }); soon(1.8 + c.rnd() * 2, () => o.actor?.face('player')); } if (act === 'laugh') soon(punch + 0.25 + c.rnd() * 0.5, () => void o.actor?.move('laugh')); }
  }
  private scene = 0;
  /** Still within earshot: walked off, not carried off by the map. */
  private close(v: Voice, m = 9): boolean { const h = sound(v.head()), p = this.core.ctx.player.position; return !!h && Math.hypot(h.x - p.x, h.z - p.z) < m; }
  /** How one greets: at arm's length a wave would go across the other one's face, there it is a nod. */
  private hail(v: Voice): 'nod' | 'wave' { return this.close(v, ROOM) ? 'nod' : 'wave'; }
  /** An arm still shows the way when the visitor turns to go. */
  private pointing = false;
  private point(by: Voice, x: number, z: number, up: number): Spot3 { const at = { x, y: this.core.floor(x, z) + up, z }; void by.actor?.move('point', at); return at; }
  /** An arm toward a place over there, and a look at it when the visitor is looking elsewhere. */
  private show(by: Voice, id: string): void {
    const c = this.core, m = c.marks.find((q) => q.id === id), p = c.places.get(id), at = c.ctx.player.position, x = m?.x ?? p?.x ?? 0, z = -(m?.y ?? p?.y ?? 0); if ((!m && !p) || c.apart(id, at.x, at.z) < 4) return; const spot = this.point(by, x, z, 5), a = Math.atan2(x - at.x, -(z - at.z)) - c.interact.heading(); if (Math.cos(a) < 0.93) c.speech.glance(spot, 2.4);
  }

  /** Asked about what the visitor sees: "this" when standing at it, "that" when it is over there. */
  private question(id: string): Text {
    const c = this.core, p = c.ctx.player.position, here = c.apart(id, p.x, p.z) < 14, house = c.marks.find((m) => m.id === id)?.kind === 'building'; return house ? (here ? T('What is this building?', '这是什么楼？') : T('What is that building?', '那栋是什么楼？')) : here ? T('What is this place?', '这是什么地方？') : T('What is that over there?', '那边是什么？');
  }
  private what(by: Voice, id: string, on: boolean): Text {
    const l = this.story(id), i = this.told.get(id) ?? 0; this.told.set(id, i + 1); if ('id' in l[i]) this.hear((l[i] as Line).id); if (!on) this.show(by, id); return l[i];
  }

  // ---- "Where is …?" ------------------------------------------------------------------------------------------------------
  /** Good answers to "Where is …?" from here: what people want at this hour and what is not far, nothing where one stands, what was asked before at the end. */
  private goals(): Goal[] {
    const c = this.core, p = c.ctx.player.position, h = c.ctx.env.hour, out: { g: Goal; v: number }[] = [], used = new Set<string>(), going = c.places.get(c.deps.guide?.target?.id ?? '');
    for (const w of WANTS) {
      let g: Goal | null = null, here = false; w.at.forEach((id, i) => { const q = c.places.get(id); if (!q) return; if (c.apart(id, p.x, p.z) < 30) { here = true; return; } const d = Math.hypot(q.x - p.x, -q.y - p.z), n = spoken(q); if (!g || d < g.d) g = { id, name: q.name, ask: w.ask ?? T(`… ${n.en}?`, `……${n.zh}？`), ...(w.answer ? { answer: w.answer[i] } : {}), ...(w.known ? { known: true } : {}), x: q.x, y: q.y, d }; });
      if (g && !here) out.push({ g, v: (typeof w.wish === 'number' ? w.wish : w.wish(h)) - (g as Goal).d * 0.003 - (this.shown.has((g as Goal).ask.en) ? 4 : 0) + c.rnd() * 0.5 });
    } if (going && c.apart(going.id, p.x, p.z) > 30) { const n = spoken(going); out.push({ g: { id: going.id, name: going.name, ask: T(`… ${n.en}?`, `……${n.zh}？`), x: going.x, y: going.y, d: Math.hypot(going.x - p.x, -going.y - p.z) }, v: 9 }); } // on the way already, and unsure
    return out.sort((a, b) => b.v - a.v).map((o) => o.g).filter((g) => !used.has(g.id) && used.add(g.id)).slice(0, 6);
  }
  private async where(d: Dialog, by: Voice, now: ReadonlySet<string>, near: readonly string[]): Promise<Text | null> {
    const all = this.goals(), first = all.slice(0, 3).sort((a, b) => a.d - b.d), rest = all.slice(3).sort((a, b) => a.d - b.d), ask = (l: Goal[], last: Text) => [...l.map((g) => ({ text: g.ask })), { text: last }]; if (!first.length) return T('Your map knows that better than I do.', '还是看看你的地图吧，比我说得清楚。');
    let g: Goal | undefined = first[await d.ask(this.next(SURE), ask(first, rest.length ? T('… somewhere else?', '……别的地方？') : T('Never mind.', '算了，没事。')), by)]; if (!g) { if (!rest.length) return this.next(ELSE); g = rest[await d.ask(T('Tell me, where to?', '那你想去哪儿？'), ask(rest, T('I’ll look at the map.', '我看看地图吧。')), by)]; if (!g) return T('Good idea. It’s all on there.', '也好，上面什么都有。'); }
    return this.way(d, by, g, now, near);
  }
  /** The way as somebody who knows it would tell it, an arm in the true direction. The line on the ground appears only when the visitor wants it. */
  private async way(d: Dialog, by: Voice, g: Goal, now: ReadonlySet<string>, near: readonly string[]): Promise<Text | null> {
    const c = this.core, p = c.ctx.player.position, h = sound(by.head()), door = c.entrance(g.id), end = door ? front(door) : { x: g.x, z: -g.y }, pts = c.route(p.x, p.z, end.x, end.z); this.shown.add(g.ask.en); if (!pts || pts.length < 4) return T('Hmm, I’m not sure myself. Better check the map.', '嗯，这个我也说不准，还是看看地图吧。');
    const e = pts.length, plan = planRoute(pts, c.marks, { goal: { id: g.id, name: g.name, x: pts[e - 2], z: pts[e - 1], cx: door?.x ?? g.x, cz: door?.z ?? -g.y }, streets: c.streets }), facing = h ? (Math.atan2(h.x - p.x, -(h.z - p.z)) * 180) / Math.PI : (c.interact.heading() * 180) / Math.PI;
    const w = tellWay(plan, { facing, seed: Math.floor(c.rnd() * 12), climb: climbs(pts, (x, z) => c.ctx.world.groundHeight(x, z)), ...(g.answer ? { intro: g.answer } : {}) }), l = w.lines, show = () => this.point(by, w.at.x, w.at.z, 1.4), looks = g.known ? undefined : c.extra.get(g.id)?.looks; show();
    // As few keys as possible: everything at once when it is short, else first the direction, then the turns.
    const more = { text: T('One more question …', '再问一个问题……') }, join = (...q: (Text | undefined)[]): Text => { const x = q.filter((y): y is Text => !!y); return T(x.map((y) => y.en).join(' '), x.map((y) => y.zh).join('')); }, fits = (t: Text, k = 1): boolean => t.en.length <= 178 * k && t.zh.length <= 74 * k, find = looks && T(`Look for ${looks.en}.`, `你就找${looks.zh}。`);
    let last = l[0]; if (l.length > 1) { const whole = join(...l), rest = join(l[1], l[2]), full = join(rest, find); if (fits(join(whole, find), 0.85)) last = join(whole, find); else if (fits(whole, 0.85)) last = whole; else { await d.say(l[0], by); show(); last = fits(full) ? full : rest; } }
    if (l.length < 2) { if ((await d.ask(last, [{ text: T('Thanks!', '谢谢！'), leave: true }, more], by)) === 1) return this.next(ELSE); d.bye(this.pick('farewell', now, near) ?? this.next(GOODBYE), by); return null; }
    // What it looks like is a question of its own when it has not been said yet.
    let untold = !!find && !last.en.includes(find.en), k = 0; for (;;) { const l = [{ text: T('Show me the way.', '给我指路吧。'), leave: true }, { text: T('Thanks, I’ll find it.', '谢谢，我自己走。'), leave: true }, ...(untold ? [{ text: T('How will I know it?', '那儿长什么样？') }] : []), more]; k = await d.ask(last, l, by); if (untold && k === 2) { untold = false; last = find!; continue; } if (k === l.length - 1) return this.next(ELSE); break; }
    this.pointing = true; show(); if (k === 0) c.lead({ id: g.id, name: g.name, x: g.x, z: -g.y }); d.bye(k === 0 ? this.next(THERE) : this.pick('farewell', now, near) ?? this.next(GOODBYE), by); return null;
  }
}

/** Two or three sentences at a time: nobody reads a paragraph in the lower third of a screen. */
export function pages(t: Text): Text[] {
  const cut = (s: string, re: RegExp, max: number): string[] => { const out: string[] = []; let b = ''; for (const p of s.match(re) ?? [s]) { if (b && b.length + p.length > max) { out.push(b.trim()); b = ''; } b += p; } if (b.trim()) out.push(b.trim()); return out; }, en = cut(t.en, /[^.!?]+[.!?]+["”’)]*\s*/g, 190), zh = cut(t.zh, /[^。！？]+[。！？]+[”’）]*/g, 80), n = Math.max(en.length, zh.length), fold = (l: string[], sep: string): string[] => { if (l.length === n) return l; const o: string[] = []; for (let i = 0; i < n; i++) o.push(l.slice(Math.floor((i * l.length) / n), Math.max(Math.floor((i * l.length) / n) + 1, Math.floor(((i + 1) * l.length) / n))).join(sep)); return o; };
  const a = fold(en, ' '), b = fold(zh, ''); return a.map((x, i) => T(x, b[i]));
}
