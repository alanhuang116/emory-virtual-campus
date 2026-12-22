import * as THREE from 'three';
import { EM_PARS, G } from './globals.ts';

/**
 * Extends every MeshStandardMaterial / MeshPhysicalMaterial in the game with the campus lighting model:
 * cached sun cascades, cloud shadow, baked sky visibility, ground bounce, lamp light, rain/snow and aerial haze.
 *
 * Import this module before creating materials.  Per-material options go in `material.userData.em`.
 */
export interface EmOptions {
  /** How strongly rain and snow act on this surface (0 = indoor/none). Default 1. */
  wet?: number; snow?: number;
  /** Thin translucent sheets (leaves, petals, cloth): fraction of light passing through. Default 0. */
  translucency?: number;
}

const C = THREE.ShaderChunk as unknown as Record<string, string>;
let shadowTaps = 5;

function patch(name: string, from: string, to: string): void {
  if (!C[name]?.includes(from)) throw new Error(`shaderCore: "${from.slice(0, 50)}" not found in ${name}; three.js changed`);
  C[name] = C[name].replace(from, to);
}

C.shadowmap_pars_vertex = C.shadowmap_pars_vertex.replace(/#if NUM_DIR_LIGHT_SHADOWS > 0/, '#if NUM_DIR_LIGHT_SHADOWS > 0 && ! defined( EM_CORE )');
C.shadowmap_vertex = C.shadowmap_vertex.replace(/(#if defined\( USE_SHADOWMAP \)[\s\S]*?)#if NUM_DIR_LIGHT_SHADOWS > 0/, '$1#if NUM_DIR_LIGHT_SHADOWS > 0 && ! defined( EM_CORE )');

C.shadowmap_pars_fragment += /* glsl */ `
#if defined( EM_CORE ) && defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
	uniform mat4 directionalShadowMatrix[ NUM_DIR_LIGHT_SHADOWS ];
	/**
	 * Share of the sun that reaches c. The edge is a smooth ramp 4 texels wide (4 reads) or 6 texels wide (9 reads): every read lands between texels, so that the
	 * hardware's own mix of 2 x 2 comparisons gives the weights. No noise: with a turned disk of samples the soft edge showed a grid of dots.
	 * "slope" says how the depth of the lit surface changes across the map; 0 when c was lifted off the surface.
	 */
	float emTap( sampler2DShadow m, vec3 c, vec2 size, vec2 slope ) {
		#define EM_READ( x, y ) textureLod( m, vec3( vec2( x, y ), c.z + dot( vec2( x, y ) - c.xy, slope ) ), 0.0 )
		#if EM_SHADOW_TAPS <= 1
			return textureLod( m, c, 0.0 );
		#elif EM_SHADOW_TAPS < 9
			vec2 u = c.xy * size + 0.5, b = floor( u ), f = u - b, w = 1.0 + 2.0 * f, v = 4.0 - w, p = ( b - 1.5 + ( 2.0 - f ) / v ) / size, q = ( b + 0.5 + f / w ) / size;
			return ( v.y * ( v.x * EM_READ( p.x, p.y ) + w.x * EM_READ( q.x, p.y ) ) + w.y * ( v.x * EM_READ( p.x, q.y ) + w.x * EM_READ( q.x, q.y ) ) ) / 16.0;
		#else
			vec2 u = c.xy * size + 0.5, b = floor( u ), f = u - b, v = 4.0 - 3.0 * f, w = 1.0 + 3.0 * f, p = ( b - 2.5 + ( 3.0 - 2.0 * f ) / v ) / size, o = ( b - 0.5 + ( 3.0 + f ) / 7.0 ) / size, q = ( b + 1.5 + f / w ) / size;
			return ( v.y * ( v.x * EM_READ( p.x, p.y ) + 7.0 * EM_READ( o.x, p.y ) + w.x * EM_READ( q.x, p.y ) )
				+ 7.0 * ( v.x * EM_READ( p.x, o.y ) + 7.0 * EM_READ( o.x, o.y ) + w.x * EM_READ( q.x, o.y ) )
				+ w.y * ( v.x * EM_READ( p.x, q.y ) + 7.0 * EM_READ( o.x, q.y ) + w.x * EM_READ( q.x, q.y ) ) ) / 144.0;
		#endif
	}
	#define EM_CASCADE( k ) { \
		vec3 c = ( directionalShadowMatrix[ k ] * vec4( wp + n * directionalLightShadows[ k ].shadowNormalBias, 1.0 ) ).xyz; \
		vec2 d = abs( c.xy - 0.5 ); float e = max( d.x, d.y ); \
		if ( e < 0.485 - 0.05 * dither && c.z < 1.0 ) { \
			c.z += directionalLightShadows[ k ].shadowBias; \
			return emTap( directionalShadowMap[ k ], c, directionalLightShadows[ k ].shadowMapSize, vec2( 0.0 ) ); } }
	/** 0 in shadow … 1 lit. Cascades are nested squares around the player; the smallest one containing the point wins. */
	float emSunShadow( vec3 wp, vec3 n ) {
		float dither = interleavedGradientNoise( gl_FragCoord.xy );
		EM_CASCADE( 0 )
		#if NUM_DIR_LIGHT_SHADOWS > 1
			EM_CASCADE( 1 )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 2
			EM_CASCADE( 2 )
		#endif
		#if NUM_DIR_LIGHT_SHADOWS > 3
			EM_CASCADE( 3 )
		#endif
		return 1.0;
	}
#endif
`;

// World position, normal and weather, before the BRDF inputs are frozen.
C.lights_physical_fragment = /* glsl */ `
#ifdef EM_CORE
	vec3 emWorldPos = cameraPosition - vViewPosition * mat3( viewMatrix );
	vec3 emGeoN = normalize( nonPerturbedNormal * mat3( viewMatrix ) );
	vec4 emVisC = emVisCoeffs( emWorldPos + emGeoN * 0.6 );
	emWeatherSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, emWorldPos, emGeoN, emVisC, EM_WET, EM_SNOW );
	vec3 emN = normalize( normal * mat3( viewMatrix ) );
#endif
` + C.lights_physical_fragment;

// Only directional light 0 shines; the others exist to carry shadow cascades.
patch('lights_fragment_begin', '#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )', /* glsl */ `
#if defined( EM_CORE ) && ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	getDirectionalLightInfo( directionalLights[ 0 ], directLight );
	float emSun = emCloudShadow( emWorldPos );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		if ( receiveShadow ) emSun *= emSunShadow( emWorldPos, emGeoN );
	#endif
	directLight.color *= emSun;
	RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
	#ifdef EM_TRANSLUCENT
		float emBack = saturate( - dot( geometryNormal, directLight.direction ) ) * 0.7 + 0.3 * pow4( saturate( - dot( geometryViewDir, directLight.direction ) ) );
		reflectedLight.directDiffuse += directLight.color * emBack * EM_TRANSLUCENT * RECIPROCAL_PI * material.diffuseContribution * vec3( 1.05, 1.15, 0.55 );
	#endif
#elif ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )`);

patch('lights_fragment_maps', '#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM )', '#if defined( USE_ENVMAP ) && defined( ENVMAP_TYPE_PMREM ) && ! defined( EM_CORE )');
patch('lights_fragment_maps', '\tradiance += iblRadiance;', /* glsl */ `
	#ifdef EM_CORE
		vec3 emR = reflect( normalize( emWorldPos - cameraPosition ), emN );
		float emOcc = emVis( emVisC, emR ); emOcc = smoothstep( 0.05, 0.75, emOcc + 0.25 * emVisC.x );
		iblRadiance = mix( emBounceRadiance( emWorldPos, emVisC ), iblRadiance, emOcc );
	#endif
	radiance += iblRadiance;`);
C.lights_fragment_maps += /* glsl */ `
#if defined( EM_CORE ) && defined( RE_IndirectDiffuse )
	irradiance += emAmbientIrradiance( emWorldPos, emN, emVisC ) + emLampIrradiance( emWorldPos ) * ( 0.6 + 0.4 * emN.y );
	#ifdef EM_TRANSLUCENT
		irradiance += emAmbientIrradiance( emWorldPos, - emN, emVisC ) * EM_TRANSLUCENT * 0.7;
	#endif
#endif
`;
C.fog_fragment = /* glsl */ `
#ifdef EM_CORE
	gl_FragColor.rgb = emAtmosphere( gl_FragColor.rgb, emWorldPos );
#else
${C.fog_fragment}
#endif
`;

/** Bind the shared uniforms. Call from your own onBeforeCompile if you set one: `shader => { injectCore(shader, mat); … }`. */
export function injectCore(shader: THREE.WebGLProgramParametersWithUniforms, material: THREE.Material): void {
  if ((shader as unknown as { shaderID?: string }).shaderID !== 'physical') return;
  const o: EmOptions = material.userData.em ?? {};
  Object.assign(shader.uniforms, G);
  const f = (v: number) => v.toFixed(3);
  const defs = `#define EM_CORE\n#define EM_SHADOW_TAPS ${shadowTaps}\n#define EM_WET ${f(o.wet ?? 1)}\n#define EM_SNOW ${f(o.snow ?? 1)}\n${o.translucency ? `#define EM_TRANSLUCENT ${f(o.translucency)}\n` : ''}`;
  shader.vertexShader = defs + shader.vertexShader;
  shader.fragmentShader = defs + shader.fragmentShader.replace('#include <common>', '#include <common>\n' + EM_PARS);
}

THREE.Material.prototype.onBeforeCompile = function (this: THREE.Material, shader) { injectCore(shader, this); };
THREE.Material.prototype.customProgramCacheKey = function (this: THREE.Material) {
  return this.onBeforeCompile.toString() + JSON.stringify(this.userData.em ?? 0) + shadowTaps;
};

/** Changing the tap count recompiles every lit material, so do it only when the quality tier changes. */
export function setShadowTaps(taps: number, scene?: THREE.Scene): void {
  if (taps === shadowTaps) return; shadowTaps = taps;
  scene?.traverse((o) => { const m = (o as THREE.Mesh).material; if (m) for (const x of Array.isArray(m) ? m : [m]) x.needsUpdate = true; });
}
