import * as THREE from 'three';
import { colorTarget, passMaterial, type Passes } from './pass.ts';

/**
 * Clear-sky model after Hillaire, "A Scalable and Production Ready Sky and Atmosphere Rendering Technique" (EGSR 2020), run at four
 * wavelengths (630, 560, 490, 430 nm) and converted to linear sRGB with a matrix fitted against a 41-wavelength reference
 * (tools/sky/spectral_reference.py; rms error below 1 %).  Ozone, Rayleigh and an urban haze with an Ångström spectrum are included.
 *
 * Radiance unit: 1 = 20 klux·sr⁻¹ equivalents, i.e. the sun above the atmosphere has illuminance 6.6.
 */
const RG = 6360, RT = 6460, H0 = 0.02;
const LAM4 = [630, 560, 490, 430];
const SSA = 0.94, HAER = 1.6, ANGSTROM = 1.4, OZONE_DU = 300;

// 380…780 nm in 20 nm steps: extraterrestrial sun (ASTM G173, W m⁻² nm⁻¹) and ozone cross-section (Serdyuchenko et al., m²).
const LAM = Array.from({ length: 21 }, (_, i) => 380 + i * 20);
const SOLAR = [1.01249, 1.72765, 1.6887, 1.91198, 2.02042, 1.93377, 1.91686, 1.8685, 1.85149, 1.8341, 1.8147, 1.7533, 1.68194, 1.6048, 1.55622, 1.474, 1.41018, 1.34188, 1.28303, 1.2367, 1.18737];
const OZONE = [2.818e-28, 1.527e-27, 5.52e-27, 1.582e-26, 3.669e-26, 7.752e-26, 1.48e-25, 2.139e-25, 3.091e-25, 4.266e-25, 4.398e-25, 5.019e-25, 3.74e-25, 2.662e-25, 1.852e-25, 1.209e-25, 7.455e-26, 5.105e-26, 4.228e-26, 2.451e-26, 2.534e-26];
const rayleigh = (nm: number) => 1.24062e-3 * (nm / 1000) ** -4 * 0.965; // 1/km, at Emory's 300 m elevation
const ozone = (sigma: number) => sigma * ((OZONE_DU * 2.687e20) / 15000) * 1e3;
const lobe = (x: number, m: number, a: number, b: number) => Math.exp(-0.5 * ((x - m) / (x < m ? a : b)) ** 2);

/** Per-wavelength weights to linear sRGB, scaled so that the unattenuated sun has luminance 6.6. */
const WEIGHTS = (() => {
  const w = LAM.map((l, i) => {
    const x = 1.056 * lobe(l, 599.8, 37.9, 31) + 0.362 * lobe(l, 442, 16, 26.7) - 0.065 * lobe(l, 501.1, 20.4, 26.2);
    const y = 0.821 * lobe(l, 568.8, 46.9, 40.5) + 0.286 * lobe(l, 530.9, 16.3, 31.1), z = 1.217 * lobe(l, 437, 11.8, 36) + 0.681 * lobe(l, 459, 26, 13.8);
    return [3.2404542 * x - 1.5371385 * y - 0.4985314 * z, -0.969266 * x + 1.8760108 * y + 0.041556 * z, 0.0556434 * x - 0.2040259 * y + 1.0572252 * z].map((c) => c * SOLAR[i]);
  });
  const lum = w.reduce((s, c) => s + 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2], 0); return w.map((c) => c.map((v) => (v * 6.6) / lum));
})();

/** Fitted 4-wavelength radiance (unit sun) → linear sRGB; columns 630, 560, 490, 430 nm. */
const TO_RGB = [
  [3.646823 * 1.64654, 1.688002 * 1.8341, -1.43594 * 1.95809, 0.481579 * 1.61253],
  [-0.142803 * 1.64654, 2.782305 * 1.8341, 1.204254 * 1.95809, -0.443804 * 1.61253],
  [-0.108602 * 1.64654, -0.500023 * 1.8341, 1.728257 * 1.95809, 2.486562 * 1.61253],
];

