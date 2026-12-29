const clamp = (x: number, a: number, b: number): number => (x < a ? a : x > b ? b : x), leafOf = (sx: number, sy: number): number => clamp(Math.sqrt(sx * Math.sqrt(sx * sy)), 0.62, 1.45);
/**
 * The height of a drawn tree: so many metres for every 1 of its scale, and so many for every 1 of the size of its twigs. The twigs of a small tree are nearly as long as those of a large one, so they stand farther out over its wood:
 * scaled by its height alone a young maple came out a tenth taller than the survey had measured it. Found from the shapes themselves, model by model; it holds within one percent.
 */
const TALL: Readonly<Record<string, readonly [number, number]>> = {
  oak_open_xl: [23.52, 1.26], oak_open_l: [18.75, 1.32], oak_open_m: [12.59, 1.20], oak_forest_xl: [34.29, 1.51], oak_forest_a: [33.09, 0.71], oak_forest_b: [26.73, 1.03], willow_open_xl: [24.28, 0.74],
  willow_open_l: [21.06, 0.94], willow_open_m: [11.47, 1.27], willow_forest: [28.72, 1.25], maple_open_m: [11.17, 1.09], maple_open_s: [6.95, 1.29], maple_forest: [22.69, 1.15], tulip_open: [25.09, 1.01],
  tulip_forest_xl: [38.99, 0.88], tulip_forest_a: [36.32, 0.60], tulip_forest_b: [29.93, 0.91], pine_open: [23.24, 0.77], pine_forest_a: [32.92, 0.69], pine_forest_b: [27.31, 0.32], magnolia_l: [12.41, 1.09],
  magnolia_s: [7.21, 0.88], gum_open: [16.33, 1.05], gum_forest: [28.55, 1.28], beech_open: [18.12, 1.11], beech_forest_xl: [31.72, 1.31], beech_forest: [27.35, 0.58], dogwood: [5.95, 0.64], crape: [5.80, 0.71],
  cherry: [6.81, 0.87], holly: [8.06, 0.97], cedar: [9.98, 1.02], understory: [10.77, 0.98], sugar_maple_xl: [23.01, 1.18],
};
/** Fits a model to a measured height and radius of the crown: how much wider and taller than the model it is drawn, and how much larger its leaves are. Its highest leaf then stands as high as the survey says. */
export function fitted(m: { id: string; H: number; rc: number }, h: number, r: number): [sx: number, sy: number, leaf: number] {
  const wide = (sy: number): number => clamp(r / m.rc, 0.42 * sy, 2.4 * sy), t = TALL[m.id]; let sy = clamp(h / m.H, 0.3, 2.2), sx = wide(sy); if (t) { sy = clamp((h - t[1] * leafOf(sx, sy)) / t[0], 0.24, 2.2); sx = wide(sy); } return [sx, sy, leafOf(sx, sy)];
}
