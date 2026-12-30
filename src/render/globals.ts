import * as THREE from 'three';
import { NO_GLASS } from './glasshouse.ts';
import { slim } from '../core/slim.ts';

/** Shadow-only geometry: invisible to the player camera, drawn into the far shadow cascades instead of the detailed mesh. */
export const LAYER_SHADOW_PROXY = 9;
/** Shadow-only geometry that moves. Whatever moves and casts a shadow also has `userData.moves = true` on its mesh or on what it hangs on: small devices keep the shadows of standing things and draw only the moving ones again and again. */
export const LAYER_SHADOW_MOVING = 10;
/** Does it move by itself, or hang on something that does? */
export const goes = (o: THREE.Object3D | null): boolean => { for (; o; o = o.parent) if (o.userData.moves || o.name.startsWith('avatar-')) return true; return false; };
/** What the farthest map of the sun shows as well while somebody flies: the houses themselves instead of their plain solids. From the air one sees the shadows of chimneys and machines on roofs far away. */
export const LAYER_SHADOW_ROOFS = 12;
/** Shadow-only geometry of what stands round a lamp; see src/render/lamps.ts. */
export const LAYER_SHADOW_LAMP = 11;
/** While the shadows of a lamp are drawn: which lamp it is, how many metres round it count. Whoever makes a list of casters for one lens looks here; `id` is 0 the rest of the time and changes with every map. */
export const LAMP = { id: 0, last: 0, at: new THREE.Vector3(), reach: 0 };
/** One picture that a lamp takes of its surroundings: from where, how far round it things count, tangent of half its angle, and the layers of its lens. */
export interface LampShot { at: THREE.Vector3; reach: number; tan: number; layers: THREE.Layers }
/** Lists that have to be ready before a picture begins (instances, not tables): called for the lamp whose standing things are drawn in this frame, and for each of the few whose moving things are, k counting them from 0. */
export const LAMP_LISTS: { still(l: LampShot): void; moving(l: LampShot, k: number): void }[] = [];
/** So many lamps round the visitor have a light and shadows of their own. */
export const LAMPS = 8;
/** Count `still` up when standing casters near the visitor have changed although he did not move: a finer model arrived, something was hidden. Count `comers` up when something that moves has come into the scene for good, like the crowd of another quality: the lists of moving things are made anew at once. */
export const CAST = { still: 0, comers: 0 };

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
  /** Baked light of all lamps on the ground: r = sqrt(irradiance / 2), g, b the way it comes (east, south), a how high the lamps hang. Same box convention as uEmBounceBox. */
  uEmLampTex: { value: solid(0, 0, 0) as THREE.Texture },
  uEmLampBox: { value: new THREE.Vector4(0, 0, 0, 0) },
  /** Below the ground, whose last line lies at uEmLampEnd, that map holds a page for the open top of every parking deck. Box, four decks to a vector: their middles along x in the first two, along z in the next two, then half their sizes along x and along z. At, one deck to a vector: the way from there to the page, height of the floor where a is 0, metres from there to a = 1. */
  uEmLampEnd: { value: 1 }, uEmDeckBox: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) }, uEmDeckAt: { value: Array.from({ length: 8 }, () => new THREE.Vector4()) },
  uEmLampColor: { value: new THREE.Color(1.0, 0.68, 0.36) },
  /** The lamps next to the visitor (lamps.ts). At: place, 1 / reach². Lit: how strong now, share of the light that goes upwards (+ 1: whiter light), cell of the shadow map or -1, half the width of the cell over its depth. Set: how many, 1 / texels along the edge of a cell, texels along the edge of the map. */
  uEmLampAt: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) }, uEmLampLit: { value: Array.from({ length: LAMPS }, () => new THREE.Vector4()) }, uEmLampSet: { value: new THREE.Vector4(0, 1, 1, 0) },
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
const BLOCK: readonly (readonly [name: keyof typeof G, type: 'mat4' | 'vec4' | 'vec3' | 'float' | 'vec3[9]' | 'mat4[3]' | 'vec4[3]' | 'vec4[8]'])[] = [
  ['uEmView', 'mat4'], ['uEmProj', 'mat4'], ['uEmCascade', 'mat4[3]'], ['uEmCascadeFit', 'vec4[3]'], ['uEmCarried', 'mat4'], ['uEmMoversXf', 'mat4'], ['uEmWind', 'vec4'], ['uEmWeather', 'vec4'], ['uEmSeason', 'vec4'], ['uEmBounceBox', 'vec4'], ['uEmVisGround', 'vec4'], ['uEmSunMapOn', 'vec4'], ['uEmNear', 'vec4'], ['uEmCloudXf', 'vec4'], ['uEmFog', 'vec4'], ['uEmLampBox', 'vec4'], ['uEmLampSet', 'vec4'], ['uEmLampAt', 'vec4[8]'], ['uEmLampLit', 'vec4[8]'], ['uEmDeckBox', 'vec4[8]'], ['uEmDeckAt', 'vec4[8]'], ['uEmHaze', 'vec4'], ['uEmCloudAt', 'vec4'], ['uEmRimAt', 'vec4'],
  ['uEmSunDir', 'vec3'], ['uEmTime', 'float'], ['uEmSunColor', 'vec3'], ['uEmNight', 'float'], ['uEmFogColor', 'vec3'], ['uEmDry', 'float'], ['uEmFogSun', 'vec3'], ['uEmLampColor', 'vec3'], ['uEmEye', 'vec3'], ['uEmSH', 'vec3[9]'], ['uEmSky', 'vec3[9]'], ['uEmLampNow', 'vec3'], ['uEmLampEnd', 'float'], ['uEmGroundSun', 'vec3'], ['uEmGroundSky', 'vec3'],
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
for (const [name, type] of BLOCK) { if (type !== 'float') end = Math.ceil(end / 4) * 4; PLACES.push([end, type, G[name]]); end += { mat4: 16, vec4: 4, vec3: 3, float: 1, 'vec3[9]': 36, 'mat4[3]': 48, 'vec4[3]': 12, 'vec4[8]': 32 }[type]; Object.defineProperty(G, name, { enumerable: false }); } // `{ ...G }` hands on the textures only
/** Size of the block in numbers of four bytes. */
export const SHARED_SIZE = Math.ceil(end / 4) * 4;
/** How strong the light of the lamps is beside that of the city around: a picture taken at night shows them brighter than the eye that has grown used to the dark. */
const GLOW = 1.7;
const COSINE = [0.886227, 1.023328, 1.023328, 1.023328, 0.858086, 0.858086, 0.743125, 0.858086, 0.429043], wrap = (x: number): number => x - Math.floor(x);
function derive(): void {
  const fog = G.uEmFog.value, sun = G.uEmSunDir.value, c = G.uEmCloudXf.value, sx = (-sun.x / Math.max(sun.y, 0.12)) * c.x, sz = (-sun.z / Math.max(sun.y, 0.12)) * c.x, on = G.uEmSunMapOn.value, k = 1 / (on.w - on.z), sh = G.uEmSH.value, sky = G.uEmSky.value, up = Math.max(sun.y, 0) / Math.PI, light = G.uEmSunColor.value, lamp = G.uEmLampColor.value, night = G.uEmNight.value;
  G.uEmHaze.value.set(-fog.x * Math.exp(Math.min(Math.max(-(G.uEmEye.value.y - fog.z) * fog.y, -8), 4)), -0.5 * fog.y, 0, 0); G.uEmCloudAt.value.set(wrap(c.y - 900 * sx), wrap(c.z - 900 * sz), sx, sz);
  const bare = G.uEmSeason.value.w, low = 0.25 - 0.07 * bare, high = 0.8 - 0.3 * bare, m = 1.25 / (high - low); G.uEmRimAt.value.set(k, -on.z * k, m, 0.5 - 0.5 * m * (low + high));
  G.uEmLampNow.value.set(lamp.r * night, lamp.g * night, lamp.b * night).multiplyScalar(GLOW); G.uEmGroundSun.value.set(light.r * up, light.g * up, light.b * up);
  for (let i = 0; i < 9; i++) sky[i].copy(sh[i]).multiplyScalar(COSINE[i]); sky[0].addScaledVector(sh[6], -0.247708); const g = G.uEmGroundSky.value.copy(sky[0]).add(sky[1]).sub(sky[8]); g.set(Math.max(g.x, 0) / Math.PI, Math.max(g.y, 0) / Math.PI, Math.max(g.z, 0) / Math.PI);
}
/** Writes the values into `d` the way the block wants them. */
export function packShared(d: Float32Array): void {
  derive();
  for (const [at, type, u] of PLACES) {
    if (type === 'float') d[at] = u.value as number; else if (type === 'mat4') d.set((u.value as THREE.Matrix4).elements, at);
    else if (type === 'mat4[3]') for (let i = 0; i < 3; i++) d.set((u.value as THREE.Matrix4[])[i].elements, at + i * 16); else if (type === 'vec4[3]' || type === 'vec4[8]') for (let i = 0, l = u.value as THREE.Vector4[]; i < l.length; i++) l[i].toArray(d, at + i * 4);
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
vec4 emEnv = vec4( 0.46, 0.49, 0.38, 0.0 ); float emHeight = 0.0, emFoot = 0.0, emShade = 1.0; // surroundings, height above the ground, height of that ground and cloud shadow of the last point asked about
vec4 emVisCoeffs( vec3 wp ) { // towards its rim the volume itself passes into open sky (bakedLight.ts), and beyond it the last texel counts
	vec2 q = ( wp.xz - uEmBounceBox.xy ) * uEmBounceBox.zw; emEnv = textureLod( uEmBounceTex, q, 0.0 ); emFoot = emEnv.a * uEmVisGround.y + uEmVisGround.x; emHeight = max( wp.y - emFoot, 0.0 );
	return textureLod( uEmVisTex, vec3( q, log2( 1.0 + emHeight / 6.0 ) * ( uEmVisGround.z * 11.0 / 12.0 ) + 0.5 / 12.0 ), 0.0 ).argb - vec4( 0.0, vec3( 128.0 / 255.0 ) );
}
float emVis( vec4 c, vec3 n ) { return clamp( c.x + dot( c.yzw, n ), 0.0, 1.0 ); }
/** How exposed a point is to falling rain or snow, 0 sheltered … 1 open. */
float emOpen( vec4 c ) { return clamp( ( c.x + c.z ) * uEmRimAt.z + uEmRimAt.w, 0.0, 1.0 ); }
${NO_GLASS}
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
/** The lamps of the campus as the ground sees them (tools/geo/bake_lamps.py): the vector towards their light, as long as it is strong there (y: on level ground), and how high they hang. */
vec4 emLampMap( vec2 at, float end ) { at = ( at - uEmLampBox.xy ) * uEmLampBox.zw; vec4 m = textureLod( uEmLampTex, vec2( at.x, min( at.y, end ) ), 0.0 ); vec2 g = m.gb * 2.05645 - 1.03226; float e = 2.0 * m.r * m.r, k = e * inversesqrt( max( 1.0 - dot( g, g ), 0.008 ) ); return vec4( g.x * k, e, g.y * k, m.a * 16.4516 + 0.5 ); }
vec4 emLampMap( vec2 at ) { return emLampMap( at, uEmLampEnd ); }
/** The same for something at the height y above a ground at the height foot. What is more than a metre above it and stands on the open top of a parking deck gets the light on that floor, and foot becomes the height of it. */
vec4 emLampAt( vec2 at, float y, inout float foot ) {
	vec4 a = step( abs( at.x - uEmDeckBox[ 0 ] ), uEmDeckBox[ 4 ] ) * step( abs( at.y - uEmDeckBox[ 2 ] ), uEmDeckBox[ 6 ] ), b = step( abs( at.x - uEmDeckBox[ 1 ] ), uEmDeckBox[ 5 ] ) * step( abs( at.y - uEmDeckBox[ 3 ] ), uEmDeckBox[ 7 ] );
	vec4 s = mat4( uEmDeckAt[ 0 ], uEmDeckAt[ 1 ], uEmDeckAt[ 2 ], uEmDeckAt[ 3 ] ) * a + mat4( uEmDeckAt[ 4 ], uEmDeckAt[ 5 ], uEmDeckAt[ 6 ], uEmDeckAt[ 7 ] ) * b;
	float h = y - s.z - textureLod( uEmLampTex, ( at + s.xy - uEmLampBox.xy ) * uEmLampBox.zw, 0.0 ).a * s.w; bool deck = y - foot > 1.0 && s.w > 0.0 && h > - 0.4;
	if ( deck ) { at += s.xy; foot = y - max( h, 0.0 ); } vec4 m = emLampMap( at, deck ? 1.0 : uEmLampEnd ); if ( deck ) m.w = 8.0; return m; // read once: a second reading would cost every program 40 ms when it is compiled
}
/** The same vector close by, as if one lamp hung there: "to" leads to that place from the ground that was looked up. A wall is looked up a little in front of it. */
vec3 emLampUp( vec4 g, vec3 to ) {
	float s = g.w / max( g.y, 1e-6 ); vec3 v = g.xyz * s; float a = dot( v, v ); v -= to; float b = dot( v, v ), r = inversesqrt( max( b, 0.01 ) );
	return v * ( length( g.xyz ) * a * r / ( b + 0.6 + 2.0 / ( b + 1.0 ) ) * ( 0.35 + 0.65 * clamp( v.y * r * 3.0 + 0.7, 0.0, 1.0 ) ) );
}
/** So many metres above that ground. */
vec3 emLampUp( vec4 g, float above ) { return emLampUp( g, vec3( 0.0, above, 0.0 ) ); }
/** Lamps over a road hang high and are whiter. */
#define EM_LAMP_WHITE vec3( 0.93, 1.12, 1.55 )
vec3 emLampHue( float high ) { return uEmLampNow * mix( vec3( 1.0 ), EM_LAMP_WHITE, clamp( high * 0.5 - 3.0, 0.0, 1.0 ) ); }
/** Their light on a surface that looks towards n, without shadows of what stands near by. */
vec3 emLampOn( vec3 wp, vec3 n, float above ) { vec4 g = emLampMap( wp.xz + n.xz * 0.7 ); vec3 v = emLampUp( g, vec3( - 0.7 * n.x, above, - 0.7 * n.z ) ); return emLampHue( g.w ) * ( max( dot( v, n ), 0.0 ) + 0.08 * length( v ) ); }
/** And on what has no sides: drops, dust, bubbles. */
vec3 emLampIrradiance( vec3 wp ) { float foot = wp.y - emHeight; vec4 g = emLampAt( wp.xz, wp.y, foot ); vec3 v = emLampUp( g, wp.y - foot ); return emLampHue( g.w ) * ( 0.65 * max( v.y, 0.0 ) + 0.35 * length( v ) ); }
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

/**
 * The light of the lamps on a surface: those next to the visitor one by one, each with its shadows, and all others as the map of the campus knows them. Goes after EM_PARS.
 * With EM_LAMP_READ( at, z ), a look into the shadow map of the lamps (lamps.ts), there are shadows; with EM_LAMP_SHINE the function also says what a smooth surface throws back.
 */
export const EM_LAMPS = /* glsl */ `
#ifndef EM_LAMPS_INCLUDED
#define EM_LAMPS_INCLUDED
#ifdef EM_LAMP_SHINE
	/** Light thrown back by a surface of the colour 1; l to the lamp, a globe of 20 cm at the distance 1 / far, v to the eye. */
	float emShine( vec3 l, vec3 v, vec3 n, float rough, float far ) {
		float a = min( rough * rough + 0.1 * far, 1.0 ), b = a * a; vec3 h = normalize( l + v ); float x = max( dot( n, h ), 0.0 ), y = max( dot( l, h ), 0.0 ), d = x * x * ( b - 1.0 ) + 1.0; return b * 0.31831 / ( d * d * max( 0.1, y * y ) * ( a * 4.0 + 2.0 ) );
	}
	#define EM_LAMP_ASKS , vec3 eye, float rough, inout vec3 shine
#else
	#define EM_LAMP_ASKS
#endif
#ifdef EM_LAMP_READ
	/** Share of the light of a lamp that arrives; d is the way up to it, white in the map means free. Standing things have a cell, moving ones another. */
	float emLampShade( vec4 lit, vec3 d ) {
		vec2 u = vec2( - d.x, d.z ) * ( lit.w / max( d.y, 0.1 ) ); float e = max( abs( u.x ), abs( u.y ) ), s = 1.0;
		if ( lit.z > - 0.5 && e < 0.485 ) { float c = floor( lit.z ), row = floor( c * 0.25 ), z = 1.007839 - 0.352744 / max( d.y, 0.36 ); vec2 at = ( vec2( c - 4.0 * row, row ) + 0.5 + u ) * 0.25; s = EM_LAMP_READ( at, z ); if ( lit.z == c ) s *= EM_LAMP_READ( at + vec2( 0.0, 0.5 ), z ); s = mix( s, 1.0, smoothstep( 0.42, 0.485, e ) ); }
		return s;
	}
#endif
/** foot: height of the ground below; g: normal of the surface, n: the same with its small bumps. */
vec3 emLamps( vec3 wp, float foot, vec3 g, vec3 n EM_LAMP_ASKS ) {
	vec4 m = emLampAt( wp.xz + g.xz * 0.7, wp.y, foot ); vec3 o = vec3( wp.x + g.x * 0.7, foot, wp.z + g.z * 0.7 ), sum = vec3( 0.0 ), known = vec3( 0.0 ); float above = max( wp.y - foot, 0.0 );
	#ifdef EM_LAMP_READ
		int many = int( uEmLampSet.x );
		for ( int i = 0; i < many; i ++ ) {
			vec4 at = uEmLampAt[ i ], lit = uEmLampLit[ i ]; vec3 d = at.xyz - o; lit.x *= step( d.y, 12.0 ); /* a lamp on a deck far overhead is none of ours */ d.y = max( d.y, 0.4 ); float q = dot( d, d ), w = min( q * at.w, 1.0 ); w = 1.0 - w * w; known += d * ( lit.x * w * w / ( ( q + 0.06 ) * sqrt( q ) ) ); // so much of the map comes from this lamp
			d = at.xyz - wp; q = dot( d, d ); w = min( q * at.w, 1.0 ); w = 1.0 - w * w; float r = inversesqrt( max( q, 0.01 ) ), e = lit.x * w * w / ( q + 0.6 + 0.6 / ( q + 1.0 ) ) * mix( fract( lit.y ), 1.0, clamp( d.y * r * 3.0 + 0.7, 0.0, 1.0 ) ), nl = dot( d, n ) * r * clamp( dot( d, g ) * r * 8.0, 0.0, 1.0 ), s = e * nl;
			if ( s > 0.002 ) s *= emLampShade( lit, at.xyz - wp - g * ( 0.012 + d.y / lit.w * uEmLampSet.y * 1.5 * ( 1.0 - 0.85 * max( g.y, 0.0 ) ) ) ); else s = 0.0; // level ground lies level in the shadow map too and need not be lifted
			vec3 hue = lit.y < 1.0 ? vec3( 1.0 ) : EM_LAMP_WHITE; sum += hue * ( s + 0.05 * e );
			#ifdef EM_LAMP_SHINE
				if ( s > 0.0 ) shine += hue * ( s * emShine( d * r, eye, n, rough, r ) );
			#endif
		}
	#endif
	vec3 rest = m.xyz - known; rest *= smoothstep( 0.05, 0.35, rest.y / max( m.y, 1e-5 ) ); rest.xz *= min( 1.0, 4.0 * rest.y / max( length( rest.xz ), 1e-5 ) ); // the map is a little coarser than the lamps themselves: a small rest is no light
	vec3 up = vec3( - 0.7 * g.x, above, - 0.7 * g.z ); float a = length( emLampUp( m, up ) ), b; vec3 v = emLampUp( vec4( rest, m.w ), up ), hue = mix( vec3( 1.0 ), EM_LAMP_WHITE, clamp( m.w * 0.5 - 3.0, 0.0, 1.0 ) ); b = max( dot( v, n ), 0.0 );
	#ifdef EM_LAMP_SHINE
		if ( b > 1e-4 ) { float l = length( v ); shine += hue * ( b * emShine( v / l, eye, n, rough, 0.08 ) ); } shine *= uEmLampNow;
	#endif
	return uEmLampNow * ( sum + hue * ( b + a * ( 0.09 - 0.04 * n.y ) ) );
}
#endif
`;
