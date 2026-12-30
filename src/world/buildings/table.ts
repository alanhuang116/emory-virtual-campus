import list from '../../../tools/buildings/materials.json';

/**
 * The look of every building material. One row = one entry of tools/buildings/materials.json, found by its name.
 * Colours are linear albedos of the real thing in daylight; layers marked N are neutral (mean 0.5) and take the colour given here.
 */
export const LAYER = { white: 0, grey: 1, dark: 2, pink: 3, flow: 4, gold: 5, peach: 6, veil: 7, limestone: 8, granite: 9, stucco: 10, concrete: 11, boards: 12, brick: 13, wood: 14, fleck: 15, shingle: 16, slate: 17, gravel: 18, ashlar: 19 } as const;
const L = LAYER, SIZE: Record<number, number> = { [L.flow]: 2.56, [L.veil]: 2, [L.limestone]: 1.6, [L.granite]: 0.9, [L.stucco]: 1.6, [L.concrete]: 2.4, [L.boards]: 2.4, [L.brick]: 1.6256, [L.wood]: 1.2, [L.fleck]: 2, [L.shingle]: 2, [L.slate]: 2.2, [L.gravel]: 1.6, [L.ashlar]: 3.2 };
/** Mean of the layers that have a colour of their own; the others are neutral, mean 0.5. */
export const MEAN: Record<number, number> = { [L.white]: 0.567, [L.grey]: 0.438, [L.dark]: 0.409, [L.pink]: 0.348, [L.flow]: 0.478, [L.gold]: 0.525, [L.peach]: 0.502, [L.veil]: 0.551, [L.limestone]: 0.495, [L.brick]: 0.177, [L.fleck]: 0.626, [L.ashlar]: 0.404 };
/** Mean colours of the marble sheets. */
export const MEAN_COLOUR: Record<number, number[]> = { [L.white]: [0.57, 0.568, 0.559], [L.grey]: [0.432, 0.437, 0.455], [L.dark]: [0.398, 0.405, 0.425], [L.pink]: [0.444, 0.318, 0.268], [L.flow]: [0.469, 0.477, 0.498], [L.gold]: [0.531, 0.525, 0.512], [L.peach]: [0.549, 0.492, 0.443], [L.veil]: [0.546, 0.551, 0.563], [L.fleck]: [0.622, 0.626, 0.632] };
const RELIEF: Record<number, number> = { [L.stucco]: 0, [L.boards]: 1, [L.brick]: 2, [L.shingle]: 3, [L.slate]: 4, [L.ashlar]: 5 };

