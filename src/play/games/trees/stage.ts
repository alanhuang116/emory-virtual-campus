import * as THREE from 'three';
import type { WorldQuery } from '../../../core/types.ts';
import { upright } from '../../../player/camera.ts';
import type { Stand, Tree } from './stand.ts';

type V3 = { x: number; y: number; z: number };
/** The picture that is to be filled: CSS pixels, and how wide he likes to see, degrees. */
export interface View { w: number; h: number; fov: number; /** So many pixels at the top belong to the buttons and the numbers there. */ over?: number }
/** One picture of a tree. */
export interface Shot {
  tree: Tree; /** Where the lens is. */ x: number; y: number; z: number; /** Which way it looks, radians: 0 north, to the right, and up. */ yaw: number; pitch: number; /** Half of the height of the picture, one metre before the lens. */ k: number;
  /** 1: he stands at the left and the rod at the right of the tree; −1: the other way round. */ side: 1 | -1;
  /** Where the highest twig seems to be, metres over the foot, if it were over the trunk. It is nearer or farther than that, so it looks a little higher or lower than it is; a line that touches it there is right. */ high: number;
  /** How much of the tree one sees from there: its top, its middle and its foot, one point each. */ free: number;
}

const DEG = Math.PI / 180, EYE = 1.55, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), wrap = (a: number): number => Math.atan2(Math.sin(a), Math.cos(a));
/** The way with the least jerk. */ const ease = (t: number): number => { const s = clamp(t, 0, 1); return s * s * s * (10 - s * (15 - 6 * s)); };
/** Where the lens may be: so far from his head, and so much higher, metres; the first one that has room and a free view is taken. On a picture that is held upright he would hide the tree from near by. */
const WIDE: readonly (readonly [far: number, up: number])[] = [[3.4, 0.42], [2.6, 0.36], [1.9, 0.3]], TALL: readonly (readonly [far: number, up: number])[] = [[6.2, 0.6], [4.6, 0.5], [3.3, 0.45]], LOW: readonly (readonly [far: number, up: number])[] = [[4.8, 0.48], ...WIDE];
/** A telephone that lies: less height than this, pixels. */ const LITTLE = 480;
/** Nothing sees wider than this from below to above: half of it, one metre before the lens. */ const MOST = 1.12;
const O = new THREE.Vector3(), D = new THREE.Vector3(), HEAD = new THREE.Vector3(), Q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YXZ');
/** Which part of the picture the tree gets: its foot and its top (−1 the lower edge … 1 the upper one) and its trunk (1: at the right edge); and how far to the left of the middle he stands. Below them stands what there is to do, and he stands beside that; above them are the buttons of a telephone. */
const share = (v: View): readonly [foot: number, top: number, trunk: number, he: number] => (v.w < v.h ? [-0.24, clamp(1 - (2 * ((v.over ?? 0) + 42)) / v.h, 0.3, 0.62), 0, 0.5] : v.h < LITTLE ? [-0.38, 0.72, 0.08, 0.62] : [-0.42, 0.78, 0.13, 0.64]);

/**
 * A whole tree in one picture, from its foot to its top, and beside it the one who measures it. The lens hangs behind his shoulder and goes round him when he turns to the next tree.
 * While he measures it stands quite still: what is at the top of the tree on the glass is at its top.
 */
export class Stage {
  stand: Stand | null = null; shot: Shot | null = null; /** His feet. */ private me: V3 = { x: 0, y: 0, z: 0 }; private h = 1; private n: [number, number, number, number] = [0, 0, 1, 0];
  /** From where to where the lens goes, and where it is: the way round him, how far from him, how high over his feet; which way it looks; how wide it sees. */ private a = new Float64Array(6); private b = new Float64Array(6); private p = new Float64Array(6); private t = 0; private T = 0; /** The way begins where the rig has the lens. */ private fresh = false; /** 1: the picture is the game's; 0: it is his own again. */ private much = 0; private back = 0;
  constructor(private world: WorldQuery, private crowns: () => { among(x: number, y: number, z: number): boolean } | null | undefined) {}
  /** The picture is still the game's, or partly so. */ get on(): boolean { return this.much > 0; }
  /** The lens stands where it belongs. */ get rests(): boolean { return this.much >= 1 && this.t >= this.T && !this.fresh; }
  /** How much of the way it has gone, 0 … 1. */ get gone(): number { return this.fresh ? 0 : this.T > 0 ? clamp(this.t / this.T, 0, 1) : 1; }

