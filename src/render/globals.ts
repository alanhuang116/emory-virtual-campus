import * as THREE from 'three';
import { slim } from '../core/slim.ts';

/** Shadow-only geometry: invisible to the player camera, drawn into the far shadow cascades instead of the detailed mesh. */
export const LAYER_SHADOW_PROXY = 9;
/** Shadow-only geometry that moves. Whatever moves and casts a shadow also has `userData.moves = true` on its mesh: small devices keep the shadows of standing things and draw only the moving ones again and again. */
export const LAYER_SHADOW_MOVING = 10;
/** Count `still` up when standing casters near the visitor have changed although he did not move: a finer model arrived, something was hidden. */
export const CAST = { still: 0 };

function solid(r: number, g: number, b: number, a = 255): THREE.DataTexture {
  const t = new THREE.DataTexture(new Uint8Array([r, g, b, a]), 1, 1); t.needsUpdate = true; return t;
}
export const openSky = new THREE.Data3DTexture(new Uint8Array([128, 255, 128, 128]), 1, 1, 1);
openSky.format = THREE.RGBAFormat; openSky.minFilter = openSky.magFilter = THREE.LinearFilter; openSky.needsUpdate = true; slim(openSky);

/**
 * One set of uniform objects shared by every material in the game.  Assign to `.value`; never replace the objects.
 * Radiometric scale: sun illuminance at noon on a clear day ≈ 5, so a white diffuse wall lands near 1.5 before exposure.
 */
export const G = {
  uEmTime: { value: 0 },
  /** xz = unit direction the wind blows toward, z = mean strength 0–1, w = gustiness 0–1. Packed as (dirX, dirZ, strength, gust). */
  uEmWind: { value: new THREE.Vector4(0.8, 0.6, 0.25, 0.4) },
  /** x wetness, y puddles, z snow cover, w rain intensity; all 0–1. */
  uEmWeather: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Weights for spring, summer, autumn, winter; sum 1. */
  uEmSeason: { value: new THREE.Vector4(0, 1, 0, 0) },
  /** Toward the shadow-casting light, and its colour × intensity as seen at ground level. */
  uEmSunDir: { value: new THREE.Vector3(0.4, 0.8, 0.3).normalize() },
  uEmSunColor: { value: new THREE.Color(5, 4.8, 4.4) },
  /** 0 day … 1 night: lamps, windows. */
  uEmNight: { value: 0 },
  /** Sky radiance (upper hemisphere only, lower = 0) as 9 SH coefficients in three's LightProbe convention. */
  uEmSH: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) },
  /** rgb = sqrt of the mean albedo around a point, a = ground height for the visibility volume. World rectangle in uEmBounceBox (minX, minZ, 1/sizeX, 1/sizeZ). */
  uEmBounceTex: { value: solid(118, 126, 98) as THREE.Texture },
  uEmBounceBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Baked sky visibility over the rectangle uEmBounceBox, layers following the ground (see emVisCoeffs and tools/geo/build_light.py). */
  uEmVisTex: { value: openSky as THREE.Data3DTexture },
  /** ground offset, ground scale (for uEmBounceTex.a), 1/log2(1+hMax/h0), 1 when a baked volume is loaded. */
  uEmVisGround: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Sun and shade of the whole campus, computed on the graphics card (sunMap.ts), in the box uEmBounceBox. On: x 1 when there is a map, y how far in front of a wall it is read, in metres; z, w where a shadow map begins and ends to pass into the next, in widths of it from the visitor. */
  uEmSunMap: { value: solid(255, 0, 255, 255) as THREE.Texture },
  uEmSunMapOn: { value: new THREE.Vector4(0, 1.5, 0.39, 0.485) },
  /** Where the visitor stands in the two nearest shadow maps: round this point the next one takes over. */
  uEmNear: { value: new THREE.Vector4(0.5, 0.5, 0.5, 0.5) },
  /** Shadows of everything that moves near the visitor, only on small devices, where the other shadow maps are kept for a while. */
  uEmMovers: { value: null as THREE.Texture | null },
  uEmMoversXf: { value: new THREE.Matrix4() },
  /** Cloud transmittance seen by the sun, tiled. (1/tileMetres, offsetX, offsetZ, strength). */
  uEmCloudTex: { value: solid(255, 255, 255) as THREE.Texture },
  uEmCloudXf: { value: new THREE.Vector4(1 / 2400, 0, 0, 0) },
  /** Height fog: density at base height, falloff per metre, base height, sun-lobe strength. */
  uEmFog: { value: new THREE.Vector4(0.00035, 0.012, 0, 1) },
  uEmFogColor: { value: new THREE.Color(0.55, 0.68, 0.85) },
  uEmFogSun: { value: new THREE.Color(1.0, 0.85, 0.6) },
  /** Baked lamp light on the ground plane: r = sqrt(irradiance), 0–1. Same box convention as uEmBounceBox. */
  uEmLampTex: { value: solid(0, 0, 0) as THREE.Texture },
  uEmLampBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  uEmLampColor: { value: new THREE.Color(1.0, 0.72, 0.42) },
  /** World to the unit box (±1) around what travels with the lens: the visitor, a bicycle, the cabin somebody sits in. The default holds nothing. */
  uEmCarried: { value: new THREE.Matrix4().set(0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 2, 0, 0, 0, 1) },
  /** 1: no rain falls inside that box. */
  uEmDry: { value: 0 },
  /** The lens through which the lit scene is drawn at this moment (share.ts sets them): world to eye, eye to picture, its place. */
  uEmView: { value: new THREE.Matrix4() }, uEmProj: { value: new THREE.Matrix4() }, uEmEye: { value: new THREE.Vector3() },
  /** World to place in each shadow map round the visitor; and for each: bias, how far along the normal a point is lifted, texels along an edge. */
  uEmCascade: { value: [new THREE.Matrix4(), new THREE.Matrix4(), new THREE.Matrix4()] }, uEmCascadeFit: { value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()] },
  // What follows is worked out from the values above whenever they are sent (derive), so that no program does it again for every pixel: the time a graphics system needs to prepare a program grows with every instruction. Nobody sets these.
  /** x - density of the haze at the height of the lens, y - half its falloff per metre. */
  uEmHaze: { value: new THREE.Vector4() },
  /** Place in the picture of the clouds for a point at the origin, and how it moves with the height of the point. */
  uEmCloudAt: { value: new THREE.Vector4() },
  /** Slope and start of the ramp with which one shadow map passes into the next, and of the ramp of emOpen. The baked sky knows the trees with their leaves only; in winter, when they are bare, less of it is enough for rain and snow to come through. */
  uEmRimAt: { value: new THREE.Vector4() },
  /** Lamp light now; radiance / albedo of open ground in the sun and under the sky. */
  uEmLampNow: { value: new THREE.Vector3() }, uEmGroundSun: { value: new THREE.Vector3() }, uEmGroundSky: { value: new THREE.Vector3() },
  /** uEmSH with the factors of the cosine lobe in it, see emSkyIrradiance. */
  uEmSky: { value: Array.from({ length: 9 }, () => new THREE.Vector3()) },
} satisfies Record<string, { value: unknown }>;

