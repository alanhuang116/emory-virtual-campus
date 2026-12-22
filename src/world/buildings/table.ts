import list from '../../../tools/buildings/materials.json';

/**
 * The look of every building material. One row = one entry of tools/buildings/materials.json, found by its name.
 * Colours are linear albedos of the real thing in daylight; layers marked N are neutral (mean 0.5) and take the colour given here.
 */
export const LAYER = { white: 0, grey: 1, dark: 2, pink: 3, flow: 4, gold: 5, peach: 6, limestone: 7, granite: 8, stucco: 9, concrete: 10, boards: 11, brick: 12, wood: 13, tile: 14, shingle: 15, slate: 16, gravel: 17, ashlar: 18 } as const;
const L = LAYER, SIZE: Record<number, number> = { [L.flow]: 2.56, [L.limestone]: 1.6, [L.granite]: 0.9, [L.stucco]: 1.6, [L.concrete]: 2.4, [L.boards]: 2.4, [L.brick]: 1.6256, [L.wood]: 1.2, [L.tile]: 2.4, [L.shingle]: 2, [L.slate]: 2.2, [L.gravel]: 1.6, [L.ashlar]: 3.2 };
const MEAN: Record<number, number> = { [L.flow]: 0.478, [L.limestone]: 0.495, [L.brick]: 0.177, [L.tile]: 0.236, [L.ashlar]: 0.404 };
const RELIEF: Record<number, number> = { [L.stucco]: 0, [L.boards]: 1, [L.brick]: 2, [L.tile]: 3, [L.shingle]: 4, [L.slate]: 5, [L.ashlar]: 6 };

