import * as THREE from 'three';
import { injectCore } from '../render/shaderCore.ts';
import { FINGERS_GLSL } from './fingers.ts';
import { BONE_COUNT, FACE_BYTES, LayerTexture, RowTexture, type LodRange, type MeshData, type Transcoder } from './data.ts';
import { SHIFT, SIZE, TINT_SLOTS } from './poses.ts';

/**
 * Drawing people.  Everybody (body, bag, phone, umbrella) lives in one texture of vertices and triangles, and a crowd is one draw call per pass without
 * any vertex buffers: the picture is cut into pieces of 32 triangles, and the vertex shader looks up in a small table which piece of whom it is working on.
 * (With one sub-draw per person, WebGL on Windows updates a constant buffer each time: 3 µs of GPU time apiece on a fast card, far more than the triangles.)
 * Lighting is the shared campus core with skin, cloth, hair and eye behaviour on top.
 */

/** How people are drawn on this machine; it may change while the page runs (`AvatarLibrary.restyle`). */
export interface Style {
  /** Cut-out strands of hair are drawn together with everything else. If not, they have a draw call of their own, with edges that use the samples of the picture. */ merged: boolean;
  /** Folds, seams and pores from a relief map. */ relief: boolean; /** The strands cast shadows too. */ tress: boolean;
}

const POS_SIZE = '2.2', POS_MIN = 'vec3( -1.1, -0.05, -1.1 )';
/** Indices in a piece; texels in a row of the mesh texture and of the table of pieces. */
const PIECE = 96, ROW = 256, TABLE = 128;
/** What one step of a face means, in metres and for the normal (tools/characters/encode.mjs). */
const FACE_STEP = '0.00008', FACE_BEND = '0.01';

// --- shaders ------------------------------------------------------------------------------------------------------------------------------

