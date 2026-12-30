import * as THREE from 'three';
import type { GameContext, QualitySettings } from '../../core/types.ts';
import { EM_LAMPS, EM_PARS, G } from '../../render/globals.ts';
import { LAWN_ALBEDO, LAWN_GLSL, lawnBlades, lawnLaid, lawnPress } from '../lawn.ts';
import { plainHeight } from '../cushion.ts';
import type { Corners } from '../query.ts';
import { CLOSE_FRAG, CLOSE_PASS, DEW_FRAG, KIND, ROWS } from './close.ts';
import { corners, Hold, startPass } from './pool.ts';
import { GUARD, litUniforms, LENS_PARS } from './shaders.ts';
import { groundOf, HARD, LAWN, lawnTile, Squares } from './squares.ts';
import { SWAY_GLSL } from './sway.ts';

/**
 * Mown grass round the player: single blades, clover, weeds and their flowers.  None of them is stored anywhere: cell and number of a blade
 * give its place, length and colour by hashing, so the same blade always stands on the same spot.  A cell of level l covers 4^l small cells and
 * draws only the first blades of each, which makes distant grass a subset of near grass; blades grow and shrink with their rank, so nothing pops.
 *
 * What grows where, how high the ground is there and its colour come from a small map of the surroundings (GroundWindow) that is drawn from the
 * ground mesh itself, seen from above.  With the distance a blade takes on the colour of the ground, so that no border is visible.
 */
const S0 = 0.5, RANKS = 2048, BATCH = 64, TUFTS = 64, LEVELS = 5, LAYER = 30;
/** Squares of 1 m that are not cells of the lawn have a level number of their own: tufts in the joints of paving, and the blades that hang over a rim (so many times 64). CRACKS: how far both are drawn, as a share of the radius of the grass (more where that is small). */
const CRACK = 8, FRINGE = 9, FRINGES = 8, CRACKS = 0.36, CRACKS_LOW = 0.7;
/** Blades per square metre next to the player at density 1, distance up to which that holds, mean height of the turf and half width of a blade. */
const FULL = 6500, NEAR = 2.4, HALF = 0.0019; export const HEIGHT = 0.054;
interface Reach { window: number; texels: number }
const REACH: Record<QualitySettings['tier'], Reach> = { mini: { window: 20, texels: 320 }, low: { window: 28, texels: 448 }, medium: { window: 72, texels: 1152 }, high: { window: 96, texels: 1536 }, ultra: { window: 144, texels: 2048 } }, /** for the light make of `ultra`, whose lawn ends sooner */ LIGHT: Reach = { window: 112, texels: 1536 };

const CAPTURE_VERT = /* glsl */ `
uniform vec4 uWin; in vec4 aMat; in vec4 aMix; out vec4 vMat, vMix; out vec3 vW; out vec2 vPat;
void main() { vMat = floor( aMat * 255.0 + 0.5 ); vMix = aMix; vPat = uv; vW = position; gl_Position = vec4( ( position.xz - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }`;
const FLAT_VERT = /* glsl */ `uniform vec4 uWin; out vec4 vMat, vMix; out vec3 vW; out vec2 vPat; void main() { vPat = vec2( 0.0 ); vMat = vec4( 0.0 ); vMix = vec4( 1.0, 0.0, 0.0, 0.0 ); vW = vec3( uWin.x, 0.0, uWin.y ) + vec3( position.x * 0.5 + 0.5, 0.0, position.y * 0.5 + 0.5 ) / uWin.z; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`;
/** Heights alone, drawn first: the map then sees where the ground jumps between two texels. The second number: 1 there is ground, 2 it is lawn. */
const HEIGHT_FRAG = 'uniform vec4 uWin; in vec4 vMat; in vec3 vW; out vec4 o; void main() { o = vec4( vW.y - uWin.w, int( vMat.x + 0.5 ) % 32 == 0 ? 2.0 : 1.0, 0.0, 1.0 ); }';
/**
 * a: height above the base, share of grass, metres to the edge (below 0 outside of the lawn), sky visibility
 * b: square root of the lawn colour / 2, share of dry blades      c: height of the turf / 2.5, clover, fallen leaves, weeds      d: slope of the soft bumps, coarse grass, sports turf
 * e: pine straw bed, shredded bark bed, woodland floor, paving
 * On paving d is something else: the nearest joint, or the foot of a kerb, where a weed may take root: direction of its normal / pi, metres to it * 4 + 0.5, how likely, how tall.
 */
const CAPTURE_FRAG = /* glsl */ `
#include <common>
uniform vec4 uWin; uniform sampler2D tNoise, tMacro; uniform highp sampler2D tHeight; in vec4 vMat, vMix; in vec3 vW; in vec2 vPat;
layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
${EM_PARS} ${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( tNoise, p / metres, 0.0 ); }
/** The map repeats, so its neighbour beyond the border lies on the other side. */
vec2 nextTo( ivec2 o ) { ivec2 n = textureSize( tHeight, 0 ), p = ivec2( gl_FragCoord.xy ) + o; p += n * ( ivec2( lessThan( p, ivec2( 0 ) ) ) - ivec2( greaterThanEqual( p, n ) ) ); return texelFetch( tHeight, p, 0 ).rg; }
/** Share of lawn in 5 x 5 texels that lie step_ texels apart, weighted with a bell curve. */
float share( int step_, float k ) { float a = 0.0, b = 0.0; for ( int i = 0; i < 25; i ++ ) { ivec2 o = ivec2( i % 5 - 2, i / 5 - 2 ); float w = exp( - k * float( o.x * o.x + o.y * o.y ) ); a += w; if ( nextTo( o * step_ ).g > 1.5 ) b += w; } return b / a; }
/** The nearest line at which something may grow; the joints are those of grConcrete and grBond in terrain/shader.ts. shade = how much falls from trees here. */
vec4 crackAt( int code, int flags, vec2 xz, float edge, float shade, vec4 clouds, vec2 hill, float rise ) {
	bool walk = ( flags & 1 ) != 0; vec2 p = ( flags & 12 ) != 0 ? vPat : xz, px = dFdx( p ), py = dFdy( p ), n = vec2( 0.0 ); float s = 9.0, like = 0.0, tall = 0.3, lush = clouds.y * 0.45 + clouds.z * 0.55 + shade * 0.10, trod = walk ? smoothstep( 0.35, 1.15, abs( vPat.y ) ) : 0.55;
	if ( code == 1 && ( flags & 4 ) == 0 ) { // concrete: across the walk, wide ones also along the middle, plazas a square net
		float c = floor( vMat.z + 0.5 ), mid = mod( c, 2.0 ), span = c < 8.0 ? 3.048 : ( c - mid ) * 0.04; vec2 q = ( floor( p / span + 0.5 ) - p / span ) * span; if ( walk ) q.y = mid > 0.5 ? - p.y : 9.0;
		bool y = abs( q.y ) < abs( q.x ); n = y ? vec2( px.y, py.y ) : vec2( px.x, py.x ); s = y ? q.y : q.x; like = 0.95 * smoothstep( 0.42, 0.62, lush ) * ( y && walk ? 0.4 : 0.15 + 0.85 * trod );
	} else if ( code == 2 || code == 3 || code == 15 ) { // bricks: in rows, or in a herringbone turned by 45 degrees
		const float B = 0.1016; bool turned = false; vec2 o; if ( code == 2 ) { float r = floor( p.y / B ), x = p.x / ( 2.0 * B ) + 0.5 * mod( r, 2.0 ); o = vec2( ( x - floor( x ) ) * 2.0 * B - B, p.y - r * B - B * 0.5 ); }
		else { const mat2 H = mat2( 0.70711, - 0.70711, 0.70711, 0.70711 ); p = H * p; px = H * px; py = H * py; vec2 c = floor( p / B ), f = p - c * B; float k = mod( c.x - c.y, 4.0 ), up = k < 2.5 ? 1.0 : 0.0; turned = k > 1.5; o = ( turned ? vec2( f.y + up * B, f.x ) : vec2( f.x + k * B, f.y ) ) - vec2( B, B * 0.5 ); }
		vec2 e = vec2( B, B * 0.5 ) - abs( o ); bool y = e.y < e.x; s = y ? sign( o.y ) * e.y : sign( o.x ) * e.x; if ( turned ) y = ! y; n = y ? vec2( px.y, py.y ) : vec2( px.x, py.x );
		like = 0.16 * smoothstep( 0.52, 0.76, lush ) * ( 0.05 + 0.95 * trod ) + 0.30 * smoothstep( 0.44, 0.66, lush ) * exp( - edge / 0.25 ); tall = 0.12;
	}
	if ( rise > 0.05 ) { n = hill; s = 0.028; like = 0.9 * smoothstep( 0.40, 0.62, lush ); tall = 0.85; } // foot of a kerb, a step or a low wall: sand and seeds gather there
	if ( abs( s ) > 0.075 || dot( n, n ) < 1e-12 ) return vec4( 0.0 ); if ( n.y < 0.0 ) { n = - n; s = - s; } return vec4( atan( n.y, n.x ) / PI, 0.5 + s * 4.0, like, tall );
}
float beside( int x, int y, float h ) { vec2 q = nextTo( ivec2( x, y ) ); return q.g > 0.5 ? q.r : h; }
void main() {
	float h0 = vW.y - uWin.w, hl = beside( - 1, 0, h0 ), hr = beside( 1, 0, h0 ), hd = beside( 0, - 1, h0 ), hu = beside( 0, 1, h0 ), bend = max( abs( hl + hr - 2.0 * h0 ), abs( hd + hu - 2.0 * h0 ) ), jump = max( max( abs( hl - h0 ), abs( hr - h0 ) ), max( abs( hd - h0 ), abs( hu - h0 ) ) ), level = 1.0 - max( smoothstep( 0.07, 0.15, bend ), smoothstep( 0.14, 0.22, jump ) ); vec2 hill = vec2( hr - hl, hu - hd ) * 0.5 * float( textureSize( tHeight, 0 ).x ) * uWin.z;
	vec2 xz = vW.xz; vec4 slow = grNoise( xz, 61.0 ), fine = grNoise( xz, 7.3 ), clouds = vec4( slow.rg, fine.rg ), more = lawnMore( xz ), k = lawnKinds( xz, clouds, more ); float edge = vMix.x * 2.55, cool = lawnCool( xz ), texel = 1.0 / ( uWin.z * float( textureSize( tHeight, 0 ).x ) ); int code = int( vMat.x + 0.5 ) % 32, flags = int( vMat.w + 0.5 ); bool lawn = code == 0; float sport = lawn ? vMat.z / 255.0 : 0.0;
	if ( edge > 0.1 ) { // the mesh knows no edge along kerbs and floors of buildings: there the share of lawn round about tells how far it is, first in wide steps, then exactly
		float s = share( 3, 0.30 ), n = lawn ? s - 0.5 : 0.5 - s; if ( n < 0.46 ) { edge = min( edge, max( n, 0.0 ) * 9.7 * texel ); if ( edge < 0.13 ) { s = share( 1, 0.30 ); n = lawn ? s - 0.5 : 0.5 - s; if ( n < 0.42 ) edge = max( n, 0.0 ) * 3.24 * texel; } }
	}
	bool paved = code > 0 && code != 6 && code < 11 || code > 13;
	float forest = lawn ? smoothstep( 0.42, 0.66, vMix.y + ( clouds.y - 0.5 ) * 0.35 ) : 0.0, bare = lawnBare( xz, vMix.z, edge, clouds ), grass = lawn && vMat.x < 31.5 ? ( 1.0 - forest ) * ( 1.0 - bare ) : 0.0; k *= 1.0 - sport;
	grass *= mix( 1.0, 0.55 + 0.45 * smoothstep( 0.30, 0.62, fine.g * 0.6 + more.g * 0.4 ), ( 1.0 - cool ) * max( smoothstep( 0.10, 0.40, vMix.y ), k.z ) ); // thin under trees and on dry spots
	// snow as the ground has it (grWinter in terrain/shader.ts): where it covers the tips of the turf, no blade stands
	float flakes = uEmWeather.z * 1.18 * smoothstep( 0.35, 0.90, inversesqrt( 1.0 + dot( hill, hill ) ) ); if ( flakes > 0.01 ) { flakes *= emOpen( emVisCoeffs( vW + vec3( 0.0, 0.6, 0.0 ) ) ); grass *= 1.0 - 0.996 * smoothstep( 0.02, 0.34, flakes * mix( 1.9, 0.60, vMix.z * 0.6 ) - 0.28 - ( fine.r * 0.36 + fine.g * 0.26 + textureLod( tNoise, xz / 1.9, 1.94 ).g * 0.18 + slow.g * 0.20 - 0.5 ) * 1.6 ); }
	grass *= level; k *= level;
	vec3 tone = lawnTone( xz, clouds ) * textureLod( tMacro, ( xz + vec2( 620.0, 960.0 ) ) / 1440.0, 0.0 ).rgb * 2.0; vec4 vis = emVisCoeffs( vW + vec3( 0.0, 0.3, 0.0 ) );
	float high = mix( 0.72, 1.30, smoothstep( 0.25, 0.75, more.g * 0.55 + fine.r * 0.45 ) ) * mix( 1.0, 1.06, cool ) * ( 1.0 + 0.22 * k.x - 0.20 * k.z ) * mix( 1.0, 0.48, sport );
	o0 = vec4( vW.y - uWin.w, grass, edge, clamp( vis.x + vis.z, 0.0, 1.0 ) ); if ( ! lawn ) o0.z = - max( edge, 0.02 ); o1 = vec4( sqrt( clamp( tone * 0.25, 0.0, 1.0 ) ), clamp( 0.05 + 0.16 * k.z + ( uEmSeason.w * 0.75 + uEmSeason.z * 0.30 ) * ( 0.5 + clouds.w ) * ( 1.0 - 0.6 * cool ), 0.0, 1.0 ) );
	o2 = vec4( high / 2.5, k.y, min( lawnDrop( xz, vMix.y, clouds, forest ).a * lawnGather( edge, ( flags & 2 ) != 0, code == 4 || code == 5 || code == 14, paved ), 0.9 ) * level, k.w ); o4 = vec4( vec3( code == 6 && vMat.z < 127.5, code == 6 && vMat.z > 127.5, forest ) * level, paved ); o3 = paved && vMat.x < 31.5 ? crackAt( code, flags, xz, edge, vMix.y, clouds, hill, max( max( hl, hr ), max( hd, hu ) ) - h0 ) : vec4( 0.5 + ( slow.ba - 0.5 ) * 0.42 + ( fine.ba - 0.5 ) * 0.58, k.x, sport );
}`;
/** Terraces, landings and steps that belong to building models lie over the ground: paving on which nothing grows, but leaves may lie. */
const FLOOR_VERT = 'uniform vec4 uWin; out vec4 vMat; out vec3 vW; void main() { vMat = vec4( 8.0, 0.0, 0.0, 0.0 ); vW = position; gl_Position = vec4( ( position.xz - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }';
const FLOOR_FRAG = /* glsl */ `
#include <common>
uniform vec4 uWin; uniform sampler2D tNoise; ${EM_PARS} ${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( tNoise, p / metres, 0.0 ); }
in vec3 vW; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
void main() { vec2 xz = vW.xz; vec4 vis = emVisCoeffs( vW + vec3( 0.0, 0.3, 0.0 ) ); o0 = vec4( vW.y - uWin.w, 0.0, - 2.0, clamp( vis.x + vis.z, 0.0, 1.0 ) ); o1 = vec4( 0.5, 0.5, 0.5, 0.1 ); o2 = vec4( 0.2, 0.0, min( lawnDrop( xz, 0.4, vec4( grNoise( xz, 61.0 ).rg, grNoise( xz, 7.3 ).rg ), 0.0 ).a * 0.25, 0.9 ), 0.0 ); o3 = vec4( 0.0 ); o4 = vec4( 0.0, 0.0, 0.0, 1.0 ); }`;
/** Trunks, posts and walls: the mower does not reach the last centimetres, and leaves come to rest there. Drawn over the map with MAX, so everything else must stay below what is there. */
const STAND_VERT = /* glsl */ `
uniform vec4 uWin; in vec2 aAt; in vec4 aSeg; in float aR; out vec2 vP; flat out vec4 vSeg; flat out float vR;
void main() { vec2 d = aSeg.zw - aSeg.xy; float l = length( d ), e = aR + 0.55; d = l > 1e-3 ? d / l : vec2( 1.0, 0.0 ); vP = mix( aSeg.xy, aSeg.zw, aAt.x * 0.5 + 0.5 ) + d * aAt.x * e + vec2( - d.y, d.x ) * aAt.y * e; vSeg = aSeg; vR = aR; gl_Position = vec4( ( vP - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }`;
const STAND_FRAG = /* glsl */ `
#include <common>
uniform sampler2D tNoise; ${EM_PARS} ${LAWN_GLSL}
vec4 grNoise( vec2 p, float metres ) { return textureLod( tNoise, p / metres, 0.0 ); }
in vec2 vP; flat in vec4 vSeg; flat in float vR; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
void main() { o4 = vec4( 0.0 ); vec2 d = vSeg.zw - vSeg.xy, q = vP - vSeg.xy; float t = clamp( dot( q, d ) / max( dot( d, d ), 1e-6 ), 0.0, 1.0 ), r = length( q - d * t ) - vR; o0 = vec4( - 1e4, 0.0, 0.0, 0.0 ); o1 = vec4( 0.0 ); vec4 clouds = vec4( grNoise( vP, 61.0 ).rg, grNoise( vP, 7.3 ).rg ); o2 = vec4( ( 1.0 - smoothstep( 0.05, 0.20, r ) ) * 0.74, 0.0, min( lawnDrop( vP, 0.4, clouds, 0.0 ).a * 3.2 * exp( - max( r, 0.0 ) / 0.15 ) * ( 1.0 - smoothstep( 0.40, 0.55, r ) ), 0.85 ), 0.0 ); o3 = vec4( 0.0 ); }`;

