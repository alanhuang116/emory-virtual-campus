import { part } from '../../core/line.ts';
import { lampLight } from '../../render/bakedLight.ts';
import type { Cartographer } from '../../ui/cartography.ts';
import type { Atlas } from '../../ui/geo.ts';
import type { Text } from '../../ui/host.ts';
import { height } from '../../ui/i18n.ts';
import type { PinJob } from '../../ui/pinmap.ts';
import type { Board, PinMap } from '../contracts.ts';
import type { InteractSystem } from '../interact.ts';
import { Lander } from '../landing.ts';
import { Acting } from './guess/acting.ts';
import { Namer } from './guess/names.ts';
import { Nooks, type Nook } from './guess/places.ts';
import { Toy } from './kit.ts';

const T = (en: string, zh: string): Text => ({ en, zh });
const NAME = T('Where am I?', '校园猜猜看'), OPEN = T('Open the map', '打开地图'), MAP = T('Map', '地图'), STOP = T('Stop playing', '不玩了'), FIRST = T('Look round, walk about. Once you have an idea, open the map.', '四处看看，随便走走。心里有数了，就打开地图。'), PLACE = T('Place', '地点'), POINTS = T('Points', '得分');
const ASK = T('Where are you?', '你在哪里？'), OFF = T('Off by', '相距'), WALKED = T('You walked', '你走了'), NEXT = T('Next place', '下一个地方'), SUM = T('See the total', '看总分');
const TOTAL = T('Total', '总分'), CLOSEST = T('Closest', '最准的一次'), MEAN = T('Off by on average', '平均相距'), AGAIN = T('Five more places', '再来五个地方'), DONE = T('That will do', '就到这里');
/** What is said to the total, from this many points on. */
const WORDS: readonly (readonly [number, Text])[] = [
  [4700, T('You did not need the map to know where you were, only to say so.', '你早就知道自己在哪儿，地图只是用来说一声的。')],
  [3800, T('Few people get lost here less than you do.', '在这里，比你更不容易迷路的人不多。')],
  [2600, T('A good sense of direction. A few corners of campus are still new to you.', '方向感不错，只是校园还有几个角落你没去过。')],
  [1300, T('Some right, some far off. Getting lost is a way of seeing the campus, too.', '有的准，有的远。走错路，也是逛校园的一种办法。')],
  [0, T('Five places seen, none of them where you thought. The campus has more than one corner to show.', '五个地方都看过了，只是都不在你以为的位置。校园比想象的更值得多走走。')],
];

/** Full marks within so many metres, half of them about a hundred metres farther out, nothing beyond so many. */
const EXACT = 12, SOFT = 140, FAR = 800, ROUNDS = 5;
/** The ground of the map is kept ready for so many seconds, and then for the half minute that it always stays (cartography.ts): whoever plays without ever asking for the map does not carry its pictures about. */
const HOLD = 60;
/** Milliseconds: the map does not wait any longer than that for the telephone, and not at all once a single frame takes so long. For in every frame a movement goes on by a twelfth of a second at most: where something else keeps the graphics card busy for a while, the third of a second that it takes would become several seconds. */
const LATE = 550, SLOW = 250;
export const points = (m: number): number => (m <= EXACT ? 1000 : m > FAR ? 0 : Math.round(1000 * Math.exp((EXACT - m) / SOFT)));
/** 4,200. (`toLocaleString` takes a telephone a tenth of a second when it is asked for the first time.) */
const count = (n: number): string => String(n).replace(/\B(?=(\d{3})+$)/g, ','), farther = (m: number): string => height(m).replace(/^\d{4,}/, (n) => count(+n));

/** What he made of one place. */
interface Turn { x: number; y: number; off: number; points: number; walked: number; name: Text; line: Text }
type Usable = NonNullable<InteractSystem['only']>; type Crowd = { stays?(x: number, z: number, r: number): boolean } | undefined;
type Green = { bushes?(x: number, z: number, r: number): number[] } | undefined;

/**
 * He is set down somewhere on campus, looks round and walks about as he likes, then takes out his telephone and puts a pin where he thinks he is. Five places, from easy to hard, a thousand points for each. What counts is where he stands at that moment,
 * so walking on to look for a hint costs nothing. Until he has answered nothing in the interface says where he is (`view: 'blind'`).
 */