const VERT_PARS = /* glsl */ `
uniform highp usampler2D uPose; uniform highp usampler2D uPMesh; uniform ivec2 uPBase; uniform ivec4 uPFace;   // where the bones and the triangles begin; faces: where they begin, first vertex, vertices from one person to the next, how many of them move
varying vec4 vPp;                 // uv, baked occlusion, how much snow lies here
flat varying vec4 vPTint; flat varying vec3 vPLayer;   // layer, material kind, how much is missing while somebody fades in or out
vec3 ppPos; vec3 ppNrm;
uvec4 ppAt( int i ) { return texelFetch( uPMesh, ivec2( i & ${ROW - 1}, i >> ${Math.log2(ROW)} ), 0 ); }
vec4 ppNum( int x, int row ) { return uintBitsToFloat( texelFetch( uPose, ivec2( x, row ), 0 ) ); }
vec4 ppHalf( uvec4 u ) { return vec4( ivec4( u << uvec4( 16, 0, 16, 0 ) ) >> 16 ); }   // signed 16-bit numbers, lower and upper half
vec4 ppSum( uvec4 f, vec4 v, vec4 w ) { return vec4( ivec4( f << 24 ) >> 24 ) * vec4( v.x, w.x, v.x, w.x ) + vec4( ivec4( f << 16 ) >> 24 ) * vec4( v.y, w.y, v.y, w.y ) + vec4( ivec4( f << 8 ) >> 24 ) * vec4( v.z, w.z, v.z, w.z ) + vec4( ivec4( f ) >> 24 ) * vec4( v.w, w.w, v.w, w.w ); }   // sixteen signed bytes, weighted: two sums in two halves each
vec3 ppTurn( vec4 q, vec3 v ) { vec3 t = 2.0 * cross( q.xyz, v ); return v + q.w * t + cross( q.xyz, t ); }${FINGERS_GLSL}
// Cloth that hangs over the legs (marked by tools/characters/drape.mjs) lies on whichever thigh is further out, front or back, and falls straight from the knee. In the middle between two legs the skin alone would leave it there, and they would come through.
vec3 ppDrape( vec3 p, vec3 at, int row, inout vec3 bend ) {
	vec3 a = vec3( 0.0884, 0.9233, 0.0 ), k = vec3( 0.1039, 0.4987, -0.032 ); float h0 = clamp( ( a.y - p.y ) / ( a.y - k.y ), 0.0, 1.0 ), z0 = p.z - k.z * h0, s = z0 < 0.0 ? -1.0 : 1.0, most = 0.0; vec2 R = s < 0.0 ? vec2( 0.105, 0.085 ) : vec2( 0.095, 0.08 ); vec3 far = vec3( 0.0 ), lean = far;
	for ( int i = 0; i < 2; i ++ ) {
		uvec4 u = texelFetch( uPose, ivec2( i == 0 ? 30 : 34, row ), 0 ); vec4 q = ppHalf( u.xxyy ) / 32767.0, c = vec4( - q.xyz, q.w ); float side = i == 0 ? 1.0 : -1.0;
		vec3 v = ppTurn( c, at - ppHalf( u.zzww ).xyz / ${SHIFT}.0 ), d = ppTurn( c, vec3( 0.0, -1.0, 0.0 ) ); float h = clamp( ( a.y - v.y ) / ( a.y - k.y ), 0.0, 1.0 );
		vec2 x = vec2( v.x, p.x ) - side * mix( vec2( a.x ), vec2( k.x ), vec2( h, h0 ) ), w = sqrt( x * x + 0.0036 ), rim = mix( R.xx, R.yy, vec2( h, h0 ) ) - ( w - 0.06 ) * 1.2;   // now, and as it was sewn
		float over = rim.x + s * min( v.y - k.y, 0.0 ) * 0.8 * clamp( d.z / min( d.y, -0.2 ), -3.0, 3.0 ) - max( 0.0, rim.y - abs( z0 ) ) - s * ( v.z - k.z * h );
		if ( over > most ) { most = over; far = ppTurn( q, vec3( 0.0, 0.0, s ) ); lean = ppTurn( q, vec3( 1.2 * x.x / w.x, 0.0, s ) ); }
	}
	most *= smoothstep( 0.0, 0.04, abs( z0 ) ) * smoothstep( 0.93, 0.82, p.y ); bend = mix( bend, normalize( lean + 1e-5 ), min( most * 20.0, 0.75 ) ); return far * most;
}
// An umbrella that is being opened or closed. The model is an open one; closed, its ribs, its cloth and the upper part of the shaft lie together along the shaft, half as long, and the cloth hangs in eight folds between the ribs. how: 1 … 47 how far it is closed, 48 … 63 how much of the closed one is still in the pocket it comes from; + 64 for the one a woman holds. uPFold for each of the two: the middle of the grip and the length of the open shaft; the way the shaft points; the way one of the ribs points.
uniform vec4 uPFold[ 6 ]; uniform float uPSnow;
void ppFold( uint how, inout vec3 p, inout vec3 n ) {
	int g = how > 63u ? 3 : 0; float a = float( how & 63u ), k = min( a / 47.0, 1.0 ), L = uPFold[ g ].w, l = mix( L, 0.335, k ); vec3 u = uPFold[ g + 1 ].xyz, r = p - uPFold[ g ].xyz; float h = dot( r, u ); if ( h < 0.1 ) return;
	r -= u * h; float rho = length( r ), d = L - h; vec3 e = rho > 1e-5 ? r / rho : uPFold[ g + 2 ].xyz;
	if ( rho < 0.0185 ) h = d < 0.0 ? l - d : 0.1 + ( h - 0.1 ) * ( l - 0.1 ) / ( L - 0.1 );   // the tubes of the shaft slide into one another
	else {   // everything else turns about the top of the shaft, and gets shorter
		float R = length( vec2( rho, d ) ), s = R * mix( 1.0, 0.42, k ), was = atan( rho, d ), now = mix( was, atan( d > 0.5 * rho ? 0.009 : 0.021, 0.42 * R ), k ), c = dot( e, uPFold[ g + 2 ].xyz ); c = 2.0 * c * c - 1.0; c = 2.0 * c * c - 1.0; c = 2.0 * c * c - 1.0;
		h = l - s * cos( now ); rho = s * sin( now ) * ( 1.0 + k * ( d > 0.5 * rho ? 0.0 : 0.45 - 0.9 * c ) * smoothstep( 0.05, 0.3, R ) );
		float along = dot( n, u ), out_ = dot( n, e ), t = was - now; vec3 side = n - u * along - e * out_; n = side + u * ( along * cos( t ) - out_ * sin( t ) ) + e * ( along * sin( t ) + out_ * cos( t ) );
	}
	if ( a > 47.0 ) h = min( h, 0.1 + ( 63.0 - a ) / 16.0 * 0.28 ); p = uPFold[ g ].xyz + u * h + e * rho;
}
void ppSkin() {
	int pc = int( ( float( gl_VertexID ) + 0.5 ) / ${PIECE}.0 ), k = gl_VertexID - pc * ${PIECE}, c = int( uint( k ) % 3u ); uvec4 di = texelFetch( batchingIdTexture, ivec2( pc & ${TABLE - 1}, pc >> ${Math.log2(TABLE)} ), 0 );   // first index; person and texture layer; how many indices, how faded, which side, and what an umbrella does (ppFold); 1 + first texel of a thing (0: a person)
	float there = uint( k ) < ( di.z & 65535u ) ? 1.0 : 0.0;   // past the end of this piece: a triangle without area
	int ix = int( di.x ) + k + ( ( di.z & ${1 << 24}u ) == 0u || c == 0 ? 0 : 3 - 2 * c ), q = ix & 3, row = int( di.y & 65535u ), own = int( di.w ) - 1; uvec4 tr = ppAt( uPBase.y + ( ix >> 2 ) );   // the back of a strand of hair: second and third corner change places
	int vi = int( q < 2 ? ( q == 0 ? tr.x : tr.y ) : ( q == 2 ? tr.z : tr.w ) ); uvec4 a = ppAt( vi ), bb = ppAt( uPBase.x + ( vi >> 1 ) ); uvec2 jw = ( vi & 1 ) == 0 ? bb.xy : bb.zw; uint meta = a.y >> 16;
	vec3 p = vec3( a.x & 65535u, a.x >> 16, a.y & 65535u ) * ( ${POS_SIZE} / 65535.0 ) + ${POS_MIN}, at, up = vec3( 0.0 ), n = up; bool dry = false;
	#ifndef PP_SHADOW
		vec2 nn = unpackSnorm2x16( a.z ); n = vec3( nn, 1.0 - abs( nn.x ) - abs( nn.y ) ); float nt = max( - n.z, 0.0 ); n.xy += vec2( n.x >= 0.0 ? - nt : nt, n.y >= 0.0 ? - nt : nt );
		int fz = max( uPFace.z, 1 ), fv = max( vi - uPFace.y, 0 ), who = int( uint( fv ) / uint( fz ) ); fv -= who * fz; if ( uPFace.z > 0 && di.w == 0u && vi >= uPFace.y && fv < uPFace.w ) {   // lips, cheeks, brows
			vec4 v = ppNum( ${BONE_COUNT + TINT_SLOTS}, row ), w = ppNum( ${BONE_COUNT + TINT_SLOTS + 1}, row ); int o = uPFace.x + ( who * uPFace.w + fv ) * 3; vec4 f0 = ppSum( ppAt( o ), v, w ), f1 = ppSum( ppAt( o + 1 ), v, w ), f2 = ppSum( ppAt( o + 2 ), v, w );
			p += vec3( f0.x + f0.y, f0.z + f0.w, f1.x + f1.y ) * ${FACE_STEP}; n = normalize( n ) + vec3( f1.z + f1.w, f2.x + f2.y, f2.z + f2.w ) * ${FACE_BEND};
		}
	#endif
	if ( ( di.z >> 25 ) != 0u ) ppFold( di.z >> 25, p, n );
	if ( own >= 0 ) { vec4 q = ppNum( own, row ); at = ppTurn( q, p ) + ppNum( own + 1, row ).xyz; up = ppTurn( q, n ); }
	else {   // four bones, each a turn and a shift in eight 16-bit numbers; the weighted sum of the turns' products is the same for the place and for the normal
		ivec4 j = ivec4( ( uvec4( jw.x ) >> uvec4( 0, 8, 16, 24 ) ) & 63u ); vec4 w = vec4( ( uvec4( jw.y ) >> uvec4( 0, 8, 16, 24 ) ) & 255u ) / 255.0;
		uvec4 u0 = texelFetch( uPose, ivec2( j.x, row ), 0 ), u1 = texelFetch( uPose, ivec2( j.y, row ), 0 ), u2 = texelFetch( uPose, ivec2( j.z, row ), 0 ), u3 = texelFetch( uPose, ivec2( j.w, row ), 0 ), g = texelFetch( uPose, ivec2( ${BONE_COUNT}, row ), 0 );
		vec4 q0 = ppHalf( u0.xxyy ), q1 = ppHalf( u1.xxyy ), q2 = ppHalf( u2.xxyy ), q3 = ppHalf( u3.xxyy ), w2 = w * ( 2.0 / ( 32767.0 * 32767.0 ) );
		vec4 X = q0 * ( w2.x * q0.x ) + q1 * ( w2.y * q1.x ) + q2 * ( w2.z * q2.x ) + q3 * ( w2.w * q3.x ), Y = q0 * ( w2.x * q0.y ) + q1 * ( w2.y * q1.y ) + q2 * ( w2.z * q2.y ) + q3 * ( w2.w * q3.y ), Z = q0 * ( w2.x * q0.z ) + q1 * ( w2.y * q1.z ) + q2 * ( w2.z * q2.z ) + q3 * ( w2.w * q3.z );
		vec3 T = ( ppHalf( u0.zzww ).xyz * w.x + ppHalf( u1.zzww ).xyz * w.y + ppHalf( u2.zzww ).xyz * w.z + ppHalf( u3.zzww ).xyz * w.w ) / ${SHIFT}.0, m = vec3( Y.y + Z.z, X.x + Z.z, X.x + Y.y );
		vec3 A = vec3( - m.x, X.y - Z.w, X.z + Y.w ), B = vec3( X.y + Z.w, - m.y, Y.z - X.w ), C = vec3( X.z - Y.w, Y.z + X.w, - m.z );   // what the turns add to a vector
		at = p + vec3( dot( A, p ), dot( B, p ), dot( C, p ) ) + T; up = n + vec3( dot( A, n ), dot( B, n ), dot( C, n ) ); if ( ( jw.x >> 31 ) != 0u ) at += ppDrape( p, at, row, up ); if ( ( jw.x & 0x00C0C0C0u ) != 0u ) at += ppFinger( jw.x, j, w, row );
		at *= float( ( g.w >> 16 ) & 32767u ) / ${SIZE}.0; dry = ( g.w >> 31 ) != 0u; float yaw = float( g.w & 65535u ) * ${((2 * Math.PI) / 65536).toFixed(12)}, cs = cos( yaw ), sn = sin( yaw );
		at = vec3( cs * at.x + sn * at.z, at.y, cs * at.z - sn * at.x ) + uintBitsToFloat( g.xyz );
		#ifndef PP_SHADOW
			up = vec3( cs * up.x + sn * up.z, up.y, cs * up.z - sn * up.x );
		#endif
	}
	ppPos = at * there; ppNrm = up;
	#if ! defined( PP_SHADOW ) || defined( PP_STRANDS )
		vPp = vec4( unpackUnorm2x16( a.w ), float( meta & 255u ) / 255.0, 0.0 ); vPLayer = vec3( float( di.y >> 16 ), float( meta >> 12 ), float( ( di.z >> 16 ) & 255u ) / 255.0 );
	#endif
	#ifndef PP_SHADOW
		// Snow settles on the head, the shoulders and the top of a bag or an umbrella. Which spots these are is asked of the body as it was made, not of how it stands or where it is: an arm that swings and a walk through the campus must not make it come and go.
		if ( uPSnow > 0.004 && ! dry ) vPp.w = uPSnow * smoothstep( 0.30, 0.85, n.y / length( n ) ) * smoothstep( - 0.2, 0.4, up.y / length( up ) ) * ( own >= 0 ? smoothstep( 0.22, 0.34, p.y ) : smoothstep( 1.10, 1.32, p.y ) * ( 1.0 - smoothstep( 0.18, 0.34, abs( p.x ) ) ) );
		int slot = int( ( meta >> 8 ) & 15u ); vPTint = slot == 0 ? vec4( 0.0 ) : ppNum( own >= 0 ? own + 2 : ${BONE_COUNT} + slot, row );
	#endif
}
`;

