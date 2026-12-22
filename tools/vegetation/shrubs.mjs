// Shrubs and ground covers of the campus beds. H height, R radius (half length for hedges), K cards, card = twig length in metres.
// shape: mound | ball | cushion | block | carpet. tight 1 = sheared surface, 0 = natural.
export const SHRUBS = [
  { id: 'boxwood', kind: 'shrub', sp: 'box', shape: 'ball', H: 1.0, R: 0.62, K: 160, card: 0.36, tight: 0.5 },
  { id: 'boxwood_low', kind: 'shrub', sp: 'box', shape: 'mound', H: 0.65, R: 0.6, K: 128, card: 0.34, tight: 0.35 },
  { id: 'dwarf', kind: 'shrub', sp: 'dwarf', shape: 'cushion', H: 0.75, R: 0.66, K: 144, card: 0.32, tight: 0.62 },
  { id: 'hedge', kind: 'shrub', sp: 'box', shape: 'block', H: 1.0, R: 0.8, W: 0.42, K: 224, card: 0.36, tight: 0.8 },
  { id: 'holly_shrub', kind: 'shrub', sp: 'holly', shape: 'ball', H: 1.9, R: 1.05, K: 240, card: 0.62, tight: 0.35 },
  { id: 'laurel', kind: 'shrub', sp: 'laurel', shape: 'ball', H: 2.1, R: 1.15, K: 224, card: 0.62, tight: 0.15 },
  { id: 'laurel_low', kind: 'shrub', sp: 'laurel', shape: 'mound', H: 0.95, R: 0.66, K: 128, card: 0.44, tight: 0.2 },
  { id: 'laurel_hedge', kind: 'shrub', sp: 'laurel', shape: 'block', H: 1.6, R: 1.0, W: 0.5, K: 208, card: 0.56, tight: 0.7 },
  { id: 'azalea', kind: 'shrub', sp: 'azalea', shape: 'mound', H: 1.05, R: 0.85, K: 192, card: 0.45, tight: 0.1 },
  { id: 'azalea_low', kind: 'shrub', sp: 'azalea', shape: 'mound', H: 0.7, R: 0.62, K: 112, card: 0.40, tight: 0.1 },
  { id: 'ivy', kind: 'cover', sp: 'ivy', shape: 'carpet', H: 0.22, R: 0.85, K: 16, card: 0.62 },
];
