import * as THREE from 'three';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { lawnBlades } from '../lawn.ts';
import { NOISE, ZIG, zigTexture } from './noise.ts';
import { GROUND_VERT_PARS, GROUND_VERT_PULL, groundPars, type GroundSet } from './shader.ts';

/** Material codes of the ground mesh, in the order of tools/ground/mesh2d.py (RM), then codes that exist only here. */
export const GROUND = ['base', 'concrete', 'brickRun', 'brickHerr', 'street', 'lot', 'bed', 'gravel', 'stone', 'track', 'court', 'clay', 'sand', 'pond', 'kerb', 'paver', 'far'] as const;

function repeat(t: THREE.DataTexture): THREE.DataTexture { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
const NAMES = ['ground-soft', 'ground-paving', 'ground-street', 'ground-far'] as const;

export interface GroundTextures { color: THREE.Texture; normal: THREE.Texture; macro: THREE.Texture; far: THREE.Texture; outer: THREE.Texture; noise: THREE.DataTexture; zig: THREE.DataTexture }

/** Materials of all ground meshes. `textures.macro` and `textures.noise` are also what the grass blades take their colour from (src/world/lawn.ts). */
export class GroundMaterial {
  /** Soft ground, paving, streets: one program each (see shader.ts), so that they are made side by side. */
  readonly near: [THREE.MeshStandardMaterial, THREE.MeshStandardMaterial, THREE.MeshStandardMaterial]; readonly far: THREE.MeshStandardMaterial;
  readonly uniforms = { uGrDebug: { value: 0 }, uGrFrame: { value: 0 }, uGrColor: { value: null as THREE.Texture | null }, uGrNormal: { value: null as THREE.Texture | null }, uGrMacro: { value: null as THREE.Texture | null }, uGrFar: { value: null as THREE.Texture | null }, uGrOuter: { value: null as THREE.Texture | null }, uGrNoise: { value: null as THREE.Texture | null }, uGrZig: { value: null as THREE.Texture | null } };

  static async load(a: AssetLoader, q: QualitySettings): Promise<GroundMaterial> {
    const [color, normal, macro, far, outer] = await Promise.all([a.texture('ground/detail.ktx2', { srgb: true, repeat: true }), a.texture('ground/detail_n.ktx2', { repeat: true }), a.texture('ground/macro.ktx2'), a.texture('ground/far.ktx2', { srgb: true }), a.texture('ground/outer.ktx2', { srgb: true })]);
    const zig = repeat(new THREE.DataTexture(zigTexture(), ZIG[0], ZIG[1], THREE.RedFormat)); zig.magFilter = zig.minFilter = THREE.LinearFilter; zig.unpackAlignment = 1;
    return new GroundMaterial({ color, normal, macro, far, outer, noise: repeat(new THREE.DataTexture(new Uint8Array([128, 128, 255, 0]), 1, 1)), zig }, q);
  }
  private constructor(readonly textures: GroundTextures, q: QualitySettings) {
    const u = this.uniforms, t = textures; u.uGrColor.value = t.color; u.uGrNormal.value = t.normal; u.uGrMacro.value = t.macro; u.uGrFar.value = t.far; u.uGrOuter.value = t.outer; u.uGrNoise.value = t.noise; u.uGrZig.value = t.zig;
    this.near = [this.make(0), this.make(1), this.make(2)]; this.far = this.make(3); this.setQuality(q);
  }
  private make(set: GroundSet): THREE.MeshStandardMaterial {
    const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0 }); m.name = NAMES[set]; const core = m.customProgramCacheKey; m.customProgramCacheKey = () => `ground-v4-${set}` + core.call(m);
    m.onBeforeCompile = (s) => {
      injectCore(s, m); Object.assign(s.uniforms, this.uniforms, lawnBlades); const put = (src: string, from: string | RegExp, to: string): string => { const out = src.replace(from, () => to); if (out === src) throw new Error(`ground material: ${from} not found`); return out; };
      let v = '#undef USE_BATCHING // all tiles are in world space, so the matrix textures are not needed\n' + put(s.vertexShader, '#include <common>', '#include <common>' + GROUND_VERT_PARS); v = put(v, '#include <uv_vertex>', '#include <uv_vertex>\nvMat = aMat; vMix = aMix; vPat = uv;'); v = put(v, '#include <project_vertex>', '#include <project_vertex>' + GROUND_VERT_PULL); s.vertexShader = put(v, '#include <fog_vertex>', '#include <fog_vertex>\nvGw = worldPosition.xyz;');
      s.vertexShader = put(s.vertexShader, '#include <worldpos_vertex>', '#include <worldpos_vertex>\n#if ! ( defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0 )\nvec4 worldPosition = modelMatrix * vec4( transformed, 1.0 );\n#endif');
      let f = put(s.fragmentShader, '#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + groundPars(set));
      f = put(f, '#include <map_fragment>', 'vec3 grN = normalize( vNormal * mat3( viewMatrix ) ); ground( diffuseColor.rgb, grN ); if ( uGrDebug > 0.0 ) diffuseColor.rgb = grDebug( diffuseColor.rgb );');
      f = put(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = grRough;'); f = put(f, '#include <normal_fragment_maps>', 'normal = normalize( mat3( viewMatrix ) * normalize( grN + grTilt ) );');
      f = put(f, '#include <aomap_fragment>', '#include <aomap_fragment>\nreflectedLight.indirectDiffuse *= grCavity; reflectedLight.indirectSpecular *= mix( grCavity, 1.0, grPool ); reflectedLight.directDiffuse *= grShade; reflectedLight.directSpecular *= grShade * mix( grCavity * grCavity, 1.0, grPool );');
      s.fragmentShader = f.replace(/#define EM_WET .*/, '#define EM_WET grWet').replace(/#define EM_SNOW .*/, '#define EM_SNOW grSnow');
    };
    return m;
  }
  /** The noise is made in the ground worker, so that the main thread never waits for it. */
  setNoise(data: Uint8Array): void {
    const t = repeat(new THREE.DataTexture(data, NOISE, NOISE, THREE.RGBAFormat)); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; this.textures.noise.dispose(); this.textures.noise = t; this.uniforms.uGrNoise.value = t;
  }
  update(_dt: number): void { this.uniforms.uGrFrame.value = (this.uniforms.uGrFrame.value + 1) % 64; }
  setQuality(q: QualitySettings): void { for (const t of [this.textures.color, this.textures.normal]) if (t.anisotropy !== q.anisotropy) { t.anisotropy = q.anisotropy; t.needsUpdate = true; } }
  dispose(): void { for (const m of [...this.near, this.far]) m.dispose(); for (const t of Object.values(this.textures)) (t as THREE.Texture).dispose(); }
}
