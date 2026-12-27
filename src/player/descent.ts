import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import type { Above } from '../ui/host.ts';
import type { CameraRig } from './camera.ts';
import { clamp, HEIGHT, smooth, wrap } from './motor.ts';

const DEG = Math.PI / 180, /** Degrees from the upper to the lower edge while the lens looks straight down: so few that roofs and crowns stand where the map has them. */ NARROW = 44,
  /** Seconds from there to behind his back when it begins some 280 metres up; the turn is over sooner. */ LASTS = 1.8, TURNS = 0.72, /** He comes down in front of it: m/s when his feet touch the ground, m/s more for every second before that, seconds by which he is there before the lens; and metres over the ground at the most. */ SOFT = 3.6, SLOWS = 3, EARLY = 0.14, TOP = 12,
  /** Distances are run through by their logarithm: every moment brings him nearer by the same share. This much is added, or the way into his own eyes would have no end. */ A = 0.7,
  /** How much of the way is over before the lens begins to look up: the later, the steeper it comes down. The first one is taken on which no wall stands; the last ones come in low over the ground, the only way under a roof. */ LEANS = [0.36, 0.48, 0.6, 0.7, 0.79, 0.87, 0.26, 0.16, 0.06], SAMPLES = 36, /** Metres over the ground: lower than that there is air under every roof where he may stand. */ EAVES = 3.4,
  /** While the map still lies over everything nobody sees from how high the lens looks: metres of the campus in the window at the most, for the sake of slow devices. */ MOST = 420;
const UP = new THREE.Vector3(0, 1, 0);
/** From 0 to 1, beginning with the speed `m` and ending without any. */
const ease = (t: number, m: number): number => t <= 0 ? 0 : t >= 1 ? 1 : m * t * (1 - t) ** 2 + t * t * (3 - 2 * t);

/**
 * Into the campus out of the map. First the lens hangs over the place and sees of it exactly what the map shows, looking straight down; then it comes down in one curve to where the rig wants it, behind his shoulder or into his eyes.
 * It goes by the rig in every frame, so the visitor may turn the view or walk off meanwhile and nothing jerks at the end.
 */
export class Descent {
  /** What of the campus the window shows now, for the map that lies over it; from `steep` 0 on no map can follow any more. */ readonly lens: Above & { steep: number } = { x: 0, z: 0, metres: 100, yaw: 0, steep: 1 };
  /** He is in the air, so many metres over the ground, and comes down so fast, m/s: together with the lens and not by his weight. */ hangs: boolean; high = 0; falls = 0; private air: number; /** The lens is where the rig has it. */ over = false; /** Metres from the lens to where it looks. */ dist = 1e3; /** 0 … 1: how fast it goes, for the wind in the ears. */ rush = 0; /** 0 … 1: something solid is being passed, a roof or the deck of a bridge, and nobody is to see it from inside. */ dark = 0;
  /** Where the rig has the lens: what lies round there will be seen from close by in a moment. */ readonly goal = new THREE.Vector3();
  private t = -1; private rate = 1; private haste = false; private lasts = LASTS; private lean = LEANS[0]; /** From when to when something solid is in the way. */ private hit = [2, 2]; private speed = 0; private spin = 0; private from = { x: 0, z: 0, dist: 1, yaw: 0, speed: 0, spin: 0 }; private was: Above | null = null;
  private f = new THREE.Vector3(); private to = new THREE.Vector3(); private e = new THREE.Euler(0, 0, 0, 'YXZ'); private p = new THREE.Vector3(); private q = new THREE.Vector3(); private end = { yaw: 0, pitch: 0, dist: 0 };
  /** The height under his feet. */ readonly ground: number;
  /** `at`: where he stands; `look`: what the map shows in this very frame; `roof`: how high the house reaches that stands over a spot, for the walls that one runs against end a few metres up. */
  constructor(private world: WorldQuery, private rig: CameraRig, at: THREE.Vector3, private look: () => Above, private roof: (x: number, z: number) => number = () => -Infinity) {
    this.ground = at.y; const h = world.raycast(this.p.set(at.x, at.y + 1, at.z), UP, TOP), a = roof(at.x, at.z) > at.y + 0.5 ? 0 : h ? 1 + h.distance - HEIGHT - 0.15 : TOP; this.air = a < 0.4 ? 0 : a; this.hangs = a >= 0.4; this.sink(LASTS); // under a roof he just stands there
  }
  /** So many seconds before he is to stand. */
  private sink(left: number): void { if (!this.hangs) return; if (left <= 0) { this.hangs = false; return; } const h = (SOFT + (SLOWS * left) / 2) * left; this.high = Math.min(h, this.air); this.falls = h < this.air ? SOFT + SLOWS * left : 0; }

  /** The map lets go: from here it flies by itself, with the speed it has. */
  down(): void { if (this.t < 0) this.t = 0; }
  get hasty(): boolean { return this.haste; }
  /** He does not want to wait: a key, a finger. */
  hurry(): void { this.haste = true; }