/** Kinds of joints and patterns. From BARREL on they have a program of their own (`special` in opaque.glsl.ts). */
export const KIND = { FLAT: 0, LAP: 1, RIB: 2, SLAT: 3, TRIPLE: 4, BARREL: 5, SCORE: 6, DRIP: 7, FLAGS: 8, FOLD: 9, HERRING: 10, PATINA: 11, TIES: 12, COBBLE: 13, STALLS: 14, PANELS: 15, WEAVE: 16, TRIO: 17, FAN: 18, ROLLS: 19 } as const;
const { FLAT, LAP, RIB, SLAT, TRIPLE, BARREL, SCORE, DRIP, FLAGS, FOLD, HERRING, PATINA, TIES, COBBLE, STALLS, PANELS, WEAVE, TRIO, FAN, ROLLS } = KIND;
/** Joints and seams drawn by the shader: cell width and height (m), shift of every other row (1 = each row its own, negative = the first row is the shifted one), joint width; darkness of the joint (negative = light mortar), tone change per cell, tilt per cell, kind. */
type Grid = [w: number, h: number, shift: number, joint: number, dark: number, tone: number, tilt: number, kind: number];
export const GRIDS: Record<string, Grid> = {
  none: [1, 1, 0, 0, 0, 0, 0, FLAT],
  brick: [0.2032, 0.067733, -0.5, 0.0084, 0, 0.18, 0.012, FLAT],
  // marble walls: size of a cell of the slab lists instead of the cell; tight joints, or mortar as wide as a finger
  slabs: [0.05, 0.05, 0, 0.003, 0.35, 0, 0, FLAT], broken: [0.05, 0.05, 0, 0.005, -1, 0, 0, FLAT], sheets: [0.1, 0.1, 0, 0.003, 0.35, 0, 0, FLAT],
  mosaic: [0.1905, 0.1905, 0, 0.0035, 0.42, 0, 0, FLAT],   // Hospital Tower: 54 × 27 such cells, then the same stones again
  tile: [0.2096, 0.2667, 0, 0, 0.5, 0.14, 0.65, BARREL], redtile: [0.2096, 0.2667, 0, 0, 0.5, 0.12, 0.65, BARREL], blend: [0.2096, 0.2667, 0, 0, 0.5, 0.14, 0.65, BARREL],   // Ludowici's Spanish tile, 8 1/4 by 10 1/2 inches to the weather, measured on four roofs
  shingle: [0.31, 0.142857, 0.37, 0, 0, 0.1, 0, FLAT], slate: [0.24444, 0.2, 0.5, 0, 0, 0.12, 0, FLAT], slatemix: [0.24444, 0.2, 0.5, 0, 0, 0.18, 0, FLAT],   // the pieces that the pictures show, for a tone of their own
  limestone: [1.2, 0.6, 0.5, 0.005, 0.45, 0.07, 0.003, FLAT],
  longstone: [1.21, 0.62, 0.5, 0.012, 0.6, 0.1, 0.003, FLAT],
  granite: [0.9, 0.6, 0, 0.006, -0.9, 0.05, 0.004, FLAT],
  base: [1.05, 0.5, 0.5, 0.006, -0.8, 0.07, 0.004, FLAT],
  walk: [50, 1.5, 0, 0.006, 0.8, 0.07, 0.005, FLAT],
  paver: [0.914, 0.914, 0, 0.008, 0.8, 0.24, 0.006, FLAT],
  courses: [1.2, 0.438, 0.5, 0.003, 0.45, 0.13, 0.003, FLAT],
  cuts: [1.75, 0.9733, 0.5, 0.0001, 0, 0.07, 0.002, FLAT],
  streaks: [0.75, 50, 0, 0.002, 0.5, 0.05, 0.003, FLAT],
  precast: [3, 1.5, 0, 0.018, 0.55, 0.09, 0.002, FLAT],
  form: [2.4, 1.2, 0, 0.006, 0.35, 0.09, 0.002, FLAT],
  panel: [1.5, 0.9, 0, 0.012, 0.75, 0.06, 0.006, FLAT],
  zinc: [0.6, 0.43, 0.5, 0.005, 0.5, 0.12, 0.012, FLAT], flatlock: [2.45, 0.311, 1, 0.007, 0.62, 0.2, 0.008, FLAT],
  siding: [4.2, 0.15, 0.37, 0.007, 0.55, 0.03, 0.07, LAP],
  seam: [0.41, 50, 0, 0.035, 0.42, 0.03, 0.8, RIB],
  louver: [2.4, 0.11, 0, 0.035, 0.88, 0.1, 0.5, SLAT],
  soffit: [0.14, 3.6, 0.5, 0.005, 0.6, 0.14, 0.004, FLAT],
  ceiling: [0.07, 3.6, 0.5, 0.006, 0.72, 0.22, 0.004, FLAT],
  flags: [0.06, 0.06, 0, 0.01, -0.8, 0.4, 0.006, FLAGS],
  cloth: [0.3, 50, 0, 0, 0, 0, 0.3, FOLD],
  membrane: [2.4, 15, 0, 0.04, 0.3, 0.1, 0, ROLLS], gravel: [1000, 1000, 0, 0, 0, 0, 0, ROLLS], sedum: [1000, 1000, 0, 0, 0, 0, 0, ROLLS],
  solar: [0.166, 0.166, 0, 0.006, -1.6, 0.05, 0.002, FLAT],
  step: [1.5, 50, 0, 0.006, 0.45, 0.06, 0.002, FLAT],
  boards: [3.2, 0.1, 1, 0.011, 0.55, 0.3, 0.03, LAP],
  shingletile: [0.28, 0.14, 0.5, 0.017, 0.85, 0.3, 0.05, LAP],
  score: [0.031, 50, 0, 0.0075, 0.42, 0, 0.4, SCORE],
  strips: [0.1, 50, 0, 0.003, 0.036, 0.03, 0.003, FLAT],
  panelstone: [1.75, 0.9733, 0.5, 0.007, 0.6, 0.07, 0.003, FLAT],
  slab: [0.58, 0.604, 0.5, 0.0045, -0.5, 0.2, 0.004, FLAT], dressed: [1.2192, 0.6096, 0.5, 0.005, 0.2, 0.05, 0.002, FLAT], riven: [0.58, 0.604, 0.5, 0.012, -0.5, 0.4, 0.006, FLAT], upright: [1.2192, 50, 0, 0.005, 0.5, 0.04, 0.002, FLAT], palebrick: [0.2032, 0.067733, -0.5, 0.0095, -0.5, 0.26, 0.012, FLAT], cobblemix: [0.21, 0.16, 0.5, 0.009, 0.62, 0.85, 0.024, COBBLE], weave: [0.2032, 0.2032, 0, 0.006, 0.7, 0.3, 0.012, WEAVE],
  large: [1.5, 1.251, 0.5, 0.007, 0.62, 0.05, 0.002, FLAT],
  drip: [1, 50, 0, 0, 0.82, 0, 0, DRIP],
  leaf: [50, 50, 0, 0, 0, 0.9, 0, FLAT],
  square: [0.6, 0.6, 0, 0.005, 0.55, 0.07, 0.003, FLAT],
  squarewide: [0.6, 0.6, 0, 0.007, 0.8, 0.05, 0.003, FLAT],
  long: [1.6, 50, 0, 0.003, 0.35, 0.16, 0.003, FLAT],
  triple: [1.7, 0.725, 1, 0.008, 0.6, 0.2, 0.003, TRIPLE],
  herring: [0.2032, 0.1016, 0, 0, 0, 0, 0, HERRING],
  deck: [0.146, 50, 0, 0.006, 0.86, 0.34, 0.016, FLAT],
  bluestone: [0.055, 0.055, 0, 0.005, 0.3, 0.1, 0.002, FLAGS],
  smallflags: [0.04, 0.04, 0, 0.006, -0.45, 0.13, 0.003, FLAGS],
  patina: [0.4, 50, 0, 0, 0, 0, 0, PATINA],
  rosa: [0.5, 50, 0, 0, 0, 0, 0, SCORE],
  ties: [1.3, 1.55, 0, 0.014, 0.72, 0.05, 0.002, TIES],
  formed: [1.22, 2.44, 0, 0.004, 0.62, 0.05, 0.002, TIES],
  cobble: [0.21, 0.16, 0.5, 0.01, 0.74, 0.3, 0.02, COBBLE],
  stalls: [2.6, 16.8, 0, 0.1, 0, 0, 0, STALLS],
  panels: [2.1, 1.05, 0, 0.02, 0.9, 0.05, 0.002, PANELS],
  sawn: [2.42, 50, 0, 0.007, 0.6, 0.06, 0.002, FLAT],
  bands: [1.75, 0.9733, 0.5, 0.0001, 0, 0.07, 0.002, FLAT],
  etowah: [1.9, 0.98, 0, 0.0001, 0, 0.3, 0.002, FLAT],
  coursed: [1.2, 0.438, 0.5, 0.006, 0.65, 0.08, 0.003, FLAT],
  setts: [0.315, 0.315, 0, 0.006, -0.9, 0.07, 0.003, FLAT],
  swirl: [1.75, 0.9733, 0.5, 0.0001, 0, 0.12, 0.004, FLAT],
  paintbrick: [0.2032, 0.067733, -0.5, 0.0095, 0.4, 0.08, 0.012, FLAT], block: [1.5, 50, 0, 0.006, 0.8, 0.05, 0.002, FLAT], zincboard: [2.4, 0.45, 0.5, 0.024, 0.8, 0.09, 0.008, LAP], trio: [0.052, 0.052, 0, 0.007, 0.75, 0.12, 0.006, TRIO],
  // on roofs: mouth of a fan (u, v from -1 to 1), rolls of roofing, fins, jackets of pipes, bar grating, pads to walk on, ribs of siding
  fan: [1, 1, 0, 0, 0, 0, 0, FAN], capsheet: [1, 10, 0, 0.05, 0.5, 0.2, 0, ROLLS], rubber: [3.05, 15, 0, 0.09, 0.2, 0.08, 0, ROLLS], welded: [3.05, 24, 0, 0.04, 0.2, 0.04, 0, ROLLS],
  fins: [0.0125, 0.3, 0, 0.004, 0.5, 0.1, 0, FLAT], jacket: [0.914, 50, 0, 0.012, 0.45, 0.06, 0.01, FLAT], grate: [0.03, 0.1, 0, 0.02, 0.8, 0, 0, FLAT], pads: [0.76, 1.55, 0, 0.05, 0.4, 0.12, 0.004, FLAT], ribbed: [0.2, 50, 0, 0.03, 0.35, 0.02, 0.7, RIB],
  casing: [1.07, 1.24, 0, 0.009, 0.55, 0.07, 0.008, FLAT], copperseam: [0.41, 50, 0, 0.035, 0.42, 0.03, 0.8, RIB],
  // a railway track from afar: sleepers of 0.23 m every 19.5 inches, the rest are stones
  sleepers: [0.4953, 50, 0, 0.2663, -0.27, 0.34, 0, FLAT], sleepersrust: [0.4953, 50, 0, 0.2663, -0.2, 0.34, 0, FLAT],
  faintboards: [0.15, 50, 0, 0, 0, 0.05, 0.003, FLAT], laths: [50, 0.0462, 0, 0.006, 0.18, 0.13, 0.02, FLAT], uplaths: [0.0462, 50, 0, 0.006, 0.18, 0.13, 0.02, FLAT],
};
export const GRID_ID: Record<string, number> = Object.fromEntries(Object.keys(GRIDS).map((k, i) => [k, i]));
/** How deep a joint lies, compared with its width, where that is not 0.8 (the sun reaches less of the floor of a deep one). */
const DEEP: Record<string, number> = { laths: 0.5, uplaths: 0.5, brick: 0.526, palebrick: 0.4, riven: 0.3, slabs: 1.33, sheets: 1.33, broken: 0.4, flags: 0.3, bluestone: 0.6, smallflags: 0.4, score: 0.93, rosa: 0.93, herring: 0.5, siding: 0, boards: 0, shingletile: 0, seam: 0, louver: 0, cloth: 0, drip: 0, patina: 0, tile: 0, redtile: 0, blend: 0, stalls: 0, zincboard: 0 };
/** How veined slabs are cut: the sheet stretched along u and v; share of nearly plain slabs (of grey ones in pink stone), plus 1 where most veins rise to the right; how steeply they may run (negative: the streaked marble, where the plain slabs stay grey). */
const CUT: Record<string, [number, number, number, number]> = { slab: [0.9, 1.1, 0.17, 1], riven: [0.7, 1.3, 0, 1.5], streaks: [0.55, 2.3, 0.2, -1], panelstone: [0.65, 1.5, 0.35, 1.3], long: [0.4, 1.7, 0.35, 0.25], cuts: [0.85, 1.15, 1, 1.7], bands: [0.6, 1.5, 1, 2], triple: [0.85, 1.2, 0.3, 1], courses: [0.8, 1.3, 0.4, 1], coursed: [0.8, 1.3, 0.4, 1], swirl: [0.8, 1.2, 0, 1.6], etowah: [0.5, 1.6, 1.25, 1.6],
  // roofs, whose layers have no veins, use the four numbers otherwise: KILN (tone and hue of the single piece, dirt at the eaves, -9; -10: BLEND, a mixture of three colours), SHEET (rust, grime, -, 9) and ROLLS (patches, water marks, streaks, bare places; -1: planted) in opaque.glsl.ts
  tile: [0.55, 0.12, 0.25, -9], redtile: [0.45, 0.1, 0.25, -9], blend: [0.3, 0.12, 0.25, -10], shingle: [0.5, 0.12, 0.2, -9], shingletile: [0.7, 0.14, 0.25, -9], slate: [0.45, 0.2, 0.2, -9], slatemix: [0.7, 0.5, 0.25, -9], membrane: [0.14, 0.45, 0.1, 0], capsheet: [0.12, 1, 0.28, 0], rubber: [0.12, 0.7, 0.2, 0], welded: [0.1, 0.25, 0.05, 0], gravel: [0.03, 0.18, 0.12, 1], sedum: [0, 0.05, 0.15, -1],
  seam: [0.22, 0.16, 0.16, -9], copperseam: [0.5, 0.42, 0.1, -9], ribbed: [0.12, 0.2, 0, -9], casing: [0.6, 0.19, 0, 9], jacket: [0.15, 0.22, 0, 9] };

