import * as THREE from 'three';
import { DOME_GLSL } from './dome.ts';
import { colorTarget, easeBlend, passMaterial, type Passes, type Uniforms } from './pass.ts';

/**
 * Turns the visible sky into light: a GGX-prefiltered reflection cube for `scene.environment`, nine SH coefficients of the upper
 * hemisphere, haze colours along the horizon and the irradiances the exposure needs.  The work is cut into small steps (one cube face or
 * mip per call); new results are eased into the textures that materials already read, so nothing ever pops or recompiles.
 */
const SIZE = 128, LEVELS = 5, READ = 21;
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

/** One row of texels: 0–8 SH, 9–16 horizon radiance at eight azimuths, 17 clear-sky irradiance, 18 irradiance under the clouds, 19 sun transmittance at the viewer, 20 radiance around the zenith. */
const READ_FRAG = /* glsl */ `${DOME_GLSL} uniform samplerCube tCube; uniform sampler2D tShade; uniform vec2 uShadeUv; uniform int uN;
void main() {
	int k = int( gl_FragCoord.x ); vec3 s = vec3( 0.0 );
	if ( k < 9 ) {
		for ( int i = 0; i < uN; i ++ ) {
			float y = ( float( i ) + 0.5 ) / float( uN ), r = sqrt( 1.0 - y * y ), p = float( i ) * 2.39996323; vec3 d = vec3( r * cos( p ), y, r * sin( p ) );
			float b = k == 0 ? 0.282095 : k == 1 ? 0.488603 * d.y : k == 2 ? 0.488603 * d.z : k == 3 ? 0.488603 * d.x : k == 4 ? 1.092548 * d.x * d.y : k == 5 ? 1.092548 * d.y * d.z : k == 6 ? 0.315392 * ( 3.0 * d.z * d.z - 1.0 ) : k == 7 ? 1.092548 * d.x * d.z : 0.546274 * ( d.x * d.x - d.y * d.y );
			s += textureLod( tCube, d, 3.0 ).rgb * b;
		}
		s *= 6.2831853 / float( uN );
	} else if ( k < 17 ) {
		float a = float( k - 9 ) * 0.78539816; for ( int i = 0; i < 6; i ++ ) { float e = 0.012 + 0.012 * float( i ), b = a + ( mod( float( i ), 3.0 ) - 1.0 ) * 0.2; s += dome( normalize( vec3( sin( b ), e, - cos( b ) ) ), 0.0, 0.0 ) / 6.0; }
	} else if ( k < 19 ) {
		for ( int i = 0; i < uN / 4; i ++ ) { float y = sqrt( ( float( i ) + 0.5 ) / float( uN / 4 ) ), r = sqrt( 1.0 - y * y ), p = float( i ) * 2.39996323; vec3 d = vec3( r * cos( p ), y, r * sin( p ) ); s += k == 17 ? skyView( d ) : dome( d, 0.0, 0.0 ); }
		s *= 3.14159265 / float( uN / 4 );
	} else if ( k == 19 ) { s = vec3( textureLod( tShade, uShadeUv, 0.0 ).r + textureLod( tShade, uShadeUv + vec2( 0.004, 0.002 ), 0.0 ).r + textureLod( tShade, uShadeUv - vec2( 0.002, - 0.004 ), 0.0 ).r ) / 3.0; }
	else { for ( int i = 0; i < 5; i ++ ) s += dome( normalize( vec3( float( i % 3 - 1 ) * 0.3, 1.0, float( i / 3 ) * 0.4 - 0.2 ) ), 0.0, 1.0 ) / 5.0; }
	outColor = vec4( s, 1.0 );
}`;

export interface ProbeResult { sh: Float32Array; horizon: Float32Array; clear: THREE.Vector3; under: THREE.Vector3; zenith: THREE.Vector3; sunThrough: number }

export class LightProbe {
  readonly env = new THREE.WebGLCubeRenderTarget(SIZE, { type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: false, depthBuffer: false });
  private src = new THREE.WebGLCubeRenderTarget(SIZE, { type: THREE.HalfFloatType, colorSpace: THREE.LinearSRGBColorSpace, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, generateMipmaps: true, depthBuffer: false });
  private read = colorTarget(READ, 1, { type: THREE.FloatType, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter });
  private buf = new Float32Array(READ * 4); private late = new Float32Array(READ * 4); private busy = false; private age = 0; private step = -1;
  private mSky: THREE.RawShaderMaterial; private mGgx: THREE.RawShaderMaterial; private mRead: THREE.RawShaderMaterial;
  readonly result: ProbeResult = { sh: new Float32Array(27), horizon: new Float32Array(24), clear: new THREE.Vector3(), under: new THREE.Vector3(), zenith: new THREE.Vector3(), sunThrough: 1 };
  readonly ground = new THREE.Color(0.1, 0.1, 0.08); readonly shadeUv = new THREE.Vector2();

