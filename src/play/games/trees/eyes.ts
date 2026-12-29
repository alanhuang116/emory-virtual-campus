import * as THREE from 'three';
import type { GameContext } from '../../../core/types.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import { G } from '../../../render/globals.ts';

/** From the joint of the head to a place just before his eyes; the right one is so far beside it. */
const EYES = { f: new THREE.Vector3(0, 0.086, 0.118), m: new THREE.Vector3(0, 0.09, 0.128) } as const, RIGHT = -0.031, HEAD = 15, TURNED = 20;
const V = new THREE.Vector3(), W = new THREE.Vector3(), Q = new THREE.Quaternion(), M = new THREE.Matrix4(), CARRIED = G as unknown as { uEmCarried?: THREE.IUniform<THREE.Matrix4> };
/** No box: everything lies outside. */ const NOTHING = new THREE.Matrix4().set(0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1);
/** How wide, high and long the box is that reaches from his eyes through the instrument into the scene, as far as the trees that he looks at (half of each, metres). */ const BEAM = { x: 12, y: 10, z: 40 } as const;
interface Figure { animator?: { skeleton: { P: Float32Array; D: Float32Array } }; info?: { gender: 'f' | 'm' }; object3D: THREE.Object3D; eyes?: boolean; solid?: boolean }

/**
 * Out of his own eyes he sees his hands with the instrument in them, as in life: the lens goes the few centimetres from where it otherwise is to the place before his eyes, and from there his own body is drawn, sleeves and all.
 * That is so while the thing is out of the bag and before him. With the arm down beside the hip there is nothing to see of it, and everything is as on any other walk.
 */
export class Eyes {
  /** The lens is where his eyes are, so he is drawn whole. */ near = false; private whole = false; private readonly at = new THREE.Vector3(); /** Whether the lens was to be there in the last frame, and seconds since that changed. */ private went = false; private since = 0; /** Seconds since his hand began to sink out of the picture, or less than nothing. */ private gone = -1; private sank = false; private odd = 0; private readonly beam = new THREE.Matrix4();
  constructor(private readonly ctx: GameContext, private readonly player: PlayerSystem) {}
  /** The lens is not yet back where it otherwise is. */ get away(): boolean { return this.whole || this.at.lengthSq() > 1e-7; }
  /** He looks out of his own eyes. */ get first(): boolean { const p = this.player; return p.firstPerson && p.rig.hidden && p.cameraEnabled && !p.riding; }
  private get figure(): Figure | null { return this.player.figure as unknown as Figure | null; }

  /** Right after the rig has put the lens into its place, in every frame. `up`: 0 … 1, how near the eyepiece is to his right eye. `soft`: it sets out without haste, for he stands still and nothing else moves. */
  lens(dt: number, busy: boolean, up: number, soft = false): void {
    if (busy !== this.went) { this.went = busy; this.since = 0; } this.since += dt;
    const f = this.figure, s = f?.animator?.skeleton, c = this.ctx.camera, { at } = this; if (!s || !f!.info || !this.player.firstPerson || !this.player.cameraEnabled || (!busy && at.lengthSq() < 1e-8)) { this.off(); return; } V.set(0, 0, 0);
    if (busy) { V.copy(EYES[f!.info.gender]); V.x += RIGHT * up; V.applyQuaternion(Q.fromArray(s.D as unknown as number[], TURNED)).add(W.fromArray(s.P as unknown as number[], HEAD)).applyMatrix4(f!.object3D.matrixWorld).sub(c.position); } at.lerp(V, 1 - Math.exp(-(busy ? 16 : 7) * (soft ? Math.min(1, this.since / 0.3) : 1) * dt)); this.near = busy && this.first && at.distanceTo(V) < 0.03; c.position.add(at); c.updateMatrixWorld();
  }
  /** After the player's own turn, which draws nothing but his shadow when he looks out of his own eyes. `sinks`: the instrument is on its way down, out of the picture. */
  shows(dt: number, sinks: boolean): void {
    const f = this.figure, u = CARRIED.uEmCarried, starts = sinks && this.near && !this.sank; this.sank = sinks; if (this.near && f) { f.eyes = false; f.solid = this.whole = true; } else if (this.whole) { this.whole = false; if (f) f.solid = false; } if (!u || !f || !this.first) { this.gone = -1; return; }
    // What goes along with the lens is no longer nothing: the smoothing of edges asks for that. And what the hand has just uncovered must not be mixed with pictures that still show it, or a pale one would hang over the meadow for some more frames (as in guess/eyes.ts). In a box around him the past counts less while he moves;
    // so for this moment the box reaches from his eyes into the scene, and trembles by a centimetre along this line, where nobody sees it. Before and after there is none for one frame, for nobody could say where the one was in the other.
    if (starts) { this.gone = 0; this.beam.copy(this.ctx.camera.matrixWorld).multiply(M.makeTranslation(0, 0, -BEAM.z)).multiply(M.makeScale(BEAM.x, BEAM.y, BEAM.z)); u.value.copy(NOTHING); return; }
    if (this.gone >= 0) { this.gone += dt; if (this.gone > 0.4) { this.gone = -1; u.value.copy(NOTHING); return; } u.value.copy(this.beam).multiply(M.makeTranslation(0, 0, this.odd++ % 6 < 3 ? 0.01 / BEAM.z : 0)).invert(); return; }
    if (this.near) { const o = f.object3D.position; u.value.makeScale(1 / 0.75, 1 / 1.05, 1 / 0.75).multiply(M.makeTranslation(-o.x, -o.y - 1.04, -o.z)); }
  }
  /** At once. */ off(): void { if (this.whole) { this.whole = false; const f = this.figure; if (f) f.solid = false; } this.near = this.sank = false; this.gone = -1; this.at.set(0, 0, 0); }
}