/** Joints and seams drawn by the shader: cell width and height (m), shift of every other row (1 = each row its own), joint width; darkness of the joint, tone change per cell, tilt per cell, kind. */
type Grid = [w: number, h: number, shift: number, joint: number, dark: number, tone: number, tilt: number, kind: number];
const FLAT = 0, LAP = 1, RIB = 2, SLAT = 3, BARREL = 4, SCORE = 5, DRIP = 6, FLAGS = 7, FOLD = 8, TRIPLE = 9, HERRING = 10;
export const GRIDS: Record<string, Grid> = {
  none: [1, 1, 0, 0, 0, 0, 0, FLAT],
  brick: [0.2032, 0.067733, 0.5, 0, 0, 0.18, 0.012, FLAT],
  tile: [0.24, 0.342857, 0, 0, 0, 0.07, 0, BARREL],
  shingle: [0.31, 0.142857, 0.37, 0, 0, 0.1, 0, FLAT],
  limestone: [1.2, 0.6, 0.5, 0.005, 0.45, 0.07, 0.003, FLAT],
  granite: [0.9, 0.6, 0, 0.006, -0.9, 0.05, 0.004, FLAT],
  base: [1.05, 0.5, 0.5, 0.006, -0.8, 0.07, 0.004, FLAT],
  walk: [50, 1.5, 0, 0.006, 0.8, 0.07, 0.005, FLAT],
  paver: [0.914, 0.914, 0, 0.008, 0.8, 0.24, 0.006, FLAT],
  courses: [1.2, 0.438, 0.5, 0.003, 0.45, 0.13, 0.003, FLAT],
  cuts: [1.75, 0.9733, 0.5, 0.0001, 0, 0.07, 0.002, FLAT],
  streaks: [0.75, 50, 0, 0.002, 0.5, 0.05, 0.003, FLAT],
  precast: [3, 1.5, 0, 0.018, 0.55, 0.06, 0.002, FLAT],
  form: [2.4, 1.2, 0, 0.006, 0.35, 0.06, 0.002, FLAT],
  panel: [1.5, 0.9, 0, 0.012, 0.75, 0.04, 0.006, FLAT],
  zinc: [0.6, 0.43, 0.5, 0.005, 0.5, 0.12, 0.012, FLAT],
  siding: [4.2, 0.15, 0.37, 0.007, 0.55, 0.03, 0.07, LAP],
  seam: [0.41, 50, 0, 0.035, 0.42, 0.03, 0.8, RIB],
  louver: [2.4, 0.11, 0, 0.035, 0.88, 0, 0.5, SLAT],
  soffit: [0.14, 3.6, 0.5, 0.005, 0.6, 0.14, 0.004, FLAT],
  ceiling: [0.07, 3.6, 0.5, 0.006, 0.72, 0.22, 0.004, FLAT],
  flags: [0.06, 0.06, 0, 0.01, -0.8, 0.4, 0.006, FLAGS],
  cloth: [0.3, 50, 0, 0, 0, 0, 0.3, FOLD],
  membrane: [3, 12, 0, 0.05, 0.1, 0.05, 0, FLAT],
  solar: [0.166, 0.166, 0, 0.006, -1.6, 0.05, 0.002, FLAT],
  step: [1.5, 50, 0, 0.006, 0.45, 0.06, 0.002, FLAT],
  boards: [3.2, 0.1, 1, 0.011, 0.55, 0.3, 0.03, LAP],
  shingletile: [0.28, 0.36, 0.5, 0.022, 0.85, 0.34, 0.06, LAP],
  score: [0.031, 50, 0, 0.0075, 0.42, 0, 0.4, SCORE],
  strips: [0.1, 50, 0, 0.003, 0.036, 0.03, 0.003, FLAT],
  panelstone: [1.75, 0.9733, 0.5, 0.007, 0.6, 0.07, 0.003, FLAT],
  slab: [0.62, 0.62, 1, 0.004, 0.5, 0.44, 0.004, FLAT],
  large: [1.5, 1.251, 0.5, 0.006, 0.38, 0.05, 0.002, FLAT],
  drip: [1, 50, 0, 0, 0.82, 0, 0, DRIP],
  square: [0.6, 0.6, 0, 0.005, 0.55, 0.07, 0.003, FLAT],
  long: [1.6, 50, 0, 0.003, 0.35, 0.16, 0.003, FLAT],
  triple: [1.7, 0.73, 1, 0.003, 0.35, 0.1, 0.003, TRIPLE],
  herring: [0.2032, 0.1016, 0, 0, 0, 0, 0, HERRING],
  deck: [0.146, 50, 0, 0.006, 0.86, 0.34, 0.016, FLAT],
};
export const GRID_ID: Record<string, number> = Object.fromEntries(Object.keys(GRIDS).map((k, i) => [k, i]));

interface Row {
  /** Layer of the albedo array, or −1…−5 for the marble walls (coursed, broken range, veined panels, pink, small stones), or −10 = glows. */ l: number;
  /** Colour of neutral layers, factor for the others. */ c: [number, number, number];
  /** Metres that the layer covers; negative = turned by 90 degrees. */ size?: number; contrast?: number; sat?: number;
  /** Roughness, and how much rougher dark spots are. */ r?: number; rv?: number; metal?: number;
  /** Strength of the relief, and which one if not the layer's own. */ relief?: number; rl?: number;
  grid?: string;
  /** Streaks, splashed base, dirt in corners. */ dirt?: number;
  /** Large soft clouds. */ cloud?: number;
}
const marble = (l: number, c: [number, number, number] = [0.94, 0.94, 0.935], o: Partial<Row> = {}): Row => ({ l, c, r: 0.5, rv: 0.35, dirt: 0.36, cloud: 0.09, ...o });
const paint = (c: [number, number, number], o: Partial<Row> = {}): Row => ({ l: L.concrete, c, contrast: 0.12, sat: 0.3, r: 0.42, dirt: 0.35, cloud: 0.05, ...o });
const stucco = (c: [number, number, number]): Row => ({ l: L.stucco, c, contrast: 0.8, r: 0.9, relief: 0.9, dirt: 0.45, cloud: 0.1 });
const cloth = (c: [number, number, number]): Row => ({ l: L.concrete, c, contrast: 0.05, sat: 0.1, r: 0.92, relief: 0.1, rl: 0, grid: 'cloth', dirt: 0.15, cloud: 0.04 });
const metal = (c: [number, number, number], r: number, o: Partial<Row> = {}): Row => ({ l: L.concrete, c, contrast: 0.2, sat: 0.3, r, metal: 1, dirt: 0.25, cloud: 0.07, ...o });
const pale: Row = { l: L.limestone, c: [1.045, 1.045, 1.09], sat: 0.8, contrast: 0.9, r: 0.74, rv: 0.2, dirt: 0.5, cloud: 0.1 };

