import * as THREE from 'three';
import type { PropField, PropNode } from '../../../world/props/field.ts';
import { INST } from '../../../world/props/material.ts';
import { gripOf, type Grip } from './moving.ts';

/**
 * The little bottle, its cap and the wand, put together from the parts of the prop library (tools/props/handheld.py: the numbers here are the ones over there, in metres), and how hands hold them.
 * Whatever one holds is stored ten times too large: its node gets the scale 0.1 and hangs in a plain group, and nothing hangs under a node. Everywhere +Y is up, +Z ahead and +X to the left of whoever holds it.
 */
export const BOTTLE = { /** Where the cap sits, how far it comes up while it is unscrewed, and by how much it is turned for that, radians. */ seat: 0.1035, rise: 0.0053, turns: (4 / 3) * 2 * Math.PI, /** The rim, half of its opening. */ rim: 0.118, neck: 0.0215, /** The liquid: where it begins, how high it stands when the bottle is full. */ floor: 0.003, full: 0.073 } as const;
export const WAND = { /** From between the fingers to the middle of the ring; the film in it, and the outer edge of the ring. */ ring: 0.078, film: 0.016, edge: 0.0195, /** Its origin over the bottom of the bottle when it stands in there, and when he dips it. */ stands: 0.1012, dips: 0.122 } as const;

/** The holds were found with the hands of the figures themselves, closed as src/characters closes them: every finger that belongs there touches, none goes in deeper than soft skin gives way, and wrist and elbow are where they are comfortable. All women have the same hands here, and all men. */
type Sex = 'f' | 'm';
const L: [number, number, number] = [0.22, -0.65, -0.72];
const GRIPS: Record<'bottle' | 'wand' | 'cap', Record<Sex, Grip>> = {
  bottle: { f: gripOf({ at: [0.02, 0.023, -0.0104], fingers: [0.267, 0.337, 0.903], palm: [-0.942, -0.106, 0.318], curl: [0.2, 0.412, 0.473], elbow: L }, [0.0469, 0.1463, 0.0319]), m: gripOf({ at: [0.0297, 0.0249, -0.0009], fingers: [0.381, 0.312, 0.87], palm: [-0.924, 0.107, 0.367], curl: [0.2, 0.437, 0.483], elbow: L }, [0.0464, 0.1376, 0.0089]) },
  wand: { f: gripOf({ at: [0.0313, -0.0448, 0.0141], fingers: [0.14, 0.62, 0.772], palm: [-0.143, 0.784, -0.604], curl: [0.25, 0.707, 0.772] }, [-0.0066, 0.0227, 0.0086]), m: gripOf({ at: [0.0295, -0.0348, 0.0232], fingers: [-0.016, 0.493, 0.87], palm: [0.184, 0.857, -0.482], curl: [0.25, 0.739, 0.786] }, [-0.0004, 0.0761, 0.0294]) },
  cap: { f: gripOf({ at: [-0.0099, 0.0369, -0.0387], fingers: [0.357, 0.05, 0.933], palm: [-0.576, -0.774, 0.262], curl: [0.2, 0.244, 0.273], elbow: [-0.85, -0.45, 0.2] }, [-0.0224, -0.0183, 0.0432]), m: gripOf({ at: [-0.0112, 0.0414, -0.0147], fingers: [0.445, 0.025, 0.895], palm: [-0.443, -0.863, 0.244], curl: [0.2, 0.298, 0.351], elbow: [-0.85, -0.45, 0.2] }, [-0.0282, -0.0515, 0.0243]) },
};
/** Where the tip of the thumb is when it touches nothing, from the palm. */
const FREE: Record<Sex, { left: THREE.Vector3; right: THREE.Vector3 }> = { f: { left: new THREE.Vector3(-0.0658, -0.0095, -0.0026), right: new THREE.Vector3(0.0658, -0.0095, -0.0026) }, m: { left: new THREE.Vector3(-0.0682, -0.0177, 0.0077), right: new THREE.Vector3(0.0682, -0.0177, 0.0077) } };
export interface Hands { bottle: Grip; wand: Grip; cap: Grip; free: { left: THREE.Vector3; right: THREE.Vector3 } }
const all = (g: Sex): Hands => ({ bottle: GRIPS.bottle[g], wand: GRIPS.wand[g], cap: GRIPS.cap[g], free: FREE[g] }), HANDS: Record<Sex, Hands> = { f: all('f'), m: all('m') };
export const handsOf = (g: Sex): Hands => HANDS[g];

const node = (f: PropField, kind: string, to: THREE.Object3D, y = 0, colour?: number): PropNode => { const n = f.node(kind, colour, INST.HELD); n.scale.setScalar(0.1); n.position.y = y; to.add(n); return n; };
const group = (name: string): THREE.Group => { const g = new THREE.Group(); g.name = name; g.matrixAutoUpdate = false; return g; };

/** All three. They are in the scene as long as somebody has them in his hands. */
export class Things {
  /** Stands on its origin. */ readonly bottle = group('bubbles'); /** Origin where it sits on the neck. */ readonly cap = group('bubbles-cap'); /** Origin between thumb and finger, +Y along the stem to the ring, whose axis is Z. */ readonly wand = group('bubbles-wand'); private soap: PropNode; private field: PropField; private was = -1;
  constructor(field: PropField, private scene: THREE.Scene) { this.field = field; node(field, 'bub_bottle', this.bottle); this.soap = node(field, 'bub_soap', this.bottle, BOTTLE.floor); node(field, 'bub_cap', this.cap, 0, 0x1f3f8f); node(field, 'bub_wand', this.wand, 0, 0xf4b51f); }
  /** Whether each of them is to be seen. */
  show(bottle: boolean, cap: boolean, wand: boolean): void { this.shown(this.bottle, bottle); this.shown(this.cap, cap); this.shown(this.wand, wand); } private shown(o: THREE.Object3D, on: boolean): void { if (on === !!o.parent) return; if (on) this.scene.add(o); else o.removeFromParent(); }
  /** Liquid left, 0 … 1. */ level(k: number): void { if (k !== this.was) { this.was = k; this.soap.scale.y = 0.1 * k; } }
  /** Their places are written into `matrix` by whoever moves them. */ placed(): void { if (this.bottle.parent) this.bottle.updateMatrixWorld(true); if (this.cap.parent) this.cap.updateMatrixWorld(true); if (this.wand.parent) this.wand.updateMatrixWorld(true); }
  dispose(): void { this.show(false, false, false); for (const o of [this.bottle, this.cap, this.wand]) this.field.release(o); }
}
