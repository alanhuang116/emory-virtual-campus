import * as THREE from 'three';
import { drop, setAnisotropy, slim } from '../core/slim.ts';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import type { PropSpots } from '../play/contracts.ts';
import { HeightGrid, loadTerrain, type TerrainData } from './terrainData.ts';
import { PropField, type Placed } from './props/field.ts';
import { loadLibrary, stack, type PropLibrary } from './props/library.ts';
import { INST } from './props/material.ts';
import { loadPlaces, type Places } from './props/places.ts';
import { makeBicycle, makeDisc, makeShuttle, type CampusShuttle, type CityBicycle } from './props/rides.ts';
import { Traffic, type Obstacle, type OnFoot } from './props/traffic.ts';
import { Wires } from './props/wires.ts';

export interface PropSeat { x: number; y: number; z: number; heading: number; kind: string }
type Bike = ReturnType<PropSpots['bikes']>[number]; type Sight = ReturnType<PropSpots['sights']>[number];
const SQUARE = 1, SLOPE = 2, AUTUMN = 4, ROUND = 8;
type Pic = 'signs' | 'detail' | 'cars'; const SLOT = [['uPropSigns', 'signs'], ['uPropCars', 'cars'], ['uPropDetail', 'detail']] as const, rest = (ms: number) => new Promise<void>((ok) => setTimeout(ok, ms));
/** One colour in place of a picture that has not arrived. */
function plain(rgba: number, layers = 0): THREE.Texture { const d = new Uint8Array(new Uint32Array(Math.max(1, layers)).fill(rgba).buffer), t = layers ? new THREE.DataArrayTexture(d, 1, 1, layers) : new THREE.DataTexture(d, 1, 1); t.needsUpdate = true; return t; }
/** Length of the panels that are walls to a walking person: [from x, to x, bottom, top]. */
const PANEL: Record<string, [number, number, number, number]> = { fence_tennis: [0, 3.05, 0, 3], fence_sub: [0, 3.05, 0, 2.4], fence_low: [0, 3.05, 0, 1.22], fence_screen: [0, 3.05, 0, 1.22], fence_tgate: [0, 1.17, 0, 3], fence_tgateb: [1.16, 2.33, 0, 3], fence_picket: [0, 2.44, 0, 1.1], rail: [0, 1.5, 0, 0.93], chain: [-1.3, 1.3, 0.2, 0.8] };

