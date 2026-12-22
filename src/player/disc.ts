import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import { clamp, TICK } from './motor.ts';

/**
 * A flying disc of 175 g. In the air it is a wing that spins: the air lifts it, brakes it and tries to tip its nose, and because it spins, tipping the nose rolls it to the
 * side instead. That is why a throw first runs straight, then fades. On the ground it is a rigid plate that skips, slides, rolls on its edge and lies down.
 *
 * Lift and drag from −10 to 30 degrees are read off the wind tunnel curves of Potts and Crowther (Disc-wing aerodynamics, ICAS 2000, figure 2: 15 m/s, 8 turns per second).
 * The moment is weakly nose-down at small angles, nothing at about 9 degrees, and nose-up beyond, there as steep as in the flights S. Hummel recorded (UC Davis 2003), whose mass,
 * moments of inertia and damping are used as well. Outside that range it is a flat plate.
 */
const KEYS = [-90, -45, -30, -20, -10, -5, 0, 5, 10, 15, 20, 25, 30, 45, 65, 90];
const LIFT = [0, -0.85, -0.75, -0.48, -0.17, -0.05, 0.13, 0.45, 0.75, 1, 1.25, 1.5, 1.68, 1.25, 0.75, 0], DRAG = [1.15, 0.85, 0.48, 0.27, 0.14, 0.1, 0.1, 0.15, 0.26, 0.4, 0.58, 0.75, 0.88, 1.05, 1.15, 1.2], TIP = [0, -0.1, -0.09, -0.07, -0.046, -0.031, -0.0165, -0.007, 0.003, 0.0235, 0.055, 0.096, 0.14, 0.12, 0.06, 0];
/** Every five degrees from −90. */ const table = (v: number[]): Float64Array => Float64Array.from({ length: 38 }, (_, i) => { const a = Math.min(90, i * 5 - 90); let k = 0; while (k < KEYS.length - 2 && KEYS[k + 1] <= a) k++; return v[k] + ((v[k + 1] - v[k]) * (a - KEYS[k])) / (KEYS[k + 1] - KEYS[k]); }), CL = table(LIFT), CD = table(DRAG), CM = table(TIP);
const CN = 3.4e-5, CQ = 0.0052;
/** Lift, drag and nose-up moment at an angle of attack in radians; for the tests. */ export const wing = (a: number): [number, number, number] => { const u = clamp((a * 180) / Math.PI / 5 + 18, 0, 35.9999), i = u | 0, k = u - i; return [CL[i] + (CL[i + 1] - CL[i]) * k, CD[i] + (CD[i + 1] - CD[i]) * k, CM[i] + (CM[i + 1] - CM[i]) * k]; };
const MASS = 0.175, AREA = 0.057, WIDE = 0.269, AXIAL = 0.002352, ACROSS = 0.001219, G = 9.795, /** Half the air's density over Atlanta, times the area. */ AIR = 0.5 * 1.18 * AREA;
/** Metres: to the rim, and from the middle down to the edge it lies on. */ export const DISC = { radius: 0.135, rim: 0.014 };
const R = DISC.radius, RIM = DISC.rim, /** How deep it sits in cut grass. */ BLADES = 0.022;

/** How a disc leaves the hand. */
export interface Throw {
  x: number; y: number; z: number; /** Radians, 0 north, right positive: where it is sent; and how steeply it climbs at first. */ yaw: number; climb: number; speed: number;
  /** Radians its nose is above its path; the left side lower than the right one. */ nose: number; bank: number; /** Radians per second, positive clockwise seen from above: a backhand of the right hand. */ spin: number;
}
export const throwing = (): Throw => ({ x: 0, y: 1.2, z: 0, yaw: 0, climb: 0.1, speed: 13, nose: 0.12, bank: 0.1, spin: 50 });
interface Wind { x: number; z: number }
const DEG5 = 36 / Math.PI;

