import list from '../../../../data/content/measure.json';

/** Where three trees stand so free that everybody sees where their tops are, the smallest first; world metres. The places are found and tried by tools/play/stations.mjs. */
export interface Station { readonly x: number; readonly z: number; readonly trees: readonly (readonly [x: number, z: number])[] }
/** In the file they are campus metres: to the east, to the north. */
export const STATIONS: readonly Station[] = (list as { places: { at: number[]; trees: number[][] }[] }).places.map((p) => ({ x: p.at[0], z: -p.at[1], trees: p.trees.map(([x, y]) => [x, -y] as const) }));