const CORE = /* glsl */ `
#define RG ${RG.toFixed(1)}
#define RT ${RT.toFixed(1)}
#define PI 3.14159265
uniform vec4 uBR, uBM, uBO; uniform vec3 uAer; // single-scattering albedo, scale height, ground albedo
vec3 dens( float h ) { h = max( h, 0.0 ); return vec3( exp( - h / 8.0 ), exp( - h / uAer.y ), max( 0.0, 1.0 - abs( h - 25.0 ) / 15.0 ) ); }
vec4 extinct( vec3 d ) { return d.x * uBR + d.y * uBM + d.z * uBO; }
/** Distance to the top of the atmosphere, and to the ground (negative if missed), written in h to keep precision near the surface. */
float toTop( float h, float mu ) { float rm = ( RG + h ) * mu; return - rm + sqrt( max( rm * rm + ( RT - RG - h ) * ( RT + RG + h ), 0.0 ) ); }
float toGround( float h, float mu ) { float rm = ( RG + h ) * mu, q = rm * rm - h * ( 2.0 * RG + h ); return mu < 0.0 && q > 0.0 ? - rm - sqrt( q ) : - 1.0; }
vec2 transUv( float h, float mu ) {
	h = clamp( h, 0.0, RT - RG ); float H = sqrt( RT * RT - RG * RG ), rho = sqrt( h * ( 2.0 * RG + h ) ), d = max( toTop( h, mu ), 0.0 ), a = RT - RG - h, b = rho + H;
	return vec2( ( d - a ) / max( b - a, 1e-4 ), rho / H );
}
float sunVisible( float h, float mu ) { h = max( h, 0.0 ); float m = - sqrt( h * ( 2.0 * RG + h ) ) / ( RG + h ); return smoothstep( - 0.0048, 0.0048, mu - m ); }
`;
const LOOKUP = /* glsl */ `
uniform sampler2D tTrans, tMulti;
vec4 trans( float h, float mu ) { return textureLod( tTrans, transUv( h, mu ) * vec2( 255.0 / 256.0, 63.0 / 64.0 ) + vec2( 0.5 / 256.0, 0.5 / 64.0 ), 0.0 ) * sunVisible( h, mu ); }
vec4 multi( float h, float mu ) { vec4 m = textureLod( tMulti, vec2( clamp( ( mu + 0.35 ) / 1.35, 0.0, 1.0 ), sqrt( clamp( h / 100.0, 0.0, 1.0 ) ) ) * vec2( 63.0 / 64.0, 15.0 / 16.0 ) + vec2( 0.5 / 64.0, 0.5 / 16.0 ), 0.0 ); return m * m; }
`;

const TRANS_FRAG = /* glsl */ `${CORE} uniform int uN;
void main() {
	vec2 x = ( gl_FragCoord.xy - 0.5 ) / vec2( 255.0, 63.0 ); float H = sqrt( RT * RT - RG * RG ), rho = H * x.y;
	float h = rho * rho / ( sqrt( rho * rho + RG * RG ) + RG ), a = RT - RG - h, d = a + x.x * ( rho + H - a );
	float mu = d < 1e-4 ? 1.0 : clamp( ( H * H - rho * rho - d * d ) / ( 2.0 * ( RG + h ) * d ), - 1.0, 1.0 );
	vec3 od = vec3( 0.0 ); float n = float( uN );
	for ( int i = 0; i < uN; i ++ ) { float f = ( float( i ) + 0.5 ) / n, t = d * f * f; float r = sqrt( ( RG + h ) * ( RG + h ) + t * t + 2.0 * ( RG + h ) * mu * t ); od += dens( h + ( t * t + 2.0 * ( RG + h ) * mu * t ) / ( r + RG + h ) ) * d * 2.0 * f / n; }
	outColor = exp( - extinct( od ) );
}`;

const MULTI_FRAG = /* glsl */ `${CORE}${LOOKUP} uniform int uN, uDirs;
void main() {
	vec2 x = ( gl_FragCoord.xy - 0.5 ) / vec2( 63.0, 15.0 ); float mus = x.x * 1.35 - 0.35, h0 = max( x.y * x.y * 99.9, 0.005 ), r0 = RG + h0; vec3 sun = vec3( sqrt( max( 1.0 - mus * mus, 0.0 ) ), mus, 0.0 );
	vec4 L = vec4( 0.0 ), F = vec4( 0.0 );
	for ( int j = 0; j < uDirs; j ++ ) {
		float ct = 1.0 - 2.0 * ( float( j ) + 0.5 ) / float( uDirs ), ph = float( j ) * 2.39996323 + 1.0, st = sqrt( 1.0 - ct * ct ); vec3 d = vec3( st * cos( ph ), ct, st * sin( ph ) );
		float g = toGround( h0, d.y ), T = g > 0.0 ? g : toTop( h0, d.y ); vec4 tr = vec4( 1.0 ), l = vec4( 0.0 ), f = vec4( 0.0 ); float n = float( uN );
		for ( int i = 0; i < uN; i ++ ) {
			float a = float( i ) / n, b = float( i + 1 ) / n, dt = T * ( b * b - a * a ), t = T * 0.5 * ( a * a + b * b );
			float r = sqrt( r0 * r0 + t * t + 2.0 * r0 * d.y * t ), h = h0 + ( t * t + 2.0 * r0 * d.y * t ) / ( r + r0 ), ms = ( r0 * mus + t * dot( d, sun ) ) / r;
			vec3 q = dens( h ); vec4 s = q.x * uBR + q.y * uBM * uAer.x, e = max( extinct( q ), vec4( 1e-9 ) ), st4 = exp( - e * dt );
			l += tr * ( 1.0 - st4 ) / e * s * trans( h, ms ) * 0.0795775; f += tr * ( 1.0 - st4 ) / e * s; tr *= st4;
		}
		if ( g > 0.0 ) { float r = sqrt( r0 * r0 + g * g + 2.0 * r0 * d.y * g ), ms = ( r0 * mus + g * dot( d, sun ) ) / r; l += tr * trans( 0.0, ms ) * max( ms, 0.0 ) * uAer.z / PI; }
		L += l; F += f;
	}
	L /= float( uDirs ); F /= float( uDirs ); outColor = sqrt( L / max( 1.0 - F, vec4( 0.05 ) ) );  // sqrt keeps twilight values representable in half floats
}`;