function vertex(src: string): string {
  return src.replace('#include <batching_pars_vertex>', '#include <batching_pars_vertex>\n' + VERT_PARS).replace('#include <batching_vertex>', 'ppSkin();')
    .replace('#include <beginnormal_vertex>', 'vec3 objectNormal = ppNrm;').replace('#include <defaultnormal_vertex>', 'vec3 transformedNormal = normalMatrix * objectNormal;')
    .replace('#include <begin_vertex>', 'vec3 transformed = ppPos;').replace('#include <project_vertex>', 'vec4 mvPosition = modelViewMatrix * vec4( transformed, 1.0 ); gl_Position = projectionMatrix * mvPosition;')
    .replace('#include <worldpos_vertex>', 'vec4 worldPosition = modelMatrix * vec4( transformed, 1.0 );');
}

const FRAG_PARS = /* glsl */ `
uniform mediump sampler2DArray uPColor; uniform mediump sampler2DArray uPNormal; uniform mediump sampler2DArray uPData; uniform mediump sampler2DArray uPHair; uniform float uPPhase;
varying vec4 vPp; flat varying vec4 vPTint; flat varying vec3 vPLayer;
/** Different grains every frame, so that the temporal filter makes an even veil of them. */
float ppVeil() { vec3 q = fract( vec3( gl_FragCoord.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z + uPPhase ); }
#define PP_FADED if ( ppVeil() < vPLayer.z ) discard;
float ppSkin = 0.0; float ppKind = 0.0; float ppFuzz = 0.0; float ppHair = 0.0; float ppStrand = 1.0;
/** Clothing and hair recolouring: the texture keeps its light and dark, the tint sets the colour. a = 1 / mean brightness of the original. */
vec3 ppDye( vec3 c, float mask ) {
	float l = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) ), k = l * vPTint.a; bool on = vPTint.a > 0.0; ppStrand = on ? k : 1.0;
	return mix( c, mix( vPTint.rgb * min( k, 2.6 ), vec3( min( l, 0.5 ) ), smoothstep( 2.6, 4.4, k ) ), on ? mask : 0.0 );   // zips, cords and trims much lighter than the cloth stay undyed
}
mat3 ppFrame( vec3 eye, vec3 n, vec2 uv ) {
	vec3 q0 = dFdx( eye ), q1 = dFdy( eye ); vec2 s0 = dFdx( uv ), s1 = dFdy( uv ); vec3 q1p = cross( q1, n ), q0p = cross( n, q0 );
	vec3 T = q1p * s0.x + q0p * s1.x, B = q1p * s0.y + q0p * s1.y; float d = max( dot( T, T ), dot( B, B ) ), k = d == 0.0 ? 0.0 : inversesqrt( d ); return mat3( T * k, B * k, n );
}
`;

