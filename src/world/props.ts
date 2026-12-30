import * as THREE from 'three';
import { drop, setAnisotropy, slim } from '../core/slim.ts';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import type { PropSpots } from '../play/contracts.ts';
import { Flags } from './flags.ts';
import { HeightGrid, loadTerrain, type TerrainData } from './terrainData.ts';
import { lawnLaid } from './lawn.ts';
import { PropField, type Placed, type PropNode } from './props/field.ts';
import { loadLibrary, stack, type PropLibrary, type PropType } from './props/library.ts';
import { INST } from './props/material.ts';
import { loadPlaces, type Places } from './props/places.ts';
import { makeBicycle, makeDisc, makeShuttle, type CampusShuttle, type CityBicycle } from './props/rides.ts';
import { Traffic, type Obstacle, type OnFoot } from './props/traffic.ts';
import { Wires } from './props/wires.ts';

export interface PropSeat { x: number; y: number; z: number; heading: number; kind: string }
type Bike = ReturnType<PropSpots['bikes']>[number]; type Sight = ReturnType<PropSpots['sights']>[number];
const SQUARE = 1, SLOPE = 2, AUTUMN = 4, ROUND = 8, FAIR = 16, COOL = 32, WARM = 64;
/** A box nobody walks through, in the frame of its model: middle x, bottom, middle z, width, height, depth. */
type Box = [number, number, number, number, number, number];
/** How far a thing reaches from its middle, near the ground. */
const reach = (t: PropType): number => (t.press ? Math.hypot(...t.press) : t.box ? Math.hypot(t.box[0], t.box[2]) / 2 : t.post ? t.post[0] : t.solid?.length ? Math.max(...t.solid.map((q) => Math.hypot(q[0], q[2]) + Math.min(q[3], q[5]) / 2)) : Math.min(0.5, t.hi[0], t.hi[2]));
const boxes = (t: PropType): Box[] => [...((t.solid ?? []) as Box[]), ...(t.box ? [[0, 0, 0, ...t.box] as Box] : []), ...(t.post ? [[0, 0, 0, t.post[0] * 1.8, t.post[1], t.post[0] * 1.8] as Box] : [])];
/** What stands in the way without being part of the campus: a single thing, or number i of the placed ones, at x, y, z, its own x axis along c, s. */
interface Body { node: PropNode | null; i: number; x: number; y: number; z: number; c: number; s: number; boxes: Box[] }
/** Of the placed things, number i and `all` that come and go with it (what lies on a blanket, for one): gone from so much darkness on; the grass it presses down; whether it is away; seconds it should have been away while somebody looked. */
interface Fair { i: number; all: number[]; x: number; z: number; yaw: number; night: number; press: readonly [number, number] | null; away: boolean; late: number }
/** A mat or a blanket that is a single thing, and where it lay in the last picture. */
interface Mat { node: PropNode; press: readonly [number, number]; x: number; z: number; yaw: number; on: boolean }
/** What lies where somebody would sit. */
const LEFT = /^(bag|books|laptop|gymbag)$/, UP = new THREE.Vector3(0, 1, 0);
type Pic = 'signs' | 'detail' | 'cars'; const SLOT = [['uPropSigns', 'signs'], ['uPropCars', 'cars'], ['uPropDetail', 'detail']] as const, rest = (ms: number) => new Promise<void>((ok) => setTimeout(ok, ms));
/** One colour in place of a picture that has not arrived. */
function plain(rgba: number, layers = 0): THREE.Texture { const d = new Uint8Array(new Uint32Array(Math.max(1, layers)).fill(rgba).buffer), t = layers ? new THREE.DataArrayTexture(d, 1, 1, layers) : new THREE.DataTexture(d, 1, 1); t.needsUpdate = true; return t; }
/** Length of the panels that are walls to a walking person: [from x, to x, bottom, top]. */
const PANEL: Record<string, [number, number, number, number]> = { fence_tennis: [0, 3.05, 0, 3], fence_sub: [0, 3.05, 0, 2.4], fence_low: [0, 3.05, 0, 1.22], fence_screen: [0, 3.05, 0, 1.22], fence_tgate: [0, 1.17, 0, 3], fence_tgateb: [1.16, 2.33, 0, 3], fence_picket: [0, 2.44, 0, 1.1], rail: [0, 1.5, 0, 0.93], chain: [-1.3, 1.3, 0.2, 0.8] };