export default class Guess extends Toy {
  readonly name = 'guess'; /** Where one can be set down; made with the first game. */ nooks: Nooks | null = null; private names: Namer | null = null; private acts: Acting | null = null;
  /** The places of this game, as far as they have been found; and the search for the rest, a little in every frame. */ places: Nook[] = []; private search: Generator<undefined, void> | null = null; private turns: Turn[] = []; /** Which place it is, 0 … 4. */ private n = 0; /** Changes whenever everything that was going on before is void. */ private run = 0;
  /** On his way to a place; there. */ private step: 'away' | 'here' = 'away'; /** What the map will be wanted for at this place, and whether he is taking it out or has it before him now. */ private map: PinJob | null = null; private lifts = false; /** Since when, and when the last frame was, on the clock on the wall. */ private asked = 0; private beat = 0; private open: PinJob | null = null; /** The next place is being got ready behind the map. */ private ahead: Promise<void> | null = null;
  /** Paints the map. `due`: it has yet to get the ground of it ready; `held`: it has done so, and this timer lets go of it. */ private carto: Cartographer | null = null; private due = false; private held = 0; /** The page with the map, from the net. */ private page: Promise<typeof import('../../ui/pinmap.ts') | null> | null = null; private walked = 0; private px = 0; private pz = 0; /** Nothing here can be used: a bench would be fine, but a door says its name. */ private readonly nothing: Usable = { x: 0, y: 0, z: 0, reach: 0, label: () => null, use: () => undefined };

  begin(): boolean {
    const c = this.d.core(), atlas = c?.deps.atlas as Atlas | null | undefined, { player, systems, interact } = this.d, { world, player: him } = this.ctx; if (!c || !atlas?.paths.length) { this.d.tell(T('The map of the campus did not load, so this game cannot begin.', '校园地图没有加载成功，这个游戏暂时玩不了。')); return false; }
    if (!this.nooks) { const green = systems.vegetation as Green, crowd = this.d.crowd as Crowd; this.nooks = new Nooks(atlas, new Lander(world, () => player.bounds, () => player.rig.crowns, (x, z, r) => green?.bushes?.(x, z, r) ?? [], (x, z, r) => crowd?.stays?.(x, z, r) ?? false), world, () => player.rig.crowns, () => (this.ctx.env.night > 0.5 && lampLight(0, 0) !== null ? lampLight : null)); this.names = new Namer(c, atlas); void this.names.load(); }
    this.page = part(() => import('../../ui/pinmap.ts')).catch(() => null); this.carto = c.deps.carto ?? null; this.due = true; this.keep(); // so that the map is there at once when he asks for it
    c.deps.guide?.stop(); this.run++; this.n = 0; this.places = []; this.turns = []; this.search = this.nooks.five([him.position.x, -him.position.z], this.places); this.step = 'away'; this.map = this.open = this.ahead = null; this.lifts = false;
    this.start({ id: 'guess', view: 'blind', afoot: true, thumbs: [{ id: 'map', icon: 'map', text: MAP, big: true }], hints: [{ key: 'M', text: OPEN }, { key: 'G', text: STOP }] }); player.busy = player.patient = false; /* he needs one hand only, so in the rain he keeps his umbrella */ interact.only = this.nothing; this.board(); void this.go(0, false); return true;
  }
  protected end(cut: boolean): void { const { open } = this; this.run++; this.search = this.map = this.open = this.ahead = null; this.lifts = false; this.step = 'away'; if (this.d.interact.only === this.nothing) this.d.interact.only = null; if (cut) this.acts?.drop(); else this.acts?.away(); open?.over?.(); this.rest(); }
  /** The ground of the map is painted beforehand, a little at a time while he looks round: once for every place, and again when he has closed the map to look round again. Otherwise the first look at it would take a telephone some seconds, and every later one, too, half a minute after the last. */
  private keep(): void { const { carto } = this; if (!this.due || !carto) return; this.due = false; carto.ahead(this.ctx.env.season); this.held = window.setTimeout(() => this.rest(), HOLD * 1000); }
  /** What he does with his body, and the telephone for it. */
  private actor(): Acting { return (this.acts ??= new Acting(this.ctx, this.d.player, this.d.core()!.deps.atlas as Atlas)); }
  /** On his way to the first place the picture is dark: now everything is made that would hold him up when he can see. The map is painted once behind the scenes (pinmap.ts), unless its page is still on its way through a slow line. */
  private dark(run: number): void { const { carto, page } = this, atlas = this.d.core()?.deps.atlas as Atlas | null | undefined; if (!atlas || this.run !== run) return; this.actor(); if (carto) void page?.then((m) => { if (this.run === run && this.step === 'away') void m?.rehearse(atlas, carto); }); }
  /** Nobody has asked for it, or the game is over. While the map is open it is the page that holds the ground. */
  private rest(): void { if (!this.held) return; clearTimeout(this.held); this.held = 0; this.carto?.close(); }

