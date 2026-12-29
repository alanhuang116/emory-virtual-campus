import * as THREE from 'three';
import { slim } from '../../core/slim.ts';
import type { AssetLoader } from '../../core/types.ts';
import { EM_PARS, EM_SHARED, G } from '../../render/globals.ts';
import { dataTexture, type Model } from './data.ts';
import { Pool } from './pool.ts';
import { DAY } from './day.ts';
import { COMMON, GUARD, LENS_PARS } from './shaders.ts';

/**
 * Distant plants are pictures that were taken in advance (tools/vegetation/pictures.mjs, pack_pictures.py): four sides of every model at eye level, and trees
 * from straight above for the map of the sun (src/render/sunMap.ts). A picture holds how bright the leaves are and how the light from above finds its way into
 * the crown, with the shadows of the leaves on each other. So one look into it gives twigs, clumps and gaps; sun and sky come from the crown as a whole.
 * There is one sheet for the year and one for the winter with the same places in it; only one of them is on the graphics card. The first picture of the campus has to do with sheets half as wide; on phones they are enough for leaves, but not for the boughs of winter.
 */
interface File { size: [number, number]; models: number[][] }
const sheet = async (assets: AssetLoader, bare: boolean, whole: boolean): Promise<THREE.Texture> => { const t = await assets.texture(`vegetation/far_${bare ? 'bare' : 'leaf'}${whole ? '' : '_half'}.ktx2`); t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return slim(t); };

/** What the pictures of single models lack against the leaf cards of the same tree, whose twigs stand looser or closer than on average (measured in autumn and summer, under clouds and in the sun): light of the sky, light of the sun, how much more of the sky shows through. */
const LIGHT: Record<string, [number, number, number]> = {
  oak_open_xl: [0.95, 1.13, 0], oak_open_l: [0.96, 0.98, 0], oak_open_m: [0.79, 0.89, 0], oak_forest_xl: [1.00, 0.94, 0.05], oak_forest_a: [0.87, 0.89, 0], oak_forest_b: [0.81, 0.85, 0], willow_open_xl: [1.06, 1.13, 0], willow_open_l: [0.91, 0.95, 0.06], willow_open_m: [0.82, 0.95, -0.02], willow_forest: [0.99, 1.00, 0],
  sugar_maple_xl: [1.40, 1.13, -0.08], maple_open_m: [0.86, 0.95, 0.02], maple_open_s: [1.01, 0.94, -0.04], maple_forest: [1.05, 0.97, -0.02], tulip_open: [1.13, 0.96, 0], tulip_forest_xl: [1.22, 0.97, 0.03], tulip_forest_a: [1.37, 0.99, 0], tulip_forest_b: [1.13, 0.97, 0], gum_open: [0.85, 0.87, 0], gum_forest: [1.14, 0.97, 0.02], beech_open: [0.99, 0.99, 0], beech_forest_xl: [1.27, 1.05, 0.03], beech_forest: [1.25, 1.06, 0.04],
  dogwood: [0.96, 1.23, 0], crape: [0.72, 1.05, 0.02], cherry: [0.96, 1.05, -0.06], understory: [1.22, 1.29, -0.05], pine_open: [0.88, 0.65, 0.09], pine_forest_a: [1.01, 0.84, 0.10], pine_forest_b: [1.01, 0.84, 0.08], magnolia_l: [1.16, 1.18, 0], magnolia_s: [1.09, 1.08, 0], holly: [1.18, 1.09, 0], cedar: [0.53, 1.02, 0],
};

