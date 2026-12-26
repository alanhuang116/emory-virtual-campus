import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import { lawnPress } from '../world/lawn.ts';
import type { Agent } from './npc.ts';
import { fabric, melt, type DrawList, type MeshSlot } from './people.ts';
import { BAG_SLOT, POSE_WIDTH, ROW_FLOATS, THING_ROWS, THING_TEXELS, type Poses } from './poses.ts';
import { BONE_COUNT } from './data.ts';
import { CHAIRS } from './wheels.ts';

/**
 * What people have with them when they settle down: a blanket on the lawn, the bag beside the bench, a book, a laptop in the lap, something to drink.
 * It lies still, so its place is written only once, and it goes when its people go.  It is drawn with the people, in their draw calls.
 */

/** A plane laid through the ground of a square round x, z: height there, normal, and how far the ground rises above it and falls below it at most (metres). */
export interface Plane { x: number; y: number; z: number; nx: number; ny: number; nz: number; up: number; down: number }
const GRID = 5, H = new Float32Array(GRID * GRID);
/** `r`: half a side of the square. */
export function planeAt(w: WorldQuery, x: number, z: number, r: number): Plane {
  let y = 0, gx = 0, gz = 0, q = 0, up = 0, down = 0; const step = (2 * r) / (GRID - 1);
  for (let i = 0, k = 0; i < GRID; i++) for (let j = 0; j < GRID; j++, k++) { const u = i * step - r, v = j * step - r, h = (H[k] = w.groundHeight(x + u, z + v)); y += h; gx += h * u; gz += h * v; q += u * u; } y /= GRID * GRID; gx /= q; gz /= q;
  for (let i = 0, k = 0; i < GRID; i++) for (let j = 0; j < GRID; j++, k++) { const d = H[k] - y - gx * (i * step - r) - gz * (j * step - r); if (d > up) up = d; else if (-d > down) down = -d; } const ny = 1 / Math.hypot(gx, 1, gz); return { x, y, z, nx: -gx * ny, ny, nz: -gz * ny, up, down };
}
export const heightOn = (p: Plane, x: number, z: number): number => p.y - (p.nx * (x - p.x) + p.nz * (z - p.z)) / p.ny;

/** How somebody has settled: the ground under them (null: a seat), a blanket or bare grass, on which side of them their bag is (1 left, −1 right, 0 no room), and whether there is only room for it behind them. */
export interface Nook { ground: Plane | null; rug: boolean; side: number; back: boolean }
/** The surface of a blanket above the ground. */
export const RUG = 0.016;

type Name = 'rug_a' | 'rug_b' | 'book' | 'books' | 'laptop' | 'bottle' | 'cup' | 'pack' | 'pack_flat' | 'satchel' | 'chair' | 'wheel' | 'caster';
/** Radius; metres at which the levels of detail give way to each other and at which the thing is left out; does it cast a shadow; half sizes of the grass it presses down (0: it stands in the grass); 1 / brightness of its picture; which pictures. */
interface Kind { r: number; lod: readonly [number, number, number, number]; shadow: boolean; press: readonly [number, number] | null; gain: number; layer: 0 | 1 | 2 }
const BAG = [3.6, 11, 32, 110] as const, SMALL = [3.4, 9, 26, 26] as const, WHEELS = [4.2, 12, 34, 120] as const, KINDS: Record<Name, Kind> = {
  rug_a: { r: 1.2, lod: [8, 20, 48, 140], shadow: false, press: [0.62, 0.87], gain: 1 / 0.16, layer: 2 }, rug_b: { r: 1.5, lod: [8, 20, 48, 140], shadow: false, press: [0.95, 0.97], gain: 1 / 0.15, layer: 2 },
  book: { r: 0.25, lod: [5, 13, 26, 26], shadow: true, press: [0.15, 0.11], gain: 1 / 0.17, layer: 2 }, books: { r: 0.25, lod: [5, 13, 26, 26], shadow: true, press: [0.11, 0.13], gain: 1 / 0.17, layer: 2 },
  laptop: { r: 0.3, lod: [5, 13, 34, 34], shadow: true, press: null, gain: 1 / 0.42, layer: 2 }, bottle: { r: 0.25, lod: SMALL, shadow: true, press: null, gain: 1 / 0.2, layer: 2 }, cup: { r: 0.2, lod: SMALL, shadow: true, press: null, gain: 0, layer: 2 },
  pack: { r: 0.35, lod: BAG, shadow: true, press: null, gain: 0, layer: 0 }, pack_flat: { r: 0.4, lod: BAG, shadow: true, press: null, gain: 0, layer: 0 }, satchel: { r: 0.4, lod: BAG, shadow: true, press: null, gain: 0, layer: 1 },
  chair: { r: 0.85, lod: WHEELS, shadow: true, press: null, gain: 1 / 0.42, layer: 2 }, wheel: { r: 0.4, lod: WHEELS, shadow: true, press: null, gain: 0, layer: 2 }, caster: { r: 0.2, lod: WHEELS, shadow: true, press: null, gain: 0, layer: 2 },
};
/** Colours of the frame; the parts of a chair, and what hangs on its back. */
const FRAMES = ['#1c3a78', '#8a1f24', '#1d1e21', '#6a7076', '#22604c', '#3b2f63', '#1d1e21'], PARTS: readonly Name[] = ['chair', 'wheel', 'wheel', 'caster', 'caster', 'pack'];
const RUGS = ['#7a2c2c', '#2f4a63', '#41603f', '#8d6c3c', '#5d4d68', '#47626b', '#74706a', '#a0463a'], BOOKS = ['#8c2f2f', '#27496d', '#3b6b57', '#b0702e', '#5c4a7d', '#3c3c42', '#a88b2e'], BOTTLES = ['#3c6e8f', '#8fa6a0', '#2b2d33', '#b4593f', '#d8d6cf', '#557a4c', '#a4455e'], METAL = ['#b9bcc0', '#b9bcc0', '#77797e', '#cfc0b4'];
/** Where a book or laptop is, seen from whoever uses it (tools/characters/poses.py): height, distance and tilt of its lower edge. Lying: in front of the elbows; cross-legged: in the lap. */
const OPEN = { read: { m: [0.012, 0.93, 0], f: [0.012, 0.815, 0] }, crossread: { m: [0.2125, 0.251, 0.6], f: [0.2125, 0.251, 0.6] }, crosstype: { m: [0.198, 0.222, 0], f: [0.198, 0.222, 0] } } as const;

