import * as THREE from 'three';
import { EM_SHARED } from '../../render/globals.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { BAND, FLY, ROPE, ropeAt } from './rig.ts';

/**
 * How the flags look. The graphics card holds a net of points without any place (makeFlags) and takes the places from the last snapshot of the cloth, a small picture with one texel for each knot: between the knots runs a smooth curve
 * (a cubic B-spline), and which way it faces follows from the curve itself. The pattern is not a picture: stripes, stars and seams are drawn from their measures and stay sharp from any distance.
 */
export interface FlagUniforms { [k: string]: THREE.IUniform; /** Every knot: x, y, z, how much another layer covers it. */ uFlagAt: THREE.IUniform<THREE.Texture | null>; /** Of each flag: meshes along the fly and up the hoist, its first row in the picture, by how many metres its end has moved since the last frame. */ uFlagNet: THREE.IUniform<THREE.Vector4[]>; /** x: size of a pixel at one metre. */ uFlagPixel: THREE.IUniform<THREE.Vector4>; /** By how many pixels this frame is drawn beside its place, and 1 when it is drawn as large as it is shown; otherwise all are 0. */ uFlagShift: THREE.IUniform<THREE.Vector3> }

/** Kinds of parts: the two flags, rope, metal, rope that keeps its place, gold. */
const CLOTH_END = 1.5, LINE = 2, METAL = 3, TWIST = 4, GOLD = 5;
const n = (v: number): string => { const s = String(+v.toFixed(5)); return /[.e]/.test(s) ? s : `${s}.0`; }, vec = (v: readonly number[]): string => `vec${v.length}( ${v.map(n).join(', ')} )`;
const along = (y: number, turn = 0): string => vec([ropeAt(y) * Math.cos(ROPE.side + turn), y, ropeAt(y) * Math.sin(ROPE.side + turn)]);