/** Blankets and the like (lawnPress, lawnLaid): under them no blade stands and no leaf lies. Everything is multiplied with what comes out here. */
const PRESS_VERT = /* glsl */ `
uniform vec4 uWin; in vec2 aAt; in vec4 aPlace; in float aLong; out vec2 vQ; flat out vec2 vHalf;
void main() { vHalf = vec2( aPlace.w, aLong ); vQ = aAt * ( vHalf + 0.08 ); float c = cos( aPlace.z ), s = sin( aPlace.z ); gl_Position = vec4( ( aPlace.xy + vec2( c * vQ.x + s * vQ.y, c * vQ.y - s * vQ.x ) - uWin.xy ) * uWin.z * 2.0 - 1.0, 0.0, 1.0 ); }`;
const PRESS_FRAG = /* glsl */ `
in vec2 vQ; flat in vec2 vHalf; layout( location = 0 ) out vec4 o0; layout( location = 1 ) out vec4 o1; layout( location = 2 ) out vec4 o2; layout( location = 3 ) out vec4 o3; layout( location = 4 ) out vec4 o4;
void main() { vec2 q = abs( vQ ) - vHalf; float k = smoothstep( - 0.03, 0.03, max( q.x, q.y ) ); o0 = vec4( 1.0, k, 1.0, 1.0 ); o1 = vec4( 1.0 ); o2 = vec4( k ); o3 = vec4( 1.0 ); o4 = vec4( 1.0 ); }`;

/** What stands on the ground, as the collision has it. */
interface Standing { post?: number[]; solid?: { near(box: THREE.Box3, take: (t: Corners) => boolean | void): void } | null; groundHeight(x: number, z: number): number }
/** A rectangle in texels, counted from the middle of the world: from the first two numbers up to the others, which no longer belong to it. */
type Rect = [number, number, number, number];
/** The map follows the player in steps of so many texels; so many at its border are not certain, because a texel looks at its neighbours. */
const STEP = 64, RIM = 8, BOX = new THREE.Box3();
/** What the height map holds where there is no ground at all, as below an outdoor stair: whatever stands on that is out of sight. (0 would mean the height of the last complete drawing, and things hang in the air.) */
const NOTHING = new Float32Array([-1000, 0, 0, 0]);

/**
 * Map of the ground round the player for the blades: one texel is about 6 cm. It lies on the world like the repeat of a wallpaper: a place keeps its texel for as long as it is near,
 * so that only the strip that comes into reach has to be drawn when the player walks on, over the one that has gone out of reach. Farther away than uHere says it tells nothing.
 */
