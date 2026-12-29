import * as THREE from 'three';
import type { WorldQuery } from '../../../core/types.ts';
import { upright } from '../../../player/camera.ts';
import { GOLD, ICE, type Glass } from '../../../ui/glass.ts';
import type { Tree } from './stand.ts';
import { feet } from './words.ts';

const DEG = Math.PI / 180, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), soft = (x: number): number => { const t = clamp(x, 0, 1); return t * t * (3 - 2 * t); }, D = new THREE.Vector3(), O = new THREE.Vector3(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ');

/**
 * The whole tree in one picture, from its foot to its top, with a rod beside it on which both heights are marked: what he has measured, and what the aircraft found.
 * The lens goes a little back from him, or stays in his eyes; it looks so far up and as wide as the tree needs that stands clear of the panel with the numbers.
 */
export class Stage {
  /** 0 … 1 of the way there. */ much = 0; private on = false; private at = new THREE.Vector3(); private turn = new THREE.Quaternion(); private fov = 62; private tree: Tree | null = null; private mine = 0; private side = 1; private rod = { x: 0, z: 0 }; private grown = 0;
  constructor(private world: WorldQuery) {}
  get shows(): boolean { return this.on || this.much > 0; } /** The lens is there and the rod has grown: from now on every picture is like the one before. */ get rests(): boolean { return this.on && this.much >= 1 && this.grown >= 1; }
  /** `low` and `high`: shares of the picture's height from below that the panel covers, and from above that belong to other things; `clear`: whether one sees its top from there. */
  open(t: Tree, mine: number, me: THREE.Vector3, eye: number, first: boolean, aspect: number, fov: number, low: number, high: number, clear: (from: THREE.Vector3) => boolean): void {
    this.on = true; this.tree = t; this.mine = mine; this.grown = 0; const w = this.world, dx = t.x - me.x, dz = t.z - me.z, l = Math.hypot(dx, dz) || 1, ux = dx / l, uz = dz / l, a = this.at.set(me.x + ux * 0.09, me.y + eye, me.z + uz * 0.09); this.side = 1;
    if (!first) { // over his shoulder and a little higher, on the side where there is room; he may stand under the crown of another tree, then nearer to his head, from where he has seen the top himself
      let best = -1; const b = new THREE.Vector3(); for (const [back, s] of [[2.7, 1], [2.7, -1], [1.35, 1], [1.35, -1]]) { if (back < 2 && best > 9) break; D.set(-ux * back - uz * 0.95 * s, 0.42, -uz * back + ux * 0.95 * s); const n = D.length(), h = w.raycast(O.set(me.x, me.y + 1.55, me.z), D.divideScalar(n), n + 0.3), free = h ? Math.max(0.3, h.distance - 0.3) : n; b.copy(O).addScaledVector(D, free); b.y = Math.max(b.y, w.groundHeight(b.x, b.z) + 0.5); const v = free + (clear(b) ? 9 : 0); if (v > best + 0.4) { best = v; this.side = s; a.copy(b); } }
    }
    const f = Math.hypot(t.x - a.x, t.z - a.z), foot = Math.atan2(t.y - a.y, f), top = Math.atan2(t.y + Math.max(t.h, mine) * 1.02 - a.y, Math.max(1, f - t.r * 0.25)), yb = -1 + 2 * low + 0.1, yt = 1 - 2 * high - 0.16, least = Math.tan((upright(fov, aspect) * DEG) / 2) * 0.62; let k = least; while (k < 1.05 && Math.atan(yt * k) - Math.atan(yb * k) < top - foot) k += 0.01;
    const pitch = Math.max(top - Math.atan(yt * k), (top + foot - Math.atan(yt * k) - Math.atan(yb * k)) / 2), yaw = Math.atan2(t.x - a.x, -(t.z - a.z)) - (first || aspect < 1 ? 0 : Math.atan(0.16 * k * aspect) * -this.side); this.fov = (2 * Math.atan(k)) / DEG; this.turn.setFromEuler(E.set(pitch, -yaw, 0));
    const sx = -(t.z - a.z) / f, sz = (t.x - a.x) / f, q = Math.min(t.r * 0.72 + 0.5, f * 0.3) * this.side; this.rod.x = t.x + sx * q; this.rod.z = t.z + sz * q; // the rod stands on the side away from him
  }
  close(now = false): void { this.on = false; if (now) this.much = 0; }
  /** Right after the rig. */
  lens(dt: number, camera: THREE.PerspectiveCamera, calm: boolean): void {
    this.much = calm ? (this.on ? 1 : 0) : clamp(this.much + (this.on ? dt / 1.05 : -dt / 0.7), 0, 1); if (this.much <= 0) return; const k = soft(this.much); camera.position.lerp(this.at, k); camera.quaternion.copy(Q.copy(camera.quaternion).slerp(this.turn, k)); const f = camera.fov + (this.fov - camera.fov) * k; if (Math.abs(f - camera.fov) > 0.004) { camera.fov = f; camera.updateProjectionMatrix(); } camera.updateMatrixWorld();
  }
  /** The tree is marked at its foot; beside it the rod and its two marks. `yours`, `theirs`: what is written beside them. */
  draw(g: Glass, dt: number, yours: string, theirs: string): boolean {
    const { tree: t, rod, c } = { tree: this.tree, rod: this.rod, c: g.c }; if (!t || this.much < 0.55) return false; const calm = g.calm; this.grown = calm ? 1 : Math.min(1, this.grown + dt / 0.9); const a = soft((this.much - 0.55) / 0.45), high = Math.max(t.h, this.mine), up = soft(this.grown), at = (y: number): [number, number] | null => { const p = g.at(rod.x, t.y + y, rod.z); return p ? [p.x, p.y] : null; }, p0 = at(0), p1 = at(high * up); if (!p0 || !p1) return false;
    // Which tree it is: a ring round the foot of its trunk, and from there a line on the ground to the rod.
    const q = t.girth + 0.28; let n = 0, ex = 0, ey = 0; c.beginPath(); for (let i = 0; i <= 28; i++) { const w = (i / 28) * Math.PI * 2, p = g.at(t.x + Math.sin(w) * q, t.y + 0.06, t.z + Math.cos(w) * q); if (!p) break; if (n++) c.lineTo(p.x, p.y); else c.moveTo(p.x, p.y); } g.ink('255,255,255', 0.8 * a, 1.4); const l = Math.hypot(rod.x - t.x, rod.z - t.z) || 1, e = g.at(t.x + ((rod.x - t.x) / l) * q, t.y + 0.06, t.z + ((rod.z - t.z) / l) * q); if (e) { ex = e.x; ey = e.y; c.beginPath(); c.moveTo(ex, ey); c.lineTo(ex + (p0[0] - ex) * up, ey + (p0[1] - ey) * up); g.ink('255,255,255', 0.55 * a, 1.1); }
    c.beginPath(); c.moveTo(p0[0], p0[1]); c.lineTo(p1[0], p1[1]); g.ink('255,255,255', 0.85 * a, 1.6); // a mark at every metre and a long one at every fifth, or at every five feet and at every ten
    const ft = feet(), one = ft ? 1.524 : 1, some = ft ? 2 : 5, many = ft ? (high > 36 ? 8 : 4) : high > 25 ? 10 : 5; c.beginPath(); for (let i = 0; i * one <= high * up + 1e-6; i++) { const p = at(i * one); if (!p) continue; const l = i % some === 0 ? 7 : 3; c.moveTo(p[0], p[1]); c.lineTo(p[0] + l * -this.side, p[1]); } g.ink('255,255,255', 0.75 * a, 1.1); const size = g.u * 0.92;
    const m = at(this.mine), s = at(t.h); if (!m || !s) return true; const gap = size * 1.36, over = this.mine >= t.h ? 1 : -1, push = (Math.max(0, gap - Math.abs(m[1] - s[1])) / 2) * over, mine = m[1] - push, his = s[1] + push;
    // Both heights stand on the outer side of the rod; on the narrow glass of a telephone, where there is no room for them, on the inner one.
    const long = Math.max(g.wide(yours, size, 700), g.wide(theirs, size, 700)) + 34, edge = this.side > 0 ? g.w - g.pads.r - Math.max(m[0], s[0]) : Math.min(m[0], s[0]) - g.pads.l, to = edge > long ? this.side : -this.side;
    for (let i = many; i * one < high * up; i += many) { const p = at(i * one); if (p && (to === this.side || (Math.abs(p[1] - mine) > gap && Math.abs(p[1] - his) > gap))) g.say(String(ft ? i * 5 : i), p[0] - 12 * this.side, p[1] + size * 0.32, size * 0.82, 0.8 * a, this.side > 0 ? 'right' : 'left', '225,235,245', 600); }
    if (this.grown < 0.98) return true; const out = 26 * to, al: CanvasTextAlign = to > 0 ? 'left' : 'right';
    for (const [p, y, col, word] of [[s, his, ICE, theirs], [m, mine, GOLD, yours]] as const) { c.beginPath(); c.moveTo(p[0] - 9 * to, p[1]); c.lineTo(p[0] + 7 * to, p[1]); c.lineTo(p[0] + out * 0.8, y); g.ink(col, a, 2); g.say(word, p[0] + out, y + size * 0.34, size, a, al, col, 700); } return true;
  }
}