  constructor(private passes: Passes, dome: Uniforms, shade: THREE.Texture) {
    for (let i = 0; i < LEVELS; i++) this.env.texture.mipmaps.push({ width: SIZE >> i, height: SIZE >> i } as never);
    (this.env.texture as unknown as { isPMREMTexture: boolean }).isPMREMTexture = true; this.env.texture.name = 'sky-environment';
    const face = { uFace: { value: 0 }, uSize: { value: SIZE } };
    this.mSky = passMaterial('sky-face', SKY_FRAG, { ...dome, ...face, uGroundRad: { value: this.ground } });
    this.mGgx = passMaterial('sky-ggx', GGX_FRAG, { ...face, tCube: { value: this.src.texture }, uRough: { value: 0 }, uN: { value: 32 } }); easeBlend(this.mGgx);
    this.mRead = passMaterial('sky-read', READ_FRAG, { ...dome, tCube: { value: this.src.texture }, tShade: { value: shade }, uShadeUv: { value: this.shadeUv }, uN: { value: 512 } });
  }
  get materials(): THREE.Material[] { return [this.mSky, this.mGgx, this.mRead]; }
  get idle(): boolean { return this.step < 0; }
  /** Begin a new pass over the sky; ignored while one is under way. */
  request(): void { if (this.step < 0) this.step = 0; }

  private face(i: number): void { this.mSky.uniforms.uFace.value = i; this.mSky.uniforms.uSize.value = SIZE; this.src.texture.generateMipmaps = i === 5; this.passes.draw(this.mSky, this.src, i); }
  private filter(level: number, face: number, k: number): void {
    const u = this.mGgx.uniforms, r = 1 - Math.sqrt(1 - level / (LEVELS - 1)); u.uFace.value = face; u.uSize.value = SIZE >> level; u.uRough.value = r; u.uN.value = [1, 24, 40, 64, 96][level]; this.mGgx.blendAlpha = k; this.passes.draw(this.mGgx, this.env, face, level);
  }
  private parse(): void {
    const b = this.buf, r = this.result; if (!Number.isFinite(b[0])) return;
    for (let i = 0; i < 9; i++) for (let c = 0; c < 3; c++) r.sh[i * 3 + c] = b[i * 4 + c];
    for (let i = 0; i < 8; i++) for (let c = 0; c < 3; c++) r.horizon[i * 3 + c] = b[(9 + i) * 4 + c];
    r.clear.set(b[68], b[69], b[70]); r.under.set(b[72], b[73], b[74]); r.sunThrough = b[76]; r.zenith.set(b[80], b[81], b[82]);
  }
  /** Do up to `n` small steps. `ease` = how much of the old reflection is replaced per pass (1 = all). */
  advance(n: number, ease: number): void {
    for (; n > 0 && this.step >= 0; n--) {
      const s = this.step++;
      if (s < 6) this.face(s);
      else if (s === 6) { this.passes.draw(this.mRead, this.read); if (!this.busy) { this.busy = true; const age = this.age; this.passes.renderer.readRenderTargetPixelsAsync(this.read, 0, 0, READ, 1, this.late).then(() => { if (age === this.age) { this.buf.set(this.late); this.parse(); } }, () => {}).finally(() => { this.busy = false; }); } }
      else { const j = s - 7; this.filter((j / 6) | 0, j % 6, ease); if (j === LEVELS * 6 - 1) this.step = -1; }
    }
  }
  /** Forget the light so far. Clouds, haze and light feed each other, so after a jump the search for their balance must not start from the old light. */
  clear(): void { const r = this.result; r.sh.fill(0); r.horizon.fill(0); r.clear.set(0, 0, 0); r.under.set(0, 0, 0); r.zenith.set(0, 0, 0); this.ground.setRGB(0, 0, 0); }
  /** Everything at once, waiting for the GPU. Only for start-up and jumps in time. `reflections` = also renew the reflection cube. */
  snap(reflections = true): void {
    this.age++;   // an answer still on its way describes the light before the jump
    for (let i = 0; i < 6; i++) this.face(i); this.passes.draw(this.mRead, this.read); this.passes.renderer.readRenderTargetPixels(this.read, 0, 0, READ, 1, this.buf); this.parse(); if (!reflections) return;
    for (let l = 0; l < LEVELS; l++) for (let f = 0; f < 6; f++) this.filter(l, f, 1); this.step = -1;
  }
}