const PLACE = /* glsl */ `
uniform highp sampler2D uFlagAt; uniform vec4 uFlagNet[ 2 ]; attribute float aPart; varying vec4 vFlag, vFlagT; vec3 flAt, flN;
/** The curve through the knots round position.xy, a share of the fly and of the hoist. */
void flagCloth( vec4 net ) {
	vec2 g = position.xy * net.xy, c = min( floor( g ), net.xy - 1.0 ), t = g - c, s = 1.0 - t; ivec2 o = ivec2( c + vec2( 0.0, net.z ) );
	vec4 wx = vec4( s.x * s.x * s.x, ( 3.0 * t.x - 6.0 ) * t.x * t.x + 4.0, ( 3.0 * s.x - 6.0 ) * s.x * s.x + 4.0, t.x * t.x * t.x ) / 6.0, wy = vec4( s.y * s.y * s.y, ( 3.0 * t.y - 6.0 ) * t.y * t.y + 4.0, ( 3.0 * s.y - 6.0 ) * s.y * s.y + 4.0, t.y * t.y * t.y ) / 6.0;
	vec4 dx = vec4( - s.x * s.x, ( 3.0 * t.x - 4.0 ) * t.x, ( 4.0 - 3.0 * s.x ) * s.x, t.x * t.x ) * 0.5, dy = vec4( - s.y * s.y, ( 3.0 * t.y - 4.0 ) * t.y, ( 4.0 - 3.0 * s.y ) * s.y, t.y * t.y ) * 0.5, ex = vec4( s.x, 3.0 * t.x - 2.0, 3.0 * s.x - 2.0, t.x ), ey = vec4( s.y, 3.0 * t.y - 2.0, 3.0 * s.y - 2.0, t.y );
	vec4 at = vec4( 0.0 ); vec3 u = vec3( 0.0 ), v = u, uu = u, vv = u;
	for ( int j = 0; j < 4; j ++ ) {
		mat4 k = mat4( texelFetch( uFlagAt, o + ivec2( 0, j ), 0 ), texelFetch( uFlagAt, o + ivec2( 1, j ), 0 ), texelFetch( uFlagAt, o + ivec2( 2, j ), 0 ), texelFetch( uFlagAt, o + ivec2( 3, j ), 0 ) ); vec4 r = k * wx;
		at += r * wy[ j ]; u += ( k * dx ).xyz * wy[ j ]; v += r.xyz * dy[ j ]; uu += ( k * ex ).xyz * wy[ j ]; vv += r.xyz * ey[ j ];
	}
	flAt = at.xyz; flN = normalize( cross( u, v ) + vec3( 0.0, 1e-7, 0.0 ) ); vFlagT = vec4( u / max( length( u ), 1e-5 ), 0.0 );
	vFlag = vec4( position.xy * ( aPart < 0.5 ? ${vec([FLY[0].w, FLY[0].h])} : ${vec([FLY[1].w, FLY[1].h])} ), aPart, clamp( at.w + 0.028 * dot( flN, uu / dot( u, u ) + vv / dot( v, v ) ), - 1.0, 1.0 ) ); // the inside of a bend sees less of the sky, too
}
`;
const PLACE_ROPE = /* glsl */ `
uniform vec4 uFlagPixel;
vec3 flagKnot( int c, float r ) { return texelFetch( uFlagAt, ivec2( 1, int( uFlagNet[ c ].z + r * uFlagNet[ c ].y ) + 1 ), 0 ).xyz; }
/** The halyard from the wheel over the four eyelets to the cleat (0 … 4), its way back up (5), and the hooks between it and the eyelets (6 … 9): ribbons that face the lens, and never thinner than the picture can show. */
void flagRope() {
	int k = int( position.z + 0.5 ); vec3 q[ 6 ]; q[ 0 ] = ${along(ROPE.top)}; q[ 5 ] = ${along(ROPE.foot + 0.06)}; q[ 1 ] = flagKnot( 0, 1.0 ); q[ 2 ] = flagKnot( 0, 0.0 ); q[ 3 ] = flagKnot( 1, 1.0 ); q[ 4 ] = flagKnot( 1, 0.0 );
	float t = position.x, h = 4.0 * t * ( 1.0 - t ), r = 0.0045; vec3 a, b; if ( k > 5 ) { b = q[ k - 5 ]; a = b * vec3( 1.0 - 0.03 / length( b.xz ), 1.0, 1.0 - 0.03 / length( b.xz ) ); a.y += k == 6 || k == 8 ? 0.035 : - 0.03; r = 0.006; }
	else if ( k == 5 ) { a = ${along(ROPE.top, -0.5)}; b = ${along(ROPE.foot + 0.06, -0.3)}; } else { a = q[ k ]; b = q[ k + 1 ]; if ( k > 0 ) a.xz *= 1.0 - 0.03 / length( a.xz ); if ( k < 4 ) b.xz *= 1.0 - 0.03 / length( b.xz ); }
	vec3 d = b - a; flAt = a + d * t; if ( k == 4 || k == 5 ) { float w = uEmWind.z * 12.0, l = dot( d, d ) * w * w * 5e-6; flAt.xz += h * uEmWind.xy * l * ( 1.0 + 0.35 * sin( uEmTime * 21.0 + float( k ) * 2.0 ) * ( 0.6 + 0.4 * sin( uEmTime * 1.7 ) ) ); }
	vec3 v = flAt + modelMatrix[ 3 ].xyz - cameraPosition, e = normalize( cross( v, d ) ); float l = length( v ), w = max( r, l * uFlagPixel.x * 0.42 ); flAt += e * position.y * w; flN = normalize( e * position.y - v / l * 0.6 );
	vFlag = vec4( length( d ) * t, position.y, k > 5 ? ${n(METAL)} : ${n(LINE)}, 0.0 ); vFlagT = vec4( d, 0.0 );
}
`;
const PLACE_ALL = /* glsl */ `
	if ( aPart < ${n(CLOTH_END)} ) { vec4 net = uFlagNet[ int( aPart + 0.5 ) ]; flagCloth( net ); vFlagT.w = net.w * ( 0.35 + 0.65 * position.x ) / ( length( flAt + modelMatrix[ 3 ].xyz - cameraPosition ) * uFlagPixel.x ); } else if ( aPart < ${n(LINE + 0.5)} ) flagRope(); else { flAt = position; flN = normal; vFlag = vec4( 0.0, 0.0, aPart > ${n(TWIST + 0.5)} || aPart < ${n(METAL + 0.5)} ? aPart : ${n(LINE)}, 0.0 ); vFlagT = vec4( 0.0, 1.0, 0.0, 0.0 ); }
`;

