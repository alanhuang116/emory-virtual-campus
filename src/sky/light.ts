import * as THREE from 'three';
import { DOME_GLSL } from './dome.ts';
import { easeBlend, passMaterial, type Passes, type Uniforms } from './pass.ts';

/**
 * What shiny things show of the sky: a GGX-prefiltered reflection cube for `scene.environment`. The work is cut into small steps (one cube face or mip per call), and new
 * results are eased into the textures that materials already read, so nothing ever pops or recompiles. (Its light on matt things: skylight.ts.)
 */
const SIZE = 128, LEVELS = 5;
const FACE_DIR = /* glsl */ `
uniform int uFace; uniform float uSize;
vec3 faceDir() { vec2 p = gl_FragCoord.xy / uSize * 2.0 - 1.0; vec3 d = uFace == 0 ? vec3( 1.0, - p.y, - p.x ) : uFace == 1 ? vec3( - 1.0, - p.y, p.x ) : uFace == 2 ? vec3( p.x, 1.0, p.y ) : uFace == 3 ? vec3( p.x, - 1.0, - p.y ) : uFace == 4 ? vec3( p.x, - p.y, 1.0 ) : vec3( - p.x, - p.y, - 1.0 ); return normalize( d ); }
`;
const SKY_FRAG = /* glsl */ `${DOME_GLSL}${FACE_DIR} uniform vec3 uGroundRad;
void main() { vec3 d = faceDir(); vec3 h = normalize( vec3( d.x, max( d.y, 0.012 ), d.z ) ); vec3 L = dome( h, 0.0, 1.0 ); outColor = vec4( min( mix( uGroundRad, L, smoothstep( - 0.14, 0.0, d.y ) ), vec3( 400.0 ) ), 1.0 ); }`;

const GGX_FRAG = /* glsl */ `${FACE_DIR} uniform samplerCube tCube; uniform float uRough; uniform int uN;
void main() {
	vec3 n = faceDir(); if ( uRough < 0.01 ) { outColor = textureLod( tCube, n, 0.0 ); return; }
	float a = uRough * uRough, a2 = a * a; vec3 up = abs( n.y ) < 0.99 ? vec3( 0.0, 1.0, 0.0 ) : vec3( 1.0, 0.0, 0.0 ), t = normalize( cross( up, n ) ), b = cross( n, t ), s = vec3( 0.0 ); float w = 0.0;
	for ( int i = 0; i < uN; i ++ ) {
		float x = ( float( i ) + 0.5 ) / float( uN ), ph = float( i ) * 2.39996323, q = 1.0 / ( 1.0 - x + a2 * x ), nl = ( 1.0 - x - a2 * x ) * q; if ( nl <= 0.0 ) continue;
		float st = 2.0 * a * sqrt( x * ( 1.0 - x ) ) * q, dd = a2 * q, lod = max( 0.0, 0.5 * log2( ${(6 * SIZE * SIZE).toFixed(1)} / ( float( uN ) * dd * dd / a2 ) ) + 0.6 ) ;
		s += textureLod( tCube, n * nl + ( t * cos( ph ) + b * sin( ph ) ) * st, lod ).rgb * nl; w += nl;
	}
	outColor = vec4( s / w, 1.0 );
}`;

export class Reflections {
  readonly env = new THREE.WebGLCubeRenderTarget(SIZE, { type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false });
  private src = new THREE.WebGLCubeRenderTarget(SIZE, { type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false });
  private step = -1;
  private mSky: THREE.RawShaderMaterial; private mGgx: THREE.RawShaderMaterial;
  /** Radiance of the ground that is seen from above in glass and water. */
  readonly ground = new THREE.Color(0.1, 0.1, 0.08);

  constructor(private passes: Passes, dome: Uniforms) {
    for (let i = 0; i < LEVELS; i++) this.env.texture.mipmaps.push({ width: SIZE >> i, height: SIZE >> i } as never);
    (this.env.texture as unknown as { isPMREMTexture: boolean }).isPMREMTexture = true; this.env.texture.name = 'sky-environment';
    const face = { uFace: { value: 0 }, uSize: { value: SIZE } };
    this.mSky = passMaterial('sky-face', SKY_FRAG, { ...dome, ...face, uGroundRad: { value: this.ground } });
    this.mGgx = passMaterial('sky-ggx', GGX_FRAG, { ...face, tCube: { value: this.src.texture }, uRough: { value: 0 }, uN: { value: 32 } }); easeBlend(this.mGgx);
  }
  get materials(): THREE.Material[] { return [this.mSky, this.mGgx]; }
  get idle(): boolean { return this.step < 0; }
  /** Begin a new pass over the sky; ignored while one is under way. */
  request(): void { if (this.step < 0) this.step = 0; }

  private face(i: number): void { this.mSky.uniforms.uFace.value = i; this.mSky.uniforms.uSize.value = SIZE; this.src.texture.generateMipmaps = i === 5; this.passes.draw(this.mSky, this.src, i); }
  private filter(level: number, face: number, k: number): void {
    const u = this.mGgx.uniforms, r = 1 - Math.sqrt(1 - level / (LEVELS - 1)); u.uFace.value = face; u.uSize.value = SIZE >> level; u.uRough.value = r; u.uN.value = [1, 24, 40, 64, 96][level]; this.mGgx.blendAlpha = k; this.passes.draw(this.mGgx, this.env, face, level);
  }
  /** Do up to `n` small steps. `ease` = how much of the old reflection is replaced per pass (1 = all). */
  advance(n: number, ease: number): void {
    for (; n > 0 && this.step >= 0; n--) {
      const s = this.step++;
      if (s < 6) this.face(s);
      else { const j = s - 6; this.filter((j / 6) | 0, j % 6, ease); if (j === LEVELS * 6 - 1) this.step = -1; }
    }
  }
  /** The whole cube at once, at the start and after jumps in time, in steps between which others may have their turn. */
  *whole(): Generator<void> { this.step = -1; for (let i = 0; i < 6; i++) this.face(i); yield; for (let l = 0; l < LEVELS; l++) { for (let f = 0; f < 6; f++) this.filter(l, f, 1); yield; } }
}
