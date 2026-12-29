import type * as THREE from 'three';
import type { GameContext, GameSystem } from '../core/types.ts';
import type { Interactable } from '../ui/host.ts';
import type { Usable } from './contracts.ts';

export interface Seat { x: number; y: number; z: number; heading: number; kind?: string }
export type Target = { kind: 'npc'; id: number; distance: number } | { kind: 'seat'; seat: Seat; distance: number } | { kind: 'stand' };
type Found = Target | { kind: 'use'; usable: Usable; distance: number };

/** Metres. Nothing may have a longer reach than one cell, so that nine cells are always enough. */
const CELL = 8, SEAT_REACH = 1.7, NPC_REACH = 2.6;
const key = (x: number, z: number): number => (Math.floor(x / CELL) + 2048) * 4096 + Math.floor(z / CELL) + 2048;

/**
 * Everything the visitor can use registers here, and here it is decided which one thing the prompt is about.
 *
 *     const off = interact.add({ x, y, z, reach: 2.2, weight: 0.1, label: () => ({ en: 'Ride', zh: '骑车' }), use: () => mount(bike) }); … off();
 *
 * `y` is the ground it stands on. A label of null means: not now. Things that move give `true` as second argument and may define x, y, z as getters; they are
 * looked at every time. Things that stand still are found through a grid, so a thousand of them cost nothing; call `moved` after putting one somewhere else.
 */
export class InteractSystem implements GameSystem {
  readonly name = 'interact'; private ctx!: GameContext; private wait = 0;
  private seats: Seat[] = []; private seatCells = new Map<number, Seat[]>(); private cells = new Map<number, Usable[]>(); private home = new Map<Usable, number>(); private movers: Usable[] = [];
  private now: Found | null = null; private since = 0; private item: Interactable | null = null; private itemFor: Found | null = null;
  npcNear: (pos: THREE.Vector3, radius: number) => { id: number; distance: number; x: number; z: number } | null = () => null; /** Somebody who sits: beside a free place on the same bench he counts no more than the place. */ sits: (id: number) => boolean = () => false; seatTaken: (s: Seat) => boolean = () => false; seated: () => boolean = () => false; heading: () => number = () => 0;
  /** What to do with the things that do not bring their own `use`. */
  onSit: (s: Seat) => void = () => undefined; onStand: () => void = () => undefined; onTalk: (id: number) => void = () => undefined;
  /** Nothing is offered while this says so: in a conversation. */
  busy: () => boolean = () => false;
  /** When set, the prompt is about this and nothing else, wherever it is: get off the bicycle, let the shuttle stop. Whoever sets it takes it back. */
  only: Usable | null = null;
  /** The key belongs to a game that offers nothing by name: E blows a bubble there, whatever house stands ahead. */
  get taken(): boolean { return !!this.only && !this.only.label(); }

  async init(ctx: GameContext): Promise<void> { this.ctx = ctx; }

  // ---- the registry -------------------------------------------------------------------------------------------------
  add(u: Usable, moving = false): () => void {
    if (moving) { if (!this.movers.includes(u)) this.movers.push(u); } else { this.remove(u); const k = key(u.x, u.z), l = this.cells.get(k); if (l) l.push(u); else this.cells.set(k, [u]); this.home.set(u, k); } return () => this.remove(u);
  }
  remove(u: Usable): void {
    const m = this.movers.indexOf(u); if (m >= 0) this.movers.splice(m, 1); const k = this.home.get(u); if (k !== undefined) { const l = this.cells.get(k)!, i = l.indexOf(u); if (i >= 0) l.splice(i, 1); if (!l.length) this.cells.delete(k); this.home.delete(u); }
    if (this.now?.kind === 'use' && this.now.usable === u) this.now = null;
  }
  moved(u: Usable): void { if (this.home.has(u) && this.home.get(u) !== key(u.x, u.z)) this.add(u); }
  get size(): number { return this.home.size + this.movers.length; }
  addSeats(s: readonly Seat[]): void { for (const q of s) { this.seats.push(q); const k = key(q.x, q.z), l = this.seatCells.get(k); if (l) l.push(q); else this.seatCells.set(k, [q]); } }
  get allSeats(): readonly Seat[] { return this.seats; }

  // ---- which one ---------------------------------------------------------------------------------------------------
  // The best candidate so far, as plain fields: this runs ten times a second for as long as the game does and must not leave garbage.
  private bs = 0; private bk = 0; private bd = 0; private bSeat: Seat | null = null; private bUse: Usable | null = null; private bId = 0; private kept = false;
  private px = 0; private pz = 0; private fx = 0; private fz = -1;

  /** Lower is better: near, in front of the eyes, important. Whoever is walking has to head straight for a thing: to pass a bench or a person at arm's length is no reason to be
   *  asked about them. Standing still, anything in front will do. What is offered already is let go a little later than it was taken up, so the prompt never flickers. */
  private weigh(x: number, z: number, reach: number, weight: number, own: boolean, beside = 0.6): number {
    const dx = x - this.px, dz = z - this.pz, d = Math.hypot(dx, dz); this.d = d; this.side = Math.abs(dx * this.fz - dz * this.fx); if (d > (own ? reach * 1.12 : reach)) return Infinity; const face = d > 0.3 ? (dx * this.fx + dz * this.fz) / d : 1; if (face < (own ? this.keep : this.need) && d > beside) return Infinity; return d / reach + (1 - face) * 0.35 - weight - (own ? 0.16 : 0);
  }
  private d = 0; /** How far beside the line of sight it is, m. */ private side = 0; /** Cosine between the view and a thing to be offered it and to go on being offered it, and seconds it has to stay the best one: all by the visitor's own speed. */ private need = 0.2; private keep = -0.25; private stay = 0.1; private next: Seat | Usable | number | null = null; private nextT = 0;
  private take(kind: 1 | 2 | 3, s: number, own: boolean, id: number, seat: Seat | null, use: Usable | null): void { if (own) this.kept = true; if (s < this.bs) { this.bs = s; this.bk = kind; this.bd = this.d; this.bId = id; this.bSeat = seat; this.bUse = use; } }
  private tryUse(u: Usable, y: number): void {
    if (Math.abs(u.y - y) > 1.8) return; const own = this.now?.kind === 'use' && this.now.usable === u, s = this.weigh(u.x, u.z, u.reach, u.weight ?? 0, own, u.beside); if (s < Infinity && (own || s < this.bs) && u.label()) this.take(3, s, own, 0, null, u);
  }