interface Row {
  /** Layer of the albedo array, or −1…−7 for the marble walls (coursed, broken range, veined panels, pink, small stones, calm broken range, mosaic), or a sheet of neutral colour. */ l: number;
  /** Colour of neutral layers, factor for the others. */ c: [number, number, number];
  /** Metres that the layer covers; negative = turned by 90 degrees. */ size?: number; contrast?: number; sat?: number;
  /** Roughness, and how much rougher dark spots are. */ r?: number; rv?: number; /** Negative: a lamp, and how bright it is by day. */ metal?: number;
  /** Strength of the relief, and which one if not the layer's own. */ relief?: number; rl?: number;
  grid?: string;
  /** Streaks, splashed base, dirt in corners. */ dirt?: number;
  /** Large soft clouds. */ cloud?: number; /** Light of lamps under the ceiling after dusk, for the inside of open houses: 1 = as in a lit office. */ lit?: number;
}
const marble = (l: number, c: [number, number, number] = [0.94, 0.94, 0.935], o: Partial<Row> = {}): Row => ({ l, c, grid: ['none', 'slabs', 'broken', 'sheets', 'sheets', 'slabs', 'broken', 'mosaic'][-Math.min(l, 0)], r: 0.5, rv: 0.35, dirt: 0.36, cloud: 0.09, ...o });
const paint = (c: [number, number, number], o: Partial<Row> = {}): Row => ({ l: L.concrete, c, contrast: 0.12, sat: 0.3, r: 0.42, dirt: 0.35, cloud: 0.05, ...o });
const stucco = (c: [number, number, number]): Row => ({ l: L.stucco, c, contrast: 0.8, r: 0.9, relief: 0.9, dirt: 0.45, cloud: 0.1 });
const cloth = (c: [number, number, number]): Row => ({ l: L.concrete, c, contrast: 0.05, sat: 0.1, r: 0.92, relief: 0.1, rl: 0, grid: 'cloth', dirt: 0.15, cloud: 0.04 });
const metal = (c: [number, number, number], r: number, o: Partial<Row> = {}): Row => ({ l: L.concrete, c, contrast: 0.2, sat: 0.3, r, metal: 1, dirt: 0.25, cloud: 0.07, ...o });
const pale: Row = { l: L.limestone, c: [1.045, 1.045, 1.09], sat: 0.8, contrast: 0.9, r: 0.74, rv: 0.2, dirt: 0.5, cloud: 0.1 };

