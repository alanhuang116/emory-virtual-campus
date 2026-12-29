import type { Text } from '../ui/host.ts';
import type { PlayerControl, TalkView } from './contracts.ts';

/** What has come out of a game, and what the visitor may do now. */
export interface Outcome {
  /** Which game, on the blue bar; and beside it, smaller, which round or against whom. */ name: Text; role?: Text;
  line: Text; /** Up to four numbers above the line. */ figures?: TalkView['figures'];
  /** One to four; whoever simply walks off has taken the last one. */ choices: readonly { text: Text; go?(): void }[];
}

/** The result of a game stands where otherwise somebody speaks: the same box, the same keys, the same thumbs. */
export class Results {
  view: TalkView | null = null; /** Below those of the conversations; −1 stands for nothing in the interface. */ private n = -1; private now: Outcome | null = null; private at = 0;
  constructor(private o: { player: Partial<PlayerControl>; now(): number; changed(): void }) {}
  get open(): boolean { return this.view !== null; }
  show(r: Outcome): void {
    const { o } = this; this.now = r; this.at = o.now(); this.view = { id: --this.n, who: r.name, ...(r.role ? { role: r.role } : {}), line: r.line, ...(r.figures ? { figures: r.figures } : {}), choices: r.choices.map((c) => ({ text: c.text })) }; o.player.hold?.(true, () => this.pick(r.choices.length - 1)); o.changed();
  }
  /** The key that ended the game must not answer as well. */
  choose(i: number): void { if (this.now && this.o.now() - this.at > 0.35) this.pick(i); }
  /** Away with it; nothing is chosen. */
  drop(): void { if (!this.view) return; this.view = this.now = null; this.o.player.hold?.(false); this.o.changed(); }
  private pick(i: number): void { const c = this.now?.choices[i]; if (!c) return; this.drop(); c.go?.(); }
}
