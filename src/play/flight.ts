import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';

/** Slow camera moves over the campus behind the start screen. Each shot: from → to (x, height above ground, z) and what it looks at. */
export interface Shot { from: [number, number, number]; to: [number, number, number]; look: [number, number, number]; look2?: [number, number, number]; seconds: number; fov?: number }

export class Flight {
  private t = 0; private i = 0; private a = new THREE.Vector3(); private b = new THREE.Vector3(); private l = new THREE.Vector3(); private l2 = new THREE.Vector3(); /** 0…1 black between shots. */ fade = 1;
  constructor(private camera: THREE.PerspectiveCamera, private world: WorldQuery, public shots: Shot[]) {}
  reset(i = 0): void { this.i = i; this.t = 0; }
  private put(p: [number, number, number], out: THREE.Vector3): THREE.Vector3 { return out.set(p[0], this.world.groundHeight(p[0], p[2]) + p[1], p[2]); }
  update(dt: number, still = false): void {
    const s = this.shots[this.i]; if (!s) return; this.t += still ? 0 : dt; if (this.t > s.seconds) { this.t = 0; this.i = (this.i + 1) % this.shots.length; }
    const c = this.shots[this.i], k = still ? 0.35 : this.t / c.seconds, e = k * k * (3 - 2 * k) * 0.35 + k * 0.65; this.put(c.from, this.a).lerp(this.put(c.to, this.b), e); this.put(c.look, this.l); if (c.look2) this.l.lerp(this.put(c.look2, this.l2), e);
    this.camera.position.copy(this.a); this.camera.up.set(0, 1, 0); this.camera.lookAt(this.l); const f = c.fov ?? 48; if (this.camera.fov !== f) { this.camera.fov = f; this.camera.updateProjectionMatrix(); }
    const edge = Math.min(this.t, c.seconds - this.t); this.fade = still ? 0 : 1 - Math.min(1, edge / 0.9);
  }
}
