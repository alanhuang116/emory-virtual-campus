import type { AssetLoader } from '../../core/types.ts';
import { loadPlaces } from '../props/places.ts';
import type { Habitat } from './habitat.ts';
import { len2 } from './num.ts';

/** Tables: height of the top and half of its width, metres. Benches are only places where somebody may sit and eat. Lamps along the footpaths: height of the light. The measures are those of the models (tools/props/furniture.py). */
const TABLE: Record<string, [number, number]> = { table_round: [0.74, 0.32], table_square: [0.74, 0.3], table_teak: [0.72, 0.34], table_picnic: [0.74, 0.36] }, BENCH: Record<string, 1> = { bench: 1, bench_new: 1, bench_low: 1, bench_white: 1, bench_stone: 1 }, LAMP: Record<string, number> = { lamp: 4.12, lamp_glass: 4.12, lamp_tall: 4.72 };

/** What draws animals to the works of man: tables and benches with their crumbs, lamps with their light. Taken from the list of the street furniture. */
export class Spots {
  /** four numbers each: x, height of the table top (0: a bench), z, half its width */ seats = new Float32Array(0); /** x, height of the light, z */ lamps = new Float32Array(0);
  async load(assets: Pick<AssetLoader, 'bytes'>, height: (x: number, z: number) => number): Promise<void> {
    const p = await loadPlaces(assets), s: number[] = [], l: number[] = []; for (let i = 0; i < p.n; i++) {
      const k = p.types[p.type[i]], t = TABLE[k], b = BENCH[k], h = LAMP[k]; if (!t && !b && !h) continue; const x = p.x[i] / 100, z = p.z[i] / 100, y = height(x, z) + p.up[i] / 1000, sy = p.sy[i] / 1000; if (h) l.push(x, y + h * sy, z); else s.push(x, t ? y + t[0] * sy : 0, z, t ? (t[1] * p.sx[i]) / 1000 : 0);
    }
    this.seats = new Float32Array(s); this.lamps = new Float32Array(l);
  }
  /** Is there anything to eat within r metres? */
  any(x: number, z: number, r: number): boolean { const S = this.seats; for (let i = 0; i < S.length; i += 4) if ((S[i] - x) ** 2 + (S[i + 2] - z) ** 2 < r * r) return true; return false; }
  /** A table or bench between r0 and r1 metres from the visitor, by chance; an empty bench seldom. Its place in `seats`, −1: none. */
  pick(H: Habitat, r0: number, r1: number): number {
    const S = this.seats; let best = -1, sum = 0; for (let i = 0; i < S.length; i += 4) { const d = len2(S[i] - H.fx, S[i + 2] - H.fz); if (d < r0 || d > r1) continue; const w = S[i + 3] || H.passer(S[i], S[i + 2], 1.1) >= 0 ? 1 : 0.12; sum += w; if (H.rnd() * sum < w) best = i; } return best;
  }
}
