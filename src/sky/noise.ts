import * as THREE from 'three';
import { pace } from '../core/pace.ts';
import { slim } from '../core/slim.ts';

/**
 * Tileable noise the clouds are made of, computed ahead of time by tools/sky/noise_gen.ts (saves about a second of shader compilation at start-up).
 * shape: billowy cumulus bodies; detail: cauliflower cells; weather map: r cumulus field and g stratus field, both equalised so that
 * `value > 1 − c` covers the fraction c, b height variation, a slow variation; cirrus: r streaks, g soft veil, b patchiness.
 *
 * There are two files: a small one, with which every visit begins and small devices stay, and the same noise twice as fine for the others, which comes later.
 */
export const SHAPE_SIZE = 96, DETAIL_SIZE = 56, WEATHER_SIZE = 256, CIRRUS_SIZE = 512;
/** The volumes are stored in steps of this size. */
export const NOISE_STEP = 3;
/** `size` and `step` of shape, detail, weather map and cirrus; tools/sky/bake_noise.mjs writes them like this. */
const FILES = {
  small: { path: 'sky/noise-small.bin.gz', size: [48, 28, 128, 256], step: [6, 6, 3, 5] },
  fine: { path: 'sky/noise.bin.gz', size: [SHAPE_SIZE, DETAIL_SIZE, WEATHER_SIZE, CIRRUS_SIZE], step: [NOISE_STEP, NOISE_STEP, 1, 1] },
};

export const DECK = 48;
/** Mean of the lowest and the highest layer of a volume, which touch each other, at the resolution of `deck`. */
function sheet(d: Uint8Array, s: number, out: Uint8Array): void {
  const m = s / DECK; for (let y = 0; y < DECK; y++) for (let x = 0; x < DECK; x++) { let t = 0; for (let c = 0; c < 2 * m; c++) for (let b = 0; b < m; b++) for (let a = 0; a < m; a++) t += d[(((c + s - m) % s) * s + y * m + b) * s + x * m + a]; out[y * DECK + x] = t / (2 * m * m * m); }
}

export class CloudNoise {
  shape!: THREE.Data3DTexture; detail!: THREE.Data3DTexture; weather!: THREE.DataTexture; cirrus!: THREE.DataTexture;
  /** The weather map (four bytes a point) for whoever looks for a gap between the clouds; null when it has been let go. */
  field: { size: number; data: Uint8Array } | null = null;
  /** The lowest sheet of `shape` at its second finest level, DECK x DECK points: thick and thin parts of a closed deck. */
  readonly deck = new Uint8Array(DECK * DECK);
  private constructor(readonly fine: boolean) {}
  /** Mip levels by which the shaders have to look finer than they would in the fine noise. */
  get coarser(): number { return this.fine ? 0 : 1; }

  /** In portions: the page goes on listening meanwhile. */
  static async load(bytes: (path: string) => Promise<ArrayBuffer>, fine: boolean): Promise<CloudNoise> {
    const { path, size, step } = FILES[fine ? 'fine' : 'small'], src = new Uint8Array(await bytes(path)), n = new CloudNoise(fine); let at = 0;
    /** Undo the Lorenzo predictor of the packer: running sums along x, y and z. */
    const plane = async (s: number, depth: number, out: Uint8Array, stride: number, channel: number, k: number): Promise<void> => {
      const row = s * stride, sheet = s * row; let o = channel;
      for (let z = 0; z < depth; z++) { for (let y = 0; y < s; y++) { let run = 0; for (let x = 0; x < s; x++, o += stride) { run += src[at++]; out[o] = run + (y ? out[o - row] : 0) + (z ? out[o - sheet] - (y ? out[o - sheet - row] : 0) : 0); } } if (z % 8 === 7) await pace(); }
      if (k > 1) for (let i = channel; i < out.length; i += stride) out[i] *= k; await pace();
    };
    const volume = async (s: number, k: number): Promise<THREE.Data3DTexture> => { const d = new Uint8Array(s * s * s); await plane(s, s, d, 1, 0, k); if (k === step[0] && s === size[0]) sheet(d, s, n.deck); const t = new THREE.Data3DTexture(d, s, s, s); t.format = THREE.RedFormat; t.wrapS = t.wrapT = t.wrapR = THREE.RepeatWrapping; t.unpackAlignment = 1; return finish(t); };
    const flat = async (s: number, channels: number, k: number): Promise<THREE.DataTexture> => { const d = new Uint8Array(s * s * 4); for (let c = 0; c < channels; c++) await plane(s, 1, d, 4, c, k); const t = new THREE.DataTexture(d, s, s, THREE.RGBAFormat); t.wrapS = t.wrapT = THREE.RepeatWrapping; return finish(t); };
    n.shape = await volume(size[0], step[0]); n.detail = await volume(size[1], step[1]); n.weather = await flat(size[2], 4, step[2]); n.cirrus = await flat(size[3], 3, step[3]); n.cirrus.anisotropy = 4; n.field = { size: size[2], data: n.weather.image.data as Uint8Array };
    if (at !== src.length) throw new Error(`${path}: expected ${at} bytes, got ${src.length}; run tools/sky/bake_noise.mjs`); return n;
  }
  get textures(): THREE.Texture[] { return [this.shape, this.detail, this.weather, this.cirrus]; }
  dispose(): void { for (const t of this.textures) t.dispose(); this.field = null; }
}
function finish<T extends THREE.Texture>(t: T): T { t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return slim(t); }