/** Metres. */
const CLOSE = 9;
const NOBODY: Agent[] = [], UP = new THREE.Vector3(0, 1, 0), LEFT = new THREE.Vector3(1, 0, 0);
class Thing {
  on = false; name: Name = 'book'; kind = KINDS.book; x = 0; y = 0; z = 0; /** Of the blanket. */ yaw = 0; /** Whose it is; several people share a blanket. */ by = NOBODY; stays: number[] = []; /** In somebody's lap or hands. */ lap = false; pressed = false; fade = 1; shade = 0; /** Moves with whoever drives the chair it belongs to. */ rolls = false;
  constructor(readonly row: number, readonly texel: number) {}
}
const PER_ROW = Math.floor(POSE_WIDTH / THING_TEXELS);

export class Things {
  /** Meshes in the store of the people and in that of the near versions; null while they are loading. */ light: MeshSlot | null = null; fine: MeshSlot | null = null; readonly stats = { on: 0, drawn: 0 }; /** Something lies close enough to the lens for the finer pictures. */ near = false;
  private all: Thing[] = []; private data: Float32Array; private lo = THING_ROWS; private hi = -1; private q = new THREE.Quaternion(); private r = new THREE.Quaternion(); private c = new THREE.Color(); private v = new THREE.Vector3(); private s = new THREE.Sphere(); private changed = false; private seed = 1;
  constructor(private poses: Poses, private world: () => WorldQuery) { this.data = poses.nums.subarray(poses.people * ROW_FLOATS); for (let r = 0; r < THING_ROWS; r++) for (let i = 0; i < PER_ROW; i++) { const t = new Thing(r, i * THING_TEXELS); this.all.push(t); if (r === THING_ROWS - 1) { t.rolls = true; if (i < CHAIRS * PARTS.length) { t.name = PARTS[i % PARTS.length]; t.kind = KINDS[t.name]; this.rolling.push(t); } } } }
  /** The last row belongs to what moves. */ private rolling: Thing[] = []; private slot = 0; private who: (Agent | null)[] = Array.from({ length: CHAIRS }, () => null); private stay: number[] = [];
  private place = (part: number, q: ArrayLike<number>, x: number, y: number, z: number): void => { const t = this.rolling[this.slot * PARTS.length + part], o = (t.row * POSE_WIDTH + t.texel) * 4, d = this.data; d[o] = q[0]; d[o + 1] = q[1]; d[o + 2] = q[2]; d[o + 3] = q[3]; d[o + 4] = t.x = x; d[o + 5] = t.y = y; d[o + 6] = t.z = z; t.on = true; };
  /** Every frame: where the chairs of these people are. */
  chairs(l: readonly (Agent | null)[], eye: THREE.Vector3): void {
    for (let i = 0; i < CHAIRS; i++) {
      const a = l[i], n = PARTS.length, L = this.rolling; if (!a?.chair || !a.dressed || !this.light?.parts.chair) { if (this.who[i]) { this.who[i] = null; for (let k = 0; k < n; k++) L[i * n + k].on = false; } continue; }
      this.slot = i; if (this.who[i] !== a || this.stay[i] !== a.stay) { this.who[i] = a; this.stay[i] = a.stay; this.seed = (a.mood * 2e9) | 0; this.paint(L[i * n], FRAMES); for (let k = 1; k < 5; k++) { const t = L[i * n + k]; this.data.fill(0, (t.row * POSE_WIDTH + t.texel + 2) * 4, (t.row * POSE_WIDTH + t.texel + 3) * 4); } this.laden(a, L[i * n + 5]); a.posed = -1e9; }
      if (a.unseen > 0 && a.dist > 30) continue; const s = Math.sin(a.yaw), c = Math.cos(a.yaw); a.chair.parts(a.x, a.y, a.z, a.yaw, a.tiltX * c - a.tiltZ * s, a.tiltX * s + a.tiltZ * c, this.place); if (a.bag) a.chair.hang(a.x, a.y, a.z, this.place); else L[i * n + 5].on = false; const near = (a.x - eye.x) ** 2 + (a.z - eye.z) ** 2, gone = near < 9 ? Math.max(1 - a.shade, melt(Math.hypot(a.x - eye.x, a.z - eye.z, Math.max(0, eye.y - a.y - 1.35)))) : 1 - a.shade; for (let k = 0; k < n; k++) L[i * n + k].shade = 1 - gone; this.touch(L[i * n]);
    }
  }
  /** The backpack in the colour of its owner. */
  private laden(a: Agent, t: Thing): void { const o = (t.row * POSE_WIDTH + t.texel + 2) * 4, s = a.row * ROW_FLOATS + (BONE_COUNT + BAG_SLOT) * 4; for (let i = 0; i < 4; i++) this.data[o + i] = this.poses.nums[s + i]; }