export class FarPictures {
  /** The sheet that is on the card. `version` counts up with every other season, `pending` is true while its pictures are on their way. */
  readonly uA: { value: THREE.Texture }; version = 1; pending = false; /** what is wanted, what is there */ private want = { bare: false, whole: false, now: false }; private has = { bare: false, whole: false }; private busy = false; private size = new THREE.Vector2(); private full = new THREE.Vector2();
  readonly uniforms: Record<string, THREE.IUniform>; private uBare = { value: 0 };
  /** `cells` = the numbers of tModel; the places of the views from above are written into them. */
  constructor(private assets: AssetLoader, { bare, picture, file: { size: [w, h], models: M } }: Awaited<ReturnType<typeof FarPictures.fetch>>, models: Model[], cells: Float32Array) {
    this.uA = { value: picture }; this.want.bare = this.has.bare = bare; this.uBare.value = +bare; this.full.set(w, h); this.size.set(w / 2, h / 2); const d = new Float32Array(models.length * 16);
    M.forEach((m, i) => {
      d.set([m[0], m[1], m[2], models[i].id === 'crape' ? -1 : m[9], m[5] / w, m[6] / h, m[3] / w, m[4] / h, m[7], m[8], models[i].dbh / 2, (2 * ((m[13] ?? m[0]) - m[0])) / (m[1] - m[0]), ...(LIGHT[models[i].id] ?? [1, 1, 0])], i * 16); // four texels, see FAR_VERT
      const n = m[12]; cells.set([m[10] / w - (4 * n) / w, m[11] / h, models[i].rb, models[i].hb, n / w, 0, 0, n / h], i * 16 + 8); // tModel, texels 2 and 3: the view from above, as sunMap.ts wants it
    });
    this.uniforms = { tFar: { value: dataTexture(d, 4, models.length) }, tSheet: this.uA, uSheet: { value: this.size }, uBare: this.uBare };
  }
  /** What has to come over the wire, so that it can come together with everything else. */
  static async fetch(assets: AssetLoader): Promise<{ bare: boolean; picture: THREE.Texture; file: File }> { const bare = G.uEmSeason.value.w > 0.5, [file, picture] = await Promise.all([assets.json<File>('vegetation/far.json'), sheet(assets, bare, false)]); return { bare, picture, file }; }
  /** The season has moved: other pictures? Until they are there the old ones serve, thinned out. */
  season(): void { this.want.bare = G.uEmSeason.value.w > 0.5; this.pending = this.want.bare !== this.has.bare; void this.load(); }
  /** The visitor is walking: now the sheet in its full size, unless the picture is `small`. */
  refine(small: boolean): Promise<void> { this.want.now = true; this.want.whole ||= !small; return this.load(); }
  private async load(): Promise<void> {
    if (this.busy) return; this.busy = true; const { want, has } = this;
    try {
      for (;;) {
        const bare = want.bare, whole = want.whole || (bare && want.now); if (bare === has.bare && (has.whole || !whole)) break; const t = await sheet(this.assets, bare, whole), old = this.uA.value;
        this.size.copy(this.full).multiplyScalar(whole ? 1 : 0.5); this.uA.value = t; this.uBare.value = +bare; if (bare !== has.bare) this.version++; has.bare = bare; has.whole = whole; this.pending = want.bare !== bare; old.dispose();
      }
    } catch (e) { console.warn('vegetation: no pictures of distant trees', e); } finally { this.busy = this.pending = false; }
  }
}

/** Two quads per plant, crown and trunk. Corners 1 and 2 of a quad come first or last in its triangles: they give the flat values, whichever of the two the graphics card asks. */
export function crownGeometry(capacity: number): Pool { return new Pool(new Uint16Array([1, 0, 2, 2, 3, 1, 5, 4, 6, 6, 7, 5]), capacity, 1); }

/**
 * One picture of the crown, always square to the look (or to the light, when it casts a shadow), and a trunk below it.
 *   tFar, four texels per model: lowest and highest point of the picture, half its width, radius of the trunk where the crown begins (below 0: several stems, drawn as lines) | place of the first view and size of a view in the sheet | place of the trunk there, half its diameter at breast height, height above the lower edge in half heights of the picture from which on the picture shows the trunk itself | LIGHT
 */