/** Colours of nylon in daylight, linear: red, white and blue; gold and blue of the university; canvas, rope, cast aluminium, brass. */
const lin = (hex: string): string => { const c = new THREE.Color(hex); return vec([c.r, c.g, c.b]); };
const INK = { RED: '#ac1528', WHITE: '#e9e7e1', NAVY: '#20295a', GOLD: '#cd9145', BLUE: '#2d3172', CANVAS: '#d9d5c8', CORD: '#d6d2c6', CAST: '#9a9c9e', BRASS: '#a98a4a', GILT: '#d2a64a' };

const PATTERN = /* glsl */ `
varying vec4 vFlag, vFlagT; uniform vec3 uFlagShift;
${Object.entries(INK).map(([k, v]) => `#define FL_${k} ${lin(v)}`).join('\n')}
/** Share of a pixel w wide round x that lies between a and b. */
float flBand( float x, float a, float b, float w ) { return clamp( ( min( x + 0.5 * w, b ) - max( x - 0.5 * w, a ) ) / w, 0.0, 1.0 ); }
/** Red of the stripes up to x, two of them a unit. */
float flRed( float x ) { float f = floor( x ); return 0.5 * f + min( x - f, 0.5 ); }
/** Distance to the edge of a star with five points r from its middle. */
float flStar( vec2 p, float r ) {
	const vec2 a = vec2( 0.809017, - 0.587785 ), b = vec2( - 0.809017, - 0.587785 ), e = vec2( 0.224514, - 0.690983 ); p.x = abs( p.x ); p -= 2.0 * max( dot( a, p ), 0.0 ) * a; p -= 2.0 * max( dot( b, p ), 0.0 ) * b; p.x = abs( p.x ); p.y -= r;
	return length( p - e * clamp( dot( p, e ) / dot( e, e ), 0.0, r ) ) * sign( p.y * e.x - p.x * e.y );
}
/** Colour, and in the last number how much light the cloth lets through. */
vec4 flagInk( vec2 q, vec2 w, bool upper ) {
	vec2 size = upper ? ${vec([FLY[0].w, FLY[0].h])} : ${vec([FLY[1].w, FLY[1].h])}; float fly = size.x - ${n(BAND)}, x = q.x - ${n(BAND)}; vec3 c; float thin = 0.40, seam = min( min( q.y, size.y - q.y ), size.x - q.x );
	if ( upper ) {
		float k = 6.5 / size.y, u = w.y * k; c = mix( FL_WHITE, FL_RED, ( flRed( q.y * k + 0.5 * u ) - flRed( q.y * k - 0.5 * u ) ) / u );
		vec2 part = vec2( 0.4 * fly, size.y * 7.0 / 13.0 ), at = vec2( x, q.y - size.y * 6.0 / 13.0 ), step1 = part / vec2( 12.0, 10.0 ), g = at / step1, i = floor( vec2( g.x + g.y, g.x - g.y ) * 0.5 + 0.5 ); i = vec2( i.x + i.y, i.x - i.y );
		float field = flBand( at.x, - 1.0, part.x, w.x ) * flBand( at.y, 0.0, 9.0, w.y ), r = 0.0308 * size.y, wide = max( w.x, w.y ), star = all( greaterThan( i, vec2( 0.5 ) ) ) && all( lessThan( i, vec2( 11.5, 9.5 ) ) ) ? mix( clamp( 0.5 - flStar( ( g - i ) * step1, r ) / wide, 0.0, 1.0 ), 0.18, smoothstep( 0.6, 1.7, wide / r ) ) : 0.0;
		float s = q.y * k * 2.0; s = abs( s - floor( s + 0.5 ) ) / ( k * 2.0 ); seam = min( seam, mix( s, min( abs( at.x - part.x ), abs( at.y ) ), step( 0.0, at.y ) * step( at.x, part.x ) ) ); c = mix( c, mix( FL_NAVY, FL_WHITE, star ), field ); thin -= 0.12 * star * field;
	} else { float s = min( abs( x - 0.25 * fly ), abs( x - 0.75 * fly ) ); c = mix( FL_GOLD, FL_BLUE, flBand( x, 0.25 * fly, 0.75 * fly, w.x ) ); seam = min( seam, s ); }
	c *= 1.0 - 0.16 * flBand( seam, 0.0025, 0.0045, max( w.x, w.y ) ); thin *= 1.0 - 0.45 * step( seam, 0.008 ); // two rows of thread, and the cloth lies double there
	float hem = flBand( size.x - q.x, - 1.0, 0.028, w.x ); thin *= 1.0 - 0.5 * hem; float band = flBand( x, - 1.0, 0.0, w.x ); c = mix( c, FL_CANVAS, band ); thin *= 1.0 - 0.75 * band;
	float eye = length( vec2( q.x - 0.0225, min( q.y, size.y - q.y ) - 0.03 ) ); return vec4( mix( c, eye < 0.005 ? vec3( 0.02 ) : FL_BRASS, clamp( 0.5 - ( eye - 0.0115 ) / max( w.x, w.y ), 0.0, 1.0 ) ), thin );
}
`;
const INKED = /* glsl */ `
	#include <color_fragment>
	float flRough = 0.56, flMetal = 0.0, flHid = clamp( gl_FrontFacing ? vFlag.w : - vFlag.w, 0.0, 1.0 ), flThin = 0.0, flInside = 0.0; bool flCloth = vFlag.z < ${n(CLOTH_END)}; vec2 flX = dFdx( vFlag.xy ), flY = dFdy( vFlag.xy ), flW = max( ( abs( flX ) + abs( flY ) ) * 0.85, vec2( 1e-4 ) ); float flGo = smoothstep( 0.1, 1.2, vFlagT.w );
	if ( flCloth ) { vec4 c = flagInk( vFlag.xy - ( flX * uFlagShift.x + flY * uFlagShift.y ) * flGo, flW, vFlag.z < 0.5 ); diffuseColor.rgb = c.rgb; flThin = c.w * ( 1.0 - 0.75 * clamp( gl_FrontFacing ? - vFlag.w : vFlag.w, 0.0, 1.0 ) ); flRough = vFlag.x < ${n(BAND)} ? 0.85 : 0.56; vec2 s = vFlag.z < 0.5 ? ${vec([FLY[0].w, FLY[0].h])} : ${vec([FLY[1].w, FLY[1].h])}, e = min( vFlag.xy, s - vFlag.xy ) / flW; flInside = clamp( min( e.x, e.y ) - 2.0, 0.0, 1.0 ); }
	else if ( vFlag.z < ${n(LINE + 0.5)} ) { diffuseColor.rgb = FL_CORD * ( 1.0 - 0.22 * smoothstep( 0.55, 0.8, abs( fract( vFlag.x * 95.0 + 0.5 * vFlag.y ) - 0.5 ) * 2.0 ) * smoothstep( 0.008, 0.003, flW.x ) ); flRough = 0.9; }
	else if ( vFlag.z < ${n(METAL + 0.5)} ) { diffuseColor.rgb = FL_CAST; flRough = 0.42; flMetal = 0.85; } else { diffuseColor.rgb = FL_GILT; flRough = 0.3; flMetal = 0.9; }