/** What the air does to it, shared by flight and tumbling: acceleration without gravity, the moment that lifts the nose, the axis of that moment (to the right of its way), and how its axis moves. */
const F = { ax: 0, ay: 0, az: 0, m: 0, rx: 0, ry: 0, rz: 0, q: 0, nx: 0, ny: 0, nz: 0 };
/** Radians per second the axis of a spinning disc goes: across the moment, as with every top, and a little with it, because the air also resists the turning. */
function lean(nx: number, ny: number, nz: number, spin: number): void {
  const H = -AXIAL * (Math.abs(spin) < 9 ? (spin < 0 ? -9 : 9) : spin), C = CQ * F.q * WIDE, k = F.m / (H * H + C * C), b = H * k, a = C * k, { rx, ry, rz } = F; F.nx = b * rx - a * (ny * rz - nz * ry); F.ny = b * ry - a * (nz * rx - nx * rz); F.nz = b * rz - a * (nx * ry - ny * rx);
}
function air(vx: number, vy: number, vz: number, nx: number, ny: number, nz: number, w: Wind, h: number): void {
  const k = Math.pow(clamp(h, 0.2, 10) / 10, 0.22), x = vx - w.x * k, z = vz - w.z * k, V = Math.sqrt(x * x + vy * vy + z * z); // the forecast's wind blows ten metres up, between the trees there is less
  if (V < 0.2) { F.ax = F.ay = F.az = F.m = F.q = F.rx = F.ry = F.rz = 0; return; }
  const s = clamp(-(x * nx + vy * ny + z * nz) / V, -0.9999, 0.9999), c = Math.sqrt(1 - s * s), q = (F.q = AIR * V * V), e = Math.asin(s) * DEG5 + 18, i = e | 0, b = e - i;
  const lift = (CL[i] + (CL[i + 1] - CL[i]) * b) * q, drag = (CD[i] + (CD[i + 1] - CD[i]) * b) * q, ux = x / V, uy = vy / V, uz = z / V, l = lift / c / MASS, d = (drag - (lift * s) / c) / MASS; // the lift stands across the wind, in the plane of wind and axis
  F.ax = nx * l - ux * d; F.ay = ny * l - uy * d; F.az = nz * l - uz * d; F.m = (CM[i] + (CM[i + 1] - CM[i]) * b) * q * WIDE;
  F.rx = (uy * nz - uz * ny) / c; F.ry = (uz * nx - ux * nz) / c; F.rz = (ux * ny - uy * nx) / c;
}

/** One whole throw, reckoned before it happens: what the arc shows, where somebody has to run, and then the flight itself, tick by tick. */
export class Flight {
  /** x, y, z and the axis for every tick. */ readonly p: Float32Array; readonly n: Float32Array; /** Ticks until it touches something, at most. */ count = 0; landed = false;
  /** The last state: velocity, axis and spin where it touches down. */ vx = 0; vy = 0; vz = 0; spin = 0; private x = 0; private y = 0; private z = 0; private nx = 0; private ny = 1; private nz = 0;
  constructor(readonly most = 720) { this.p = new Float32Array(most * 3); this.n = new Float32Array(most * 3); }

  private launch(t: Throw): void {
    const cy = Math.cos(t.yaw), sy = Math.sin(t.yaw), cc = Math.cos(t.climb) * t.speed, e = t.climb + t.nose, ce = Math.cos(e), se = Math.sin(e), cb = Math.cos(t.bank), sb = Math.sin(t.bank);
    this.x = t.x; this.y = t.y; this.z = t.z; this.vx = sy * cc; this.vy = Math.sin(t.climb) * t.speed; this.vz = -cy * cc; this.nx = -sy * se * cb - cy * sb; this.ny = ce * cb; this.nz = cy * se * cb - sy * sb; this.spin = t.spin;
  }
  /** Half a step to look, a whole one to go. */
  private step(w: Wind, floor: number): void {
    const h = TICK, g = h * 0.5, { vx, vy, vz, nx, ny, nz, spin } = this, y = this.y - floor; air(vx, vy, vz, nx, ny, nz, w, y); lean(nx, ny, nz, spin);
    const ux = vx + F.ax * g, uy = vy + (F.ay - G) * g, uz = vz + F.az * g, mx = nx + F.nx * g, my = ny + F.ny * g, mz = nz + F.nz * g; air(ux, uy, uz, mx, my, mz, w, y); lean(mx, my, mz, spin);
    this.x += ux * h; this.y += uy * h; this.z += uz * h; this.vx = vx + F.ax * h; this.vy = vy + (F.ay - G) * h; this.vz = vz + F.az * h; const ax = nx + F.nx * h, ay = ny + F.ny * h, az = nz + F.nz * h, l = 1 / Math.sqrt(ax * ax + ay * ay + az * az); this.nx = ax * l; this.ny = ay * l; this.nz = az * l; this.spin *= 1 - (CN * F.q * WIDE * h) / AXIAL;
  }