export const FAR_VERT = (o: { caster?: boolean } = {}): string => /* glsl */ `
#define EM_CORE
${GUARD}${o.caster ? '#define CASTER' : ''}
#include <common>
${o.caster ? EM_PARS : LENS_PARS} ${COMMON} ${o.caster ? '' : DAY} uniform highp sampler2D tFar; uniform vec2 uSheet; uniform float uBare; in uint aInst; flat out vec4 vHow; out vec4 vUv;
#ifndef CASTER
	uniform float uSmallEnd, uThin, uKeep; out vec4 vQ; out vec2 vFineAt; flat out vec4 vCrop, vFine, vLeaf, vTurned, vTop, vLow, vAir, vL;
#endif
void main() {
	int corner = gl_VertexID & 3; vec2 q = vec2( corner & 1, corner >> 1 ), s = q * 2.0 - 1.0; bool crown = gl_VertexID < 4, on = true; gl_Position = vec4( 2.0, 2.0, 2.0, 1.0 ); vUv = vHow = vec4( 0.0 ); float show = 1.0;
	#ifndef CASTER
		vQ = vCrop = vFine = vLeaf = vTurned = vTop = vLow = vAir = vL = vec4( 0.0 ); vFineAt = vec2( 0.0 );
	#endif
	loadPlant( int( aInst ) ); bool tree = P.m1.y < 0.5;
	#ifndef CASTER
		{ // far away fewer trees stand for all of them, see THIN in plants.ts: the others shrink into the ground, these grow wider where the crowns touch
			float d = distance( P.pos + vec3( 0.0, P.H * 0.5, 0.0 ), uEye.xyz ), many = tree ? max( uThin * uThin / ( d * d ), uKeep ) : 2.0, grown = clamp( ( many - SELF.z ) / ( 0.25 * many ), 0.0, 1.0 ), wide = mix( 1.0, inversesqrt( clamp( many * 0.875, 0.1, 1.0 ) ), smoothstep( 0.15, 0.65, P.crowd ) );
			P.sc *= grown * vec3( wide, 1.0, wide ); show = grown <= 0.0 ? 0.0 : smoothstep( uLod.z - uLod.w, uLod.z - uLod.w * 0.5, farness() ) * ( tree ? 1.0 : 1.0 - smoothstep( uSmallEnd * 0.8, uSmallEnd, d ) );
		}
	#endif
	if ( show > 0.0 ) {
	ivec2 g = ivec2( 0, P.model ); vec4 A = texelFetch( tFar, g, 0 ), B = texelFetch( tFar, g + ivec2( 1, 0 ), 0 ), C = texelFetch( tFar, g + ivec2( 2, 0 ), 0 );
	bool raised = tree && A.w == 0.0 && P.k0 > 1.0; float low = raised ? P.yb * 0.72 : A.x, over = max( P.leaf - P.sc.y, 0.0 ) * ( A.y - P.m0.z ), bot = A.w > 0.0 || raised ? max( ( P.yt - ( P.yb - low ) * min( P.k0, 1.0 ) ) * P.sc.y - ( raised ? 0.2 * P.leaf : over * 0.5 ), 0.0 ) : 0.0, top = lift( A.y ) * P.sc.y + over, hc = ( top - bot ) * 0.5, w = A.z * P.sc.x, rc = P.m0.w * P.sc.x; vec3 heart = vec3( 0.0, bot + hc, 0.0 ), mid = P.pos + heart;
	#ifdef CASTER
		vec3 D = vec3( viewMatrix[ 0 ].z, viewMatrix[ 1 ].z, viewMatrix[ 2 ].z ); // towards the light of this map
	#else
		vec3 D = uEye.xyz - mid; float dist = max( length( D ), 1e-3 ); D /= dist;
	#endif
	// the pictures are taken at eye level; from above they are pushed together or drawn out to the outline that the crown has from there
	vec2 h = normalize( D.xz + vec2( 1e-5, 0.0 ) ); vec3 R = vec3( h.y, 0.0, - h.x ), U = cross( D, R ), F = vec3( h.x, 0.0, h.y ), wp, foot; float hv = sqrt( hc * hc * ( 1.0 - D.y * D.y ) + rc * rc * D.y * D.y );
	if ( crown ) {
		foot = heart + R * ( s.x * w ) + U * ( s.y * hv ); wp = P.pos + foot; wp += emSway( wp, uEmTime ) * ( q.y * swing( vec3( 0.0, top, 0.0 ) ) );
		// which of the four sides, and their mirror images from behind; how the picture goes from one to the next is said in FAR_FRAG
		float k = atan( P.c * h.y + P.s * h.x, P.c * h.x - P.s * h.y ) * ( 8.0 / TAU ) + 8.0 + P.seed * 0.7, i = floor( k ); int a = int( i ) & 7, b = ( a + 1 ) & 7;
		// leaves must not be drawn out where a crown is lower or higher than the one in the picture: a part of it is shown instead, and a new edge is cut
		float rho = 2.0 * hv / ( ( A.y - low ) * P.sc.x ), fy = ( rho < 1.0 ? pow( rho, raised ? 0.25 : 0.75 ) : 1.0 ) * ( A.y - low ) / ( A.y - A.x ), fx = rho > 1.0 ? pow( rho, - 0.6 ) : 1.0; vec2 c = vec2( 0.5 + ( q.x - 0.5 ) * fx, ( 1.0 - q.y ) * fy ), ab = vec2( a & 3, b & 3 );
		vUv = B.xyxy + vec4( ( a > 3 ? 1.0 - c.x : c.x ) + ab.x, c.y, ( b > 3 ? 1.0 - c.x : c.x ) + ab.y, c.y ) * B.zwzw; vHow.x = smoothstep( 0.35, 0.65, k - i );
		#ifndef CASTER
			vCrop.xy = tree ? vec2( clamp( ( 1.0 - fx * fy ) * 6.0, 0.0, 1.0 ), rho > 1.0 ? 1.0 : 0.0 ) : vec2( 0.0 ); vHow.y = log2( max( B.w * uSheet.y * fy / ( 2.0 * hv ) * uEye.w * dist, 1e-3 ) ) - 0.9;
			vFine = vec4( B.xy + vec2( ab.x + 0.5, 0.5 ) * B.zw, B.zw * 0.23 ); vFineAt = mat2( 0.80, 0.60, - 0.60, 0.80 ) * vec2( s.x * w, s.y * hv ) * 3.2 / ( 4.0 * vFine.zw * vec2( 2.0 * w / ( fx * B.z ), 2.0 * hv / ( fy * B.w ) ) ) + P.seed * 7.0;
			vQ.xy = vec2( s.x * w / rc, s.y );
		#endif
	} else {
		bool many = A.w < 0.0; on = many ? P.yb >= 0.3 : ( A.w > 0.0 || raised ) && bot >= 0.15;
		#ifdef CASTER
			on = on && ! many;
		#endif
		float rs = sqrt( P.sc.x * P.sc.y ), r = many ? 0.46 * rc : mix( C.z * 1.12, raised ? C.z * 0.85 : A.w, q.y ) * rs, head = C.w + 0.2; foot = many ? vec3( 0.0, mix( - 0.1, 0.55 * top, q.y ), 0.0 ) : mix( vec3( 0.0, - 0.25, 0.0 ), turn( vec3( C.x, 0.0, C.y ) * P.sc ) + vec3( 0.0, bot + head * hc, 0.0 ), q.y );
		#ifndef CASTER
			float px = uEye.w * dist * 0.5, thin = many ? C.z * 0.8 * rs : r; on = on && thin >= px * 0.12; show *= min( thin / px, 1.0 ); if ( ! many ) r = max( r, px ); foot -= F * 0.08; vQ.xy = vec2( s.x, many ? q.y : ( foot.y - bot ) / hc ); vCrop.x = many ? max( thin, px ) / r : C.w;
		#endif
		vUv = vec4( B.xy + vec2( 0.5 + s.x * 0.06, 0.25 + 0.5 * q.y ) * B.zw, foot.y, 0.0 ); foot += R * ( s.x * r ); wp = P.pos + foot; vHow.x = many ? - 2.0 : - 1.0;
	}
	if ( on ) {
	gl_Position = projectionMatrix * ( viewMatrix * vec4( wp, 1.0 ) ); vHow.z = show;
	#ifdef CASTER
		if ( corner == 1 || corner == 2 ) { loadSeason( 0.5, 0.55 ); vHow.w = 0.42 + ( S.amount < 0.9 ? uBare > 0.5 ? - 0.14 : ( 1.0 - S.amount ) * 0.4 : 0.0 ); }
	#else
		// Sun: what the map of the campus knows about this place, asked where the light enters the crown, because the shade of its own leaves is in the picture. The woods around the campus have no map, they close over their own floor.
		float y = clamp( foot.y / P.H, 0.0, 1.0 ), own = unbaked( mid ), veiled = P.crowd * own * ( 1.0 - 0.65 * smoothstep( 0.2, 0.9, D.y ) ); vec3 L = uEmSunDir, at = crown ? mix( heart, foot, 0.75 ) : foot;
		vQ.z = emSunFar( P.pos + at + L * ( crown ? wayOut( at ) : 0.0 ), vec3( 0.0 ) ) * mix( 1.0, smoothstep( 0.30, 0.80, y + L.y * 0.25 ), veiled ) * ( crown ? 1.0 : mix( 1.0, q.y > 0.5 ? 0.12 : 0.70, max( own, q.y ) ) ); vQ.w = mix( 1.0, mix( 0.30, 1.0, smoothstep( 0.05, 0.95, y ) ), P.crowd * own );
		if ( corner == 1 || corner == 2 ) {
			loadSeason( 0.5, 0.55 ); vec4 mat = texelFetch( tSpec, ivec2( 4, P.sp ), 0 ); bool bare = uBare > 0.5 && S.amount < 0.9; vHow.w = bare ? 0.0 : ( 1.0 - S.amount ) * 0.5;
			if ( ! crown ) vLeaf.rgb = texelFetch( tSpec, ivec2( 11, P.sp ), 0 ).rgb * ( 0.86 + 0.28 * fract( P.seed * 7.3 ) );
			else {
				vec3 mean = texelFetch( tTile, ivec2( 2, int( texelFetch( tSpec, ivec2( bare ? 6 : 5, P.sp ), 0 ).z ) ), 0 ).rgb; vLeaf = bare ? vec4( mean * vec3( 0.64, 0.66, 0.66 ), - 1.0 ) : vec4( mean * S.green, 0.0 ); vTurned = bare ? vLeaf : vec4( S.turned, S.st );
				if ( ! bare && S.bloom >= 0.15 ) { vTurned.rgb = flowerTint( P.sp, P.seed ) * mix( 0.50, 0.78, smoothstep( 0.5, 0.8, mat.w ) ); vLeaf.a = S.bloom * mat.w; } // whatever blooms is not turning
			}
			vL = crown ? vec4( normalize( vec3( dot( L, R ) / rc, dot( L, U ) / hv, dot( L, D ) / rc ) + 1e-5 ), bare ? 0.0 : mat.z ) : vec4( dot( L, R ), P.seed * 40.0, dot( L, F ), mat.z ); vCrop.zw = vec2( U.y, D.y );
			vec4 vis = skyAt( mid + F * rc * 1.1 + vec3( 0.0, 1.0, 0.0 ) ); float cloud = clouds( mid ); vec3 back = thrown( vis, cloud ), lv = lamps( mid, bot + hc ), lamp = lampHue * ( length( lv ) * 0.5 ), up = vec3( 0.0, 0.894427, 0.0 ) + F * 0.447214, down = F * 0.573462 - vec3( 0.0, 0.819232, 0.0 );
			vTop = vec4( around( skyUp( up ), up, vis, back ) + lamp, cloud ) * RECIPROCAL_PI; vLow = vec4( ( around( skyDown( down ), down, vis, back ) + lamp ) * RECIPROCAL_PI, emOpen( vis ) ); if ( crown && ! bare ) { vec3 l = texelFetch( tFar, g + ivec2( 3, 0 ), 0 ).xyz; l.x *= 1.0 + 1.4 * vHow.w; l.y *= 1.0 + 0.1 * smoothstep( 0.7, 0.95, L.y ); vTop *= l.xxxy; vLow.rgb *= l.x; vHow.w += l.z; } /* a crown that has lost leaves lets the light in */ vAir = air( D * - dist, dist );
		}
	#endif
	} }
}`;

