import * as THREE from 'three';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { lawnBlades } from '../lawn.ts';
import { NOISE, ZIG, zigTexture } from './noise.ts';
import { GROUND_VERT_PARS, GROUND_VERT_PULL, groundPars, type GroundSet } from './shader.ts';

/** Material codes of the ground mesh, in the order of tools/ground/mesh2d.py (RM), then codes that exist only here. */
export const GROUND = ['base', 'concrete', 'brickRun', 'brickHerr', 'street', 'lot', 'bed', 'gravel', 'stone', 'track', 'court', 'clay', 'sand', 'pond', 'kerb', 'paver', 'far'] as const;

function repeat(t: THREE.DataTexture): THREE.DataTexture { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
/** Plain colour in place of a file that is missing. */
function stand(c: number[], layers: boolean, srgb = false): THREE.Texture { const t = layers ? new THREE.DataArrayTexture(new Uint8Array(Array.from({ length: 12 }, () => c).flat()), 1, 1, 12) : new THREE.DataTexture(new Uint8Array(c), 1, 1); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
const NAMES = ['ground-soft', 'ground-paving', 'ground-street', 'ground-far'] as const;

type Kind = 'color' | 'normal' | 'macro' | 'far' | 'outer';
/** Every texture is stored in two files (tools/ground/ktxsplit.py): name_s.ktx2 with half the resolution for the first picture, name.ktx2 with the largest level alone. Last: the plain colour that stands in for a missing file. */
const FILES: Record<Kind, [string, { srgb?: boolean; repeat?: boolean }, number[]]> = {
  color: ['ground/detail', { srgb: true, repeat: true }, [128, 128, 128, 128]], normal: ['ground/detail_n', { repeat: true }, [128, 128, 128, 128]], macro: ['ground/macro', {}, [128, 128, 128, 128]], far: ['ground/far', { srgb: true }, [88, 100, 62, 255]], outer: ['ground/outer', { srgb: true }, [88, 100, 62, 255]],
};
const SLOT = { color: 'uGrColor', normal: 'uGrNormal', macro: 'uGrMacro', far: 'uGrFar', outer: 'uGrOuter' } as const;

export interface GroundTextures { color: THREE.Texture; normal: THREE.Texture; macro: THREE.Texture; far: THREE.Texture; outer: THREE.Texture; noise: THREE.DataTexture; zig: THREE.DataTexture }

/** Materials of all ground meshes. `textures.macro` and `textures.noise` are also what the grass blades take their colour from (src/world/lawn.ts). */
export class GroundMaterial {
  /** Soft ground, paving, streets: one program each (see shader.ts), so that they are made side by side. */
  readonly near: THREE.MeshStandardMaterial[]; /** The same with puddles, drying and snow; made when they are needed for the first time. */ readonly weather: THREE.MeshStandardMaterial[]; readonly far: THREE.MeshStandardMaterial;
  readonly uniforms = { uGrDebug: { value: 0 }, uGrFrame: { value: 0 }, uGrColor: { value: null as THREE.Texture | null }, uGrNormal: { value: null as THREE.Texture | null }, uGrMacro: { value: null as THREE.Texture | null }, uGrFar: { value: null as THREE.Texture | null }, uGrOuter: { value: null as THREE.Texture | null }, uGrNoise: { value: null as THREE.Texture | null }, uGrZig: { value: null as THREE.Texture | null } };

  static async load(a: AssetLoader, q: QualitySettings): Promise<GroundMaterial> {
    const late: Kind[] = [], get = async (k: Kind): Promise<THREE.Texture> => { const [file, o, plain] = FILES[k]; try { return await a.texture(`${file}_s.ktx2`, o); } catch (e) { console.error('ground:', e); late.push(k); return stand(plain, k === 'color' || k === 'normal', o.srgb); } };
    const [color, normal, macro, far, outer] = await Promise.all([get('color'), get('normal'), get('macro'), get('far'), get('outer')]);
    const zig = repeat(new THREE.DataTexture(zigTexture(), ZIG[0], ZIG[1], THREE.RedFormat)); zig.magFilter = zig.minFilter = THREE.LinearFilter; zig.unpackAlignment = 1;
    const m = new GroundMaterial({ color, normal, macro, far, outer, noise: repeat(new THREE.DataTexture(new Uint8Array([128, 128, 255, 0]), 1, 1)), zig }, q); for (const k of late) void m.again(a, k); return m;
  }
  private constructor(readonly textures: GroundTextures, q: QualitySettings) {
    const u = this.uniforms, t = textures; u.uGrColor.value = t.color; u.uGrNormal.value = t.normal; u.uGrMacro.value = t.macro; u.uGrFar.value = t.far; u.uGrOuter.value = t.outer; u.uGrNoise.value = t.noise; u.uGrZig.value = t.zig;
    const sets = [0, 1, 2] as const; this.near = sets.map((k) => this.make(k)); this.weather = sets.map((k) => this.make(k, true)); this.far = this.make(3); this.setQuality(q);
  }
  /** A file that could not be had (the loader has tried four times by then) is asked for again after 5, 15 and 45 seconds; until then its stand-in shows. */
  private async again(a: AssetLoader, k: Kind): Promise<void> {
    for (const s of [5, 15, 45]) { await new Promise((r) => setTimeout(r, s * 1000)); try { this.swap(k, await a.texture(`${FILES[k][0]}_s.ktx2`, FILES[k][1])); return; } catch { /* once more */ } }
  }
  private swap(k: Kind, t: THREE.Texture): void { const old = this.textures[k]; t.anisotropy = old.anisotropy; this.textures[k] = t; this.uniforms[SLOT[k]].value = t; old.dispose(); }
  /** Brings the largest level of every texture. The two arrays go to the GPU one layer per picture and then take the place of the small ones; the maps are filled up in place, because the grass blades hold them too. */
  private sharp = new Set<Kind>();
  async sharpen(a: AssetLoader, renderer: THREE.WebGLRenderer): Promise<void> {
    const frame = (): Promise<void> => new Promise((f) => { requestAnimationFrame(() => f()); setTimeout(f, 100); });
    for (const k of ['color', 'normal', 'macro', 'far', 'outer'] as const) {
      const small = this.textures[k] as THREE.CompressedTexture; if (!small.isCompressedTexture || this.sharp.has(k) || ((k === 'color' || k === 'normal') && !this.fine)) continue; this.sharp.add(k); let big: THREE.CompressedTexture; try { big = await a.texture(FILES[k][0] + '.ktx2', FILES[k][1]) as THREE.CompressedTexture; } catch (e) { console.error('ground:', e); this.sharp.delete(k); continue; }
      if (small !== this.textures[k] || big.format !== small.format || big.mipmaps[0].width !== small.mipmaps[0].width * 2) continue; const all = [big.mipmaps[0], ...small.mipmaps], { width, height } = big.mipmaps[0];
      if ('isCompressedArrayTexture' in small) {
        const depth = (small.image as unknown as { depth: number }).depth, t = new THREE.CompressedArrayTexture(all, width, height, depth, small.format, small.type); t.colorSpace = small.colorSpace; t.wrapS = small.wrapS; t.wrapT = small.wrapT; t.minFilter = small.minFilter; t.magFilter = small.magFilter; t.anisotropy = small.anisotropy;
        for (let i = 0; i < depth; i++) { t.addLayerUpdate(i); t.needsUpdate = true; renderer.initTexture(t); await frame(); } this.swap(k, t);
      } else { small.dispose(); small.mipmaps = all; Object.assign(small.image, { width, height }); small.needsUpdate = true; await frame(); }
    }
  }
  private make(set: GroundSet, weather = false): THREE.MeshStandardMaterial {
    const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0 }); m.name = NAMES[set]; const core = m.customProgramCacheKey; m.customProgramCacheKey = () => `ground-v7-${set}${weather}` + core.call(m);
    m.onBeforeCompile = (s) => {
      injectCore(s, m); Object.assign(s.uniforms, this.uniforms, lawnBlades); const put = (src: string, from: string | RegExp, to: string): string => { const out = src.replace(from, () => to); if (out === src) throw new Error(`ground material: ${from} not found`); return out; };
      let v = '#undef USE_BATCHING // all tiles are in world space, so the matrix textures are not needed\n' + put(s.vertexShader, '#include <common>', '#include <common>' + GROUND_VERT_PARS); v = put(v, '#include <uv_vertex>', '#include <uv_vertex>\nvMat = aMat; vMix = aMix; vPat = uv;'); v = put(v, '#include <project_vertex>', '#include <project_vertex>' + GROUND_VERT_PULL); s.vertexShader = put(v, '#include <fog_vertex>', '#include <fog_vertex>\nvGw = worldPosition.xyz;');
      s.vertexShader = put(s.vertexShader, '#include <worldpos_vertex>', '#include <worldpos_vertex>\n#if ! ( defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0 )\nvec4 worldPosition = modelMatrix * vec4( transformed, 1.0 );\n#endif');
      let f = put(s.fragmentShader, '#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + groundPars(set));
      f = put(f, '#include <map_fragment>', 'vec3 grN = normalize( vNormal * mat3( viewMatrix ) ); ground( diffuseColor.rgb, grN ); if ( uGrDebug > 0.0 ) diffuseColor.rgb = grDebug( diffuseColor.rgb );');
      f = put(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = grRough;'); f = put(f, '#include <normal_fragment_maps>', 'normal = normalize( mat3( viewMatrix ) * normalize( grN + grTilt ) );');
      f = put(f, '#include <aomap_fragment>', '#include <aomap_fragment>\nfloat grMirror = mix( grGloss, 1.0, max( grPool, uEmWeather.x ) ); reflectedLight.indirectDiffuse *= grCavity; reflectedLight.indirectSpecular *= mix( grCavity, 1.0, grPool ) * grMirror; reflectedLight.directDiffuse *= grShade; reflectedLight.directSpecular *= grShade * mix( grCavity * grCavity, 1.0, grPool ) * grMirror;');
      s.fragmentShader = `${weather ? '#define GR_WEATHER\n' : ''}${import.meta.env.DEV ? '#define GR_DEBUG\n' : ''}` + f.replace(/#define EM_WET .*/, '#define EM_WET grWet').replace(/#define EM_SNOW .*/, '#define EM_SNOW grSnow');
    };
    return m;
  }
  /** The noise is made in the ground worker, so that the main thread never waits for it. */
  setNoise(data: Uint8Array): void {
    const t = repeat(new THREE.DataTexture(data, NOISE, NOISE, THREE.RGBAFormat)); t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; this.textures.noise.dispose(); this.textures.noise = t; this.uniforms.uGrNoise.value = t;
  }
  update(_dt: number): void { this.uniforms.uGrFrame.value = (this.uniforms.uGrFrame.value + 1) % 64; }
  private fine = true;
  setQuality(q: QualitySettings): void { this.fine = q.textureScale === 1; for (const t of [this.textures.color, this.textures.normal]) if (t.anisotropy !== q.anisotropy) { t.anisotropy = q.anisotropy; t.needsUpdate = true; } }
  dispose(): void { for (const m of [...this.near, ...this.weather, this.far]) m.dispose(); for (const t of Object.values(this.textures)) (t as THREE.Texture).dispose(); }
}
