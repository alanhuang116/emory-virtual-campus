/**
 * Vertex format of all building geometry: 24 bytes, shared by the packer (tools/buildings/pack), the runtime and the dev pages.
 *
 *   aPos  u16×4  position on one lattice for the whole campus (steps of 1/512 m inside cells of 128 m), w = cell  → no seams between chunks
 *   aUv   u16×4  u (low 16 bits), v + 32 m, both 1/512 m; z = u high byte | aux << 8; w = world height of the ground below, 1/128 m, 0 = none;
 *                u = v = 0: taken from the position, along and across the face
 *   aNrm  i16×2  octahedral normal
 *   aEm   u8×4   material, tint, seed, ambient occlusion 0…31 | wall << 5: where the wall this small face belongs to is looking, 0 = no wall,
 *                1 | 2 = ± direction of u, 3 | 4 = ± horizontal part of the normal, 5 | 6 = ± horizontal part of normal × u
 *   aux          angle of the u direction (7 bits) | mirrored (1 bit)
 * Walls whose windows are drawn by the shader (massing of buildings nobody has modelled yet, facade.glsl.ts) carry wall = 7 and use
 *   aux = width of a bay, 1/32 m;  aUv.w = height of a storey, 1/32 m | (first row of windows + 4 | number of rows << 4, 15 = up to the top) << 8;  seed = style << 4 | variant;
 *   instead of ambient occlusion: height of v = 0 above the ground, (metres + 2) · 4;  u starts a new multiple of 64 m at the left edge of the first bay, v = 0 is the ground floor.
 *   Wall = 7 on a roof: the tint covers 1/2.5 … 2.5 instead of ± 20 %.
 * Glass uses the same slots differently:
 *   aUv   u + 64 m from the middle of the room; v + 32 m above its floor; z = width of the room in 1/8 m | aux << 8; w = height of the window head | ceiling << 8, 1/16 m
 *   aEm   material, use (uses.ts) | openness << 4, seed of the room, number of the window
 *   aux   position inside the pane, 2 + 2 bits (thirds) | number of the pane << 4
 */
export const STEP = 512, CELL = 128, U0 = 16384, V0 = 32, HSTEP = 128, G0 = 64;
export const ORIGIN: readonly [number, number, number] = [-1792, -128, -2304];
export const STREAMS = [['aPos', 4, 2], ['aUv', 4, 2], ['aNrm', 2, 2], ['aEm', 4, 1]] as const;

export interface Encoded { n: number; aPos: Uint16Array; aUv: Uint16Array; aNrm: Int16Array; aEm: Uint8Array }
export interface Raw {
  n: number; pos: ArrayLike<number>; nrm: ArrayLike<number>; uv: ArrayLike<number>; em: ArrayLike<number>;
  /** 0…255 per vertex, see `aux`. */ aux?: ArrayLike<number>;
  /** World height of the ground, metres. */ h?: ArrayLike<number>;
  /** Massing only, four bytes per vertex: bay and storey in 1/32 m, rows, 1 = wall with drawn windows | 2 = roof with wide tint | 0. */ fac?: ArrayLike<number>;
  /** Glass only, three numbers per vertex, metres: width of the room, ceiling height, height of the window head. */ room?: ArrayLike<number>;
}

const clamp = (v: number, a: number, b: number) => (v < a ? a : v > b ? b : v);

/** Default direction of u for a normal: horizontal, to the right seen from outside; east on level faces. */
export function uAxis(nx: number, ny: number, nz: number): [number, number, number] {
  const l = Math.hypot(nx, nz); return Math.abs(ny) > 0.985 || l < 1e-6 ? [1, 0, 0] : [nz / l, 0, -nx / l];
}

/** Pack the direction of increasing u (any vector, world space) into `aux`. */
export function packTangent(n: [number, number, number], t: [number, number, number], mirrored: boolean): number {
  const a = uAxis(...n), b = [n[1] * a[2] - n[2] * a[1], n[2] * a[0] - n[0] * a[2], n[0] * a[1] - n[1] * a[0]];
  const ang = Math.atan2(t[0] * b[0] + t[1] * b[1] + t[2] * b[2], t[0] * a[0] + t[1] * a[1] + t[2] * a[2]);
  return (Math.round(ang / (2 * Math.PI) * 128) & 127) | (mirrored ? 128 : 0);
}

