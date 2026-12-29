import type { Gender, MeshData } from './data.ts';

/**
 * The ring finger and the little finger.  A figure has bones for its thumb, its index finger and its middle finger; those of the middle finger carry the other two as well.
 * But their knuckles lie further back. Turned about the middle finger's, they would fold into themselves in a fist: the tip of the little finger would be five centimetres from its place, and one would look into the hand where it begins.
 * So every corner of the two is marked when a figure is unpacked (which finger, in sevenths, for the skin between two fingers belongs to both), and the shader puts it where a knuckle of its own would have carried it.
 * All bodies of one gender have the same hands, which Rocketbox made with all five fingers; the numbers here are theirs, in millimetres from the middle knuckle of the left hand (the right one is its mirror image).
 */
type P = readonly [number, number, number];
export const HANDS: Record<Gender, { knuckle: P; wrist: P; fingers: readonly (readonly [P, P, P])[]; /** Corners between the fingers whose share is not what the distances say: place, sevenths of the ring finger and of the little one. */ web: readonly (readonly number[])[] }> = {
  m: { knuckle: [646.4, 976.5, 111.2], wrist: [-58.8, 69, -30.3], fingers: [[[0, 0, 0], [13.7, -34.1, 9.8], [20.4, -60.8, 17.2]], [[0.6, -1.9, -22.6], [10.1, -32.9, -13.5], [14.7, -56, -6.9]], [[-6.9, -3.9, -42.8], [-3.6, -31.9, -35.8], [-2.5, -46.7, -32]]],
    web: [[-20, -9, -9, 2, 0], [-19, -8, -28, 7, 0], [-16, -8, -31, 7, 0], [-14, -13, -10, 5, 0], [-11, -10, -31, 3, 4], [-9, -14, -26, 7, 0], [-4, -14, -30, 6, 1], [-2, -8, -32, 4, 3], [-1, 2, -35, 3, 4], [3, -16, -7, 7, 0], [3, -10, -7, 2, 0], [3, -2, -8, 5, 0]] },
  f: { knuckle: [577.1, 994, 66.1], wrist: [-52.7, 69.1, -35.5], fingers: [[[0, 0, 0], [17.5, -37.5, 10.8], [25.7, -63.7, 18.1]], [[0.9, -4.2, -22.4], [15.8, -38.5, -12], [20.3, -58.9, -6]], [[-4.8, -6.9, -41.9], [0.3, -35.6, -35.1], [1.6, -51, -31]]],
    web: [[-14, -11, -8, 2, 0], [-9, -11, -30, 7, 0], [-4, -14, -29, 3, 4], [0, 4, -35, 0, 7], [2, -20, -28, 6, 1], [2, 11, -19, 3, 0], [3, -16, -29, 5, 2], [4, -3, -32, 4, 3], [8, -17, -6, 2, 0], [12, -6, -7, 5, 0]] },
};
/** The bones of the left hand and of the middle finger; those of the right hand come ten later. */
const HAND = 13, MID1 = 18, MID2 = 19;

/** Distance from p to the line from a to b, or, `on`, to one that goes on beyond b for ever. */
function away(p: P, a: P, b: P, on = false): number {
  const x = b[0] - a[0], y = b[1] - a[1], z = b[2] - a[2], t = Math.max(0, ((p[0] - a[0]) * x + (p[1] - a[1]) * y + (p[2] - a[2]) * z) / (x * x + y * y + z * z)), k = on ? t : Math.min(1, t); return Math.hypot(p[0] - a[0] - k * x, p[1] - a[1] - k * y, p[2] - a[2] - k * z);
}
const soft = (d: number): number => { const t = Math.min(1, Math.max(0, d / 4 + 0.5)); return t * t * (3 - 2 * t); };