export class GroundWindow {
  /** Texture coordinate of a place = ( at - uWin.xy ) * uWin.z, its height = uWin.w + a.x. */ readonly uWin = { value: new THREE.Vector4(0, 0, 1, 0) };
  /** Middle and half side of the square in which the map holds. */ readonly uHere = { value: new THREE.Vector3() };
  readonly maps = [0, 1, 2, 3, 4].map(() => ({ value: null as THREE.Texture | null })); size = 60; readonly stats = { full: 0, strips: 0 };
  private n = 1; private px = 0; private pz = 0; private fresh = true; private jobs: Rect[] = []; private seen = new Uint8Array(0); private last = new THREE.Vector3(); private still = 0; /** the window of the repeat that is being drawn */ private uCell = { value: new THREE.Vector4(0, 0, 1, 0) };
  private rt: THREE.WebGLRenderTarget | null = null; private cam = new THREE.OrthographicCamera(); private ground: THREE.BatchedMesh | null = null; private mat: THREE.ShaderMaterial; private stage = new THREE.Scene(); private flat: THREE.Mesh; private stands: THREE.Mesh; private segs = new THREE.InstancedBufferAttribute(new Float32Array(4 * 3000), 4); private radii = new THREE.InstancedBufferAttribute(new Float32Array(3000), 1);
  private clear = new THREE.Color(); private grey: THREE.DataTexture; private season = new THREE.Vector4(-1); private noise: THREE.Texture | null = null; private solid: unknown = null;
  private pre: THREE.WebGLRenderTarget | null = null; private heights: THREE.ShaderMaterial; private snow = 0;
  private flats: THREE.Mesh; private laid = new Float32Array(lawnPress.at.length + lawnLaid.at.length); private lies = new Float32Array(this.laid.length); private laidN = 0; private laidV = 0;
  private floors: THREE.Mesh; private slabs = new THREE.BufferAttribute(new Float32Array(9 * 4000), 3); private over: [THREE.ShaderMaterial, THREE.ShaderMaterial];
  constructor(private ctx: GameContext) {
    this.grey = new THREE.DataTexture(new Uint8Array([112, 128, 128, 128]), 1, 1); this.grey.needsUpdate = true; const uniforms = { ...G, ...lawnBlades, uWin: this.uCell, tNoise: { value: this.grey as THREE.Texture }, tMacro: { value: this.grey as THREE.Texture }, tHeight: { value: null as THREE.Texture | null } };
    const o = { glslVersion: THREE.GLSL3, uniforms, depthTest: false, depthWrite: false, blending: THREE.NoBlending, side: THREE.DoubleSide } as const; this.mat = new THREE.ShaderMaterial({ name: 'turf-map', vertexShader: CAPTURE_VERT, fragmentShader: CAPTURE_FRAG, ...o }); this.heights = new THREE.ShaderMaterial({ name: 'turf-map-height', vertexShader: CAPTURE_VERT, fragmentShader: HEIGHT_FRAG, ...o });
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.BufferAttribute(new Float32Array([-1, -1, 0, 3, -1, 0, -1, 3, 0]), 3)); this.flat = new THREE.Mesh(g, new THREE.ShaderMaterial({ name: 'turf-map-flat', vertexShader: FLAT_VERT, fragmentShader: CAPTURE_FRAG, ...o }));
    const s = new THREE.InstancedBufferGeometry(); s.setAttribute('aAt', new THREE.BufferAttribute(new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), 2)); s.setAttribute('aSeg', this.segs); s.setAttribute('aR', this.radii); s.setIndex([0, 1, 2, 2, 1, 3]);
    this.stands = new THREE.Mesh(s, new THREE.ShaderMaterial({ name: 'turf-map-stands', glslVersion: THREE.GLSL3, vertexShader: STAND_VERT, fragmentShader: STAND_FRAG, uniforms, depthTest: false, depthWrite: false, side: THREE.DoubleSide, transparent: true, blending: THREE.CustomBlending, blendEquation: THREE.MaxEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor }));
    const l = new THREE.InstancedBufferGeometry(), places = new THREE.InstancedInterleavedBuffer(this.laid, 5); l.setAttribute('aAt', s.getAttribute('aAt')); l.setIndex(s.getIndex()); l.setAttribute('aPlace', new THREE.InterleavedBufferAttribute(places, 4, 0)); l.setAttribute('aLong', new THREE.InterleavedBufferAttribute(places, 1, 4)); l.instanceCount = 0;
    this.flats = new THREE.Mesh(l, new THREE.ShaderMaterial({ name: 'turf-map-flats', glslVersion: THREE.GLSL3, vertexShader: PRESS_VERT, fragmentShader: PRESS_FRAG, uniforms, depthTest: false, depthWrite: false, side: THREE.DoubleSide, transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.ZeroFactor, blendDst: THREE.SrcColorFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.SrcAlphaFactor }));
    const f = new THREE.BufferGeometry(); f.setAttribute('position', this.slabs); this.over = [new THREE.ShaderMaterial({ name: 'turf-map-floor-height', vertexShader: FLOOR_VERT, fragmentShader: HEIGHT_FRAG, ...o }), new THREE.ShaderMaterial({ name: 'turf-map-floor', vertexShader: FLOOR_VERT, fragmentShader: FLOOR_FRAG, ...o })]; this.floors = new THREE.Mesh(f, this.over[1]);
    for (const a of [this.segs, this.radii, this.slabs]) a.setUsage(THREE.DynamicDrawUsage); for (const m of [this.flat, this.stands, this.floors, this.flats]) { m.frustumCulled = false; m.layers.set(LAYER); } this.cam.layers.set(LAYER); this.cam.up.set(0, 0, -1); this.cam.near = 1; this.cam.far = 800; this.stage.matrixWorldAutoUpdate = false;
  }
  resize(r: Reach): void {
    this.rt?.dispose(); this.pre?.dispose(); this.size = r.window; this.n = r.texels; const wrap = { wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, generateMipmaps: false, depthBuffer: false, colorSpace: THREE.NoColorSpace };
    this.pre = new THREE.WebGLRenderTarget(r.texels, r.texels, { type: THREE.HalfFloatType, format: THREE.RGFormat, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter, ...wrap }); this.mat.uniforms.tHeight.value = this.pre.texture;
    const t = (this.rt = new THREE.WebGLRenderTarget(r.texels, r.texels, { count: 5, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter, ...wrap })); t.textures[0].type = THREE.HalfFloatType; t.textures.forEach((x, i) => { this.maps[i].value = x; }); this.pre.scissorTest = t.scissorTest = true; this.fresh = true;
  }
  /** Give the memory on the graphics card back until `resize` is called again. */
  release(): void { this.rt?.dispose(); this.pre?.dispose(); this.rt = this.pre = null; this.mat.uniforms.tHeight.value = null; for (const m of this.maps) m.value = null; }
  /** Start the programs, see GameSystem.compile. The ground mesh gets its own one, because it is a batch. */
  compile(): void {
    if (!this.rt) return; const { ctx, stage } = this, m = (this.ground ??= (ctx.scene.getObjectByName('ground-near') as THREE.BatchedMesh | undefined) ?? null), was = m?.material, go = (o: THREE.Object3D, to = this.rt): void => { stage.children.length = 0; stage.children.push(o); startPass(ctx.renderer, to, stage, this.cam); stage.children.length = 0; };
    if (m) { m.material = this.heights; go(m, this.pre); m.material = this.mat; go(m); m.material = was!; } else go(this.flat); go(this.stands); go(this.flats); this.floors.material = this.over[0]; go(this.floors, this.pre); this.floors.material = this.over[1]; go(this.floors);
  }
  /** Draw once what the map often shows only later (trunks, floors of houses, blankets), into a texel between the end and the beginning of the repeat that nobody reads. See GameSystem.rehearse. */
  rehearse(): void {
    const { ctx, stage, n, rt, pre } = this; if (!rt || !pre) return; const r = ctx.renderer, target = r.getRenderTarget(), auto = r.autoClear, x = ((this.px % n) + n) % n, y = ((this.pz % n) + n) % n; r.autoClear = false; stage.overrideMaterial = null;
    const once = (m: THREE.Mesh, to: THREE.WebGLRenderTarget): void => {
      const g = m.geometry as THREE.InstancedBufferGeometry, many = g.instanceCount, { start, count } = g.drawRange; if (g.isInstancedBufferGeometry) g.instanceCount = 1; else g.setDrawRange(0, 3);
      to.scissor.set(x, y, 1, 1); r.setRenderTarget(to); stage.children.length = 0; stage.children.push(m); r.render(stage, this.cam); if (g.isInstancedBufferGeometry) g.instanceCount = many; else g.setDrawRange(start, count);
    };
    once(this.stands, rt); once(this.flats, rt); [pre, rt].forEach((to, i) => { this.floors.material = this.over[i]; once(this.floors, to); }); stage.children.length = 0; r.setRenderTarget(target); r.autoClear = auto;
  }
  /** Draw what the map lacks for a player at this place who asks up to radius metres away. All of it only after a jump, or when the heights have become too large for half precision. */
  update(x: number, z: number, radius: number): void {
    const { ctx, n, jobs } = this, u = this.size / n, w = ctx.world as unknown as Standing, m = (this.ground ??= (ctx.scene.getObjectByName('ground-near') as THREE.BatchedMesh | undefined) ?? null), s = G.uEmSeason.value, o = this.season, snow = G.uEmWeather.value.z, half = this.size / 2 - RIM * u, y = m ? w.groundHeight(x, z) : 0, rise = Math.abs(y - this.uWin.value.w);
    const noise = (m?.userData.textures as { noise?: THREE.Texture } | undefined)?.noise ?? null, solid = w.solid ?? null; if (noise !== this.noise || solid !== this.solid) { this.noise = noise; this.solid = solid; this.fresh = true; } if (m) this.watch(m); if (lawnPress.version + lawnLaid.version !== this.laidV) this.press();
    this.still = x === this.last.x && z === this.last.z ? this.still + 1 : 0; this.last.set(x, 0, z); let dx = x / u - this.px - n / 2, dz = z / u - this.pz - n / 2;
    if (this.fresh || Math.max(Math.abs(dx), Math.abs(dz)) * u + radius > half || rise > 6 || (rise > 3 && this.still > 20)) {
      this.fresh = false; o.copy(s); this.snow = snow; this.px = Math.round((x / u - n / 2) / STEP) * STEP; this.pz = Math.round((z / u - n / 2) / STEP) * STEP; this.uWin.value.set(0, 0, 1 / this.size, y); jobs.length = 0; this.draw([this.px, this.pz, this.px + n, this.pz + n]); this.stats.full++;
    } else {
      const a = RIM, b = n - RIM, far = STEP * 0.75;
      for (; Math.abs(dx) > far; dx -= Math.sign(dx) * STEP) { const on = dx > 0; this.px += on ? STEP : -STEP; jobs.unshift(on ? [this.px + b - STEP, this.pz + a, this.px + b, this.pz + b] : [this.px + a, this.pz + a, this.px + a + STEP, this.pz + b]); }
      for (; Math.abs(dz) > far; dz -= Math.sign(dz) * STEP) { const on = dz > 0; this.pz += on ? STEP : -STEP; jobs.unshift(on ? [this.px + a, this.pz + b - STEP, this.px + b, this.pz + b] : [this.px + a, this.pz + a, this.px + b, this.pz + a + STEP]); }
      // another season or more snow: the same places in other colours, strip by strip
      if (!jobs.length && (Math.abs(s.x - o.x) + Math.abs(s.z - o.z) + Math.abs(s.w - o.w) > 0.03 || Math.abs(snow - this.snow) > 0.04)) { o.copy(s); this.snow = snow; for (let i = a; i < b; i += STEP) jobs.push([this.px + i, this.pz + a, this.px + Math.min(i + STEP, b), this.pz + b]); }
      const q = jobs.shift(); if (q) { this.draw(q); this.stats.strips++; }
    }
    this.uHere.value.set((this.px + n / 2) * u, (this.pz + n / 2) * u, half);
  }
  /** Tiles of the ground that have appeared since the last frame are drawn again, piece by piece. */
  private watch(m: THREE.BatchedMesh): void {
    const c = m.instanceCount, { n, jobs, px, pz } = this, u = this.size / n; if (this.seen.length !== c) this.seen = new Uint8Array(c);
    for (let i = 0; i < c; i++) {
      const on = +m.getVisibleAt(i); if (on === this.seen[i]) continue; this.seen[i] = on; if (!on || this.fresh) continue; const b = m.getBoundingBoxAt(m.getGeometryIdAt(i), BOX); if (!b) continue;
      const x0 = Math.max(px + RIM, Math.floor(b.min.x / u) - RIM), z0 = Math.max(pz + RIM, Math.floor(b.min.z / u) - RIM), x1 = Math.min(px + n - RIM, Math.ceil(b.max.x / u) + RIM), z1 = Math.min(pz + n - RIM, Math.ceil(b.max.z / u) + RIM); if (x1 <= x0 || z1 <= z0) continue;
      const wide = Math.max(STEP, Math.floor((STEP * n) / (z1 - z0))); for (let a = x0; a < x1; a += wide) jobs.push([a, z0, Math.min(a + wide, x1), z1]);
    }
    if (jobs.length > 40) this.fresh = true;
  }
  /** Something has been laid on the grass or taken away: these places are drawn again, one a frame. */
  private press(): void {
    const { laid: L, lies: P, jobs } = this, a = lawnPress.count * 5, b = lawnLaid.count * 5, count = (a + b) / 5, u = this.size / this.n, old = L.slice(0, this.laidN * 5), same = (A: ArrayLike<number>, a: number, B: ArrayLike<number>, n: number): boolean => { for (let b = 0; b < n; b++) { let k = 0; while (k < 5 && A[a * 5 + k] === B[b * 5 + k]) k++; if (k === 5) return true; } return false; };
    const again = (A: ArrayLike<number>, i: number): void => { const x = A[i * 5], z = A[i * 5 + 1], r = Math.hypot(A[i * 5 + 3], A[i * 5 + 4]) + 0.1; jobs.push([Math.floor((x - r) / u), Math.floor((z - r) / u), Math.ceil((x + r) / u), Math.ceil((z + r) / u)]); };
    P.set(lawnPress.at.subarray(0, a)); P.set(lawnLaid.at.subarray(0, b), a);
    if (!this.fresh) { for (let i = 0; i < this.laidN; i++) if (!same(old, i, P, count)) again(old, i); for (let i = 0; i < count; i++) if (!same(P, i, old, this.laidN)) again(P, i); } L.set(P.subarray(0, count * 5)); this.laidN = count; this.laidV = lawnPress.version + lawnLaid.version; const g = this.flats.geometry as THREE.InstancedBufferGeometry; g.instanceCount = count; (g.getAttribute('aPlace') as THREE.InterleavedBufferAttribute).data.needsUpdate = true;
  }
  /** One rectangle of the map: first the heights, a little more of them, then everything else. Where the repeat begins again it falls into pieces. */
  private draw(q: Rect): void {
    const { ctx, n, px, pz } = this, u = this.size / n, x0 = Math.max(q[0], px + RIM), z0 = Math.max(q[1], pz + RIM), x1 = Math.min(q[2], px + n - RIM), z1 = Math.min(q[3], pz + n - RIM); if (x1 <= x0 || z1 <= z0 || !this.rt || !this.pre) return;
    const r = ctx.renderer, gl = r.getContext() as WebGL2RenderingContext, m = this.ground, c = this.cam, y = this.uWin.value.w, target = r.getRenderTarget(), auto = r.autoClear, alpha = r.getClearAlpha(), t = m?.userData.textures as { noise?: THREE.Texture; macro?: THREE.Texture } | undefined; r.getClearColor(this.clear); r.setClearColor(0, 0); this.mat.uniforms.tNoise.value = t?.noise ?? this.grey; this.mat.uniforms.tMacro.value = t?.macro ?? this.grey;
    const [posts, slabs] = this.collect(ctx.world as unknown as Standing, (x0 - RIM) * u, (z0 - RIM) * u, (x1 + RIM) * u, (z1 + RIM) * u); this.floors.geometry.setDrawRange(0, slabs * 3); (this.stands.geometry as THREE.InstancedBufferGeometry).instanceCount = posts; if (m) m.layers.enable(LAYER);
    // a private scene that borrows the ground mesh: no lights, no shadow maps, nothing else to walk through
    const show = (mesh: THREE.Mesh, over: THREE.Material | null): void => { this.stage.children.length = 0; this.stage.children.push(mesh); this.stage.overrideMaterial = over; r.render(this.stage, c); this.stage.children.length = 0; r.autoClear = false; };
    for (const [rt, e] of [[this.pre, RIM], [this.rt, 0]] as [THREE.WebGLRenderTarget, number][]) for (let j = Math.floor((z0 - e) / n); j * n < z1 + e; j++) for (let i = Math.floor((x0 - e) / n); i * n < x1 + e; i++) {
      const xa = Math.max(x0 - e, i * n), xb = Math.min(x1 + e, (i + 1) * n), za = Math.max(z0 - e, j * n), zb = Math.min(z1 + e, (j + 1) * n), wide = ((xb - xa) * u) / 2, deep = ((zb - za) * u) / 2; rt.scissor.set(xa - i * n, za - j * n, xb - xa, zb - za); r.setRenderTarget(rt); r.clear(true, false, false); r.autoClear = false; if (!e) gl.clearBufferfv(gl.COLOR, 0, NOTHING);
      this.uCell.value.set(i * this.size, j * this.size, 1 / this.size, y); c.left = -wide; c.right = wide; c.top = deep; c.bottom = -deep; c.position.set(xa * u + wide, y + 400, za * u + deep); c.lookAt(c.position.x, y, c.position.z); c.updateProjectionMatrix(); c.updateMatrixWorld();
      if (m) show(m, e ? this.heights : this.mat); else if (!e) show(this.flat, null); if (slabs) { this.floors.material = this.over[e ? 0 : 1]; show(this.floors, null); } if (posts && !e) show(this.stands, null); if (this.laidN && !e) show(this.flats, null);
    }
    if (m) m.layers.disable(LAYER); r.setRenderTarget(target); r.setClearColor(this.clear, alpha); r.autoClear = auto;
  }
  /** Posts and the feet of walls that touch this box, and the floors that cover the ground there: how many of each. */
  private collect(w: Standing, x0: number, z0: number, x1: number, z1: number): [number, number] {
    const S = this.segs.array as Float32Array, R = this.radii.array as Float32Array, F = this.slabs.array as Float32Array, max = R.length, flat: [number, number[]][] = [], E = 0.6; let n = 0;
    const floor = (p: number[]): void => { // cut into pieces of 3 m, because the ground below may slope away from a deck
      if (Math.min(p[0], p[3], p[6]) > x1 || Math.max(p[0], p[3], p[6]) < x0 || Math.min(p[2], p[5], p[8]) > z1 || Math.max(p[2], p[5], p[8]) < z0) return; let k = 0, far = 9; for (let i = 0; i < 3; i++) { const a = i * 3, b = ((i + 1) % 3) * 3, d = (p[a] - p[b]) ** 2 + (p[a + 2] - p[b + 2]) ** 2; if (d > far) { far = d; k = i + 1; } }
      if (k) { const a = (k - 1) * 3, b = (k % 3) * 3, m = [0, 1, 2].map((i) => (p[a + i] + p[b + i]) / 2), u = p.slice(), v = p.slice(); for (let i = 0; i < 3; i++) { u[b + i] = m[i]; v[a + i] = m[i]; } floor(u); floor(v); return; }
      const g = plainHeight(w, (p[0] + p[3] + p[6]) / 3, (p[2] + p[5] + p[8]) / 3), y = (p[1] + p[4] + p[7]) / 3 - g; if (y > -0.06 && y < 0.8) flat.push([y + g, p]);
    }; const put = (ax: number, az: number, bx: number, bz: number, r: number): void => { if (n < max) { S.set([ax, az, bx, bz], n * 4); R[n++] = r; } }, p = w.post ?? [];
    for (let i = 0; i < p.length; i += 5) { const x = p[i], z = p[i + 1], r = p[i + 2] * (p[i + 2] > 0.12 ? 1.22 : 1), e = E + r; if (x > x0 - e && x < x1 + e && z > z0 - e && z < z1 + e && p[i + 3] < plainHeight(w, x, z) + 0.3) put(x, z, x, z, r); } // the feet of trunks are wider than what stops a walker
    const box = new THREE.Box3(new THREE.Vector3(x0 - E, -1e3, z0 - E), new THREE.Vector3(x1 + E, 1e3, z1 + E)); w.solid?.near(box, (t) => { // where the triangle cuts the height of 12 cm above the ground
        const v = [t.a, t.b, t.c], y = plainHeight(w, (t.a.x + t.b.x + t.c.x) / 3, (t.a.z + t.b.z + t.c.z) / 3) + 0.12, q: number[] = [], area = Math.abs((t.b.x - t.a.x) * (t.c.z - t.a.z) - (t.b.z - t.a.z) * (t.c.x - t.a.x)); if (area > 0.004 && Math.max(t.a.y, t.b.y, t.c.y) - Math.min(t.a.y, t.b.y, t.c.y) < 0.2 * Math.sqrt(area)) floor([t.a.x, t.a.y, t.a.z, t.b.x, t.b.y, t.b.z, t.c.x, t.c.y, t.c.z]); for (let i = 0; i < 3; i++) { const a = v[i], b = v[(i + 1) % 3]; if (a.y > y !== b.y > y) { const f = (y - a.y) / (b.y - a.y); q.push(a.x + (b.x - a.x) * f, a.z + (b.z - a.z) * f); } } if (q.length === 4) put(q[0], q[1], q[2], q[3], 0.01); return n >= max;
    }); flat.sort((a, b) => a[0] - b[0]); const k = Math.min(flat.length, F.length / 9); for (let i = 0; i < k; i++) F.set(flat[flat.length - k + i][1], i * 9);
    for (const [a, l] of [[this.segs, n * 4], [this.radii, n], [this.slabs, k * 9]] as [THREE.BufferAttribute, number][]) if (l) { a.clearUpdateRanges(); a.addUpdateRange(0, l); a.needsUpdate = true; } return [n, k];
  }
  /** Something has changed: draw all of the map again with the next frame. */
  refresh(): void { this.fresh = true; }
  dispose(): void { this.rt?.dispose(); this.pre?.dispose(); }
}

