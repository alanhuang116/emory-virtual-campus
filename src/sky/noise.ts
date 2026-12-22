import * as THREE from 'three';

/**
 * Tileable noise the clouds are made of, computed ahead of time by tools/sky/noise_gen.ts (saves about a second of shader compilation at start-up).
 * shape: billowy cumulus bodies; detail: cauliflower cells; weather map: r cumulus field and g stratus field, both equalised so that
 * `value > 1 − c` covers the fraction c, b height variation, a slow variation; cirrus: r streaks, g soft veil, b patchiness.
 */
export const SHAPE_SIZE = 96, DETAIL_SIZE = 56, WEATHER_SIZE = 256, CIRRUS_SIZE = 512;
/** The volumes are stored in steps of this size. */
export const NOISE_STEP = 3;
export const NOISE_FILE = 'sky/noise.bin.gz';

export class CloudNoise {
  readonly shape: THREE.Data3DTexture; readonly detail: THREE.Data3DTexture; readonly weather: THREE.DataTexture; readonly cirrus: THREE.DataTexture;

  constructor(buffer: ArrayBuffer) {
    const src = new Uint8Array(buffer); let at = 0;
    /** Undo the Lorenzo predictor of the packer: running sums along x, y and z. */
    const plane = (s: number, depth: number, out: Uint8Array, stride: number, channel: number) => {
      const row = s * stride, sheet = s * row; let o = channel;
      for (let z = 0; z < depth; z++) for (let y = 0; y < s; y++) { let run = 0; for (let x = 0; x < s; x++, o += stride) { run += src[at++]; out[o] = run + (y ? out[o - row] : 0) + (z ? out[o - sheet] - (y ? out[o - sheet - row] : 0) : 0); } }
    };
    const volume = (s: number) => { const d = new Uint8Array(s * s * s); plane(s, s, d, 1, 0); for (let i = 0; i < d.length; i++) d[i] *= NOISE_STEP; const t = new THREE.Data3DTexture(d, s, s, s); t.format = THREE.RedFormat; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; return this.finish(t); };
    const flat = (s: number, channels: number) => { const d = new Uint8Array(s * s * 4); for (let c = 0; c < channels; c++) plane(s, 1, d, 4, c); const t = new THREE.DataTexture(d, s, s, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; return this.finish(t); };
    this.shape = volume(SHAPE_SIZE); this.detail = volume(DETAIL_SIZE); this.weather = flat(WEATHER_SIZE, 4); this.cirrus = flat(CIRRUS_SIZE, 3); this.cirrus.anisotropy = 4;
    if (at !== src.length) throw new Error(`${NOISE_FILE}: expected ${at} bytes, got ${src.length}; run tools/sky/bake_noise.mjs`);
  }
  private finish<T extends THREE.Texture>(t: T): T { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t; }
}
