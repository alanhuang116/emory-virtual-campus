# Woodruff Memorial Research Building (WMB, 101 Woodruff Circle)

OSM relation/1629346, slug `woodruff-memorial`. Script `tools/buildings/landmarks/centre_woodruff_memorial.py`, entrance, lattice, drum and roof plant in `_wmb_parts.py`. Machines and roofing in `tools/buildings/roofs/woodruff-memorial.json`. Cameras in `tools/buildings/poses/woodruff-memorial.json`; `woodruff-memorial.points.json` beside it holds the measured pixels they were solved from.

Two houses in one. The Woodruff Memorial Building of 1952, given in memory of Ernest Woodruff, white stucco over a base of limestone with a tiled roof on wide eaves, with additions of 1964 and 1965 (in the prints of the 1950s the south-east wing is two storeys lower than today). The West Wing by Lord, Aeck & Sargent: building began in 1992, the first laboratories moved in in June 1994, 140,000 sq ft, eight storeys; the whole was renamed and dedicated on 8 March 1995. Later: first floor renewed by NELSON, Woodruff Circle rebuilt in 2012, a storm drain in front repaired in July and August 2025, the roof of the big plant room covered with white membrane between June 2024 and October 2025.

Heights are game heights (NAVD88 minus 280). Marks: [M] measured in photographs with a solved camera, [L] lidar of 2018, [A] aerials of January 2013, June 2024 and October 2025, [I] inferred.

## Frame

Origin (213.334, 239.1915) in the south-east corner of the block of 1952; x runs north along the front on Woodruff Circle, y goes west into the building.
`campus x = 213.334 − .2090 x − .9779 y`, `campus y = 239.1915 + .9779 x − .2090 y`.

Helpers of the script, all giving points of that frame: `S(t, d)` along the south-east side (t from the origin, d outwards), `N(x, y)` north wing (campus, turned by .95 degrees, origin (150, 254)), `V(u, v)` West Wing: `campus x = 115 + .5878 u + .8090 v`, `campus y = 256 − .8090 u + .5878 v`, u along the lattice to the south-east.

## What the neighbours draw

Only `emory-university-hospital` touches the house: its pavement at 6.98 and the sunken court at 3.3 south of the south-east corner, the low building with a tiled roof there, and the block over the lane (z 6.0 to 23.3) that runs against the south-east side at t 48 to 57. Between that block and the slanting wall stayed a wedge of up to 2.15 m; the lidar has its roof at 23.4 right up to this house, so the wedge is drawn here (triangle S(48.06, 2.15), S(48.06, 0), S(55.35, 0)). `emory-university-hospital-west` does not touch it. The low `telecommunications` building south of the lattice hides part of its foot in the only picture that shows it.

Corrections to `centre-hospital.md`: the north wing has 14 window columns, not 13; the drum is no circle and no ellipse; the light shelves and blades are on its west and south side only.

## Heights

| What | z |
|---|---|
| Floor of the main entrance; landing before it [M] | 7.05; 7.035 |
| Base of limestone: joints every .5025; ledge on top [M] | 11.89 |
| Bolster under the band with the name; band, letters .33 high [M] | 10.42 to 11.05; 11.05 to 11.82 |
| Window rows, sill / head [M]: basement | 4.65 / 6.70 |
| ground floor | 8.03 / 10.04 |
| first to fifth row of the stucco | 11.89 / 13.98, 15.36 / 17.46, 18.82 / 20.93, 22.27 / 24.41, 25.76 / 27.93 |
| Belt under the fourth row; band over the top row; moulding under the eaves [M] | 22.08 to 22.27; 27.93 to 28.10; 28.86 to 29.05 |
| Eaves, outer edge; ridge of the tiled roof, slope 21.0 degrees [L, M] | 29.70; 32.62 |
| Flat wings: roof; parapet [L] | 28.45; 29.12 |
| West Wing: high roof; parapet [L] | 33.05; 33.66 |
| Lift tower; penthouse of the north wing; plant room behind the tiles; plant block east [L] | 38.03; 33.14; 35.50; 32.65 |
| Glass of the lattice front [M 138, L] | 2.75 to 25.20 |
| Walkways of the lattice; its white tubes; the beam on top [M 138] | 6.40, 10.45, 13.97, 17.52, 21.06; 5.31, 8.81, 12.90, 16.38, 19.95, 23.50; 24.75 to 25.97 |
| Head of the shaft on the south block, across the parapet [L] | 33.60 to 35.40 |
| Drum: five storeys of glass, white bands at [M 072] | 10.95, 14.42, 17.89, 21.36, 24.83, 28.30 |
| Light court: floor; two terraces [L] | −1.2 (east) to −.5 (west); 3.78 and 1.55 |

