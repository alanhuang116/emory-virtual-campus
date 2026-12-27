import * as THREE from 'three';
import type { Bicycle, Shuttle } from '../../play/contracts.ts';
import type { PropField, PropNode } from './field.ts';
import { INST, roadBits } from './material.ts';

const V = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
/** Numbers of tools/props/cycle.py. */
const RADIUS = 0.345, HALF = 0.53, HEAD = (70.5 * Math.PI) / 180, RAKE = 0.05, CRANK = 0.17, STANCE = 0.135, BB = V(0, 0.285, -0.084);
const AXIS = V(0, Math.sin(HEAD), -Math.cos(HEAD)), AHEAD = V(0, Math.cos(HEAD), Math.sin(HEAD)), PIVOT = V(0, RADIUS, HALF).addScaledVector(AHEAD, -RAKE).addScaledVector(AXIS, 0.4);

/** The stand: its hinge, the axis askew in it, the turn from standing to folded, and the spot of its foot that meets the ground, seen from the hinge. */
const STAND = V(0.04, 0.2655, -0.15), HINGE = V(0.9755, 0.1569, -0.1546).normalize(), SWING = (104.1 * Math.PI) / 180, FOOT = V(0.0971, -0.2562, 0.018);

/** The bicycle of the contract, plus what is handy: `grips` turn with the bars (their world positions are always right), `setStand` turns the kickstand (0 folded under the chain stay … 1 down), `foot` tells where its foot then is, `setLights` puts the lamps on. */
export interface CityBicycle extends Bicycle { grips: [THREE.Object3D, THREE.Object3D]; setStand(down: number): void; foot(down: number, out: THREE.Vector3): THREE.Vector3; setLights(on: boolean): void }

/**
 * Hierarchy: object → frame, rear wheel, cranks → pedals, stand, and a tilted `head` → steering → bars with fork, front wheel, grips.
 * `steering.rotation.y` turns the bars (positive = left) about the real, inclined steering axis; `wheels[i].rotation.x`, `cranks.rotation.x` and `pedals[i].rotation.x` turn about the axles.
 */
export function makeBicycle(f: PropField, colour: number): CityBicycle {
  const object = new THREE.Group(), parts: PropNode[] = [], part = (type: string, to: THREE.Object3D, x = 0, y = 0, z = 0) => { const n = f.node(type, colour); n.position.set(x, y, z); parts.push(n); to.add(n); return n; }; object.name = 'bicycle';
  part('cyc_frame', object); const rear = part('cyc_wheelr', object, 0, RADIUS, -HALF), cranks = part('cyc_cranks', object, BB.x, BB.y, BB.z), left = part('cyc_pedal', cranks, STANCE, 0, -CRANK), right = part('cyc_pedal', cranks, -STANCE, 0, CRANK), stand = part('cyc_stand', object, STAND.x, STAND.y, STAND.z);
  const head = new THREE.Group(); head.position.copy(PIVOT); head.rotation.x = HEAD - Math.PI / 2; object.add(head); const steering = part('cyc_bars', head), into = new THREE.Matrix4().compose(PIVOT, head.quaternion, V(1, 1, 1)).invert(), hub = V(0, RADIUS, HALF).applyMatrix4(into), front = part('cyc_wheel', steering, hub.x, hub.y, hub.z);
  const bars: [THREE.Vector3, THREE.Vector3] = [V(0.309, 1.033, 0.172), V(-0.309, 1.033, 0.172)], grips = bars.map((b) => { const g = new THREE.Object3D(); g.position.copy(b).applyMatrix4(into); steering.add(g); return g; }) as [THREE.Object3D, THREE.Object3D];
  const setStand = (down: number) => { stand.quaternion.setFromAxisAngle(HINGE, SWING * (1 - down)); }, foot = (down: number, out: THREE.Vector3) => out.copy(FOOT).applyAxisAngle(HINGE, SWING * (1 - down)).add(STAND); setStand(0);
  return { object, wheels: [front, rear], steering, cranks, pedals: [left, right], wheelRadius: RADIUS, wheelbase: HALF * 2, seat: V(0, 0.962, -0.3), bars, crank: BB.clone(), crankLength: CRANK, stance: STANCE, grips, setStand, foot, setLights: (on) => { for (const p of parts) p.bits = on ? INST.LIGHTS : 0; } };
}

/** Numbers of tools/props/shuttle.py: the leaves of the two doors [hinge x, z, +1 front leaf or -1 rear leaf, width / leaf width], and the steering wheel. */
const LEAVES = [[1.262, -4.85, 1, 1], [1.262, -3.85, -1, 1], [1.268, -0.65, 1, 1.16], [1.268, 0.51, -1, 1.16]], DOORSTEP = 0.376, HELM = V(-0.66, 1.1, -4.585), LEAN = 0.44, EYE = 0.74;

