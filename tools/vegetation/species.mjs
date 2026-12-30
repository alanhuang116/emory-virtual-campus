// Species and growth forms of the Atlanta Piedmont that the campus really has. Sizes follow the lidar height classes of this site.
// Habits, trunk diameters and crown shapes after: Burns & Honkala, Silvics of North America (USDA, public domain); USDA FEIS.
//
// H height, R crown radius, base = crown base / height, K foliage points, card = bough length (m), dbh = trunk diameter (m)

const W = { along: 0.75, out: 0.75, up: 0.12, jit: 0.22, face: 0.55, roll: 48, flat: 0 };
const oak = { sp: 'white_oak', profile: 'dome', lobes: 0.20, card: 1.95, inner: 0.10, shell: 0.42, clump: 0.34, holes: 0.47, layer: 1.25, reach: 1, sway: 0.012, wander: 1.25, leader: 0.6, inertia: 0.55, lift: 0.12, gnarl: 0.085, orient: { ...W }, cover: 0.62 };
const willow = { ...oak, sp: 'willow_oak', profile: 'round', card: 1.95, gnarl: 0.05, leader: 0.82, holes: 0.45, lobes: 0.17, orient: { ...W, up: 0.05 }, cover: 0.55 };
const maple = { ...oak, sp: 'red_maple', profile: 'oval', card: 1.7, gnarl: 0.045, leader: 0.72, holes: 0.45, lobes: 0.17, lift: 0.22, orient: { ...W, up: 0.28 }, cover: 0.58 };
const tulip = { ...oak, sp: 'tulip', profile: 'oval', card: 1.9, gnarl: 0.035, leader: 0.95, holes: 0.48, clump: 0.38, lobes: 0.17, lift: 0.22, orient: { ...W, up: 0.25 }, cover: 0.56 };
// the giants of the Quad: a short thick trunk, one fork, some fifteen limbs that rise from it like the hairs of a broom (photographs: fork at 3.5 to 4 m, no pole in the middle)
const sugar = { ...maple, sp: 'sugar_maple', profile: 'dome', card: 2.6, inner: 0.08, holes: 0.46, sway: 0.005, wander: 0.55, smooth: 8, leader: 0.11, inertia: 0.6, lift: 0.14, gnarl: 0.03, orient: { ...W, up: 0.22 }, cover: 0.6, stout: 0.32, tip: 0.0145 };
const pine = { sp: 'pine', profile: 'pine', lobes: 0.24, card: 1.55, inner: 0.05, shell: 0.35, clump: 0.42, holes: 0.50, layer: 1.7, reach: 0.9, sway: 0.010, wander: 0.7, smooth: 7, leader: 0.96, inertia: 0.7, lift: 0.16, gnarl: 0.06, orient: { along: 0.7, out: 0.6, up: 0.42, jit: 0.2, face: 0.4, roll: 60, flat: 0 }, cover: 0.52, tip: 0.013 };
const magnolia = { ...oak, sp: 'magnolia', profile: 'cone', card: 1.45, inner: 0.05, shell: 0.55, holes: 0.24, clump: 0.55, lobes: 0.08, leader: 0.96, gnarl: 0.03, lift: 0.1, orient: { ...W, up: 0.3, roll: 40 }, cover: 0.64 };
const gum = { ...oak, sp: 'sweetgum', profile: 'column', card: 1.75, gnarl: 0.035, leader: 0.96, holes: 0.44, lobes: 0.15, lift: 0.16, orient: { ...W, up: 0.15 }, cover: 0.57 };
const beech = { ...oak, sp: 'beech', profile: 'round', card: 1.95, gnarl: 0.05, leader: 0.88, holes: 0.45, layer: 1.7, lobes: 0.16, lift: 0.04, orient: { ...W, up: 0.02, face: 0.25, roll: 30, flat: 0.35 }, cover: 0.52 };