/** Shadow of a picture. */
export const FAR_CUT_FRAG = /* glsl */ `
uniform sampler2D tSheet; in vec4 vUv; flat in vec4 vHow;
void main() { if ( vHow.x >= 0.0 && textureLod( tSheet, vUv.xy, 0.0 ).a < vHow.w ) discard; gl_FragColor = vec4( 1.0 ); }`;

export const FAR_FRAG = /* glsl */ `
#define EM_CORE
${GUARD}
#include <common>
${EM_SHARED} uniform sampler2D tSheet; in vec4 vUv, vQ; in vec2 vFineAt; flat in vec4 vHow, vCrop, vFine, vLeaf, vTurned, vTop, vLow, vAir, vL;
/** Dither that moves from frame to frame; the temporal filter turns it into soft edges. */
uniform float uPhase; float veil() { vec3 q = fract( vec3( gl_FragCoord.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z + uPhase ); }
void main() {
	float n = veil(); vec3 col, sunny = uEmSunColor * ( vTop.w * clamp( vQ.z, 0.0, 1.0 ) );
	if ( vHow.x < 0.0 ) { // the trunk, fading into the crown above
		float x = vQ.x, y = vQ.y; if ( vHow.x < - 1.5 ) { // several stems that part on their way up
			x = 9.0; for ( float k = - 2.0; k < 2.5; k ++ ) { float a = k * 0.40 + 0.22 * sin( k * 2.4 + vL.y ), d = ( vQ.x - a * ( 0.14 + 0.86 * y ) - 0.05 * sin( y * 5.0 + k * 4.0 + vL.y ) ) / ( vCrop.x * ( 1.1 - 0.3 * y ) ); if ( abs( d ) < abs( x ) ) x = d; } if ( abs( x ) > 1.0 ) discard; y = y * 1.9 - 1.3;
		}
		if ( n < max( vHow.x < - 1.5 ? smoothstep( - 0.05, 0.65, y ) : smoothstep( 0.0, 0.2, y - vCrop.x ), 1.0 - vHow.z ) ) discard; float z = sqrt( max( 1.0 - x * x, 0.0 ) ), t = textureLod( tSheet, vUv.xy, 0.0 ).r, shade = smoothstep( 0.15, - 0.7, y );
		col = vLeaf.rgb * ( 0.30 + 0.95 * t ) * ( sunny * max( x * vL.x + z * vL.z, 0.0 ) + mix( vLow.rgb, vTop.rgb, 0.35 ) * mix( 0.45, 0.9, shade ) * smoothstep( - 0.6, 1.2, vUv.z ) * vQ.w );
	} else {
		// from one side of the tree to the next bough by bough, so that no part of it is ever a mixture of two pictures
		vec2 at = vUv.xy; if ( vHow.x > 0.0 ) { vec2 g = vQ.xy * 5.0 + vFine.xy * 60.0; if ( 0.5 + 0.5 * sin( g.x * 1.3 + 1.7 * sin( g.y * 1.1 ) ) * sin( g.y * 1.5 + 1.4 * sin( g.x * 0.9 ) ) + ( fract( n * 7.31 ) - 0.5 ) * 0.08 < vHow.x * 1.1 - 0.05 ) at = vUv.zw; }
		vec4 t = textureLod( tSheet, at, vHow.y ); float rel = t.r * t.r * 2.5, r2 = dot( vQ.xy, vQ.xy ), rim = vQ.y > 0.0 ? r2 * vCrop.y : r2, leaf = 1.0, far = clamp( vHow.y + 1.3, 0.0, 1.0 );
		if ( vHow.y < 0.6 && vLeaf.a >= 0.0 ) { // seen larger than it was taken: leaves from the middle of the same picture, a third as large, turned and folded (twigs stay a veil)
			float d = textureLod( tSheet, vFine.xy + ( abs( fract( vFineAt ) * 2.0 - 1.0 ) * 2.0 - 1.0 ) * vFine.zw, max( vHow.y + 1.68, 0.0 ) ).r; leaf = mix( d * d * 2.5, 1.0, clamp( ( vHow.y + 0.2 ) * 1.25, 0.0, 1.0 ) ); rel *= 0.25 + 0.75 * leaf;
		}
		if ( t.a < ( vLeaf.a < 0.0 ? 0.08 + 1.10 * fract( n + 0.37 ) : mix( mix( 0.40, 0.60, n ), mix( 0.22, 0.78, fract( n + 0.37 ) ), far ) ) + ( 1.0 - leaf ) * 0.30 + vHow.w + vCrop.x * smoothstep( 0.80, 1.15, rim + ( 1.0 - rel ) * 0.3 ) + 0.9 * smoothstep( vHow.z * 2.8 - 0.6, vHow.z * 2.8, r2 ) ) discard;
		// the crown as a ball: how deep a point lies behind it as the sun sees it, and what finds its way through the gaps
		vec3 b = vec3( vQ.xy, sqrt( max( 1.0 - r2, 0.0 ) ) ) / max( 1.0, sqrt( r2 ) ); float nl = dot( b, vL.xyz ), up = b.y * vCrop.z + b.z * vCrop.w, lit = exp( - 2.4 * max( 0.15 - nl, 0.0 ) ), gap = 2.1 * ( 1.0 - lit ) - 0.35, sun = 0.14 * lit + 0.86 * smoothstep( gap - 0.35, gap + 0.35, rel ) * smoothstep( 0.0, 0.2, lit );
		float flower = vLeaf.a > 0.0 ? 0.88 * smoothstep( 0.91 - 1.58 * vLeaf.a, 1.24 - 1.28 * vLeaf.a, rel * 0.45 + up * 0.25 ) : 0.0; rel = mix( rel, 0.5 + 0.5 * rel, flower );
		float other = vLeaf.a > 0.0 ? flower : smoothstep( 0.34, 0.80, vTurned.w + 0.05 + 0.16 * ( min( rel, 1.8 ) - 1.0 ) + 0.09 * vQ.y ); vec3 alb = mix( vLeaf.rgb, vTurned.rgb, other );
		alb *= mix( vec3( 1.0 ), vec3( 0.80, 0.98, 0.66 ), uEmWeather.x ); alb = mix( alb, vec3( 0.80, 0.83, 0.88 ), min( uEmWeather.z * vLow.w * smoothstep( 0.0, 0.8, up ) * smoothstep( 0.4, 1.2, rel ), 0.9 ) );
		if ( vLeaf.a < 0.0 ) lit = sun = 0.75 + 0.25 * lit; // the sun shines through bare twigs
		float back = max( - nl, 0.0 ) * 0.7 + 0.3 * pow( max( - vL.z, 0.0 ), 4.0 ); vec3 sky = mix( vLow.rgb, vTop.rgb, 0.5 + 0.5 * up ) * vQ.w, direct = sunny * sun;
		// shares fitted to the leaf cards of the near trees in sixteen views (.cache/vegetation/fitfar.mjs): sun on the leaves and through them, sunlight that wanders about in the crown, sky, sheen. Skylight that has passed a leaf has lost its blue, behind green ones also some red; sunlight brings some blue with its sheen
		if ( vLeaf.a < 0.0 ) col = alb * ( direct * rel * ( 0.52 * max( nl, 0.0 ) + 0.05 ) + sky * ( 0.25 * rel + 0.29 ) + sunny * lit * 0.15 ) + sky * 0.010;
		else { sky *= mix( vec3( 0.84, 0.95, 0.65 ), vLeaf.a > 0.0 ? vec3( 1.0 ) : vec3( 1.30, 1.08, 0.75 ), other * other ); col = alb * ( ( direct * rel * ( 0.535 * max( nl, 0.0 ) + back * vec3( 0.75, 0.75, 0.39 ) * vL.w ) + sunny * ( 0.323 * smoothstep( - 0.7, 0.4, nl ) * ( 0.4 + 0.6 * rel ) ) ) * mix( vec3( 0.90, 0.91, 1.19 ), vLeaf.a > 0.0 ? vec3( 1.0 ) : vec3( 0.82, 0.86, 1.02 ), other ) + sky * ( 0.42 * rel ) ) + sky * 0.024; }
	}
	gl_FragColor = vec4( SANE( col * vAir.w + vAir.rgb ), 1.0 );
}`;
