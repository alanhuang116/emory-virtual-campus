import * as THREE from 'three';
import { drop, setAnisotropy, slim } from '../../core/slim.ts';
import type { AssetLoader, QualitySettings } from '../../core/types.ts';
import { G } from '../../render/globals.ts';
import { injectCore } from '../../render/shaderCore.ts';
import { lawnBlades } from '../lawn.ts';
import { CRACK, NOISE, PAVE, type GroundMaps } from './noise.ts';
import { GROUND_FAR_VERT_PARS, GROUND_VERT_PARS, GROUND_VERT_PULL, groundPars, type GroundSet } from './shader.ts';
import { simpleGround } from './simple.ts';

/** Material codes of the ground mesh, in the order of tools/ground/mesh2d.py (RM), then codes that exist only here. */
export const GROUND = ['base', 'concrete', 'brickRun', 'brickHerr', 'street', 'lot', 'bed', 'gravel', 'stone', 'track', 'court', 'clay', 'sand', 'pond', 'kerb', 'paver', 'far'] as const;

function repeat<T extends THREE.Texture>(t: T): T { t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
/** Plain colour in place of a file that is missing. */
function stand(c: number[], layers: boolean, srgb = false): THREE.Texture { const t = layers ? new THREE.DataArrayTexture(new Uint8Array(Array.from({ length: 12 }, () => c).flat()), 1, 1, 12) : new THREE.DataTexture(new Uint8Array(c), 1, 1); t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.needsUpdate = true; return t; }
const NAMES = ['ground-soft', 'ground-paving', 'ground-street', 'ground-far'] as const;

type Kind = 'color' | 'normal' | 'macro' | 'far' | 'outer';
/** Every texture is stored in parts (tools/ground/ktxsplit.py): name_s.ktx2 with half the resolution for the first picture, name.ktx2 with the largest level alone; for small devices name_q.ktx2 with a quarter of it, name_h.ktx2 with the level that is missing up to the half. Last: the plain colour that stands in for a missing file. */
const FILES: Record<Kind, [string, { srgb?: boolean; repeat?: boolean }, number[]]> = {
  color: ['ground/detail', { srgb: true, repeat: true }, [128, 128, 128, 128]], normal: ['ground/detail_n', { repeat: true }, [128, 128, 128, 128]], macro: ['ground/macro', {}, [128, 128, 128, 128]], far: ['ground/far', { srgb: true }, [88, 100, 62, 255]], outer: ['ground/outer', { srgb: true }, [88, 100, 62, 255]],
};
const PARTS = ['_q.ktx2', '_s.ktx2'], LARGEST = ['_h.ktx2', '.ktx2'];
const SLOT = { color: 'uGrColor', normal: 'uGrNormal', macro: 'uGrMacro', far: 'uGrFar', outer: 'uGrOuter' } as const;

/** These devices get the short program (simple.ts), which needs no map of slopes. */
export const isSmall = (q: QualitySettings): boolean => q.tier === 'mini' || q.tier === 'low';

export interface GroundTextures { color: THREE.Texture; normal: THREE.Texture; macro: THREE.Texture; far: THREE.Texture; outer: THREE.Texture; noise: THREE.DataTexture; /** Cracks and the table of stones: two textures for the short program, two layers of one for the others, whose sixteen places are all taken. */ crack: THREE.DataTexture; pave: THREE.DataTexture; stones: THREE.DataArrayTexture }

/** A map made on the spot: repeated without end, smooth at every distance. */
const soft = <T extends THREE.Texture>(x: T): T => { x.magFilter = THREE.LinearFilter; x.minFilter = THREE.LinearMipmapLinearFilter; x.generateMipmaps = true; return slim(repeat(x)); };

/** Materials of all ground meshes. `textures.macro` and `textures.noise` are also what the grass blades take their colour from (src/world/lawn.ts). */
export class GroundMaterial {
  /** Soft ground, paving, streets: one program each (see shader.ts), so that they are made side by side. */
  readonly near: THREE.MeshStandardMaterial[]; /** The same with puddles, drying and snow; made when they are needed for the first time. */ readonly weather: THREE.MeshStandardMaterial[]; readonly far: THREE.MeshStandardMaterial; /** Everything in one program, for small devices, and the same with puddles, drying and snow. */ readonly short: THREE.ShaderMaterial; readonly shortWeather: THREE.ShaderMaterial;
  readonly uniforms = { uGrDebug: { value: 0 }, uGrFrame: { value: 0 }, uGrColor: { value: null as THREE.Texture | null }, uGrNormal: { value: null as THREE.Texture | null }, uGrMacro: { value: null as THREE.Texture | null }, uGrFar: { value: null as THREE.Texture | null }, uGrOuter: { value: null as THREE.Texture | null }, uGrNoise: { value: null as THREE.Texture | null }, uGrCrack: { value: null as THREE.Texture | null }, uGrPave: { value: null as THREE.Texture | null }, uGrStones: { value: null as THREE.Texture | null }, uGrLod: { value: new THREE.Vector4() }, uGrSun: { value: new THREE.Vector3(1, 0, 1) } };

  static async load(a: AssetLoader, q: QualitySettings, renderer: THREE.WebGLRenderer): Promise<GroundMaterial> {
    const late: Kind[] = [], part = isSmall(q) ? 0 : 1, get = async (k: Kind): Promise<THREE.Texture> => { const [file, o, plain] = FILES[k]; if (k === 'normal' && isSmall(q)) return stand(plain, true); try { return slim(await a.texture(file + PARTS[part], o)); } catch (e) { console.error('ground:', e); late.push(k); return stand(plain, k === 'color' || k === 'normal', o.srgb); } };
    const [color, normal, macro, far, outer] = await Promise.all([get('color'), get('normal'), get('macro'), get('far'), get('outer')]);
    const m = new GroundMaterial({ color, normal, macro, far, outer, noise: repeat(new THREE.DataTexture(new Uint8Array([128, 128, 255, 0]), 1, 1)), crack: repeat(new THREE.DataTexture(new Uint8Array([255, 0, 0, 255]), 1, 1)), pave: repeat(new THREE.DataTexture(new Uint8Array([128, 128, 128, 128]), 1, 1)), stones: repeat(new THREE.DataArrayTexture(new Uint8Array([255, 0, 0, 255, 128, 128, 128, 128]), 1, 1, 2)) }, q, renderer); for (const k of Object.keys(FILES) as Kind[]) m.have.set(k, part); for (const k of late) void m.again(a, k, part); return m;
  }
  private constructor(readonly textures: GroundTextures, q: QualitySettings, private renderer: THREE.WebGLRenderer) {
    const u = this.uniforms, t = textures; u.uGrColor.value = t.color; u.uGrNormal.value = t.normal; u.uGrMacro.value = t.macro; u.uGrFar.value = t.far; u.uGrOuter.value = t.outer; u.uGrNoise.value = t.noise; u.uGrCrack.value = t.crack; u.uGrPave.value = t.pave; u.uGrStones.value = t.stones;
    const sets = [0, 1, 2] as const; this.near = sets.map((k) => this.make(k)); this.weather = sets.map((k) => this.make(k, true)); this.far = this.make(3); this.short = simpleGround(this.uniforms); this.shortWeather = simpleGround(this.uniforms, true); this.setQuality(q); this.measure(); this.update(0);
  }
  /** A file that could not be had (the loader has tried four times by then) is asked for again after 5, 15 and 45 seconds; until then its stand-in shows. */
  private async again(a: AssetLoader, k: Kind, part: number): Promise<void> {
    for (const s of [5, 15, 45]) { await new Promise((r) => setTimeout(r, s * 1000)); try { this.swap(k, slim(await a.texture(FILES[k][0] + PARTS[part], FILES[k][1]))); return; } catch { /* once more */ } }
  }
  /** The map of slopes comes when a finer quality is chosen and goes when it is left. */
  async fit(a: AssetLoader, q: QualitySettings): Promise<void> {
    const t = this.textures.normal as THREE.CompressedTexture; if (isSmall(q)) { if (t.isCompressedTexture) this.swap('normal', stand(FILES.normal[2], true)); return; }
    if (!t.isCompressedTexture) try { const n = slim(await a.texture(FILES.normal[0] + PARTS[1], FILES.normal[1])); if (this.textures.normal === t) { this.have.set('normal', 1); this.swap('normal', n); } else n.dispose(); } catch (e) { console.error('ground:', e); }
  }
  private swap(k: Kind, t: THREE.Texture): void { const old = this.textures[k]; t.anisotropy = old.anisotropy; this.textures[k] = t; this.uniforms[SLOT[k]].value = t; this.measure(); old.dispose(); }
  /** Texels per tile of the array and per metre of the maps as powers of 2, for the short program. */
  private measure(): void { const w = (t: THREE.Texture): number => (t.image as { width: number }).width, { color, macro, far, outer } = this.textures; this.uniforms.uGrLod.value.set(Math.log2(w(color)), Math.log2(w(macro) / 1440), Math.log2(w(far) / 1440), Math.log2(w(outer) / 3800)); }
  /** How sharp a texture is: 0 a quarter of its full width, 1 half, 2 all of it. */
  private have = new Map<Kind, number>(); private busy = new Set<Kind>();
  /** Brings the next larger level of every texture until it is as sharp as the device may have it. The two arrays go to the card one layer per picture and then take the place of the small ones; the maps are filled up in place, because the grass blades hold them too. */
  async sharpen(a: AssetLoader): Promise<void> {
    const frame = (): Promise<void> => new Promise((f) => { requestAnimationFrame(() => f()); setTimeout(f, 100); });
    for (const k of ['color', 'normal', 'macro', 'far', 'outer'] as const) if (!this.busy.has(k)) {
      this.busy.add(k); try { while (this.have.get(k)! < ((k === 'color' || k === 'normal' ? this.fine : this.large) ? 2 : 1) && (await this.grow(a, k, frame))); } catch (e) { console.error('ground:', e); } finally { this.busy.delete(k); }
    }
  }
  private async grow(a: AssetLoader, k: Kind, frame: () => Promise<void>): Promise<boolean> {
    const now = this.textures[k] as THREE.CompressedTexture, n = this.have.get(k)!, [file, o] = FILES[k]; if (!now.isCompressedTexture) return false;
    const [big, small] = (await Promise.all([a.texture(file + LARGEST[n], o), a.texture(file + PARTS[n], o)])) as THREE.CompressedTexture[]; if (now !== this.textures[k] || n !== this.have.get(k) || big.format !== small.format || big.mipmaps[0].width !== small.mipmaps[0].width * 2) return false;
    const all = [big.mipmaps[0], ...small.mipmaps], { width, height } = big.mipmaps[0]; this.have.set(k, n + 1);
    if ('isCompressedArrayTexture' in small) {
      const depth = (small.image as unknown as { depth: number }).depth, t = new THREE.CompressedArrayTexture(all.filter((m) => m.width > 3 && m.height > 3), width, height, depth, small.format, small.type); /* one layer of a level under 4 × 4 is an error in Chrome 98 */ t.colorSpace = small.colorSpace; t.wrapS = small.wrapS; t.wrapT = small.wrapT; t.minFilter = small.minFilter; t.magFilter = small.magFilter; t.anisotropy = now.anisotropy;
      for (let i = 0; i < depth; i++) { t.addLayerUpdate(i); t.needsUpdate = true; this.renderer.initTexture(t); await frame(); } drop(t); if (now === this.textures[k]) this.swap(k, t); else t.dispose();
    } else { now.dispose(); now.mipmaps = all; Object.assign(now.image, { width, height }); slim(now).needsUpdate = true; this.measure(); await frame(); }
    return true;
  }
  private make(set: GroundSet, weather = false): THREE.MeshStandardMaterial {
    const m = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.9, metalness: 0 }); m.name = NAMES[set]; const core = m.customProgramCacheKey; m.customProgramCacheKey = () => `ground-v10-${set}${weather}` + core.call(m);
    m.onBeforeCompile = (s) => {
      injectCore(s, m); Object.assign(s.uniforms, this.uniforms, lawnBlades); const put = (src: string, from: string | RegExp, to: string): string => { const out = src.replace(from, () => to); if (out === src) throw new Error(`ground material: ${from} not found`); return out; };
      let v = '#undef USE_BATCHING // all tiles are in world space, so the matrix textures are not needed\n' + put(s.vertexShader, '#include <common>', '#include <common>' + (set === 3 ? GROUND_FAR_VERT_PARS : GROUND_VERT_PARS)); if (set !== 3) { v = put(v, '#include <uv_vertex>', '#include <uv_vertex>\nvMat = MAT; vMix = aMix; vPat = uv;'); v = put(v, '#include <project_vertex>', '#include <project_vertex>' + GROUND_VERT_PULL); } s.vertexShader = put(v, '#include <fog_vertex>', '#include <fog_vertex>\nvGw = worldPosition.xyz;');
      s.vertexShader = put(s.vertexShader, '#include <worldpos_vertex>', '#include <worldpos_vertex>\n#if ! ( defined( USE_ENVMAP ) || defined( DISTANCE ) || defined ( USE_SHADOWMAP ) || defined ( USE_TRANSMISSION ) || NUM_SPOT_LIGHT_COORDS > 0 )\nvec4 worldPosition = modelMatrix * vec4( transformed, 1.0 );\n#endif');
      let f = put(s.fragmentShader, '#include <lights_physical_pars_fragment>', '#include <lights_physical_pars_fragment>' + groundPars(set));
      f = put(f, '#include <map_fragment>', 'vec3 grN = normalize( vNormal * mat3( viewMatrix ) ); ground( diffuseColor.rgb, grN ); if ( uGrDebug > 0.0 ) diffuseColor.rgb = grDebug( diffuseColor.rgb );');
      f = put(f, '#include <roughnessmap_fragment>', 'float roughnessFactor = grRough;'); f = put(f, '#include <normal_fragment_maps>', 'normal = normalize( mat3( viewMatrix ) * normalize( grN + grTilt ) );');
      f = put(f, '#include <aomap_fragment>', '#include <aomap_fragment>\nfloat grMirror = mix( grGloss, 1.0, max( grPool, uEmWeather.x ) ); reflectedLight.indirectDiffuse *= grCavity; reflectedLight.indirectSpecular *= mix( grCavity, 1.0, grPool ) * grMirror; reflectedLight.directDiffuse *= grShade; reflectedLight.directSpecular *= grShade * mix( grCavity * grCavity, 1.0, grPool ) * grMirror;');
      s.fragmentShader = `${weather ? '#define GR_WEATHER\n' : ''}${import.meta.env.DEV ? '#define GR_DEBUG\n' : ''}` + f.replace(/#define EM_WET .*/, '#define EM_WET grWet').replace(/#define EM_SNOW .*/, '#define EM_SNOW grSnow');
    };
    return m;
  }
  /** Noise, cracks and the table of stones are made in the ground worker, so that the main thread never waits for them. */
  setMaps(m: GroundMaps): void { const t = this.textures; this.maps = { crack: m.crack, pave: m.pave }; t.noise.dispose(); this.uniforms.uGrNoise.value = t.noise = soft(new THREE.DataTexture(m.noise, NOISE, NOISE)); this.lay(); }
  /** Cracks and stones in the form that the programs of this quality read. */
  private maps: Omit<GroundMaps, 'noise'> | null = null; private small = false;
  private lay(): void {
    const m = this.maps, t = this.textures, u = this.uniforms, n = CRACK, [w, h] = PAVE; if (!m || (this.small ? t.crack : t.stones).image.width > 1) return;
    if (this.small) { t.crack.dispose(); t.pave.dispose(); u.uGrCrack.value = t.crack = soft(new THREE.DataTexture(m.crack, n, n)); u.uGrPave.value = t.pave = slim(repeat(new THREE.DataTexture(m.pave, w, h))); return; }
    const d = new Uint8Array(n * n * 8); d.set(m.crack); for (let y = 0; y < h; y++) d.set(m.pave.subarray(y * w * 4, (y + 1) * w * 4), (n * n + y * n) * 4); t.stones.dispose(); u.uGrStones.value = t.stones = soft(new THREE.DataArrayTexture(d, n, n, 2));
  }
  update(_dt: number): void { const u = this.uniforms, d = G.uEmSunDir.value, l = Math.hypot(d.x, d.z) + 1e-6; u.uGrFrame.value = (u.uGrFrame.value + 1) % 64; u.uGrSun.value.set(d.x / l, d.z / l, Math.min(1.6, l / Math.max(d.y, 0.25))); }
  private fine = true; private large = true;
  setQuality(q: QualitySettings): void { for (const m of [this.short, this.shortWeather]) if ((q.tier === 'low') !== ('GR_BLADES' in m.defines)) { if (q.tier === 'low') m.defines.GR_BLADES = 1; else delete m.defines.GR_BLADES; m.needsUpdate = true; } this.fine = q.textureScale === 1; this.large = q.tier !== 'mini'; this.small = isSmall(q); this.lay(); for (const t of [this.textures.color, this.textures.normal]) setAnisotropy(this.renderer, t, q.anisotropy); }
  dispose(): void { for (const m of [...this.near, ...this.weather, this.far, this.short, this.shortWeather]) m.dispose(); for (const t of Object.values(this.textures)) (t as THREE.Texture).dispose(); }
}