export type GlobalUniforms = typeof G;

/**
 * The shared values lie in one uniform buffer that every program reads (share.ts fills it once in a frame); as uniforms of their own they had to be set again for each of 40 to 80 programs.
 * std140: a vec3 is followed by a single number. In shaders they keep their names; nobody may declare one of them again. The textures of `G` stay ordinary uniforms.
 */
const BLOCK: readonly (readonly [name: keyof typeof G, type: 'mat4' | 'vec4' | 'vec3' | 'float' | 'vec3[9]' | 'mat4[3]' | 'vec4[3]'])[] = [
  ['uEmView', 'mat4'], ['uEmProj', 'mat4'], ['uEmCascade', 'mat4[3]'], ['uEmCascadeFit', 'vec4[3]'], ['uEmCarried', 'mat4'], ['uEmMoversXf', 'mat4'], ['uEmWind', 'vec4'], ['uEmWeather', 'vec4'], ['uEmSeason', 'vec4'], ['uEmBounceBox', 'vec4'], ['uEmVisGround', 'vec4'], ['uEmSunMapOn', 'vec4'], ['uEmNear', 'vec4'], ['uEmCloudXf', 'vec4'], ['uEmFog', 'vec4'], ['uEmLampBox', 'vec4'], ['uEmHaze', 'vec4'], ['uEmCloudAt', 'vec4'], ['uEmRimAt', 'vec4'],
  ['uEmSunDir', 'vec3'], ['uEmTime', 'float'], ['uEmSunColor', 'vec3'], ['uEmNight', 'float'], ['uEmFogColor', 'vec3'], ['uEmDry', 'float'], ['uEmFogSun', 'vec3'], ['uEmLampColor', 'vec3'], ['uEmEye', 'vec3'], ['uEmSH', 'vec3[9]'], ['uEmSky', 'vec3[9]'], ['uEmLampNow', 'vec3'], ['uEmGroundSun', 'vec3'], ['uEmGroundSky', 'vec3'],
];
/** The block alone, for shaders that need a value but none of the functions. */
export const EM_SHARED = `
#ifndef EM_SHARED_INCLUDED
#define EM_SHARED_INCLUDED
layout( std140 ) uniform EmShared {
${BLOCK.map(([name, type]) => { const [kind, n] = type.split(/[[\]]/); return `	highp ${kind} ${name}${n ? `[ ${n} ]` : ''};`; }).join('\n')}
};
#endif
`;
/**
 * For shaders drawn with the visitor's lens only, never into a shadow map or a flat picture: three.js then need not set the lens for every program. Goes after EM_SHARED or EM_PARS, before the first use.
 * EM_LENS_VERTEX is for vertex shaders and also covers modelViewMatrix and normalMatrix.
 */
