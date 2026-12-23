import * as THREE from 'three';
import type { GameContext, GameSystem, WorldQuery } from '../core/types.ts';
import { HEIGHT, wrap } from '../player/motor.ts';
import type { PlayerSystem } from '../player/player.ts';
import type { Text } from '../ui/host.ts';
import { STEP } from '../world/query.ts';
import type { Usable } from './contracts.ts';
import type { InteractSystem } from './interact.ts';

const UP: Text = { en: 'Go back up', zh: '回到上面' }, DOWN = new THREE.Vector3(0, -1, 0);
/** Metres: a cell of the search and how many there are each way, a storey of it and how many there are. */
const CELL = 0.8, N = 192, HIGH = 2.2, STOREYS = 16;
/** After so many cells the place is as good as the open campus; so high does he climb, and what he clears with a jump; and the room his body needs. */
const MOST = 9000, CLIMB = 1.28, JUMP = 0.95, BODY = 0.3;
/** Seconds after which he has not found the way himself, although the search believes in one (a gap may be too narrow for him), and the metres he has walked about and stayed within. */
const LONG = 25, WALKED = 20, ROUND = 22;
/** Places he has been at, one every so many metres, and how many of them are kept. */
const EVERY = 2, KEPT = 64;

/**
 * Finds out whether one gets from a place back to where one has been: on foot, by climbing what a visitor can climb, and by going down wherever there is no rail. It looks at a few
 * cells a frame, those nearest to the goal first, so that after an ordinary jump from a wall it is done in a moment, and nobody notices when it takes longer.
 */
export class Flood {
  /** Nothing asked, still looking, he gets back, he is locked in. */ state: 'idle' | 'busy' | 'free' | 'shut' = 'idle'; /** Cells looked at. */ looked = 0;
  private seen = new Uint8Array(0); private at = new Float32Array(0); private heap = new Int32Array(0); private val = new Float32Array(0); private n = 0; private x0 = 0; private y0 = 0; private z0 = 0; private goals: ArrayLike<number> = []; private count = 0;
  private q = new THREE.Vector3(); private m = new THREE.Vector3(); private o = new THREE.Vector3(); private d = new THREE.Vector3();
  constructor(private world: WorldQuery) {}

  /** `goals`: x, y, z of so many places. */
  start(x: number, y: number, z: number, goals: ArrayLike<number>, count: number): void {
    if (!this.at.length) { this.seen = new Uint8Array((N * N * STOREYS) >> 3); this.at = new Float32Array(MOST * 4); this.heap = new Int32Array(MOST); this.val = new Float32Array(MOST); } // made when somebody first falls
    this.seen.fill(0); this.n = this.looked = 0; this.x0 = x - (N * CELL) / 2; this.z0 = z - (N * CELL) / 2; this.y0 = y - (HIGH * STOREYS) / 2; this.goals = goals; this.count = count; this.state = 'busy'; this.q.set(x, y, z); this.add(this.bit(x, y, z), 0);
  }
  private bit(x: number, y: number, z: number): number { const i = Math.floor((x - this.x0) / CELL), j = Math.floor((z - this.z0) / CELL), k = Math.floor((y - this.y0) / HIGH); return i < 0 || j < 0 || k < 0 || i >= N || j >= N || k >= STOREYS ? -1 : (k * N + j) * N + i; }
  private been(b: number): boolean { return (this.seen[b >> 3] & (1 << (b & 7))) !== 0; }
  get locked(): boolean { return this.state === 'shut'; }
  /** Was this place reached? */
  has(x: number, y: number, z: number): boolean { const b = this.bit(x, y, z); return b >= 0 && this.been(b); }
  /** The place in `q` is reached. */
  private add(b: number, gone: number): void {
    if (b < 0) { this.state = 'free'; return; } this.seen[b >> 3] |= 1 << (b & 7); const c = this.looked++, { q, at, goals, heap: h, val: w } = this; if (this.looked >= MOST) { this.state = 'free'; return; } let near = Infinity;
    for (let i = 0; i < this.count; i++) { const dx = goals[i * 3] - q.x, dy = goals[i * 3 + 1] - q.y, dz = goals[i * 3 + 2] - q.z, l = dx * dx + dz * dz; if (l < 1.1 && Math.abs(dy) < 0.8) { this.state = 'free'; return; } if (l < near) near = l; }
    at[c * 4] = q.x; at[c * 4 + 1] = q.y; at[c * 4 + 2] = q.z; at[c * 4 + 3] = gone; const v = Math.sqrt(near) + 0.3 * gone; w[c] = v; let i = this.n++; while (i) { const p = (i - 1) >> 1; if (w[h[p]] <= v) break; h[i] = h[p]; i = p; } h[i] = c;
  }
  private pop(): number { const { heap: h, val: w } = this, r = h[0], n = --this.n, c = h[n], v = w[c]; let i = 0; for (;;) { let k = 2 * i + 1; if (k >= n) break; if (k + 1 < n && w[h[k + 1]] < w[h[k]]) k++; if (w[h[k]] >= v) break; h[i] = h[k]; i = k; } h[i] = c; return r; }