const T: Record<string, Row> = {
  marble_slab: marble(-1), marble_calico: marble(-2), marble_white: marble(-3), marble_pink: marble(-4), marble_grey: marble(-3, [0.74, 0.75, 0.765]),
  marble_panel: marble(L.flow, [1.15, 1.145, 1.13], { contrast: 0.55, sat: 0.8, grid: 'panelstone' }), stone_panel: { l: L.concrete, c: [0.5, 0.445, 0.38], contrast: 0.3, r: 0.6, grid: 'panelstone', dirt: 0.35, cloud: 0.08 },
  limestone: { l: L.limestone, c: [1, 1, 1], r: 0.72, rv: 0.2, grid: 'limestone', dirt: 0.6, cloud: 0.12 }, limestone_plain: pale, limestone_large: { ...pale, grid: 'large' },
  slate_slab: { l: L.concrete, c: [0.128, 0.122, 0.118], contrast: 0.9, r: 0.5, rv: 0.3, grid: 'slab', dirt: 0.3, cloud: 0.1 },
  granite: { l: L.granite, c: [0.275, 0.27, 0.262], contrast: 0.8, sat: 0.4, r: 0.5, grid: 'granite', dirt: 0.4, cloud: 0.06 },
  granite_brown: { l: L.granite, c: [0.285, 0.236, 0.21], contrast: 1.05, sat: 0.5, r: 0.45, grid: 'base', dirt: 0.4, cloud: 0.07 },
  granite_pink: { l: L.granite, c: [0.185, 0.108, 0.092], contrast: 0.9, sat: 0.4, r: 0.45, grid: 'granite', dirt: 0.4, cloud: 0.06 },
  walk_concrete: { l: L.concrete, c: [0.3, 0.265, 0.232], contrast: 0.7, r: 0.82, relief: 0.5, rl: 0, grid: 'walk', dirt: 0.5, cloud: 0.2 },
  paver_buff: { l: L.concrete, c: [0.28, 0.26, 0.2], contrast: 1, r: 0.86, relief: 0.5, rl: 0, grid: 'paver', dirt: 0.8, cloud: 0.34 },
  marble_ashlar: marble(L.flow, [1.02, 1.025, 1.025], { contrast: 0.8, sat: 0.8, grid: 'courses' }), marble_veined: marble(L.flow, [0.98, 0.99, 1.015], { size: 1.45, contrast: 1.5, sat: 0.6, grid: 'cuts' }),
  marble_streaked: { l: L.flow, c: [1.17, 1.11, 0.98], contrast: 3.2, sat: 0.9, size: 1.15, r: 0.28, rv: 0.2, grid: 'streaks', dirt: 0.25, cloud: 0.05 },
  marble_blue: marble(L.flow, [0.93, 0.945, 0.975], { size: 1.7, contrast: 1.2, sat: 0.7, grid: 'triple' }), marble_broken: marble(-5, [1, 1, 1]), marble_blush: marble(L.peach, [1.02, 0.81, 0.81], { size: 1.8, contrast: 1.2, grid: 'long' }),
  marble_plain: paint([0.57, 0.57, 0.562], { r: 0.45, dirt: 0.2 }), marble_rosa: { l: L.wood, c: [0.45, 0.31, 0.27], contrast: 0.7, sat: 0.6, size: -1.9, r: 0.42, rv: 0.3, dirt: 0.3, cloud: 0.1 },
  metal_taupe: paint([0.155, 0.137, 0.12], { metal: 0.25, dirt: 0.25 }), metal_khaki: paint([0.238, 0.223, 0.181], { r: 0.4, metal: 0.15, dirt: 0.25 }), paint_bluegrey: paint([0.36, 0.4, 0.41], { r: 0.4, dirt: 0.2 }), spandrel_teal: paint([0.16, 0.27, 0.26], { r: 0.12, dirt: 0.15 }),
  paver_herring: { l: L.concrete, c: [0.5, 0.5, 0.5], contrast: 0.9, r: 0.78, relief: 0.4, rl: 0, grid: 'herring', dirt: 0.4, cloud: 0.12 }, asphalt: { l: L.gravel, c: [0.158, 0.152, 0.143], size: 0.6, contrast: 0.9, sat: 0.3, r: 0.93, relief: 0.8, rl: 0, dirt: 0.3, cloud: 0.16 },
  paver_pale: { l: L.concrete, c: [0.42, 0.42, 0.385], contrast: 0.7, r: 0.78, relief: 0.3, rl: 0, grid: 'square', dirt: 0.4, cloud: 0.16 }, paver_sage: { l: L.concrete, c: [0.19, 0.215, 0.185], contrast: 0.7, r: 0.78, relief: 0.3, rl: 0, grid: 'square', dirt: 0.4, cloud: 0.16 },
  wood_deck: { l: L.wood, c: [0.235, 0.205, 0.172], contrast: 0.8, sat: 0.6, r: 0.82, rv: 0.2, grid: 'deck', dirt: 0.5, cloud: 0.16 }, wood_weathered: { l: L.wood, c: [0.225, 0.198, 0.168], contrast: 0.8, sat: 0.6, r: 0.82, rv: 0.2, dirt: 0.5, cloud: 0.16 },
  stucco_cream: stucco([0.585, 0.508, 0.392]), stucco_white: stucco([0.562, 0.548, 0.512]), stucco_tan: stucco([0.5, 0.395, 0.28]), stucco_grey: stucco([0.42, 0.41, 0.39]), stucco_greige: stucco([0.54, 0.455, 0.4]), stucco_ivory: stucco([0.562, 0.507, 0.457]),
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
  metal_panel_light: paint([0.55, 0.56, 0.57], { r: 0.38, grid: 'panel' }), metal_panel_dark: paint([0.085, 0.09, 0.096], { r: 0.38, grid: 'panel' }),
  siding_white: paint([0.565, 0.557, 0.535], { r: 0.55, grid: 'siding', dirt: 0.6, relief: 0.2, rl: 0 }), siding_grey: paint([0.36, 0.37, 0.375], { r: 0.55, grid: 'siding', dirt: 0.6, relief: 0.2, rl: 0 }),
  paint_white: paint([0.57, 0.562, 0.54]), paint_cream: paint([0.555, 0.503, 0.411]), paint_teal: paint([0.06, 0.165, 0.19], { r: 0.38 }), paint_umber: paint([0.05, 0.033, 0.026], { r: 0.44 }), paint_red: paint([0.22, 0.022, 0.02], { r: 0.35 }), paint_green: paint([0.022, 0.07, 0.04], { r: 0.35 }), paint_navy: paint([0.015, 0.025, 0.062], { r: 0.35 }), paint_black: paint([0.018, 0.018, 0.02], { r: 0.4 }), paint_charcoal: paint([0.085, 0.09, 0.098], { r: 0.4 }), paint_grey: paint([0.19, 0.2, 0.21], { r: 0.45 }),
  granite_black: { l: L.granite, c: [0.02, 0.0205, 0.0215], contrast: 0.6, r: 0.15, dirt: 0.15, cloud: 0.04 },
  bronze_ochre: metal([0.265, 0.187, 0.078], 0.4, { metal: 0.35 }), bronze_dark: metal([0.085, 0.07, 0.056], 0.42), bronze_brown: paint([0.25, 0.185, 0.125], { r: 0.45 }), aluminium: metal([0.7, 0.71, 0.72], 0.36),
  wood_door: { l: L.wood, c: [0.15, 0.08, 0.045], contrast: 0.75, r: 0.42, rv: 0.4, dirt: 0.2 }, wood_soffit: { l: L.wood, c: [0.36, 0.215, 0.12], contrast: 0.7, r: 0.6, rv: 0.4, grid: 'soffit', dirt: 0.2 }, wood_ceiling_red: { l: L.wood, c: [0.3, 0.118, 0.05], contrast: 0.7, r: 0.5, rv: 0.4, grid: 'ceiling', dirt: 0.2 },
  roof_tile: { l: L.tile, c: [0.88, 0.8, 0.7], r: 0.8, rv: -0.2, relief: 1, grid: 'tile', dirt: 0.5, cloud: 0.26 }, roof_tile_red: { l: L.tile, c: [0.554, 0.331, 0.228], r: 0.8, rv: -0.2, relief: 1, grid: 'tile', dirt: 0.5, cloud: 0.22 },
  roof_shingle_grey: { l: L.shingle, c: [0.165, 0.166, 0.168], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.2 }, roof_shingle_brown: { l: L.shingle, c: [0.17, 0.122, 0.09], r: 0.93, relief: 1, grid: 'shingle', dirt: 0.5, cloud: 0.2 },
  roof_tile_flat: { l: L.concrete, c: [0.185, 0.068, 0.052], contrast: 0.7, r: 0.58, rv: 0.2, grid: 'shingletile', dirt: 0.4, cloud: 0.16 },
  roof_slate: { l: L.slate, c: [0.155, 0.16, 0.165], r: 0.6, rv: 0.3, relief: 1, dirt: 0.4, cloud: 0.24 },
  roof_membrane: { l: L.concrete, c: [0.5, 0.495, 0.48], contrast: 0.6, r: 0.8, grid: 'membrane', dirt: 0.5, cloud: 0.2 }, roof_gravel: { l: L.gravel, c: [0.33, 0.31, 0.275], r: 0.95, cloud: 0.25, dirt: 0.5 },
  roof_metal: paint([0.2, 0.215, 0.215], { r: 0.4, metal: 0.4, grid: 'seam', cloud: 0.1 }), roof_metal_dark: paint([0.042, 0.051, 0.064], { r: 0.6, grid: 'seam', cloud: 0.12, dirt: 0.4 }), roof_metal_red: paint([0.16, 0.085, 0.075], { r: 0.58, grid: 'seam', cloud: 0.14, dirt: 0.5 }), metal_seam_white: paint([0.57, 0.575, 0.58], { r: 0.5, grid: 'seam', dirt: 0.6, cloud: 0.1 }), roof_copper: { l: L.concrete, c: [0.25, 0.39, 0.33], contrast: 0.7, r: 0.72, grid: 'seam', dirt: 0.8, cloud: 0.3 },
  solar_panel: { l: L.concrete, c: [0.012, 0.018, 0.04], contrast: 0.1, r: 0.12, grid: 'solar' }, hvac: paint([0.5, 0.51, 0.505], { r: 0.45, metal: 0.3, dirt: 0.8, cloud: 0.12 }),
  louver: paint([0.3, 0.305, 0.31], { grid: 'louver' }), step_stone: { l: L.granite, c: [0.46, 0.455, 0.44], contrast: 0.7, r: 0.7, grid: 'step', dirt: 0.5, cloud: 0.12 },
  slate_paving: { l: L.concrete, c: [0.29, 0.272, 0.222], contrast: 0.8, r: 0.7, rv: 0.3, relief: 0.6, rl: 0, grid: 'flags', dirt: 0.4, cloud: 0.14 },
  step_concrete: { l: L.concrete, c: [0.46, 0.44, 0.405], contrast: 0.7, r: 0.86, relief: 0.5, rl: 0, dirt: 0.5, cloud: 0.2 }, paver_brick: { l: L.brick, c: [0.95, 1, 1.05], sat: 0.85, r: 0.86, relief: 0.8, grid: 'brick', cloud: 0.16 },
  cloth_blue: cloth([0.007, 0.021, 0.088]), cloth_gold: cloth([0.28, 0.165, 0.03]), cloth_red: cloth([0.157, 0.017, 0.022]), cloth_white: cloth([0.55, 0.545, 0.53]),
  sign_dark: paint([0.03, 0.031, 0.034], { r: 0.3 }), lamp_glow: { l: -10, c: [1, 0.86, 0.66] }, shadow_void: { l: L.concrete, c: [0.004, 0.004, 0.004], contrast: 0, r: 1 },
  rubble_stone: { l: L.ashlar, c: [0.92, 0.84, 0.74], size: 2.6, r: 0.88, relief: 1.1, dirt: 0.5, cloud: 0.18 }, plaster_ceiling: paint([0.74, 0.73, 0.7], { r: 0.9 }),
  granite_ashlar: { l: L.ashlar, c: [1.08, 1.08, 1.07], r: 0.86, relief: 1, dirt: 0.5, cloud: 0.14 },
  copper_brown: metal([0.23, 0.125, 0.082], 0.5, { contrast: 0.7, metal: 0.75, grid: 'panel', cloud: 0.3 }), zinc_panel: metal([0.36, 0.37, 0.38], 0.55, { contrast: 0.45, metal: 0.8, grid: 'zinc', cloud: 0.12 }),
  terracotta_green: { l: L.stucco, c: [0.045, 0.19, 0.125], contrast: 0.5, r: 0.3, relief: 0.35, rl: 0, dirt: 0.5, cloud: 0.18 },
  terracotta_cream: { l: L.stucco, c: [0.58, 0.48, 0.355], r: 0.62, relief: 0.4, dirt: 0.9, cloud: 0.1 },
};