/** Sunlight at a small thing on the ground (turfSun), for vertex shaders with lights: true. Beyond the shadow maps the map of the campus answers. */
export const GROUND_SUN = /* glsl */ `
#ifdef USE_SHADOWMAP
	#if NUM_DIR_LIGHT_SHADOWS > 0
		uniform highp sampler2DShadow directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS ];
	#endif
#endif
/** Sunlight at a blade from the shadow cascades. ANGLE knows this look-up in a vertex shader only as texture(), not as textureLod(). */
float turfSun( vec3 wp ) {
	float sun = - 1.0; // one way out at the end: a compiler for Direct3D warns of anything else
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		vec3 c = ( uEmCascade[ 0 ] * vec4( wp, 1.0 ) ).xyz; vec2 e = abs( c.xy - 0.5 );
		if ( max( e.x, e.y ) < 0.47 ) sun = texture( directionalShadowMap[ 0 ], vec3( c.xy, min( c.z, 1.0 ) - 0.0004 ) );
		#if NUM_DIR_LIGHT_SHADOWS > 1
			else {
				c = ( uEmCascade[ 1 ] * vec4( wp, 1.0 ) ).xyz; e = abs( c.xy - 0.5 );
				if ( max( e.x, e.y ) < 0.47 ) sun = texture( directionalShadowMap[ 1 ], vec3( c.xy, min( c.z, 1.0 ) - 0.0004 ) );
			}
		#endif
	#endif
	if ( sun < 0.0 ) sun = emSunFar( wp, vec3( 0.0, 1.0, 0.0 ) );
	return sun;
}
#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
	#define EM_LAMP_READ( at, z ) texture( directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS - 1 ], vec3( at, z ) )
#endif
${EM_LAMPS}
/** Light of the lamps on something that stands or lies on the ground at the height foot. */
vec3 turfLamps( vec3 wp, float foot, vec3 n ) { vec3 l = vec3( 0.0 ); if ( uEmNight > 0.0 ) l = emLamps( wp, foot, n, n ); return l; }
`;
export const HASH = /* glsl */ `${GUARD}
uvec3 pcg( uvec3 v ) { v = v * 1664525u + 1013904223u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; v ^= v >> 16u; v.x += v.y * v.z; v.y += v.z * v.x; v.z += v.x * v.y; return v; }
#define LOW( h ) ( vec3( h & 65535u ) / 65535.0 )
#define HIGH( h ) ( vec3( h >> 16u ) / 65535.0 )
`;

