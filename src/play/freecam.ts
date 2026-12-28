import * as THREE from 'three';
import type { WorldQuery } from '../core/types.ts';
import { keep } from '../ui/press.ts';

/** Photo mode: a camera that flies where it is pointed but never through walls or into the ground, and stays near the player. */
export class FreeCamera {
  active = false; fov = 50; private yaw = 0; private pitch = 0; private home = new THREE.Vector3(); private keys = new Set<string>(); private drag = -1; private lx = 0; private ly = 0; private vel = new THREE.Vector3(); private d = new THREE.Vector3(); private t = new THREE.Vector3(); private e = new THREE.Euler(0, 0, 0, 'YXZ');
  readonly reach = 70; readonly ceiling = 45;
  constructor(private el: HTMLElement, private camera: THREE.PerspectiveCamera, private world: WorldQuery) {
    addEventListener('keydown', (e) => { if (!this.active || e.ctrlKey || e.metaKey || e.altKey) return; const t = e.target as HTMLElement | null; if (t && /^(input|textarea|select)$/i.test(t.tagName ?? '') && !/range/.test((t as HTMLInputElement).type)) return; if (/^(Key[WASDQE]|Arrow|Shift|Space)/.test(e.code)) { this.keys.add(e.code); if (e.code.startsWith('Arrow') || e.code === 'Space') e.preventDefault(); } });
    addEventListener('keyup', (e) => this.keys.delete(e.code)); addEventListener('blur', () => this.keys.clear());
    keep(el); el.addEventListener('pointerdown', (e) => { if (!this.active || this.drag >= 0) return; this.drag = e.pointerId; this.lx = e.clientX; this.ly = e.clientY; try { el.setPointerCapture(e.pointerId); } catch { /* synthetic event */ } });
    el.addEventListener('pointermove', (e) => { if (!this.active || e.pointerId !== this.drag) return; this.turn(e.clientX - this.lx, e.clientY - this.ly); this.lx = e.clientX; this.ly = e.clientY; });
    for (const n of ['pointerup', 'pointercancel'] as const) el.addEventListener(n, (e) => { if (e.pointerId === this.drag) this.drag = -1; });
  }
  /** Pixels dragged: the scene follows the pointer like a print pulled across a table. */
  turn(dx: number, dy: number): void { const k = (this.fov / this.el.clientHeight) * THREE.MathUtils.DEG2RAD; this.yaw += dx * k; this.pitch = THREE.MathUtils.clamp(this.pitch + dy * k, -1.45, 1.45); }
  enter(home: THREE.Vector3): void { this.active = true; this.home.copy(home); this.fov = this.camera.fov; this.e.setFromQuaternion(this.camera.quaternion); this.yaw = this.e.y; this.pitch = this.e.x; this.vel.set(0, 0, 0); this.keys.clear(); this.drag = -1; }
  exit(): void { this.active = false; this.keys.clear(); }
  update(dt: number): void {
    if (!this.active) return; const k = (...c: string[]) => (c.some((q) => this.keys.has(q)) ? 1 : 0), c = this.camera, cy = Math.cos(this.yaw), sy = Math.sin(this.yaw), cp = Math.cos(this.pitch), f = k('KeyW', 'ArrowUp') - k('KeyS', 'ArrowDown'), r = k('KeyD', 'ArrowRight') - k('KeyA', 'ArrowLeft'), u = k('KeyE', 'Space') - k('KeyQ'), v = k('ShiftLeft', 'ShiftRight') ? 14 : 4.2;
    this.d.set(-sy * cp * f + cy * r, Math.sin(this.pitch) * f + u, -cy * cp * f - sy * r); if (this.d.lengthSq() > 1) this.d.normalize(); this.vel.lerp(this.d.multiplyScalar(v), 1 - Math.exp(-7 * dt));
    const s = this.vel.length() * dt; if (s > 1e-5) {
      this.d.copy(this.vel).normalize(); const h = this.world.raycast(c.position, this.d, s + 0.35, false); if (h && h.distance < s + 0.35) { const into = this.vel.dot(h.normal); if (into < 0) this.vel.addScaledVector(h.normal, -into); else this.vel.addScaledVector(h.normal, 0.2 - into); }
      this.t.copy(c.position).addScaledVector(this.vel, dt); const dx = this.t.x - this.home.x, dz = this.t.z - this.home.z, l = Math.hypot(dx, dz); if (l > this.reach) { this.t.x = this.home.x + (dx / l) * this.reach; this.t.z = this.home.z + (dz / l) * this.reach; }
      const g = this.world.groundHeight(this.t.x, this.t.z); this.t.y = THREE.MathUtils.clamp(this.t.y, g + 0.25, Math.max(g, this.home.y) + this.ceiling); c.position.copy(this.t);
    }
    c.quaternion.setFromEuler(this.e.set(this.pitch, this.yaw, 0, 'YXZ')); if (Math.abs(c.fov - this.fov) > 0.01) { c.fov = this.fov; c.updateProjectionMatrix(); }
  }
}