`;
/** Thread draws the nylon together at every seam, and it is never quite smooth. */
const CREASED = /* glsl */ `
	#include <normal_fragment_maps>
	if ( flCloth && flW.x < 0.03 ) {
		vec2 q = vFlag.xy; float s = vFlag.z < 0.5 ? q.y * ${n(13 / FLY[0].h)} : 0.5, e = min( min( abs( s - floor( s + 0.5 ) ) * ${n(FLY[0].h / 13)} + step( 0.6, vFlag.z ), min( q.y, ( vFlag.z < 0.5 ? ${n(FLY[0].h)} : ${n(FLY[1].h)} ) - q.y ) ), q.x + 0.01 ), k = floor( s + 0.5 );
		float pull = 0.20 * exp( - e * 70.0 ) * sin( q.x * 262.0 + 2.0 * sin( q.x * 19.0 + k ) + k * 1.7 ) * smoothstep( 0.011, 0.005, flW.x ), soft = 0.04 * sin( q.x * 33.0 + 3.5 * sin( q.y * 5.3 + q.x * 2.1 ) + q.y * 17.0 ) * sin( q.x * 7.3 - q.y * 9.1 + 2.0 * sin( q.x * 3.7 + q.y * 2.0 ) ) * smoothstep( 0.03, 0.015, flW.x );
		normal = normalize( normal - normalize( vFlagT.xyz ) * ( pull + soft ) );
	}
