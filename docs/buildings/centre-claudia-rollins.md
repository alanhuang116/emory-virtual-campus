# Claudia Nance Rollins Building (1522 Clifton Road), Rollins School of Public Health

OSM way/167782415, slug `claudia-rollins`. Script `tools/buildings/landmarks/centre_claudia_rollins.py`, parts shared by the three houses of the school in `_rsph_parts.py`. The glazed bridge to Grace Crum belongs to this script. General facts: `centre-rollins.md`; where the two differ, this file is right (measured later, with more cameras).

The S/L/A/M Collaborative (architects); 190,000 sq ft, nine storeys, 2010, LEED Silver. Heights are game heights (NAVD88 minus 280). Marks: [M] measured in photographs, [L] lidar of 2018, [A] aerial, [I] inferred.

## Frame

Origin (44.1, 749.3), turned by 165 degrees: x runs along the lawn front from the east corner to the west-north-west, y into the building towards the drive. Every arc of the house has one centre, C (3.25, −81.81); one module is 4.99 degrees, three lights of glass. Angles run from 92 degrees at the south-east end to 54 at the west end.

| Arc | Radius |
|---|---|
| Glass box on the lawn side | 80.95 |
| Base on the lawn side; wall beside and above the box; stone wall of the lobby | 82.72; 84.78; 85.82 |
| Road side: upper wall; piers of the base; walls between the piers | 113.92; 113.52; 112.88 |

## Heights

| What | z |
|---|---|
| Ground floor, all three doors on the plaza side [M] | 15.0 |
| Storeys above: floors [M] | 19.7, 24.45, 28.73, 33.0, 37.28, 41.56, 45.84, 50.12 |
| Underside of the upper body: north and east; south and road side; glass box [M] | 23.42; 23.87; 23.80 |
| Foot of the glass of the box [M] | 24.86 |
| Parapet; soffit of the eaves; parapet of the north-west tower [M] | 51.55; 54.1; 53.45 |
| Eave line; tiles: 54.95 at the gutter, 58.16 at the penthouse; edge and roof of the penthouse [L] | 54.9; 26.8 degrees; 61.5, 61.12 |
| Bridge: lower edge of its floor band, floor band, glass, roof edge [M] | about 19.0, 19.90, 20.60, 25.58 to 26.42 |

## What makes the house

* **Lawn front**: one sheet of blue-green glass, six storeys, hung about a metre out over a base of limestone piers; strips of mint enamel glass 1.38 m high in front of every floor (.17 m of them below the floor), double rails; every facet is three lights of 1.10 degrees, one light of .57 at the corner.
* **Base towards the lawn**: piers at 80.31, 75.33, 70.52 and 65.06 degrees, champagne frames, class rooms behind. In front of it the **trellis**: a steel beam on pairs of round posts with tapered fins and glass on top; posts at campus (11.2, 768.1), (16.8, 763.8), (22.7, 760.1), (28.8, 756.9), (35.3, 754.3).
* **Road side** (convex): light stucco above, pairs of double mullions every 4.99 degrees from 87.80, limestone piers below.
* **South corner**: a round glass front of slender uprights behind a big steel column; before it a raised terrace of granite flags behind a low curved wall with the name of the school, steps down to the drive. The terrace joins the floor under the bridge without a step; a strip of concrete 1.1 m wide runs along the foot of the low wall.
* **Main entrance** at the east corner under the bridge: pink marble with letters over the door, limestone wall of the lobby.
* **Eaves**: clay-tiled slope of 26.8 degrees far out over the walls, flat light boxes below the margin of the soffit, kinked downpipes; a set-back top storey behind the parapets.
* **Bridge** to Grace Crum at first-floor level: curved on the south side, straight on the north side, butterfly roof lowest along the middle [L], three thick and two thin steel columns.
* **Paving**: the floor under the bridge, the apron before the main entrance and the raised terrace are flamed blue-grey granite, flags .60 m square in straight rows, each a little different in shade, with one row of mauve flags along the curved south edge and along the north edge (`rsph/004`, `rsph/018`, `rsph2/006`). North of it the plaza is light concrete. A line of dark grey stone, .3 to .4 m wide, runs from the floor under the bridge past the bowls and round the lawn (`rsph/002`, `rsph2/005`, `rsph2/006`); the model draws it as far as the lawn. The corner between the apron, the floor under the bridge and that line, (46.5, 741.8), (45.2, 736.6), (47.9, 735.9), is concrete that the model lays too, because the ground is cut open wherever the floors of a model enclose a place. All of this lies 1 to 5 cm over the drawn ground; near (47.6, 733.8) it swells gently over the pit of a tree that is gone.