## Plan and façades

* **Front on Woodruff Circle** [M, nelson_000 to 1.0 px, h_549g4f4r9d to 3.8 px]: 35.33 m long. The middle part, x 5.42 to 29.22, stands .26 m forward; the base .12 m before the stucco. Six window columns 3.674 m apart round the axis x 17.318, one more in each of the two end parts (x 3.234 and 31.402). Windows 1.196 m wide, one light above another, frames of khaki metal, tan sills; the ground floor has sills and flat lintels of limestone. Letters WOODRUFF and MEMORIAL left and right of the entrance.
* **Entrance** [M]: two pilasters under a segmental pediment open at the top with a finial, RESEARCH in the frieze; inside it a frame of green marble, a pair of dull aluminium doors with two lights each, over them a black panel with a light relief.
* **South-east side** [M, prints of the 1950s]: 57.5 m, direction −59.39 degrees. Thirteen window columns, `t = 2.911 + 3.68 k`; the first five under the tiled roof, the others in the flat wing, from there with a basement row. The first basement window is left out: it would stand in the slope.
* **Eaves** [M, L]: 1.65 m out from the end parts, 1.39 from the middle part, soffit cream, dark brown consoles every .707 m, a copper-brown board and a dark gutter.
* **North wing** [A, 072]: 14 columns 3.67 m apart from campus x 134.7; rows, belt and band as on the front. The wall of the ground floor is hidden by trees everywhere.
* **Lattice front** [M 138, L]: u 2.9 to 63.7. Glass with an upright every 1.244 m; 2.3 m in front of it 30 **dark grey** posts every 2.047 m, hung by groups of six white rods, three spindles on each, from five knuckles at 30.25 in the concrete above; five walkways of grating with a light front edge, six white tubes (the only bright lines of the screen), at every post a dark board .40 m wide with small white brackets, short dark panels between a walkway and the tube under it. Heights (.05 m) and widths come from profiles of brightness in 138, up the front and folded over the bays, against the model from the same camera under the same sun (21 June, 13.5 h). In the foot an opening u 28.6 to 34.1 with a white door.
* **Drum** [M 072 to 1.6 px, L]: the outline is the rim in the lidar (22 points in `RIM`). Panes .61 m wide between white fins; on the west and south side a shelf 1.18 m deep at every band and a blade of tilted plates above eye height. Round its roof a thick rounded white curb with a thin rail, on it a curved screen wall of smooth panels up to 33.7, joints every 3.8 m and at 31.4.
* **South block** [L, A, M 138]: eight storeys, three columns on the south-west wall, brown panels for glass in the top row, one dark joint at 21.40. A shaft 1.5 m wide stands 1.3 m before that wall from 17.5 to the parapet; at its foot a duct slants down to a mouth over the second column at 12.65. The south-east wall above the wing is plain with one door [obliques of June 2024]. The end wall of the lattice wing beside the block is blind down to z 25 [aerial of 2013]; below that nobody has seen it.
* **Light court** [L, A]: its west wall, the back of the wing of 1994, is **old rose** (dyed concrete or brick, the pictures do not tell; model: `concrete_mauve`) with eleven window columns; the others are light. The aerial of 2013 was taken about ten in the morning with the sun grazing this wall: the model has the same rose at that hour. The dark field in the middle of the wall in that picture (15 to 27 m from its south end, z 12 to 18) is no other material: the three obliques of June 2024 show the wall there as bright as beside it at the same height. In the later aerials all of it lies in deep shade.
* **North wall of the court** [L]: from campus (149.34, 253.59) to (169.5, 253.95), one line with the north wall of the high wing (146.3, 253.55): twelve hits on its face within .06 m, and the parapet. Until the evening of 29 December 2026 the model had it 1.2 m further north, where the penthouse stands on the roof; between the two lies a strip of roof 1.2 m wide, and the round duct beside the penthouse crosses it and turns down outside the wall.
* **Windows of the old wings in the court** [L]: the laser of 2018 came down almost parallel to the walls that look south and west and caught the sills, which stand out about .1 m: many pulses have their first return .1 above the sill heights of the street fronts and the next one further down. North wall: five columns, 3.73 + 3.67 k from its west end, opposite those of the street side, all seven rows. Between the shaft and the old block: three narrow windows side by side, centres 1.5, 2.9 and 4.35, about .95 wide, in all seven rows, and a pipe at 5.42. Old block: five columns opposite those of the front, but only some places have a sill, from the north (top row T, then r2 to r5, ground floor g, basement b): r4 g b; r3 r4 r5 g b; r5 g b; r5 g; T r2 r3. The rest of that wall is plain. The shaft that stands out into the court has none: thirteen hits, all on plain wall. The south-east wing faces away from the laser and repeats its outer side.
* **Low in the court** [L only]: an annex in the south corner, x 2.95 to 8.6, y 24.95 to 27.75, flat roof at 8.1 with a skylight (the laser saw a second surface 1.25 m under its top); a kerb .5 m high along the wall of the high terrace. In the north-east corner a platform at 14.0, about 2.3 m square, that the laser went through, so a grating. On the terrace two strips (x 21.2 to 23, y 24.5 to 31.5 and x 24.4 to 25, y 27 to 30) where something 1.1 m high let most of each pulse through: shrubs or railings, not drawn. Nobody has seen any of it.
* **Roof plant**: under *Roof and rear sides*.