/**
 * Skin: light that enters one side of the terminator leaves on the other, red travelling farthest. The normal-mapped diffuse is
 * softened per channel, and a second, tighter highlight gives the slight sheen of real skin.
 * Hair: highlights run across the strands (Kajiya-Kay), one white from the surface and a wider one that has picked up the hair colour.
 * The functions of three.js, with one grey reflection and no metal: with theirs called from here, Direct3D's compiler needed twice as long for people as for a wall.
 */
const FRAG_LIGHT = /* glsl */ `
void RE_Direct_People( const in IncidentLight incoming, const in vec3 geometryPosition, const in vec3 n, const in vec3 v, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	vec3 l = incoming.direction, h = normalize( l + v ), sun = incoming.color * ( 0.3 + 0.7 * smoothstep( 0.03, 0.42, vPp.z ) );   // creases too narrow for the shadow map (under a collar, between fingers) keep the sun out
	float raw = dot( n, l ), nl = saturate( raw ), nv = saturate( dot( n, v ) ), side = dot( n, h ), nh = saturate( side ), vh = saturate( dot( v, h ) ), fr = exp2( ( - 5.55473 * vh - 6.98316 ) * vh ), F = material.specularColor.x * ( 1.0 - fr ) + material.specularF90 * fr;
	vec2 r = vec2( material.roughness, max( material.roughness * 0.62, 0.2 ) ), a2 = r * r * r * r, d = nh * nh * ( a2 - 1.0 ) + 1.0, g = F * RECIPROCAL_PI * 0.5 * a2 / ( d * d * max( nl * sqrt( a2 + ( 1.0 - a2 ) * nv * nv ) + nv * sqrt( a2 + ( 1.0 - a2 ) * nl * nl ), vec2( EPSILON ) ) );   // the surface, and the sheen of skin
	vec3 w = vec3( 0.1, 0.07, 0.058 ) * ppSkin, k = saturate( ( raw + w ) / ( 1.0 + w ) ); k *= mix( vec3( ppSkin > 0.01 ? 0.96 : 1.0 - F ), 0.96 * ( k * 0.35 + 0.65 ), ppSkin ); k += saturate( raw * 0.7 + 0.3 ) * ppFuzz;
	vec3 s = vec3( nl * mix( g.x * material.multiScatteringCompensation.x, g.y, 0.22 * ppSkin ) );
	vec3 down = ( viewMatrix * vec4( 0.0, -1.0, 0.0, 0.0 ) ).xyz, flow = normalize( down - n * dot( down, n ) + 1e-4 ), tone = sqrt( material.diffuseContribution );
	vec2 tilt = ( ppStrand - 1.0 ) * 0.09 + vec2( - 0.05, 0.13 ), along = ( dot( flow, h ) + side * tilt ) * inversesqrt( 1.0 + tilt * tilt ), shine = exp2( log2( max( 1.0 - along * along, 1e-5 ) ) * vec2( 48.0, 9.0 ) );
	bool hair = ppHair > 0.5; k = hair ? vec3( saturate( ( raw + 0.3 ) / 1.3 ) ) : k; s = hair ? smoothstep( -0.1, 0.35, raw ) * min( ppStrand * ppStrand, 3.0 ) * ( shine.x * 0.018 * ( 0.4 + tone ) + shine.y * 0.05 * tone ) : s;
	reflectedLight.directDiffuse += sun * k * RECIPROCAL_PI * material.diffuseContribution; reflectedLight.directSpecular += sun * s;
}
/** Share of the light from all sides that is reflected at once, and share that comes back out of the surface after more than one reflection. */
vec2 ppBoth( const in PhysicalMaterial m ) { float f = m.specularColor.x, one = f * m.dfg.x + m.specularF90 * m.dfg.y, lost = 1.0 - m.dfg.x - m.dfg.y, mean = f + ( 1.0 - f ) * 0.047619; return vec2( one, one * mean / ( 1.0 - lost * mean ) * lost ); }
void RE_IndirectDiffuse_People( const in vec3 irradiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	vec2 b = ppBoth( material ); reflectedLight.indirectDiffuse += irradiance * RECIPROCAL_PI * material.diffuseContribution * ( 1.0 - b.x - b.y );
}
void RE_IndirectSpecular_People( const in vec3 radiance, const in vec3 irradiance, const in vec3 clearcoatRadiance, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
	reflectedLight.indirectSpecular += radiance * ( material.specularColor.x * material.dfg.x + material.specularF90 * material.dfg.y );
}
#undef RE_Direct
#define RE_Direct RE_Direct_People
#undef RE_IndirectDiffuse
#define RE_IndirectDiffuse RE_IndirectDiffuse_People
#undef RE_IndirectSpecular
#define RE_IndirectSpecular RE_IndirectSpecular_People
`;

