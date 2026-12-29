import * as THREE from 'three';
import type { GameContext } from '../../../core/types.ts';
import type { PlayerSystem } from '../../../player/player.ts';
import { G } from '../../../render/globals.ts';
import { clamp } from './moving.ts';

/** From the joint of the head to a place just before his eyes. */
const EYES = { f: new THREE.Vector3(0, 0.086, 0.118), m: new THREE.Vector3(0, 0.09, 0.128) } as const, HEAD = 15, HEAD_Q = 20;
const Q = new THREE.Quaternion(), V = new THREE.Vector3(), W = new THREE.Vector3(), M = new THREE.Matrix4();
interface Figure { animator: { skeleton: { P: Float32Array; D: Float32Array } }; info: { gender: 'f' | 'm' }; object3D: THREE.Object3D; eyes?: boolean; solid?: boolean }

/**
 * Out of his own eyes one sees what his hands do, as in life: the lens moves the few centimetres from where it otherwise is to the place before his eyes, and from there his own body is drawn, arms, sleeves and all.
 * The figure itself holds everything a little higher and farther out meanwhile (acting.ts), for a picture ends where the eyes of a real person do not.
 */
export class Eyes {
  private on = false; private k = 0; private off0 = new THREE.Vector3(); private lens = (dt: number): void => this.moves(dt); private near = false;
  constructor(private player: PlayerSystem, private ctx: GameContext) {}
  private get figure(): Figure | null { const f = this.player.figure as unknown as Figure | null; return f?.animator?.skeleton && f.info ? f : null; }

  /** Called in every frame after the player's own turn. The lens when it stands in for his eyes, otherwise null. */
  see(_dt: number, first: boolean): THREE.Camera | null {
    const f = this.figure, { lenses } = this.player; if (!f) return null; if (first && !this.on) { this.on = true; this.k = 0; this.off0.set(0, 0, 0); lenses.push(this.lens); }
    if (!this.on) return null; if (!first) { this.off(); return null; }
    if (this.near) { f.eyes = false; f.solid = true; const o = f.object3D.position, u = (G as unknown as { uEmCarried?: THREE.IUniform<THREE.Matrix4> }).uEmCarried; if (u) u.value.makeScale(1 / 0.75, 1 / 1.05, 1 / 0.75).multiply(M.makeTranslation(-o.x, -o.y - 1.04, -o.z)); } else f.solid = false; return this.ctx.camera;
  }
  off(): void { if (!this.on) return; this.on = this.near = false; const l = this.player.lenses, i = l.indexOf(this.lens), f = this.figure; if (i >= 0) l.splice(i, 1); if (f) f.solid = false; }
  /** Right after the rig: from its place to the one before his eyes, and with them wherever his head goes, but not with every little shake of it. */
  private moves(dt: number): void {
    const f = this.figure, c = this.ctx.camera; if (!f || !this.player.firstPerson || !this.player.cameraEnabled) return; const { P, D } = f.animator.skeleton; this.k = Math.min(1, this.k + dt / 0.35); Q.set(D[HEAD_Q], D[HEAD_Q + 1], D[HEAD_Q + 2], D[HEAD_Q + 3]); V.copy(EYES[f.info.gender]).applyQuaternion(Q); V.x += P[HEAD]; V.y += P[HEAD + 1]; V.z += P[HEAD + 2]; V.applyMatrix4(f.object3D.matrixWorld).sub(c.position);
    const o = this.off0; o.lerp(V, 1 - Math.exp(-(3 + 9 * this.k) * dt)); W.copy(o); c.position.add(W); c.updateMatrixWorld(); this.near = V.distanceTo(o) < 0.03 && clamp(this.k, 0, 1) >= 1;
  }
}