## Roof and rear sides

December 2026: 13 roofings and 97 things in `roofs/woodruff-memorial.json`; cooling towers, their decks, the pit, hoods, rusty beams and the big tapering duct in `_wmb_parts.py`. Evidence: lidar of 2018, drone pictures 138 and 072 of 2019, aerial of January 2013, three obliques of June 2024, vertical aerial of October 2025. Places good to .3 m, those of small caps to .5 m, heights to .2 m.

**Measured**

* **Roofing** [2025, the obliques as a check], mean colours: high roof 80/87/92 and the strip along the court 70/79/80, smooth and dark; south block the same, a little lighter; north wing, drum and the gap behind the tiles brown-grey gravel, about 120; south-east wing white sheet, 171, newer than the lidar; plant block east and plant room white, 187, the strip before the plant room white only since 2025. Tiles paler than the stock material, 160/115/110.
* **Six cooling towers with eleven cells**, evaporative, not air-cooled units as this file said before: casing of dull sheet, dark louvres below, on the flat top a low ring round every fan. North wing: 7.35 x 5.2 m with two fans and two single ones, tops 34.65, on a steel deck at 29.93; plant block east 7.5 x 5.5, two fans, 37.3; by the court 3.85 x 5.2, one fan, 34.8; in the pit of the high roof (u 40.9 to 57.55, v 1.1 to 10.35, floor 25.15) 8.6 x 8.2, four fans, 34.7, gratings on both sides, a white rail.
* **Laboratory exhausts on the strip along the court** (newer than the lidar): four fans in ivory wind bands with rust, rims at 34.9, beside the tapering duct from the high wing; three slender grey ones, rims at 35.4, with two pale round ducts, a thin stack to 41.7 and two flat ducts out of the wall of the south block.
* **South block**: round duct 1 m thick between two rust-brown elbows, half-round hoods, white fan, hatch. **Plant room**: three more hoods, low boxes, bright patches of 2025. **Gap behind the tiles**: rusty steel beams that carry nothing any more, ladder. **South-east wing**: duct with a tall pale stack and a rusty fan, six white lids, one roof-top unit.
* **High roof**: nearly empty. Pale streaks that water left across it, a spot where the longest ends, a slab 4.9 m square and .25 m high north of the pit, four white caps that came after 2018, a low curb across. No moss any more: the dark blotches of 2019 were gone in 2024.
* **Walls over the roofs** [138, 072]: south side of the plant block east an open dark hall between white columns with a wide duct, a brace and yellow pipes; louvre and vent in the north face of the lift tower; a row of dark openings inside the north parapet of the penthouse; three bent pipes on the north slope of tiles.

**Guessed**

* Drains, walkway pads, vent pipes of the south-east wing; doors, sections and pipe ends of the machines; the lower ends of the pipes in the court; gratings between the towers; the inside of the plant block east; joints of the blind end wall.
* Left out: cables, loose things on the gap roof, what is smaller than .4 m and shows in one picture only.

## Colours

Tone against the stucco of the same wall in nelson_000 (red, green, blue): base 1.05, .95, .88 (model 1.04, .98, .88); frame of the entrance 1.25, 1.15, 1.07 (1.19, 1.12, 1.07); green marble .44, .49, .40 (.44, .49, .41); belts .50, .42, .33 (.64, .55, .47: the tint of the kit goes no darker). The additions are cleaner than the front: smooth stucco of the same tone, the south block and the houses on the roofs a shade lighter.