/** A building's own axes: turned by `angle` (cos, sin) about its origin. Pages are stored in these axes because walls then compress far better. */
export interface Frame { start: number; cos: number; sin: number; x: number; y: number; z: number }
/** Bring positions and normals of vertices [start, end) from the frame of their building to the campus lattice, in place. */
export function toCampus(f: Frame, end: number, aPos: Uint16Array, aNrm?: Int16Array): void {
  for (let i = f.start; i < end; i++) {
    const o = i * 4, w = aPos[o + 3], a = aPos[o] / STEP + ((w & 31) - 16) * CELL, b = aPos[o + 1] / STEP + ((w >> 10) - 32) * CELL, c = aPos[o + 2] / STEP + (((w >> 5) & 31) - 16) * CELL;
    put(aPos, o, a * f.cos + c * f.sin + f.x, b + f.y, c * f.cos - a * f.sin + f.z);
    if (aNrm) { const j = i * 2, x0 = aNrm[j] / 32767, z0 = aNrm[j + 1] / 32767, y = 1 - Math.abs(x0) - Math.abs(z0); let x = x0, z = z0; if (y < 0) { x = (1 - Math.abs(z0)) * (x0 < 0 ? -1 : 1); z = (1 - Math.abs(x0)) * (z0 < 0 ? -1 : 1); } oct(aNrm, j, x * f.cos + z * f.sin, y, z * f.cos - x * f.sin, 32767); }
  }
}
function put(a: Uint16Array, o: number, x: number, y: number, z: number): void {
  const X = Math.round((x - ORIGIN[0]) * STEP), Y = Math.round((y - ORIGIN[1]) * STEP), Z = Math.round((z - ORIGIN[2]) * STEP), n = CELL * STEP; a[o] = X; a[o + 1] = Y; a[o + 2] = Z; a[o + 3] = Math.floor(X / n) | Math.floor(Z / n) << 5 | Math.floor(Y / n) << 10;
}
/** y is the folded axis: walls and roofs keep the exact horizontal direction. */
export function oct(o: Int16Array, at: number, x: number, y: number, z: number, scale: number, step = 1): void {
  const s = Math.abs(x) + Math.abs(y) + Math.abs(z) || 1; x /= s; y /= s; z /= s; let a = x, b = z; if (y < 0) { a = (1 - Math.abs(z)) * (x < 0 ? -1 : 1); b = (1 - Math.abs(x)) * (z < 0 ? -1 : 1); }
  o[at] = Math.max(-32767, Math.min(32767, Math.round((a * scale) / step) * step)); o[at + 1] = Math.max(-32767, Math.min(32767, Math.round((b * scale) / step) * step));
}

export function encode(r: Raw): Encoded {
  const { n } = r, o: Encoded = { n, aPos: new Uint16Array(n * 4), aUv: new Uint16Array(n * 4), aNrm: new Int16Array(n * 2), aEm: new Uint8Array(n * 4) };
  for (let i = 0; i < n; i++) {
    const q = [0, 0, 0], c = [0, 0, 0];
    for (let k = 0; k < 3; k++) { const v = Math.max(0, Math.round((r.pos[i * 3 + k] - ORIGIN[k]) * STEP)); c[k] = Math.floor(v / (CELL * STEP)); q[k] = v - c[k] * CELL * STEP; }
    if (c[0] > 31 || c[2] > 31 || c[1] > 63) throw new Error(`vertex outside the campus: ${r.pos[i * 3]}, ${r.pos[i * 3 + 1]}, ${r.pos[i * 3 + 2]}`);
    o.aPos.set([q[0], q[1], q[2], c[0] | c[2] << 5 | c[1] << 10], i * 4);
    const v = clamp(Math.round((r.uv[i * 2 + 1] + V0) * STEP), 0, 65535), aux = r.aux ? r.aux[i] & 255 : 0;
    if (r.room) o.aUv.set([clamp(Math.round((r.uv[i * 2] + G0) * STEP), 0, 65535), v, clamp(Math.round(r.room[i * 3] * 8), 1, 255) | aux << 8, clamp(Math.ceil(r.room[i * 3 + 2] * 16), 1, 255) | clamp(Math.round(r.room[i * 3 + 1] * 16), 1, 255) << 8], i * 4);
    else { const u = clamp(Math.round((r.uv[i * 2] + U0) * STEP), 0, 0xffffff); o.aUv.set([u & 0xffff, v, (u >>> 16) | aux << 8, r.h ? clamp(Math.round(r.h[i] * HSTEP), 0, 65535) : 0], i * 4); }
    oct(o.aNrm, i * 2, r.nrm[i * 3], r.nrm[i * 3 + 1], r.nrm[i * 3 + 2], 32767);
    for (let k = 0; k < 4; k++) o.aEm[i * 4 + k] = r.em[i * 4 + k];
    if (!r.room) o.aEm[i * 4 + 3] = Math.round((r.em[i * 4 + 3] / 255) * 31) | (r.fac?.[i * 4 + 3] ? 224 : 0);
    if (r.fac?.[i * 4 + 3] === 1) { o.aUv[i * 4 + 2] = (o.aUv[i * 4 + 2] & 255) | r.fac[i * 4] << 8; o.aUv[i * 4 + 3] = r.fac[i * 4 + 1] | r.fac[i * 4 + 2] << 8; }
  }
  return o;
}

export const DECODE = /* glsl */ `
#undef USE_BATCHING
attribute vec4 aPos; attribute vec4 aUv; attribute vec2 aNrm; attribute vec4 aEm;
vec3 bPosition() { return aPos.xyz * ${(1 / STEP).toFixed(12)} + vec3( mod( aPos.w, 32.0 ), floor( aPos.w / 1024.0 ), mod( floor( aPos.w / 32.0 ), 32.0 ) ) * ${CELL}.0 + vec3( ${ORIGIN.map((v) => v.toFixed(1)).join(', ')} ); }
vec3 bNormal() { vec3 n = vec3( aNrm.x, 1.0 - abs( aNrm.x ) - abs( aNrm.y ), aNrm.y ); if ( n.y < 0.0 ) n.xz = ( 1.0 - abs( n.zx ) ) * vec2( n.x < 0.0 ? -1.0 : 1.0, n.z < 0.0 ? -1.0 : 1.0 ); return normalize( n ); }
vec3 bAxis( vec3 n ) { return abs( n.y ) > 0.985 ? vec3( 1.0, 0.0, 0.0 ) : normalize( vec3( n.z, 0.0, - n.x ) ); }
`;