  /** The whole way down to the ground, or for as long as the arrays last. */
  fly(t: Throw, w: Wind, ground: (x: number, z: number) => number): this {
    this.launch(t); this.landed = false; let i = 0, floor = ground(this.x, this.z); for (; i < this.most; i++) {
      const o = i * 3; this.p[o] = this.x; this.p[o + 1] = this.y; this.p[o + 2] = this.z; this.n[o] = this.nx; this.n[o + 1] = this.ny; this.n[o + 2] = this.nz;
      if (i > 3 && this.y - R * Math.sqrt(Math.max(0, 1 - this.ny * this.ny)) - RIM < floor + BLADES) { this.landed = true; i++; break; } this.step(w, floor); floor = ground(this.x, this.z);
    } this.count = i; return this;
  }
  /** Speed at a tick, from the way it goes. */
  speedAt(i: number): number { const k = clamp(i, 0, this.count - 2) * 3, p = this.p; return Math.hypot(p[k + 3] - p[k], p[k + 4] - p[k + 1], p[k + 5] - p[k + 2]) / TICK; }

  // ---- how to throw so that it gets there -------------------------------------------------------------------------------------------
  private side = 0; private high = 0;
  /** Where it is, beside and above the target, when it has come as far as the target. */
  private pass(t: Throw, dx: number, dz: number, far: number, y: number, w: Wind): void {
    this.launch(t); let was = 0, a = 0, l = 0, py = t.y; for (let i = 0; i < 540; i++) { const pl = l, y0 = this.y; was = a; this.step(w, t.y - 1.2); const ex = this.x - t.x, ez = this.z - t.z; a = ex * dx + ez * dz; l = ez * dx - ex * dz; py = this.y; if (a >= far) { const k = (far - was) / (a - was || 1); this.side = pl + (l - pl) * k; this.high = y0 + (py - y0) * k - y; return; } if (this.vy < -9 && py < y - 12) break; }
    this.side = l; this.high = Math.min(-1, py - y) - (far - a) * 0.4; // it does not get so far: worse the more is missing
  }
  /**
   * Turns and raises the throw `t` until it passes through a point; its bank and nose are kept. Returns the metres it still misses it by. With `near` the throw was right a moment ago:
   * one round is enough. Otherwise it begins anew, and when the wind or the bend are too much for its speed it throws harder.
   */
  aim(t: Throw, x: number, y: number, z: number, w: Wind, near = false): number {
    const ex = x - t.x, ez = z - t.z, far = Math.hypot(ex, ez) || 1e-3, dx = ex / far, dz = ez / far, e = 0.01; let miss = 99;
    for (let k = 0; k < 4; k++) {
      if (!near) { t.yaw = Math.atan2(ex, -ez) + t.bank * 0.3; t.climb = 0.01 + 0.0022 * far + (y - t.y) / far; }
      this.pass(t, dx, dz, far, y, w); let s = this.side, h = this.high; miss = Math.hypot(s, h);
      for (let i = 0; i < (near ? 1 : 7) && miss > 0.025; i++) {
        t.yaw += e; this.pass(t, dx, dz, far, y, w); const sa = (this.side - s) / e, ha = (this.high - h) / e; t.yaw -= e; t.climb += e; this.pass(t, dx, dz, far, y, w); const sb = (this.side - s) / e, hb = (this.high - h) / e; t.climb -= e;
        const det = sa * hb - sb * ha; if (Math.abs(det) < 1e-2) break; let a = clamp((-s * hb + h * sb) / det, -0.22, 0.22), b = clamp((-h * sa + s * ha) / det, -0.16, 0.16), q = 1; const yaw = t.yaw, climb = t.climb;
        for (; q > 0.2; q *= 0.45) { t.yaw = yaw + a * q; t.climb = clamp(climb + b * q, -0.5, 0.8); this.pass(t, dx, dz, far, y, w); if (Math.hypot(this.side, this.high) < miss) break; } if (q <= 0.2) { t.yaw = yaw; t.climb = climb; break; } s = this.side; h = this.high; miss = Math.hypot(s, h);
      }
      if (near || miss < 0.12) break; t.speed *= 1.13; t.bank *= 0.72;
    }
    return miss;
  }
}
/** Metres per second for a throw that arrives over so many metres and can be caught. */
export const pace = (metres: number): number => clamp(8.2 + 0.36 * metres, 8.5, 24);

