import type * as THREE from 'three';

export interface Seen { /** CSS pixels. */ x: number; y: number; /** Metres in front of the eye; negative behind it. */ depth: number }

/** Where a point of the world falls on the screen. Read from the camera's own position and turn, not from last frame's matrices, so that signs stand still on their buildings. */
export class Lens {
  w = 1; h = 1; /** Pixels for one metre at one metre. */ f = 1; x = 0; y = 0; z = 0; /** Degrees, 0 north, 90 east. */ heading = 0; /** Half of the horizontal field of view, degrees. */ half = 40;
  private m = new Float64Array(9);
  aim(c: THREE.PerspectiveCamera, w: number, h: number): void {
    const { x, y, z, w: q } = c.quaternion, m = this.m; m[0] = 1 - 2 * (y * y + z * z); m[1] = 2 * (x * y + z * q); m[2] = 2 * (x * z - y * q); m[3] = 2 * (x * y - z * q); m[4] = 1 - 2 * (x * x + z * z); m[5] = 2 * (y * z + x * q); m[6] = 2 * (x * z + y * q); m[7] = 2 * (y * z - x * q); m[8] = 1 - 2 * (x * x + y * y);
    this.x = c.position.x; this.y = c.position.y; this.z = c.position.z; this.w = w; this.h = h; this.f = h / 2 / Math.tan((c.fov * Math.PI) / 360); this.half = (Math.atan(w / 2 / this.f) * 180) / Math.PI; this.heading = (Math.atan2(-m[6], m[8]) * 180) / Math.PI;
  }
  /** True when the point is in front of the eye. */
  at(x: number, y: number, z: number, o: Seen): boolean {
    const m = this.m, a = x - this.x, b = y - this.y, c = z - this.z, r = a * m[0] + b * m[1] + c * m[2], u = a * m[3] + b * m[4] + c * m[5], d = -(a * m[6] + b * m[7] + c * m[8]); o.depth = d; if (d < 0.2) { o.x = r > 0 ? 1e5 : -1e5; o.y = this.h / 2; return false; } o.x = this.w / 2 + (r / d) * this.f; o.y = this.h / 2 - (u / d) * this.f; return true;
  }
}