  /** From where one sees this tree best, when he stands here. */
  finds(t: Tree, me: V3, v: View): Shot {
    const dx = t.x - me.x, dz = t.z - me.z, l = Math.hypot(dx, dz) || 1, ux = dx / l, uz = dz / l, w = this.world; let best: Shot | null = null;
    const [, , trunk, he] = share(v), wide = v.w / v.h; for (const [far, up] of v.w < v.h ? TALL : v.h < LITTLE ? LOW : WIDE) for (const side of [1, -1] as const) {
      let k = 0.55; for (let n = 0; n < 3; n++) { // the wider the lens has to see, the farther to the side it goes: then he is always at the same place in the picture
        const b = Math.min(0.92, Math.atan(trunk * k * wide) + Math.atan(he * k * wide)), c = Math.cos(b) * far, q = Math.sin(b) * far * side; O.set(me.x - ux * c - uz * q, me.y + EYE + up, me.z - uz * c + ux * q); O.y = Math.max(O.y, w.groundHeight(O.x, O.z) + 1); if (n < 2) k = this.frame(t, O, v, side, true).k; }
      D.copy(O).sub(HEAD.set(me.x, me.y + EYE, me.z)); const n = D.length(); if (w.raycast(HEAD, D.divideScalar(n), n + 0.35) || this.crowns()?.among(O.x, O.y, O.z)) continue; const s = this.frame(t, O, v, side); if (!best || s.free > best.free) best = s; if (s.free > 2) return s;
    } if (best) return best; O.set(me.x + ux * 0.6 - uz * 0.45, me.y + EYE + 0.1, me.z + uz * 0.6 + ux * 0.45); return this.frame(t, O, v, 1); // no room for a lens behind him: then before him, and he is not in the picture
  }
  /** The lens is here: which way it looks and how wide it sees, so that foot, top and trunk are where they belong. A small tree far away does not fill the picture: it stands on its place and is as small as it is. `rough`: as if its highest twig were over the trunk. */
  private frame(t: Tree, at: V3, v: View, side: 1 | -1, rough = false): Shot {
    const [foot, top, trunk] = share(v), aspect = v.w / v.h, q = rough ? null : this.stand!.top(t, at), dx = t.x - at.x, dz = t.z - at.z, g = Math.hypot(dx, dz) || 1, way = Math.atan2(dx, -dz), least = Math.tan((upright(v.fov, aspect) * DEG) / 2) * 0.62, s: Shot = { tree: t, x: at.x, y: at.y, z: at.z, yaw: way, pitch: 0, k: least, side, high: t.h, free: 0 }; let d = 0;
    for (let n = 0; n < 6; n++) {
      const c = g * Math.cos(d), low = Math.atan2(t.y - at.y, c), high = Math.atan2(t.y + s.high - at.y, c); let k0 = least, k1 = MOST; for (let i = 0; i < 16; i++) { const m = (k0 + k1) / 2; if (Math.atan(top * m) - Math.atan(foot * m) < high - low) k0 = m; else k1 = m; } s.k = k1; s.pitch = low - Math.atan(foot * k1);
      if (k1 >= MOST - 1e-3) s.pitch = Math.max(s.pitch, high - Math.atan(top * k1)); /* too high for any picture: then its top counts, and its foot is behind what is written below */ d = Math.atan(trunk * side * s.k * aspect * (Math.cos(s.pitch) + ((t.y + s.high / 2 - at.y) / c) * Math.sin(s.pitch))); s.yaw = way - d;
      if (q && q.up > -1) { const [ay, az, by, bz] = axis(s), a = q.way - s.yaw, r = q.far, u = r * Math.tan(q.up), cp = Math.cos(s.pitch), sp = Math.sin(s.pitch), f = r * Math.cos(a), e = (u * cp - f * sp) / Math.max(0.1, f * cp + u * sp); s.high = clamp((-e * az - ay) / (by + e * bz), t.h * 0.6, t.h * 1.6); }
    }
    if (!rough) for (const u of [0.98, 0.55, 0.06]) { D.set(dx, t.y + s.high * u - at.y, dz); const n = D.length(), far = n - Math.max(0.8, t.girth + 0.4); D.divideScalar(n); const hit = this.world.raycast(at as THREE.Vector3, D, far, u < 0.1); if ((!hit || hit.surface === 'wood') && !(u > 0.9 && this.stand!.veiled(at, D, far, t.i))) s.free++; } return s;
  }