const T: Record<string, Row> = {
  marble_slab: marble(-1), marble_calico: marble(-2), marble_white: marble(-3), marble_pink: marble(-4), marble_grey: marble(-3, [0.74, 0.75, 0.765]),
  marble_panel: marble(L.white, [0.955, 0.96, 0.975], { size: 1.6, contrast: 1.5, sat: 0.8, grid: 'panelstone' }), stone_panel: { l: L.concrete, c: [0.5, 0.465, 0.425], contrast: 0.3, r: 0.6, grid: 'panelstone', dirt: 0.35, cloud: 0.08 },
  limestone: { l: L.limestone, c: [1, 1, 1], r: 0.72, rv: 0.2, grid: 'limestone', dirt: 0.6, cloud: 0.12 }, limestone_plain: pale, limestone_large: { ...pale, grid: 'large', contrast: 0.5, cloud: 0.03, dirt: 0.2 }, limestone_dressed: { l: L.concrete, c: [0.505, 0.455, 0.41], contrast: 0.35, r: 0.78, relief: 0.2, rl: 0, grid: 'dressed', dirt: 0.3, cloud: 0.05 }, limestone_long: { l: L.limestone, c: [1.01, 1.14, 1.29], r: 0.72, rv: 0.2, grid: 'longstone', dirt: 0.6, cloud: 0.12 },
  step_granite_dark: { l: L.granite, c: [0.225, 0.225, 0.235], size: 0.55, contrast: 0.5, sat: 0.3, r: 0.72, grid: 'block', dirt: 0.25, cloud: 0.08 }, flags_trio: { l: L.concrete, c: [1, 1, 1], contrast: 0.7, r: 0.8, relief: 0.9, rl: 0, grid: 'trio', dirt: 0.3, cloud: 0.08 },
  slate_slab: { l: L.granite, c: [0.054, 0.08, 0.09], size: 1.1, contrast: 0.55, sat: 0.1, r: 0.5, rv: 0.1, grid: 'riven', dirt: 0.3, cloud: 0.12 },
  granite: { l: L.granite, c: [0.275, 0.27, 0.262], contrast: 0.8, sat: 0.4, r: 0.5, grid: 'granite', dirt: 0.4, cloud: 0.06 },
  granite_brown: { l: L.granite, c: [0.285, 0.236, 0.21], contrast: 1.05, sat: 0.5, r: 0.45, grid: 'base', dirt: 0.4, cloud: 0.07 },
  granite_umber: { l: L.granite, c: [0.115, 0.108, 0.098], contrast: 0.4, sat: 0.3, r: 0.45, grid: 'upright', dirt: 0.35, cloud: 0.05 },
  granite_mahogany: { l: L.granite, c: [0.1, 0.054, 0.049], contrast: 1.3, sat: 0.6, r: 0.8, relief: 0.4, rl: 0, dirt: 0.35, cloud: 0.1 },
  paver_granite: { l: L.granite, c: [0.19, 0.205, 0.225], contrast: 1.35, sat: 0.5, r: 0.78, relief: 0.4, rl: 0, grid: 'setts', dirt: 0.35, cloud: 0.1 }, granite_wet: { l: L.granite, c: [0.1, 0.105, 0.1], contrast: 0.9, sat: 0.4, r: 0.2, dirt: 0.5, cloud: 0.45 },
  marble_tull: marble(L.pink, [0.82, 0.69, 0.63], { size: 0.95, contrast: 1.5, sat: 1.05, r: 0.36, grid: 'etowah' }), cast_stone_rose: { l: L.concrete, c: [0.42, 0.345, 0.305], contrast: 0.35, r: 0.8, relief: 0.25, rl: 0, dirt: 0.45, cloud: 0.1 }, cast_stone_tan: { l: L.concrete, c: [0.44, 0.345, 0.26], contrast: 0.35, r: 0.8, relief: 0.25, rl: 0, dirt: 0.45, cloud: 0.1 },
  gneiss_swirl: { l: L.dark, c: [1.27, 1.215, 1.08], size: 0.42, contrast: 0.36, sat: 0.3, r: 0.8, relief: 0.5, rl: 0, grid: 'swirl', dirt: 0.45, cloud: 0.1 },
  granite_pink: { l: L.granite, c: [0.185, 0.108, 0.092], contrast: 0.9, sat: 0.4, r: 0.45, grid: 'granite', dirt: 0.4, cloud: 0.06 },
  walk_concrete: { l: L.concrete, c: [0.3, 0.265, 0.232], contrast: 0.7, r: 0.82, relief: 0.5, rl: 0, grid: 'walk', dirt: 0.5, cloud: 0.2 },
  paver_buff: { l: L.concrete, c: [0.28, 0.26, 0.2], contrast: 1, r: 0.86, relief: 0.5, rl: 0, grid: 'paver', dirt: 0.8, cloud: 0.34 },
  marble_ashlar: marble(L.veil, [0.9, 0.9, 0.895], { contrast: 0.9, sat: 0.7, grid: 'courses' }), marble_ashlar_calm: marble(L.veil, [0.985, 1, 1.005], { contrast: 0.5, sat: 0.6, grid: 'courses' }), marble_block: marble(L.veil, [1.03, 1.03, 1.03], { contrast: 0.5, sat: 0.6 }), marble_veined: marble(L.dark, [1.2, 1.195, 1.185], { size: 1.7, contrast: 0.66, sat: 0.75, grid: 'cuts' }),
  marble_streaked: { l: L.flow, c: [1.17, 1.11, 0.98], contrast: 3, sat: 0.45, size: 1.15, r: 0.28, rv: 0.2, grid: 'streaks', dirt: 0.25, cloud: 0.05 },
  marble_blue: marble(L.veil, [0.985, 0.99, 1], { contrast: 0.9, sat: 0.9, grid: 'triple' }), marble_broken: marble(-5, [1, 1, 1]), marble_blush: marble(L.flow, [1.17, 0.83, 0.745], { size: 1.9, contrast: 0.9, sat: 0.5, grid: 'long' }), stucco_sand: { ...stucco([0.585, 0.512, 0.41]), contrast: 0.4, relief: 0.5, cloud: 0.03, dirt: 0.3 }, marble_panel_calm: marble(L.white, [1.04, 1.045, 1.055], { size: 1.6, contrast: 0.75, sat: 0.8, grid: 'panelstone' }), marble_mosaic: marble(-7, [1, 1, 1], { r: 0.42, dirt: 0.2, cloud: 0.05 }), marble_fleck: marble(L.fleck, [1, 1, 1], { r: 0.36, dirt: 0.25, cloud: 0.05 }), wood_mahogany: { l: L.wood, c: [0.082, 0.0245, 0.023], contrast: 0.5, r: 0.45, rv: 0.3, dirt: 0.1 }, concrete_beige: { l: L.concrete, c: [0.38, 0.352, 0.31], contrast: 0.7, r: 0.85, rv: 0.2, relief: 0.35, rl: 0, grid: 'faintboards', dirt: 0.5, cloud: 0.12 }, concrete_laths: { l: L.concrete, c: [0.31, 0.29, 0.27], contrast: 0.8, r: 0.87, relief: 0.4, rl: 0, grid: 'laths', dirt: 0.6, cloud: 0.15 }, concrete_strips: { l: L.concrete, c: [0.31, 0.29, 0.27], contrast: 0.8, r: 0.87, relief: 0.4, rl: 0, grid: 'uplaths', dirt: 0.6, cloud: 0.15 }, marble_peach: marble(L.flow, [1.27, 0.88, 0.655], { size: 1.9, contrast: 0.9, sat: 0.5, grid: 'long' }),
  marble_plain: paint([0.73, 0.73, 0.72], { r: 0.45, dirt: 0.2 }), marble_rosa: { l: L.concrete, c: [0.45, 0.31, 0.27], contrast: 0.15, sat: 0.3, size: -2.4, r: 0.42, grid: 'rosa', dirt: 0.3, cloud: 0.05 },
  metal_taupe: paint([0.155, 0.137, 0.12], { metal: 0.25, dirt: 0.25 }), metal_khaki: paint([0.238, 0.223, 0.181], { r: 0.4, metal: 0.15, dirt: 0.25 }), paint_bluegrey: paint([0.36, 0.4, 0.41], { r: 0.4, dirt: 0.2 }), spandrel_teal: paint([0.165, 0.265, 0.305], { r: 0.12, dirt: 0.15 }),
  paver_herring: { l: L.concrete, c: [0.71, 0.75, 0.775], contrast: 0.9, r: 0.78, relief: 0.4, rl: 0, grid: 'herring', dirt: 0.4, cloud: 0.12 }, asphalt: { l: L.gravel, c: [0.158, 0.152, 0.143], size: 0.6, contrast: 0.9, sat: 0.3, r: 0.93, relief: 0.8, rl: 0, dirt: 0.3, cloud: 0.16 },
  paver_pale: { l: L.concrete, c: [0.42, 0.42, 0.385], contrast: 0.7, r: 0.78, relief: 0.3, rl: 0, grid: 'square', dirt: 0.4, cloud: 0.16 }, paver_rose: { l: L.concrete, c: [0.375, 0.307, 0.27], contrast: 0.7, r: 0.88, relief: 0.4, rl: 0, grid: 'squarewide', dirt: 0.4, cloud: 0.16 },
  flags_mauve: { l: L.concrete, c: [0.272, 0.24, 0.207], contrast: 0.7, r: 0.8, relief: 0.4, rl: 0, grid: 'smallflags', dirt: 0.35, cloud: 0.15 }, concrete_mossy: { l: L.concrete, c: [0.13, 0.14, 0.117], contrast: 1.2, sat: 0.9, r: 0.92, relief: 0.6, rl: 0, dirt: 1, cloud: 0.45 },
  // seen from afar; near by they have a program of their own (water.glsl.ts)
  water_pool: paint([0.021, 0.029, 0.027], { r: 0.12, dirt: 0 }), water_fall: paint([0.62, 0.64, 0.65], { r: 0.6, dirt: 0 }), paver_sage: { l: L.concrete, c: [0.19, 0.215, 0.185], contrast: 0.7, r: 0.78, relief: 0.3, rl: 0, grid: 'square', dirt: 0.4, cloud: 0.16 },
  stucco_bright: { ...stucco([0.64, 0.64, 0.622]), contrast: 0.25, r: 0.82, relief: 0.5, dirt: 0.3, cloud: 0.03 }, stucco_smooth: { ...stucco([0.62, 0.6, 0.56]), contrast: 0.25, r: 0.84, relief: 0.5, dirt: 0.3, cloud: 0.03 }, stucco_taupe: { ...stucco([0.34, 0.3, 0.25]), dirt: 0.35 }, terracotta_red: { l: L.concrete, c: [0.33, 0.155, 0.105], contrast: 0.5, r: 0.75, dirt: 0.4, cloud: 0.16 }, paint_signal_red: paint([0.62, 0.055, 0.03], { r: 0.45, dirt: 0.15 }), paint_lime: paint([0.46, 0.52, 0.03], { r: 0.45, dirt: 0.15 }),
  road_concrete: { l: L.concrete, c: [0.235, 0.222, 0.2], contrast: 0.9, r: 0.88, relief: 0.5, rl: 0, dirt: 0.3, cloud: 0.3 },
  paver_bluestone: { l: L.concrete, c: [0.268, 0.274, 0.27], contrast: 0.6, r: 0.76, relief: 0.35, rl: 0, grid: 'bluestone', dirt: 0.3, cloud: 0.14 },
  copper_aged: paint([0.075, 0.095, 0.085], { contrast: 0.3, r: 0.62, metal: 0.25, grid: 'patina', dirt: 0.25, cloud: 0.12 }), concrete_mauve: { l: L.concrete, c: [0.37, 0.235, 0.225], contrast: 0.3, sat: 0.5, r: 0.84, relief: 0.25, rl: 0, dirt: 0.25, cloud: 0.1 },
  concrete_panel: { l: L.concrete, c: [0.47, 0.45, 0.4], contrast: 0.8, r: 0.8, rv: 0.2, relief: 0.35, rl: 0, grid: 'ties', dirt: 0.8, cloud: 0.15 },
  lamp_amber: { l: L.concrete, c: [1, 0.44, 0.1], contrast: 0, r: 0.3, metal: -1.15 },
  marble_mixed: marble(-6),
  metal_taupe_light: paint([0.25, 0.21, 0.185], { r: 0.45, dirt: 0.3 }), wood_ipe: { l: L.wood, c: [0.29, 0.152, 0.084], contrast: 0.9, sat: 0.6, r: 0.62, rv: 0.2, grid: 'deck', dirt: 0.3, cloud: 0.12 }, mulch_pine: { l: L.gravel, c: [0.118, 0.056, 0.034], size: 1.1, contrast: 1.5, sat: 0.4, r: 0.96, dirt: 0.2, cloud: 0.3 },
  concrete_formed: { l: L.concrete, c: [0.29, 0.288, 0.284], contrast: 0.9, sat: 0.4, r: 0.8, rv: 0.2, relief: 0.35, rl: 0, grid: 'formed', dirt: 0.8, cloud: 0.17 },
  spandrel_mint: paint([0.42, 0.52, 0.49], { r: 0.12, dirt: 0.15 }), spandrel_olive: paint([0.26, 0.245, 0.155], { r: 0.28, dirt: 0.15 }), marble_rose: marble(L.peach, [0.92, 0.79, 0.8], { size: 1.9, contrast: 0.5, sat: 0.9, grid: 'long' }), marble_pale_rose: marble(L.flow, [1.04, 0.93, 0.87], { size: 1.9, contrast: 0.6, sat: 0.5, grid: 'long' }),
  paver_weave: { l: L.concrete, c: [0.155, 0.118, 0.098], contrast: 0.7, r: 0.88, relief: 0.4, rl: 0, grid: 'weave', dirt: 0.35, cloud: 0.12 },
  paver_cobble_brown: { l: L.concrete, c: [0.19, 0.16, 0.155], contrast: 0.9, r: 0.86, relief: 0.5, rl: 0, grid: 'cobblemix', dirt: 0.35, cloud: 0.14 }, paver_cobble_tan: { l: L.concrete, c: [0.33, 0.28, 0.21], contrast: 0.9, r: 0.86, relief: 0.5, rl: 0, grid: 'cobblemix', dirt: 0.35, cloud: 0.14 }, paver_cobble: { l: L.concrete, c: [0.268, 0.271, 0.268], contrast: 0.9, r: 0.86, relief: 0.5, rl: 0, grid: 'cobble', dirt: 0.35, cloud: 0.14 },
  step_granite: { l: L.granite, c: [0.385, 0.39, 0.375], size: 0.55, contrast: 1.15, sat: 0.3, r: 0.7, grid: 'sawn', dirt: 0.6, cloud: 0.14 }, solar_array: { l: L.concrete, c: [0.5, 0.5, 0.5], contrast: 0.15, r: 0.14, grid: 'panels', cloud: 0.05 }, deck_stalls: { l: L.concrete, c: [0.47, 0.455, 0.42], contrast: 0.6, r: 0.8, rv: 0.2, relief: 0.35, rl: 0, grid: 'stalls', dirt: 0.5, cloud: 0.08 },
  stucco_ochre: { ...stucco([0.442, 0.279, 0.138]), contrast: 0.6, relief: 0.6, dirt: 0.35 }, stucco_brown: { ...stucco([0.384, 0.237, 0.124]), contrast: 0.6, relief: 0.6 }, paint_brickred: paint([0.38, 0.085, 0.06], { r: 0.45, dirt: 0.2 }),
  marble_banded: marble(L.dark, [1.19, 1.18, 1.16], { size: 1.35, contrast: 0.8, sat: 0.4, grid: 'bands' }), marble_vein: marble(L.dark, [1.19, 1.18, 1.16], { size: 1.35, contrast: 0.8, sat: 0.4 }),
  marble_etowah: marble(L.pink, [0.85, 0.895, 0.955], { size: 1.3, contrast: 1.6, sat: 0.95, r: 0.36, grid: 'etowah' }), marble_coursed: marble(L.veil, [0.97, 0.97, 0.96], { contrast: 0.55, sat: 0.6, grid: 'coursed' }), marble_cloud: marble(L.veil, [0.78, 0.8, 0.84], { size: 2.2, contrast: 1.1, sat: 0.9, grid: 'cuts' }),
  limestone_buff: { l: L.limestone, c: [0.705, 0.745, 0.82], r: 0.78, rv: 0.2, dirt: 0.6, cloud: 0.24 }, stucco_streaked: { ...stucco([0.64, 0.64, 0.622]), r: 0.85, dirt: 0.95 },
  leaf_green: { l: L.concrete, c: [0.045, 0.085, 0.022], contrast: 0.4, r: 0.65, grid: 'leaf', cloud: 0.1 }, leaf_bright: { l: L.concrete, c: [0.15, 0.29, 0.045], contrast: 0.4, r: 0.6, grid: 'leaf', cloud: 0.1 },
  wood_deck: { l: L.wood, c: [0.235, 0.205, 0.172], contrast: 0.8, sat: 0.6, r: 0.82, rv: 0.2, grid: 'deck', dirt: 0.5, cloud: 0.16 }, wood_weathered: { l: L.wood, c: [0.225, 0.198, 0.168], contrast: 0.8, sat: 0.6, r: 0.82, rv: 0.2, dirt: 0.5, cloud: 0.16 }, wood_silver: { l: L.wood, c: [0.41, 0.37, 0.322], contrast: 0.6, sat: 0.5, r: 0.86, rv: 0.1, dirt: 0.45, cloud: 0.22 },
  stucco_cream: stucco([0.585, 0.508, 0.392]), stucco_white: stucco([0.562, 0.548, 0.512]), stucco_tan: stucco([0.5, 0.395, 0.28]), stucco_grey: stucco([0.42, 0.41, 0.39]), stucco_greige: stucco([0.54, 0.455, 0.4]), stucco_ivory: { ...stucco([0.562, 0.507, 0.457]), contrast: 0.45, relief: 0.6, cloud: 0.03, dirt: 0.3 }, stucco_weathered: { ...stucco([0.562, 0.548, 0.512]), r: 0.88, dirt: 0.7 },
  concrete_cast: { l: L.boards, c: [0.303, 0.284, 0.264], contrast: 0.85, size: -1.6, r: 0.86, rv: 0.2, relief: 1.1, grid: 'boards', dirt: 1, cloud: 0.2 },
  concrete_scored: { l: L.concrete, c: [0.315, 0.294, 0.277], contrast: 0.7, r: 0.88, relief: 0.4, rl: 0, grid: 'score', dirt: 0.8, cloud: 0.16 },
  concrete_smooth: { l: L.concrete, c: [0.47, 0.455, 0.42], contrast: 0.8, r: 0.78, rv: 0.2, relief: 0.35, rl: 0, grid: 'form', dirt: 0.9, cloud: 0.18 },
  concrete_white: { l: L.concrete, c: [0.548, 0.531, 0.494], contrast: 0.55, r: 0.75, relief: 0.3, rl: 0, grid: 'strips', dirt: 0.45, cloud: 0.1 },
  precast_panel: { l: L.concrete, c: [0.53, 0.487, 0.42], contrast: 0.45, r: 0.8, relief: 0.4, rl: 0, grid: 'precast', dirt: 0.45, cloud: 0.1 },
  cast_stone: { l: L.concrete, c: [0.605, 0.53, 0.462], contrast: 0.35, r: 0.8, relief: 0.25, rl: 0, dirt: 0.45, cloud: 0.1 },
  concrete_stained: { l: L.concrete, c: [0.46, 0.462, 0.45], contrast: 0.8, r: 0.84, relief: 0.4, rl: 0, grid: 'drip', dirt: 0.9, cloud: 0.18 },
  brick_red: { l: L.brick, c: [1, 1, 1], r: 0.86, relief: 1, grid: 'brick', dirt: 0.6, cloud: 0.16 },
  brick_brown: { l: L.brick, c: [0.78, 0.9, 0.98], sat: 0.8, r: 0.86, relief: 1, grid: 'brick', dirt: 0.6, cloud: 0.16 },
  brick_buff: { l: L.brick, c: [2.35, 1.95, 1.42], sat: 0.15, contrast: 0.38, r: 0.86, relief: 1, grid: 'brick', dirt: 0.6, cloud: 0.12 },
  brick_white: { l: L.stucco, c: [0.63, 0.617, 0.58], r: 0.7, relief: 0.75, rl: 2, size: 1.6256, grid: 'none', dirt: 0.8, cloud: 0.1 },
  brick_whitewash: { l: L.stucco, c: [0.615, 0.605, 0.58], contrast: 0.7, r: 0.72, relief: 1, rl: 2, size: 1.6256, grid: 'paintbrick', dirt: 0.5, cloud: 0.06 }, brick_oxblood: { l: L.stucco, c: [0.19, 0.031, 0.03], contrast: 0.7, r: 0.74, relief: 1, rl: 2, size: 1.6256, grid: 'paintbrick', dirt: 0.3, cloud: 0.06 },
  metal_pewter: paint([0.275, 0.27, 0.262], { r: 0.45, metal: 0.15, dirt: 0.15, cloud: 0.03 }), metal_panel_gloss: paint([0.19, 0.2, 0.21], { r: 0.16, metal: 0.35, contrast: 0.03, dirt: 0.06, cloud: 0.012 }), siding_zinc: metal([0.32, 0.33, 0.36], 0.5, { contrast: 0.35, metal: 0.25, grid: 'zincboard', dirt: 0.2, cloud: 0.06 }),
  metal_panel_light: paint([0.55, 0.56, 0.57], { r: 0.38, grid: 'panel' }), metal_panel_dark: paint([0.085, 0.09, 0.096], { r: 0.38, grid: 'panel' }),
  siding_white: paint([0.565, 0.557, 0.535], { r: 0.55, grid: 'siding', dirt: 0.6, relief: 0.2, rl: 0 }), siding_grey: paint([0.36, 0.37, 0.375], { r: 0.55, grid: 'siding', dirt: 0.6, relief: 0.2, rl: 0 }),
  paint_white: paint([0.57, 0.562, 0.54]), paint_cream: paint([0.555, 0.503, 0.411]), paint_ivory: paint([0.55, 0.497, 0.45], { r: 0.6, contrast: 0.03, dirt: 0.15, cloud: 0.012 }), paint_teal: paint([0.05, 0.123, 0.145], { r: 0.38 }), paint_umber: paint([0.05, 0.033, 0.026], { r: 0.44 }), paint_red: paint([0.22, 0.022, 0.02], { r: 0.35 }), paint_green: paint([0.022, 0.07, 0.04], { r: 0.35 }), paint_navy: paint([0.015, 0.025, 0.062], { r: 0.35 }), paint_hospital: paint([0.011, 0.058, 0.185], { r: 0.38 }), paint_black: paint([0.018, 0.018, 0.02], { r: 0.55 }), paint_charcoal: paint([0.085, 0.09, 0.098], { r: 0.4 }), paint_grey: paint([0.19, 0.2, 0.21], { r: 0.45 }),
  granite_black: { l: L.granite, c: [0.02, 0.0205, 0.0215], contrast: 0.6, r: 0.15, dirt: 0.15, cloud: 0.04 },
  bronze_ochre: metal([0.265, 0.187, 0.078], 0.4, { metal: 0.35 }), bronze_dark: metal([0.085, 0.07, 0.056], 0.42), bronze_brown: paint([0.25, 0.185, 0.125], { r: 0.45 }), aluminium: metal([0.7, 0.71, 0.72], 0.36),
  wood_door: { l: L.wood, c: [0.15, 0.08, 0.045], contrast: 0.75, r: 0.42, rv: 0.4, dirt: 0.2 }, wood_soffit: { l: L.wood, c: [0.36, 0.215, 0.12], contrast: 0.7, r: 0.6, rv: 0.4, grid: 'soffit', dirt: 0.2 }, wood_ceiling_red: { l: L.wood, c: [0.3, 0.118, 0.05], contrast: 0.7, r: 0.5, rv: 0.4, grid: 'ceiling', dirt: 0.2 },
  roof_tile: { l: L.concrete, c: [0.27, 0.112, 0.078], contrast: 0.5, r: 0.8, relief: 0.4, rl: 0, grid: 'tile', dirt: 0.5, cloud: 0.05 }, roof_tile_red: { l: L.concrete, c: [0.23, 0.061, 0.046], contrast: 0.4, r: 0.9, relief: 0.3, rl: 0, grid: 'redtile', dirt: 0.5, cloud: 0.04 },
  roof_tile_pale: { l: L.concrete, c: [0.37, 0.165, 0.122], contrast: 0.5, r: 0.8, relief: 0.4, rl: 0, grid: 'tile', dirt: 0.5, cloud: 0.05 },
  roof_tile_flat_brown: { l: L.concrete, c: [0.156, 0.084, 0.067], contrast: 0.4, r: 0.92, grid: 'shingletile', dirt: 0.4, cloud: 0.05 },
  roof_tile_blend: { l: L.concrete, c: [0.345, 0.216, 0.198], contrast: 0.5, r: 0.8, relief: 0.4, rl: 0, grid: 'blend', dirt: 0.5, cloud: 0.05 },
  roof_tile_wine: { l: L.concrete, c: [0.19, 0.045, 0.041], contrast: 0.3, r: 0.5, relief: 0.2, rl: 0, grid: 'redtile', dirt: 0.3, cloud: 0.04 },
  roof_shingle_light: { l: L.shingle, c: [0.3, 0.285, 0.265], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.06 }, roof_shingle_dark: { l: L.shingle, c: [0.085, 0.09, 0.095], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.06 }, roof_shingle_tan: { l: L.shingle, c: [0.23, 0.19, 0.155], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.06 },
  roof_shingle_grey: { l: L.shingle, c: [0.165, 0.166, 0.168], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.06 }, roof_shingle_brown: { l: L.shingle, c: [0.16, 0.132, 0.108], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.06 },
  roof_tile_flat: { l: L.concrete, c: [0.17, 0.069, 0.061], contrast: 0.4, r: 0.92, grid: 'shingletile', dirt: 0.4, cloud: 0.05 }, roof_tile_flat_pale: { l: L.concrete, c: [0.31, 0.18, 0.155], contrast: 0.4, r: 0.92, grid: 'shingletile', dirt: 0.4, cloud: 0.05 },
  roof_slate_mixed: { l: L.slate, c: [0.15, 0.142, 0.133], contrast: 1.3, r: 0.72, rv: 0.2, relief: 1, grid: 'slatemix', dirt: 0.5, cloud: 0.07 },
  roof_slate: { l: L.slate, c: [0.155, 0.16, 0.165], r: 0.6, rv: 0.3, relief: 1, grid: 'slate', dirt: 0.4, cloud: 0.06 },
  roof_membrane: { l: L.concrete, c: [0.5, 0.495, 0.48], contrast: 0.3, r: 0.8, grid: 'membrane', dirt: 0.5, cloud: 0.05 }, roof_gravel: { l: L.gravel, c: [0.3, 0.287, 0.262], r: 0.95, grid: 'gravel', cloud: 0.09, dirt: 0.5 }, roof_gravel_tan: { l: L.gravel, c: [0.332, 0.275, 0.216], r: 0.95, grid: 'gravel', cloud: 0.09, dirt: 0.5 }, roof_gravel_brown: { l: L.gravel, c: [0.15, 0.1215, 0.0905], r: 0.95, contrast: 1.1, grid: 'gravel', cloud: 0.12, dirt: 0.5 }, aggregate_tan: { l: L.gravel, c: [0.42, 0.34, 0.235], r: 0.95, cloud: 0.15, dirt: 0.3 }, concrete_walk: { l: L.concrete, c: [0.335, 0.302, 0.268], contrast: 1, r: 0.88, relief: 0.5, rl: 0, dirt: 0.7, cloud: 0.3 }, mulch_bark: { l: L.gravel, c: [0.076, 0.050, 0.034], size: 1.1, contrast: 1.5, sat: 0.35, r: 0.96, dirt: 0.2, cloud: 0.35 },
  roof_metal: paint([0.194, 0.2085, 0.2085], { r: 0.52, metal: 0.3, grid: 'seam', cloud: 0.1 }), roof_metal_dark: paint([0.042, 0.051, 0.064], { r: 0.6, metal: 0.01, grid: 'seam', cloud: 0.05, dirt: 0.4 }), roof_metal_red: paint([0.16, 0.085, 0.075], { r: 0.58, metal: 0.01, grid: 'seam', cloud: 0.06, dirt: 0.5 }), roof_metal_rose: paint([0.42, 0.27, 0.265], { r: 0.58, metal: 0.01, grid: 'seam', cloud: 0.05, dirt: 0.25 }), metal_seam_white: paint([0.57, 0.575, 0.58], { r: 0.5, grid: 'seam', dirt: 0.6, cloud: 0.04 }), roof_copper: { l: L.concrete, c: [0.25, 0.39, 0.33], contrast: 0.7, r: 0.72, grid: 'copperseam', dirt: 0.8, cloud: 0.1 },
  solar_panel: { l: L.concrete, c: [0.012, 0.018, 0.04], contrast: 0.1, r: 0.12, grid: 'solar' }, hvac: paint([0.47, 0.483, 0.483], { r: 0.66, metal: 0.18, grid: 'casing', dirt: 0.8, cloud: 0.1 }),
  louver: paint([0.3, 0.305, 0.31], { grid: 'louver' }), step_stone: { l: L.granite, c: [0.46, 0.455, 0.44], contrast: 0.7, r: 0.7, grid: 'step', dirt: 0.5, cloud: 0.12 },
  slate_paving: { l: L.concrete, c: [0.29, 0.272, 0.222], contrast: 0.8, r: 0.7, rv: 0.3, relief: 0.6, rl: 0, grid: 'flags', dirt: 0.4, cloud: 0.14 },
  step_concrete: { l: L.concrete, c: [0.46, 0.44, 0.405], contrast: 0.7, r: 0.86, relief: 0.5, rl: 0, dirt: 0.5, cloud: 0.2 }, paver_brick: { l: L.brick, c: [0.95, 1, 1.05], sat: 0.85, r: 0.86, relief: 0.8, grid: 'brick', cloud: 0.16 }, paver_brick_maroon: { l: L.brick, c: [0.51, 0.4, 0.34], sat: 0.8, r: 0.86, relief: 0.8, grid: 'palebrick', cloud: 0.16 },
  cloth_blue: cloth([0.007, 0.021, 0.088]), cloth_gold: cloth([0.56, 0.32, 0.035]), cloth_red: cloth([0.157, 0.017, 0.022]), cloth_white: cloth([0.55, 0.545, 0.53]),
  sign_dark: paint([0.03, 0.031, 0.034], { r: 0.3 }), concrete_lit: { l: L.concrete, c: [0.47, 0.455, 0.42], contrast: 0.8, r: 0.78, rv: 0.2, relief: 0.35, rl: 0, grid: 'form', dirt: 0.9, cloud: 0.18, lit: 0.15 }, lamp_cool: { l: L.concrete, c: [0.93, 1, 0.94], contrast: 0, r: 0.3, metal: -0.25 }, lamp_glow: { l: L.concrete, c: [1, 0.86, 0.66], contrast: 0, r: 0.3, metal: -0.25 }, shadow_void: { l: L.concrete, c: [0.004, 0.004, 0.004], contrast: 0, r: 1 },
  rubble_stone: { l: L.ashlar, c: [0.92, 0.84, 0.74], size: 2.6, r: 0.88, relief: 1.1, dirt: 0.5, cloud: 0.18 }, garden_rubble: { l: L.ashlar, c: [1.26, 1.17, 1.045], size: 1.8, contrast: 0.85, r: 0.88, relief: 1.1, dirt: 0.5, cloud: 0.16 }, plaster_ceiling: paint([0.74, 0.73, 0.7], { r: 0.9 }),
  granite_ashlar: { l: L.ashlar, c: [1.03, 0.975, 0.965], r: 0.86, relief: 1, dirt: 0.5, cloud: 0.14 },
  copper_brown: metal([0.23, 0.125, 0.082], 0.5, { contrast: 0.7, metal: 0.75, grid: 'panel', cloud: 0.3 }), copper_dark: paint([0.14, 0.095, 0.085], { r: 0.45, metal: 0.25, contrast: 0.4, dirt: 0.2, cloud: 0.14 }), copper_slate: metal([0.16, 0.125, 0.13], 0.58, { metal: 0.5, contrast: 0.6, grid: 'flatlock', cloud: 0.2 }), zinc_panel: metal([0.36, 0.37, 0.38], 0.55, { contrast: 0.45, metal: 0.8, grid: 'zinc', cloud: 0.12 }),
  terracotta_green: { l: L.stucco, c: [0.05, 0.18, 0.115], contrast: 0.75, r: 0.3, relief: 0.35, rl: 0, dirt: 0.5, cloud: 0.18 },
  terracotta_cream: { l: L.stucco, c: [0.58, 0.48, 0.355], r: 0.62, relief: 0.4, dirt: 0.9, cloud: 0.1 },
  // roofs and what stands on them
  fan: paint([0.405, 0.416, 0.414], { r: 0.64, metal: 0.12, grid: 'fan' }), coil: paint([0.07, 0.072, 0.075], { r: 0.6, metal: 0.3, grid: 'fins', dirt: 0.4 }), grating: paint([0.3, 0.305, 0.31], { r: 0.55, metal: 0.3, grid: 'grate' }),
  roof_capsheet: { l: L.gravel, c: [0.24, 0.236, 0.226], size: 0.5, contrast: 0.5, sat: 0.4, r: 0.95, grid: 'capsheet', dirt: 0.5, cloud: 0.05 }, roof_epdm: { l: L.concrete, c: [0.105, 0.106, 0.108], contrast: 0.5, r: 0.85, grid: 'rubber', dirt: 0.5, cloud: 0.05 },
  roof_membrane_grey: { l: L.concrete, c: [0.3, 0.297, 0.288], contrast: 0.35, r: 0.85, grid: 'membrane', dirt: 0.6, cloud: 0.07 }, roof_gravel_dark: { l: L.gravel, c: [0.15, 0.153, 0.128], r: 0.95, contrast: 1.1, grid: 'gravel', cloud: 0.2, dirt: 0.6 }, roof_sedum: { l: L.gravel, c: [0.114, 0.0885, 0.0385], size: 1, r: 0.95, contrast: 1.1, grid: 'sedum', cloud: 0.2, dirt: 0.6 },
  roof_tpo: { l: L.concrete, c: [0.68, 0.685, 0.68], contrast: 0.25, r: 0.6, grid: 'welded', dirt: 0.3, cloud: 0.02 }, roof_walkpad: { l: L.concrete, c: [0.2, 0.2, 0.198], contrast: 0.5, r: 0.88, relief: 0.6, rl: 0, grid: 'pads', dirt: 0.5, cloud: 0.12 },
  insulation_white: paint([0.6, 0.6, 0.585], { r: 0.55, contrast: 0.2, grid: 'jacket', dirt: 0.8, cloud: 0.1 }), paint_safety_yellow: paint([0.66, 0.4, 0.02], { r: 0.5, dirt: 0.3 }), galvanized: metal([0.38, 0.398, 0.415], 0.68, { metal: 0.3, contrast: 0.6, dirt: 0.5, cloud: 0.12 }),
  hvac_tan: paint([0.462, 0.404, 0.316], { r: 0.62, metal: 0.06, grid: 'casing', dirt: 0.8, cloud: 0.1 }), steel_rusty: { l: L.concrete, c: [0.17, 0.075, 0.04], contrast: 1.2, sat: 0.6, r: 0.85, relief: 0.4, rl: 0, dirt: 0.5, cloud: 0.3 }, metal_ribbed: paint([0.46, 0.465, 0.46], { r: 0.45, grid: 'ribbed', dirt: 0.5, cloud: 0.06 }),
  // the railway
  track_ballast: { l: L.gravel, c: [0.285, 0.274, 0.262], size: 3.2, contrast: 1.3, sat: 0.6, r: 0.95, cloud: 0.14, dirt: 0.4 }, track_ballast_rust: { l: L.gravel, c: [0.2, 0.156, 0.11], size: 3.2, contrast: 1.3, sat: 0.6, r: 0.95, cloud: 0.16, dirt: 0.4 },
  track_tie: { l: L.wood, c: [0.128, 0.103, 0.081], contrast: 1.1, sat: 0.6, r: 0.9, rv: 0.2, dirt: 0.4, cloud: 0.2 }, track_sleepers: { l: L.wood, c: [0.128, 0.108, 0.09], contrast: 0.9, sat: 0.6, r: 0.93, grid: 'sleepers', dirt: 0.3, cloud: 0.16 }, track_sleepers_rust: { l: L.wood, c: [0.128, 0.103, 0.081], contrast: 0.9, sat: 0.6, r: 0.93, grid: 'sleepersrust', dirt: 0.3, cloud: 0.16 },
  rail_side: { l: L.concrete, c: [0.098, 0.06, 0.042], contrast: 0.9, sat: 0.6, r: 0.8, dirt: 0.4, cloud: 0.2 }, rail_head: metal([0.5, 0.475, 0.445], 0.34, { contrast: 0.25, dirt: 0, cloud: 0.05 }), tie_plate: { l: L.concrete, c: [0.32, 0.275, 0.225], contrast: 0.8, sat: 0.5, r: 0.55, metal: 0.35, dirt: 0.4, cloud: 0.2 },
};