/** Marks the corners of the two fingers in the numbers of their bones, of which only six bits of eight are needed: bits 6, 7 and 14 say how many sevenths belong to the ring finger, 15, 22 and 23 how many to the little one, 30 whether it is a woman's hand. */
export function fingers(m: MeshData, g: Gender): void {
  const { knuckle, wrist, fingers: F, web } = HANDS[g], J = m.joints, W = m.weights, P = m.position, back = F.map((f): P => [f[0][0] + (wrist[0] - f[0][0]) * 0.6, f[0][1] + (wrist[1] - f[0][1]) * 0.6, f[0][2] + (wrist[2] - f[0][2]) * 0.6]), tip = F.map((f): P => [2 * f[2][0] - f[1][0], 2 * f[2][1] - f[1][1], 2 * f[2][2] - f[1][2]]);
  for (let v = 0, o = 0; v < m.vertices; v++, o += 4) {
    let side = 0; for (let k = 0; k < 4; k++) if (W[o + k]) { const j = J[o + k]; if (j === MID1 || j === MID2) side = 1; else if (j === MID1 + 10 || j === MID2 + 10) side = -1; } if (!side) continue;
    const p: P = [((P[o] / 65535) * 2200 - 1100) * side - knuckle[0], (P[o + 1] / 65535) * 2200 - 50 - knuckle[1], (P[o + 2] / 65535) * 2200 - 1100 - knuckle[2]], d = F.map((f, i) => Math.min(away(p, back[i], f[0]), away(p, f[0], f[1]), away(p, f[1], f[2]), away(p, f[2], tip[i], true))), known = web.find((w) => Math.hypot(p[0] - w[0], p[1] - w[1], p[2] - w[2]) < 1.4), a = soft(d[0] - d[1]), b = soft(d[1] - d[2]);
    const ring = known ? known[3] : Math.round(a * (1 - b) * 7), little = known ? known[4] : Math.round(a * b * 7); if (!ring && !little) continue;
    J[o] |= (ring & 3) << 6; J[o + 1] |= ((ring >> 2) << 6) | ((little & 1) << 7); J[o + 2] |= (little >> 1) << 6; if (g === 'f') J[o + 3] |= 64;
  }
}

const vec = (a: P, b: P): string => `vec3( ${[0, 1, 2].map((k) => ((a[k] - b[k]) / 1000).toFixed(5)).join(', ')} )`;
/** Between the knuckles of the middle finger and those of the two others, first and second joint. */
const apart = (g: Gender, joint: number): string => { const [m, r, l] = HANDS[g].fingers; return `${vec(r[joint], m[joint])} * part.x + ${vec(l[joint], m[joint])} * part.y`; };
/** What the two fingers are out of place: over the distance between two knuckles, the turn of the hand and that of the bone differ. Needs ppHalf and ppTurn (people.ts). */
export const FINGERS_GLSL = /* glsl */ `
vec3 ppFinger( uint x, ivec4 j, vec4 w, int row ) {
	int h = j.x < 20 ? ${HAND} : ${HAND + 10}; vec2 part = vec2( float( ( ( x >> 6 ) & 3u ) | ( ( x >> 12 ) & 4u ) ), float( ( ( x >> 15 ) & 1u ) | ( ( x >> 21 ) & 6u ) ) ) / 7.0;
	bool f = ( ( x >> 30 ) & 1u ) != 0u; vec3 a = f ? ${apart('f', 0)} : ${apart('m', 0)}, b = f ? ${apart('f', 1)} : ${apart('m', 1)}; if ( h != ${HAND} ) { a.x = - a.x; b.x = - b.x; }
	vec4 q = ppHalf( texelFetch( uPose, ivec2( h, row ), 0 ).xxyy ) / 32767.0, q1 = ppHalf( texelFetch( uPose, ivec2( h + ${MID1 - HAND}, row ), 0 ).xxyy ) / 32767.0, q2 = ppHalf( texelFetch( uPose, ivec2( h + ${MID2 - HAND}, row ), 0 ).xxyy ) / 32767.0;
	vec3 one = ppTurn( q, a ) - ppTurn( q1, a ), two = one + ppTurn( q1, b ) - ppTurn( q2, b ); return one * dot( w, vec4( equal( j, ivec4( h + ${MID1 - HAND} ) ) ) ) + two * dot( w, vec4( equal( j, ivec4( h + ${MID2 - HAND} ) ) ) );
}
`;
