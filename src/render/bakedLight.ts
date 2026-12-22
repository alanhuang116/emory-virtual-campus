import * as THREE from 'three';
import type { AssetLoader } from '../core/types.ts';
import type { WorldInfo } from '../world/terrainData.ts';
import { G } from './globals.ts';

interface Vis { file: string; size: [number, number, number]; /** Quantisation of the stored values. */ step: number; boxXZ: [number, number, number, number]; h0: number; hMax: number }
interface Bounce { file: string; size: [number, number]; boxXZ: [number, number, number, number]; groundOffset: number; groundScale: number }

function rgba(data: ArrayBuffer, w: number, h: number): THREE.DataTexture {
  const t = new THREE.DataTexture(new Uint8Array(data), w, h); t.minFilter = t.magFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
}

/** Stored channel after channel, every layer as the difference to the one below, in steps of `step` (tools/geo/build_light.py): half the download of the plain volume. */
function volume(b: ArrayBuffer, [w, h, d]: [number, number, number], step: number): Uint8Array {
  const a = new Uint8Array(b), n = w * h, out = new Uint8ClampedArray(n * d * 4); let i = 0;
  for (let c = 0; c < 4; c++) for (let k = 0; k < d; k++) for (let o = k * n * 4 + c, e = i + n; i < e; i++, o += 4) { if (k) a[i] += a[i - n]; out[o] = a[i] * step; }
  return new Uint8Array(out.buffer);
}

interface Lamps { file: string; size: [number, number]; boxXZ: [number, number, number, number] }

/** Pools of light under the campus lamps (tools/geo/bake_lamps.py). Can arrive late; nothing waits for it. */
export async function loadLamps(assets: Pick<AssetLoader, 'json' | 'bytes'>): Promise<void> {
  const w = await assets.json<WorldInfo & { lamps?: Lamps }>('world/world.json'), l = w.lamps; if (!l) return;
  const t = new THREE.DataTexture(new Uint8Array(await assets.bytes(l.file)), ...l.size, THREE.RedFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
  G.uEmLampTex.value = t; G.uEmLampBox.value.set(l.boxXZ[0], l.boxXZ[1], 1 / (l.boxXZ[2] - l.boxXZ[0]), 1 / (l.boxXZ[3] - l.boxXZ[1]));
}

/** Sky visibility and light bounce for the core box. After this resolves every lit material uses them. */
export async function loadBakedLight(assets: Pick<AssetLoader, 'json' | 'bytes'>): Promise<void> {
  const w = await assets.json<WorldInfo & { visibility: Vis; bounce: Bounce }>('world/world.json'), v = w.visibility, b = w.bounce;
  const [vis, bounce] = await Promise.all([assets.bytes(v.file), assets.bytes(b.file)]);
  const t = new THREE.Data3DTexture(volume(vis, v.size, v.step), ...v.size); t.format = THREE.RGBAFormat; t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true;
  const [x0, z0, x1, z1] = b.boxXZ;
  G.uEmBounceTex.value = rgba(bounce, ...b.size); G.uEmBounceBox.value.set(x0, z0, 1 / (x1 - x0), 1 / (z1 - z0));
  G.uEmVisTex.value = t; G.uEmVisGround.value.set(b.groundOffset, b.groundScale, 1 / Math.log2(1 + v.hMax / v.h0), 1);
}
