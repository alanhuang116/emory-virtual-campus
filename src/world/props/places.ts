import type { AssetLoader } from '../../core/types.ts';

/** What tools/props/pack_places.py knows: things, wires between poles, and the lanes the traffic uses. World units (X east, Z south). */
export interface RoadHead { n: number[]; kind: number[]; v: number[]; j: number[]; g: number[]; r: number[]; io: number[]; rank: number[]; lane: number[]; next: [number, number][][]; cross: number[][]; hit: number[][]; stops: [number, number][] }
export interface Sight { i: number; id: string; kind: 'art' | 'board' | 'phone' | 'repair' | 'monument' | 'directory' | 'shelter' }
export interface Places {
  n: number; types: string[]; texts: string[]; sights: Sight[]; names: Record<string, string>; road: RoadHead;
  type: Uint8Array; /** centimetres */ x: Int32Array; z: Int32Array; /** millimetres above the plain height grid */ up: Int16Array; /** 0…65535 = one turn */ heading: Uint16Array; /** thousandths */ sx: Uint16Array; sy: Uint16Array;
  /** n reds, n greens, n blues */ color: Uint8Array; bits: Uint8Array; a: Uint8Array; b: Uint8Array; /** rise per metre × 10000 along the thing's own X and Z */ slope: Int16Array; slope2: Int16Array; /** 1 stands square on the ground, 2 follows the slopes, 4 only in autumn, 8 the first scale number is width and depth, 16 only by day and in fair weather, 32 only in winter and spring, 64 only in summer and autumn */ flags: Uint8Array;
  /** x0 z0 is stored as x0, y0(north) … in centimetres: [x0, y0, x1, y1] */ wire: Int32Array; /** 0 signal span, 1 wooden poles, 2 steel monopoles */ wirekind: Uint8Array;
  /** [x, z] of every lane point in centimetres, lane after lane */ lane: Int32Array; /** bridge deck above the terrain grid, millimetres */ lanelift: Int16Array;
}
const ARRAYS = { u1: Uint8Array, u2: Uint16Array, i2: Int16Array, i4: Int32Array } as const;

export async function loadPlaces(assets: Pick<AssetLoader, 'bytes'>, path = 'props/places.bin.gz'): Promise<Places> {
  const b = await assets.bytes(path), len = new DataView(b).getUint32(0, true), h = JSON.parse(new TextDecoder().decode(new Uint8Array(b, 4, len))) as Record<string, unknown> & { planes: [string, keyof typeof ARRAYS, number, number][] };
  for (const [name, type, at, n] of h.planes) h[name] = new ARRAYS[type](b, 4 + len + at, n); return h as unknown as Places;
}