export const EM_LENS = '#define viewMatrix uEmView\n#define projectionMatrix uEmProj\n#define cameraPosition uEmEye\n';
export const EM_LENS_VERTEX = `${EM_LENS}#define modelViewMatrix ( uEmView * modelMatrix )\n#define normalMatrix ( mat3( uEmView ) * mat3( modelMatrix ) )\n`;
const PLACES: [at: number, type: string, u: { value: unknown }][] = []; let end = 0;
for (const [name, type] of BLOCK) { if (type !== 'float') end = Math.ceil(end / 4) * 4; PLACES.push([end, type, G[name]]); end += { mat4: 16, vec4: 4, vec3: 3, float: 1, 'vec3[9]': 36, 'mat4[3]': 48, 'vec4[3]': 12 }[type]; Object.defineProperty(G, name, { enumerable: false }); } // `{ ...G }` hands on the textures only
/** Size of the block in numbers of four bytes. */
export const SHARED_SIZE = Math.ceil(end / 4) * 4;
const COSINE = [0.886227, 1.023328, 1.023328, 1.023328, 0.858086, 0.858086, 0.743125, 0.858086, 0.429043], wrap = (x: number): number => x - Math.floor(x);
function derive(): void {
  const fog = G.uEmFog.value, sun = G.uEmSunDir.value, c = G.uEmCloudXf.value, sx = (-sun.x / Math.max(sun.y, 0.12)) * c.x, sz = (-sun.z / Math.max(sun.y, 0.12)) * c.x, on = G.uEmSunMapOn.value, k = 1 / (on.w - on.z), sh = G.uEmSH.value, sky = G.uEmSky.value, up = Math.max(sun.y, 0) / Math.PI, light = G.uEmSunColor.value, lamp = G.uEmLampColor.value, night = G.uEmNight.value;
  G.uEmHaze.value.set(-fog.x * Math.exp(Math.min(Math.max(-(G.uEmEye.value.y - fog.z) * fog.y, -8), 4)), -0.5 * fog.y, 0, 0); G.uEmCloudAt.value.set(wrap(c.y - 900 * sx), wrap(c.z - 900 * sz), sx, sz);
  const bare = G.uEmSeason.value.w, low = 0.25 - 0.07 * bare, high = 0.8 - 0.3 * bare, m = 1.25 / (high - low); G.uEmRimAt.value.set(k, -on.z * k, m, 0.5 - 0.5 * m * (low + high));
  G.uEmLampNow.value.set(lamp.r * night, lamp.g * night, lamp.b * night); G.uEmGroundSun.value.set(light.r * up, light.g * up, light.b * up);
  for (let i = 0; i < 9; i++) sky[i].copy(sh[i]).multiplyScalar(COSINE[i]); sky[0].addScaledVector(sh[6], -0.247708); const g = G.uEmGroundSky.value.copy(sky[0]).add(sky[1]).sub(sky[8]); g.set(Math.max(g.x, 0) / Math.PI, Math.max(g.y, 0) / Math.PI, Math.max(g.z, 0) / Math.PI);
}
/** Writes the values into `d` the way the block wants them. */
export function packShared(d: Float32Array): void {
  derive();
  for (const [at, type, u] of PLACES) {
    if (type === 'float') d[at] = u.value as number; else if (type === 'mat4') d.set((u.value as THREE.Matrix4).elements, at);
    else if (type === 'mat4[3]') for (let i = 0; i < 3; i++) d.set((u.value as THREE.Matrix4[])[i].elements, at + i * 16); else if (type === 'vec4[3]') for (let i = 0; i < 3; i++) (u.value as THREE.Vector4[])[i].toArray(d, at + i * 4);
    else if (type === 'vec3[9]') for (let i = 0; i < 9; i++) { const v = (u.value as THREE.Vector3[])[i], k = at + i * 4; d[k] = v.x; d[k + 1] = v.y; d[k + 2] = v.z; }
    else if ((u.value as THREE.Color).isColor) { const c = u.value as THREE.Color; d[at] = c.r; d[at + 1] = c.g; d[at + 2] = c.b; } else { const v = u.value as THREE.Vector4; d[at] = v.x; d[at + 1] = v.y; d[at + 2] = v.z; if (type === 'vec4') d[at + 3] = v.w; }
  }
}

