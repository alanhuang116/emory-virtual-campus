import * as THREE from 'three';
import { ease, Flow, type Lead } from './flow.ts';

const P = new THREE.Vector3(), L = new THREE.Vector3(), Q = new THREE.Quaternion(), M = new THREE.Matrix4(), UP = new THREE.Vector3(0, 1, 0);
/** Nothing nearer to the lens than this is drawn; metres. */ export const NEAR = 0.12;
/** The lens of the game: where it stands, what it looks at (both in the frame of the lane), how wide it sees, degrees from the lower to the upper edge, and how far before it the picture begins. */
export class View {
  private f: Flow; /** 1: the picture is the game's; it goes over to the visitor's own lens at the end. */ private mine = 1; private fades = 0; /** Reduced motion: no travelling, only cuts. */ calm = false; /** On the way into his eyes from behind him: he steps before the lens just then, so the picture begins beyond this z of the lane as soon as he is out of it, and no hair flies past. */ beyond: number | null = null;
  constructor(lead: Lead) { this.f = new Flow(8, lead); }
  cut(lead: Lead): void { this.f.snap(lead); this.mine = 1; this.fades = 0; }
  follow(lead: Lead, seconds: number): void { if (this.calm) this.f.snap(lead); else this.f.follow(lead, seconds); }
  /** Back to where it hangs behind him otherwise, in so many seconds. */
  leave(seconds: number): void { this.fades = this.calm ? 0.01 : seconds; }
  get over(): boolean { return this.mine <= 0; }
  /** How much of the way to where it belongs is still to come, 1 … 0. */ get left(): number { return this.f.left; }
  /** After the visitor's own lens has been set. */
  update(dt: number, c: THREE.PerspectiveCamera, out: THREE.Matrix4): void {
    if (this.fades) this.mine = Math.max(0, this.mine - dt / this.fades); const k = ease(0, 1, this.mine), v = this.f.step(dt); if (k <= 0) return; P.set(v[0], v[1], v[2]).applyMatrix4(out); L.set(v[3], v[4], v[5]).applyMatrix4(out); Q.setFromRotationMatrix(M.lookAt(P, L, UP)); let fov = v[6], near = v[7]; if (this.beyond !== null) near = Math.max(near, (this.beyond - v[2]) * ease(0.1, 0.34, 1 - this.f.left)); if (k < 1) { near = NEAR; P.lerp(c.position, 1 - k); Q.slerp(c.quaternion, 1 - k); fov = c.fov + (fov - c.fov) * k; }
    c.position.copy(P); c.quaternion.copy(Q); if (Math.abs(c.fov - fov) > 0.004 || Math.abs(c.near - near) > 0.001) { c.fov = fov; c.near = near; c.updateProjectionMatrix(); } c.updateMatrixWorld();
  }
}