/** Sky seen from the ground. u = sqrt( azimuth from the sun / π ), v = sqrt( elevation / 90° ): fine near the sun and near the horizon. Lower half: air and all multiple scattering; upper half: light scattered once by haze, without its phase function. */
const VIEW_FRAG = /* glsl */ `${CORE}${LOOKUP} uniform int uN; uniform float uMuS, uPre, uHalf; uniform mat4 uToRgb;
void main() {
	bool haze = gl_FragCoord.y > uHalf; vec2 x = ( gl_FragCoord.xy - vec2( 0.5, haze ? uHalf + 0.5 : 0.5 ) ) / ( uHalf - 1.0 ); float az = PI * x.x * x.x, el = 0.5 * PI * x.y * x.y;
	vec3 d = vec3( cos( az ) * cos( el ), sin( el ), sin( az ) * cos( el ) ), sun = vec3( sqrt( max( 1.0 - uMuS * uMuS, 0.0 ) ), uMuS, 0.0 );
	float h0 = ${H0.toFixed(3)}, r0 = RG + h0, T = toTop( h0, max( d.y, 0.0005 ) ), c = dot( d, sun ), n = float( uN );
	float pR = 0.0596831 * ( 1.0 + c * c ); vec4 tr = vec4( 1.0 ), L = vec4( 0.0 );
	for ( int i = 0; i < uN; i ++ ) {
		float a = float( i ) / n, b = float( i + 1 ) / n, dt = T * ( b * b - a * a ), t = T * 0.5 * ( a * a + b * b );
		float r = sqrt( r0 * r0 + t * t + 2.0 * r0 * d.y * t ), h = h0 + ( t * t + 2.0 * r0 * d.y * t ) / ( r + r0 ), ms = ( r0 * uMuS + t * c ) / r;
		vec3 q = dens( h ); vec4 sR = q.x * uBR, sM = q.y * uBM * uAer.x, e = max( extinct( q ), vec4( 1e-9 ) ), st = exp( - e * dt );
		L += tr * ( 1.0 - st ) / e * ( haze ? trans( h, ms ) * sM : trans( h, ms ) * sR * pR + ( sR + sM ) * multi( h, ms ) ); tr *= st;
	}
	outColor = vec4( max( ( uToRgb * L ).rgb, vec3( 0.0 ) ) * uPre, 1.0 );
}`;

export const SKY_VIEW_SIZE = 128;
/** GLSL: clear-sky radiance toward d (unit), as linear sRGB, twilight gain included. Needs `uSunVec` (vec3, toward the sun) from DOME_NUMBERS. */
export const SKY_LOOKUP = /* glsl */ `
uniform sampler2D tSkyView;
float hgPhase( float c, float g ) { return ( 1.0 - g * g ) / ( 12.566371 * pow( 1.0 + g * g - 2.0 * g * c, 1.5 ) ); }
vec3 skyView( vec3 d ) {
	float el = asin( clamp( d.y, 0.0, 1.0 ) ), c = dot( normalize( d.xz + vec2( 1e-6, 0.0 ) ), normalize( uSunVec.xz + vec2( 1e-6, 0.0 ) ) ), m = clamp( dot( d, uSunVec ), - 1.0, 1.0 );
	vec2 uv = sqrt( vec2( acos( clamp( c, - 1.0, 1.0 ) ) * 0.31830989, el * 0.63661977 ) ) * ${((SKY_VIEW_SIZE - 1) / SKY_VIEW_SIZE).toFixed(8)} + ${(0.5 / SKY_VIEW_SIZE).toFixed(8)}; uv.y *= 0.5;
	return textureLod( tSkyView, uv, 0.0 ).rgb + textureLod( tSkyView, uv + vec2( 0.0, 0.5 ), 0.0 ).rgb * ( 0.5 * hgPhase( m, 0.80 ) + 0.46 * hgPhase( m, 0.45 ) + 0.04 * hgPhase( m, 0.965 ) );
}
`;

