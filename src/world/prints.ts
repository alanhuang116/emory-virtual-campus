import * as THREE from 'three';
import { SHOE, type Sole } from '../characters/feet.ts';
import { touchdown } from '../characters/gait.ts';
import type { Clip, Gender } from '../characters/data.ts';
import type { CrowdSystem } from '../characters/crowd.ts';
import type { Agent } from '../characters/npc.ts';
import { Pose, Skeleton } from '../characters/pose.ts';
import type { GameContext, GameSystem, QualitySettings, SurfaceType } from '../core/types.ts';
import type { Cycle } from '../player/cycle.ts';
import type { AvatarLike } from '../player/player.ts';
import { EM_LENS_VERTEX, EM_PARS, EM_SHARED, G } from '../render/globals.ts';
import { Lie, snowAt, snowFor, SNOW_GLSL, UNDER, ways } from './snow.ts';
import { litUniforms } from './vegetation/shaders.ts';
import { GROUND_SUN } from './vegetation/turf.ts';

/**
 * What feet and wheels leave behind in the snow. Every shoe that comes down (the visitor's own, those of the people round him) and every bit of the track of his bicycle is a flat piece laid on the ground, all of them in one draw call.
 * A piece brings no light of its own: it multiplies the picture below it by 0 … 2, so it lies in the same sun and shade as the snow and has the colour of the evening. What it adds is worked out for each pixel: the look down between the
 * walls of the hollow, the shadow of the wall that stands towards the sun, the brighter wall opposite, the pattern of the sole, and the ground that comes through where the snow is thin.
 * Where and how much snow there is to press says snow.ts, for the piece as a whole and once more for each pixel. While it goes on snowing they fill up; when the snow has melted they are gone.
 */

/** Numbers per piece, and what they mean: both ends (place, how the ground rises to the right), across at both ends (angle), metres along, the ground (kind + relief, how trodden, how that changes), sky, share that stays on the slope, depth, snow fallen when it was made;
 * code (shape + 8 right foot + 16 ground), clock when it is gone, size, half its width; a newer piece on top of it (place, angle, size); how much snow lay then, half the width of a track at both ends, how smeared. */
const N = 32, GONE = 21, SIZE = 22, BORN = 19, TOP = 24, LAIN = 28;
/** Pieces for the visitor's shoes, for his bicycle, for everybody else. */
const ROOM = { mini: [500, 240, 260], low: [700, 320, 340], medium: [1100, 600, 600], high: [1600, 900, 900], ultra: [1600, 900, 900] } as const;
/** Metres round the visitor in which other people leave prints: the map of ways reaches a little further. How far away prints are drawn. */
const NEAR = 21, FAR = 130;
/** Seconds of thick snowfall that fill a print; seconds in which an old one fades to make room; so much of a ring is on its way out. */
const FULL = 700, FADE = 5, LEAVING = 0.08;
/** Shapes: four soles, then the track of a tyre. */
const TYRE = 4, WIDE = 0.019;
/** Where the snow lies on blades and crumbs, some of them come through it when it is pressed. */
const SPIKY: Partial<Record<SurfaceType, number>> = { grass: 0.17, dirt: 0.1, mulch: 0.14, gravel: 0.1 };
const GROUND: SurfaceType[] = ['grass', 'dirt', 'mulch', 'asphalt', 'concrete', 'brick', 'stone', 'gravel', 'wood', 'metal', 'track', 'water'];