## Roof and rear sides

* **Slope** [L, aerials of 2021, 2023 and 2025]: its height d metres in from the eave line is 55.08 + (d - 1.1) x .505. The colour of the tiles in the aerial of 2025 is (.30, .13, .105) linear: `roof_tile` with tint 215. Round it runs the pale line that every aerial shows, a metal gutter .85 m wide. Hip tiles on the corners, rods against lightning every 7 m (`rsph2/007`). The slope runs on one metre behind the walls of the penthouse, so that nobody looks down between the two.
* **Four openings** in the slope over the terrace on the road side [A 2025]: between radius 110.9 and 112.4, middles at 81.6, 79.4, 76.9 and 74.7 degrees, 3.1, 4.05, 4.15 and 3.0 m long, dark in one frame of white sheet. They are open: one looks down on the terrace, and the ceiling of the eaves shows them from below.
* **Penthouse** [L, A]: white walls up to 61.5, white membrane with streaks of dirt at 61.12. Toward the road a long band of louvres, 59.03 to 60.65, after the black band in the massing sketch of the architects (`rsph3/004`).
* **On it** (27 lines in `tools/buildings/roofs/claudia-rollins.json`; places to .3 m, heights from the lidar to .1 m): five pale boxes with a ridge, 2 to 2.6 by 3 to 4.9 m and 1.05 to 1.5 m high, each turned with the curve of the house; a row of four exhaust fans, 3.9 m high, on one box 6.7 m long, their four long shadows are what one sees first in 2025; a row of cabinets on a frame along the parapet toward the lawn; one small round fan; three drains with their dirt.
* **Top floor behind the parapets**: the curved hall opens on the terrace of the road side, paved in light concrete at 50.3, with fields of five tall windows with a low light over each, a pair of doors in one of them (`rsph2/015`, taken in the hall).
* **North-west tower**: its side above the terrace of the lawn front, from the roof of that terrace (50.3) to the parapet (53.45), is a plain wall. It follows from the plan; no photograph shows it.
* **Guessed**: the windows of the top floor toward the lawn; the band of louvres, which no photograph shows; the hatch and the thin pipes on the penthouse; the rods on its coping; the names of the machines (the lidar gives their size, not what they do).

## Doors

| Door | Campus (x, y) | Level | What leads to it |
|---|---|---|---|
| Main entrance under the bridge | (39.47, 731.78) | 15.0 | granite flags, flush |
| Lobby, towards the lawn | (35.68, 747.64) | 15.0 | concrete before the lawn front |
| Class rooms, fourth bay of the lawn front | (10.89, 764.33) | 15.0 | concrete under the trellis |

Ground asked for: `.cache/work/centre/claudia-rollins_terrain.json` (two floors, two beds, the level of the floor carried on 3 m behind the three doors).

## Fit

Against the lidar of 2018: roof .16 m (median), outline .67 m (median; the eaves hang 2.5 to 3 m over the walls, the tool measures the edge of the roof).

## Not certain, not modelled

* The windows of the west block, of the north-west side of the tower and of the last bay of the road side come from one slanting aerial view; how they are divided is a guess.
* The words on the pink marble over the main entrance cannot be read in any photograph; the name of the house is assumed.
* The five columns of the bridge stand where five photographs place them, within about .3 m.
* A wooden, slatted, oval "pod" stands in the lobby (`rsph/006`, `rsph2/011`, `012`). The glass there shows a painted lobby, not this one.
* The service yard on the hospital road is known from a plan only and is not drawn.
* The mint panels of the real house are a stronger blue green, about (.24, .47, .45), than the mint of the material table.
* Shields and emblems are left out on purpose.

## Photographs

`.cache/ref/centre/rsph/` 001–010, 016–020 (Emory; SLAM), `.cache/ref/centre/rsph2/` 001–024 (Emory filming locations, Flickr; `sources.txt`), aerials of 2025. None of them is shipped.