export const MATERIALS = list as { id: number; name: string; kind: string }[];
export const ID: Record<string, number> = Object.fromEntries(MATERIALS.map((m) => [m.name, m.id]));
export const COUNT = Math.max(...MATERIALS.map((m) => m.id)) + 1;
export const isGlass = (id: number): boolean => MATERIALS.find((m) => m.id === id)?.kind === 'glass';
/** See-through panes: a file and a program of their own. */
export const isClear = (id: number): boolean => MATERIALS.find((m) => m.id === id)?.kind === 'clear';
export const isWater = (id: number): boolean => MATERIALS.find((m) => m.id === id)?.kind === 'water';

/** Whites in full sun lie on the last flat bit of the film curve, where stone, stucco and paint all turn into the same blank white. What reflects more than 38 % gives back half of the surplus; the order from bright to dark stays. */
const calm = (r: Row): number => { const m = r.l < 0 ? [0.53, 0.525, 0.51] : MEAN_COLOUR[r.l] ?? [1, 1, 1].map(() => MEAN[r.l] ?? 1), y = r.c[0] * m[0] * 0.2126 + r.c[1] * m[1] * 0.7152 + r.c[2] * m[2] * 0.0722; return y > 0.38 && !r.metal && r.grid !== 'herring' && r.grid !== 'panels' && r.grid !== 'trio' ? (0.38 + (y - 0.38) * 0.5) / y : 1; };
/** Does the material have a pattern of its own, for which the second opaque program is needed near by? */
export const isSpecial = (id: number): boolean => { const r = T[MATERIALS.find((m) => m.id === id)?.name ?? '']; return !!r && (GRIDS[r.grid ?? 'none'][7] >= BARREL); };
/** Paint, plain metal, light and shadow: nothing on them has a place of its own, so their vertices need no texture coordinates. */
export const isPlain = (id: number): boolean => { const r = T[MATERIALS.find((m) => m.id === id)?.name ?? '']; return !!r && !isWater(id) && r.l === L.concrete && (r.grid ?? 'none') === 'none' && (r.contrast ?? 1) <= 0.35 && !r.relief; };
/** Colour in daylight, linear. */
export const albedoOf = (id: number): number[] => { const r = T[MATERIALS.find((m) => m.id === id)?.name ?? '']; return r ? r.c.map((v, i) => v * (MEAN_COLOUR[r.l]?.[i] ?? MEAN[r.l] ?? 1)) : [0.5, 0.5, 0.5]; };
const tiles = (g?: string): boolean => g === 'tile' || g === 'redtile' || g === 'blend';
/** Patterns that the program for a distance draws as well, instead of their average. */
const seenAfar = (g?: string): boolean => tiles(g) || g === 'fan' || g === 'stalls' || g === 'panels' || GRIDS[g ?? 'none'][7] === ROLLS;
/** Mean effect of such a pattern on the colour, for distances from which only that is left. Roof tiles stay as they are: the shader knows their average. */
const AVERAGE: Record<string, [number, number, number]> = { score: [0.94, 0.94, 0.94], rosa: [0.94, 0.94, 0.94], flags: [0.97, 0.97, 0.99], bluestone: [0.97, 0.97, 0.98], smallflags: [1.01, 1.01, 1.02], herring: [0.242, 0.104, 0.074], patina: [1.12, 1.18, 1.14], ties: [0.985, 0.985, 0.985], formed: [0.985, 0.985, 0.985], cobble: [0.915, 0.915, 0.92], weave: [0.95, 0.95, 0.95], trio: [0.273, 0.262, 0.252] };
/** Four vec4 per material: (colour, layer) (1/size, contrast, bias, saturation) (roughness, roughness by darkness, metalness, relief) (relief layer, grid, dirt, cloud). far: patterns replaced by their average. */
function rows(far: boolean): Float32Array {
  const u = new Float32Array(COUNT * 16);
  for (const m of MATERIALS) {
    const t = T[m.name]; if (!t) { if (m.kind !== 'glass' && m.kind !== 'clear') console.warn(`buildings: material ${m.name} has no look`); }
    const r = t ?? paint([0.5, 0.5, 0.5]), mean = MEAN[r.l] ?? 0.5, neutral = r.l >= 0 && !(r.l in MEAN), contrast = r.contrast ?? 1, plain = far && isSpecial(m.id) && !seenAfar(r.grid);
    const k = calm(r) * (neutral ? 2 : 1), f = plain ? AVERAGE[r.grid!] ?? [1, 1, 1] : [1, 1, 1], rl = r.rl ?? RELIEF[r.l] ?? -1, relief = rl < 0 ? 0 : r.relief ?? 0;
    u.set([...r.c.map((v, i) => v * k * f[i]), r.l, 1 / (r.size ?? SIZE[r.l] ?? 1), contrast, mean * (1 - contrast), r.sat ?? 1,
      r.r ?? 0.8, r.rv ?? 0, r.metal ?? 0, relief, Math.max(rl, 0), GRID_ID[plain ? 'none' : r.grid ?? 'none'], r.dirt ?? 0, r.cloud ?? 0], m.id * 16);
  }
  return u;
}
/** Three vec4 per grid: (cell, shift, joint) (darkness, tone, tilt, kind + depth / 2 of the joint) and the cut of veined slabs. */
const grids = (): Float32Array => new Float32Array(Object.entries(GRIDS).flatMap(([k, g]) => [...g.slice(0, 7), g[7] + (DEEP[k] ?? 0.8) / 2, ...(CUT[k] ?? [1, 1, 0, 0])]));