function fragment(src: string, xy: string, hair: boolean, style: Style): string {
  let s = src.replace('#include <uv_pars_fragment>', '#include <uv_pars_fragment>\n' + FRAG_PARS).replace('#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>\n' + FRAG_LIGHT);
  if (hair) s = s.replace('#include <map_fragment>', /* glsl */ `
	PP_FADED ppKind = vPLayer.y; vec4 ppC = texture( uPHair, vec3( vPp.xy, vPLayer.x ) ); ppHair = ppKind < 6.5 ? 1.0 : 0.0; diffuseColor = vec4( ppDye( ppC.rgb, ppHair ), ppC.a );`)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = 0.62;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = 0.0;')
    .replace('#include <normal_fragment_begin>', 'float faceDirection = 1.0; vec3 normal = normalize( vNormal ); vec3 nonPerturbedNormal = normal;').replace('#include <normal_fragment_maps>', '');
  else s = s.replace('#include <map_fragment>', /* glsl */ `
	PP_FADED vec3 ppUv = vec3( vPp.xy, vPLayer.x ); ppKind = vPLayer.y; bool ppCard = ppKind == 6.0 || ppKind == 7.0, ppEye = ppKind == 2.0; vec3 ppC = texture( uPColor, ppUv ).rgb; vec2 ppD = texture( uPData, ppUv ).${xy};   // roughness; skin 0 … plain 0.5 … takes the dye 1
	${style.merged ? `vec4 ppH = texture( uPHair, ppUv ); if ( ppCard && ppH.a < 0.42 ) discard; ppC = ppCard ? ppH.rgb : ppC; ppD = ppCard ? vec2( 0.62, ppKind < 6.5 ? 1.0 : 0.5 ) : ppD;   // strands and lashes, cut out of a picture of their own` : ''}
	ppC = ppEye ? pow( ppC, vec3( 1.32 ) ) : ppKind == 3.0 ? min( ppC * 1.8, vec3( 0.72, 0.68, 0.6 ) ) : ppC; diffuseColor.rgb = ppDye( ppC, saturate( ( ppD.y - 0.53 ) / 0.44 ) );
	ppSkin = ppEye || ppKind == 3.0 ? 0.0 : saturate( ( 0.47 - ppD.y ) / 0.44 ); ppHair = ( ppKind == 4.0 || ppKind == 6.0 ) && ppD.y >= 0.6 ? 1.0 : 0.0;`)
    .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = ppEye ? 0.07 : ppD.x;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = 0.0;')
    .replace('#include <normal_fragment_maps>', !style.relief ? '' : /* glsl */ `
	vec2 ppN = ( texture( uPNormal, ppUv ).${xy} * 2.0 - 1.0 ) * ( ppEye || ppCard ? 0.0 : 1.0 ); normal = normalize( ppFrame( - vViewPosition, normal, vPp.xy ) * vec3( ppN, sqrt( saturate( 1.0 - dot( ppN, ppN ) ) ) ) );`);
  // Flakes stay on the cloth where they fell: single ones, closer together where more of them lie. From afar, where they are smaller than a point of the picture, just as much white. On skin they melt.
  s = s.replace('#include <lights_physical_fragment>', /* glsl */ `
	{ vec2 q = vPp.xy * 190.0, w = fwidth( q ); if ( vPp.w > 0.004 ) {
		float n = mix( 0.6 * emNoise( q ) + 0.4 * emNoise( q * 2.7 + 7.0 ), 0.5, smoothstep( 0.35, 1.1, max( w.x, w.y ) ) ), k = clamp( ( vPp.w * 0.85 - n * 0.9 ) * 4.0, 0.0, 0.92 ) * ( 1.0 - ppSkin ) * ( ppKind == 2.0 || ppKind == 3.0 || ppKind > 6.5 ? 0.0 : 1.0 );
		diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.86, 0.89, 0.94 ), k ); roughnessFactor = mix( roughnessFactor, 0.72, k ); } }
	#include <lights_physical_fragment>
	{ float g = 1.0 - saturate( dot( normal, normalize( vViewPosition ) ) ); ppFuzz = ppKind < 0.5 ? ( 0.16 - 0.16 * ppSkin ) * g * g * g : 0.0; }
	{ float f0 = ppKind == 2.0 ? 0.045 : mix( ppKind < 0.5 ? 0.024 : 0.04, 0.028, ppSkin ); material.specularColor = vec3( f0 ); material.specularColorBlended = vec3( f0 ); material.specularF90 = mix( 1.0, 0.4, ppSkin ); }   // down and pores: skin does not turn into a mirror along the jaw`);
  if (hair) s = s.replace('#include <alphatest_fragment>', /* glsl */ `
	#ifdef ALPHA_TO_COVERAGE
		diffuseColor.a = smoothstep( 0.10, 0.66, diffuseColor.a ); if ( diffuseColor.a < 0.04 ) discard;   // strands thin out over the samples instead of ending in a saw edge
	#else
		if ( diffuseColor.a < alphaTest ) discard;
	#endif`);
  s = s.replace('#include <aomap_fragment>', /* glsl */ `
	{ float ao = clamp( vPp.z, 0.02, 1.0 ); bool inside = ppKind == 3.0, eye = ppKind == 2.0; vec3 aoc = mix( vec3( ao ), pow( vec3( ao ), vec3( 0.74, 0.9, 0.97 ) ), ppSkin );   // the mouth and the eyes lie deep
	  reflectedLight.indirectDiffuse *= aoc * ( inside ? vec3( 1.05, 0.74, 0.64 ) : eye ? vec3( 0.80, 0.74, 0.70 ) : vec3( 1.0 ) );
	  reflectedLight.indirectSpecular *= saturate( ao * 1.15 - 0.1 ) * mix( 1.0, saturate( ao * 1.6 - 0.45 ), ppSkin * 0.5 ) * ( ppHair > 0.5 ? 0.42 * min( ppStrand, 1.8 ) : 1.0 );
	  reflectedLight.directDiffuse *= inside ? vec3( ao * 0.8 ) : eye ? ( 0.35 + 0.65 * ao ) * vec3( 0.86, 0.80, 0.76 ) : vec3( 1.0 ); reflectedLight.directSpecular *= ( inside ? ao * 0.7 : 1.0 );${hair || style.merged ? '\n\t  if ( ppKind > 6.5 ) { reflectedLight.indirectSpecular *= 0.06; reflectedLight.directSpecular *= 0.1; reflectedLight.directDiffuse *= 0.35; reflectedLight.indirectDiffuse *= 0.5; }' : ''} }`);   // the last one: lashes are single hairs, a card of them must not shine like paper against the light
  return s;
}