`;
/** Cloth with the sun behind it glows in its own colour: the shadow map is asked on the side where the light arrives, and the light of the surroundings is taken for a surface that is turned a little toward both sides. As in props/material.ts. */
const SUN = /* glsl */ `
	vec3 flFrom = emWorldPos, flLift = emGeoN; float flBack = 0.0, flTurn = 1.0;
	if ( flCloth ) { flBack = saturate( - dot( emN, uEmSunDir ) ); flTurn = 0.6129; if ( flBack > 0.0 ) { flFrom += uEmSunDir * 0.2; flLift = vec3( 0.0 ); } }
	#define emSunShadow( a, b ) emSunShadow( flFrom, flLift )
	#include <lights_fragment_begin>
	#undef emSunShadow
`;
const ROUND = /* glsl */ `
	#define emAmbientIrradiance( a, b, c ) emAmbientIrradiance( a, flTurn * b, c )
	#include <lights_fragment_maps>
	#undef emAmbientIrradiance
	irradiance *= flCloth ? 1.24 : 1.0;
`;
const FOLDS = /* glsl */ `
	#include <aomap_fragment>
	#if NUM_DIR_LIGHTS > 0
	reflectedLight.directDiffuse += uEmSunColor * ( emSun * flBack * flThin * RECIPROCAL_PI ) * diffuseColor.rgb;
	#endif
	reflectedLight.indirectDiffuse *= 1.0 - 0.6 * flHid; reflectedLight.indirectSpecular *= 1.0 - 0.8 * flHid; reflectedLight.directDiffuse *= 1.0 - 0.25 * flHid;