/** Shared values, shared textures and helper functions. Include this in any hand-written ShaderMaterial and spread `G` into its uniforms (that brings the textures). */
export const EM_PARS = /* glsl */ `
#ifndef EM_PARS_INCLUDED
#define EM_PARS_INCLUDED
#define EM_SUN_MAP
${EM_SHARED}
uniform sampler2D uEmBounceTex, uEmCloudTex, uEmSunMap, uEmLampTex; uniform highp sampler3D uEmVisTex;

float emHash12( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * 0.1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
float emNoise( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3.0 - 2.0 * f );
	return mix( mix( emHash12( i ), emHash12( i + vec2( 1, 0 ) ), f.x ), mix( emHash12( i + vec2( 0, 1 ) ), emHash12( i + vec2( 1, 1 ) ), f.x ), f.y ); }

/** Cosine-weighted sky visibility: V(n) = x + dot( yzw, n ). Open field = 0.5 + 0.5 n.y. Call it before the bounce and lamp functions below. */
vec4 emEnv = vec4( 0.46, 0.49, 0.38, 0.0 ); float emHeight = 0.0, emShade = 1.0; // surroundings, height above ground and cloud shadow of the last point asked about
vec4 emVisCoeffs( vec3 wp ) { // towards its rim the volume itself passes into open sky (bakedLight.ts), and beyond it the last texel counts
	vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw; emEnv = textureLod( uEmBounceTex, q, 0.0 ); emHeight = max( wp.y - emEnv.a * uEmVisGround.y - uEmVisGround.x, 0.0 );
	return textureLod( uEmVisTex, vec3( q, log2( 1.0 + emHeight / 6.0 ) * ( uEmVisGround.z * 11.0 / 12.0 ) + 0.5 / 12.0 ), 0.0 ).argb - vec4( 0.0, vec3( 128.0 / 255.0 ) );
}
float emVis( vec4 c, vec3 n ) { return clamp( c.x + dot( c.yzw, n ), 0.0, 1.0 ); }
/** How exposed a point is to falling rain or snow, 0 sheltered … 1 open. */
float emOpen( vec4 c ) { return clamp( ( c.x + c.z ) * uEmRimAt.z + uEmRimAt.w, 0.0, 1.0 ); }

vec3 emSkyIrradiance( vec3 n ) {
	return max( uEmSky[ 0 ] + n.y * ( uEmSky[ 1 ] + uEmSky[ 4 ] * n.x + uEmSky[ 5 ] * n.z - uEmSky[ 8 ] * n.y ) + n.z * ( uEmSky[ 2 ] + uEmSky[ 6 ] * n.z + uEmSky[ 7 ] * n.x ) + n.x * ( uEmSky[ 3 ] + uEmSky[ 8 ] * n.x ), 0.0 );
}
vec3 emBounceAlbedo( vec3 wp ) { return mix( emEnv.rgb * emEnv.rgb, vec3( 0.70, 0.72, 0.76 ), 0.7 * uEmWeather.z ); }
/** Radiance leaving the surroundings that hide the sky at this point (sunlit ground, walls). */
vec3 emBounceRadiance( vec3 wp, vec4 c ) {
	float open = clamp( c.x + c.z, 0.0, 1.0 ); return emBounceAlbedo( wp ) * ( uEmGroundSun * ( emShade * open * ( 0.25 + 0.55 * open ) ) + uEmGroundSky * ( 0.25 + 0.75 * open ) );
}
/** Diffuse irradiance from sky + surroundings for world normal n. Multiply by albedo / PI. */
vec3 emAmbientIrradiance( vec3 wp, vec3 n, vec4 c ) {
	float v = emVis( c, n ), vo = 0.5 + 0.5 * n.y;
	return emSkyIrradiance( n ) * clamp( v / max( vo, 0.08 ), 0.0, 1.15 ) + emBounceRadiance( wp, c ) * 3.14159 * ( 1.0 - v );
}
vec3 emLampIrradiance( vec3 wp ) { float l = textureLod( uEmLampTex, ( wp.xz - uEmLampBox.xy ) * uEmLampBox.zw, 0.0 ).r; return uEmLampNow * ( l * l * exp( min( 0.9 - 0.3 * emHeight, 0.0 ) ) ); }
/** Share of the sun that the clouds 900 m above let through. */
float emCloudShadow( vec3 wp ) { return emShade = mix( 1.0, textureLod( uEmCloudTex, wp.xz * uEmCloudXf.x + wp.y * uEmCloudAt.zw + uEmCloudAt.xy, 0.0 ).r, uEmCloudXf.w ); }
/** Share of the sun that reaches a point with the normal n, as the map of the whole campus knows it: buildings, hills and crowns, softly. For what lies beyond the shadow maps round the visitor; also for vertex shaders. */
float emSunFar( vec3 wp, vec3 n ) {
	vec2 q = ( wp.xz + n.xz * uEmSunMapOn.y - uEmBounceBox.xy ) * uEmBounceBox.zw; vec4 m = textureLod( uEmSunMap, q, 0.0 ); float h = wp.y - textureLod( uEmBounceTex, q, 0.0 ).a * uEmVisGround.y - uEmVisGround.x; // sunny along its rim, and everywhere as long as nothing is known
	return mix( m.r, clamp( ( h - m.g * 64.0 ) * 0.8 + 3.7, 0.0, 1.0 ) * mix( mix( m.b, m.a, clamp( h / 9.0 - 0.7778, 0.0, 1.0 ) ), 1.0, clamp( h / 13.0 - 1.2308, 0.0, 1.0 ) ), clamp( h / 2.2 - 0.3636, 0.0, 1.0 ) );
}
/** Aerial perspective. Apply to linear HDR radiance, last. */
vec3 emAtmosphere( vec3 col, vec3 wp ) {
	vec3 v = wp - cameraPosition; float d = length( v ), x = v.y * uEmHaze.y, s = max( dot( v, uEmSunDir ) / d, 0.0 ); s *= s; s *= s; // the haze thins out with height: its sum along the way is d exp( x ) sinh( x ) / x
	return mix( uEmFogColor + uEmFogSun * ( s * 0.35 + s * s * s * 0.65 ), col, exp( uEmHaze.x * d * exp( x ) * ( 1.0 + x * x * ( 0.1667 + 0.0095 * x * x ) ) ) );
}
/** Rain darkens and polishes, snow settles on what faces up. nW is the world geometric normal; the patches of snow hang on "at": the place in the world, or for what moves the place on the thing itself. */
void emWeatherSurface( inout vec3 albedo, inout float rough, inout float metal, vec3 at, vec3 nW, vec4 vis, float wetScale, float snowScale ) {
	float open = emOpen( vis ), wet = uEmWeather.x * wetScale * ( 0.45 + 0.55 * clamp( nW.y * 1.5625 + 0.03, 0.0, 1.0 ) ) * ( 0.35 + 0.65 * open ), s = uEmWeather.z * snowScale;
	albedo *= 1.0 - 0.48 * wet * clamp( rough * 2.27 - 0.92, 0.0, 1.0 ) * ( 1.0 - metal ); rough = mix( rough, 0.22 + 0.2 * rough, wet );
	vec2 q = at.xz * 2.1; float n = 0.5 + 0.25 * ( sin( q.x + 2.0 * sin( q.y * 0.7 ) ) + sin( q.y * 1.9 + 2.0 * sin( q.x * 0.8 ) ) ), k = clamp( s * 6.6 * clamp( nW.y * 2.08 - 0.65, 0.0, 1.0 ) * open - n * ( 1.7 - s ) - 0.12, 0.0, 1.0 );
	albedo = mix( albedo, vec3( 0.86, 0.89, 0.94 ), k ); rough = mix( rough, 0.72, k ); metal *= 1.0 - k;
}
#endif
`;