const shared = { uPPhase: { value: 0 }, uPSnow: { value: -1 }, uPFold: { value: Array.from({ length: 6 }, () => new THREE.Vector4(0, 0, 0, 1)) } };
/** The umbrella of the kit in the hand it was made for: the middle of the grip, the way its shaft points and one of its ribs, as the mesh has them, and how long the open shaft is. */
export interface Rod { grip: Float32Array; up: Float32Array; rib: Float32Array; length: number }
export function setRod(woman: boolean, r: Rod): void { const u = shared.uPFold.value, o = woman ? 3 : 0; u[o].set(r.grip[0], r.grip[1], r.grip[2], r.length); u[o + 1].set(r.up[0], r.up[1], r.up[2], 0); u[o + 2].set(r.rib[0], r.rib[1], r.rib[2], 0); }
/** For `DrawList.push`: an umbrella that is open (1) … closed (0), and how much of it has come out of the pocket. */
export const furled = (woman: boolean, open: number, out = 1): number => { const k = out < 1 ? 63 - Math.round(15 * Math.max(0, out)) : Math.round(47 * (1 - Math.min(1, Math.max(0, open)))); return k ? k + (woman ? 64 : 0) : 0; };
/** Once a frame. */
export const nextFrame = (dt: number, snowfall: number): void => {
  shared.uPPhase.value = (shared.uPPhase.value + 0.61803399) % 1;
  // Flakes stay on hair and shoulders as long as more of them come: white within half a minute, and brushed off or melted a minute after the last one, however long the ground stays white.
  const s = shared.uPSnow, to = snowfall > 0.02 ? 0.35 + 0.65 * snowfall : 0; s.value = s.value < 0 ? to : s.value + Math.max(-dt / 60, Math.min(dt / 35, to - s.value));
};

/** The texture arrays one group of people shares. */
export class PeopleTextures {
  readonly color: LayerTexture; readonly normal: LayerTexture; readonly data: LayerTexture; readonly hair: LayerTexture;
  constructor(renderer: THREE.WebGLRenderer, tc: Transcoder, o: { color: number; normal: number; data: number; hair: number; layers: number; hairLayers: number; anisotropy: number }) {
    this.color = new LayerTexture(renderer, tc, 'rgb', o.color, o.layers, true, o.anisotropy); this.normal = new LayerTexture(renderer, tc, 'xy', o.normal, o.layers, false, Math.min(4, o.anisotropy));
    this.data = new LayerTexture(renderer, tc, 'xy', o.data, o.layers, false, 2); this.hair = new LayerTexture(renderer, tc, 'rgba', o.hair, Math.max(1, o.hairLayers), true, Math.min(4, o.anisotropy));
  }
  dispose(): void { this.color.dispose(); this.normal.dispose(); this.data.dispose(); this.hair.dispose(); }
}

function uniformsOf(t: PeopleTextures, pool: MeshPool, pose: THREE.Texture): Record<string, { value: unknown }> {
  return { ...shared, uPMesh: { value: pool.texture }, uPBase: { value: pool.base }, uPFace: { value: pool.face }, uPColor: { value: t.color.texture }, uPNormal: { value: t.normal.texture }, uPData: { value: t.data.texture }, uPHair: { value: t.hair.texture }, uPose: { value: pose } };
}

export interface PeopleMaterials { opaque: THREE.MeshStandardMaterial; cards: THREE.MeshStandardMaterial; opaqueDepth: THREE.MeshDepthMaterial; cardsDepth: THREE.MeshDepthMaterial; /** The style is another one now. */ restyle(): void; dispose(): void }
export function makeMaterials(tc: Transcoder, t: PeopleTextures, pool: MeshPool, pose: THREE.Texture, style: Style): PeopleMaterials {
  const u = uniformsOf(t, pool, pose), xy = tc.xySwizzle, how = (): string => (style.merged ? 'm' : '') + (style.relief ? 'r' : '') + (style.tress ? 't' : '');
  const opaque = new THREE.MeshStandardMaterial({ roughness: 0.8 }); opaque.name = 'people'; opaque.userData.em = { wet: 0.7, snow: 0 };
  opaque.onBeforeCompile = (s) => { injectCore(s, opaque); Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); s.fragmentShader = fragment(s.fragmentShader, xy, false, style); }; const k0 = opaque.customProgramCacheKey.bind(opaque); opaque.customProgramCacheKey = () => 'people-opaque' + xy + how() + k0().slice(-8);
  // Coverage must not reach the alpha channel of the picture: the temporal filter reads it as "moving, forget the past".
  const cards = new THREE.MeshStandardMaterial({ roughness: 0.5, side: THREE.DoubleSide, alphaTest: 0.42, alphaToCoverage: !style.merged, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.ZeroFactor, blendSrcAlpha: THREE.ZeroFactor, blendDstAlpha: THREE.OneFactor }); cards.name = 'people-hair'; cards.userData.em = { wet: 0.7, snow: 0 };
  cards.onBeforeCompile = (s) => { injectCore(s, cards); Object.assign(s.uniforms, u); s.vertexShader = vertex(s.vertexShader); s.fragmentShader = '#define PP_HAIR\n' + fragment(s.fragmentShader, xy, true, style); }; const k1 = cards.customProgramCacheKey.bind(cards); cards.customProgramCacheKey = () => 'people-hair' + k1().slice(-8);
  const cut = (src: string, test: string): string => src.replace('#include <map_pars_fragment>', FRAG_PARS).replace('#include <map_fragment>', test), opaqueDepth = new THREE.MeshDepthMaterial(); opaqueDepth.name = 'people-depth';
  opaqueDepth.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.vertexShader = '#define PP_SHADOW\n' + (style.merged && style.tress ? '#define PP_STRANDS\n' : '') + vertex(s.vertexShader); if (style.merged && style.tress) s.fragmentShader = cut(s.fragmentShader, 'if ( ( vPLayer.y == 6.0 || vPLayer.y == 7.0 ) && texture( uPHair, vec3( vPp.xy, vPLayer.x ) ).a < 0.5 ) discard;'); }; opaqueDepth.customProgramCacheKey = () => 'people-depth' + (style.merged && style.tress ? 't' : '');
  const cardsDepth = new THREE.MeshDepthMaterial({ side: THREE.DoubleSide, alphaTest: 0.5 }); cardsDepth.name = 'people-hair-depth';
  cardsDepth.onBeforeCompile = (s) => { Object.assign(s.uniforms, u); s.vertexShader = '#define PP_SHADOW\n#define PP_STRANDS\n' + vertex(s.vertexShader); s.fragmentShader = cut(s.fragmentShader, 'diffuseColor.a = texture( uPHair, vec3( vPp.xy, vPLayer.x ) ).a;'); }; cardsDepth.customProgramCacheKey = () => 'people-hair-depth';
  return { opaque, cards, opaqueDepth, cardsDepth, restyle() { cards.alphaToCoverage = !style.merged; for (const m of [opaque, cards, opaqueDepth, cardsDepth]) m.needsUpdate = true; }, dispose() { opaque.dispose(); cards.dispose(); opaqueDepth.dispose(); cardsDepth.dispose(); } };
}