  /** To the place with this number. `quick`: the map covers everything meanwhile. */
  private async go(n: number, quick: boolean): Promise<void> {
    const run = this.run, him = this.ctx.player.position; this.step = 'away'; if (this.nooks!.stale(this.places, n)) { this.places.length = n; this.search = this.nooks!.five([him.x, -him.z], this.places); } while (this.places.length <= n && this.search) { await new Promise((r) => setTimeout(r, 0)); if (run !== this.run) return; if (quick) this.seek(12); } const q = this.places[n]; if (!q) { this.quit(); return; }
    this.n = n; const off = n ? undefined : this.ctx.events.on('player:teleport', () => { off?.(); this.dark(run); }); await this.goes(q.x, -q.y, q.heading, q.up, quick); off?.(); if (run !== this.run) return; this.map = this.job(n); this.walked = 0; this.px = q.x; this.pz = -q.y; this.step = 'here'; this.board(); if (!quick) this.actor().arrives(n, null);
  }
  /** The search for the places goes on for so many milliseconds. */
  private seek(ms: number): void { const s = this.search; if (!s) return; const till = performance.now() + ms; do { if (s.next().done) { this.search = null; return; } } while (performance.now() < till); }
  private board(): void { const sum = this.turns.reduce((s, t) => s + t.points, 0), b: Board = { title: NAME, rows: [{ label: PLACE, value: `${this.n + 1} / ${ROUNDS}` }, { label: POINTS, value: count(sum) }], ...(this.n ? {} : { note: FIRST }) }; this.counts(b); }

  update(dt: number): void {
    this.acts?.update(dt); if (!this.on) return; if (this.search) this.seek(this.step === 'here' ? 1.5 : this.places.length ? 6 : 14); /* the first place is what he waits for */ const p = this.ctx.player.position, d = Math.hypot(p.x - this.px, p.z - this.pz); this.px = p.x; this.pz = p.z; if (this.step === 'here' && d < 1.5) this.walked += d;
    const now = performance.now(), slow = now - this.beat > SLOW || now - this.asked > LATE; this.beat = now; if (this.lifts && (this.acts!.up || slow)) { if (!this.acts!.up) this.acts!.now(); this.lifts = false; this.due = true; clearTimeout(this.held); this.held = 0; this.open = this.map; } else if (!this.open) this.keep();
  }
  override button(id: string, down: boolean): void { if (id === 'map' && down && this.on && this.step === 'here' && !this.lifts && !this.open && !this.d.lent()) { this.lifts = true; this.asked = performance.now(); this.acts!.takes(); } }
  override pinmap(): PinMap | null { return this.open; }

  /** What the map is wanted for, at one place. */
  private job(n: number): PinJob {
    let turn: Turn | null = null; const g = this, run = this.run; return {
      title: ASK, step: [n + 1, ROUNDS], pin: null, from: () => g.acts!.where(),
      answer() { if (turn || !this.pin || g.run !== run) return; const { x, z } = g.ctx.player.position, off = Math.hypot(this.pin.x - x, this.pin.y + z); g.turns.push((turn = { x, y: -z, off, points: points(off), walked: g.walked, ...g.names!.at(x, -z) })); g.board(); },
      shut() { if (g.run === run && g.open === this) { g.open = null; g.acts!.puts(); } },
      ahead: () => (n + 1 < ROUNDS && turn && g.run === run ? (g.ahead ??= g.go(n + 1, true)) : Promise.resolve()),
      get result() {
        if (!turn) return null; const t = turn, last = n + 1 === ROUNDS, sum = g.turns.reduce((s, q) => s + q.points, 0); return { x: t.x, y: t.y, name: t.name, line: t.line, figures: [{ label: OFF, value: farther(t.off) }, { label: POINTS, value: count(t.points) }, ...(t.walked > 8 ? [{ label: WALKED, value: farther(t.walked) }] : [])], sum, off: t.off,
          choices: [{ text: last ? SUM : NEXT, go: () => (last ? g.finish(t) : g.onward(t)) }] };
      },
    };
  }
  /** The map goes away, and there he stands at the next place: the telephone goes back into his pocket, and he thinks of the last one for a moment. */
  private async onward(t: Turn): Promise<void> { const run = this.run; await (this.ahead ??= this.go(this.n + 1, true)); if (run !== this.run) return; this.ahead = this.open = null; this.acts!.arrives(this.n, t.off); }
  /** All five are over: he stays where he is, and everything is as it was before. */
  private finish(t: Turn): void {
    const c = this.d.core(), l = this.turns, total = l.reduce((s, q) => s + q.points, 0), was = c?.save.best('guess') ?? null, best = !!c?.save.beat('guess', total) && was !== null; this.quit(); this.acts!.ends(t.off); const run = this.run;
    c?.later(0.7, () => { if (run === this.run && !this.on) c.show({ name: NAME, line: WORDS.find((w) => total >= w[0])![1], figures: [{ label: TOTAL, value: count(total), best }, { label: CLOSEST, value: farther(Math.min(...l.map((q) => q.off))) }, { label: MEAN, value: farther(l.reduce((s, q) => s + q.off, 0) / l.length) }], choices: [{ text: AGAIN, go: () => { if (!this.on) this.begin(); } }, { text: DONE }] }); });
  }
  override dispose(): void { super.dispose(); this.acts?.dispose(); this.acts = null; }
}
