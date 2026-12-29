import * as THREE from 'three';
import { EM_LAMPS, EM_LENS, EM_LENS_VERTEX, EM_PARS, EM_SHARED, G } from './globals.ts';

/**
 * Extends every MeshStandardMaterial / MeshPhysicalMaterial in the game with the campus lighting model:
 * cached sun cascades, cloud shadow, baked sky visibility, ground bounce, lamp light, rain/snow and aerial haze.
 *
 * Import this module before creating materials.  Per-material options go in `material.userData.em`.
 */
export interface EmOptions {
  /** How strongly rain and snow act on this surface (0 = indoor/none): a number, or glsl if it differs from place to place. Default 1. */
  wet?: number | string; snow?: number | string;
  /** Thin translucent sheets (leaves, petals, cloth): fraction of light passing through. Default 0. */
  translucency?: number;
  /** Where the patches of thin snow hang (glsl, a vec3). Default: the place in the world. Whatever moves needs a place on itself, or it slides along under a pattern that stands still. */
  snowAt?: string;
}

const C = THREE.ShaderChunk as unknown as Record<string, string>;
let shadowTaps = 5, movers = false;
/** How a shadow map is read. Direct3D can only leave out a branch with such a read in it if the read is written with explicit slopes; elsewhere the plain form is the common one. */
const READ = typeof navigator !== 'undefined' && /Win/.test(navigator.platform) ? 'textureGrad( m, vec3( at, c.z ), vec2( 0.0 ), vec2( 0.0 ) )' : 'textureLod( m, vec3( at, c.z ), 0.0 )';

function patch(name: string, from: string, to: string): void {
  if (!C[name]?.includes(from)) throw new Error(`shaderCore: "${from.slice(0, 50)}" not found in ${name}; three.js changed`);
  C[name] = C[name].replace(from, to);
}