/** Mean colours of the layers with a colour of their own that are no marble, and of the seven marble walls. */
const MEAN_RGB: Record<number, number[]> = { ...MEAN_COLOUR, [L.limestone]: [0.566, 0.482, 0.372], [L.brick]: [0.265, 0.145, 0.107], [L.ashlar]: [0.415, 0.404, 0.379], [-1]: [0.511, 0.493, 0.486], [-2]: [0.504, 0.477, 0.487], [-3]: [0.465, 0.475, 0.49], [-4]: [0.474, 0.353, 0.291], [-5]: [0.537, 0.516, 0.514], [-6]: [0.48, 0.492, 0.5], [-7]: [0.456, 0.409, 0.382] };
/** What the short program (simple.glsl.ts) draws in place of a pattern: plain joints (cell, shift, width, darkness, tone), a factor for the colour. Without an entry: the material as seen from afar. */
const SHORT: Record<string, { grid?: number[]; colour?: [number, number, number]; own?: boolean }> = {
  tile: { grid: [0.2096, 0.2667, 0, 0.022, 0.3, 0.1] }, redtile: { grid: [0.2096, 0.2667, 0, 0.022, 0.3, 0.06] }, blend: { grid: [0.2096, 0.2667, 0, 0.022, 0.3, 0.32] }, weave: { grid: [0.2032, 0.1016, 0.5, 0.005, 0.5, 0.3] }, ties: { own: true }, formed: { own: true }, cobble: { own: true }, score: { own: true },
  flags: { grid: [0.74, 0.43, 1, 0.01, -0.8, 0.2] }, bluestone: { grid: [0.68, 0.4, 1, 0.005, 0.3, 0.1] }, smallflags: { grid: [0.5, 0.31, 1, 0.006, -0.45, 0.13] }, herring: { grid: [0.2032, 0.1016, 0.5, 0.004, 0.5, 0.5] },
  trio: { grid: [0.56, 0.4, 1, 0.005, 0.5, 0.45] }, stalls: { grid: [2.6, 16.8, 0, 0.1, -0.9, 0] }, panels: { grid: [2.1, 1.05, 0, 0.06, -1, 0.1], colour: [0.018, 0.023, 0.046] },
  membrane: { grid: [2.4, 15, 1, 0.05, 0.3, 0.12] }, capsheet: { grid: [1, 10, 1, 0.06, 0.4, 0.22] }, rubber: { grid: [3.05, 15, 1, 0.09, 0.2, 0.1] }, welded: { grid: [3.05, 24, 1, 0.05, 0.2, 0.05] }, gravel: {}, sedum: {}, fan: { grid: [4, 4, 0, 0, 2, 0.01], colour: [0.09, 0.09, 0.09] }, fins: { colour: [0.118, 0.121, 0.126] }, grate: { colour: [0.28, 0.285, 0.29] }, ribbed: { grid: [0.2, 50, 0, 0.03, 0.35, 0.02], colour: [0.72, 0.728, 0.72] },
};
/** F0 of the panes and what they let through, in the order of materials.json: window, curtain wall, dark, frosted, stained, blue-green, blue, petrol green. */
const PANES: [number, number, number, number, number][] = [[0.085, 0.88, 0.91, 0.88, 0], [0.125, 0.66, 0.74, 0.72, 0], [0.19, 0.14, 0.158, 0.17, 0], [0.05, 0.5, 0.52, 0.5, 1], [0.06, 0.24, 0.17, 0.12, 1], [0.14, 0.3, 0.55, 0.52, 0], [0.28, 0.34, 0.48, 0.52, 0], [0.2, 0.4, 0.54, 0.47, 0]];
/**
 * All looks for the short program, six vec4 per material: (colour, layer; + 0.25: marble cut slab by slab; −1…−7 a marble wall; −9 glass) (1/size, contrast, bias, saturation)
 * (cell, shift, joint) (darkness of the joint, tone, dirt, clouds) (mean colour of the surface, 1 = barrel tiles) (roughness, metalness or minus the light of a lamp, light of lamps on it after dusk, 0).
 */
