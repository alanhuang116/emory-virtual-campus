import * as THREE from 'three';
import type { GameContext, GameSystem, QualitySettings } from '../core/types.ts';
import type { PropSpots } from '../play/contracts.ts';
import { HeightGrid, loadTerrain, type TerrainData } from './terrainData.ts';
import { PropField, type Placed } from './props/field.ts';
import { loadLibrary, stack, type PropLibrary } from './props/library.ts';
import { INST } from './props/material.ts';
import { loadPlaces, type Places } from './props/places.ts';
import { makeBicycle, makeDisc, makeShuttle, type CampusShuttle, type CityBicycle } from './props/rides.ts';
import { Traffic, type Obstacle } from './props/traffic.ts';
import { Wires } from './props/wires.ts';

export interface PropSeat { x: number; y: number; z: number; heading: number; kind: string }
type Bike = ReturnType<PropSpots['bikes']>[number]; type Sight = ReturnType<PropSpots['sights']>[number];
const SQUARE = 1, SLOPE = 2, AUTUMN = 4;
/** Length of the panels that are walls to a walking person: [from x, to x, bottom, top]. */
const PANEL: Record<string, [number, number, number, number]> = { fence_tennis: [0, 3.05, 0, 3], fence_sub: [0, 3.05, 0, 2.4], fence_low: [0, 3.05, 0, 1.22], fence_picket: [0, 2.44, 0, 1.1], rail: [0, 1.5, 0, 0.93], chain: [-1.3, 1.3, 0.2, 0.8] };

/** Street furniture, signs, works of art, parked and moving cars. Everything is drawn by a handful of instanced calls (see props/field.ts). */
export class PropSystem implements GameSystem, PropSpots {
  readonly name = 'props'; private ctx!: GameContext; private lib!: PropLibrary; private places!: Places; private ground!: TerrainData; field!: PropField; traffic!: Traffic; private wires!: Wires; private items: Placed[] = []; private ys = new Float32Array(0);
  private autumn: number[] = []; private leaves = false; private bikeList: Bike[] = []; private sightList: Sight[] = []; private size = new THREE.Vector2(); private q!: QualitySettings; private age = 0;

  async init(ctx: GameContext): Promise<void> {
    this.ctx = ctx; const a = ctx.assets, [lib, places, ground, detail, signs, cars] = await Promise.all([loadLibrary(a, false), loadPlaces(a), loadTerrain(a), a.texture('props/detail.ktx2', { repeat: true }), a.texture('props/signs.ktx2'), a.texture('props/cars.ktx2')]);
    this.lib = lib; this.places = places; this.ground = ground; const f = (this.field = new PropField(lib, ctx.scene)), max = Math.min(8, ctx.quality.anisotropy * 2); for (const t of [detail, signs, cars]) t.anisotropy = max; f.uniforms.uPropDetail.value = detail; f.uniforms.uPropSigns.value = signs; f.uniforms.uPropCars.value = cars;
    this.items = this.build(); f.set(this.items); this.wires = new Wires(places, (x, z) => ground.height(x, z)); f.group.add(this.wires.mesh); this.traffic = new Traffic(ctx, f, lib, places, (x, z) => ground.height(x, z));
    this.leaves = true; this.season(); this.index(); this.setQuality(ctx.quality); ctx.events.on('env:changed', () => this.season()); ctx.events.on('player:teleport', () => this.traffic.reset());
  }

  /** The start only needs coarse models, those near its place, and textures of half the size. The rest comes while the visitor already walks, one file after another. */
  private async refine(): Promise<void> {
    const a = this.ctx.assets, u = this.field.uniforms, fine = this.q.textureScale >= 1; try { await this.lib.rest(); } catch (e) { console.warn('props: the closest models are missing', e); }
    for (const [slot, name] of [['uPropSigns', 'signs'], ['uPropDetail', 'detail'], ['uPropCars', 'cars']]) if (fine || name === 'signs') try {
      const old = u[slot].value as THREE.Texture; u[slot].value = stack(await a.texture(`props/${name}_top.ktx2`), old); old.dispose(); await new Promise((r) => setTimeout(r, 200)); // one upload per moment
    } catch (e) { console.warn(`props: ${name} stays at half size`, e); }
  }