const BLADE_VERT = /* glsl */ `
#define EM_CORE
#include <common>
uniform highp sampler2D tMapA; uniform sampler2D tMapB, tMapC, tMapD, tMapE; uniform vec4 uWin, uEye, uTurf; uniform vec3 uFoot, uGain; in ivec4 aCell; in vec4 aCorner, aForm; out vec4 vCol;
#ifdef CLOSE
uniform vec4 uClose; ${CLOSE_PASS('out')}
#endif
// number in the batch, height along the blade, side, width | leaf and flower: across and along, number of the corner, 1 for a single triangle
${LENS_PARS} ${LAWN_GLSL} ${SWAY_GLSL}
vec4 grNoise( vec2 p, float metres ) { return vec4( 0.5 ); }
${GROUND_SUN} ${HASH}
#define GONE { gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); return; }
/** From the rim of the lawn towards its middle. */
vec2 inward( vec2 m ) { vec2 e = vec2( 0.055 * uWin.z, 0.0 ), g = vec2( textureLod( tMapA, m + e.xy, 0.0 ).z - textureLod( tMapA, m - e.xy, 0.0 ).z, textureLod( tMapA, m + e.yx, 0.0 ).z - textureLod( tMapA, m - e.yx, 0.0 ).z ); return g / max( length( g ), 1e-4 ); }
void main() {
	// ---- which blade: number i of a small cell, number nth of a tuft
	bool crack = aCell.z == ${CRACK}, fringe = aCell.z == ${FRINGE}, plain = aCell.z < ${CRACK}; int j = aCell.w * ${BATCH} + int( aCorner.x ), l = plain ? aCell.z : 0, c = j & ( ( 1 << ( 2 * l ) ) - 1 ), i = j >> ( 2 * l ), tuft = plain ? i % ${TUFTS} : crack ? i >> 3 : i >> 2, nth = plain ? i / ${TUFTS} : crack ? i & 7 : i & 3; ivec2 cell = aCell.xy * ( 1 << l ) + ivec2( c & ( ( 1 << l ) - 1 ), c >> l ); uint salt = plain ? 0u : uint( aCell.z ) * 10000u;
	uvec3 h1 = pcg( uvec3( cell.x + 65536, cell.y + 65536, uint( i ) + salt ) ), h2 = pcg( h1 + 77u ), h3 = pcg( uvec3( cell.x + 65536, cell.y + 65536, uint( 5000 + tuft ) + salt ) ); vec3 r = LOW( h1 ), q = HIGH( h1 ), k = LOW( h2 ), u = LOW( h3 ), w = HIGH( h3 );
	float phi = r.x * 6.2831853, small = 0.0; vec2 way = vec2( cos( phi ), sin( phi ) ), home = ( vec2( cell ) + u.xy ) * ( plain ? ${S0} : 1.0 ), at, m = ( home - uWin.xy ) * uWin.z, mi, rim = vec2( 0.0 ); vec4 mc, ma; bool rosette = false, loose = false; vCol = vec4( 0.0 );
#ifdef CLOSE
	vUv = vHow = vAlb = vec4( 0.0 ); vN = vS = vP = vSun = vSky = vec3( 0.0 ); vAir = 1.0; int row = int( aForm.z + 0.5 ) >> 1;
#endif
	if ( crack ) { // a tuft in a joint of the paving, at the foot of a kerb, a wall or a post: the map knows the nearest line, the tuft stands exactly on it
		float n = float( textureSize( tMapD, 0 ).x ); vec2 f = fract( m ) * n; ivec2 t = min( ivec2( f ), int( n ) - 1 ); vec4 line = texelFetch( tMapD, t, 0 ); vec2 g = vec2( cos( line.x * PI ), sin( line.x * PI ) ); mc = texelFetch( tMapC, t, 0 ); ma = texelFetch( tMapA, t, 0 ); bool foot = mc.x > 0.72;
		if ( ma.w < 0.002 || ma.z > 0.0 || nth > 2 + int( w.y * 6.0 ) || fract( ( u.x + u.y * 3.0 ) * 417.0 ) > ( foot ? 0.24 : line.z ) ) GONE
		if ( foot ) { vec2 e = vec2( 0.17 * uWin.z, 0.0 ); vec4 h = vec4( textureLod( tMapA, m + e.xy, 0.0 ).x, textureLod( tMapA, m - e.xy, 0.0 ).x, textureLod( tMapA, m + e.yx, 0.0 ).x, textureLod( tMapA, m - e.yx, 0.0 ).x ); h = mix( h, ma.xxxx, lessThan( h, vec4( - 100.0 ) ) ); if ( ma.x - min( min( h.x, h.y ), min( h.z, h.w ) ) > 0.05 ) GONE } // on top of the wall
		ma.w = max( ma.w, 0.35 );
		if ( ! foot ) home += g * ( ( line.y - 0.5 ) * 0.25 - dot( f - vec2( t ) - 0.5, g ) / ( n * uWin.z ) ); small = foot ? 0.052 : mix( 0.014, 0.056, line.w ); rosette = w.z < 0.24 && nth < 7; at = home + way * ( rosette ? 0.006 : 0.003 + 0.20 * small * sqrt( r.y ) ); mi = m = ( at - uWin.xy ) * uWin.z;
	} else {
		if ( plain ) { mc = textureLod( tMapC, m, 0.0 ); rosette = w.z < mc.w * 0.34 && nth < 7; loose = ! rosette && q.y < 0.36; at = loose ? ( vec2( cell ) + r.yz ) * ${S0} : home + way * ( rosette ? 0.008 : ( 0.014 + 0.032 * u.z ) * sqrt( r.y ) ); m = ( at - uWin.xy ) * uWin.z; }
		mi = m; ma = textureLod( tMapA, m, 0.0 ); if ( fringe && ( ma.w < 0.002 || ma.z <= 0.0 || ma.z > 0.45 ) ) GONE
		if ( ma.z < 0.16 || fringe ) { // at the rim of the lawn the map is blurred: what grows here is asked a hand's breadth further in
			rim = inward( m );
			if ( fringe ) { // blades that stand close together on the rim and lean over it; not in front of a wall or a step
				at = home - rim * ( ma.z - 0.02 ) + vec2( - rim.y, rim.x ) * ( r.y - 0.5 ) * 0.07; m = ( at - uWin.xy ) * uWin.z; rim = inward( m ); at -= rim * ( textureLod( tMapA, m, 0.0 ).z - 0.002 - 0.030 * r.z * r.z ); m = ( at - uWin.xy ) * uWin.z; ma = textureLod( tMapA, m, 0.0 );
				vec2 o = m - rim * 0.09 * uWin.z; mc = textureLod( tMapE, o, 0.0 ); if ( mc.x + mc.y + mc.w < 0.5 || textureLod( tMapC, m, 0.0 ).x > 0.66 || ma.y < 0.25 || ma.z > 0.07 || abs( textureLod( tMapA, o, 0.0 ).x - ma.x ) > 0.05 ) GONE
			}
			mi = m + rim * 0.11 * uWin.z; vec2 further = textureLod( tMapA, mi, 0.0 ).xy; if ( abs( further.x - ma.x ) > 0.22 ) GONE /* on the way up a wall */ ma.y = further.y;
		}
	}
	vec3 p = vec3( at.x, uWin.w + ma.x, at.y );
	// ---- how much of it: fewer with the distance, at bare spots and along the edge of a walk
	float d = distance( p, uEye.xyz ), rank = ( float( i ) + q.z ) / ${RANKS}.0, lim = uTurf.y * lawnShare( d ) * ma.y * ( 1.0 - 0.75 * mc.z * mc.z );
	if ( fringe ) { rank = ( float( i ) + q.z ) / ${FRINGES * 64}.0; lim = 1.3 * min( 1.0, 1.35 * uTurf.z / d ) * smoothstep( 0.05, 0.6, ma.y ); } float reach = uTurf.x * ( plain ? 1.0 : uGain.z ), s = ( crack ? 1.0 - smoothstep( 0.08, 0.35, uEmWeather.z ) : clamp( ( lim - rank ) / ( 0.30 * lim + 1e-6 ), 0.0, 1.0 ) ) * ( plain ? 1.0 - smoothstep( reach * ( 0.72 + 0.14 * r.z ), reach * ( 0.86 + 0.14 * r.z ), d ) : 1.0 - smoothstep( reach * ( 0.50 + 0.30 * r.z ), reach * ( 0.70 + 0.30 * r.z ), d ) ); if ( plain ) s *= smoothstep( 0.004, 0.030, ma.z + ( q.x - 0.5 ) * 0.03 );
	if ( s <= 0.03 ) GONE
	float foot = 0.0; if ( ! crack ) { mc = textureLod( tMapC, mi, 0.0 ); if ( mi != m ) { foot = textureLod( tMapC, m, 0.0 ).x; mc.x = max( mc.x, foot ); } } else mc = vec4( small * ( 0.55 + 0.9 * w.y ) / ( uTurf.w * 2.5 ), 0.0, 0.0, 0.0 );
	vec4 mb = textureLod( tMapB, mi, 0.0 ), md = crack ? vec4( 0.5, 0.5, 0.0, 0.0 ) : textureLod( tMapD, mi, 0.0 ); vec2 bump = ( md.xy - 0.5 ) * 0.38; if ( fringe ) mc.y = 0.0;
	float bloom = clamp( uEmSeason.x * 1.3 + uEmSeason.y * 0.7, 0.0, 1.0 ), snow = uEmWeather.z, border = 1.0 - smoothstep( 0.03, 0.16, ma.z ), stand = uTurf.w * mc.x * 2.5, edge = max( 0.0, mc.x * 2.5 - 1.5 );
	bool clover = ! rosette && k.x < mc.y * 0.64, head = clover && i % 23 == 5 && k.y < bloom * 0.075 * smoothstep( 0.25, 0.85, mc.y ), gold = rosette && nth == 6 && u.z < 0.42 * bloom, coarse = ! clover && ! rosette && w.x < 0.05 + 0.22 * md.z;
	float H = stand * ( 0.60 + 0.62 * r.z ) * ( 0.78 + 0.46 * u.z ) * ( 1.0 + border * ( 0.15 + 0.8 * q.x * q.x ) ) * ( coarse ? 1.35 : 1.0 ) * ( rosette ? 1.35 : 1.0 ); if ( fringe ) H *= mix( 0.85, 1.75, w.x * w.x ) * 1.25; H = min( H, stand * 2.8 ) * ( 0.35 + 0.65 * s ) * ( 1.0 - 0.30 * snow );
	#ifdef CLOSE
		if ( ! rosette && ! clover ) H *= 1.0 + 0.55 * ( 1.0 - smoothstep( uClose.x * 0.5, uClose.x, d ) ) * step( 0.90, fract( q.z * 311.0 + r.x * 70.0 ) );
	#endif
	// ---- posture: tufts open outward, neighbours lean the same way, the mower leaves every second band lying the other way
	float sport = md.w, band = sin( dot( p.xz, vec2( - 0.581, - 0.814 ) ) * 2.1 ); band /= sqrt( 0.10 + band * band ); vec2 lie = ( loose ? way : way * 0.75 + ( w.xy - 0.5 ) * 1.3 ) + ( md.xy - 0.5 ) * 3.2 + vec2( 0.814, - 0.581 ) * band * 0.22; lie /= max( length( lie ), 1e-3 );
	float lean = ( 0.24 + 1.15 * q.x * q.x + 0.20 * border ) * mix( 1.0, 0.6, sport ); if ( rosette ) { lean = 1.9; lie = vec2( cos( float( nth ) * 1.05 + phi * 0.12 ), sin( float( nth ) * 1.05 + phi * 0.12 ) ); }
	vec2 push = lie * lean, off = p.xz - uFoot.xz; if ( fringe ) push = ( vec2( - rim.y, rim.x ) * ( q.y - 0.5 + ( w.z - 0.5 ) * 0.7 ) * 1.3 - rim ) * mix( 0.45, 1.9, sqrt( q.x ) ); else if ( ! crack && ! rosette ) push -= rim * ( 1.0 - smoothstep( 0.0, 0.10, ma.z ) ) * ( 1.0 - smoothstep( 0.60, 0.72, foot ) ) * ( 0.2 + 1.1 * q.x ); // over the rim, but not into a wall
	 float close = length( off ); push += off / max( close, 0.02 ) * 1.6 * ( 1.0 - smoothstep( 0.10, 0.34, close ) ) * step( abs( p.y - uFoot.y ), 0.4 );
	vec3 V = ( uEye.xyz - p ) / d, side = normalize( vec3( V.z, 0.0, - V.x ) + 1e-4 );
	// ---- the point of the blade that this vertex is
	float v = aCorner.y, e = aCorner.z, wide = aCorner.w, disc = aForm.x, along = aForm.y;
#ifdef CLOSE
	float near1 = 1.0 - smoothstep( uClose.x * 0.72, uClose.x, d ), seed = fract( q.z * 31.0 + r.x * 7.0 + r.z * 3.0 );
	#ifdef DEW
		vec3 h4 = LOW( pcg( h2 + uvec3( 19u + uint( aForm.z + 0.5 ) ) ) ); bool tipDrop = aForm.z < 0.5; float drop = tipDrop ? mix( 0.00055, 0.00135, h4.x * h4.x ) : mix( 0.00022, 0.00070, h4.x * h4.x * h4.x ); if ( ! rosette && tipDrop ) v = 0.985; else if ( ! tipDrop ) { v = 0.25 + 0.72 * h4.y; e = h4.z < 0.5 ? - 0.96 : 0.96; } if ( h4.z * 0.999 > uClose.y * ( tipDrop ? 0.80 : 0.55 ) || s < 0.4 ) GONE
	#else
		float w4 = v < 0.3333 ? mix( 0.80, 1.0, v * 3.0 ) : v < 0.6667 ? mix( 1.0, 0.88, v * 3.0 - 1.0 ) : mix( 0.88, 0.30, v * 3.0 - 2.0 ), w8 = mix( 0.72, 1.0, smoothstep( 0.0, 0.42, v ) ) * ( fract( seed * 23.0 ) < 0.66 ? 1.0 - 0.14 * v : pow( max( 1.0 - max( v - 0.40, 0.0 ) / 0.60, 0.0 ), 0.72 ) ); wide = mix( w4, w8, near1 );
	#endif
#endif
	float bend = min( length( push ), 1.9 ), flop = 1.0 / ( 1.0 + 0.28 * bend * bend ), thin = uEye.w * d; // a pixel here
	float hw = ${HALF} * mix( 0.72, 1.35, r.y ) * ( coarse ? 1.7 : 1.0 ) * mix( 1.0, 0.7, sport ); if ( rosette ) { hw = 0.0085; wide = v < 0.1 ? 0.3 : v < 0.9 ? 1.0 : 0.25;
#ifdef CLOSE
	wide = mix( wide, 0.22 + 0.78 * smoothstep( 0.05, 0.62, v ), near1 );
#endif
	}
	#ifdef CLOSE
		if ( ! rosette ) hw *= mix( 1.0, 0.60 + 0.46 * fract( seed * 83.0 ), near1 );
	#endif
		hw = max( hw, thin * mix( 0.46, 0.60, aForm.w ) * ( plain ? lawnWide( d ) : 1.0 ) ) * mix( 0.55, 1.0, s );
	vec3 T = normalize( vec3( push.x * 2.0 * v, 1.0 - 0.45 * bend * v, push.y * 2.0 * v ) + vec3( 0.0, 0.02, 0.0 ) ), across = normalize( vec3( - lie.y + ( w.z - 0.5 ) * 0.9, 0.0, lie.x + ( u.z - 0.5 ) * 0.9 ) ); if ( dot( across, side ) < 0.0 ) side = - side;
	vec3 S = normalize( mix( across, side, rosette ? 0.0 : 0.22 + 0.68 * smoothstep( 1.5, 6.0, d ) ) );
#ifdef CLOSE
	{ float tw = ( fract( seed * 57.0 ) - 0.5 ) * 2.1 * v * near1 * ( rosette ? 0.4 : 1.0 ), ct = cos( tw ); S = normalize( S * ct + cross( T, S ) * sin( tw ) ); }
#endif
	vec3 P = p + ( vec3( push.x, 0.0, push.y ) * v * v * 0.72 + vec3( 0.0, v * ( 1.0 - 0.22 * bend * v ), 0.0 ) ) * H * flop + S * ( e * hw * wide ), n = normalize( cross( S, T ) ); float y = P.y - p.y;
	#ifdef CLOSE
	float kind = rosette && ! gold ? ${KIND.weed}.0 : ${KIND.blade}.0, part = 1.0; vec2 pic = vec2( e, v );
	if ( head || gold || clover ) {
		float size = head ? 0.0090 * mix( 0.80, 1.10, fract( seed * 19.0 ) ) : gold ? 0.0172 : 0.0118 * ( 0.72 + 0.62 * r.y ); size = max( size, thin * 0.62 ) * s; vec3 up = vec3( 0.0, 1.0, 0.0 ), C = p + vec3( push.x * 0.4, 0.0, push.y * 0.4 ) * H + up * ( head ? stand * 1.05 + 0.02 * r.z : gold ? stand * 0.8 + 0.05 * r.z : stand * ( 0.45 + 0.5 * r.z ) );
		vec3 lay = head ? V : normalize( up + vec3( k.y - 0.5, 0.0, k.z - 0.5 ) * ( clover ? 0.9 : 0.5 ) + ( gold ? V * 0.55 : vec3( 0.0 ) ) ), a1 = normalize( cross( lay, head ? vec3( 0.0, 1.0, 0.0 ) : vec3( way.x, 0.0, way.y ) ) + 1e-5 ), b1 = cross( lay, a1 );
		#ifdef DEW
			vec2 g = ( h4.xy - 0.5 ) * 1.1; P = C + ( a1 * g.x + b1 * g.y ) * size * 1.2 + lay * ( head ? size * 0.9 : drop * 0.5 ); if ( head && ! tipDrop ) GONE
		#else
			if ( row < 3 ) { float g = float( row ) * 0.5; vec3 K = C - ( head ? up * size * 0.55 : gold ? lay * 0.002 : vec3( 0.0 ) ); side = normalize( vec3( V.z, 0.0, - V.x ) + 1e-4 ); P = mix( p, K, g ) - vec3( push.x, 0.0, push.y ) * H * 0.16 * g * ( 1.0 - g ) * 4.0 + side * e * max( head || gold ? 0.00085 : 0.00050, thin * 0.35 ); n = normalize( V - up * dot( V, up ) ); S = side; pic = vec2( e, g ); part = 0.0; kind = ${KIND.stalk}.0; y = P.y - p.y; }
			else { pic = vec2( e, float( row - 3 ) * 0.5 - 1.0 ); kind = head ? ${KIND.head}.0 : gold ? ${KIND.gold}.0 : ${KIND.clover}.0; float r2 = dot( pic, pic ); P = C + ( a1 * pic.x + b1 * pic.y ) * size * ( head ? 1.03 : gold ? 1.0 : 1.22 ) - ( head ? vec3( 0.0 ) : up * size * r2 * ( gold ? 0.08 : 0.16 ) ); n = lay; S = a1; y = C.y - p.y; }
		#endif
		v = 0.85;
	}
	#else
	if ( head || gold || clover ) { // a leaf lying on its stalk, or a flower that faces the eye
		if ( clover && ! head ) { if ( along > 0.9 ) disc = 0.70; else if ( along > 0.3 ) { disc = 0.36; along = 0.12; } else if ( along < - 0.9 ) { disc = 0.22; along = - 0.5; } else if ( along < - 0.3 && along > - 0.5 ) { disc = 1.08; along = - 0.42; } } // three leaflets
		float size = head ? 0.0088 : gold ? 0.0165 : 0.0100 * ( 0.75 + 0.6 * r.y ); size = max( size, thin * 0.62 ) * s; vec3 up = vec3( 0.0, 1.0, 0.0 ), C = p + vec3( push.x * 0.4, 0.0, push.y * 0.4 ) * H + up * ( head ? stand * 1.05 + 0.02 * r.z : gold ? stand * 0.8 + 0.05 * r.z : stand * ( 0.45 + 0.5 * r.z ) );
		vec3 lay = normalize( up + vec3( k.y - 0.5, 0.0, k.z - 0.5 ) * ( clover && ! head ? 0.9 : 0.4 ) + ( head ? V * 2.5 : gold ? V * 0.7 : vec3( 0.0 ) ) ), a1 = normalize( cross( lay, vec3( way.x, 0.0, way.y ) ) ), b1 = cross( lay, a1 ); float frill = head || gold ? 0.82 + 0.36 * fract( sin( aForm.z * 7.1 + phi * 5.0 ) * 43.7 ) : 1.0; P = C + ( a1 * along + b1 * e * disc ) * size * frill; n = lay; T = a1; v = 0.85; y = C.y - p.y;
	}
	#endif
	#ifdef CLOSE
	float face = 1.0;
	#ifdef DEW
		vec3 E1 = normalize( vec3( V.z, 0.0, - V.x ) + 1e-4 ), E2 = normalize( cross( V, E1 ) ); float R = max( drop, thin * 0.55 ); P += tipDrop ? vec3( 0.0, - 0.35 * drop, 0.0 ) : ( dot( n, V ) < 0.0 ? - n : n ) * drop * 0.6; P += ( E1 * aForm.x - E2 * aForm.y ) * R; pic = aForm.xy; S = E1;
	#endif
#endif
	if ( dot( n, V ) < 0.0 ) {
		n = - n;
#ifdef CLOSE
		face = - 1.0;
#endif
	}
	float amp = 0.013 * min( H / ${HEIGHT}, 2.0 ) * v * v; P += emSway( p, uEmTime ) * amp; gl_Position = projectionMatrix * ( viewMatrix * vec4( P, 1.0 ) );

	// ---- colour: every blade a little different, pale at the foot, some with a dry tip, some dead
	vec3 lawn = ${LAWN_ALBEDO} * mb.rgb * mb.rgb * 4.0, tint = mix( vec3( 1.20, 1.10, 0.86 ), vec3( 0.76, 0.90, 1.06 ), q.y * 0.45 + u.y * 0.55 ) * ( 0.66 + 0.68 * k.z ) * ( 0.70 + 0.60 * w.y ), alb = lawn * tint; float dead = step( fract( q.z * 7.0 + w.x ), mb.a + 0.02 );
	if ( coarse ) alb *= vec3( 1.16, 1.12, 0.88 ); if ( rosette ) alb = lawn * vec3( 0.92, 1.08, 0.90 ) * ( 0.8 + 0.4 * r.y ); if ( clover ) { alb = lawn * vec3( 0.76, 0.88, 0.68 ) * ( 0.60 + 0.52 * k.z ); dead = 0.0; }
	alb = mix( alb, vec3( 0.300, 0.232, 0.120 ) * ( 0.5 + 0.8 * r.y ), dead * 0.88 ); alb = mix( alb, vec3( 0.230, 0.190, 0.095 ), step( k.y, 0.22 ) * smoothstep( 0.76, 1.0, v ) * 0.45 * ( 1.0 - float( clover ) ) ); alb = mix( vec3( 0.088, 0.096, 0.036 ), alb, smoothstep( - 0.25, 0.40, v ) );
	if ( head ) alb = mix( vec3( 0.26, 0.21, 0.13 ), vec3( 0.72, 0.70, 0.62 ), smoothstep( - 0.9, 0.9, dot( P - ( p + vec3( 0.0, y, 0.0 ) ), vec3( 0.0, 1.0, 0.0 ) ) / 0.0088 + k.z * 0.6 - 0.1 ) ); if ( gold ) alb = vec3( 0.70, 0.42, 0.016 ) * ( 0.75 + 0.35 * fract( aForm.z * 0.37 + phi ) ); bool flower = head || gold; if ( ! flower ) alb /= mix( vec3( 0.99, 1.0, 0.96 ), vec3( 0.270, 0.209, 0.108 ) / lawn, ( mb.a + 0.02 ) * 0.80 );

	// ---- light: near by from the blade itself, far away from the ground it stands on
	vec3 L = uEmSunDir, up3 = normalize( vec3( - bump.x, 1.0, - bump.y ) ); float deep = max( 1.0 - y / ( stand * 1.12 ), 0.0 ), sun = turfSun( P + L * 0.03 + vec3( q.x - 0.5, 0.0, q.y - 0.5 ) * 0.05 ) * emCloudShadow( p ), far1 = flower ? 0.0 : smoothstep( 2.5, 12.0, d );
	float wet = uEmWeather.x * smoothstep( 0.3, 0.8, ma.w ), fresh = 1.0 - 0.16 * wet, white = snow * 0.07 * ( clover ? 0.6 : v ); vec3 own = alb / max( lawn, 1e-3 ); alb = mix( alb * fresh, vec3( 0.80, 0.83, 0.88 ), white );
	float nl = dot( n, L ), through = exp( - deep * 1.35 / ( 0.32 + L.y ) ), open = ma.w * mix( 1.0, 0.24, deep ), lit = max( nl, 0.0 ) * 0.86 + 0.10, thro = max( - nl, 0.0 ) * 0.92 + 0.05; vec3 E = uEmSunColor * sun, sky = emAmbientIrradiance( p, up3, vec4( 0.5 * ma.w, 0.0, 0.5 * ma.w, 0.0 ) ) + turfLamps( P, p.y, up3 );
	vec3 near = vec3( 0.0 ); if ( far1 < 1.0 ) { near = alb * RECIPROCAL_PI * ( E * through * ( lit + thro * vec3( 1.22, 1.20, 0.50 ) * ( 1.0 - 0.8 * snow ) ) + sky * open * 1.05 ) * ( flower ? 0.62 : uGain.x );
	vec3 Hh = HALFWAY( L, V ); float shine = pow( max( dot( n, Hh ), 0.0 ), mix( 22.0, 60.0, wet ) ) * ( 0.05 + 0.95 * pow( GRAZING( dot( V, Hh ) ), 5.0 ) ) * mix( 1.0, 3.2, wet ) * smoothstep( 0.25, 0.8, v ); near += E * through * shine * 0.9 + sky * RECIPROCAL_PI * open * ( 0.018 + 0.10 * pow( GRAZING( dot( n, V ) ), 5.0 ) ) * ( 1.0 + 1.5 * wet ) * v; }
	float gain = 1.0 + uLawnBlades.y * ( 1.0 - lawnCover( d ) ), streak = 0.58 + mix( 0.80, 1.26, aForm.w ) * v; vec3 all = mix( lawn * fresh, vec3( 0.80, 0.83, 0.88 ), white ) * mix( vec3( 1.0 ), own, 0.85 * ( 1.0 - white ) );
	vec3 far = ( all * lawnView( - V ) * RECIPROCAL_PI * ( E * max( dot( up3, L ), 0.0 ) + sky * ma.w ) * gain + ( sky * ma.w * 0.040 + E * max( L.y, 0.0 ) * 0.012 ) * RECIPROCAL_PI ) * mix( 1.0, streak, 0.9 ) * uGain.y;
	#ifdef CLOSE
		vec3 haze = emAtmosphere( vec3( 0.0 ), P ), clear = emAtmosphere( vec3( 1.0 ), P ) - haze; vCol = vec4( haze, 1.0 + amp ); vAir = dot( clear, vec3( 0.3333 ) ); vUv = vec4( pic, kind, seed ); vHow = vec4( deep, open, face, part ); vN = n; vS = S; vP = P - cameraPosition; vSun = E; vSky = sky; vAlb = vec4( alb, y );
		#ifdef DEW
			vHow.x = through * min( 1.0, drop * drop / ( R * R ) ); vAlb.rgb = lawn; vSky = sky * open;
		#endif
	#else
	vCol = vec4( SANE( emAtmosphere( mix( near, far, far1 ), P ) ), 1.0 + amp );
	#endif
}`;
const BLADE_FRAG = 'in vec4 vCol; void main() { gl_FragColor = vec4( clamp( vCol.rgb, vec3( 0.0 ), vec3( 8.0 ) ), vCol.a ); }'; // limits: see STRIP_FRAG in litter.ts

