import * as THREE from 'three';
import { EM_PARS, G } from '../../render/globals.ts';
import type { Places } from './places.ts';

const SEG = 10;
/** Cable: height at both poles, side of the pole line, sag per metre of span squared (signal wires: in metres), radius. */
interface Cable { y: number; off: number; sag: number; r: number }
const KINDS: Cable[][] = [
  [{ y: 6.55, off: 0, sag: 0.35, r: 0.012 }],
  [{ y: 10.77, off: -1.1, sag: 0.00042, r: 0.008 }, { y: 10.77, off: 0.35, sag: 0.0004, r: 0.008 }, { y: 10.77, off: 1.1, sag: 0.00044, r: 0.008 }, { y: 7.3, off: 0.17, sag: 0.0006, r: 0.018 }, { y: 6.7, off: 0.17, sag: 0.0007, r: 0.026 }],
  [{ y: 25.2, off: 1.32, sag: 0.00022, r: 0.014 }, { y: 23.0, off: -1.32, sag: 0.00022, r: 0.014 }, { y: 20.8, off: 1.32, sag: 0.00022, r: 0.014 }, { y: 27.0, off: 0, sag: 0.0002, r: 0.007 }],
];
const VERT = /* glsl */ `
#include <common>
uniform vec4 uWire; attribute vec4 aFrom; attribute vec4 aTo; varying float vA; varying vec3 vW;
uniform vec4 uEmWind; uniform highp float uEmTime;
void main() {
	float t = position.x, s = position.y; vec3 d = aTo.xyz - aFrom.xyz; float sw = sin( uEmTime * 1.3 + aFrom.x ) * uEmWind.z * 0.35 * aTo.w;
	vec3 p = aFrom.xyz + d * t; float q = 4.0 * t * ( 1.0 - t ); p.y -= aTo.w * q; p.xz += uEmWind.xy * sw * q; vec3 g = normalize( vec3( d.x, d.y - aTo.w * 4.0 * ( 1.0 - 2.0 * t ), d.z ) ), v = p - cameraPosition; float l = length( v ), w = max( aFrom.w, l * uWire.x * 0.55 );
	vA = min( 1.0, aFrom.w / w * 1.05 ); vW = p; p += normalize( cross( g, v ) ) * s * w; gl_Position = projectionMatrix * viewMatrix * vec4( p, 1.0 );
}`;
const FRAG = /* glsl */ `
#include <common>
${EM_PARS}
varying float vA; varying vec3 vW;
void main() { vec3 c = vec3( 0.02 ) * ( emSkyIrradiance( vec3( 0.0, 0.3, 0.0 ) ) + uEmSunColor * 0.25 ) * 0.318; gl_FragColor = vec4( emAtmosphere( c, vW ), vA * smoothstep( 420.0, 300.0, distance( cameraPosition, vW ) ) ); }`;

/** Every cable between poles as one draw: a ribbon per cable that never gets thinner than about a pixel and fades instead. */
export class Wires {
  readonly mesh: THREE.Mesh; private uniform = { value: new THREE.Vector4(0.0016, 0, 0, 0) }; readonly count: number;
  constructor(p: Places, height: (x: number, z: number) => number) {
    const from: number[] = [], to: number[] = [];
    for (let i = 0; i < p.wirekind.length; i++) {
      const x0 = p.wire[i * 4] / 100, z0 = -p.wire[i * 4 + 1] / 100, x1 = p.wire[i * 4 + 2] / 100, z1 = -p.wire[i * 4 + 3] / 100, l = Math.hypot(x1 - x0, z1 - z0) || 1, nx = -(z1 - z0) / l, nz = (x1 - x0) / l, h0 = height(x0, z0), h1 = height(x1, z1);
      for (const c of KINDS[p.wirekind[i]] ?? []) { from.push(x0 + nx * c.off, h0 + c.y, z0 + nz * c.off, c.r); to.push(x1 + nx * c.off, h1 + c.y, z1 + nz * c.off, p.wirekind[i] ? c.sag * l * l : c.sag); }
    }
    const g = new THREE.InstancedBufferGeometry(), v: number[] = [], ix: number[] = []; for (let k = 0; k <= SEG; k++) v.push(k / SEG, -1, 0, k / SEG, 1, 0); for (let k = 0; k < SEG; k++) ix.push(k * 2, k * 2 + 1, k * 2 + 2, k * 2 + 1, k * 2 + 3, k * 2 + 2);
    g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3)); g.setIndex(ix); g.setAttribute('aFrom', new THREE.InstancedBufferAttribute(new Float32Array(from), 4)); g.setAttribute('aTo', new THREE.InstancedBufferAttribute(new Float32Array(to), 4)); g.instanceCount = this.count = from.length / 4;
    const m = new THREE.ShaderMaterial({ uniforms: { ...G, uWire: this.uniform }, vertexShader: VERT, fragmentShader: FRAG, transparent: true, depthWrite: false, side: THREE.DoubleSide }); m.name = 'props-wires';
    this.mesh = new THREE.Mesh(g, m); this.mesh.name = 'props-wires'; this.mesh.frustumCulled = false; this.mesh.matrixAutoUpdate = false; this.mesh.renderOrder = 1; this.mesh.raycast = () => {};
  }
  /** `pixel`: size of a pixel at one metre. */
  update(pixel: number): void { this.uniform.value.x = pixel; }
}