C.shadowmap_pars_vertex = C.shadowmap_pars_vertex.replace(/#if NUM_DIR_LIGHT_SHADOWS > 0/, '#if NUM_DIR_LIGHT_SHADOWS > 0 && ! defined( EM_CORE )');
C.shadowmap_vertex = C.shadowmap_vertex.replace(/(#if defined\( USE_SHADOWMAP \)[\s\S]*?)#if NUM_DIR_LIGHT_SHADOWS > 0/, '$1#if NUM_DIR_LIGHT_SHADOWS > 0 && ! defined( EM_CORE )');

C.shadowmap_pars_fragment += /* glsl */ `
#if defined( EM_CORE ) && defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
${EM_PARS}
	/**
	 * Share of the sun that reaches c. The edge is a smooth ramp 4 texels wide (4 reads) or 6 texels wide (9 reads): every read lands between texels, so that the
	 * hardware's own mix of 2 x 2 comparisons gives the weights. No noise: with a turned disk of samples the soft edge showed a grid of dots.
	 */
	float emRead( sampler2DShadow m, vec2 at, vec3 c ) { return ${READ}; }
	float emTap( sampler2DShadow m, vec3 c, float size ) {
		#if EM_SHADOW_TAPS <= 1
			return emRead( m, c.xy, c );
		#elif EM_SHADOW_TAPS < 9
			vec2 u = c.xy * size - 0.5, b = floor( u ), f = u - b, w = 1.0 + 2.0 * f, v = 4.0 - w; vec4 p = ( b.xyxy + vec4( ( 2.0 - f ) / v - 0.5, f / w + 1.5 ) ) / size;
			return dot( vec4( emRead( m, p.xy, c ), emRead( m, p.zy, c ), emRead( m, p.xw, c ), emRead( m, p.zw, c ) ), vec4( v.x, w.x, v.x, w.x ) * vec4( v.yy, w.yy ) ) / 16.0;
		#else
			vec2 u = c.xy * size + 0.5, b = floor( u ), f = u - b, v = 4.0 - 3.0 * f, w = 1.0 + 3.0 * f, p = ( b - 2.5 + ( 3.0 - 2.0 * f ) / v ) / size, o = ( b - 0.5 + ( 3.0 + f ) / 7.0 ) / size, q = ( b + 1.5 + f / w ) / size; vec3 k = vec3( v.x, 7.0, w.x );
			#define EM_ROW( y ) dot( k, vec3( emRead( m, vec2( p.x, y ), c ), emRead( m, vec2( o.x, y ), c ), emRead( m, vec2( q.x, y ), c ) ) )
			return dot( vec3( v.y, 7.0, w.y ), vec3( EM_ROW( p.y ), EM_ROW( o.y ), EM_ROW( q.y ) ) ) / 144.0;
		#endif
	}
	#if NUM_DIR_LIGHT_SHADOWS > 1
		/** Where the last shadow map of the sun is by day lies that of the lamps by night. */
		#define EM_LAMP_READ( at, z ) emTap( directionalShadowMap[ NUM_DIR_LIGHT_SHADOWS - 1 ], vec3( at, z ), uEmLampSet.z )
	#endif
	/** 0 well inside a shadow map … 1 where the next one has taken over. "at" is the visitor's place in it: maps that are kept for a while do not move along with him, but this border does. */
	float emRim( vec3 c, vec2 at ) {
		vec2 d = abs( c.xy - at ); float r = max( max( d.x, d.y ) * uEmRimAt.x + uEmRimAt.y, c.z * 1e3 - 999.0 ); // the last: what lies behind the map, 350 m from the visitor and away from a low sun
		#ifdef EM_MOVERS
			d = abs( c.xy - 0.5 ); r = max( r, max( d.x, d.y ) * 400.0 - 194.0 );
		#endif
		return clamp( r, 0.0, 1.0 );
	}
	#define EM_PLACE( k ) c = ( uEmCascade[ k ] * vec4( wp + n * uEmCascadeFit[ k ].y, 1.0 ) ).xyz; c.z += uEmCascadeFit[ k ].x;
	#define EM_NEAR( k ) emTap( directionalShadowMap[ k ], c, uEmCascadeFit[ k ].z )
	/** 0 in shadow … 1 lit. The shadow maps are nested squares round the visitor, each of them passes softly into the next, and the last one into the map of the whole campus. */
	float emSunShadow( vec3 wp, vec3 n ) {
		vec3 EM_PLACE( 0 ) float e = emRim( c, uEmNear.xy ), lit = 0.0; if ( e < 1.0 ) lit = EM_NEAR( 0 );
		if ( e > 0.0 ) {
			float far = 1.0, h = 1.0;
			#if NUM_DIR_LIGHT_SHADOWS > 1
				EM_PLACE( 1 ) h = emRim( c, uEmNear.zw ); if ( h < 1.0 ) far = EM_NEAR( 1 );
			#endif
			#if NUM_DIR_LIGHT_SHADOWS > 2
				if ( h > 0.0 ) { EM_PLACE( 2 ) float i = emRim( c, vec2( 0.5 ) ), most = emSunFar( wp, n ); if ( i < 1.0 ) most = mix( EM_NEAR( 2 ), most, i ); far = mix( far, most, h ); }
			#else
				far = mix( far, emSunFar( wp, n ), h );
			#endif
			lit = mix( lit, far, e );
		}
		return lit;
	}
	#ifdef EM_MOVERS
		uniform highp sampler2DShadow uEmMovers;
	#endif
	/** Shadows of moving things, where they have a map of their own. */
	float emSunMoving( float near, vec3 wp, vec3 n ) {
		#ifdef EM_MOVERS
			vec3 m = ( uEmMoversXf * vec4( wp + n * 0.04, 1.0 ) ).xyz; vec2 d = abs( m.xy - 0.5 ); float e = max( d.x, d.y ); if ( e < 0.49 ) near *= mix( emRead( uEmMovers, m.xy, min( m - 0.00013, 1.0 ) ), 1.0, clamp( e * 11.1 - 4.44, 0.0, 1.0 ) );
		#endif
		return near;
	}
	/** The same for materials that read the shadow maps in their own way (buildings): they still lack the map of the campus. */
	float emSunRest( float near, vec3 wp, vec3 n ) {
		#if NUM_DIR_LIGHT_SHADOWS > 1
			int k = NUM_DIR_LIGHT_SHADOWS - 1 - int( uEmLampSet.w ); vec3 c = ( uEmCascade[ k ] * vec4( wp, 1.0 ) ).xyz; float rim = emRim( c, k > 1 ? vec2( 0.5 ) : k > 0 ? uEmNear.zw : uEmNear.xy ); // by night the last map belongs to the lamps
		#else
			vec3 c = ( uEmCascade[ 0 ] * vec4( wp, 1.0 ) ).xyz; float rim = emRim( c, uEmNear.xy );
		#endif
		vec2 o = abs( c.xy - 0.5 ); rim = max( rim, smoothstep( 0.36, 0.43, max( o.x, o.y ) ) ); if ( rim > 0.0 ) near = mix( near, emSunFar( wp, n ), rim );
		return emSunMoving( near, wp, n );
	}
#endif
#ifdef EM_CORE
	#define EM_LAMP_SHINE
${EM_LAMPS}
#endif
`;

// How much of its surroundings a rough surface mirrors: three.js reads it from the table dfgLUT. A polynomial through the same numbers (0.002 off on average for everything but metal, 0.02 at most) leaves one texture more to the materials, which may only have 16.
patch('lights_physical_pars_fragment', 'uniform sampler2D dfgLUT;', /* glsl */ `
#ifdef EM_CORE
	vec2 emDfg( float r, float n ) {
		vec4 R = vec4( 1.0, r, r * r, r * r * r ); vec3 N = vec3( 1.0, n, n * n );
		float y = exp2( dot( vec3( dot( R, vec4( 0.0869, - 2.5296, - 8.7569, 7.0614 ) ), dot( R, vec4( - 7.6406, 34.4804, - 63.8608, 29.5872 ) ), dot( R, vec4( - 5.8024, - 48.0921, 130.9441, - 80.6932 ) ) ), N ) );
		return vec2( min( dot( vec3( dot( R, vec4( 1.0322, - 1.0030, 2.1704, - 1.3435 ) ), dot( R, vec4( - 0.0895, 3.7142, - 11.1557, 6.4738 ) ), dot( R, vec4( 0.0146, - 2.2149, 7.8377, - 5.1541 ) ) ), N ), 1.0 ) - y, y );
	}
#else
	uniform sampler2D dfgLUT;
	#define emDfg( r, n ) texture2D( dfgLUT, vec2( r, n ) ).rg
#endif`);
patch('lights_physical_pars_fragment', 'texture2D( dfgLUT, vec2( roughness, dotNV ) ).rg', 'emDfg( roughness, dotNV )');
patch('lights_fragment_begin', 'texture2D( dfgLUT, vec2( material.roughness, dotNVms ) ).rg', 'emDfg( material.roughness, dotNVms )');

// World position, normal and weather, before the BRDF inputs are frozen.
C.lights_physical_fragment = /* glsl */ `
#ifdef EM_CORE
	vec3 emWorldPos = cameraPosition - vViewPosition * mat3( viewMatrix );
	vec3 emGeoN = normalize( nonPerturbedNormal * mat3( viewMatrix ) );
	vec4 emVisC = emVisCoeffs( emWorldPos + emGeoN * 0.6 ); float emGround = emFoot;
	emWeatherSurface( diffuseColor.rgb, roughnessFactor, metalnessFactor, EM_SNOW_AT, emGeoN, emVisC, EM_WET, EM_SNOW );
	vec3 emN = normalize( normal * mat3( viewMatrix ) );
#endif
` + C.lights_physical_fragment;

// Only directional light 0 shines; the others exist to carry shadow cascades.
patch('lights_fragment_begin', '#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )', /* glsl */ `
#if defined( EM_CORE ) && ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
	directLight.color = uEmSunColor; directLight.direction = ( viewMatrix * vec4( uEmSunDir, 0.0 ) ).xyz; directLight.visible = true; // directional light 0 has the same values
	float emSun = emCloudShadow( emWorldPos );
	#if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 0
		#ifndef B_CASCADE
			#define emSunRest emSunMoving
		#endif
		if ( receiveShadow ) emSun *= emSunRest( emSunShadow( emWorldPos, emGeoN ), emWorldPos, emGeoN ); // B_CASCADE: buildings put a function of their own in the place of emSunShadow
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
	irradiance += emAmbientIrradiance( emWorldPos, emN, emVisC ); vec3 emLampE = vec3( 0.0 );
	if ( uEmNight > 0.0 ) {
		vec3 shine = vec3( 0.0 ); float h = emWorldPos.y - emGround; emLampE = emLamps( emWorldPos, emWorldPos.y - h * smoothstep( 0.5, 1.5, h ), emGeoN, emN, normalize( cameraPosition - emWorldPos ), material.roughness, shine );
		irradiance += emLampE; reflectedLight.directSpecular += shine * material.specularColorBlended;
	}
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
  const f = (v: number | string) => (typeof v === 'number' ? v.toFixed(3) : v);
  const defs = `#define EM_CORE\n#define EM_SHADOW_TAPS ${shadowTaps}\n${movers ? '#define EM_MOVERS\n' : ''}#define EM_WET ${f(o.wet ?? 1)}\n#define EM_SNOW ${f(o.snow ?? 1)}\n#define EM_SNOW_AT ${o.snowAt ?? 'emWorldPos'}\n${o.translucency ? `#define EM_TRANSLUCENT ${f(o.translucency)}\n` : ''}`;
  shader.vertexShader = defs + EM_SHARED + EM_LENS_VERTEX + shader.vertexShader;
  shader.fragmentShader = defs + EM_SHARED + EM_LENS + shader.fragmentShader.replace('#include <common>', '#include <common>\n' + EM_PARS);
}

THREE.Material.prototype.onBeforeCompile = function (this: THREE.Material, shader) { injectCore(shader, this); };
THREE.Material.prototype.customProgramCacheKey = function (this: THREE.Material) {
  return this.onBeforeCompile.toString() + JSON.stringify(this.userData.em ?? 0) + shadowTaps + movers;
};

/** How soft shadows are read, and whether moving things have a map of their own. Changing it recompiles every lit material, so only when the quality tier changes. */
export function setShadowTaps(taps: number, scene?: THREE.Scene, own = false): void {
  if (taps === shadowTaps && own === movers) return; shadowTaps = taps; movers = own;
  scene?.traverse((o) => { const m = (o as THREE.Mesh).material; if (m) for (const x of Array.isArray(m) ? m : [m]) x.needsUpdate = true; });
}