/** Corner c of a blade with so many rows of them: height along the blade, side, width | the same corner of a leaf or flower, across and along. */
const point = (rows: number, c: number): number[] => {
  if (rows === ROWS) { const r = c >> 1, t = r / (ROWS - 1); return [t, (c & 1) * 2 - 1, 1, 1, t * 2 - 1]; }
  const v = c >> 1, e = (c & 1) * 2 - 1; if (rows > 3) return [v / 3, e, [0.80, 1.0, 0.88, 0.30][v], v === 0 || v === 3 ? 0.45 : 1, (v / 3) * 2 - 1]; const top = c === rows * 2 - 2; if (rows === 3) return top ? [1, 0, 0.95, 1, 1] : [v * 0.55, e, v ? 0.95 : 0.9, v ? 1 : 0.62, v ? 0.2 : -0.85]; return top ? [1, 0, 1.15, 1, 1.1] : [0, e, 1.15, 1, -0.7];
};
/** Three small squares a blade, one drop each: number of the drop, place in the square. */
const DROPS = 3;
/** One of the meshes: blades of four rows of points right in front of the eye, of three rows near by, single triangles farther away. */
class BladeMesh {
  readonly mesh: THREE.Mesh; readonly geometry = new THREE.InstancedBufferGeometry(); readonly data: Int16Array; private attr: THREE.InstancedBufferAttribute; readonly tris: number; n = 0;
  constructor(rows: number, readonly capacity: number, m: THREE.Material, drops = false) {
    if (drops) { // two triangles for each of three drops
      const k = DROPS * 4, ix = new Uint16Array(BATCH * DROPS * 6); for (let i = 0; i < BATCH * DROPS; i++) ix.set([0, 1, 2, 2, 1, 3].map((q) => q + i * 4), i * 6); this.tris = DROPS * 2; this.data = new Int16Array(capacity * 4); this.attr = this.cells(); this.geometry.setIndex(new THREE.BufferAttribute(ix, 1));
      corners(this.geometry, 'aCorner', 4, BATCH * k, (i) => [Math.floor(i / k), 0.5, 0, 1]); corners(this.geometry, 'aForm', 4, BATCH * k, (i) => [(i & 1) * 2 - 1, i & 2 ? 1 : -1, Math.floor((i % k) / 4), 0]); this.mesh = this.show('turf-dew', m, -3.6); return;
    }
    const one: number[] = []; for (let r = 0; r < rows - 1; r++) { const o = r * 2; one.push(o, o + 1, o + 2); if (rows > 3 || r < rows - 2) one.push(o + 2, o + 1, o + 3); } const v = rows > 3 ? rows * 2 : rows * 2 - 1, k = one.length, ix = new Uint16Array(BATCH * k); for (let i = 0; i < BATCH; i++) ix.set(one.map((q) => q + i * v), i * k); this.tris = k / 3;
    this.data = new Int16Array(capacity * 4); this.attr = this.cells(); this.geometry.setIndex(new THREE.BufferAttribute(ix, 1));
    corners(this.geometry, 'aCorner', 4, BATCH * v, (i) => [Math.floor(i / v), ...point(rows, i % v).slice(0, 3)]); corners(this.geometry, 'aForm', 4, BATCH * v, (i) => [...point(rows, i % v).slice(3), i % v, rows > 2 ? 0 : 1]);
    this.mesh = this.show(`turf-${rows}`, m, -4 - rows * 0.1);
  }
  private cells(): THREE.InstancedBufferAttribute { const a = new THREE.InstancedBufferAttribute(this.data, 4), g = this.geometry; a.gpuType = THREE.IntType; a.setUsage(THREE.DynamicDrawUsage); g.setAttribute('aCell', a); g.instanceCount = 0; g.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e6); return a; }
  private show(name: string, m: THREE.Material, order: number): THREE.Mesh { const o = new THREE.Mesh(this.geometry, m); o.name = name; o.frustumCulled = false; o.receiveShadow = true; o.castShadow = false; o.renderOrder = order; o.matrixAutoUpdate = false; o.raycast = () => {}; return o; }
  put(x: number, z: number, l: number, b: number): void { if (this.n >= this.capacity) return; const o = this.n++ * 4, d = this.data; d[o] = x; d[o + 1] = z; d[o + 2] = l; d[o + 3] = b; }
  flush(): void { this.geometry.instanceCount = this.n; this.mesh.visible = this.n > 0; if (!this.n) return; this.attr.clearUpdateRanges(); this.attr.addUpdateRange(0, this.n * 4); this.attr.needsUpdate = true; }
}