export const MODELS = [
  { id: 'oak_open_xl', ...oak, H: 25, R: 12, base: 0.36, K: 357, card: 2.7, dbh: 1.1, limbs: { n: 13, from: 0.0, to: 0.42, el: [20, 62], bend: 0.35, rise: 1.7, low: 0.95 } },
  { id: 'oak_open_l', ...oak, H: 20, R: 8.2, base: 0.34, K: 336, dbh: 0.82, limbs: { n: 11, from: 0.0, to: 0.36, el: [30, 66], bend: 0.35, rise: 1.9, low: 0.95 } },
  { id: 'oak_open_m', ...oak, H: 13.5, R: 4.9, base: 0.32, K: 210, dbh: 0.42, card: 1.7, limbs: { n: 9, from: 0.0, to: 0.5, el: [25, 60], bend: 0.5, rise: 1.5 } },
  { id: 'oak_forest_xl', ...oak, profile: 'forest', H: 36, R: 10.2, base: 0.38, K: 361, card: 2.5, dbh: 0.95, inner: 0.06, limbs: { n: 11, from: 0.0, to: 0.62, el: [24, 60], bend: 0.6, rise: 2 } },
  { id: 'oak_forest_a', ...oak, profile: 'forest', H: 34, R: 6.6, base: 0.46, K: 319, dbh: 0.72, inner: 0.06, limbs: { n: 9, from: 0.0, to: 0.62, el: [28, 62], bend: 0.7, rise: 2 } },
  { id: 'oak_forest_b', ...oak, profile: 'forest', H: 28, R: 5.0, base: 0.42, K: 252, dbh: 0.52, inner: 0.06, limbs: { n: 8, from: 0.0, to: 0.62, el: [30, 60], bend: 0.7, rise: 2 } },
  { id: 'willow_open_xl', ...willow, H: 25, R: 10.8, base: 0.34, K: 357, card: 2.5, dbh: 1.0, limbs: { n: 15, from: 0.0, to: 0.64, el: [10, 56], bend: 0.35, rise: 1.2 } },
  { id: 'willow_open_l', ...willow, H: 22, R: 7.4, base: 0.33, K: 361, dbh: 0.8, limbs: { n: 13, from: 0.0, to: 0.66, el: [12, 58], bend: 0.35, rise: 1.2 } },
  { id: 'willow_open_m', ...willow, H: 12.5, R: 3.9, base: 0.31, K: 193, dbh: 0.34, card: 1.6, limbs: { n: 14, from: 0.0, to: 0.75, el: [18, 55], bend: 0.35, rise: 1.2 } },
  { id: 'willow_forest', ...willow, profile: 'forest', H: 30, R: 5.6, base: 0.40, K: 277, dbh: 0.6, inner: 0.06, limbs: { n: 10, from: 0.0, to: 0.7, el: [28, 60], bend: 0.6, rise: 1.8 } },
  { id: 'maple_open_m', ...maple, H: 12, R: 4.0, base: 0.30, K: 202, dbh: 0.32, card: 1.6, limbs: { n: 10, from: 0.0, to: 0.55, el: [38, 66], bend: 0.35, rise: 2 } },
  { id: 'maple_open_s', ...maple, H: 7.6, R: 2.15, base: 0.34, K: 109, dbh: 0.13, card: 1.15, tip: 0.008, limbs: { n: 10, from: 0.0, to: 0.6, el: [42, 68], bend: 0.3, rise: 2 } },
  { id: 'maple_forest', ...maple, profile: 'forest', H: 24, R: 4.0, base: 0.42, K: 202, dbh: 0.38, inner: 0.05, limbs: { n: 9, from: 0.0, to: 0.7, el: [38, 66], bend: 0.5, rise: 2 } },
  { id: 'tulip_open', ...tulip, H: 26, R: 5.6, base: 0.28, K: 328, dbh: 0.72, limbs: { n: 22, from: 0.0, to: 0.88, el: [14, 58], bend: 0.5, rise: 1 } },
  { id: 'tulip_forest_xl', ...tulip, profile: 'forest', H: 40, R: 8.6, base: 0.44, K: 361, card: 2.3, dbh: 1.0, inner: 0.06, limbs: { n: 16, from: 0.0, to: 0.85, el: [24, 60], bend: 0.6, rise: 1.4 } },
  { id: 'tulip_forest_a', ...tulip, profile: 'forest', H: 37, R: 5.6, base: 0.50, K: 277, dbh: 0.72, inner: 0.06, limbs: { n: 14, from: 0.0, to: 0.85, el: [28, 62], bend: 0.6, rise: 1.4 } },
  { id: 'tulip_forest_b', ...tulip, profile: 'forest', H: 31, R: 4.0, base: 0.47, K: 210, dbh: 0.48, inner: 0.06, limbs: { n: 12, from: 0.0, to: 0.85, el: [30, 62], bend: 0.6, rise: 1.4 } },
  { id: 'pine_open', ...pine, H: 24, R: 4.5, base: 0.44, K: 353, dbh: 0.52, limbs: { n: 26, whorl: 4, from: 0.0, to: 0.94, el: [2, 48], bend: 0.9, sag: -0.2, rise: 0.8 } },
  { id: 'pine_forest_a', ...pine, H: 34, R: 4.1, base: 0.60, K: 294, dbh: 0.55, limbs: { n: 20, whorl: 4, from: 0.0, to: 0.94, el: [6, 50], bend: 0.9, sag: -0.2, rise: 0.8 } },
  { id: 'pine_forest_b', ...pine, H: 28, R: 3.2, base: 0.58, K: 218, dbh: 0.40, limbs: { n: 17, whorl: 4, from: 0.0, to: 0.94, el: [6, 50], bend: 0.9, sag: -0.2, rise: 0.8 } },
  { id: 'magnolia_l', ...magnolia, H: 13, R: 4.3, base: 0.07, K: 336, dbh: 0.42, limbs: { n: 30, from: 0.0, to: 0.93, el: [2, 45], bend: 0.3, rise: 0.4 } },
  { id: 'magnolia_s', ...magnolia, H: 7.5, R: 2.6, base: 0.07, K: 193, dbh: 0.2, card: 1.15, tip: 0.009, limbs: { n: 24, from: 0.0, to: 0.93, el: [5, 48], bend: 0.3, rise: 0.4 } },
  { id: 'gum_open', seed: 23, ...gum, H: 17, R: 4.0, base: 0.24, K: 269, dbh: 0.42, limbs: { n: 28, from: 0.0, to: 0.93, el: [8, 55], bend: 0.35, rise: 0.8 } },
  { id: 'gum_forest', ...gum, profile: 'forest', H: 30, R: 4.3, base: 0.45, K: 235, dbh: 0.48, inner: 0.06, limbs: { n: 15, from: 0.0, to: 0.88, el: [22, 60], bend: 0.5, rise: 1.2 } },
  { id: 'beech_open', ...beech, H: 19, R: 6.2, base: 0.26, K: 328, dbh: 0.62, limbs: { n: 18, from: 0.0, to: 0.8, el: [12, 58], bend: 0.1, rise: 0.8 } },
  { id: 'beech_forest_xl', ...beech, profile: 'forest', H: 33, R: 9.0, base: 0.28, K: 370, card: 2.35, dbh: 0.85, inner: 0.07, limbs: { n: 16, from: 0.0, to: 0.8, el: [12, 56], bend: 0.2, rise: 1 } },
  { id: 'beech_forest', ...beech, profile: 'forest', H: 28, R: 5.6, base: 0.34, K: 277, dbh: 0.52, inner: 0.07, limbs: { n: 14, from: 0.0, to: 0.8, el: [15, 58], bend: 0.2, rise: 1 } },
  { id: 'dogwood', ...beech, sp: 'dogwood', profile: 'tier', H: 6.2, R: 3.1, base: 0.28, K: 168, dbh: 0.15, card: 1.12, clump: 0.6, holes: 0.38, layer: 2.0, leader: 0.8, step: 0.2, tip: 0.007, gnarl: 0.07, lift: 0.02, orient: { ...W, up: 0.16, face: 0.1, roll: 26, flat: 0.45 }, cover: 0.68, limbs: { n: 10, from: 0.0, to: 0.7, el: [12, 48], bend: 0.15, rise: 1 } },
  { id: 'crape', ...maple, sp: 'crape', profile: 'vase', H: 6.4, R: 2.35, base: 0.30, K: 143, dbh: 0.10, card: 1.12, clump: 0.7, holes: 0.33, stems: 5, step: 0.2, tip: 0.006, gnarl: 0.05, orient: { ...W, up: 0.4, out: 0.6, roll: 60 }, cover: 0.6, limbs: { n: 14, from: 0.0, to: 0.5, el: [58, 72], bend: 0.2, rise: 3, low: 1 } },
  { id: 'cherry', ...maple, sp: 'cherry', profile: 'tier', H: 7.2, R: 3.7, base: 0.28, K: 193, dbh: 0.26, card: 1.4, clump: 0.55, holes: 0.36, leader: 0.55, step: 0.22, tip: 0.008, gnarl: 0.07, lift: 0.05, orient: { ...W, up: 0.12, roll: 42 }, cover: 0.55, limbs: { n: 9, from: 0.0, to: 0.35, el: [28, 55], bend: 0.05, rise: 2.2 } },
  { id: 'holly', ...magnolia, sp: 'holly', profile: 'cone', H: 8.6, R: 2.4, base: 0.05, K: 227, dbh: 0.2, card: 1.05, tip: 0.007, holes: 0.2, step: 0.22, orient: { ...W, up: 0.2, roll: 60 }, cover: 0.6, limbs: { n: 30, from: 0.0, to: 0.94, el: [2, 42], bend: 0.3, rise: 0.3 } },
  { id: 'cedar', ...magnolia, sp: 'cedar', profile: 'column', H: 10.5, R: 2.1, base: 0.05, K: 244, dbh: 0.24, card: 1.15, tip: 0.007, holes: 0.2, step: 0.24, orient: { ...W, up: 0.75, roll: 70 }, cover: 0.6, limbs: { n: 34, from: 0.0, to: 0.94, el: [22, 60], bend: 0.4, rise: 0.4 } },
  { id: 'understory', ...beech, sp: 'red_maple', profile: 'oval', H: 11.5, R: 2.4, base: 0.34, K: 101, dbh: 0.14, card: 1.45, tip: 0.008, holes: 0.42, layer: 1.6, leader: 0.94, orient: { ...W, up: 0.1, face: 0.2, roll: 34, flat: 0.25 }, cover: 0.52, limbs: { n: 13, from: 0.0, to: 0.86, el: [18, 55], bend: 0.3, rise: 1 } },
];
/** Added later. They follow after the shrubs, so that the numbers of all others in the planting stay as they are. */
export const LATER = [
  { id: 'sugar_maple_xl', seed: 24, ...sugar, H: 24, R: 12, base: 0.22, K: 365, dbh: 1.25, limbs: { n: 17, from: 0, to: 0.16, el: [20, 84], fan: 0.8, bend: 0.12, rise: 2, low: 0.66 } },
  // trees planted a few years ago: a thin stem, few boughs, and one sees through the crown (photographs of the research buildings, 2023 and 2024); a large tree made small is a dense ball
  { id: 'maple_young', seed: 12, ...maple, profile: 'column', H: 5.6, R: 1.35, base: 0.3, K: 31, dbh: 0.1, card: 0.75, tip: 0.005, holes: 0.46, clump: 0.7, leader: 0.94, step: 0.18, limbs: { n: 14, from: 0.0, to: 0.86, el: [40, 66], bend: 0.35, rise: 1.4 } },
  { id: 'beech_young', seed: 31, ...beech, profile: 'column', H: 6.2, R: 1.45, base: 0.32, K: 38, dbh: 0.1, card: 0.8, tip: 0.005, holes: 0.42, clump: 0.7, leader: 0.94, step: 0.18, limbs: { n: 16, from: 0.0, to: 0.88, el: [30, 60], bend: 0.35, rise: 1.2 } },
  { id: 'maple_young_l', seed: 5, ...maple, H: 7.6, R: 2.0, base: 0.32, K: 60, dbh: 0.13, card: 0.95, tip: 0.006, holes: 0.47, clump: 0.6, leader: 0.9, step: 0.2, limbs: { n: 15, from: 0.0, to: 0.82, el: [38, 64], bend: 0.35, rise: 1.5 } },
  { id: 'willow_young', seed: 5, ...willow, profile: 'oval', H: 6.4, R: 1.7, base: 0.28, K: 50, dbh: 0.11, card: 0.85, tip: 0.005, clump: 0.65, leader: 0.94, step: 0.18, limbs: { n: 18, from: 0.0, to: 0.9, el: [22, 58], bend: 0.3, rise: 1 } },
  { id: 'gum_young', seed: 23, ...gum, H: 7, R: 1.5, base: 0.22, K: 48, dbh: 0.11, card: 0.85, tip: 0.005, clump: 0.65, step: 0.2, limbs: { n: 20, from: 0.0, to: 0.92, el: [15, 56], bend: 0.35, rise: 0.9 } },
  { id: 'tulip_young', seed: 5, ...tulip, profile: 'column', H: 8.5, R: 1.65, base: 0.3, K: 50, dbh: 0.12, card: 0.95, tip: 0.006, clump: 0.6, step: 0.2, limbs: { n: 18, from: 0.0, to: 0.9, el: [30, 60], bend: 0.4, rise: 1.1 } },
  { id: 'pine_young', seed: 5, ...pine, profile: 'cone', H: 7, R: 1.7, base: 0.12, K: 66, dbh: 0.12, card: 0.9, tip: 0.007, holes: 0.42, clump: 0.6, step: 0.2, limbs: { n: 28, whorl: 4, from: 0.0, to: 0.94, el: [14, 52], bend: 0.8, rise: 0.8 } },
];
