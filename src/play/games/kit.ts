import type * as THREE from 'three';
import type { GameContext, GameEvents, GameSystem } from '../../core/types.ts';
import type { Action } from '../../player/input.ts';
import type { PlayerSystem } from '../../player/player.ts';
import { Glass } from '../../ui/glass.ts';
import type { Text } from '../../ui/host.ts';
import type { PropField } from '../../world/props/field.ts';
import type { Activity, Board, Pane, PinMap, Stage } from '../contracts.ts';
import type { Over } from '../../render/post.ts';
import type { InteractSystem } from '../interact.ts';
import type { Core } from '../play.ts';

/** What a game may use of the campus. Everything beyond `player` and `interact` may be missing; then the game says so and does not begin. */
export interface GameDeps {
  player: PlayerSystem; interact: InteractSystem; /** Who is about: parts for people, and those who look up when something happens near them. */ crowd?: Partial<Stage>;
  /** The things of the campus: parts of the library by name (`tools/props`), each a node whose colour and place are its own. */ props?: { field: PropField; thing(type: string, colour?: number, solid?: boolean): THREE.Object3D; release(o: THREE.Object3D): void };
  /** The systems of the world by name: vegetation, props, terrain, sky, life. */ systems: Readonly<Record<string, unknown>>;
  /** What the parts of the gameplay share: conversations, results, what stays between visits. */ core(): Core | null;
  /** Sets him down somewhere else: the picture goes dark, and when this resolves he sees the new place and everything there stands. `quick`: something covers the picture already. Heading in degrees. */
  go(x: number, z: number, heading: number, y?: number, quick?: boolean): Promise<void>;
  /** One line that goes by itself. */ tell(line: Text): void; /** Photo mode has the lens. */ lent(): boolean; /** Reduced motion. */ calm(): boolean; /** The picture jumps: nothing of the last one holds. */ cut(): void;
  /** Draws something over the finished picture, with the depth of the same frame (src/render/post.ts), or stops doing so. */ over?(o: Over, on: boolean): void;
}

/**
 * What all games have in common. A game is a system of its own in a file of its own, and comes from the net when the visitor asks for it for the first time (shelf.ts).
 * It begins only when he wants it and never asks for anything; it ends when he stops it (G), walks far away, gets on something or is set down elsewhere, and then gives everything back that it has borrowed.
 */
export abstract class Toy implements GameSystem {
  abstract readonly name: Activity['id']; /** It is being played. */ on = false; protected ctx!: GameContext; private off: (() => void)[] = []; private going = false; private act: Activity | null = null; private g: Glass | null = null;
  constructor(protected readonly d: GameDeps) {}

  /** Once, when it has come from the net. */
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const e = ctx.events, stop = (): void => { if (this.on && !this.going) this.quit(true); }; this.off.push(e.on('player:teleport', stop), e.on('ride:on', stop)); this.d.player.keys.onAction((a) => { if (this.on && !this.d.lent()) this.action(a); });
  }
  /** He wants to play, here and now. false: it does not go here, and he has been told why. */ abstract begin(): boolean;
  /** Everything as it was before. `cut`: at once, for he is somewhere else already. */ protected abstract end(cut: boolean): void;
  abstract update(dt: number): void;
  /** Keys that are pressed, not held. Those of the interface (E on what is offered, G, M, Q) have their meaning besides. */ protected action(_a: Action): void {}
  /** One of the thumbs of `shows`, held or let go. */ button(_id: string, _down: boolean): void {}
  /** Over the picture; false: nothing now. */ paint(_p: Pane, _dt: number): boolean { return false; }
  pinmap(): PinMap | null { return null; }

  /** From now on it is being played. */
  protected start(a: Activity): void { this.on = true; this.act = a; this.d.player.busy = this.d.player.patient = true; /* No umbrella. Whoever takes something out of the bag waits until `player.handsFree`. */ }
  /** Stops it from outside or from inside. */
  quit(cut = false): boolean { if (!this.on) return false; this.on = false; this.act = null; this.d.player.busy = this.d.player.patient = false; this.g?.wipe(); this.end(cut); return true; }
  /** He has had enough and is putting everything away. */ get storing(): boolean { return false; }
  /** What the interface shows of it. One object as long as nothing in it changes. */
  activity(): Activity | null { return this.on ? this.act : null; }
  /** Other keys, other buttons, another view. */ protected shows(a: Partial<Activity>): void { if (this.act) this.act = { ...this.act, ...a }; }
  /** Other numbers on the board. The same ones again cost nothing. */
  protected counts(b: Board | undefined): void { const o = this.act?.board; if (!this.act || b === o || (b && o && JSON.stringify(b) === JSON.stringify(o))) return; this.shows({ board: b }); }
  /** Somewhere else, without that being the end of the game. */
  protected async goes(x: number, z: number, heading: number, y?: number, quick?: boolean): Promise<void> { const n = ++this.trips; this.going = true; try { await this.d.go(x, z, heading, y, quick); } finally { if (n === this.trips) this.going = false; /* whoever leaves on the way and begins again at once is on his second way when the first one ends */ } } private trips = 0;
  /** A clean glass to draw on. */
  protected glass(p: Pane): Glass { let g = this.g; if (!g) { g = this.g = new Glass(p.lens); p.put(g.face); } g.begin(p.room); return g; }
  /** Nothing on the glass any more. */ protected wipe(): false { this.g?.wipe(); return false; }
  protected sound(s: GameEvents['play:sound']): void { this.ctx.events.emit('play:sound', s); }
  dispose(): void { this.quit(true); for (const f of this.off) f(); this.g?.face.remove(); }
}