export class Atmosphere {
  readonly transmittance = colorTarget(256, 64); readonly multiple = colorTarget(64, 16); readonly view = colorTarget(SKY_VIEW_SIZE, SKY_VIEW_SIZE * 2);
  private u = {
    uBR: { value: new THREE.Vector4(...LAM4.map(rayleigh)) }, uBM: { value: new THREE.Vector4() }, uBO: { value: new THREE.Vector4(...[3.215e-25, 4.266e-25, 9.016e-26, 8.451e-27].map(ozone)) },
    uAer: { value: new THREE.Vector3(SSA, HAER, 0.15) }, tTrans: { value: this.transmittance.texture }, tMulti: { value: this.multiple.texture },
    uMuS: { value: 1 }, uPre: { value: 1 }, uToRgb: { value: new THREE.Matrix4() },
  };
  private mTrans = passMaterial('sky-transmittance', TRANS_FRAG, { ...this.u, uN: { value: 40 } });
  private mMulti = passMaterial('sky-multiple', MULTI_FRAG, { ...this.u, uN: { value: 18 }, uDirs: { value: 48 } });
  private mView = passMaterial('sky-view', VIEW_FRAG, { ...this.u, uN: { value: 32 }, uHalf: { value: SKY_VIEW_SIZE } });
  private aod = -1; private albedo = -1; private mu = 9;

  constructor(private passes: Passes) {
    const m = TO_RGB; this.u.uToRgb.value.set(...m[0] as [number, number, number, number], ...m[1] as [number, number, number, number], ...m[2] as [number, number, number, number], 0, 0, 0, 0);
  }
  get materials(): THREE.Material[] { return [this.mTrans, this.mMulti, this.mView]; }
  /** Re-render whatever is out of date. `aod` = haze optical depth at 550 nm. Returns true if the sky changed. */
  update(sunAltitude: number, aod: number, groundAlbedo: number, gain: number, force = false): boolean {
    let changed = force;
    if (force || Math.abs(aod - this.aod) > 0.004 || Math.abs(groundAlbedo - this.albedo) > 0.03) {
      this.aod = aod; this.albedo = groundAlbedo; this.u.uAer.value.z = groundAlbedo;
      this.u.uBM.value.set(...LAM4.map((l) => (aod * (l / 550) ** -ANGSTROM) / HAER) as [number, number, number, number]);
      this.passes.draw(this.mTrans, this.transmittance); this.passes.draw(this.mMulti, this.multiple); changed = true;
    }
    const mu = Math.sin(sunAltitude); if (changed || Math.abs(mu - this.mu) > 1.2e-4 || Math.abs(gain / this.u.uPre.value - 1) > 0.004) { this.mu = mu; this.u.uMuS.value = mu; this.u.uPre.value = gain; this.passes.draw(this.mView, this.view); changed = true; }
    return changed;
  }

  /** Colour × illuminance of the sun's disc seen from height h (km), full spectral integral. Zero once the disc is below that point's horizon. */
  static sunlight(altitude: number, h: number, aod: number, out: THREE.Color): THREE.Color {
    let r = 0, g = 0, b = 0; const R = RG + h, dip = -Math.acos(RG / R), N = 5;
    for (let k = 0; k < N; k++) { // average over the disc so that sunset fades instead of switching
      const el = altitude + ((k - (N - 1) / 2) / N) * 2 * 0.00465; if (el < dip) continue;
      const mu = Math.sin(el), rm = R * mu, d = -rm + Math.sqrt(rm * rm + (RT - R) * (RT + R)); let oR = 0, oM = 0, oO = 0; const n = 28;
      for (let i = 0; i < n; i++) { const f = (i + 0.5) / n, t = d * f * f, dt = (d * 2 * f) / n, z = Math.max(0, Math.sqrt(R * R + t * t + 2 * rm * t) - RG); oR += Math.exp(-z / 8) * dt; oM += Math.exp(-z / HAER) * dt; oO += Math.max(0, 1 - Math.abs(z - 25) / 15) * dt; }
      for (let i = 0; i < LAM.length; i++) { const T = Math.exp(-(rayleigh(LAM[i]) * oR + ((aod * (LAM[i] / 550) ** -ANGSTROM) / HAER) * oM + ozone(OZONE[i]) * oO)); r += WEIGHTS[i][0] * T; g += WEIGHTS[i][1] * T; b += WEIGHTS[i][2] * T; }
    }
    return out.setRGB(Math.max(r, 0) / N, Math.max(g, 0) / N, Math.max(b, 0) / N, THREE.LinearSRGBColorSpace);
  }
}