  /** To this picture, in so many seconds; the first time from where his own lens is. */
  go(s: Shot, me: V3, v: View, seconds: number): void {
    this.shot = s; this.h = v.h; this.n = axis(s); const { a, b, p } = this; if (this.much <= 0) this.fresh = true; if (!this.fresh) a.set(p); this.me = { x: me.x, y: me.y, z: me.z }; this.much = 1; this.back = 0; this.t = 0; this.T = seconds; const dx = s.x - me.x, dz = s.z - me.z; b[0] = Math.atan2(dx, -dz); b[1] = Math.hypot(dx, dz); b[2] = s.y - me.y; b[3] = s.yaw; b[4] = s.pitch; b[5] = s.k; if (!this.fresh) this.round();
  }
  /** The short way round, and the lens goes round him the same way as it turns. */
  private round(): void { const { a, b } = this; b[3] = a[3] + wrap(b[3] - a[3]); const turn = b[3] - a[3]; let d = wrap(b[0] - a[0]); if (d * turn < 0 && Math.abs(d) > 1.6) d += Math.PI * 2 * Math.sign(turn); b[0] = a[0] + d; }
  /** Back to where it hangs behind him otherwise. */ leave(seconds: number): void { if (seconds > 0 && !this.fresh) this.back = seconds; else { this.much = 0; this.fresh = false; } }
  /** After the visitor's own lens has been set. */
  lens(dt: number, c: THREE.PerspectiveCamera): void {
    if (this.much <= 0) return; const { a, b, p, me } = this; if (this.fresh) { this.fresh = false; const o = c.position; E.setFromQuaternion(c.quaternion); a[0] = Math.atan2(o.x - me.x, me.z - o.z); a[1] = Math.hypot(o.x - me.x, o.z - me.z); a[2] = o.y - me.y; a[3] = -E.y; a[4] = E.x; a[5] = Math.tan((c.fov * DEG) / 2); this.round(); }
    this.t = Math.min(this.T, this.t + dt); const u = this.T > 0 ? ease(this.t / this.T) : 1; for (let i = 0; i < 6; i++) p[i] = a[i] + (b[i] - a[i]) * u; if (this.back) this.much = Math.max(0, this.much - dt / this.back); const m = ease(this.much); if (m <= 0) return;
    O.set(me.x + Math.sin(p[0]) * p[1], me.y + p[2], me.z - Math.cos(p[0]) * p[1]); Q.setFromEuler(E.set(p[4], -p[3], 0)); let fov = (2 * Math.atan(p[5])) / DEG; if (m < 1) { O.lerp(c.position, 1 - m); Q.slerp(c.quaternion, 1 - m); fov = c.fov + (fov - c.fov) * m; } c.position.copy(O); c.quaternion.copy(Q); if (Math.abs(c.fov - fov) > 0.004) { c.fov = fov; c.updateProjectionMatrix(); } c.updateMatrixWorld();
  }

  /** Where a height over the foot of the tree stands in the finished picture, pixels from above. */
  y(m: number): number { const [ay, az, by, bz] = this.n; return (this.h / 2) * (1 - (ay + m * by) / (-(az + m * bz) * (this.shot?.k ?? 1))); }
  /** And the height that stands there. */
  height(y: number): number { const [ay, az, by, bz] = this.n, e = (1 - (2 * y) / this.h) * (this.shot?.k ?? 1); return (-e * az - ay) / (by + e * bz); }
}
/** The trunk as the lens sees it: how far above the middle of its view and behind it the foot is, and how both change with every metre up. */
function axis(s: Shot): [number, number, number, number] { const t = s.tree, sa = Math.sin(s.yaw), ca = Math.cos(s.yaw), sp = Math.sin(s.pitch), cp = Math.cos(s.pitch), x = t.x - s.x, y = t.y - s.y, z = t.z - s.z, f = x * sa - z * ca; return [y * cp - f * sp, -(f * cp + y * sp), cp, -sp]; }