  update(dt: number): void { this.wait -= dt; this.since += dt; if (this.wait > 0) return; this.wait = 0.1; this.look(); }
  private look(): void {
    const p = this.ctx.player.position, t = this.now; if (this.busy()) { this.now = null; return; }
    if (this.only) { const o = this.only; if (!(t?.kind === 'use' && t.usable === o)) this.now = { kind: 'use', usable: o, distance: 0 }; return; } if (this.ctx.player.mode === 'ride') { this.now = null; return; }
    if (this.seated()) { if (t?.kind !== 'stand') this.now = STAND; return; }
    const yaw = this.heading(), v = Math.hypot(this.ctx.player.velocity.x, this.ctx.player.velocity.z); this.need = v < 0.5 ? 0.2 : 0.85; this.keep = v < 0.5 ? -0.25 : 0.65; this.stay = v < 0.5 ? 0.1 : v < 2.2 ? 0.3 : 0.5; this.px = p.x; this.pz = p.z; this.fx = Math.sin(yaw); this.fz = -Math.cos(yaw); this.bs = Infinity; this.bk = 0; this.kept = false;
    const n = this.npcNear(p, NPC_REACH); if (n) { const own = t?.kind === 'npc' && t.id === n.id, sits = this.sits(n.id), s = this.weigh(n.x, n.z, NPC_REACH, sits ? 0 : 0.25, own) + (sits ? this.d * (1 / SEAT_REACH - 1 / NPC_REACH) + this.side * 0.5 : 0); /* somebody on a bench is measured like the free place beside him: it counts what one looks at */ if (s < Infinity) this.take(1, s, own, n.id, null, null); }
    const cx = Math.floor(p.x / CELL) + 2048, cz = Math.floor(p.z / CELL) + 2048;
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++) {
      const k = (cx + i) * 4096 + cz + j, l = this.cells.get(k); if (l) for (let q = 0; q < l.length; q++) this.tryUse(l[q], p.y);
      const seats = this.seatCells.get(k); if (seats) for (let q = 0; q < seats.length; q++) { const s = seats[q]; if (Math.abs(s.y - p.y) > 1.4) continue; const own = t?.kind === 'seat' && t.seat === s, v = this.weigh(s.x, s.z, SEAT_REACH, 0, own) + this.side * 0.5; if (v < this.bs && !this.seatTaken(s)) this.take(2, v, own, 0, s, null); }
    }
    for (let q = 0; q < this.movers.length; q++) this.tryUse(this.movers[q], p.y);
    this.settle(t);
  }
  private settle(t: Found | null): void {
    const k = this.bk; if (!k) { this.now = this.next = null; return; }
    if (t && t.kind !== 'stand' && ((k === 1 && t.kind === 'npc' && t.id === this.bId) || (k === 2 && t.kind === 'seat' && t.seat === this.bSeat) || (k === 3 && t.kind === 'use' && t.usable === this.bUse))) { t.distance = this.bd; return; }
    if (t && this.kept && this.since < 0.25) return; // two things side by side: give the eye time to read the first
    const c = k === 1 ? this.bId : k === 2 ? this.bSeat : this.bUse; if (c !== this.next) { this.next = c; this.nextT = 0; } else this.nextT += 0.1; if (this.nextT < this.stay - 0.05) { if (!this.kept) this.now = null; return; } // only what the visitor stays with
    this.since = 0; this.now = k === 1 ? { kind: 'npc', id: this.bId, distance: this.bd } : k === 2 ? { kind: 'seat', seat: this.bSeat!, distance: this.bd } : { kind: 'use', usable: this.bUse!, distance: this.bd };
  }

  /** Seat, person or getting up; null for everything that registered itself, which only `interactable` knows how to use. */
  get target(): Target | null { const t = this.now; return t && t.kind !== 'use' ? t : null; }
  /** The registered thing the prompt is about. */
  get using(): Usable | null { const t = this.now; return t?.kind === 'use' ? t.usable : null; }
  /** For `UIHost.interactable`: the target with its wording and what E does. The same object as long as the target is the same. */
  interactable(): Interactable | null {
    const t = this.now; if (!t) { this.item = this.itemFor = null; return null; }
    if (t !== this.itemFor) { this.itemFor = t; this.item = t.kind === 'stand' ? { kind: 'stand', use: () => this.onStand() } : t.kind === 'seat' ? { kind: 'sit', use: () => this.onSit(t.seat) } : t.kind === 'npc' ? { kind: 'talk', use: () => this.onTalk(t.id) } : { kind: 'use', use: () => { if (t.usable.label()) t.usable.use(); } }; }
    if (t.kind === 'use') { const l = t.usable.label(); if (!l) return null; this.item!.label = l; } return this.item;
  }
  /** Look again at once, after something was used or put away. */
  refresh(): void { this.wait = 0; }
}
const STAND: Found = { kind: 'stand' };