/** The shuttle of the contract, plus what is handy. Origin on the ground under the rear axle, front toward +Z, left is +X. */
export interface CampusShuttle extends Shuttle {
  /** `heading` of a seat counts clockwise like all headings of the game: 0 looks straight ahead, 270 to the left. */ seats: { eye: THREE.Vector3; heading: number }[]; /** The same seats in the frame of `cabin`: x, top of the cushion, z, heading. */ cushions: readonly (readonly [number, number, number, number])[];
  /** For a figure at the wheel, own frame: the seat under the hips, the middle of the steering wheel, its radius and how far it leans toward the driver (radians). */ driver: { seat: THREE.Vector3; helm: THREE.Vector3; rim: number; lean: number };
  /** Turns with the front wheels by itself. */ helm: THREE.Object3D; setBrake(on: boolean): void; /** The indicator winks: -1 left, 1 right, 0 off. */ setTurn(side: number): void;
}
/**
 * Hierarchy: object → steered[0 left, 1 right] → front wheels; rear wheels; and `cabin`, the library's bus frame (front toward -Z), with body, four door leaves and the steering wheel.
 * `wheels[i].rotation.x` grows while driving forward, `steered[i].rotation.y` is positive to the left.
 */
export function makeShuttle(f: PropField, height?: (x: number, z: number) => number, colour = 0xf1f1ec): CampusShuttle {
  const object = new THREE.Group(), cabin = new THREE.Group(), T = f.lib.types, bus = T[f.lib.index.get('bus')!], [zf, zr, half, r] = bus.axles!, own = (x: number, y: number, z: number) => V(-x, y, zr - z); object.name = 'shuttle'; cabin.rotation.y = Math.PI; cabin.position.z = zr; object.add(cabin);
  const body = f.node('shuttle', colour); cabin.add(body); const wheels: THREE.Object3D[] = [], steered: THREE.Object3D[] = [];
  for (const z of [zf, zr]) for (const side of [1, -1]) { const at = new THREE.Group(), w = new THREE.Group(), n = f.node('bus:wheel', colour); at.position.set(side * half, r, zr - z); if (side < 0) n.rotation.y = Math.PI; w.add(n); at.add(w); object.add(at); wheels.push(w); if (z === zf) steered.push(at); }
  const doors = LEAVES.map(([x, z, k, w]) => { const n = f.node(k > 0 ? 'shuttle_door' : 'shuttle_doorb', colour); n.position.set(x, DOORSTEP, z); n.scale.x = w; cabin.add(n); return n; });
  const lean = new THREE.Group(), helm = f.node('shuttle_helm'); lean.position.copy(HELM); lean.rotation.x = LEAN; lean.add(helm); cabin.add(lean); const turn = helm.updateMatrixWorld; helm.updateMatrixWorld = function (force?: boolean) { helm.rotation.y = steered[0].rotation.y * 15; turn.call(helm, force); };
  let lights = false, brake = false, turning = 0; const bits = () => { body.bits = (lights ? INST.LIGHTS : 0) | (brake ? INST.BRAKE : 0) | turning; for (const d of doors) d.bits = helm.bits = body.bits; };
  const place = body.updateMatrixWorld, p = V(0, 0, 0), front = bus.box![2] / 2, rise = (a: number) => { p.set(0, 0, -front - a).applyMatrix4(body.matrixWorld); return height!(p.x, p.z) - p.y; };
  body.updateMatrixWorld = function (force?: boolean) { place.call(body, force); if (lights && height) { body.bits = (body.bits & 255) | roadBits(rise(12.5), rise(25)); } }; // the light of the lamps lies on the road
  const setDoors = (open: number) => { const t = Math.min(1, Math.max(0, open)), e = t * t * (3 - 2 * t); doors.forEach((d, i) => { d.rotation.y = -Math.PI / 2 - LEAVES[i][2] * e * 1.52; }); }; setDoors(0); bits();
  const seats = (T[body.kind].eyes ?? []).map(([x, y, z, h]) => { const a = (h * Math.PI) / 180; return { eye: own(x + 0.1 * Math.sin(a), y + EYE, z - 0.1 * Math.cos(a)), heading: h }; });
  return { object, wheels, steered, wheelRadius: r, wheelbase: zr - zf, doors, setDoors, seats, cushions: T[body.kind].eyes ?? [], helm, driver: { seat: own(-0.66, 0.79, -4.13), helm: own(HELM.x, HELM.y, HELM.z), rim: 0.225, lean: LEAN }, setLights: (on) => { lights = on; bits(); }, setBrake: (on) => { brake = on; bits(); }, setTurn: (side) => { turning = side < 0 ? INST.LEFT : side > 0 ? INST.RIGHT : 0; bits(); } };
}
/** A flying disc, 27 cm, origin in its middle, +Y up. */
export function makeDisc(f: PropField): THREE.Object3D { return f.node('disc'); }