  /** Random numbers that belong to one person, so that the same person puts the same things down again. */
  private rnd = (): number => { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  private pick = <T>(l: readonly T[]): T => l[Math.floor(this.rnd() * l.length)];

  /** The meshes are there: from now on things are seen, and the grass lies flat under them. */
  begin(m: MeshSlot | null): void { this.light = m; this.changed = true; }

  // ---- putting things down ----------------------------------------------------------------------------------------------------------------------
  private add(name: Name, by: Agent[], x: number, y: number, z: number, p: { nx: number; ny: number; nz: number } | null, yaw: number, tilt = 0): Thing | null {
    const t = this.all.find((q) => !q.on && !q.rolls); if (!t) return null; t.on = true; t.name = name; t.kind = KINDS[name]; t.x = x; t.y = y; t.z = z; t.yaw = yaw; t.by = by; t.stays = by.map((a) => a.stay); t.lap = false; t.pressed = false; t.fade = 1; t.shade = 0;
    const q = this.q.setFromAxisAngle(UP, yaw), o = (t.row * POSE_WIDTH + t.texel) * 4, d = this.data; if (tilt) q.multiply(this.r.setFromAxisAngle(LEFT, -tilt)); if (p) q.premultiply(this.r.set(p.nz, 0, -p.nx, 1 + p.ny).normalize());
    d[o] = q.x; d[o + 1] = q.y; d[o + 2] = q.z; d[o + 3] = q.w; d[o + 4] = x; d[o + 5] = y; d[o + 6] = z; d.fill(0, o + 7, o + 12); this.touch(t); return t;
  }
  private touch(t: Thing): void { this.lo = Math.min(this.lo, t.row); this.hi = Math.max(this.hi, t.row); }
  /** In a colour, every time a slightly different one. */
  private paint(t: Thing | null, colours: readonly string[], cloth = false): Thing | null {
    if (!t) return t; const c = this.c.setStyle(this.pick(colours), THREE.SRGBColorSpace), l = 0.82 + this.rnd() * 0.36; c.multiplyScalar(l); if (cloth) fabric(c); const o = (t.row * POSE_WIDTH + t.texel + 2) * 4, d = this.data; d[o] = c.r; d[o + 1] = c.g; d[o + 2] = c.b; d[o + 3] = t.kind.gain; return t;
  }
  /** A blanket for these people. `yaw`: which way its length points. */
  rug(big: boolean, by: Agent[], p: Plane, x: number, z: number, yaw: number): void { if (!by.length) return; this.seed = (by[0].mood * 1e9) | 0; const t = this.paint(this.add(big ? 'rug_b' : 'rug_a', by, x, heightOn(p, x, z), z, p, yaw + (this.rnd() < 0.5 ? Math.PI : 0)), RUGS, true); if (t) this.changed = true; }

  /** Somebody has settled (or somebody else has taken their place): everything that is theirs alone. */
  furnish(a: Agent, clips: Record<'read' | 'cross' | 'crossread' | 'crosstype' | 'prone' | 'lawn', unknown>): void {
    this.clear(a); const n = a.nook; if (!n || !a.dressed) return; this.seed = (a.mood * 2e9) | 0; const g = n.ground, by = [a], k = a.scale, cy = Math.cos(a.yaw), sy = Math.sin(a.yaw), lift = n.rug ? RUG : 0, w = this.world();
    /** In front of them (z), at their left (x). */
    const put = (name: Name, x: number, z: number, turn: number, up = 0, tilt = 0): Thing | null => { const px = a.x + (cy * x + sy * z) * k, pz = a.z + (cy * z - sy * x) * k; return this.add(name, by, px, g ? heightOn(g, px, pz) + lift + up * k : w.floorHeight(px, pz, a.y + 0.5) + up, pz, g, a.yaw + turn, tilt); };
    const bag = (x: number, z: number, turn: number, flat: number): void => { if (!a.bag || !n.side) return; const t = put(a.bag === 'messenger' ? 'satchel' : this.rnd() < flat ? 'pack_flat' : 'pack', x * n.side, z, turn); if (!t) return; const o = (t.row * POSE_WIDTH + t.texel + 2) * 4, s = a.row * ROW_FLOATS + (BONE_COUNT + BAG_SLOT) * 4; for (let i = 0; i < 4; i++) this.data[o + i] = this.poses.nums[s + i]; };
    if (!g) { bag(a.seat?.kind === 'chair' ? 0.47 : 0.43, a.seat?.kind === 'chair' ? 0.06 : 0.34, Math.PI + (this.rnd() - 0.5) * 0.9, 0); return; }   // on the ground beside the shins

    const lying = a.b === clips.read || a.b === clips.prone, back = a.b === clips.lawn, free = -n.side || 1; let much = a.bag ? 1 : 0; if (n.rug) much++;
    const at = a.b === clips.read ? OPEN.read : a.b === clips.crossread ? OPEN.crossread : a.b === clips.crosstype ? OPEN.crosstype : null;
    if (at) { const [y, z, tilt] = at[a.gender], t = put(at === OPEN.crosstype ? 'laptop' : 'book', 0, z, at === OPEN.read ? (this.rnd() - 0.5) * 0.12 : 0, y, tilt); this.paint(t, at === OPEN.crosstype ? METAL : BOOKS); if (t) { t.lap = at !== OPEN.read; if (!t.lap && !n.rug) this.changed = true; } much++; }
    if (lying) bag(0.47, 0.22 + this.rnd() * 0.3, this.rnd() * 6.28, 0.45); else if (n.back) bag(back ? 0.56 : 0.30, back ? -0.24 : -0.47, Math.PI + (this.rnd() - 0.5) * 1.6, 0.25); else bag(back ? 0.6 : 0.55, back ? 0.02 : -0.02 + this.rnd() * 0.14, this.rnd() * 6.28, 0.4);
    if (!back && (this.rnd() < (at === OPEN.crosstype ? 0.5 : 0.24) || !much)) { const t = put('books', free * (lying ? 0.42 : 0.53), lying ? 0.62 : 0.2 + this.rnd() * 0.12, (this.rnd() - 0.5) * 1.3); this.paint(t, BOOKS); if (t && !n.rug) this.changed = true; much++; }
    const q = this.rnd(); if (q < 0.34 || !much) { const cup = q < 0.12; this.paint(put(cup ? 'cup' : 'bottle', free * (lying ? 0.36 : 0.47), lying ? 0.92 : back ? 0.14 : -0.06, this.rnd() * 6.28), cup ? METAL : BOTTLES); }
  }
  /** Everything that is theirs alone goes at once. */
  clear(a: Agent): void { for (const t of this.all) if (t.on && t.by.length === 1 && t.by[0] === a && !t.name.startsWith('rug')) this.drop(t); }
  private drop(t: Thing): void { t.on = false; t.by = NOBODY; if (t.kind.press) this.changed = true; }

  // ---- every frame ------------------------------------------------------------------------------------------------------------------------------
  update(dt: number, eye: THREE.Vector3): void {
    let n = 0; this.near = false; for (const t of this.all) {
      if (!t.on) continue; if (t.rolls) { n++; if (this.fine && (t.x - eye.x) ** 2 + (t.z - eye.z) ** 2 < CLOSE * CLOSE) this.near = true; continue; } let here = false, stays = false, shade = 0; for (let i = 0; i < t.by.length; i++) { const a = t.by[i]; if (!a.alive || a.stay !== t.stays[i]) continue; here = true; shade = Math.max(shade, a.shade); if ((a.mode === 'lawn' || a.mode === 'sit') && !(a.rising && (t.lap || a.bt > (t.kind.r > 1 ? 0.8 : 0.55)))) stays = true; }
      if (!here) { this.drop(t); continue; } t.fade += (stays ? dt : -dt) * 2.2; if (t.fade > 1) t.fade = 1; else if (t.fade <= 0) { this.drop(t); continue; } t.shade = shade * t.fade; n++; if (this.fine && (t.x - eye.x) ** 2 + (t.z - eye.z) ** 2 < CLOSE * CLOSE) this.near = true;
    }
    this.stats.on = n; if (this.hi >= this.lo) { this.poses.send(this.poses.people + this.lo, this.hi - this.lo + 1); this.lo = THING_ROWS; this.hi = -1; } if (this.changed && this.light) this.press();
  }
  /** What others have laid on the lawn: x, z, turn, half width, half length. */ private extra: number[][] = [];
  lay(l: number[][]): void { this.extra = l; this.changed = true; }
  /** Tells the grass where it lies flat. */
  private press(): void {
    this.changed = false; const P = lawnPress, d = P.at; P.count = 0; for (const t of this.all) { if (!t.on || !t.kind.press || t.lap || P.count * 5 + 5 > d.length) continue; if (t.kind.r < 1 && t.by[0].nook?.rug) continue; const o = P.count++ * 5, [w, l] = t.kind.press, mid = t.name === 'book' ? l : 0; d[o] = t.x + Math.sin(t.yaw) * mid; d[o + 1] = t.z + Math.cos(t.yaw) * mid; d[o + 2] = t.yaw; d[o + 3] = w; d[o + 4] = l; } for (const e of this.extra) if (P.count * 5 + 5 <= d.length) d.set(e, P.count++ * 5); P.version++;
  }
  /** `near`: the finer pictures, for whatever lies within a few steps of the lens; null: there are none. Layers: backpack, shoulder bag, things. */
  draw(far: DrawList, near: DrawList | null, cam: THREE.Frustum, eye: THREE.Vector3, zoom: number, layers: readonly number[]): void {
    const L = this.light, F = this.fine; let n = 0; if (L) for (const t of this.all) {
      if (!t.on || t.shade < 0.02) continue; const k = t.kind, d = Math.hypot(t.x - eye.x, t.y - eye.y, t.z - eye.z) * zoom; if (d > k.lod[3]) continue; this.s.center.set(t.x, t.y + 0.1, t.z); this.s.radius = k.r; if (!cam.intersectsSphere(this.s)) continue;
      const l = d < k.lod[0] ? 0 : d < k.lod[1] ? 1 : d < k.lod[2] ? 2 : 3, close = near !== null && F !== null && d < CLOSE, r = (close ? F! : L).parts[t.name]?.[l].opaque; if (!r || !r[1]) continue; (close ? near! : far).push(r, this.poses.people + t.row, layers[k.layer], 1 - t.shade, 1 + t.texel); n++;
    } this.stats.drawn = n;
  }
  /** `reach`: metres from the visitor up to which this cascade needs them. */
  cast(l: DrawList, cam: THREE.Frustum, x: number, z: number, reach: number, lod: number, layers: readonly number[]): void {
    const L = this.light; if (L) for (const t of this.all) { if (!t.on || !t.kind.shadow || t.shade < 0.5 || (t.x - x) ** 2 + (t.z - z) ** 2 > (t.kind.layer < 2 || t.rolls ? reach * reach : Math.min(reach, 14) ** 2)) continue; this.s.center.set(t.x, t.y + 0.1, t.z); this.s.radius = t.kind.r; if (!cam.intersectsSphere(this.s)) continue; const r = L.parts[t.name]?.[lod].opaque; if (r && r[1]) l.push(r, this.poses.people + t.row, layers[t.kind.layer], 0, 1 + t.texel); }
  }
  dispose(): void { if (lawnPress.count) { lawnPress.count = 0; lawnPress.version++; } }
}