/** Street furniture, signs, works of art, parked and moving cars. Everything is drawn by a handful of instanced calls (see props/field.ts). */
export class PropSystem implements GameSystem, PropSpots {
  readonly name = 'props'; private ctx!: GameContext; private lib!: PropLibrary; private places!: Places; private ground!: TerrainData; field!: PropField; traffic!: Traffic; private wires!: Wires; private flags: Flags | null = null; /** Everything placed, as objects: only while somebody works with it (`things`). */ private items: Placed[] | null = null;
  private seasonal: [number, number][] = []; private leaves = -1; private fair: Fair[] | null = null; private firm: Body[] = []; private mats: Mat[] = []; private look = 0; private dark = 0; private fresh = 0; private bikeList: Bike[] = []; private sightList: Sight[] = []; private size = new THREE.Vector2(); private q!: QualitySettings; private age = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, mini = ctx.quality.tier === 'mini', [lib, places, ground] = await Promise.all([loadLibrary(a, 0), loadPlaces(a), loadTerrain(a), mini ? null : this.paint(true)]);
    this.lib = lib; this.places = places; this.ground = ground; const f = (this.field = new PropField(lib, ctx.scene)), u = f.uniforms; u.uPropDetail.value = this.art.detail ?? plain(0x80808080, 6); u.uPropSigns.value = this.art.signs ?? plain(0); u.uPropCars.value = this.art.cars ?? plain(0x00ffffff, 2);
    f.set(this.things()); this.wires = new Wires(places, (x, z) => ground.height(x, z), u.uPropView); f.group.add(this.wires.mesh); this.traffic = new Traffic(ctx, f, lib, places, (x, z) => ground.height(x, z));
    const poles = this.placed('flagpole'), stiff = (away: boolean): void => { for (const t of ['flag_us', 'flag_blue']) { const k = places.types.indexOf(t); for (let i = 0; i < places.n; i++) if (places.type[i] === k) f.hide(i, away); } }; if (poles.length) { this.flags = new Flags(ctx, poles, u.uPropView, () => stiff(false)); f.group.add(this.flags.group); stiff(true); } // the flags of the library are boards that sway: only for want of better ones
    this.season(); this.index(); this.setQuality(ctx.quality); ctx.events.on('env:changed', () => { this.season(); this.outside(true); this.fresh = 2; }); ctx.events.on('player:teleport', () => { this.traffic.reset(); this.outside(true); }); // everybody has taken what he needs of the lanes and wires
    const T = this.traffic, cars = T.push.bind(T); T.push = (p, r) => { const a = cars(p, r), b = this.push(p, r); return a || b; }; // whoever keeps out of the cars keeps out of what stands there for a while
    const p = this.places as Partial<Places>; delete p.road; delete p.lane; delete p.lanelift; delete p.wire;
  }

  private art: Partial<Record<Pic, THREE.Texture>> = {}; private sharp = new Set<Pic>(); private busy = false;
  private get fine(): boolean { const t = (this.q ?? this.ctx.quality).tier; return t !== 'mini' && t !== 'low'; }
  private get steep(): number { return Math.max(1, Math.min(8, (this.q ?? this.ctx.quality).anisotropy * 2)); }
  /** Small devices keep nothing of a picture in memory once the graphics card has it; the others still put its largest level on top. */
  private async half(n: Pic): Promise<THREE.Texture> { const t = await this.ctx.assets.texture(`props/${n}.ktx2`, n === 'detail' ? { repeat: true } : undefined); t.anisotropy = this.steep; return this.fine ? t : slim(t); }
  /** The three pictures at half size: all at once behind the loading view, or one after the other while the visitor walks. */
  private async paint(together: boolean): Promise<void> {
    if (together) { await Promise.all(SLOT.map(async ([, n]) => { this.art[n] = await this.half(n); })); return; }
    for (const [slot, n] of SLOT) if (!this.art[n]) { const t = await this.half(n), u = this.field.uniforms, old = u[slot].value as THREE.Texture; this.ctx.renderer.initTexture(t); u[slot].value = this.art[n] = t; old.dispose(); await rest(120); }
  }
  /** The start only needs coarse models, those near its place, and pictures of half the size. The rest comes while the visitor already walks, one file after another; small devices do without the closest models and the largest level of the pictures. */
  private async refine(goal: 1 | 2): Promise<void> {
    this.busy = true; const u = this.field.uniforms, r = this.ctx.renderer;
    try { await this.paint(false); } catch (e) { console.warn('props: pictures are missing', e); }
    try { await this.lib.rest(goal); } catch (e) { console.warn('props: the finer models are missing', e); }
    for (const [slot, n] of SLOT) if (this.art[n] && !this.sharp.has(n)) try {
      const had = this.art[n]!; if (goal < 2) { if ((had.mipmaps?.[0] as { data?: unknown } | undefined)?.data) { r.initTexture(had); drop(had); } continue; } // the visitor has chosen a smaller tier meanwhile
      const low = await this.ctx.assets.whole(had), t = stack(await this.ctx.assets.texture(`props/${n}_top.ktx2`), low); t.anisotropy = this.steep; r.initTexture(t); u[slot].value = this.art[n] = t; this.sharp.add(n); had.dispose(); await rest(200); // one upload per moment
    } catch (e) { console.warn(`props: ${n} stays at half size`, e); }
    this.busy = false; this.done = goal;
  }
  /** 0 as at the start, 1 what every device gets, 2 everything. */ private done = 0;

  private things(): Placed[] { return (this.items ??= this.build()); }
  private build(): Placed[] {
    const p = this.places, n = p.n, rect = p.texts.map((t) => Math.max(0, this.lib.rects.indexOf(t || 'blank'))), type = p.types.map((t) => this.lib.index.get(t) ?? -1), out: Placed[] = [], { core, outer } = this.ground, fair: Fair[] | null = this.fair ? null : (this.fair = []); this.seasonal = [];
    // `up` counts from the plain grid; the ground adds its steps to `core.height` some time during the start
    const plain = (x: number, z: number) => (core.contains(x, z) ? HeightGrid.prototype.height.call(core, x, z) : outer.height(x, z));
    for (let i = 0; i < n; i++) {
      const x = p.x[i] / 100, z = p.z[i] / 100, y = plain(x, z) + p.up[i] / 1000, heading = (p.heading[i] / 65535) * 360, h = (heading * Math.PI) / 180, fl = p.flags[i]; let tilt: [number, number] | undefined;
      if (fl & SQUARE) { const gx = (plain(x + 0.6, z) - plain(x - 0.6, z)) / 1.2, gz = (plain(x, z + 0.6) - plain(x, z - 0.6)) / 1.2, c = Math.cos(h), s = Math.sin(h), cap = (v: number) => Math.max(-0.35, Math.min(0.35, v)); tilt = [cap(gx * c + gz * s), cap(-gx * s + gz * c)]; } else if (fl & SLOPE) tilt = [p.slope[i] / 10000, p.slope2[i] / 10000];
      if (fl & (AUTUMN | COOL | WARM)) this.seasonal.push([i, fl]);
      if (fl & FAIR && fair) { const t = this.lib.types[Math.max(0, type[p.type[i]])], b = boxes(t); fair.push({ i, all: [i], x, z, yaw: -h, night: 0.12 + 0.5 * ((i * 0.618034) % 1), press: t.press ?? null, away: false, late: 0 }); if (b.length) this.firm.push({ node: null, i, x, y, z, c: Math.cos(h), s: Math.sin(h), boxes: b }); }
      out.push({ type: Math.max(0, type[p.type[i]]), x, y, z, heading, sx: p.sx[i] / 1000, sy: p.sy[i] / 1000, tilt, round: (fl & ROUND) > 0, roof: p.up[i] > 3000 && !!this.lib.types[Math.max(0, type[p.type[i]])].car, color: (p.color[i] << 16) | (p.color[n + i] << 8) | p.color[2 * n + i], bits: p.bits[i] | (tilt ? INST.TILT : 0), a: rect[p.a[i]], b: rect[p.b[i]] });
    }
    if (fair) { const lead = fair.filter((f) => f.press); this.fair = fair.filter((f) => { const l = f.press ? undefined : lead.find((q) => Math.hypot(q.x - f.x, q.z - f.z) < 1.9); l?.all.push(f.i); return !l; }); }
    return out;
  }
  /** Leaf piles lie about in autumn only; pansies stand in the bowls from winter to spring, larger plants from summer to autumn. */
  private season(): void { const s = this.ctx.env.season, now = s === 'autumn' ? AUTUMN | WARM : s === 'summer' ? WARM : COOL; if (now === this.leaves) return; this.leaves = now; for (const [i, when] of this.seasonal) this.field.hide(i, !(when & now)); }
  /** Blankets, laptops, the coffee cart: nobody leaves them out in the rain, in snow or at night, and no blanket lies on wet or wintry grass. They come and go where nobody looks; `now`: the visitor has changed the weather, the hour or the place, and everything changes at once. */
  private outside(now: boolean): void {
    const e = this.ctx.env, wet = e.weather === 'rain' || e.weather === 'storm' || e.weather === 'snow' || e.rain > 0.05 || e.snowfall > 0.05 || e.snowCover > 0.1; let laid = false;
    for (const f of this.fair ?? []) {
      const k = f.away ? -0.04 : 0.04, away = wet || e.night > f.night + k || (!!f.press && (e.season === 'winter' || e.wetness > 0.3 + k)); if (away === f.away) { f.late = 0; continue; }
      if (!now && this.field.sees(f.i) && !(wet && away && (f.late += 0.5) > 20)) continue; f.away = away; f.late = 0; for (const i of f.all) this.field.hide(i, away); if (f.press) laid = true;
    }
    if (laid) this.press();
  }
  /** Tells the grass which mats and blankets lie on it. */
  private press(): void {
    const L = lawnLaid, d = L.at; let n = 0; const put = (x: number, z: number, yaw: number, [w, l]: readonly [number, number]): void => { if (n + 5 > d.length) return; d[n++] = x; d[n++] = z; d[n++] = yaw; d[n++] = w; d[n++] = l; };
    for (const m of this.mats) if (m.on) put(m.x, m.z, m.yaw, m.press); for (const f of this.fair ?? []) if (f.press && !f.away) put(f.x, f.z, f.yaw, f.press); L.count = n / 5; L.version++;
  }
  /** Mats that somebody has laid down, picked up or moved since the last picture. */
  private laid(): void {
    let news = false; for (const m of this.mats) {
      const e = m.node.matrixWorld.elements, x = e[12], z = e[14], yaw = Math.atan2(e[8], e[10]), shown = m.node.shown; if (shown === m.on && (!shown || (Math.abs(x - m.x) + Math.abs(z - m.z) < 0.01 && Math.abs(yaw - m.yaw) < 0.01))) continue;
      const on = shown && Math.abs(e[13] - this.ctx.world.groundHeight(x, z)) < 0.12; if (on || m.on) news = true; m.on = on; m.x = x; m.z = z; m.yaw = yaw;
    }
    if (news) this.press();
  }

  private index(): void {
    const p = this.places, bike = p.types.indexOf('bike'); const deg = (i: number) => (p.heading[i] / 65535) * 360, items = this.things();
    for (let i = 0; i < p.n; i++) if (p.type[i] === bike) { const t = items[i], f = this.field; this.bikeList.push({ x: t.x, y: t.y, z: t.z, heading: t.heading, colour: t.color ?? 0xffffff, take: () => f.hide(i, true), put: () => f.hide(i, false) }); }
    for (const s of p.sights) { const t = items[s.i]; this.sightList.push({ id: s.id, kind: s.kind, x: t.x, y: t.y, z: t.z, heading: deg(s.i), height: this.lib.types[t.type].hi[1] * (t.sy ?? 1) }); }
  }

  setQuality(q: QualitySettings): void { this.q = q; for (const t of Object.values(this.art)) setAnisotropy(this.ctx.renderer, t, this.steep); this.field.setQuality(q); this.traffic.setQuality(q.tier); this.flags?.setQuality(q); this.wires.mesh.visible = q.tier !== 'low' && q.tier !== 'mini'; }
  update(dt: number): void {
    const { camera, renderer } = this.ctx; if (this.age < 3) this.age += dt; else if (!this.busy && this.done < (this.fine ? 2 : 1)) { this.items = null; void this.refine(this.fine ? 2 : 1); } renderer.getDrawingBufferSize(this.size); camera.updateMatrixWorld(); this.traffic.update(dt); this.flags?.update(dt); this.field.update(camera, this.ctx.gaze ?? (this.ctx.player.position.lengthSq() > 0 ? this.ctx.player.position : camera.position), this.size.y, !!this.ctx.gaze);
    if (this.mats.length) this.laid(); if ((this.look -= dt) < 0) { const n = this.ctx.env.night; this.look = 0.5; this.outside(this.age < 3 || this.fresh-- > 0 || Math.abs(n - this.dark) > 0.04); this.dark = n; }
  }

  // ---- what others ask -------------------------------------------------------------------------------------------------------------
  /** Those who are about on foot. The cars stop for them, and they learn from `traffic.crossings` when they may cross. */
  setPeople(f: OnFoot | null): void { this.traffic.meet(f); }
  /** Things on the street the traffic must wait for. The array is read live. */
  setObstacles(list: Obstacle[]): void { this.traffic.obstacles = list; }

  seats(): PropSeat[] {
    const o: PropSeat[] = [], left = this.things().filter((t) => LEFT.test(this.lib.types[t.type].n)); for (const t of this.things()) { const k = this.lib.types[t.type]; if (!k.seats) continue; const h = (t.heading * Math.PI) / 180, c = Math.cos(h), s = Math.sin(h), sx = t.sx ?? 1, sy = t.sy ?? 1; for (const [x, y, z, d] of k.seats) { const p: PropSeat = { x: t.x + (c * x - s * z) * sx, y: t.y + y * sy, z: t.z + (s * x + c * z) * sx, heading: (t.heading + d) % 360, kind: k.seat ?? 'bench' }; if (!left.some((q) => Math.abs(q.y - p.y) < 0.1 && Math.hypot(q.x - p.x, q.z - p.z) < 0.3)) o.push(p); } }
    return o;
  }

  /** Posts [x, z, radius, bottom, top, …] and a triangle soup of boxes and panels. */
  colliders(): { posts: Float32Array; pos: Float32Array; idx: Uint32Array } {
    const posts: number[] = [], pos: number[] = [], idx: number[] = [];
    const box = (t: Placed, x: number, y: number, z: number, w: number, h: number, d: number) => {
      const a = (t.heading * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a), sx = t.sx ?? 1, sy = t.sy ?? 1, b = pos.length / 3; for (const v of [0, 1]) for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const lx = (x + (i * w) / 2) * sx, lz = (z + (k * d) / 2) * sx; pos.push(t.x + c * lx - s * lz, t.y + (y + v * h) * sy - (v ? 0 : 0.2) + (t.tilt ? t.tilt[0] * lx + t.tilt[1] * lz : 0), t.z + s * lx + c * lz); }
      for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; idx.push(b + i, b + j, b + 4 + j, b + i, b + 4 + j, b + 4 + i); } idx.push(b + 4, b + 5, b + 6, b + 4, b + 6, b + 7);
    };
    const F = this.places.flags, all = this.things(); for (let i = 0; i < all.length; i++) {
      const t = all[i]; if (F[i] & FAIR) continue; const k = this.lib.types[t.type], e = PANEL[k.n], sx = t.sx ?? 1, sy = t.sy ?? 1; if (k.post) posts.push(t.x, t.z, k.post[0] * sx, t.y - 0.5, t.y + k.post[1] * sy); if (k.box) box(t, 0, 0, 0, ...k.box); for (const q of k.solid ?? []) box(t, ...q);
      if (e) { const a = (t.heading * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a), b = pos.length / 3, sl = t.tilt?.[0] ?? 0; for (const [x, y] of [[e[0], e[2]], [e[1], e[2]], [e[1], e[3]], [e[0], e[3]]]) pos.push(t.x + c * x * sx, t.y + y * sy + sl * x * sx, t.z + s * x * sx); idx.push(b, b + 1, b + 2, b, b + 2, b + 3); }
    }
    return { posts: new Float32Array(posts), pos: new Float32Array(pos), idx: new Uint32Array(idx) };
  }

  /** Where the placed things of a type are, and whether they are out at the moment: whoever sells coffee stands at the cart only while it is there. */
  placed(type: string): { x: number; y: number; z: number; heading: number; readonly out: boolean }[] {
    const p = this.places, k = p.types.indexOf(type), o: ReturnType<PropSystem['placed']> = [], f = this.field, kept = this.items; if (k < 0) return o; const all = this.things();
    for (let i = 0; i < p.n; i++) if (p.type[i] === k) { const { x, y, z, heading } = all[i]; o.push({ x, y, z, heading, get out() { return !f.isHidden(i); } }); } this.items = kept; return o;
  }
  /** What lies on the ground until it rains or gets dark, a blanket with all that is on it, a cooler, the coffee carts: x, z and how far it reaches from there. Nobody else settles down on it. */
  about(): [number, number, number][] {
    const p = this.places, size = (i: number): number => reach(this.lib.types[Math.max(0, this.lib.index.get(p.types[p.type[i]]) ?? -1)]) * (p.sx[i] / 1000);
    return (this.fair ?? []).filter((f) => p.up[f.i] < 300).map((f) => [f.x, f.z, f.all.reduce((r, i) => Math.max(r, Math.hypot(p.x[i] / 100 - f.x, p.z[i] / 100 - f.z) + size(i)), 0)]);
  }
  /** Does nothing that is placed stand or lie within r metres of x, z? Blankets and whatever is away at the moment count as well. For who looks for a lawn to play on. */
  clear(x: number, z: number, r: number): boolean {
    const p = this.places; for (let i = 0; i < p.n; i++) { const d = Math.hypot(p.x[i] / 100 - x, p.z[i] / 100 - z); if (d < r + 6 && d < r + reach(this.lib.types[Math.max(0, this.lib.index.get(p.types[p.type[i]]) ?? -1)]) * (p.sx[i] / 1000)) return false; } return true;
  }

  bikes(): readonly Bike[] { return this.bikeList; }
  sights(): readonly Sight[] { return this.sightList; }
  bicycle(colour: number): CityBicycle { return makeBicycle(this.field, colour); }
  shuttle(): CampusShuttle { return makeShuttle(this.field, (x, z) => this.ground.height(x, z)); }
  disc(): THREE.Object3D { return makeDisc(this.field); }
  /**
   * Any model of the library as a scene object, for things people carry or that a task needs: 'books', 'cup', 'bag', 'umbrella', … It is seen as long as it hangs in the scene and is `visible`; `release` it when it is no longer needed.
   * `solid`: while it is seen, the visitor walks and rides round it. The grass lies flat under mats and blankets by itself.
   */
  thing(type: string, colour = 0xffffff, solid = false): THREE.Object3D {
    const node = this.field.node(type, colour), t = this.lib.types[node.kind], b = solid ? boxes(t) : []; if (b.length) this.firm.push({ node, i: -1, x: 0, y: 0, z: 0, c: 1, s: 0, boxes: b }); if (t.press) this.mats.push({ node, press: t.press, x: 0, z: 0, yaw: 0, on: false }); return node;
  }
  /** Give the slot of a `thing`, bicycle or shuttle back. */
  release(o: THREE.Object3D): void {
    o.removeFromParent(); this.field.release(o); const gone = new Set<unknown>(); o.traverse((c) => { gone.add(c); }); this.firm = this.firm.filter((f) => !gone.has(f.node)); const m = this.mats.filter((q) => !gone.has(q.node)); if (m.length === this.mats.length) return; this.mats = m; this.press();
  }
  /**
   * Puts a `thing` down at x, z, its front to `heading` (degrees, 0 north, 90 east). What is lower than a metre lies as the ground does and does not sink into it; a table, a tent or an easel stands upright, on the lowest place under it.
   * `up`: metres above that, such as the radius of a ball. `from`: a height just above the floor of a terrace or a bridge; without it the ground counts.
   */
  lay<T extends THREE.Object3D>(o: T, x: number, z: number, heading = 0, up = 0, from?: number): T {
    const w = this.ctx.world, t = this.lib.types[(o as unknown as PropNode).kind], h = (heading * Math.PI) / 180, c = Math.cos(h), s = Math.sin(h), at = (u: number, v: number): number => { const X = x + c * u - s * v, Z = z + s * u + c * v; return from === undefined ? w.groundHeight(X, Z) : w.floorHeight(X, Z, from); };
    const b = t.press ?? (t.box ? [t.box[0] / 2, t.box[2] / 2] : [Math.min(0.6, Math.max(-t.lo[0], t.hi[0])), Math.min(0.6, Math.max(-t.lo[2], t.hi[2]))]), post = t.solid?.[0], [a, l] = post && !t.box ? [Math.abs(post[0]), Math.abs(post[2])] : b, P: [number, number, number][] = []; let y = 0, gu = 0, gv = 0, uu = 0, vv = 0, low = 1e9;
    for (let i = -2; i <= 2; i++) for (let k = -2; k <= 2; k++) { const u = (i * a) / 2, v = (k * l) / 2, q = at(u, v); P.push([u, v, q]); y += q / 25; gu += q * u; gv += q * v; uu += u * u; vv += v * v; low = Math.min(low, q); }
    o.rotation.set(0, -h, 0); if (t.hi[1] - t.lo[1] > 1) { o.position.set(x, low + up, z); return o; }
    const cap = (g: number): number => Math.max(-0.35, Math.min(0.35, g)); gu = cap(gu / uu); gv = cap(gv / vv); let over = 0; for (const [u, v, q] of P) over = Math.max(over, q - y - gu * u - gv * v); if (t.press && from === undefined && w.surfaceAt(x, z) === 'grass') over += 0.01; // the ground is drawn a little rougher than it is asked for
    this.v.set(-(c * gu - s * gv), 1, -(s * gu + c * gv)).normalize(); this.r.setFromUnitVectors(UP, this.v); o.quaternion.premultiply(this.r); o.position.set(x, y + Math.min(0.05, over) + up, z); return o;
  }
  private v = new THREE.Vector3(); private r = new THREE.Quaternion();
  /** Pushes a person or a bicycle out of what `colliders` does not know: things that were made `solid`, and placed ones that go in when it rains. True when one was touched. Mutates `pos`. The game asks for it together with the cars. */
  push(pos: { x: number; y: number; z: number }, radius: number): boolean {
    let hit = false; for (const f of this.firm) {
      let { x, y, z, c, s } = f; if (f.node) { if (!f.node.shown) continue; const e = f.node.matrixWorld.elements, l = Math.hypot(e[0], e[2]) || 1; x = e[12]; y = e[13]; z = e[14]; c = e[0] / l; s = e[2] / l; } else if (this.field.isHidden(f.i)) continue;
      if (Math.abs(pos.x - x) + Math.abs(pos.z - z) > 6) continue; for (const [bx, by, bz, w, h, d] of f.boxes) {
        if (pos.y > y + by + h - 0.05 || pos.y + 1.7 < y + by) continue; const dx = pos.x - x, dz = pos.z - z, u = c * dx + s * dz - bx, v = c * dz - s * dx - bz, a = w / 2 + radius, b = d / 2 + radius; if (Math.abs(u) >= a || Math.abs(v) >= b) continue; hit = true;
        if (a - Math.abs(u) < b - Math.abs(v)) { const k = Math.sign(u || 1) * a - u; pos.x += c * k; pos.z += s * k; } else { const k = Math.sign(v || 1) * b - v; pos.x -= s * k; pos.z += c * k; }
      }
    }
    return hit;
  }
}