/** Dew: on clear, calm mornings until the sun stands high, and through the night before; after rain the drops stay until all is dry. */
function dewNow(ctx: GameContext): number {
  const e = ctx.env, high = e.sunElevation, dark = e.hour < 12 ? 1 : Math.min(1, Math.max(0, (e.hour - 21) / 3)), sun = 1 - Math.min(1, Math.max(0, (high - 0.24) / 0.26)), sky = e.fog > 0.2 ? 1 : 1 - 0.7 * e.cloudCover, calm = 1 - Math.min(1, Math.hypot(e.wind.x, e.wind.z) / 9);
  return Math.min(1, Math.max(dark * sun * sky * calm * (e.snowCover > 0.1 ? 0 : 1), e.wetness * 0.8 * (e.snowCover > 0.1 ? 0 : 1)));
}

/** Height of the eye above the ground, metres: below the first the richest blades reach as far as they can, above the second there are none. */
const DOWN = [0.65, 1.25];

export class Turf {
  readonly map: GroundWindow; private meshes: BladeMesh[]; private uEye = { value: new THREE.Vector4() }; private uTurf = { value: new THREE.Vector4() }; private uFoot = { value: new THREE.Vector3() }; readonly uGain = { value: new THREE.Vector3(2.6, 1, CRACKS) };
  private held = new Hold(0.18, 0.028); /** what grows and lies in the squares near by, null = grass may be everywhere */ private near: Squares | null; private frame = 0; private R = 0; private full = 0; /** 1: blades with one row of corners less, for small pictures */ private plain = 0; /** up to where a blade is a strip of four and of three rows of points; smallest square of the lists as a share of its distance; from where on the blades get fewer more quickly */ private rows = [1.7, 4.6]; private fine = 0.3; private steep = 9; private e = new THREE.Vector3(); /** the richest blades and the drops on them, for `high` and `ultra` */ private close: BladeMesh | null = null; private drops: BladeMesh | null = null; private uClose = { value: new THREE.Vector4() }; /** how far the richest blades reach when the eye is close to the ground; from the height of somebody standing the plain ones look fuller, and there are none of the others */ private closest = 0; private made: ((close: boolean) => BladeMesh) | null = null; /** how much dew lies, 0 … 1; a number here overrules the weather */ dew: number | null = null; private wetNow = 0; /** height of the ground below the camera */ floor = 0; readonly stats = { blades: 0, tris: 0, cells: 0 }; enabled = true;
  constructor(private ctx: GameContext) {
    this.map = new GroundWindow(ctx); const [a, b, c, d, f] = this.map.maps, u = litUniforms({ tMapA: a, tMapB: b, tMapC: c, tMapD: d, tMapE: f, uWin: this.map.uWin, uEye: this.uEye, uTurf: this.uTurf, uFoot: this.uFoot, uGain: this.uGain, ...lawnBlades }), blade = new THREE.ShaderMaterial({ name: 'turf', vertexShader: BLADE_VERT, fragmentShader: BLADE_FRAG, uniforms: u, lights: true, side: THREE.DoubleSide }); this.meshes = [new BladeMesh(4, 5000, blade), new BladeMesh(3, 14000, blade), new BladeMesh(2, 40000, blade)]; for (const m of this.meshes) ctx.scene.add(m.mesh);
    this.made = (close) => { const m = new THREE.ShaderMaterial({ name: close ? 'turf-close' : 'turf-dew', vertexShader: BLADE_VERT, fragmentShader: close ? CLOSE_FRAG : DEW_FRAG, uniforms: { ...u, uClose: this.uClose }, lights: true, side: THREE.DoubleSide, defines: close ? { CLOSE: 1 } : { CLOSE: 1, DEW: 1 } }), b = new BladeMesh(ROWS, 5200, m, !close); ctx.scene.add(b.mesh); return b; }; this.setQuality(ctx.quality);
    const g = groundOf(ctx.world); this.near = g && new Squares((i, j) => lawnTile(g, i, j));
  }
  setQuality(q: QualitySettings): void {
    const near = (this.closest = q.tier === 'ultra' ? 2.6 : q.tier === 'high' ? 1.7 : 0); this.uClose.value.x = 0; if (near && this.made) { this.close ??= this.made(true); this.drops ??= this.made(false); } else for (const m of [this.close, this.drops]) if (m) { m.n = 0; m.flush(); }
    const low = q.tier === 'low' && !q.grass.density; this.plain = +low; this.uGain.value.z = low ? CRACKS_LOW : CRACKS; this.R = low ? 8 : q.grass.density > 0 ? q.grass.radius * (q.tier === 'medium' ? 1.18 : 1) : 0; const rich = q.tier === 'high' || q.tier === 'ultra'; this.rows = rich ? [1.7, 4.6] : [1.5, 3]; this.fine = rich ? 0.3 : 0.2; this.steep = q.tier === 'ultra' ? (q.light ? 11 : 14) : rich ? 9 : 5; this.full = Math.min(1, (FULL * (low ? 0.4 : Math.pow(q.grass.density, 0.7)) * S0 * S0) / RANKS); this.held.drop(); if (this.R) this.map.resize(q.light && q.tier === 'ultra' ? LIGHT : REACH[q.tier]); else { this.hide(); this.map.release(); }
  }
  /** The ground has new textures. */
  refresh(): void { this.map.refresh(); }
  compile(): void { this.map.compile(); }
  rehearse(): void { this.map.rehearse(); }
  private get lists(): BladeMesh[] { return this.close && this.drops ? [...this.meshes, this.close, this.drops] : this.meshes; }
  private hide(): void { for (const m of this.lists) { m.n = 0; m.flush(); } lawnBlades.uLawnBlades.value.x = 0; this.held.drop(); }