// ---- the shapes of the soles -----------------------------------------------------------------------------------------------------------------
/** A left shoe of 30 cm seen from above, toes up: along, across (right is where the big toe is), radius. */
const SOLES: readonly (readonly (readonly [number, number, number])[])[] = [
  [[-0.112, 0, 0.038], [-0.08, -0.001, 0.0385], [-0.04, -0.005, 0.035], [0, -0.007, 0.0355], [0.035, -0.002, 0.0445], [0.062, 0.001, 0.0488], [0.088, 0.004, 0.0455], [0.116, 0.007, 0.034]], // sneaker
  [[-0.11, 0, 0.04], [-0.07, 0, 0.0405], [-0.03, -0.003, 0.038], [0, -0.005, 0.0385], [0.035, -0.001, 0.0465], [0.062, 0.001, 0.0505], [0.088, 0.003, 0.0475], [0.113, 0.005, 0.037]], // boot, its heel stands by itself
  [[-0.118, 0, 0.032], [-0.085, 0, 0.0325], [-0.045, -0.006, 0.0255], [0, -0.007, 0.0265], [0.035, -0.001, 0.0385], [0.062, 0.002, 0.043], [0.09, 0.005, 0.0385], [0.122, 0.009, 0.028]], // a light shoe
  [[-0.108, 0.001, 0.042], [-0.075, -0.001, 0.0395], [-0.035, -0.008, 0.032], [0, -0.009, 0.034], [0.035, -0.003, 0.046], [0.06, 0.001, 0.0505], [0.088, 0.004, 0.0455], [0.117, 0.006, 0.033]], // running shoe
];
const TW = 36, TH = 84, SPAN = [0.18, 0.42] as const, /** Distances up to so many metres are told apart. */ REACH = 0.06;
/** For each place round a sole: distance to its outline (outside positive), which way is out, how hard it presses there. */
function shapes(): THREE.DataArrayTexture {
  const d = new Uint8Array(TW * TH * 4 * SOLES.length), f = new Float32Array(TW * TH);
  SOLES.forEach((S, k) => {
    const c: number[] = []; for (let i = 0; i + 1 < S.length; i++) for (let j = 0; j < 3; j++) { const t = j / 3, e = t * t * (3 - 2 * t); c.push(S[i][0] + (S[i + 1][0] - S[i][0]) * t, S[i][1] + (S[i + 1][1] - S[i][1]) * e, S[i][2] + (S[i + 1][2] - S[i][2]) * e); } c.push(...S[S.length - 1]);
    for (let y = 0, o = 0; y < TH; y++) for (let x = 0; x < TW; x++, o++) { const u = ((x + 0.5) / TW - 0.5) * SPAN[0], v = ((y + 0.5) / TH - 0.5) * SPAN[1]; let m = 9; for (let i = 0; i < c.length; i += 3) { const q = Math.sqrt((v - c[i]) ** 2 + (u - c[i + 1]) ** 2) - c[i + 2]; if (q < m) m = q; } if (k === 1) m = Math.max(m, 0.016 - Math.abs(v + 0.028 - u * 0.12)); f[o] = m; }
    for (let y = 0, o = 0; y < TH; y++) for (let x = 0; x < TW; x++, o++) {
      const u = ((x + 0.5) / TW - 0.5) * SPAN[0], v = ((y + 0.5) / TH - 0.5) * SPAN[1], gx = f[o + (x < TW - 1 ? 1 : 0)] - f[o - (x ? 1 : 0)], gy = f[o + (y < TH - 1 ? TW : 0)] - f[o - (y ? TW : 0)], l = Math.hypot(gx, gy) || 1, p = o * 4 + k * TW * TH * 4, arch = Math.exp(-(((v + 0.02) / 0.034) ** 2)) * Math.min(1, Math.max(0, 0.55 + u * 22));
      d[p] = Math.round(Math.min(1, Math.max(0, f[o] / (2 * REACH) + 0.5)) * 255); d[p + 1] = Math.round((gx / l) * 127.5 + 127.5); d[p + 2] = Math.round((gy / l) * 127.5 + 127.5); d[p + 3] = Math.round((1 - 0.55 * arch) * 255);
    }
  });
  const t = new THREE.DataArrayTexture(d, TW, TH, SOLES.length); t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

// ---- programs ----------------------------------------------------------------------------------------------------------------------------------
const VARY = /* glsl */ `
vary highp vec4 vP;   // metres across and along the piece; place in the world
vary vec4 vE;         // from here to the eye, in the frame of the piece; how much of it is to be seen
vary vec3 vSun;       // share of the light that comes from the sun
vary vec4 vTop;       // place in the frame of the piece that lies on top, its size; half the width of a track here; of a sole: how much comes through between the blades of a lawn
flat vary vec4 vL;    // to the sun, in the frame of the piece; how smeared
flat vary vec4 vK;    // shape, side, size, depth
flat vary vec4 vF;    // how full it is, open sky, snow when it was made, a number of its own
flat vary vec3 vTint; // the ground below against fresh snow
vary vec2 vFrom;`;
const VERT = /* glsl */ `
#define EM_CORE
${EM_SHARED}${EM_LENS_VERTEX}precision highp sampler3D;
${EM_PARS}${GROUND_SUN}
in vec4 iA, iB, iC, iD, iE, iF, iG, iH; uniform vec4 uNow; // clock, snow fallen, seconds that fill a print, how far one sees them
${VARY.replace(/\bvary\b/g, 'out')}
const vec3 TINT[ 12 ] = vec3[ 12 ]( vec3( 0.115, 0.110, 0.055 ), vec3( 0.105, 0.075, 0.050 ), vec3( 0.075, 0.052, 0.036 ), vec3( 0.062, 0.062, 0.064 ), vec3( 0.250, 0.235, 0.210 ), vec3( 0.200, 0.100, 0.072 ), vec3( 0.190, 0.182, 0.170 ), vec3( 0.170, 0.150, 0.125 ), vec3( 0.150, 0.105, 0.070 ), vec3( 0.200, 0.200, 0.200 ), vec3( 0.170, 0.075, 0.060 ), vec3( 0.060 ) );
void main() {
	vP = vE = vTop = vec4( 0.0 ); vL = vK = vF = vec4( 0.0 ); vSun = vTint = vec3( 0.0 ); vFrom = vec2( 0.0 ); gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 );
	vec3 mid = ( iA.xyz + iB.xyz ) * 0.5; float ground = floor( iF.x / 16.0 ), kind = iF.x - 16.0 * ground, side = kind > 7.5 ? - 1.0 : 1.0, away = distance( mid, cameraPosition ), full = clamp( ( uNow.y - iE.w ) / uNow.z + 0.8 * max( uEmWeather.z - iH.x, 0.0 ), 0.0, 1.0 ); /* as long as the ground is only turning white, the new snow is thicker than any print */ kind -= kind > 7.5 ? 8.0 : 0.0;
	float show = clamp( ( iF.y - uNow.x ) * ${(1 / FADE).toFixed(3)}, 0.0, 1.0 ) * clamp( 5.0 - 5.0 * away / uNow.w, 0.0, 1.0 ) * clamp( 4.0 - 4.0 * full, 0.0, 1.0 );
	if ( iF.z > 0.0 && show > 0.0 ) {
		float t = position.y, a = mix( iC.x, iC.y, t ), wide = kind > 3.5 ? mix( iH.y, iH.z, t ) + 0.020 : iF.w; vec3 r = vec3( cos( a ), 0.0, sin( a ) ), p = mix( iA.xyz, iB.xyz, t ) + r * ( position.x * wide ); p.y += mix( iA.w, iB.w, t ) * position.x * wide;
		vec3 F = normalize( iB.xyz - iA.xyz ), R = normalize( vec3( r.x, ( iA.w + iB.w ) * 0.5, r.z ) ), U = normalize( cross( R, F ) ), E = cameraPosition - p, L = uEmSunDir;
		// the light that falls here: how much of it is the sun's
		vec4 vis = emVisCoeffs( p + vec3( 0.0, 0.3, 0.0 ) ); vec3 amb = emAmbientIrradiance( p, vec3( 0.0, 1.0, 0.0 ), vis ) + turfLamps( p, p.y, vec3( 0.0, 1.0, 0.0 ) ), sun = uEmSunColor * ( max( dot( L, U ), 0.0 ) * emCloudShadow( p ) * turfSun( p + vec3( 0.0, 0.03, 0.0 ) ) );
		float x = - E.y * uEmHaze.y, haze = exp( uEmHaze.x * length( E ) * exp( x ) * ( 1.0 + 0.1667 * x * x ) );
		vP = vec4( position.x * wide, mix( iC.z, iC.w, t ), p.xz ); vE = vec4( dot( E, R ), dot( E, F ), dot( E, U ), show * haze ); vSun = sun / max( amb + sun, vec3( 1e-4 ) ); vL = vec4( dot( L, R ), dot( L, F ), max( dot( L, U ), 0.02 ), iH.w ); vK = vec4( kind, side, iF.z, iE.z );
		vF = vec4( full, clamp( iE.x * uEmRimAt.z + uEmRimAt.w, 0.0, 1.0 ) * iE.y, min( uEmWeather.z, iH.x + 0.02 ), fract( dot( iA.xz, vec2( 3.17, 5.71 ) ) ) ); vTint = TINT[ int( ground ) ] / vec3( 0.84, 0.87, 0.92 ); vFrom = vec2( iD.x, iD.y + dot( p.xz - mid.xz, iD.zw ) );
		vec2 q = p.xz - iG.xy; float ca = cos( iG.z ), sa = sin( iG.z ); vTop = vec4( q.x * ca + q.y * sa, q.x * sa - q.y * ca, iG.w, kind > 3.5 ? mix( iH.y, iH.z, t ) : iH.z );
		vec4 mv = viewMatrix * vec4( p, 1.0 ); gl_Position = projectionMatrix * vec4( mv.xyz * ( 0.9958 - 0.0001 * min( away, 60.0 ) ), 1.0 ); // drawn at its true place, but a little nearer in depth: the ground has small bumps of its own
	}
}`;
const FRAG = /* glsl */ `
${EM_SHARED}precision highp sampler2DArray; uniform sampler2DArray uSoles; out vec4 o;
${VARY.replace(/\bvary\b/g, 'in')}${SNOW_GLSL}
/** Distance to the outline of the sole or the track, outside positive; which way is out; how hard it presses. */
vec4 outline( vec2 p ) {
	vec4 t = texture( uSoles, vec3( p * vec2( vK.y, 1.0 ) / ( vK.z * vec2( ${SPAN[0]}, ${SPAN[1]} ) ) + 0.5, vK.x ) ), s = vec4( ( t.r - 0.5 ) * ${(2 * REACH).toFixed(2)} * vK.z, ( t.gb * 2.0 - 1.0 ) * vec2( vK.y, 1.0 ), t.a );
	return vK.x > 3.5 ? vec4( abs( p.x ) - vTop.w, sign( p.x ), 0.0, 1.0 ) : s;
}
/** 0 in the grooves of a sole, where the snow stays higher … 1 under its lugs. */
float lugs( vec2 p, float px ) {
	vec2 q = p * vec2( vK.y, 1.0 ) / vK.z; float fold = abs( fract( q.x / 0.030 + 0.25 ) - 0.5 ), t = q.y / 0.0125 + fold * 1.1, ring = length( q - vec2( 0.002, 0.056 ) ), deep = 1.0;
	if ( vK.x > 3.5 ) t = p.y / 0.026 + abs( p.x ) * 34.0; else if ( vK.x > 2.5 ) t = q.y / 0.0165 - q.x * 20.0 * sign( q.y + 0.02 ); else if ( vK.x > 1.5 ) { t = q.y / 0.009; deep = 0.4; } else if ( vK.x > 0.5 ) { t = q.y / 0.022; float across = abs( fract( q.x / 0.026 + 0.5 * floor( t ) ) - 0.5 ) * 2.0; deep = 1.0 - 0.8 * smoothstep( 0.62, 0.80, across ); } else if ( ring < 0.024 ) t = ring / 0.0085;
	return mix( 0.6, clamp( ( abs( fract( t ) - 0.5 ) * 2.0 - 0.40 ) / clamp( px * 150.0, 0.22, 2.0 ) + 0.5, 0.0, 1.0 ) * deep, clamp( 1.7 - px * 260.0, 0.0, 1.0 ) );
}
void main() {
	vec2 p = vP.xy, dx = dFdx( vP.zw ), dy = dFdy( vP.zw ); float lx = length( dx ), ly = length( dy ), px = 0.7 * max( length( dFdx( p ) ), length( dFdy( p ) ) ), size = vK.z, full = vF.x, loose = clamp( full * 1.6, 0.0, 1.0 ), smear = vL.w;
	vec3 snow = snowHere( vP.zw, vFrom, vF.y, vF.z, sqrt( lx * ly ) ); vec4 grain = texture( uClouds, vP.zw * 6.1 + vF.w ); float crumb = grain.g - 0.5, blot = grain.r - 0.5, edge = crumb * ( 0.0055 + 0.014 * loose + 0.010 * smear ) + blot * 0.005;
	vec4 a = outline( p ); float d0 = a.x + edge, w = max( px, 0.0014 + 0.012 * loose ), inside = smoothstep( w, - w, d0 ), h = vK.w * ( 1.0 - full ) * mix( 0.45, 1.0, a.w ) * mix( 1.0, 0.55 + 0.6 * smoothstep( - 0.10, 0.08, p.y ), vK.x < 3.5 ? smear : 0.0 );
	vec2 to = vL.xy / max( vL.z, 0.16 ), b = p; float d1 = d0, deep = 1.0, wall = 0.0; vec4 c = a;
	#ifndef LEAN
		// the line of sight goes down into the hollow until it meets its floor or the wall opposite
		vec2 way = - vE.xy / max( vE.z, 0.17 * length( vE.xy ) + 1e-4 ) * h; c = outline( p + way ); d1 = c.x + edge; if ( d1 > 0.0 ) deep = clamp( d0 / min( d0 - d1, - 1e-5 ), 0.0, 1.0 ); b = p + way * deep; wall = smoothstep( 0.0, max( px, 0.0025 ), d1 );
	#else
		wall = 0.7 * smoothstep( - 0.013, - 0.002, d0 );
	#endif
	// and from there towards the sun: under the edge of the snow it is in the shade
	float e = outline( b + to * h * deep ).x + edge, soft = 0.0015 + px + 0.10 * h * deep + 0.010 * loose, lit = mix( 0.16, 1.0, smoothstep( soft, - soft, e ) ), s = max( - d1, 0.0 ), shut = 1.0 - s / sqrt( s * s + h * h + 1e-6 ), keep = ( 1.0 - 0.6 * smear ) * clamp( 1.0 - 5.0 * full, 0.0, 1.0 ) * smoothstep( - 0.34, 0.06, blot + 0.3 * crumb ), lug = mix( 0.6, lugs( b, px ), keep );
	#ifndef LEAN
		float ridge = keep * clamp( 1.4 - px * 330.0, 0.0, 1.0 ); if ( ridge > 0.0 ) lit *= 1.0 + 0.55 * ridge * ( lugs( b + normalize( vL.xy + 1e-4 ) * 0.0028, px ) - lugs( b, px ) ); // the snow between the lugs stands up a little and has a sunny side
	#endif
	 float pack = clamp( snow.z * 1.1 - snow.y * 0.3, 0.0, 1.0 ), thin = 1.0 - snow.y, bare = smoothstep( 0.40, 0.62, thin * 0.62 + 0.10 * lug + blot * 0.9 + crumb * 0.35 + 0.08 * smear + ( vK.x < 3.5 ? vTop.w : 0.0 ) ) * clamp( 1.0 - 3.0 * full, 0.0, 1.0 );
	vec3 floor_ = mix( mix( mix( vec3( 0.80, 0.825, 0.865 ), vec3( 0.58, 0.625, 0.69 ), lug ), vec3( 0.97 ), 0.75 * pack ), vTint, bare * 0.85 ); floor_ = mix( floor_, vec3( 1.0 ), clamp( full * 1.7, 0.0, 1.0 ) );
	vec3 sky = 1.0 - vSun, bottom = floor_ * ( sky * ( 1.0 - 0.45 * shut ) + vSun * lit ), side = 0.97 * ( sky * ( 0.52 + 0.38 * ( 1.0 - deep ) ) + vSun * ( max( - dot( c.yz, vL.xy ), 0.0 ) / max( vL.z, 0.16 ) * lit * 0.9 + 0.13 ) );
	// what the foot has pushed up lies round it as a low rim
	float rim = exp( - max( d0, 0.0 ) / ( 0.006 + 0.006 * smear ) ) * ( 1.0 - loose ) * min( vK.w * 45.0, 1.0 ); vec3 rest = 1.0 + rim * ( vSun * clamp( dot( a.yz, vL.xy ) / max( vL.z, 0.25 ) * 0.42, - 0.45, 0.45 ) - sky * 0.05 + crumb * 0.25 );
	vec3 f = mix( rest, mix( bottom, side, wall ), inside );
	// a newer print has pressed this one flat where it lies on it
	float over = vTop.z == 0.0 ? 1.0 : vTop.z > 0.0 ? smoothstep( - 0.002, 0.004 + px, length( vec2( vTop.x, vTop.y - clamp( vTop.y, - 0.098 * vTop.z, 0.098 * vTop.z ) ) ) - 0.047 * vTop.z ) : smoothstep( 0.0, 0.003 + px, max( abs( vTop.x ) - ${WIDE.toFixed(3)}, abs( vTop.y ) + vTop.z ) );
	o = vec4( 0.5 * mix( vec3( 1.0 ), clamp( f, 0.0, 2.0 ), snow.x * over * vE.w ), 1.0 );
}`;

/** A stretch of the list that is filled again and again from its beginning. */
class Ring { next = 0; constructor(readonly from: number, readonly size: number) {} }
/** What a wheel of the bicycle knows of the way it has come. */
interface Bow { x: number; z: number; a: number; /** Metres rolled. */ g: number; on: boolean }

export interface PrintDeps { player: { readonly figure: AvatarLike | null; readonly seated?: boolean }; crowd?: CrowdSystem; bike?: { readonly cycle: Cycle | null } }

export class Prints implements GameSystem {
  readonly name = 'prints'; private ctx!: GameContext; private mesh: THREE.Mesh | null = null; private geometry: THREE.InstancedBufferGeometry | null = null; private uniforms = { uNow: { value: new THREE.Vector4(0, 0, FULL, FAR) }, uClouds: { value: null as THREE.Texture | null }, uSoles: { value: null as THREE.Texture | null } };
  /** 0 nothing there, 1 in the making, 2 ready. */ private stage = 0; private lean = false; private made = 0;
  private D = new Float32Array(0); private buffer!: THREE.InstancedInterleavedBuffer; private rings: Ring[] = []; private used = 0; private clock = 0; private fallen = 0; /** Changed since the last picture; or all of it. */ private dirty: number[] = []; private whole = true;
  /** Pieces by the half metre of ground they lie on: first of a cell, next and cell of each piece. */ private head = new Int32Array(2048).fill(-1); private link = new Int32Array(0); private cell = new Int32Array(0);
  private mid = new Lie(); private one = new Lie(); private corner = new Float32Array(4); private n = new THREE.Vector3();
  /** Pieces made so far, those there now, and milliseconds in a picture on average. */ readonly stats = { made: 0, there: 0, ms: 0 };

  constructor(private deps: PrintDeps) {}
  async init(ctx: GameContext): Promise<void> { this.ctx = ctx; snowFor(ctx.quality.tier); this.lean = small(ctx.quality.tier); }

  // ---- the list ------------------------------------------------------------------------------------------------------------------------------
  private build(): void {
    const room = ROOM[this.ctx.quality.tier], all = room[0] + room[1] + room[2]; let from = 0; this.rings = room.map((n) => { const r = new Ring(from, n); from += n; return r; }); this.D = new Float32Array(all * N); this.link = new Int32Array(all).fill(-1); this.cell = new Int32Array(all).fill(-1);
    const g = (this.geometry = new THREE.InstancedBufferGeometry()), b = (this.buffer = new THREE.InstancedInterleavedBuffer(this.D, N, 1)); b.setUsage(THREE.DynamicDrawUsage); b.onUpload(() => { this.whole = false; }); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, 0, 0, 1, 0, 0, -1, 1, 0, 1, 1, 0]), 3)); g.setIndex([0, 1, 2, 2, 1, 3]); 'ABCDEFGH'.split('').forEach((c, i) => g.setAttribute(`i${c}`, new THREE.InterleavedBufferAttribute(b, 4, i * 4))); g.instanceCount = 1;
    const m = (this.mesh = new THREE.Mesh(g, this.material())); m.name = 'prints'; m.frustumCulled = false; m.matrixAutoUpdate = false; m.receiveShadow = true; m.renderOrder = -9; m.raycast = () => {};
  }
  private material(): THREE.ShaderMaterial {
    this.uniforms.uSoles.value ??= shapes();
    return new THREE.ShaderMaterial({ name: 'prints', glslVersion: THREE.GLSL3, defines: this.lean ? { LEAN: '' } : {}, uniforms: litUniforms(this.uniforms), lights: true, vertexShader: VERT, fragmentShader: FRAG, side: THREE.DoubleSide, transparent: true, depthWrite: false, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.DstColorFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor });
  }
  /** Snow is on its way: the program is made beside the running page, like those of the ground. */
  private async prepare(): Promise<void> {
    this.stage = 1; const at = ++this.made; ways.prepare(this.ctx); if (!this.mesh) this.build(); const { renderer: r, camera, scene } = this.ctx, was = r.getRenderTarget(), rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType }); let job: Promise<unknown>; try { r.setRenderTarget(rt); job = r.compileAsync(this.mesh!, camera, scene); } finally { r.setRenderTarget(was); rt.dispose(); }
    await job; await new Promise((ok) => setTimeout(ok, 600)); if (at === this.made) this.ready();
  }
  private ready(): void { this.stage = 2; if (!this.mesh!.parent) this.ctx.scene.add(this.mesh!); }
  compile(): void { if (!this.snowy) return; if (!this.mesh) this.build(); ways.prepare(this.ctx); this.ctx.renderer.compile(this.mesh!, this.ctx.camera, this.ctx.scene); this.made++; this.ready(); }
  private get snowy(): boolean { return G.uEmWeather.value.z > 0.001 || this.ctx.env.weather === 'snow'; }
  setQuality(q: QualitySettings): void { snowFor(q.tier); ways.again(); const lean = small(q.tier); if (lean === this.lean) return; this.lean = lean; if (!this.mesh) return; const old = this.mesh.material as THREE.Material; this.mesh.material = this.material(); old.dispose(); }

  /** The next place of a ring; who has been there since the last round goes, and the one some way ahead begins to fade. */
  private slot(r: Ring): number {
    const i = r.from + r.next, a = r.from + ((r.next + Math.ceil(r.size * LEAVING)) % r.size), D = this.D; r.next = (r.next + 1) % r.size; if (D[i * N + SIZE] > 0) this.drop(i); if (D[a * N + SIZE] > 0 && D[a * N + GONE] > this.clock + FADE) { D[a * N + GONE] = this.clock + FADE; this.dirty.push(a); } if (i >= this.used) this.used = i + 1; this.stats.made++; this.stats.there++; return i;
  }
  private drop(i: number): void {
    if (!(this.D[i * N + SIZE] > 0)) return; this.D[i * N + SIZE] = 0; this.dirty.push(i); this.stats.there--; const c = this.cell[i]; if (c < 0) return; let k = this.head[c]; if (k === i) this.head[c] = this.link[i]; else { while (k >= 0 && this.link[k] !== i) k = this.link[k]; if (k >= 0) this.link[k] = this.link[i]; } this.cell[i] = -1;
  }
  private file(i: number, x: number, z: number): void { const c = hash(Math.floor(x * 2), Math.floor(z * 2)); this.cell[i] = c; this.link[i] = this.head[c]; this.head[c] = i; }
  /** Everything has melted. */
  private clear(): void { if (!this.used) return; const D = this.D; for (let i = 0; i < this.used; i++) { D[i * N + SIZE] = 0; this.cell[i] = -1; } this.head.fill(-1); for (const r of this.rings) r.next = 0; this.used = this.stats.there = 0; this.dirty.length = 0; this.last.fill(-1); this.wheels.length = 0; this.live = this.live2 = -1; this.whole = true; this.send(); }

  /** What lay here before, under a new piece that points along sx, sz (its axis is so long to either side, and it is so wide): what it covers altogether goes, of the rest only that is left which it does not touch. `size`: of a sole, negative half the length of a track. */
  private cover(i: number, x: number, y: number, z: number, sx: number, sz: number, half: number, wide: number, angle: number, size: number): void {
    const D = this.D, reach = half + 0.16, i0 = Math.floor((x - reach) * 2), i1 = Math.floor((x + reach) * 2), j0 = Math.floor((z - reach) * 2), j1 = Math.floor((z + reach) * 2);
    for (let a = i0; a <= i1; a++) for (let b = j0; b <= j1; b++) for (let k = this.head[hash(a, b)], next = -1; k >= 0; k = next) {
      next = this.link[k]; if (k === i) continue; const o = k * N, ax = D[o], az = D[o + 2], bx = D[o + 4], bz = D[o + 6], cx = (ax + bx) / 2, cz = (az + bz) / 2; if (Math.floor(cx * 2) !== a || Math.floor(cz * 2) !== b || Math.abs((D[o + 1] + D[o + 5]) / 2 - y) > 0.3) continue; const own = Math.hypot(bx - ax, bz - az) / 2, d = Math.hypot(cx - x, cz - z); if (d > own + half) continue;
      // nearest points of the two axes, looked for at five places of the older one
      const was = D[o + 29] ? (D[o + 29] + D[o + 30]) / 2 : 0.047 * D[o + SIZE]; let near = 9, under = 0; for (let t = -2; t < 3; t++) { const px = cx + ((bx - ax) * t) / 5 - x, pz = cz + ((bz - az) * t) / 5 - z, l = Math.max(-half, Math.min(half, px * sx + pz * sz)), q = Math.hypot(px - sx * l, pz - sz * l); if (q < near) near = q; if (q < wide - 0.4 * was) under++; }
      if (near > wide + was - 0.004) continue; if (under >= 4 && own < half + 0.12) this.drop(k); else if (D[o + TOP + 3] && under >= 2 && own < 0.3) { D[o + GONE] = Math.min(D[o + GONE], this.clock + 1); this.dirty.push(k); } else { D[o + TOP] = x; D[o + TOP + 1] = z; D[o + TOP + 2] = angle; D[o + TOP + 3] = size; this.dirty.push(k); } // trodden twice, nothing is left of it that one could still tell
    }
  }
  /** Heights of a piece: its ends lie so far before and behind x, z, its corners so far to the sides; the drawn ground counts. Ends that would hang over an edge or stand in a step are cut off: what is left of the length is in `ends`. */
  private lay(o: number, x: number, y: number, z: number, sx: number, sz: number, back: number, front: number, wide: number): void {
    const w = this.ctx.world, D = this.D, ground = Math.abs(w.groundHeight(x, z) - y) < 0.03, up = ground ? ways.lift(w, x, z) : 0, at = (l: number, s: number): number => this.floor(x + sx * l - sz * s, z + sz * l + sx * s, y + 0.3); let slope = 0; { const f = at(0.06, 0) - at(-0.06, 0); if (Math.abs(f) < 0.07) slope = f / 0.12; }
    for (let e = 0; e < 2; e++) {
      let l = e ? front : -back; if (Math.abs(at(l, 0) - y - slope * l) > 0.05) { let a = 0, b = l; for (let k = 0; k < 5; k++) { const m = (a + b) / 2; if (Math.abs(at(m, 0) - y - slope * m) > 0.03) b = m; else a = m; } l = a; }
      const p = at(l, wide), q = at(l, -wide), even = Math.abs(p - q) < 0.09 && Math.abs((p + q) / 2 - y - slope * l) < 0.05, k = o + e * 4; D[k] = x + sx * l; D[k + 1] = (even ? (p + q) / 2 : y + slope * l) + up; D[k + 2] = z + sz * l; D[k + 3] = even ? (q - p) / (2 * wide) : 0; D[o + 10 + e] = l;
    }
  }
  /** What one stands on at x, z, looked for from a height down; on stairs the steps one sees, not the ramp that carries the body. */
  private floor(x: number, z: number, from: number): number { const l = this.deps.crowd?.library; return l?.world ? l.ground(x, z, from) : this.ctx.world.floorHeight(x, z, from); }
  /** Snow at the middle, and as much before and behind it: the most of it, or 0. */
  private snow(x: number, y: number, z: number, ex: number, ez: number): number { const w = this.ctx.world, { mid, one } = this; snowAt(w, x, y, z, mid); if (mid.kind === UNDER.never) return 0; let c = mid.cover; snowAt(w, x + ex, y, z + ez, one); if (one.kind !== UNDER.never) c = Math.max(c, one.cover); snowAt(w, x - ex, y, z - ez, one); return Math.max(c, one.kind === UNDER.never ? 0 : one.cover); }
  /** What a piece has to know of its ground. */
  private under(o: number, x: number, z: number, code: number, depth: number, size: number): void {
    const D = this.D, m = this.mid, s = GROUND.indexOf(this.ctx.world.surfaceAt(x, z)); D[o + 12] = m.kind + Math.min(m.rough, 0.99); D[o + 13] = m.trod; D[o + 14] = m.dx; D[o + 15] = m.dz; D[o + 16] = m.sky; D[o + 17] = m.keeps; D[o + 18] = depth; D[o + BORN] = this.fallen; D[o + 20] = code + 16 * Math.max(0, s); D[o + GONE] = 1e9; D[o + SIZE] = size; D[o + TOP + 3] = 0; D[o + LAIN] = G.uEmWeather.value.z;
  }

  // ---- shoes ---------------------------------------------------------------------------------------------------------------------------------
  /** A sole of half the length `half` comes down with its middle at x, z and its toes towards `yaw` (0 = +Z, left positive). Returns its place in the list, −1 where there is nothing to press. */
  private stamp(ring: Ring, x: number, y: number, z: number, yaw: number, half: number, shape: number, left: boolean, speed: number, hard: boolean): number {
    const w = this.ctx.world, sx = Math.sin(yaw), sz = Math.cos(yaw), floor = this.floor(x, z, y + 0.3); if (Math.abs(floor - y) > 0.16) return -1; if (this.snow(x, floor, z, sx * 0.1, sz * 0.1) < 0.04) return -1; const i = this.slot(ring), o = i * N, D = this.D, size = half / 0.15, smear = Math.min(1, Math.max(0, (speed - 2.3) / 3.5)), angle = Math.PI - yaw, thick = this.mid.thick;
    this.lay(o, x, floor, z, sx, sz, half + 0.022, half + 0.022, 0.08 * size); this.under(o, x, z, shape + (left ? 0 : 8), (0.012 + 0.02 * thick) * (hard ? 1.45 : 1 + 0.25 * smear), size); D[o + 8] = D[o + 9] = angle; D[o + 23] = 0.08 * size; D[o + 29] = 0; D[o + 30] = SPIKY[w.surfaceAt(x, z)] ?? 0; D[o + 31] = hard ? 0.35 : smear; this.cover(i, x, floor, z, sx, sz, half - 0.045, 0.047 * size, angle, size); this.file(i, (D[o] + D[o + 4]) / 2, (D[o + 2] + D[o + 6]) / 2); this.dirty.push(i); return i;
  }
  /** The visitor's own: which print is that of the left and of the right foot. */ private last = new Int32Array(2).fill(-1); private figure: AvatarLike | null = null; private shape = 0;
  private own = (q: Sole, on: boolean): void => {
    const k = q.left ? 0 : 1, i = this.last[k]; if (!on) { this.last[k] = -1; if (i >= 0) { this.D[i * N + BORN] = this.fallen; this.D[i * N + LAIN] = G.uEmWeather.value.z; this.dirty.push(i); } return; } /* nothing has fallen into it as long as he stood there */ this.last[k] = this.active ? this.stamp(this.rings[0], q.x, q.y, q.z, q.yaw, q.half, this.shape, q.left, q.speed, q.hard) : -1;
  };
  private get active(): boolean { return this.stage > 0 && !!this.mesh && G.uEmWeather.value.z > 0.03; }

  /** Passers-by: in which part of their stride they were in the last picture, where, and in which of their lives. */
  private phase = new Float32Array(0); private px = new Float32Array(0); private pz = new Float32Array(0); private stay = new Int32Array(0); private falls = new Map<Clip, Float32Array>(); private solve: Record<Gender, Skeleton> | null = null; private pose: Pose | null = null;
  /** Where the middle of each sole is and where it points when it comes down in this cycle: left x, z, yaw, right x, z, yaw, from under the body. */
  private land(c: Clip): Float32Array {
    let f = this.falls.get(c); if (f) return f; const anim = this.deps.crowd!.library.anim; this.solve ??= { m: new Skeleton(anim, 'm'), f: new Skeleton(anim, 'f') }; this.pose ??= new Pose(); const l = new Float32Array(8), [back, front] = SHOE[c.g], half = (back + front) / 2; touchdown(anim, this.solve[c.g], c, this.pose, l, new Float32Array(4)); f = new Float32Array(6);
    for (let i = 0; i < 2; i++) { const o = i * 4, yaw = Math.atan2(l[o + 2] - l[o], l[o + 3] - l[o + 1]), run = c.speed > 2.2, t = run ? front - half - (half - 0.025) * 0.62 : front - half + 0.05, k = run ? 2 : 0; f[i * 3] = l[o + k] + Math.sin(yaw) * t; f[i * 3 + 1] = l[o + k + 1] + Math.cos(yaw) * t; f[i * 3 + 2] = yaw; } this.falls.set(c, f); return f;
  }
  private people(): void {
    const s = this.deps.crowd?.sim; if (!s) return; const { x, z } = this.ctx.player.position, R = this.rings[2]; if (this.phase.length < s.agents.length) { const n = s.agents.length; this.phase = new Float32Array(n).fill(-1); this.px = new Float32Array(n); this.pz = new Float32Array(n); this.stay = new Int32Array(n).fill(-1); }
    for (const a of s.here) {
      const i = a.row, dx = a.x - x, dz = a.z - z; if (dx * dx + dz * dz > NEAR * NEAR) { this.phase[i] = -1; continue; } const was = this.stay[i] === a.stay ? this.phase[i] : -1, goes = a.alive && a.dressed && !a.gone && !a.chair && !a.carried && a.b.kind === 'move' && a.mix > 0.5 && !(a.climb && a.climb.w > 0.5), p = goes ? a.bt : -1, ox = this.px[i], oz = this.pz[i]; this.phase[i] = p; this.px[i] = a.x; this.pz[i] = a.z; this.stay[i] = a.stay; if (p < 0 || was < 0 || p === was || a.unseen > 1) continue;
      let gone = p - was; if (gone < 0) gone += 1; if (gone > 0.4 || (a.speed < 0.2 && a.shuffle <= 0)) continue; const right = was < 0.5 && was + gone >= 0.5; if (!right && was + gone < 1) continue; const f = this.land(a.b), o = right ? 3 : 0, back = (was + gone - (right ? 0.5 : 1)) / gone, k = a.scale, c = Math.cos(a.yaw) * k, n = Math.sin(a.yaw) * k, bx = a.x - (a.x - ox) * back, bz = a.z - (a.z - oz) * back, [hb, hf] = SHOE[a.gender];
      this.stamp(R, bx + f[o] * c + f[o + 1] * n, a.y, bz - f[o] * n + f[o + 1] * c, a.yaw + f[o + 2], ((hb + hf) / 2) * k, shoes(a.who, a.gender), !right, a.speed, false);
    }
    const busy = s.climbs?.busy; if (busy) for (const c of busy) c.feet.print ??= (q, on) => { if (on && this.active && this.near(c.a)) this.stamp(this.rings[2], q.x, q.y, q.z, q.yaw, q.half, shoes(c.a.who, c.a.gender), q.left, q.speed, false); };
  }
  private near(a: Agent): boolean { const p = this.ctx.player.position; return Math.hypot(a.x - p.x, a.z - p.z) < NEAR; }

  // ---- wheels --------------------------------------------------------------------------------------------------------------------------------
  /** Where the front wheel has been, a hand's breadth from place to place, until the rear one comes by; the end of the rear one's last piece; its piece in the making, and that of the front wheel beside it. */
  private wheels: Bow[] = []; private rear: Bow = { x: 0, z: 0, a: 0, g: 0, on: false }; private off = 0; private live = -1; private live2 = -1; private cycle: Cycle | null = null; private gone = 0;
  private ride(): void {
    const c = this.deps.bike?.cycle ?? null, W = this.wheels, r = this.rear; if (c !== this.cycle || (c && Math.hypot(c.rx - r.x, c.rz - r.z) > 3)) { this.cycle = c; W.length = 0; this.live = this.live2 = -1; if (c) { this.gone = c.gone; this.set(r, c.rx, c.rz, c.yaw, c.gone, false); } } if (!c) return;
    const sx = Math.sin(c.yaw), sz = -Math.cos(c.yaw), last = W[W.length - 1]; if (c.gone === this.gone && last) return; this.gone = c.gone; if (!last || Math.abs(c.gone - last.g) > 0.09) { const b = W.length > 24 ? W.shift()! : { x: 0, z: 0, a: 0, g: 0, on: false }; this.set(b, c.rx + sx * c.base, c.rz + sz * c.base, c.yaw + c.steer, c.gone, c.onF); W.push(b); }
    // the rear wheel draws its line; the front one's shows only where it went beside it
    const way = Math.hypot(c.rx - r.x, c.rz - r.z), bend = Math.abs(turned(c.yaw - r.a)), off = this.beside(c); if (!c.onR || !r.on) { if (c.onR !== r.on || way > 0.3) { this.set(r, c.rx, c.rz, c.yaw, c.gone, c.onR); this.off = off; this.live = this.live2 = -1; } return; } if (way < 0.015) return;
    this.live = this.strip(this.live, r.x, r.z, r.a, c.rx, c.rz, c.yaw, (c.yR + c.yF) / 2, -WIDE, WIDE, -WIDE, WIDE, c.gone); const a = this.off, b = off, wide = Math.max(Math.abs(a), Math.abs(b)); if (wide > 0.012 && wide < 0.6 && !(a * b < 0 && Math.min(Math.abs(a), Math.abs(b)) > 0.012)) { const k = Math.sign(a + b) || 1, i0 = Math.max(WIDE, a * k - WIDE), i1 = Math.max(WIDE, b * k - WIDE), o0 = Math.max(i0 + 0.002, a * k + WIDE), o1 = Math.max(i1 + 0.002, b * k + WIDE); this.live2 = this.strip(this.live2, r.x, r.z, r.a, c.rx, c.rz, c.yaw, (c.yR + c.yF) / 2, k > 0 ? i0 : -o0, k > 0 ? o0 : -i0, k > 0 ? i1 : -o1, k > 0 ? o1 : -i1, c.gone); }
    if (way > 0.95 || bend * way > 0.035 || Math.abs(off - this.off) > 0.03 || this.bumpy(r, c)) { this.set(r, c.rx, c.rz, c.yaw, c.gone, true); this.off = off; this.live = this.live2 = -1; }
  }
  private set(b: Bow, x: number, z: number, a: number, g: number, on: boolean): void { b.x = x; b.z = z; b.a = a; b.g = g; b.on = on; }
  /** The straight line from the last joint to the rear wheel no longer lies on the ground. */
  private bumpy(r: Bow, c: Cycle): boolean { const w = this.ctx.world, y = c.yR + 0.3, h = this.floor((r.x + c.rx) / 2, (r.z + c.rz) / 2, y); return Math.abs(h - (this.floor(r.x, r.z, y) + this.floor(c.rx, c.rz, y)) / 2) > 0.007; }
  /** Metres to the right of the rear wheel at which the front one has passed here; 0 where it did not touch the ground. */
  private beside(c: Cycle): number {
    const W = this.wheels, sx = Math.sin(c.yaw), sz = -Math.cos(c.yaw); for (let i = W.length - 1; i > 0; i--) { const p = W[i - 1], q = W[i], a = (p.x - c.rx) * sx + (p.z - c.rz) * sz, b = (q.x - c.rx) * sx + (q.z - c.rz) * sz; if (a > 0 || b < 0 || b - a < 1e-4) continue; if (!p.on || !q.on) return 0; const t = -a / (b - a), u = (p.x + (q.x - p.x) * t - c.rx) * -sz + (p.z + (q.z - p.z) * t - c.rz) * sx; return Math.abs(u) < 0.6 ? u : 0; } return 0;
  }
  /** One bit of a track between two places of the rear wheel; `l0` … `r1`: its edges there, metres to the right. Goes on with piece i, or takes a new one. */
  private strip(i: number, x0: number, z0: number, a0: number, x1: number, z1: number, a1: number, y: number, l0: number, r0: number, l1: number, r1: number, gone: number): number {
    if ((x1 - x0) * Math.sin(a1) - (z1 - z0) * Math.cos(a1) < 0) return this.strip(i, x1, z1, a1, x0, z0, a0, y, l1, r1, l0, r0, gone); /* he rolls backwards */ const m0 = (l0 + r0) / 2, m1 = (l1 + r1) / 2, ax = x0 + Math.cos(a0) * m0, az = z0 + Math.sin(a0) * m0, bx = x1 + Math.cos(a1) * m1, bz = z1 + Math.sin(a1) * m1, x = (ax + bx) / 2, z = (az + bz) / 2, way = Math.hypot(bx - ax, bz - az), sx = (bx - ax) / (way || 1), sz = (bz - az) / (way || 1), w = this.ctx.world, D = this.D, floor = this.floor(x, z, y + 0.4); if (way < 0.01) return i;
    if (this.snow(x, floor, z, (bx - ax) / 2, (bz - az) / 2) < 0.04) { if (i >= 0) this.drop(i); return -1; } const fresh = i < 0; if (fresh) i = this.slot(this.rings[1]); else if (this.cell[i] >= 0) this.unfile(i); const o = i * N, tilt = this.tilt(x, z, floor, -sz, sx), up = Math.abs(w.groundHeight(x, z) - floor) < 0.03 ? 1 : 0;
    this.under(o, x, z, TYRE, 0.007 + 0.013 * this.mid.thick, 1); D[o] = ax; D[o + 1] = this.floor(ax, az, y + 0.4) + (up && ways.lift(w, ax, az)); D[o + 2] = az; D[o + 3] = tilt; D[o + 4] = bx; D[o + 5] = this.floor(bx, bz, y + 0.4) + (up && ways.lift(w, bx, bz)); D[o + 6] = bz; D[o + 7] = tilt; D[o + 8] = a0; D[o + 9] = a1; const g = gone % 26; D[o + 10] = g - way; D[o + 11] = g; D[o + 23] = 0; D[o + 29] = (r0 - l0) / 2; D[o + 30] = (r1 - l1) / 2; D[o + 31] = 0;
    this.cover(i, x, floor, z, sx, sz, way / 2, (r0 - l0 + r1 - l1) / 4, Math.atan2(sx, -sz), -way / 2); this.file(i, x, z); this.dirty.push(i); return i;
  }
  private unfile(i: number): void { const D = this.D, s = D[i * N + SIZE]; this.drop(i); D[i * N + SIZE] = s; this.stats.there++; }
  /** How the ground rises towards px, pz. */
  private tilt(x: number, z: number, y: number, px: number, pz: number): number { const w = this.ctx.world; if (Math.abs(w.groundHeight(x, z) - y) > 0.03) return 0; const n = w.groundNormal(x, z, this.n); return n.y > 0.5 ? -(n.x * px + n.z * pz) / n.y : 0; }

  // ---- every picture ------------------------------------------------------------------------------------------------------------------------
  update(dt: number): void {
    if (!this.snowy) { this.melted(dt); return; } const t0 = performance.now(), { ctx, uniforms } = this, p = ctx.player.position, f = this.deps.player.figure; if (this.stage === 0) void this.prepare().catch((e) => console.warn('prints', e)); this.clock += dt; this.fallen += dt * ctx.env.snowfall;
    if (f !== this.figure) { this.figure?.onSole?.(null); this.figure = f; f?.onSole?.(this.own); const id = (f as { info?: { id?: string; gender?: Gender } } | null)?.info; this.shape = id?.id ? shoes([...id.id].reduce((s, c) => (s * 31 + c.charCodeAt(0)) >>> 0, 7), id.gender ?? 'm') : 0; } ways.update(ctx, p.x, p.z, dt);
    uniforms.uClouds.value = ways.noise;
    uniforms.uNow.value.set(this.clock, this.fallen, FULL, FAR);
    if (this.active) { this.ride(); this.people(); } if (G.uEmWeather.value.z < 0.004) this.melted(dt); else { this.bare = 0; this.send(); } this.stats.ms += (performance.now() - t0 - this.stats.ms) * 0.02;
  }
  /** No snow lies any more. Some seconds of that, and all prints are gone: for an instant the sky may be another one, when a picture is made for the menu. */
  private melted(dt: number): void { if (this.mesh) this.mesh.visible = false; if (this.used && (this.bare += dt) > 3) this.clear(); } private bare = 0;
  private send(): void {
    const { mesh, geometry, dirty, buffer } = this; if (!mesh || !geometry) return; geometry.instanceCount = this.used; mesh.visible = this.used > 0; if (this.whole) { dirty.length = 0; buffer.clearUpdateRanges(); buffer.needsUpdate = true; return; } /* until it has been sent */ if (!dirty.length) return;
    if (dirty.length > 60 || buffer.updateRanges.length > 200) { buffer.clearUpdateRanges(); buffer.addUpdateRange(0, this.used * N); } else for (const i of dirty) buffer.addUpdateRange(i * N, N); buffer.needsUpdate = true; dirty.length = 0;
  }
}

const small = (tier: string): boolean => tier === 'mini' || tier === 'low', hash = (i: number, j: number): number => (Math.imul(i, 73856093) ^ Math.imul(j, 19349663)) & 2047, turned = (a: number): number => a - Math.PI * 2 * Math.round(a / (Math.PI * 2));
/** What somebody has on their feet. */
const shoes = (who: number, g: Gender): number => (g === 'm' ? [0, 1, 3, 0, 1] : [0, 2, 3, 0, 1])[who % 5];
