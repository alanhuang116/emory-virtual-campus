import * as THREE from 'three';
import type { GameContext } from '../../../core/types.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import { G } from '../../../render/globals.ts';

/** From the joint of the head to a place just before his eyes. */
const EYES = { f: new THREE.Vector3(0, 0.086, 0.118), m: new THREE.Vector3(0, 0.09, 0.128) } as const, HEAD = 15, TURNED = 20;
const V = new THREE.Vector3(), W = new THREE.Vector3(), Q = new THREE.Quaternion(), RIGHT = new THREE.Vector3(1, 0, 0), M = new THREE.Matrix4(), CARRIED = G as unknown as { uEmCarried?: THREE.IUniform<THREE.Matrix4> };
/** No box: everything lies outside. */ const NOTHING = new THREE.Matrix4().set(0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1);
/** How wide, high and long the box is that reaches from his eyes through the telephone into the scene (half of each, metres), and how far it looks down (radians). */
const BEAM = { x: 0.9, y: 1.5, z: 7, down: 0.2 } as const;
interface Figure { animator?: { skeleton: { P: Float32Array; D: Float32Array } }; info?: { gender: 'f' | 'm' }; object3D: THREE.Object3D; eyes?: boolean; solid?: boolean; overhead?(m: null): void }

/**
 * Out of his own eyes he sees the hand with the telephone as one does in life: the lens goes the few centimetres from the middle of his body, where it otherwise is, to the place before his eyes, and from there his own arm is drawn, sleeve and all.
 * He also bows his head a little over what he holds, or a good deal, if he was looking up. As soon as the hand is down again everything is as it was.
 */
export class Eyes {
  /** The hand is on its way up, or up. */ busy = false; /** The lens is where his eyes are, so he is drawn whole. */ private near = false; private whole = false; private readonly at = new THREE.Vector3(); private bow = 0; private soon = 0; /** The hand goes down with it: seconds since then, or less than nothing. */ private gone = -1; private odd = false; private readonly beam = new THREE.Matrix4();
  constructor(private readonly ctx: GameContext, private readonly player: PlayerSystem) {}
  /** He looks out of his own eyes, standing or walking. */ get first(): boolean { const p = this.player; return p.firstPerson && p.rig.hidden && p.cameraEnabled && !p.riding; }
  private get figure(): Figure | null { return this.player.figure as unknown as Figure | null; }

  /** Right after the rig has put the lens into its place, in every frame. */
  lens(dt: number): void {
    const f = this.figure, s = f?.animator?.skeleton, c = this.ctx.camera, { at, player: q } = this, busy = this.busy && this.first; if (!s || !f!.info || !q.cameraEnabled || q.riding || (!busy && at.lengthSq() < 1e-8 && Math.abs(this.bow) < 1e-4)) { this.off(); return; }
    V.set(0, 0, 0); if (busy) V.copy(EYES[f!.info.gender]).applyQuaternion(Q.fromArray(s.D as unknown as number[], TURNED)).add(W.fromArray(s.P as unknown as number[], HEAD)).applyMatrix4(f!.object3D.matrixWorld).sub(c.position);
    at.lerp(V, 1 - Math.exp(-(busy ? 15 : 7) * dt)); this.near = busy && at.distanceTo(V) < 0.03; const p = q.rig.pitch, k = 1 - Math.exp(-(busy ? 17 : 10) * dt), to = busy && !q.rig.calm ? -(0.2 * THREE.MathUtils.smoothstep(p, -0.6, -0.1) + 0.55 * Math.max(0, p)) : 0;
    this.soon += (to - this.soon) * k; this.bow += (this.soon - this.bow) * k; c.position.add(at); c.quaternion.multiply(Q.setFromAxisAngle(RIGHT, this.bow)); c.updateMatrixWorld();
  }
  /** After the player's own turn, which draws nothing but his shadow when he looks out of his own eyes. `leaves`: the telephone is on its way out of the picture. */
  shows(dt: number, leaves: boolean): void {
    const f = this.figure, u = CARRIED.uEmCarried; if (this.near && f) { f.eyes = false; f.solid = this.whole = true; f.overhead?.(null); /* there is an umbrella in his hand already */ } else if (this.whole) { this.whole = false; if (f) f.solid = false; } if (!u || !f || !this.first) { this.gone = -1; return; }
    // What goes along with the lens is no longer nothing: the smoothing of edges asks for that. And what the telephone has just uncovered must not be mixed with pictures that still show it, or a pale one would hang over the meadow for some more frames. In a box around him the past counts less while he moves;
    // so for this moment the box reaches from his eyes through the place of the telephone far into the scene, and trembles a little along this line, where nobody sees it. Before and after there is none for one frame, for nobody could say where the one was in the other.
    if (leaves && this.near && this.gone < 0) { this.gone = 0; this.beam.copy(this.ctx.camera.matrixWorld).multiply(M.makeRotationX(-BEAM.down)).multiply(M.makeTranslation(0, 0, -BEAM.z)).multiply(M.makeScale(BEAM.x, BEAM.y, BEAM.z)); u.value.copy(NOTHING); return; }
    if (this.gone >= 0) { this.gone += dt; if (this.gone > 0.45) { this.gone = -1; u.value.copy(NOTHING); return; } this.odd = !this.odd; u.value.copy(this.beam).multiply(M.makeTranslation(0, 0, this.odd ? 0.0014 : 0)).invert(); return; }
    if (this.near) { const o = f.object3D.position; u.value.makeScale(1 / 0.75, 1 / 1.05, 1 / 0.75).multiply(M.makeTranslation(-o.x, -o.y - 1.04, -o.z)); }
  }
  /** At once. */ off(): void { if (this.whole) { this.whole = false; const f = this.figure; if (f) f.solid = false; } this.near = false; this.gone = -1; this.at.set(0, 0, 0); this.bow = this.soon = 0; }
}