/** Street furniture, signs, works of art, parked and moving cars. Everything is drawn by a handful of instanced calls (see props/field.ts). */
export class PropSystem implements GameSystem, PropSpots {
  readonly name = 'props'; private ctx!: GameContext; private lib!: PropLibrary; private places!: Places; private ground!: TerrainData; field!: PropField; traffic!: Traffic; private wires!: Wires; /** Everything placed, as objects: only while somebody works with it (`things`). */ private items: Placed[] | null = null;
  private autumn: number[] = []; private leaves = false; private bikeList: Bike[] = []; private sightList: Sight[] = []; private size = new THREE.Vector2(); private q!: QualitySettings; private age = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, mini = ctx.quality.tier === 'mini', [lib, places, ground] = await Promise.all([loadLibrary(a, 0), loadPlaces(a), loadTerrain(a), mini ? null : this.paint(true)]);
    this.lib = lib; this.places = places; this.ground = ground; const f = (this.field = new PropField(lib, ctx.scene)), u = f.uniforms; u.uPropDetail.value = this.art.detail ?? plain(0x80808080, 6); u.uPropSigns.value = this.art.signs ?? plain(0); u.uPropCars.value = this.art.cars ?? plain(0x00ffffff, 2);
    f.set(this.things()); this.wires = new Wires(places, (x, z) => ground.height(x, z), u.uPropView); f.group.add(this.wires.mesh); this.traffic = new Traffic(ctx, f, lib, places, (x, z) => ground.height(x, z));
    this.leaves = true; this.season(); this.index(); this.setQuality(ctx.quality); ctx.events.on('env:changed', () => this.season()); ctx.events.on('player:teleport', () => this.traffic.reset()); // everybody has taken what he needs of the lanes and wires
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
    const p = this.places, n = p.n, rect = p.texts.map((t) => Math.max(0, this.lib.rects.indexOf(t || 'blank'))), type = p.types.map((t) => this.lib.index.get(t) ?? -1), out: Placed[] = [], { core, outer } = this.ground; this.autumn = [];
    // `up` counts from the plain grid; the ground adds its steps to `core.height` some time during the start
    const plain = (x: number, z: number) => (core.contains(x, z) ? HeightGrid.prototype.height.call(core, x, z) : outer.height(x, z));
    for (let i = 0; i < n; i++) {
      const x = p.x[i] / 100, z = p.z[i] / 100, y = plain(x, z) + p.up[i] / 1000, heading = (p.heading[i] / 65535) * 360, h = (heading * Math.PI) / 180, fl = p.flags[i]; let tilt: [number, number] | undefined;
      if (fl & SQUARE) { const gx = (plain(x + 0.6, z) - plain(x - 0.6, z)) / 1.2, gz = (plain(x, z + 0.6) - plain(x, z - 0.6)) / 1.2, c = Math.cos(h), s = Math.sin(h), cap = (v: number) => Math.max(-0.35, Math.min(0.35, v)); tilt = [cap(gx * c + gz * s), cap(-gx * s + gz * c)]; } else if (fl & SLOPE) tilt = [p.slope[i] / 10000, p.slope2[i] / 10000];
      if (fl & AUTUMN) this.autumn.push(i);
      out.push({ type: Math.max(0, type[p.type[i]]), x, y, z, heading, sx: p.sx[i] / 1000, sy: p.sy[i] / 1000, tilt, round: (fl & ROUND) > 0, roof: p.up[i] > 3000 && !!this.lib.types[Math.max(0, type[p.type[i]])].car, color: (p.color[i] << 16) | (p.color[n + i] << 8) | p.color[2 * n + i], bits: p.bits[i] | (tilt ? INST.TILT : 0), a: rect[p.a[i]], b: rect[p.b[i]] });
    }
    return out;
  }
  /** Leaf piles lie about in autumn only. */
  private season(): void { const on = this.ctx.env.season === 'autumn'; if (on === this.leaves) return; this.leaves = on; for (const i of this.autumn) this.field.hide(i, !on); }

  private index(): void {
    const p = this.places, bike = p.types.indexOf('bike'); const deg = (i: number) => (p.heading[i] / 65535) * 360, items = this.things();
    for (let i = 0; i < p.n; i++) if (p.type[i] === bike) { const t = items[i], f = this.field; this.bikeList.push({ x: t.x, y: t.y, z: t.z, heading: t.heading, colour: t.color ?? 0xffffff, take: () => f.hide(i, true), put: () => f.hide(i, false) }); }
    for (const s of p.sights) { const t = items[s.i]; this.sightList.push({ id: s.id, kind: s.kind, x: t.x, y: t.y, z: t.z, heading: deg(s.i), height: this.lib.types[t.type].hi[1] * (t.sy ?? 1) }); }
  }

  setQuality(q: QualitySettings): void { this.q = q; for (const t of Object.values(this.art)) setAnisotropy(this.ctx.renderer, t, this.steep); this.field.setQuality(q); this.traffic.setQuality(q.tier); this.wires.mesh.visible = q.tier !== 'low' && q.tier !== 'mini'; }
  update(dt: number): void {
    const { camera, renderer } = this.ctx; if (this.age < 3) this.age += dt; else if (!this.busy && this.done < (this.fine ? 2 : 1)) { this.items = null; void this.refine(this.fine ? 2 : 1); } renderer.getDrawingBufferSize(this.size); camera.updateMatrixWorld(); this.traffic.update(dt); this.field.update(camera, this.ctx.player.position.lengthSq() > 0 ? this.ctx.player.position : camera.position, this.size.y);
  }

  // ---- what others ask -------------------------------------------------------------------------------------------------------------
  /** Those who are about on foot. The cars stop for them, and they learn from `traffic.crossings` when they may cross. */
  setPeople(f: OnFoot | null): void { this.traffic.meet(f); }
  /** Things on the street the traffic must wait for. The array is read live. */
  setObstacles(list: Obstacle[]): void { this.traffic.obstacles = list; }

  seats(): PropSeat[] {
    const o: PropSeat[] = []; for (const t of this.things()) { const k = this.lib.types[t.type]; if (!k.seats) continue; const h = (t.heading * Math.PI) / 180, c = Math.cos(h), s = Math.sin(h), sx = t.sx ?? 1, sy = t.sy ?? 1; for (const [x, y, z, d] of k.seats) o.push({ x: t.x + (c * x - s * z) * sx, y: t.y + y * sy, z: t.z + (s * x + c * z) * sx, heading: (t.heading + d) % 360, kind: k.seat ?? 'bench' }); }
    return o;
  }

  /** Posts [x, z, radius, bottom, top, …] and a triangle soup of boxes and panels. */
  colliders(): { posts: Float32Array; pos: Float32Array; idx: Uint32Array } {
    const posts: number[] = [], pos: number[] = [], idx: number[] = [];
    const box = (t: Placed, x: number, y: number, z: number, w: number, h: number, d: number) => {
      const a = (t.heading * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a), sx = t.sx ?? 1, sy = t.sy ?? 1, b = pos.length / 3; for (const v of [0, 1]) for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const lx = (x + (i * w) / 2) * sx, lz = (z + (k * d) / 2) * sx; pos.push(t.x + c * lx - s * lz, t.y + (y + v * h) * sy - (v ? 0 : 0.2) + (t.tilt ? t.tilt[0] * lx + t.tilt[1] * lz : 0), t.z + s * lx + c * lz); }
      for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; idx.push(b + i, b + j, b + 4 + j, b + i, b + 4 + j, b + 4 + i); } idx.push(b + 4, b + 5, b + 6, b + 4, b + 6, b + 7);
    };
    for (const t of this.things()) {
      const k = this.lib.types[t.type], e = PANEL[k.n], sx = t.sx ?? 1, sy = t.sy ?? 1; if (k.post) posts.push(t.x, t.z, k.post[0] * sx, t.y - 0.5, t.y + k.post[1] * sy); if (k.box) box(t, 0, 0, 0, ...k.box); for (const q of k.solid ?? []) box(t, ...q);
      if (e) { const a = (t.heading * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a), b = pos.length / 3, sl = t.tilt?.[0] ?? 0; for (const [x, y] of [[e[0], e[2]], [e[1], e[2]], [e[1], e[3]], [e[0], e[3]]]) pos.push(t.x + c * x * sx, t.y + y * sy + sl * x * sx, t.z + s * x * sx); idx.push(b, b + 1, b + 2, b, b + 2, b + 3); }
    }
    return { posts: new Float32Array(posts), pos: new Float32Array(pos), idx: new Uint32Array(idx) };
  }

  bikes(): readonly Bike[] { return this.bikeList; }
  sights(): readonly Sight[] { return this.sightList; }
  bicycle(colour: number): CityBicycle { return makeBicycle(this.field, colour); }
  shuttle(): CampusShuttle { return makeShuttle(this.field, (x, z) => this.ground.height(x, z)); }
  disc(): THREE.Object3D { return makeDisc(this.field); }
  /** Any model of the library as a scene object, for things people carry or that a task needs: 'books', 'cup', 'bag', 'umbrella', … */
  thing(type: string, colour = 0xffffff): THREE.Object3D { return this.field.node(type, colour); }
  /** Give the slot of a `thing`, bicycle or shuttle back. */
  release(o: THREE.Object3D): void { o.removeFromParent(); this.field.release(o); }
}