// --- geometry pool ---------------------------------------------------------------------------------------------------------------------------

export interface MeshSlot { lods: LodRange[]; parts: Record<string, LodRange[]>; vertices: number; /** Radians the jaw turns in every shape of the face; none: this mesh has no face to move. */ jaw?: readonly number[] }
/** A stretch of the store that belongs to one mesh; it can be filled again with another one of at most the same size. */
export interface Room { v: number; i: number; vertices: number; indices: number }
const up = (n: number, to: number): number => Math.ceil(n / to) * to;
/** Vertices and indices a store needs for meshes of these sizes. */
export const spaceFor = (l: readonly (readonly [number, number])[]): [number, number] => l.reduce<[number, number]>((a, m) => [a[0] + up(m[0], ROW * 2), a[1] + up(m[1], ROW * 4)], [0, 0]);

/**
 * All meshes of a group of people in one texture, filled as they arrive.  Three parts: vertices (one texel each: position, occlusion and material, normal, uv),
 * bones and weights (two vertices to a texel), triangles (four indices to a texel).  Every mesh starts a new row, so nothing has to be kept in main memory.
 * A store of near versions has a fourth: faces, three texels for each vertex that moves.  Its meshes lie in rooms of one size, one after the other.
 */
export class MeshPool {
  /** No buffers at all: the shader makes the vertices. */ readonly geometry = new THREE.BufferGeometry(); readonly base: THREE.Vector2; /** Where the faces begin, first vertex of the first room with one, size of the rooms (0: no faces), vertices set aside for each face. */ readonly face: THREE.Vector4; private rows: RowTexture; private v = 0; private i = 0; private maxV: number; private maxI: number;
  constructor(renderer: THREE.WebGLRenderer, maxVertices: number, maxIndices: number, /** Rooms for meshes with a face. */ private many = 0, most = 0) {
    const V = (this.maxV = up(maxVertices, ROW * 2)), I = (this.maxI = up(maxIndices, ROW * 4)), F = up(most, ROW); this.base = new THREE.Vector2(V, V * 1.5); this.face = new THREE.Vector4(V * 1.5 + I / 4, 0, 0, F); this.rows = new RowTexture(renderer, ROW, (V * 1.5 + I / 4 + this.many * F * 3) / ROW); this.geometry.setAttribute('normal', new THREE.BufferAttribute(new Float32Array(3), 3)); this.geometry.setDrawRange(0, 3);   // never read; without it three.js would shade flat
    this.geometry.boundingSphere = new THREE.Sphere(new THREE.Vector3(), 1e9);
  }
  get texture(): THREE.Texture { return this.rows.texture; }
  /** Set space aside; null when the store is full. */
  reserve(vertices: number, indices: number): Room | null { const V = up(vertices, ROW * 2), I = up(indices, ROW * 4); if (this.v + V > this.maxV || this.i + I > this.maxI) return null; const r = { v: this.v, i: this.i, vertices: V, indices: I }; this.v += V; this.i += I; return r; }
  /** The first of the rooms whose meshes have faces. */
  faces(r: Room): void { this.face.y = r.v; this.face.z = r.vertices; }
  /** Fills a room in steps of well under a millisecond, to be run in order, one a frame if there is time. null: too big for it. `quarter`: which fourth of its layer holds the small picture for the distance. */
  fill(r: Room, m: MeshData, quarter = 0): { steps: (() => void)[]; slot: MeshSlot } | null {
    const n = m.vertices, l = m.index.length, T = this.rows; if (n > r.vertices || l > r.indices) return null; const steps = [
      (): void => { const a = new Uint16Array(up(n, ROW) * 8), P = m.position, N = new Uint16Array(m.normal.buffer, m.normal.byteOffset, n * 2), U = m.uv; for (let k = 0, o = 0, p = 0, q = 0; k < n; k++, o += 8, p += 4, q += 2) { a[o] = P[p]; a[o + 1] = P[p + 1]; a[o + 2] = P[p + 2]; a[o + 3] = P[p + 3]; a[o + 4] = N[q]; a[o + 5] = N[q + 1]; a[o + 6] = U[q]; a[o + 7] = U[q + 1]; } if (m.far) for (let k = m.far[0], o = k * 8, e = k + m.far[1]; k < e; k++, o += 8) { a[o + 6] = (a[o + 6] >> 1) + (quarter & 1) * 32768; a[o + 7] = (a[o + 7] >> 1) + (quarter >> 1) * 32768; } T.write(r.v / ROW, a.length / (ROW * 8), new Uint32Array(a.buffer)); },
      (): void => { const b = new Uint32Array(up(n, ROW * 2) * 2), J = new Uint32Array(m.joints.buffer, m.joints.byteOffset, n), W = new Uint32Array(m.weights.buffer, m.weights.byteOffset, n); for (let k = 0; k < n; k++) { b[k * 2] = J[k]; b[k * 2 + 1] = W[k]; } T.write(this.base.x / ROW + r.v / (ROW * 2), b.length / (ROW * 4), b); },
      (): void => { const ix = new Uint32Array(up(l, ROW * 4)), I = m.index; for (let k = 0; k < l; k++) ix[k] = I[k] + r.v; T.write(this.base.y / ROW + r.i / (ROW * 4), ix.length / (ROW * 4), ix); }];
    const f = m.face, G = this.face, who = G.z ? (r.v - G.y) / G.z : -1, own = who >= 0 && who < this.many, still = !f || !own || f.vertices > G.w; if (own) steps.push((): void => { const b = new Uint8Array(G.w * FACE_BYTES); if (!still) b.set(f.data.subarray(0, f.vertices * FACE_BYTES)); T.write((G.x + who * G.w * 3) / ROW, (G.w * 3) / ROW, new Uint32Array(b.buffer)); });
    const move = (q: LodRange): LodRange => ({ opaque: [r.i + q.opaque[0], q.opaque[1]], cards: [r.i + q.cards[0], q.cards[1]] }); return { steps, slot: { vertices: n, jaw: still ? undefined : f.jaw, lods: m.lods.map(move), parts: Object.fromEntries(Object.entries(m.parts).map(([k, v]) => [k, v.map(move)])) } };
  }
  /** Room and mesh at once, behind the start page. */
  add(m: MeshData): MeshSlot | null { const r = this.reserve(m.vertices, m.index.length); if (r && m.face && this.face.w && !this.face.z) this.faces(r); const f = r && this.fill(r, m); if (!f) return null; for (const s of f.steps) s(); return f.slot; }
  dispose(): void { this.geometry.dispose(); this.rows.dispose(); }
}