  /** Goes on from so many places. */
  work(places: number): void {
    const { at } = this;
    for (; places > 0 && this.state === 'busy'; places--) {
      if (!this.n) { this.state = 'shut'; return; } const c = this.pop() * 4, x = at[c], y = at[c + 1], z = at[c + 2], gone = at[c + 3] + CELL, i = Math.floor((x - this.x0) / CELL), j = Math.floor((z - this.z0) / CELL);
      for (let k = 0; k < 4 && this.state === 'busy'; k++) {
        const u = this.x0 + (i + NX[k] + 0.5) * CELL, v = this.z0 + (j + NZ[k] + 0.5) * CELL, b = this.bit(u, y, v); if (b >= 0 && this.been(b)) continue; if (!this.pass(x, y, z, u, v)) continue; const e = this.bit(u, this.q.y, v); if (e < 0 || !this.been(e)) this.add(e, gone);
      }
    }
  }
  /** Does he get from a place to the next cell? Where he then stands is left in `q`: the walls may push him aside a little, for a door is seldom in the middle of a cell. */
  private pass(ax: number, ay: number, az: number, x: number, z: number): boolean {
    const { world: w, q, o, d } = this; let f = w.floorHeight(x, z, ay + CLIMB); const g = w.groundHeight(x, z); if (f > ay + CLIMB || (f - g < 0.3 && w.surfaceAt(x, z) === 'water' && w.surfaceAt(ax, az) !== 'water')) return false; // nobody wades in, but whoever stands in it wades out
    q.set(x, f, z); w.resolveCapsule(q, BODY, HEIGHT); const push = Math.hypot(q.x - x, q.z - z); if (push > 0.5) return false; if (push > 0.02) { const h = w.floorHeight(q.x, q.z, f + STEP); if (Math.abs(h - f) > STEP) return false; f = h; }
    const dx = q.x - ax, dz = q.z - az, l = Math.hypot(dx, dz), y = q.y = f, rise = f - ay; if (l < 0.02) return true; d.set(dx / l, 0, dz / l);
    if (rise > STEP) { if (w.raycast(o.set(ax, f + 0.5, az), d, l)) return false; return rise < 1.1 * l || !!w.raycast(o.set(ax, ay + 0.4, az), d, l + 0.4) || !!w.raycast(o.set(ax, ay + 0.95, az), d, l + 0.4); } // up a ledge, which has a face to hold on to; a bank as steep as that has none
    const t = w.raycast(o.set(ax, ay + 0.5, az), d, l); if (!t) { const m = this.m.set((ax + q.x) / 2, Math.max(ay, y), (az + q.z) / 2), mx = m.x, mz = m.z; w.resolveCapsule(m, BODY, HEIGHT); return Math.hypot(m.x - mx, m.z - mz) < 0.3; }
    if (t.surface === 'wood') return false; if (!w.raycast(o.set(ax, ay + JUMP, az), d, l)) return true; // over a chain or a low rail in one jump
    const far = t.distance + 0.2; if (w.raycast(o.set(ax, ay + CLIMB + 0.5, az), d, l)) return false; const top = w.raycast(o.set(ax + d.x * far, ay + CLIMB + 0.04, az + d.z * far), DOWN, CLIMB); return !!top && top.normal.y > 0.8; // over a low wall, when it is broad enough to stand on
  }
}
const NX = [1, -1, 0, 0], NZ = [0, 0, 1, -1];

/** A wall he has come down: the way back is offered at its foot. */
interface Wall extends Usable { on: boolean; high: number; /** When. */ fell: number; from: THREE.Vector3; heading: number }

/**
 * Nobody is ever locked in. Over the edge of a high wall the visitor only gets by jumping; whoever did and stands at its foot again may go back up, however high it was. And whether there
 * is another way out at all is found out in the background: if not, the way back is offered at every wall of the place. No list of closed yards and parking decks is needed for it,
 * so it stays true when the campus changes. While nothing has happened it only notes, every few steps, where he has been.
 */