export function simpleData(): Float32Array<ArrayBuffer> {
  const out = new Float32Array(COUNT * 24), near = rows(false), far = rows(true); let pane = 0;
  for (const m of MATERIALS) {
    if (m.kind === 'glass') { const [f0, r, g, b, blurred] = PANES[pane++] ?? PANES[0]; out.set([r, g, b, -9, f0, blurred, 0, 0, 1, 1, 0, 0, 0, 0, 0, 0, r * 0.1, g * 0.1, b * 0.1, 0, 0.05, 0, 0, 0], m.id * 24); continue; }
    const name = T[m.name]?.grid ?? 'none', o = SHORT[name] ?? (isSpecial(m.id) ? undefined : { own: true }), u = (o ? near : far).subarray(m.id * 16, m.id * 16 + 16), layer = u[3], grid = o?.grid ?? (o?.own ? GRIDS[name] : GRIDS.none), c = [0, 1, 2].map((i) => o?.colour?.[i] ?? (name === 'herring' || name === 'trio' ? far[m.id * 16 + i] : u[i]));
    const base = MEAN_RGB[layer] ?? [0.5, 0.5, 0.5], lum = base[0] * 0.3 + base[1] * 0.55 + base[2] * 0.15, cut = CUT[name] && layer >= 0 && layer <= L.veil ? 0.25 : 0, wall = layer < 0;
    out.set([...c, layer + cut, wall ? 1 / ((name === 'mosaic' ? 54 : 512) * GRIDS[name][0]) : u[4], u[5], u[6], u[7], ...(wall ? [1, 1, 0, 0, 0, 0] : grid.slice(0, 6)), u[14], u[15], ...c.map((v, i) => v * ((lum + (base[i] - lum) * u[7]) * u[5] + u[6])), tiles(name) ? 1 : 0, u[8], u[10], T[m.name]?.lit ?? 0, 0], m.id * 24);
  }
  return out;
}