/** How much of a body dissolves when its middle is `d` metres from the lens: nothing from 0.88 m on, all of it at 0.42 m. */
export const melt = (d: number): number => { const t = Math.min(1, Math.max(0, (0.88 - d) / 0.46)); return t * t * (3 - 2 * t); };

// --- draw lists --------------------------------------------------------------------------------------------------------------------------------

/** What one pass draws: pieces of at most 32 triangles, each with its person, texture layer and how faded it is. Lists that are filled in the same order every time hardly ever change, and only what has changed is sent to the card. */
export class DrawList {
  readonly starts = new Int32Array(1); readonly counts = new Int32Array(1); /** Pieces. */ count = 0; triangles = 0; private t: Uint32Array; private rows: RowTexture; /** First and last piece that is not on the card yet. */ private lo = 1e9; private hi = -1;
  /** `triangles`: about as many as will ever be drawn at once. */
  constructor(renderer: THREE.WebGLRenderer, triangles: number) { const h = Math.max(1, Math.ceil((triangles * 1.25 * 3) / PIECE / TABLE)); this.t = new Uint32Array(TABLE * h * 4); this.rows = new RowTexture(renderer, TABLE, h); }
  get table(): THREE.Texture { return this.rows.texture; } get max(): number { return this.t.length >> 2; }
  reset(): void { this.count = 0; this.triangles = 0; }
  /** `gone`: 0 solid … 1 not there. `own`: for a thing 1 + its first texel in the row. `back`: turned inside out. `fold`: an umbrella that is not open (`furled`). */
  push(range: [number, number], pose: number, layer: number, gone = 0, own = 0, back = 0, fold = 0): void {
    const t = this.t, who = pose | (layer << 16), faded = (Math.round(gone * 255) << 16) | (back << 24) | (fold << 25); let at = range[0], left = range[1]; if (this.count + Math.ceil(left / PIECE) > this.max) return; this.triangles += left / 3;
    for (; left > 0; at += PIECE, left -= PIECE) {
      const i = this.count++, o = i * 4, n = ((left < PIECE ? left : PIECE) | faded) >>> 0; if (t[o] === at && t[o + 1] === who && t[o + 2] === n && t[o + 3] === own) continue;
      t[o] = at; t[o + 1] = who; t[o + 2] = n; t[o + 3] = own; if (i < this.lo) this.lo = i; this.hi = i > this.hi ? i : this.hi;
    }
  }
  /** Strands of hair together with everything else: seen from both sides. */
  cards(range: [number, number], pose: number, layer: number, gone = 0): void { if (!range[1]) return; this.push(range, pose, layer, gone); this.push(range, pose, layer, gone, 0, 1); }
  commit(): void {
    this.counts[0] = this.count * PIECE; if (this.hi < 0) return;
    const a = Math.floor(this.lo / TABLE), b = Math.floor(this.hi / TABLE) + 1; this.lo = 1e9; this.hi = -1; this.rows.write(a, b - a, this.t.subarray(a * TABLE * 4, b * TABLE * 4));
  }
  dispose(): void { this.rows.dispose(); }
}

const dummy = new THREE.DataTexture(new Float32Array(16), 2, 2, THREE.RGBAFormat, THREE.FloatType); dummy.needsUpdate = true;

/** A mesh that shows a DrawList. For three.js it is a batched mesh with one entry: those may bring a table of their own to every pass. */
export class PeopleMesh extends THREE.Mesh {
  readonly isBatchedMesh = true; _multiDrawStarts!: Int32Array; _multiDrawCounts!: Int32Array; _multiDrawCount = 0; _matricesTexture: THREE.Texture = dummy; _indirectTexture!: THREE.Texture; _colorsTexture = null;
  constructor(pool: MeshPool, material: THREE.Material, depth: THREE.Material, list: DrawList) {
    super(pool.geometry, material); this.customDepthMaterial = depth; this.frustumCulled = false; this.use(list); this.raycast = () => {};
  }
  use(l: DrawList): void { this._multiDrawStarts = l.starts; this._multiDrawCounts = l.counts; this._multiDrawCount = l.count ? 1 : 0; this._indirectTexture = l.table; }
}

/** Cloth is never as pure as a screen colour: in linear light the weakest channel of a dyed fabric still returns a good part of the strongest, dark dyes most of all. */
export function fabric(c: THREE.Color): THREE.Color {
  const hi = Math.max(c.r, c.g, c.b), lo = Math.min(c.r, c.g, c.b), q = THREE.MathUtils.lerp(0.46, 0.2, THREE.MathUtils.smoothstep(hi, 0.02, 0.4)), l = 0.2126 * c.r + 0.7152 * c.g + 0.0722 * c.b; if (lo >= q * hi || hi <= 0) return c;
  const k = Math.min(1, (q * hi - lo) / Math.max(1e-6, l - lo + (hi - l) * q)); return c.setRGB(c.r + (l - c.r) * k, c.g + (l - c.g) * k, c.b + (l - c.b) * k, THREE.LinearSRGBColorSpace);
}

/** Clothing colours of one person inside a pose row: colour and 1 / mean brightness of the texture it replaces (0 = leave as painted). */
export function setTint(row: Float32Array, offset: number, slot: number, c: THREE.Color | null, gain: number): void {
  const o = offset + (BONE_COUNT + slot) * 4; row[o] = c ? c.r : 0; row[o + 1] = c ? c.g : 0; row[o + 2] = c ? c.b : 0; row[o + 3] = c ? gain : 0;
}