export class WayOut implements GameSystem {
  readonly name = 'wayout'; private ctx!: GameContext; /** @internal for the tests */ flood!: Flood; private trail = new Float32Array(KEPT * 3); private put = 0; private count = 0; private goals = new Float32Array(KEPT * 3); private walls: Wall[] = []; private next = 0; private last: Wall | null = null; private t = 0; private still = 0; private pace = 6;
  /** He is in a place without a way out. */ shut = false; /** There is one, but he does not find it. */ lost = false; private now = 0; private gone = 0; private o = new THREE.Vector3(); private d = new THREE.Vector3();
  /** Goes with him while he is locked in. */ private readonly here: Usable;
  constructor(private deps: { player: PlayerSystem; interact: InteractSystem }) {
    const q = (): THREE.Vector3 => this.ctx.player.position, { player } = deps;
    this.here = { get x() { return q().x + Math.sin(player.yaw) * 0.5; }, get y() { return q().y; }, get z() { return q().z - Math.cos(player.yaw) * 0.5; }, reach: 1, weight: -1.5, label: () => (this.last && (this.shut ? this.faces() : this.still > 2.5) ? UP : null), use: () => this.up(this.last!) }; // anything else in reach comes first
  }
  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; this.flood = new Flood(ctx.world); this.pace = ctx.quality.tier === 'mini' ? 3 : 6; const { motor } = this.deps.player, was = motor.onDown; motor.onDown = (a, b) => { was(a, b); this.down(a, b); };
    ctx.events.on('player:teleport', () => { this.open(); this.flood.state = 'idle'; }); // the map, or this very way out: wherever that puts him he is free
  }

  /** He has come down from `a` to `b`, and not by a way he could go back. */
  private down(a: THREE.Vector3, b: THREE.Vector3): void {
    const { world } = this.ctx, l = Math.hypot(a.x - b.x, a.z - b.z), ux = l > 0.1 ? (a.x - b.x) / l : 0, uz = l > 0.1 ? (a.z - b.z) / l : 0; let s = 0; while (s < l && world.floorHeight(b.x + ux * (s + 0.25), b.z + uz * (s + 0.25), a.y + STEP) < b.y + 0.6) s += 0.25; // the foot of the wall
    if (this.last && this.walls[this.next] === this.last && (this.shut || this.flood.state === 'busy')) this.next = (this.next + 1) % 8; let w = this.walls[this.next]; if (!w) { const n: Wall = (w = { x: 0, y: 0, z: 0, reach: 2.3, weight: -0.2, on: false, high: 0, fell: 0, heading: 0, from: new THREE.Vector3(), label: () => (n.on && (n.high < 2.6 || this.shut || this.flood.state === 'busy' || this.now - n.fell > LONG) ? UP : null), use: () => this.up(n) }); this.walls.push(n); }
    this.next = (this.next + 1) % 8; w.x = b.x + ux * s; w.y = b.y; w.z = b.z + uz * s; w.from.copy(a); w.high = a.y - b.y; w.fell = this.now; this.gone = 0; w.heading = l > 0.1 ? Math.atan2(ux, -uz) : wrap(this.deps.player.facingYaw + Math.PI); w.on = true; this.deps.interact.add(w);
    if (!this.shut && this.flood.state !== 'busy') this.last = w; // from there he could still go anywhere
    this.open(); this.goals.set(this.trail); this.flood.start(b.x, b.y, b.z, this.goals, this.count);
  }
  private open(): void { if (this.shut || this.lost) { this.shut = this.lost = false; this.deps.interact.remove(this.here); } }
  private up(w: Wall): void { const { player } = this.deps, { from: a, heading } = w; player.teleport(a.x, a.z, (heading * 180) / Math.PI, a.y); }
  /** Whoever is locked in is asked at the walls, or when he stands and does not know what to do. */
  private faces(): boolean { const p = this.ctx.player.position, yaw = this.deps.player.yaw; return this.still > 2.5 || !!this.ctx.world.raycast(this.o.set(p.x, p.y + 1.2, p.z), this.d.set(Math.sin(yaw), 0, -Math.cos(yaw)), 2.6); }

  update(dt: number): void {
    const { flood, last } = this, p = this.ctx.player, v2 = p.velocity.x * p.velocity.x + p.velocity.z * p.velocity.z; this.now += dt; this.gone += Math.sqrt(v2) * dt; if (flood.state === 'busy') { flood.work(this.pace); if (flood.locked) { this.shut = true; this.deps.interact.add(this.here, true); } }
    this.still = v2 < 0.01 ? this.still + dt : 0; if ((this.t += dt) < 0.25) return; this.t = 0; if (!p.grounded) return; const { x, y, z } = p.position, g = this.trail;
    const lost = !!last && flood.state === 'free' && this.now - last.fell > LONG && this.gone > WALKED && Math.abs(y - last.y) < 1.2 && Math.hypot(x - last.x, z - last.z) < ROUND; if (lost !== this.lost && !this.shut) { this.lost = lost; if (lost) this.deps.interact.add(this.here, true); else this.deps.interact.remove(this.here); }
    if (this.shut || flood.state === 'busy') { if (this.shut && !flood.has(x, y, z) && !flood.has(x + CELL, y, z) && !flood.has(x - CELL, y, z) && !flood.has(x, y, z + CELL) && !flood.has(x, y, z - CELL)) { this.open(); flood.start(x, y, z, this.goals, this.count); } for (let i = 0; i < this.count; i++) if (Math.abs(g[i * 3] - x) < 1 && Math.abs(g[i * 3 + 2] - z) < 1 && Math.abs(g[i * 3 + 1] - y) < 1) { this.open(); flood.state = 'free'; return; } return; } // he has found a way himself
    const k = ((this.put + KEPT - 1) % KEPT) * 3; if (this.count && Math.abs(g[k] - x) + Math.abs(g[k + 2] - z) < EVERY && Math.abs(g[k + 1] - y) < 1) return; const i = this.put * 3; g[i] = x; g[i + 1] = y; g[i + 2] = z; this.put = (this.put + 1) % KEPT; if (this.count < KEPT) this.count++;
  }
}
