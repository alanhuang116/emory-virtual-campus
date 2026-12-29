import * as THREE from 'three';
import type { Trio } from '../contracts.ts';
import type { Hold } from '../hands.ts';

/** Four arms on hinges, four motors with two folding blades each, a camera on three axles, lamps. Origin in the middle of the body; +Y up, +Z ahead, +X to its left; metres. */
export interface Craft {
  object: THREE.Object3D;
  /** 0 folded … 1 out, for the front and the rear pair. */ arms(front: number, rear: number): void;
  /** Turns the blades on by `dt`; 0 … 1 of their full speed. */ spin(dt: number, power: number): void;
  /** Where the camera looks, against the body: up and to the left positive. */ look(pitch: number, yaw: number, roll: number): void;
  /** 0 … 1: the strips along the body, the lamps at the ends of the arms, the lamp beside the lens. */ lamps(strip: number, ends: number, status: number): void;
  /** The four small lamps on its back: how full it is, 0 … 1. */ battery?(level: number): void;
  /** The lens, and how the open palm carries it from below. */ lens: THREE.Vector3; palm: Hold; dispose(): void;
  /** How the right hand of this build has it on the way from the bag, 0, where it is folded and taken at its edge, to the open palm, 1. The same object every time. */ carry?(build: 'f' | 'm', k: number): Carry;
}
/** `tip`: where the tip of the thumb goes, seen from the hand (across, along the fingers, out of the palm); `loose`: where it would be by itself. */
export interface Carry extends Hold { tip: Trio; loose: Trio }
/** Origin between the hands; +Y out of its face, +Z away from whoever holds it, +X to the left. */
export interface Remote { object: THREE.Object3D; /** Each −1 … 1: to the right, ahead. */ sticks(lx: number, ly: number, rx: number, ry: number): void; /** Where the tips of the thumbs go, so that they are on the sticks as those are now. */ thumbs: readonly [THREE.Vector3, THREE.Vector3]; left: Hold; right: Hold; /** From now on hands of this build hold it. */ fit?(build: 'f' | 'm'): void; /** 0 … 1 */ glow(on: number): void; /** 0 folded … 1 out. */ aerials?(out: number): void; /** The glass with the picture. */ screen?: THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>; /** Buttons on its face, that for the way home first. */ buttons?: readonly THREE.Object3D[]; dispose(): void }

const box = (w: number, h: number, d: number, m: THREE.Material, x = 0, y = 0, z = 0): THREE.Mesh => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); b.castShadow = b.receiveShadow = true; return b; };