const F32 = new Float32Array(1), U32 = new Uint32Array(F32.buffer), bits = (v: number): number => { F32[0] = v; return U32[0]; };
/** A half float, as unpackHalf2x16() reads it. */
const half = (v: number): number => { const x = bits(v), s = (x >>> 16) & 0x8000, e = ((x >>> 23) & 255) - 112, m = x & 0x7fffff; return e <= 0 ? (e < -10 ? s : s | (((m | 0x800000) + (1 << (13 - e))) >> (14 - e))) : s | Math.min(0x7bff, (e << 10) + ((m + 0x1000) >> 13)); };
const two = (a: number, b: number): number => (half(a) | (half(b) << 16)) >>> 0;
/**
 * All of it as a texture of 4 × 2 · COUNT texels of four unsigned numbers: one row per material, first as seen close by, then (from row COUNT on) as seen from afar. No phone
 * has room for that many uniforms. Sizes are full numbers, everything else is halved; TABLE_UNPACK in opaque.glsl.ts is the other side of this.
 */
export function tableData(): Uint32Array {
  const G = grids(), out = new Uint32Array(COUNT * 2 * 16), lit: number[] = []; for (const m of MATERIALS) lit[m.id] = T[m.name]?.lit ?? 0;
  for (const far of [0, 1]) { const M = rows(!!far); for (let i = 0; i < COUNT; i++) { const m = M.subarray(i * 16, i * 16 + 16), g = G.subarray(m[13] * 12, m[13] * 12 + 12); out.set([two(m[0], m[1]), two(m[2], m[3]), two(m[8], m[9]), two(m[10], m[11]), two(m[5], m[6]), two(m[7], m[12]), two(m[14], m[15]), bits(m[4]), bits(g[0]), bits(g[1]), two(g[2], g[3]), two(m[13], lit[i] ?? 0), two(g[4], g[5]), two(g[6], g[7]), two(g[8], g[9]), two(g[10], g[11])], (far * COUNT + i) * 16); } }
  return out;
}