Materials that would fit better than the ones used: a green marble with dark veins, sRGB about (131, 146, 126) (now `paver_sage`); a dressed limestone of (197, 183, 162) beside the stucco of (191, 187, 174) (now `stucco_sand`, with the joints and the tone of the single blocks drawn by the script); tan cast stone of (160, 142, 115) for sills and belts; dull aluminium of (169, 168, 162) for the doors.

## Ground

In `.cache/ref/centre/woodruff-memorial/terrain_wanted.json`: the ground dips by up to a metre along every wall because the interpolation reaches into the house; the place before the entrance lies at 7.02 over its whole width; the lane before the opening in the lattice at −1.85; the floor of the court. Things on the place, shrubs and trees: `props_wanted.json` there. The door sills and the landings have fixed heights, only the feet of the walls follow the ground, so run the script again after the ground has changed.

## Not certain, not modelled

* Door on the north side, twelfth column (campus 175.1, 268.8): a guess. The bicycle stands of the map and the low box leave this space free; no photograph shows the ground floor.
* The two low walls before the north side: outline and tops from aerials and lidar, their stone is a guess.
* Trees of the court: a crescent of eight in its western half, the lidar of 2018 has their tops at 14.5, 14.1 and 4.9 to 8.9, the near infrared of October 2025 still shows leaves there and none in the eastern half, which is paved. They belong to the planting of the campus, not to this model; places in the handover of December 2026: campus (169.8, 231.4) 14.7 m, (159.5, 245.5) 15.2, (172.5, 234.7) 9.5, (173.8, 239.6) 8.4, (172.5, 244.4) 8.9, (168.5, 247.3) 8.4, (163.9, 247.2) 7.4, (165.5, 239.8) 5.6, crowns 2.0 to 2.5 m in radius; shrubs along the north wall in its eastern half, from (161.8, 252.1) to (169.7, 252.2), 3.2 m wide, 6 m high at the wall and 3.6 at the outer edge, still green in October 2025; those of the western half, (152.2, 252.2) to (159.5, 252.4), were there in 2018 and show no green in 2025.
* In the north-east corner the wall of the old block is recessed by about 1.1 m over a length of 2.3 m, not drawn.
* Windows of the court on its south-east side, the end wall of the lattice wing below z 25 (drawn blind with joints at the floors), the feet of the drum and of the lattice, the face of the wedge over the lane: no picture.
* The relief over the entrance is a simplified tracing of the old print.
* Left out: three windows beside the door with a purple film (2019 to 2021), brown streaks under the eaves, cameras on the wall. The emblem on the old plaque is left out on purpose.
* The areaway with a balustrade along the south-east side in the prints of the 1950s is gone; the low building of the hospital stands there.
* The solved camera of 072 stands inside the outline of the Student Center, so the comparison picture for it shows a wall of that house.

## Photographs

`.cache/ref/centre/woodruff-memorial/`, all with address in `sources.txt`: `nelson_000` (NELSON, after the renewal), `h_129p2ngfpt`, `h_269m37pw7g`, `h_549g4f4r9d` (undated prints of the Emory library, 1950s to 1970s), `news_aerial2013` (Emory News); `.cache/ref/centre/studentcenter/138.jpg` (from a drone, the Student Center nearly finished) and `072.jpg`; aerials of June 2024 and the state aerial of October 2025. None of them is shipped. News and history: Emory Report of 17 January and 20 March 1995, the building history of the Facilities Management pages, Emory News of May 2012, January 2013 and July 2025.

## Checks (29 December 2026, after the work on the roofs)

LOD0 59,728, LOD1 8,967, LOD2 1,788 triangles (before the roofs 55,714, 8,341, 1,545). Since that evening the kit gives every window its sill at LOD1, about 200 triangles here. Roof against the lidar: median .07 m, bias −.01 m (the root mean square of 2.6 m comes from edges, gratings and the pit). Outline: median .43 m as `check.py` counts it, which mixes in the open lattice (+1.16) and the roofs of the hospital that touch the south-east side (−1.0); measured directly at the walls about .1 m. `foot.py` nothing to repair, `holes.py` none in 5,221 places. `peep.py --closed`: 1,722 faces get their second side, no opening from 266 places. The 400 overlaps that the script reports are the drawn joints of the limestone base.
