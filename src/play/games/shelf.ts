import { part } from '../../core/line.ts';
import type { GameContext, GameSystem } from '../../core/types.ts';
import type { Text } from '../../ui/host.ts';
import type { Activity, Game, Pane, PinMap } from '../contracts.ts';
import type { Pastime } from '../play.ts';
import type { GameDeps, Toy } from './kit.ts';

type Id = Activity['id'];
/** One of the games as it stands on the shelf: what it is called, how a best result is said, and where the rest of it is. */
interface Entry { id: Id; /** Finished and tried on every kind of device. Until then only the tools see it (`?test`). */ ready?: true; icon: string; name: Text; line: Text; /** How the best result so far is told; `Save.beat` keeps it under the same id. */ best?(v: number): Text; load(): Promise<{ default: new (d: GameDeps) => Toy }>; /** Something of it stands on campus, and it has to be there when he comes near: world units. */ near?: { x: number; z: number; r: number } }
const T = (en: string, zh: string): Text => ({ en, zh });

const LIST: readonly Entry[] = [
  { id: 'guess', ready: true, icon: 'guess', name: T('Where am I?', '校园猜猜看'), line: T('You stand somewhere on campus. Look round, walk about, then put a pin on the map.', '你被放到校园的某个角落。四处看看、走一走，再到地图上插针。'), best: (v) => T(`Best: ${v.toLocaleString('en-US')} points`, `最高 ${v.toLocaleString('en-US')} 分`), load: () => part(() => import('./guess.ts')) },
  { id: 'darts', ready: true, icon: 'dart', name: T('Darts', '投飞镖'), line: T('Three rounds of three darts. Hold to aim, let go to throw.', '三轮，每轮三支。按住瞄准，松开出手。'), best: (v) => T(`Best: ${v} points`, `最高 ${v} 分`), load: () => part(() => import('./darts.ts')) },
  { id: 'trees', ready: true, icon: 'measure', name: T('How tall is this tree?', '测树员'), line: T('Measure real trees with a laser instrument, and compare with what a survey aircraft found.', '用激光测高仪量真实的树，再和航空测绘的结果比一比。'), best: (v) => T(`Best: ${v.toFixed(1)}% off`, `最小误差 ${v.toFixed(1)}%`), load: () => part(() => import('./trees.ts')) },
  { id: 'squirrel', ready: true, icon: 'squirrel', name: T('Squirrel chase', '追松鼠'), line: T('Steal up to a squirrel, then see how long you can keep up with it.', '悄悄靠近一只松鼠，看你能跟上它多久。'), best: (v) => T(`Best: ${v.toFixed(1)} s`, `最久 ${v.toFixed(1)} 秒`), load: () => part(() => import('./squirrel.ts')) },
  { id: 'bubbles', ready: true, icon: 'bubbles', name: T('Soap bubbles', '吹泡泡'), line: T('Dip the wand, blow, and let the wind carry them over the lawn.', '蘸一下泡泡水，轻轻一吹，让风带着它们飘过草坪。'), best: (v) => T(`Best: ${v} in the air`, `最多 ${v} 个同时在空中`), load: () => part(() => import('./bubbles.ts')) },
];

/** Those that are there for everybody; with `?test` the unfinished ones as well. */
const OPEN: readonly Entry[] = new URLSearchParams(location.search).has('test') ? LIST : LIST.filter((e) => e.ready);

/** The games on their shelf. Only what stands on the page of games is here from the beginning; each game comes when he asks for it, or when he comes near to where something of it stands. */
export class Shelf implements GameSystem, Pastime {
  readonly name = 'games'; readonly games: readonly Game[]; /** Those that have come. */ readonly out = new Map<Id, Toy>(); private ctx!: GameContext; private coming = new Map<Id, Promise<Toy | null>>(); private slow = 0; private asked: Id | '' = '';
  constructor(private d: GameDeps) { this.games = OPEN.map((e) => ({ id: e.id, icon: e.icon, name: e.name, line: e.line, get best() { const v = e.best && d.core()?.save.best(e.id); return v === null || v === undefined || !e.best ? null : e.best(v); } })); }
  async init(ctx: GameContext): Promise<void> { this.ctx = ctx; }
  /** What is being played. */ get now(): Toy | null { for (const g of this.out.values()) if (g.on) return g; return null; }

  update(dt: number): void {
    for (const g of this.out.values()) g.update(dt); if ((this.slow -= dt) > 0) return; this.slow = 0.7; const p = this.ctx.player.position; for (const e of OPEN) if (e.near && !this.out.has(e.id) && Math.hypot(p.x - e.near.x, p.z - e.near.z) < e.near.r) void this.fetch(e);
  }
  private fetch(e: Entry): Promise<Toy | null> {
    let q = this.coming.get(e.id); if (!q) this.coming.set(e.id, (q = e.load().then(async (m) => { const g = new m.default(this.d); await g.init(this.ctx); this.out.set(e.id, g); return g; }).catch((x: unknown) => { console.warn(`game ${e.id}`, x); this.coming.delete(e.id); return null; }))); return q;
  }
  start(id: string): boolean {
    const e = OPEN.find((x) => x.id === id); if (!e) return false; const g = this.out.get(e.id); if (g) { if (!g.on) g.begin(); return true; } this.asked = e.id; const wait = setTimeout(() => { if (this.asked === e.id) this.d.tell(T('One moment …', '稍等一下……')); }, 700);
    void this.fetch(e).then((x) => { clearTimeout(wait); if (this.asked !== e.id) return; this.asked = ''; if (x) { if (!x.on && !this.now) x.begin(); } else this.d.tell(T('This could not be loaded. Please try again.', '没有加载成功，请再试一次。')); }); return true;
  }
  activity(): Activity | null { return this.now?.activity() ?? null; }
  quit(): boolean { this.asked = ''; return this.now?.quit() ?? false; }
  storing(): boolean { return !!this.now?.storing; }
  button(id: string, down: boolean): void { this.now?.button(id, down); }
  paint(p: Pane, dt: number): boolean { return this.now?.paint(p, dt) ?? false; }
  pinmap(): PinMap | null { return this.now?.pinmap() ?? null; }
  dispose(): void { for (const g of this.out.values()) g.dispose(); this.out.clear(); }
}
