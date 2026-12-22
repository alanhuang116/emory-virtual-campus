import * as THREE from 'three';
import type { GameContext, GameEvents, SurfaceType } from '../../core/types.ts';
import { Trunks } from './trunks.ts';

const SOFT: Partial<Record<SurfaceType, 1>> = { grass: 1, mulch: 1, dirt: 1 }, PAVED: Partial<Record<SurfaceType, 1>> = { concrete: 1, brick: 1, stone: 1, gravel: 1 };
export const wrap = (a: number): number => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));
export const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
export const smooth = (x: number): number => { x = clamp(x, 0, 1); return x * x * (3 - 2 * x); };

/** What every animal knows of the world: the visitor, the light, the ground, and a purse of expensive questions that is filled up once a frame. */
export class Habitat {
  readonly trunks = new Trunks(); private o = new THREE.Vector3(); private d = new THREE.Vector3(); private frustum = new THREE.Frustum(); private m = new THREE.Matrix4(); private sphere = new THREE.Sphere(); private seed = 0x51f3a7c1;
  /** Visitor on foot: place, speed, seconds without a step. `here` is false while the camera flies elsewhere. */
  px = 0; py = 0; pz = 0; speed = 0; still = 0; sitting = false; here = true; /** direction of walking, unit */ vx = 0; vz = 0;
  /** Centre of the populated area, usually the visitor. */ fx = 0; fy = 0; fz = 0; /** the eye */ cx = 0; cy = 0; cz = 0; /** 1 at the normal field of view, smaller when zoomed in */ zoom = 1; gx = 0; gz = 1;
  now = 0; frame = 0; /** queries left in this frame, and all of them for the statistics */ purse = 6; asked = 0; calls = 0; private callT = -9;
  /** 0 … 1 */ day = 1; warm = 1; rain = 0; dusk = 0;
  constructor(readonly ctx: GameContext) {}

  rnd = (): number => { let t = (this.seed = (this.seed + 0x6d2b79f5) | 0); t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
  between(a: number, b: number): number { return a + (b - a) * this.rnd(); }

  step(dt: number): void {
    const { player: p, camera: c, env, world } = this.ctx; this.now += dt; this.frame++; this.purse = 6; this.px = p.position.x; this.py = p.position.y; this.pz = p.position.z; this.speed = Math.hypot(p.velocity.x, p.velocity.z); this.sitting = p.mode === 'sit' || p.mode === 'lawn'; if (this.speed < 0.15) this.still += dt; else { this.still = 0; this.vx = p.velocity.x / this.speed; this.vz = p.velocity.z / this.speed; }
    this.cx = c.position.x; this.cy = c.position.y; this.cz = c.position.z; this.here = Math.hypot(this.cx - this.px, this.cz - this.pz) < 40; if (this.here) { this.fx = this.px; this.fy = this.py; this.fz = this.pz; } else { this.fx = this.cx; this.fz = this.cz; this.fy = world.groundHeight(this.cx, this.cz); }
    this.zoom = Math.tan((c.fov * Math.PI) / 360) / 0.6009; this.m.multiplyMatrices(c.projectionMatrix, c.matrixWorldInverse); this.frustum.setFromProjectionMatrix(this.m); c.getWorldDirection(this.d); const l = Math.hypot(this.d.x, this.d.z) || 1; this.gx = this.d.x / l; this.gz = this.d.z / l;
    this.rain = env.rain; this.day = smooth((env.sunElevation * 57.3 + 4) / 8); this.dusk = smooth((env.sunElevation * 57.3 + 14) / 8) * (1 - smooth((env.sunElevation * 57.3 + 2) / 6)); const s = env.season; this.warm = (s === 'summer' ? 1 : s === 'spring' ? 0.75 : s === 'autumn' ? 0.55 : 0) * (1 - clamp(env.rain * 3, 0, 1)) * (1 - 0.6 * smooth((env.cloudCover - 0.75) * 4));
  }
  sees(x: number, y: number, z: number, r: number): boolean { this.sphere.center.set(x, y, z); this.sphere.radius = r; return this.frustum.intersectsSphere(this.sphere); }
  height(x: number, z: number): number { return this.ctx.world.groundHeight(x, z); }
  soft(x: number, z: number): boolean { return !!SOFT[this.ctx.world.surfaceAt(x, z)]; }
  paved(x: number, z: number): boolean { return !!PAVED[this.ctx.world.surfaceAt(x, z)]; }
  /** One question to the collision tree is free: false when the purse of this frame is empty, then ask again in the next. */
  may(): boolean { if (this.purse <= 0) return false; this.purse--; this.asked++; return true; }
  /** Height of the highest surface to stand on below `from`. Costs one. */
  floor(x: number, z: number, from: number): number { return this.ctx.world.floorHeight(x, z, from); }
  /** Metres to a wall, trunk or bench between two points on the ground (at the height of a small animal), Infinity when the way is free. Costs one. */
  blocked(x0: number, z0: number, x1: number, z1: number, up = 0.16): number {
    const y0 = this.height(x0, z0) + up, y1 = this.height(x1, z1) + up, l = Math.hypot(x1 - x0, y1 - y0, z1 - z0); if (l < 0.05) return Infinity; this.o.set(x0, y0, z0); this.d.set((x1 - x0) / l, (y1 - y0) / l, (z1 - z0) / l); const h = this.ctx.world.raycast(this.o, this.d, l); return h ? h.distance : Infinity;
  }
  /** Same for a line through the air. */
  hits(x0: number, y0: number, z0: number, x1: number, y1: number, z1: number): boolean { const l = Math.hypot(x1 - x0, y1 - y0, z1 - z0) || 1; this.o.set(x0, y0, z0); this.d.set((x1 - x0) / l, (y1 - y0) / l, (z1 - z0) / l); return !!this.ctx.world.raycast(this.o, this.d, l); }
  /** Lets the sound module know; at most three a second. */
  call(kind: GameEvents['life:call']['kind'], what: GameEvents['life:call']['what'], x: number, y: number, z: number): boolean { if (this.now - this.callT < 0.34) return false; this.callT = this.now; this.calls++; this.ctx.events.emit('life:call', { kind, what, position: new THREE.Vector3(x, y, z) }); return true; }
}
