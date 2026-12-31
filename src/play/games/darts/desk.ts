import * as THREE from 'three';
import { frameOf, type Hold } from '../../hands.ts';
import { shoulder, type Build } from './figure.ts';

/**
 * Where somebody stands who writes on a slate that hangs on a wall, and how the chalk lies in the right hand. Nobody writes with a stretched arm, nor with one that is folded up: the elbow is bent by about 112 degrees,
 * it hangs under the hand and a little beside it, and the wrist goes on straight from the forearm. Whether one is tall or small shows only in how far the right shoulder is turned toward the slate, and in the way the chalk points:
 * from below at a figure over one's head, from above at one before the breast.
 */
export interface Desk {
  /** The feet in the lane, x and z, and the way he faces, radians to the left of the board. */ x: number; z: number; turn: number; /** The way into the slate, counted likewise. */ way: number;
  /** The chalk: over the level, to the left of the way into the slate, and how far the hand is turned about it; radians. */ rise: number; aside: number; roll: number;
  /** The back forward and to the left; how far he stands on tiptoe, in metres of an ordinary size; the right shoulder raised, radians. */ lean: number; twist: number; up: number; girdle: number; /** How long the line from the shoulder to the wrist is then, likewise. */ arm: number; /** What is written has its middle here, in the lane. */ readonly at: THREE.Vector3;
}
const DEG = Math.PI / 180, clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x);
/** The feet before the door, from its hinge outward and off it, metres: so far away that the shelf is not in the way. */ const FEET = [0.417, -0.395] as const;
/** How far he turns at most, to the right of the slate and to the left. */ const RIGHT = -32 * DEG, LEFT = 26 * DEG; const BENT = 112 * DEG;
/** The elbow is swung so far outward from hanging straight down under the line from shoulder to hand. */ export const SWUNG = 18 * DEG;
/** From the end of the chalk to its middle. */ export const HALF = 0.03;
const X = new THREE.Vector3(), Y = new THREE.Vector3(), Z = new THREE.Vector3(), W = new THREE.Vector3(), S = new THREE.Vector3(), M = new THREE.Matrix4(), N = new THREE.Matrix4(), H = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0), HIPS = [0, 0, 0];

/** A stick of chalk whose end is at `pen`, pointing `rise` over the level and `yaw` to the left of +Z. */
export function chalkAt(pen: THREE.Vector3, rise: number, yaw: number, out: THREE.Matrix4): THREE.Matrix4 { const c = Math.cos(rise); Z.set(Math.sin(yaw) * c, Math.sin(rise), Math.cos(yaw) * c); X.crossVectors(UP, Z).normalize(); Y.crossVectors(Z, X); return out.makeBasis(X, Y, Z).setPosition(pen.x - Z.x * HALF, pen.y - Z.y * HALF, pen.z - Z.z * HALF); }
/** The wrist of a hand whose palm lies at `m`. */
export function wristOf(b: Build, m: THREE.Matrix4, out: THREE.Vector3): THREE.Vector3 { const e = m.elements, [a, c] = b.palm; return out.set(e[12] - e[4] * a - e[8] * c, e[13] - e[5] * a - e[9] * c, e[14] - e[6] * a - e[10] * c); }

/** `k`: his size; `door`: the frame of the slate in the lane, origin at its hinge, looking to -Z; `tip`: the middle of what he will write, in that frame. */
export function desk(b: Build, hold: Hold, k: number, door: THREE.Matrix4, tip: THREE.Vector3): Desk {
  const high = tip.y - b.shoulder[1] * k, d: Desk = { x: 0, z: 0, turn: 0, way: Math.atan2(door.elements[8], door.elements[10]), rise: clamp(3 + 100 * (high - 0.22), -16, 14) * DEG, aside: 8 * DEG, roll: (13 + (0.25 - tip.x) * 60) * DEG, lean: 0.03, twist: 0.1, up: clamp((high - 0.33) * 0.9, 0, 0.06), girdle: clamp(4 + (high - 0.2) * 60, 4, 12) * DEG, arm: 0, at: tip.clone().applyMatrix4(door) };
  /* the wrist, in the frame of the door, and how far from it the shoulder belongs */ chalkAt(tip, d.rise, d.aside, M).multiply(N.makeRotationZ(d.roll)).multiply(frameOf(hold, H)); wristOf(b, M, W); d.arm = Math.sqrt(b.upper * b.upper + b.fore * b.fore - 2 * b.upper * b.fore * Math.cos(BENT)); const want = d.arm * k; HIPS[1] = d.up; shoulder(b, true, d.lean, d.twist, 0, HIPS, 0, S); S.y += 0.14 * d.girdle; S.multiplyScalar(k);
  const far = (turn: number, z: number): number => { const c = Math.cos(turn), s = Math.sin(turn); return Math.sqrt((S.x * c + S.z * s + FEET[0] - W.x) ** 2 + (S.y - W.y) ** 2 + (S.z * c - S.x * s + z - W.z) ** 2); };
  let turn = RIGHT, z: number = FEET[1]; if (far(RIGHT, z) < want) while (z > -0.6 && far(RIGHT, z) < want) z -= 0.004; else if (far(LEFT, z) > want) turn = LEFT; else { let hi = LEFT; for (let i = 0; i < 16; i++) { const m = (turn + hi) / 2; if (far(m, z) > want) turn = m; else hi = m; } }
  X.set(FEET[0], 0, z).applyMatrix4(door); d.x = X.x; d.z = X.z; d.turn = d.way + turn; return d;
}