export const MATERIALS = list as { id: number; name: string; kind: string }[];
export const ID: Record<string, number> = Object.fromEntries(MATERIALS.map((m) => [m.name, m.id]));
export const COUNT = Math.max(...MATERIALS.map((m) => m.id)) + 1;
export const isGlass = (id: number): boolean => MATERIALS.find((m) => m.id === id)?.kind === 'glass';

/** Four vec4 per material: (colour, layer) (1/size, contrast, bias, saturation) (roughness, roughness by darkness, metalness, relief) (relief layer, grid, dirt, cloud). */
export function materialUniform(): Float32Array {
  const u = new Float32Array(COUNT * 16);
  for (const m of MATERIALS) {
    const t = T[m.name]; if (!t) { if (m.kind !== 'glass') console.warn(`buildings: material ${m.name} has no look`); }
    const r = t ?? paint([0.5, 0.5, 0.5]), mean = MEAN[r.l] ?? 0.5, neutral = r.l >= 0 && !(r.l in MEAN), contrast = r.contrast ?? 1;
    const rl = r.rl ?? RELIEF[r.l] ?? -1, relief = rl < 0 ? 0 : r.relief ?? 0;
    u.set([...(neutral ? r.c.map((v) => v * 2) : r.c), r.l, 1 / (r.size ?? SIZE[r.l] ?? 1), contrast, mean * (1 - contrast), r.sat ?? 1,
      r.r ?? 0.8, r.rv ?? 0, r.metal ?? 0, relief, Math.max(rl, 0), GRID_ID[r.grid ?? 'none'], r.dirt ?? 0, r.cloud ?? 0], m.id * 16);
  }
  return u;
}
export const gridUniform = (): Float32Array => new Float32Array(Object.values(GRIDS).flat());
