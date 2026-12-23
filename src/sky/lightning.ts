import * as THREE from 'three';
import { EM_LENS, EM_SHARED } from '../render/globals.ts';

/** Lightning: when and where it strikes, how bright it is at this moment, and the channel itself when it reaches the ground in view. */
const SEGMENTS = 230;
const COLOR = new THREE.Color(0.76, 0.84, 1.0);

export class Lightning {
  readonly bolt: THREE.Mesh;
  /** Toward the flash, and its brightness now (0 = none; about 1 for a near stroke). */
  readonly dir = new THREE.Vector3(0, 1, 0); strength = 0;
  /** Kilometres between the last stroke and the viewer. */
  distance = 5;
  private wait = 3; private age = 9; private pulses: { t: number; a: number }[] = []; private pos: THREE.BufferAttribute; private uv: THREE.BufferAttribute; private u = { uGain: { value: 0 }, uTint: { value: COLOR } };

  constructor() {
    const g = new THREE.BufferGeometry(); this.pos = new THREE.BufferAttribute(new Float32Array(SEGMENTS * 18), 3); this.uv = new THREE.BufferAttribute(new Float32Array(SEGMENTS * 12), 2); this.pos.setUsage(THREE.DynamicDrawUsage); this.uv.setUsage(THREE.DynamicDrawUsage);
    g.setAttribute('position', this.pos); g.setAttribute('uv', this.uv); g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e5);
    const m = new THREE.RawShaderMaterial({
      name: 'lightning', glslVersion: THREE.GLSL3, uniforms: this.u, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.ZeroFactor,
      vertexShader: `precision highp float; precision highp int; in vec3 position; in vec2 uv; out vec2 vUv;\n${EM_SHARED}${EM_LENS}void main() { vUv = uv; gl_Position = projectionMatrix * viewMatrix * vec4( position, 1.0 ); }`,
      fragmentShader: 'precision highp float; in vec2 vUv; uniform float uGain; uniform vec3 uTint; out vec4 outColor; void main() { float x = abs( vUv.x ); outColor = vec4( uTint * uGain * vUv.y * ( smoothstep( 0.42, 0.1, x ) + 0.05 * smoothstep( 1.0, 0.0, x ) ), 0.0 ); }',
    });
    this.bolt = new THREE.Mesh(g, m); this.bolt.name = 'lightning-bolt'; this.bolt.frustumCulled = false; this.bolt.visible = false; this.bolt.renderOrder = 1002;
  }

  /** `rate` = strokes per minute, `base` = height of the cloud base above ground. Returns the distance in metres when a stroke begins, otherwise 0. */
  update(dt: number, rate: number, base: number, camera: THREE.PerspectiveCamera): number {
    let struck = 0; this.age += dt;
    if (rate > 0.05) { this.wait -= dt; if (this.wait <= 0) { this.wait = 1.2 - Math.log(1 - Math.random() * 0.999) * (60 / rate); struck = this.strike(base, camera); } } else this.wait = 2 + Math.random() * 5;
    let s = 0; for (const p of this.pulses) { const t = this.age - p.t; if (t >= 0) s += p.a * Math.exp(-t / 0.05); } if (this.age < 1.2) s += 0.10 * Math.exp(-this.age / 0.16) * (this.pulses[0]?.a ?? 0); this.strength = s < 0.004 ? 0 : s;
    this.bolt.visible = this.strength > 0.02 && this.drawn; this.u.uGain.value = Math.min(1.4, this.strength * this.boost) * 26; return struck;
  }
  private drawn = false; private boost = 1;

  /** Start a stroke now; km and azimuth (radians, clockwise from north) are random unless given. */
  strike(base: number, camera: THREE.PerspectiveCamera, km?: number, azimuth?: number): number {
    const d = (km ?? 0.7 + 8.3 * Math.random() ** 1.35) * 1000, view = camera.getWorldDirection(new THREE.Vector3()), look = Math.atan2(view.x, -view.z), az = azimuth ?? (Math.random() < 0.45 ? look + (Math.random() - 0.5) * 1.1 : Math.random() * Math.PI * 2), near = 1 / (1 + (d / 2600) ** 2);
    this.distance = d / 1000; this.age = 0; const n = 1 + Math.floor(Math.random() * 4); this.pulses = []; let t = 0; for (let i = 0; i < n; i++) { this.pulses.push({ t, a: (i ? 0.35 + 0.6 * Math.random() : 1) * (0.16 + 1.1 * near) }); t += 0.045 + Math.random() * 0.13; }
    this.dir.set(Math.sin(az), Math.max(0.12, (base * 1.1) / d), -Math.cos(az)).normalize(); this.boost = 1 / (0.16 + 1.1 * near);
    this.drawn = km !== undefined || Math.random() < 0.55; if (this.drawn) this.shape(camera.position, az, d, base); return d;
  }

  /** A forked, jagged channel, built as thin ribbons that face the viewer. Everything beyond 2.8 km is drawn there, scaled to look the same. */
  private shape(eye: THREE.Vector3, az: number, dist: number, base: number): void {
    const k = Math.min(1, 2800 / dist), D = dist * k, H = base * k, ax = Math.sin(az), az_ = -Math.cos(az), rx = -az_, rz = ax, p = this.pos.array as Float32Array, q = this.uv.array as Float32Array; let n = 0; const w0 = Math.max(D * 0.0026, 1.2);
    const path = (x0: number, y0: number, x1: number, y1: number, levels: number, jag: number): number[][] => { let l = [[x0, y0], [x1, y1]]; for (let i = 0; i < levels; i++) { const m = [l[0]]; for (let j = 1; j < l.length; j++) { const a = l[j - 1], b = l[j], dx = b[0] - a[0], dy = b[1] - a[1], r = (Math.random() - 0.5) * jag; m.push([(a[0] + b[0]) / 2 - dy * r, (a[1] + b[1]) / 2 + dx * r], b); } l = m; } return l; };
    const ribbon = (l: number[][], width: number, light: number) => { for (let i = 1; i < l.length && n < SEGMENTS; i++, n++) {
      const a = l[i - 1], b = l[i], dx = b[0] - a[0], dy = b[1] - a[1], s = width / (Math.hypot(dx, dy) || 1), ox = -dy * s, oy = dx * s, f0 = light * (1 - (0.55 * (i - 1)) / l.length), f1 = light * (1 - (0.55 * i) / l.length);
      const v = (x: number, y: number, u: number, f: number, c: number) => { const o = n * 18 + c * 3; p[o] = eye.x + ax * D + rx * x; p[o + 1] = eye.y + y; p[o + 2] = eye.z + az_ * D + rz * x; q[n * 12 + c * 2] = u; q[n * 12 + c * 2 + 1] = f; };
      v(a[0] - ox, a[1] - oy, -1, f0, 0); v(a[0] + ox, a[1] + oy, 1, f0, 1); v(b[0] + ox, b[1] + oy, 1, f1, 2); v(a[0] - ox, a[1] - oy, -1, f0, 3); v(b[0] + ox, b[1] + oy, 1, f1, 4); v(b[0] - ox, b[1] - oy, -1, f1, 5); } };
    const x0 = (Math.random() - 0.5) * H * 0.7, main = path(x0, H * 1.05, 0, -20 * k, 6, 0.42); ribbon(main, w0, 1);
    for (let i = 0; i < 6; i++) { const j = 6 + Math.floor(Math.random() * 40), s = main[j], side = Math.random() < 0.5 ? -1 : 1, len = H * (0.18 + 0.32 * Math.random()); ribbon(path(s[0], s[1], s[0] + side * len * (0.5 + 0.5 * Math.random()), s[1] - len * (0.5 + 0.5 * Math.random()), 4, 0.5), w0 * 0.55, 0.28); }
    p.fill(0, n * 18); this.pos.needsUpdate = true; this.uv.needsUpdate = true; (this.bolt.geometry as THREE.BufferGeometry).setDrawRange(0, n * 6);
  }
}