  /** After the rig has placed the lens. False: it is there, and stays where the rig has it. */
  update(dt: number, cam: THREE.PerspectiveCamera): boolean {
    const { rig, from, end, lens } = this, f = cam.getWorldDirection(this.f), wide = cam.fov; end.dist = rig.dist; end.yaw = Math.atan2(f.x, -f.z); end.pitch = Math.asin(clamp(f.y, -1, 1)); this.goal.copy(cam.position); this.to.copy(cam.position).addScaledVector(f, end.dist);
    if (this.t < 0) {
      const l = this.look(), w = this.was; if (w && dt > 0) { const k = 1 - Math.exp(-dt / 0.05); this.speed += (Math.log(w.metres / l.metres) / dt - this.speed) * k; this.spin += (wrap(l.yaw - w.yaw) / dt - this.spin) * k; } this.was = { ...l };
      lens.x = from.x = l.x; lens.z = from.z = l.z; lens.metres = l.metres; lens.yaw = from.yaw = l.yaw; const far = 0.5 / Math.tan((NARROW * DEG) / 2); this.dist = from.dist = l.metres * far; from.speed = this.speed; from.spin = this.spin; this.rush = clamp(this.speed / 3.4, 0, 1);
      this.put(cam, this.p.set(l.x, this.ground + Math.min(l.metres, MOST) * far, l.z), -Math.PI / 2, l.yaw, NARROW); return true;
    }
    if (!this.t) { this.lasts = LASTS * clamp(Math.sqrt(Math.log((from.dist + A) / (end.dist + A)) / 4.2), 0.7, 1.12); this.choose(); } if (this.haste) this.rate += (6 - this.rate) * (1 - Math.exp(-dt / 0.06)); const before = this.dist; this.t += (dt / this.lasts) * this.rate; if (this.t >= 1) { this.hangs = false; this.dark = this.rush = lens.steep = 0; return false; }
    this.sink(this.lasts * (1 - this.t) - EARLY); this.pose(this.t, this.lean, this.p);
    const fov = NARROW + (wide - NARROW) * smooth(0.12, 0.95, this.t); lens.metres = 2 * this.dist * Math.tan((fov * DEG) / 2); lens.yaw = this.e.y; lens.steep = 1 - smooth(0, 0.12, this.e.x + Math.PI / 2); this.rush = clamp(Math.log((before + A) / (this.dist + A)) / Math.max(dt, 1e-3) / 3.4, 0, 1);
    const [h0, h1] = this.hit; this.dark = h0 > 1 ? 0 : smooth(h0 - 0.08, h0 - 0.02, this.t) * (1 - smooth(h1 + 0.01, h1 + 0.07, this.t)); this.put(cam, this.p, this.e.x, this.e.y, fov); return true;
  }
  private put(cam: THREE.PerspectiveCamera, at: THREE.Vector3, pitch: number, yaw: number, fov: number): void {
    cam.position.copy(at); cam.rotation.set(pitch, -yaw, 0, 'YXZ'); if (Math.abs(cam.fov - fov) > 1e-3) { cam.fov = fov; cam.updateProjectionMatrix(); } cam.updateMatrixWorld();
  }
  /** Where the lens is after the share `t` of the time: `e` gets how it looks (x up, y to the right), `dist` how far away. */
  private pose(t: number, lean: number, out: THREE.Vector3): void {
    const { from, end } = this, a = Math.log(from.dist + A), b = Math.log(end.dist + A), way = ease(t, clamp((from.speed * this.lasts) / Math.max(0.2, a - b), 0, 2.8)), d = Math.exp(a + (b - a) * way) - A, up = smooth(lean, 1, way), off = wrap(from.yaw - end.yaw), turn = ease(t / TURNS, Math.abs(off) > 0.02 ? clamp((-from.spin * this.lasts * TURNS) / off, 0, 2.8) : 0);
    const pitch = -Math.PI / 2 + (end.pitch + Math.PI / 2) * up, yaw = end.yaw + off * (1 - turn), k = smooth(0.2, 1, way), c = Math.cos(pitch), x = from.x + (this.to.x - from.x) * k, y = this.ground + (this.to.y - this.ground) * k, z = from.z + (this.to.z - from.z) * k;
    out.set(x - Math.sin(yaw) * c * d, y - Math.sin(pitch) * d, z + Math.cos(yaw) * c * d); this.e.x = pitch; this.e.y = yaw; this.dist = d;
  }
  /** The curve without a wall in it; under a roof there is none, and the lens passes that in the dark. */
  private choose(): void {
    const { world, p, q, rig } = this, f = this.f; let best = LEANS[0], least = Infinity;
    for (const lean of LEANS) {
      let bad = 0, first = 2, last = 2; this.pose(0.25, lean, q);
      for (let i = 1; i <= SAMPLES; i++) {
        const t = 0.25 + (0.75 * i) / SAMPLES; this.pose(t, lean, p); f.subVectors(p, q); const l = f.length(), under = p.y > this.ground + EAVES && p.y < this.roof(p.x, p.z) + 1.5;
        if (l > 0.01) { if (under || world.raycast(q, f.multiplyScalar(1 / l), l + 0.3)) { bad += 10; if (first > 1) first = t - 0.75 / SAMPLES; last = t; } if (p.y < world.groundHeight(p.x, p.z) + 0.3) bad += 10; if (rig.crowns?.among(p.x, p.y, p.z)) bad += this.dist < 14 ? 1 : this.dist < 40 ? 0.4 : 0; } q.copy(p);
      }
      if (bad < least) { least = bad; best = lean; this.hit = [first, last]; } if (bad < 0.5) break;
    }
    this.lean = best;
  }
}