`;
const swap = (s: string, from: string, to: string): string => { if (!s.includes(from)) throw new Error(`flags: "${from}" not found; three.js changed`); return s.replace(from, () => to); };

export function flagMaterial(u: FlagUniforms): THREE.MeshStandardMaterial {
  const m = new THREE.MeshStandardMaterial({ side: THREE.DoubleSide, roughness: 1, metalness: 1 }); m.name = 'flags'; m.userData.em = { wet: 1.7, snow: 0 }; // hung up in the rain it is soaked on both sides, and nothing stays on it
  m.onBeforeCompile = (s) => {
    injectCore(s, m); Object.assign(s.uniforms, u); let v = swap(s.vertexShader, '#include <common>', '#include <common>\n' + PLACE + PLACE_ROPE); v = swap(v, '#include <beginnormal_vertex>', `${PLACE_ALL}	vFlagT.xyz = ( viewMatrix * vec4( vFlagT.xyz, 0.0 ) ).xyz; vec3 objectNormal = flN;\n`); s.vertexShader = swap(v, '#include <begin_vertex>', 'vec3 transformed = flAt;');
    let f = swap(s.fragmentShader, '#include <clipping_planes_pars_fragment>', '#include <clipping_planes_pars_fragment>\n' + PATTERN); f = swap(f, '#include <color_fragment>', INKED); f = swap(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = flRough;'); f = swap(f, '#include <metalnessmap_fragment>', 'float metalnessFactor = flMetal;');
    f = swap(f, '#include <normal_fragment_maps>', CREASED); f = swap(f, '#include <lights_fragment_begin>', SUN); f = swap(f, '#include <lights_fragment_maps>', ROUND); f = swap(f, '#include <aomap_fragment>', FOLDS); s.fragmentShader = swap(f, '#include <dithering_fragment>', '#include <dithering_fragment>\n	gl_FragColor.a -= flGo * mix( 0.03, 0.07, flInside * uFlagShift.z ); // tells the smoothing over time (render/post.ts) that the last frame knows little of this place: stripes and stars are smooth without it, only edges need it');
  };
  m.customProgramCacheKey = () => `flags-${THREE.Material.prototype.customProgramCacheKey.call(new THREE.MeshStandardMaterial())}`; return m;
}
/** Only the cloth casts a shadow: that of the rope is thinner than any map shows. */
export function flagDepth(u: FlagUniforms): THREE.MeshDepthMaterial {
  const m = new THREE.MeshDepthMaterial(); m.name = 'flags-depth';
  m.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); const v = swap(s.vertexShader, '#include <common>', '#include <common>\n' + PLACE); s.vertexShader = swap(v, '#include <begin_vertex>', `flAt = vec3( 0.0, 5.0, 0.0 ); if ( aPart < ${n(CLOTH_END)} ) flagCloth( uFlagNet[ int( aPart + 0.5 ) ] ); vec3 transformed = flAt;`); };
  m.customProgramCacheKey = () => 'flags-depth'; return m;
}

/** Points without a place for both flags (nu × nv faces each), the rope, what holds it (wheel, cleat, the turns of the rope round it), and a ball round the one on top of the pole, which has too few corners for a look through the zoom. */
export function makeFlags(faces: readonly (readonly [number, number])[]): THREE.BufferGeometry {
  const at: number[] = [], nor: number[] = [], part: number[] = [], ix: number[] = [], put = (p: number[], q: number[], k: number): number => { at.push(...p); nor.push(...q); part.push(k); return part.length - 1; };
  faces.forEach(([nu, nv], k) => { const o = part.length; for (let j = 0; j <= nv; j++) for (let i = 0; i <= nu; i++) put([i / nu, j / nv, 0], [0, 0, 1], k); for (let j = 0; j < nv; j++) for (let i = 0; i < nu; i++) { const a = o + j * (nu + 1) + i, b = a + 1, d = a + nu + 1, c = d + 1; if ((i + j) & 1) ix.push(a, b, c, a, c, d); else ix.push(a, b, d, b, c, d); } });
  [1, 2, 1, 2, 12, 12, 1, 1, 1, 1].forEach((m, k) => { const o = part.length; for (let i = 0; i <= m; i++) for (const s of [-1, 1]) put([i / m, s, k], [0, 0, 1], LINE); for (let i = 0; i < m; i++) { const a = o + i * 2; ix.push(a, a + 1, a + 2, a + 1, a + 3, a + 2); } });
  // solid things in a frame that looks from the pole to the rope: outwards, up, sideways
  const c = Math.cos(ROPE.side), s = Math.sin(ROPE.side), turn = (p: readonly number[]): number[] => [p[0] * c - p[2] * s, p[1], p[0] * s + p[2] * c];
  const box = (x: number, y: number, z: number, w: number, h: number, d: number): void => { for (let a = 0; a < 3; a++) for (const e of [-1, 1]) { const o = part.length, N = [0, 0, 0]; N[a] = e; for (const [i, j] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) { const p = [0, 0, 0]; p[a] = e; p[(a + 1) % 3] = i; p[(a + 2) % 3] = j; put(turn([x + (p[0] * w) / 2, y + (p[1] * h) / 2, z + (p[2] * d) / 2]), turn(N), METAL); } if (e < 0) ix.push(o, o + 2, o + 1, o, o + 3, o + 2); else ix.push(o, o + 1, o + 2, o, o + 2, o + 3); } };
  const tube = (p: number[][], r: number, sides: number, k: number): void => { const o = part.length, up = new THREE.Vector3(), e = new THREE.Vector3(), t = new THREE.Vector3(); p.forEach((q, i) => { const a = p[Math.max(0, i - 1)], b = p[Math.min(p.length - 1, i + 1)]; t.set(b[0] - a[0], b[1] - a[1], b[2] - a[2]).normalize(); e.set(1, 0, 0).addScaledVector(t, -t.x).normalize(); up.crossVectors(t, e); for (let j = 0; j < sides; j++) { const w = (j / sides) * 2 * Math.PI, u = Math.cos(w), v = Math.sin(w), N = [e.x * u + up.x * v, e.y * u + up.y * v, e.z * u + up.z * v]; put(turn([q[0] + N[0] * r, q[1] + N[1] * r, q[2] + N[2] * r]), turn(N), k); } if (i) for (let j = 0; j < sides; j++) { const A = o + (i - 1) * sides + j, B = o + (i - 1) * sides + ((j + 1) % sides); ix.push(A, B, A + sides, B, B + sides, A + sides); } }); };
  box(0.072, ROPE.top + 0.008, 0, 0.075, 0.05, 0.022); box(0.1, ROPE.foot, 0, 0.035, 0.05, 0.024); tube([-0.088, -0.075, -0.045, 0, 0.045, 0.075, 0.088].map((y) => [0.119 + 0.9 * y * y, ROPE.foot + y, 0]), 0.0085, 6, METAL);
  tube(Array.from({ length: 73 }, (_, i) => { const w = (i / 72) * 6 * Math.PI, l = i / 72; return [0.121 + 0.012 * Math.cos(w) ** 2 + 0.006 * l, ROPE.foot + (0.05 - 0.008 * l) * Math.sin(w), 0.017 * Math.sin(2 * w)]; }), 0.0045, 5, TWIST); tube([[0.128, -0.02, 0.012], [0.134, -0.09, 0.02], [0.126, -0.2, 0.018], [0.12, -0.34, 0.006], [0.119, -0.46, 0.01]].map(([x, y, z]) => [x, ROPE.foot + y, z]), 0.0045, 5, TWIST);
  const round = faces[0][0] > 40 ? 24 : 14, o = part.length; for (let j = 0; j <= round / 2; j++) for (let i = 0; i <= round; i++) { const a = (j / round) * 2 * Math.PI, b = (i / round) * 2 * Math.PI, N = [Math.sin(a) * Math.cos(b), Math.cos(a), Math.sin(a) * Math.sin(b)]; put([N[0] * 0.1, 14.175 + N[1] * 0.1, N[2] * 0.1], N, GOLD); if (i && j) { const d = o + j * (round + 1) + i, c = d - round - 1; ix.push(c - 1, c, d, c - 1, d, d - 1); } }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(at, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('aPart', new THREE.Float32BufferAttribute(part, 1)); g.setIndex(part.length > 65535 ? new THREE.Uint32BufferAttribute(ix, 1) : new THREE.Uint16BufferAttribute(ix, 1));
  g.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 7.5, 0), 7.6); return g;
}