const N6 = 6, SUB = 10;
/** Touching the ground: a stiff plate with six points on its edge, in small steps, with its spin kept as angular momentum so that the top it is behaves like one. */
class Plate {
  vx = 0; vy = 0; vz = 0; private lx = 0; private ly = 0; private lz = 0; private wx = 0; private wy = 0; private wz = 0; still = 0; /** Strongest touch since the last look, metres per second. */ hit = 0; private gn = new THREE.Vector3(0, 1, 0);
  constructor(private p: THREE.Vector3, private n: THREE.Vector3) {}
  get spin(): number { return -(this.wx * this.n.x + this.wy * this.n.y + this.wz * this.n.z); }
  /** From the air: `spin` about its axis, clockwise positive. */
  begin(vx: number, vy: number, vz: number, spin: number): void { this.vx = vx; this.vy = vy; this.vz = vz; const n = this.n; this.lx = -AXIAL * spin * n.x; this.ly = -AXIAL * spin * n.y; this.lz = -AXIAL * spin * n.z; this.still = 0; this.hit = 0; this.turn(); }
  private turn(): void { const { n } = this, a = this.lx * n.x + this.ly * n.y + this.lz * n.z, k = 1 / ACROSS, d = (1 / AXIAL - k) * a; this.wx = this.lx * k + n.x * d; this.wy = this.ly * k + n.y * d; this.wz = this.lz * k + n.z * d; }
  /** A push `j` along d at the place r from the middle. */
  private push(j: number, rx: number, ry: number, rz: number, dx: number, dy: number, dz: number): void { this.vx += (dx * j) / MASS; this.vy += (dy * j) / MASS; this.vz += (dz * j) / MASS; this.lx += (ry * dz - rz * dy) * j; this.ly += (rz * dx - rx * dz) * j; this.lz += (rx * dy - ry * dx) * j; this.turn(); }
  /** How easily it gives way there: change of speed along d per unit of push. */
  private ease(rx: number, ry: number, rz: number, dx: number, dy: number, dz: number): number {
    const n = this.n, tx = ry * dz - rz * dy, ty = rz * dx - rx * dz, tz = rx * dy - ry * dx, a = tx * n.x + ty * n.y + tz * n.z, k = 1 / ACROSS, d = (1 / AXIAL - k) * a, x = tx * k + n.x * d, y = ty * k + n.y * d, z = tz * k + n.z * d; return 1 / MASS + dx * (y * rz - z * ry) + dy * (z * rx - x * rz) + dz * (x * ry - y * rx);
  }
  /** Against something hard and upright, a trunk or a wall. */
  bounce(gx: number, gz: number): void { const rx = -gx * R, rz = -gz * R, u = (this.vx + this.wy * rz) * gx + (this.vz - this.wy * rx) * gz; if (u >= 0) return; this.hit = Math.max(this.hit, -u); this.push((-1.32 * u) / this.ease(rx, 0.012, rz, gx, 0, gz), rx, 0.012, rz, gx, 0, gz); this.vx *= 0.8; this.vz *= 0.8; }
  /** One tick on ground of this height and slope. */
  step(world: WorldQuery, wind: Wind): void {
    const { p, n, gn } = this, h = TICK / SUB, floor = world.floorHeight(p.x, p.z, p.y + 0.4), lawn = world.surfaceAt(p.x, p.z) === 'grass', soft = lawn ? BLADES : 0; if (Math.abs(floor - world.groundHeight(p.x, p.z)) < 0.05) world.groundNormal(p.x, p.z, gn); else gn.set(0, 1, 0);
    const x0 = p.x, z0 = p.z, mu = lawn ? 0.44 : 0.36, e = lawn ? 0.26 : 0.42; let low = 9; air(this.vx, this.vy, this.vz, n.x, n.y, n.z, wind, 0.4);
    for (let i = 0; i < SUB; i++) {
      if (i === SUB >> 1) air(this.vx, this.vy, this.vz, n.x, n.y, n.z, wind, 0.4); this.vx += F.ax * h; this.vy += (F.ay - G) * h; this.vz += F.az * h; // the air turns it and calms its wobble
      const a = this.wx * n.x + this.wy * n.y + this.wz * n.z, c = F.q * WIDE * CQ * h, px = this.wx - a * n.x, py = this.wy - a * n.y, pz = this.wz - a * n.z; this.lx += F.rx * F.m * h - px * c - n.x * a * CN * F.q * WIDE * h; this.ly += F.ry * F.m * h - py * c - n.y * a * CN * F.q * WIDE * h; this.lz += F.rz * F.m * h - pz * c - n.z * a * CN * F.q * WIDE * h; this.turn();
      // the axis goes round with the turning, by way of the middle of the step
      let ax = n.x + (this.wy * n.z - this.wz * n.y) * h * 0.5, ay = n.y + (this.wz * n.x - this.wx * n.z) * h * 0.5, az = n.z + (this.wx * n.y - this.wy * n.x) * h * 0.5; const s = this.lx * ax + this.ly * ay + this.lz * az, k = 1 / ACROSS, d = (1 / AXIAL - k) * s, wx = this.lx * k + ax * d, wy = this.ly * k + ay * d, wz = this.lz * k + az * d; ax = n.x + (wy * az - wz * ay) * h; ay = n.y + (wz * ax - wx * az) * h; az = n.z + (wx * ay - wy * ax) * h; n.set(ax, ay, az).normalize(); this.turn();
      p.x += this.vx * h; p.y += this.vy * h; p.z += this.vz * h; low = Math.min(low, this.touch(floor - ((p.x - x0) * gn.x + (p.z - z0) * gn.z) / gn.y + soft, mu, e));
    }
    if (low < 0.03) { const k = Math.exp(-(lawn ? 1.1 : 0.25) * TICK), q = Math.exp(-(lawn ? 2.2 : 0.7) * TICK); this.vx *= k; this.vz *= k; this.lx *= q; this.ly *= q; this.lz *= q; this.turn(); } // blades that brush along it
    if (low < 0.012 && Math.abs(n.dot(gn)) > 0.97) { const a = this.lx * n.x + this.ly * n.y + this.lz * n.z, k = 1 - Math.exp(-7 * TICK); this.lx -= (this.lx - a * n.x) * k; this.ly -= (this.ly - a * n.y) * k; this.lz -= (this.lz - a * n.z) * k; this.turn(); } // flat on the grass it does not rattle
    const slow = Math.hypot(this.vx, this.vy, this.vz) < 0.09 && Math.hypot(this.wx, this.wy, this.wz) < 1.2 && low < 0.02; this.still = slow ? this.still + TICK : 0;
  }
  /** The six points of its edge against the ground. Returns the clearance of the lowest one. */
  private touch(g: number, mu: number, e: number): number {
    const { p, n, gn } = this, up = n.x * gn.x + n.y * gn.y + n.z * gn.z, side = -RIM * clamp(up * 4, -1, 1); /* the rim is round: a disc does not stand on it */ let ax = gn.x - up * n.x, ay = gn.y - up * n.y, az = gn.z - up * n.z, l = Math.sqrt(ax * ax + ay * ay + az * az); if (l < 1e-4) { ax = n.y; ay = -n.x; az = 0; l = Math.sqrt(ax * ax + ay * ay) || 1; if (l < 1e-4) { ax = 1; ay = 0; l = 1; } } ax /= -l; ay /= -l; az /= -l; // the lowest point first
    const bx = n.y * az - n.z * ay, by = n.z * ax - n.x * az, bz = n.x * ay - n.y * ax; let low = 9;
    for (let i = 0; i < N6; i++) {
      const c = COS[i] * R, s = SIN[i] * R, rx = ax * c + bx * s + n.x * side, ry = ay * c + by * s + n.y * side, rz = az * c + bz * s + n.z * side, d = (p.y + ry - g) * gn.y + rx * gn.x + rz * gn.z; if (d < low) low = d; if (d > 0) continue;
      let ux = this.vx + this.wy * rz - this.wz * ry, uy = this.vy + this.wz * rx - this.wx * rz, uz = this.vz + this.wx * ry - this.wy * rx; const u = ux * gn.x + uy * gn.y + uz * gn.z, out = Math.min(0.35, -d * 22), want = (u < -0.7 ? -e * u : 0) + out; if (u >= want) continue; if (-u > this.hit) this.hit = -u;
      const j = (want - u) / this.ease(rx, ry, rz, gn.x, gn.y, gn.z); this.push(j, rx, ry, rz, gn.x, gn.y, gn.z);
      ux = this.vx + this.wy * rz - this.wz * ry; uy = this.vy + this.wz * rx - this.wx * rz; uz = this.vz + this.wx * ry - this.wy * rx; const un = ux * gn.x + uy * gn.y + uz * gn.z; ux -= un * gn.x; uy -= un * gn.y; uz -= un * gn.z; const v = Math.sqrt(ux * ux + uy * uy + uz * uz); if (v < 1e-4) continue; ux /= -v; uy /= -v; uz /= -v; this.push(Math.min(mu * j, v / this.ease(rx, ry, rz, ux, uy, uz)), rx, ry, rz, ux, uy, uz);
    }
    return low;
  }
}
const COS = Array.from({ length: N6 }, (_, i) => Math.cos((i / N6) * Math.PI * 2)), SIN = Array.from({ length: N6 }, (_, i) => Math.sin((i / N6) * Math.PI * 2));

