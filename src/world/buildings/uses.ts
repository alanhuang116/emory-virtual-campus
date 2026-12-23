/**
 * What goes on behind the windows: which room pictures a use may show, how deep its rooms are, how many are lit at which hour, lamp colour, blinds.
 * The kit writes the use as the tint of a pane (docs/buildings/KIT.md); the packer turns it into an index into this list.
 */
export const PICTURE = { office: 0, meeting: 2, classroom: 3, lab: 5, stacks: 6, reading: 7, lobby: 8, corridor: 9, bedroom: 10, lounge: 12, hall: 13, stained: 14, trees: 15 } as const;

export interface Use {
  /** First picture and number of pictures. */ pictures: [number, number];
  /** Metres: depth of a room, its usual width. */ depth: number; width: number;
  /** Share of windows whose blind is lowered. */ blinds: number;
  lamp: [number, number, number];
  /** Share of rooms with the lights on: [hour, share]…, joined linearly, round the clock. */ lit: [number, number][];
}
const COOL: Use['lamp'] = [0.97, 1, 1.02], CREAM: Use['lamp'] = [1.62, 1.1, 0.72], NEUTRAL: Use['lamp'] = [1.08, 1, 0.87], WARM: Use['lamp'] = [1.2, 0.98, 0.72];

export const USES: Record<string, Use> = {
  office: { pictures: [0, 3], depth: 4.6, width: 4, blinds: 0.12, lamp: NEUTRAL, lit: [[0, 0.07], [6, 0.05], [8, 0.62], [17, 0.68], [19, 0.42], [21, 0.24], [23, 0.1]] },
  classroom: { pictures: [3, 2], depth: 7.2, width: 8.5, blinds: 0.15, lamp: COOL, lit: [[0, 0.05], [7, 0.1], [8, 0.8], [17, 0.75], [20, 0.5], [22, 0.12]] },
  lab: { pictures: [5, 1], depth: 7, width: 6.6, blinds: 0.2, lamp: COOL, lit: [[0, 0.4], [6, 0.3], [8, 0.9], [18, 0.85], [21, 0.6]] },
  library: { pictures: [6, 2], depth: 8, width: 7.4, blinds: 0.05, lamp: NEUTRAL, lit: [[0, 0.8], [3, 0.4], [6, 0.4], [8, 0.95], [23, 0.95]] },
  lobby: { pictures: [8, 2], depth: 8, width: 8, blinds: 0, lamp: WARM, lit: [[0, 0.85], [7, 1], [22, 1]] },
  bedroom: { pictures: [10, 2], depth: 4.3, width: 3.7, blinds: 0.45, lamp: WARM, lit: [[0, 0.5], [2, 0.2], [4, 0.07], [6, 0.08], [8, 0.3], [16, 0.3], [19, 0.7], [22, 0.75]] },
  hall: { pictures: [13, 1], depth: 12, width: 10, blinds: 0, lamp: WARM, lit: [[0, 0.1], [7, 0.2], [18, 0.6], [21, 0.6], [23, 0.2]] },
  lounge: { pictures: [12, 1], depth: 6, width: 6.4, blinds: 0.15, lamp: WARM, lit: [[0, 0.5], [3, 0.2], [7, 0.7], [9, 0.95], [22, 0.95]] },
  corridor: { pictures: [9, 1], depth: 3, width: 3.4, blinds: 0, lamp: NEUTRAL, lit: [[0, 0.9], [7, 1], [22, 1]] },
  house: { pictures: [10, 3], depth: 4.4, width: 4.2, blinds: 0.4, lamp: WARM, lit: [[0, 0.25], [2, 0.08], [5, 0.05], [7, 0.3], [9, 0.15], [16, 0.2], [19, 0.68], [22, 0.6]] },
  // Drawn by bBridge() in glass.glsl.ts instead of with a picture; depth = distance to the other side. The short program for small devices shows a tube as a lowered blind.
  /** Bridge with glass on both sides. */ skyway: { pictures: [9, 1], depth: 5, width: 5.6, blinds: 0, lamp: CREAM, lit: [[0, 1]] },
  /** The same with the wall of a house on the other side. */ gallery: { pictures: [9, 1], depth: 4, width: 4.2, blinds: 0, lamp: CREAM, lit: [[0, 1]] },
  /** A painted steel tube close behind the glass: a strip in front of the pane, v = 10 ± 1 across it. */ tube: { pictures: [9, 1], depth: 1, width: 3, blinds: 1, lamp: CREAM, lit: [[0, 1]] },
};
export const USE_NAMES = Object.keys(USES);
/**
 * Light of the lamps behind windows. In truth it is the same all day; beside a wall in the open, with twenty times as much light on it, a room is a dark hole, and what the pane mirrors is all one sees.
 * The night of the game is far brighter than a real one, so there the lamps are too.
 */
export const LAMP_LEVEL = 'float bLamps() { return mix( min( 0.006 * pow( 5.4 / max( dot( uEmSunColor + uEmSH[ 0 ] * 0.886 + uEmSH[ 1 ] * 1.023, vec3( 0.21, 0.72, 0.07 ) ), 0.02 ), 0.5 ), 0.035 ), 0.2, uEmNight ); }\n';
/** Mean colour of the lit pictures of every use, looked at from outside (measured on the pictures of tools/buildings/textures/rooms.py): what a window shows where nobody looks into the room. */
const TONES: Record<string, [number, number, number]> = { office: [0.71, 0.66, 0.56], classroom: [0.65, 0.59, 0.49], lab: [0.6, 0.63, 0.61], library: [0.8, 0.67, 0.5], lobby: [0.83, 0.7, 0.51], bedroom: [0.8, 0.57, 0.32], hall: [0.72, 0.51, 0.26], lounge: [0.98, 0.7, 0.38], corridor: [0.86, 0.76, 0.6], house: [0.83, 0.59, 0.33] };
export const ROOM_TONE = USE_NAMES.map((n) => TONES[n] ?? [0.62, 0.6, 0.55]);

/** Two vec4 per use: (first picture, number of pictures, depth, share lit now) (lamp colour, share of lowered blinds). */
export function writeUses(out: Float32Array, hour: number): void {
  for (let i = 0; i < USE_NAMES.length; i++) {
    const u = USES[USE_NAMES[i]], n = u.lit.length; let share = u.lit[0][1];
    for (let k = 0; k < n; k++) { const a = u.lit[k], b = u.lit[(k + 1) % n], h1 = k + 1 < n ? b[0] : 24; if (hour >= a[0] && hour < h1) share = a[1] + (b[1] - a[1]) * (hour - a[0]) / (h1 - a[0]); }
    const o = i * 8; out[o] = u.pictures[0]; out[o + 1] = u.pictures[1]; out[o + 2] = u.depth; out[o + 3] = share; out[o + 4] = u.lamp[0]; out[o + 5] = u.lamp[1]; out[o + 6] = u.lamp[2]; out[o + 7] = u.blinds;
  }
}
/** The kit's tint of a pane → name of its use, null where the kit gave none. */
export function useOfTint(tint: number): string | null {
  return tint < 120 ? (['office', 'classroom', 'lab', 'library', 'lobby', 'bedroom'][Math.floor(tint / 20)] ?? null) : tint < 140 ? null : tint < 200 ? 'hall' : tint < 220 ? 'skyway' : tint < 240 ? 'gallery' : 'tube';
}