/** Plain stand-ins with the measures of the real models, until the library has those. */
export function plainCraft(): Craft {
  const object = new THREE.Group(), shell = new THREE.MeshStandardMaterial({ color: 0x3a3e45, roughness: 0.5 }), dark = new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.4 }), glow = new THREE.MeshBasicMaterial({ color: 0x000000 }), white = new THREE.MeshBasicMaterial({ color: 0x000000 }), red = new THREE.MeshBasicMaterial({ color: 0x000000 }); object.name = 'drone'; object.userData.moves = true;
  object.add(box(0.064, 0.044, 0.172, shell), box(0.002, 0.003, 0.09, glow, 0.0325, 0.004, 0.0), box(0.002, 0.003, 0.09, glow, -0.0325, 0.004, 0.0)); const eye = new THREE.Group(); eye.position.set(0, -0.02, 0.066); eye.add(box(0.03, 0.03, 0.03, dark)); object.add(eye); const blades: THREE.Object3D[] = [], hinges: THREE.Object3D[] = [];
  for (const [i, [hx, hy, hz, mx, my, mz]] of ([[0.033, 0.004, 0.055, 0.119, 0.004, 0.095], [-0.033, 0.004, 0.055, -0.119, 0.004, 0.095], [0.03, -0.007, -0.06, 0.108, 0.005, -0.092], [-0.03, -0.007, -0.06, -0.108, 0.005, -0.092]] as const).entries()) {
    const h = new THREE.Group(), dx = mx - hx, dy = my - hy, dz = mz - hz, l = Math.hypot(dx, dy, dz), a = box(0.014, 0.012, l, shell, dx / 2, dy / 2, dz / 2); h.position.set(hx, hy, hz); a.lookAt(dx, dy, dz); a.position.set(dx / 2, dy / 2, dz / 2); h.add(a, box(0.022, 0.026, 0.022, dark, dx, dy + 0.006, dz), box(0.01, 0.006, 0.006, i < 2 ? white : red, dx, dy - 0.01, dz)); const p = new THREE.Group(); p.position.set(dx, dy + 0.021, dz); p.add(box(0.152, 0.002, 0.014, dark)); h.add(p); blades.push(p); hinges.push(h); object.add(h);
  }
  const ice = new THREE.Color(0x9fe0ff), at = [Math.PI * 0.62, Math.PI * 0.55]; return {
    object, arms(f, r) { hinges[0].rotation.y = (1 - f) * at[0]; hinges[1].rotation.y = -(1 - f) * at[0]; hinges[2].rotation.y = -(1 - r) * at[1] * 0.5; hinges[3].rotation.y = (1 - r) * at[1] * 0.5; }, spin(dt, power) { for (const [i, b] of blades.entries()) b.rotation.y += (i === 0 || i === 3 ? 1 : -1) * power * 170 * dt; },
    look(pitch, yaw, roll) { eye.rotation.set(-pitch, yaw, -roll, 'YXZ'); }, lamps(s, e, t) { glow.color.copy(ice).multiplyScalar(s * 2); white.color.setScalar(e * 3); red.color.setRGB(e * 3, 0.05 * e, 0.05 * e); void t; }, lens: new THREE.Vector3(0, -0.02, 0.085), palm: { at: [0, -0.012, -0.005], fingers: [0, 0, 1], palm: [0, 1, 0], curl: [0.1, 0.12, 0.12] }, dispose() { object.removeFromParent(); },
  };
}
export function plainRemote(): Remote {
  const object = new THREE.Group(), shell = new THREE.MeshStandardMaterial({ color: 0x4a4e55, roughness: 0.55 }), dark = new THREE.MeshStandardMaterial({ color: 0x15171a, roughness: 0.4 }), lit = new THREE.MeshBasicMaterial({ color: 0x07121f }); object.name = 'remote'; object.userData.moves = true; object.add(box(0.172, 0.034, 0.105, shell), box(0.118, 0.002, 0.07, lit, 0, 0.018, 0.012)); const sticks: THREE.Object3D[] = [];
  for (const s of [1, -1]) { const g = new THREE.Group(); g.position.set(s * 0.07, 0.016, 0.002); g.add(box(0.005, 0.012, 0.005, dark, 0, 0.006, 0), box(0.013, 0.004, 0.013, dark, 0, 0.013, 0)); object.add(g); sticks.push(g); }
  const thumbs = [new THREE.Vector3(), new THREE.Vector3()] as const, tip = (): void => { for (let i = 0; i < 2; i++) thumbs[i].set(0, 0.017, 0).applyEuler(sticks[i].rotation).add(sticks[i].position); }, hold = (s: number): Hold => ({ at: [s * 0.078, -0.014, -0.018] as Trio, fingers: [-s * 0.45, -0.25, 0.85], palm: [-s * 0.8, 0.55, -0.1], curl: [0.35, 0.5, 0.62], elbow: [s * 0.55, -1, -0.15] });
  tip(); return { object, sticks(lx, ly, rx, ry) { sticks[0].rotation.set(ly * 0.38, 0, lx * 0.38); sticks[1].rotation.set(ry * 0.38, 0, rx * 0.38); tip(); }, thumbs, left: hold(1), right: hold(-1), glow(on) { lit.color.setRGB(0.05 + 0.1 * on, 0.1 + 0.45 * on, 0.16 + 0.7 * on); }, dispose() { object.removeFromParent(); } };
}