/** The disc itself: flies the way that was reckoned, meets trunks, walls and grass, and lies down. Goes on in ticks; drawn in between. */
export class Disc {
  state: 'held' | 'air' | 'ground' | 'rest' = 'held'; readonly pos = new THREE.Vector3(); readonly axis = new THREE.Vector3(0, 1, 0); /** Radians it has turned about its axis. */ turned = 0; /** Ticks since it left the hand. */ tick = 0; readonly flight: Flight; private plate: Plate; readonly wind: Wind = { x: 0, z: 0 };
  private p0 = new THREE.Vector3(); private n0 = new THREE.Vector3(0, 1, 0); private t0 = 0; private o = new THREE.Vector3(); private d = new THREE.Vector3(); private spin = 0; private quiet = 0;
  onLand: (speed: number) => void = () => undefined; /** Wood or stone in its way. */ onHit: (speed: number) => void = () => undefined;
  constructor(private world: WorldQuery) { this.flight = new Flight(); this.plate = new Plate(this.pos, this.axis); }
  private ground = (x: number, z: number): number => this.world.groundHeight(x, z);
  /** Off it goes. The wind stays as it is now, so that what was reckoned comes true. */
  launch(t: Throw, wind: Wind): void { this.wind.x = wind.x; this.wind.z = wind.z; this.flight.fly(t, wind, this.ground); this.state = 'air'; this.tick = 0; this.spin = t.spin; this.quiet = 0; this.pos.fromArray(this.flight.p); this.axis.fromArray(this.flight.n); this.keep(); }
  /** Seconds since it was thrown. */ get age(): number { return this.tick * TICK; }
  get speed(): number { return this.state === 'air' ? this.flight.speedAt(this.tick) : this.state === 'ground' ? Math.hypot(this.plate.vx, this.plate.vy, this.plate.vz) : 0; }
  hold(): void { this.state = 'held'; }
  /** Something soft in its way, hands or a body: it bounces off with a little of its speed and falls. */
  block(back = 0.16): void { if (this.state !== 'air') return; const f = this.flight, k = Math.min(this.tick, f.count - 2) * 3, p = f.p; this.plate.begin((-(p[k + 3] - p[k]) / TICK) * back, 0.5, (-(p[k + 5] - p[k + 2]) / TICK) * back, this.spin * 0.25); this.quiet = 0; this.state = 'ground'; this.keep(); }
  private keep(): void { this.p0.copy(this.pos); this.n0.copy(this.axis); this.t0 = this.turned; }
  step(): void {
    this.keep(); const { flight: f, pos, axis, plate } = this; if (this.state === 'air') {
      const i = ++this.tick, last = f.count - 1; if (i >= last) { const k = last * 3; pos.fromArray(f.p, k); axis.fromArray(f.n, k); if (f.landed) { plate.begin(f.vx, f.vy, f.vz, f.spin); this.state = 'ground'; this.onLand(Math.abs(f.vy)); } else this.state = 'rest'; return; }
      const k = i * 3, o = this.o.copy(pos), d = this.d.fromArray(f.p, k).sub(o), l = d.length(), h = l > 1e-4 ? this.world.raycast(o, d.divideScalar(l), l + R * 0.8) : null; this.turned -= this.spin * TICK;
      if (h && h.normal.y < 0.7) { const g = h.normal, s = Math.hypot(g.x, g.z) || 1, back = g.x * d.x + g.z * d.z > 0 ? -1 : 1; pos.addScaledVector(d, Math.max(0, h.distance - R * 0.8)); axis.fromArray(f.n, k - 3); plate.begin((d.x * l) / TICK, (d.y * l) / TICK, (d.z * l) / TICK, this.spin * 0.7); plate.bounce((g.x / s) * back, (g.z / s) * back); this.state = 'ground'; this.onHit(l / TICK); return; }
      if (h && h.distance < l + 0.03) { pos.addScaledVector(d, Math.max(0, h.distance - 0.03)); axis.fromArray(f.n, k); plate.begin((d.x * l) / TICK, (d.y * l) / TICK, (d.z * l) / TICK, this.spin); this.state = 'ground'; this.onLand(Math.abs(d.y * l) / TICK); return; } // a deck or steps, higher than the ground
      pos.fromArray(f.p, k); axis.fromArray(f.n, k);
    } else if (this.state === 'ground') {
      const v = Math.hypot(plate.vx, plate.vz), h = v > 0.6 ? this.world.raycast(this.o.set(pos.x, pos.y + 0.02, pos.z), this.d.set(plate.vx / v, 0, plate.vz / v), v * TICK + R) : null; if (h && Math.abs(h.normal.y) < 0.7) { const g = h.normal, s = Math.hypot(g.x, g.z) || 1, back = g.x * plate.vx + g.z * plate.vz > 0 ? -1 : 1; plate.bounce((g.x / s) * back, (g.z / s) * back); this.onHit(v); }
      plate.hit = 0; plate.step(this.world, this.wind); this.turned -= plate.spin * TICK; this.quiet += TICK; if (plate.hit > 1.1 && this.quiet > 0.14) { this.quiet = 0; this.onLand(plate.hit); } if (plate.still > 0.2) this.state = 'rest';
    }
  }
  /** Where to draw it, `k` of the way from the last tick but one to the last. */
  place(k: number, o: THREE.Object3D): void { o.position.lerpVectors(this.p0, this.pos, k); const n = this.d.lerpVectors(this.n0, this.axis, k).normalize(); o.quaternion.setFromUnitVectors(UP, n).multiply(Q.setFromAxisAngle(UP, this.t0 + (this.turned - this.t0) * k)); }
}
const UP = new THREE.Vector3(0, 1, 0), Q = new THREE.Quaternion();