  private build(): Placed[] {
    const p = this.places, n = p.n, rect = p.texts.map((t) => Math.max(0, this.lib.rects.indexOf(t || 'blank'))), type = p.types.map((t) => this.lib.index.get(t) ?? -1), out: Placed[] = []; this.ys = new Float32Array(n); const { core, outer } = this.ground;
    // `up` counts from the plain grid; the ground adds its steps to `core.height` some time during the start
    const plain = (x: number, z: number) => (core.contains(x, z) ? HeightGrid.prototype.height.call(core, x, z) : outer.height(x, z));
    for (let i = 0; i < n; i++) {
      const x = p.x[i] / 100, z = p.z[i] / 100, y = plain(x, z) + p.up[i] / 1000, heading = (p.heading[i] / 65535) * 360, h = (heading * Math.PI) / 180, fl = p.flags[i]; this.ys[i] = y; let tilt: [number, number] | undefined;
      if (fl & SQUARE) { const gx = (plain(x + 0.6, z) - plain(x - 0.6, z)) / 1.2, gz = (plain(x, z + 0.6) - plain(x, z - 0.6)) / 1.2, c = Math.cos(h), s = Math.sin(h), cap = (v: number) => Math.max(-0.35, Math.min(0.35, v)); tilt = [cap(gx * c + gz * s), cap(-gx * s + gz * c)]; } else if (fl & SLOPE) tilt = [p.slope[i] / 10000, p.slope2[i] / 10000];
      if (fl & AUTUMN) this.autumn.push(i);
      out.push({ type: Math.max(0, type[p.type[i]]), x, y, z, heading, sx: p.sx[i] / 1000, sy: p.sy[i] / 1000, tilt, color: (p.color[i] << 16) | (p.color[n + i] << 8) | p.color[2 * n + i], bits: p.bits[i] | (tilt ? INST.TILT : 0), a: rect[p.a[i]], b: rect[p.b[i]] });
    }
    return out;
  }
  /** Leaf piles lie about in autumn only. */
  private season(): void { const on = this.ctx.env.season === 'autumn'; if (on === this.leaves) return; this.leaves = on; for (const i of this.autumn) this.field.hide(i, !on); }

  private index(): void {
    const p = this.places, bike = p.types.indexOf('bike'); const deg = (i: number) => (p.heading[i] / 65535) * 360;
    for (let i = 0; i < p.n; i++) if (p.type[i] === bike) { const t = this.items[i], f = this.field; this.bikeList.push({ x: t.x, y: t.y, z: t.z, heading: t.heading, colour: t.color ?? 0xffffff, take: () => f.hide(i, true), put: () => f.hide(i, false) }); }
    for (const s of p.sights) { const t = this.items[s.i]; this.sightList.push({ id: s.id, kind: s.kind, x: t.x, y: t.y, z: t.z, heading: deg(s.i), height: this.lib.types[t.type].hi[1] * (t.sy ?? 1) }); }
  }

  setQuality(q: QualitySettings): void { this.q = q; this.field.setQuality(q); this.traffic.setQuality(q.tier); this.wires.mesh.visible = q.tier !== 'low'; }
  update(dt: number): void {
    const { camera, renderer } = this.ctx; if (this.age < 3 && (this.age += dt) >= 3) void this.refine(); renderer.getDrawingBufferSize(this.size); camera.updateMatrixWorld(); this.traffic.update(dt); this.field.update(camera, this.ctx.player.position.lengthSq() > 0 ? this.ctx.player.position : camera.position, this.size.y); this.wires.update((2 * Math.tan((camera.fov * Math.PI) / 360)) / this.size.y);
  }

  // ---- what others ask -------------------------------------------------------------------------------------------------------------
  /** Somebody within r metres of x, z? The cars stop for them. */
  setPedestrianQuery(fn: ((x: number, z: number, r: number) => boolean) | null): void { this.traffic.people = fn; }
  /** Things on the street the traffic must wait for. The array is read live. */
  setObstacles(list: Obstacle[]): void { this.traffic.obstacles = list; }

  seats(): PropSeat[] {
    const o: PropSeat[] = []; for (const t of this.items) { const k = this.lib.types[t.type]; if (!k.seats) continue; const h = (t.heading * Math.PI) / 180, c = Math.cos(h), s = Math.sin(h), sx = t.sx ?? 1, sy = t.sy ?? 1; for (const [x, y, z, d] of k.seats) o.push({ x: t.x + (c * x - s * z) * sx, y: t.y + y * sy, z: t.z + (s * x + c * z) * sx, heading: (t.heading + d) % 360, kind: k.seat ?? 'bench' }); }
    return o;
  }

  /** Posts [x, z, radius, bottom, top, …] and a triangle soup of boxes and panels. */
  colliders(): { posts: Float32Array; pos: Float32Array; idx: Uint32Array } {
    const posts: number[] = [], pos: number[] = [], idx: number[] = [];
    const box = (t: Placed, x: number, y: number, z: number, w: number, h: number, d: number) => {
      const a = (t.heading * Math.PI) / 180, c = Math.cos(a), s = Math.sin(a), sx = t.sx ?? 1, sy = t.sy ?? 1, b = pos.length / 3; for (const v of [0, 1]) for (const [i, k] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const lx = (x + (i * w) / 2) * sx, lz = (z + (k * d) / 2) * sx; pos.push(t.x + c * lx - s * lz, t.y + (y + v * h) * sy - (v ? 0 : 0.2) + (t.tilt ? t.tilt[0] * lx + t.tilt[1] * lz : 0), t.z + s * lx + c * lz); }
      for (let i = 0; i < 4; i++) { const j = (i + 1) % 4; idx.push(b + i, b + j, b + 4 + j, b + i, b + 4 + j, b + 4 + i); } idx.push(b + 4, b + 5, b + 6, b + 4, b + 6, b + 7);
    };
    for (const t of this.items) {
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