  update(camera: THREE.PerspectiveCamera, foot: THREE.Vector3): void {
    this.frame++; if (!this.R || !this.enabled) { if (this.meshes[2].n) this.hide(); return; } camera.updateMatrixWorld(); const e = this.e.setFromMatrixPosition(camera.matrixWorld), pix = (2 * Math.tan((camera.fov * Math.PI) / 360)) / Math.max(1, this.ctx.renderer.domElement.height); this.floor = this.ctx.world.groundHeight(e.x, e.z); const up = e.y - this.floor;
    if (up > this.R || this.frame < 2) { this.hide(); return; } this.map.update(e.x, e.z, this.R + 1.5); this.uEye.value.set(e.x, e.y, e.z, pix); this.uTurf.value.set(this.R, this.full, NEAR, HEIGHT); this.uFoot.value.copy(foot);
    const n0 = (this.full * RANKS) / (S0 * S0); lawnBlades.uLawnBlades.value.set(this.R, 0.6, Math.max(0.1, up), this.steep); lawnBlades.uLawnStand.value.set(n0 * HEIGHT * HALF * 1.6, n0 * HEIGHT * 0.6 * pix * 0.7);
    const wet = this.closest && up < DOWN[1] ? this.dew ?? dewNow(this.ctx) : 0; if (wet > 0.02 !== this.wetNow > 0.02) this.held.drop(); this.uClose.value.y = this.wetNow = wet;
    if (!this.held.stale(camera)) return; const low = Math.min(1, Math.max(0, (DOWN[1] - up) / (DOWN[1] - DOWN[0]))); this.uClose.value.x = this.closest * low * low * (3 - 2 * low);
    const lists = this.lists; for (const m of lists) m.n = 0; const s = S0 * 2 ** (LEVELS - 1), R = this.R + this.held.room; let cells = 0; for (let j = Math.floor((e.z - R) / s), j1 = Math.floor((e.z + R) / s); j <= j1; j++) for (let i = Math.floor((e.x - R) / s), i1 = Math.floor((e.x + R) / s); i <= i1; i++) cells += this.visit(LEVELS - 1, i, j); this.seams(); const t = this.stats; t.cells = cells; t.blades = t.tris = 0; for (const m of lists) { m.flush(); if (m !== this.drops) t.blades += m.n * BATCH; t.tris += m.n * BATCH * m.tris; }
  }
  private blade(d: number): BladeMesh { return this.close && d < this.uClose.value.x ? this.close : this.meshes[Math.min(2, (d < this.rows[0] ? 0 : d < this.rows[1] ? 1 : 2) + this.plain)]; }
  /** Share of the blades that are drawn at a distance, see lawnShare in lawn.ts. */
  private share(d: number): number { const t = Math.min(1, Math.max(0, (d / this.R - 0.45) / 0.55)); return Math.min(1, (NEAR / d) ** 1.4) * Math.min(1, (this.steep / d) ** 0.6) * (1 - 0.85 * t * t * (3 - 2 * t)); }
  /** Squares near by with joints in the paving or the rim of a lawn. */
  private seams(): void {
    const { near, held, e } = this, R = this.R * this.uGain.value.z + held.room; if (!near) return; const h = Math.max(0, e.y - this.floor - 0.06);
    for (let j = Math.max(-960, Math.floor(e.z - R)), j1 = Math.min(479, Math.floor(e.z + R)); j <= j1; j++) for (let i = Math.max(-620, Math.floor(e.x - R)), i1 = Math.min(819, Math.floor(e.x + R)); i <= i1; i++) {
      const c = i + 620, r = j + 960, what = near.at(c >> 5, r >> 5)[HARD + ((r & 31) << 5) + (c & 31)]; if (!what) continue; const dx = Math.max(i - e.x, 0, e.x - i - 1), dz = Math.max(j - e.z, 0, e.z - j - 1), d = Math.max(0, Math.sqrt(dx * dx + dz * dz + h * h) - held.room); if (d > R || held.side(i + 0.5, d > 6 ? this.ctx.world.groundHeight(i + 0.5, j + 0.5) : this.floor, j + 0.5, 0.95 + held.room + (d + 1) * held.turn) < 0) continue;
      const m = this.blade(d), wet = m === this.close && this.wetNow > 0.02 ? this.drops : null; if (what & 1) m.put(i, j, CRACK, 0); if (what & 2) for (let b = Math.min(FRINGES, Math.ceil(1.3 * FRINGES * Math.min(1, (1.35 * NEAR) / Math.max(d, 0.1)))); b-- > 0; ) { m.put(i, j, FRINGE, b); wet?.put(i, j, FRINGE, b); }
    }
  }
  private visit(l: number, i: number, j: number): number {
    const s = S0 * 2 ** l, x = i * s, z = j * s, e = this.e, h = Math.max(0, e.y - this.floor - 0.06), dx = Math.max(x - e.x, 0, e.x - x - s), dz = Math.max(z - e.z, 0, e.z - z - s), { held } = this, d = Math.max(0, Math.sqrt(dx * dx + dz * dz + h * h) - held.room); if (d > this.R) return 0;
    if (this.near && l > 0) { const n = 2880 >> l, c = i + (1240 >> l), r = j + (1920 >> l), k = 6 - l, m = (1 << k) - 1; if (c < 0 || r < 0 || c >= n || r >= n || !this.near.at(c >> k, r >> k)[LAWN[l] + ((r & m) << k) + (c & m)]) return 0; }
    const mx = x + s / 2, mz = z + s / 2; if (held.side(mx, l > 1 || Math.abs(mx - e.x) + Math.abs(mz - e.z) > 6 ? plainHeight(this.ctx.world, mx, mz) + 0.03 : this.floor, mz, s * 0.84 + 0.15 + held.room + (d + s) * held.turn) < 0) return 0;
    if (l > 0 && s > this.fine * d) return this.visit(l - 1, i * 2, j * 2) + this.visit(l - 1, i * 2 + 1, j * 2) + this.visit(l - 1, i * 2, j * 2 + 1) + this.visit(l - 1, i * 2 + 1, j * 2 + 1);
    const lim = this.full * this.share(Math.max(d, 0.1)), ranks = Math.min(RANKS, Math.ceil(lim * RANKS)), n = Math.ceil((ranks * 4 ** l) / BATCH), m = this.blade(d), wet = m === this.close && this.wetNow > 0.02 ? this.drops : null; for (let b = 0; b < n; b++) { m.put(i, j, l, b); wet?.put(i, j, l, b); } return 1;
  }
  dispose(): void { this.hide(); for (const m of this.lists) { this.ctx.scene.remove(m.mesh); m.geometry.dispose(); (m.mesh.material as THREE.Material).dispose(); } this.map.dispose(); }
}
