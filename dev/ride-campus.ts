// The real campus of ride-world.ts, read from the disk: for measurements in node.
// @ts-expect-error the project has no types of node
import { readFileSync } from 'node:fs';
// @ts-expect-error the project has no types of node
import { gunzipSync } from 'node:zlib';
import { makeWorld, type Files, type Real } from './ride-world.ts';
export type { Real, Thing } from './ride-world.ts';

const read = (path: string): ArrayBuffer => { const raw = readFileSync(`public/assets/${path}`), b = raw[0] === 0x1f && raw[1] === 0x8b ? gunzipSync(raw) : raw; return b.buffer.slice(b.byteOffset, b.byteOffset + b.byteLength) as ArrayBuffer; };
export const files: Files = { bytes: async (p) => read(p), json: async <T>(p: string): Promise<T> => JSON.parse(new TextDecoder().decode(read(p))) as T };
const made = new Map<boolean, Promise<Real>>();
/** One campus with the plates of ride-seal.ts and one without them, each made once. */
export const campusWorld = (plugged = true): Promise<Real> => { let R = made.get(plugged); if (!R) made.set(plugged, (R = makeWorld(files, plugged))); return R; };
