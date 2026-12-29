# Grace Crum Rollins Building (1518 Clifton Road), Rollins School of Public Health

OSM way/190480051, slug `grace-rollins`. Script `tools/buildings/landmarks/centre_grace_rollins.py`, parts shared by the three houses of the school in `_rsph_parts.py`. General facts: `centre-rollins.md`; where the two differ, this file is right (measured later, with more cameras).

Lord Aeck Sargent, 1993–95, dedicated 9 February 1995. Heights are game heights (NAVD88 minus 280). Marks: [M] measured in photographs, [L] lidar of 2018, [A] aerial, [I] inferred.

## Frame

Origin (53.077, 759.004), turned by −61.42 degrees: x runs along the plaza from the west corner to the south corner, y into the building towards Clifton Road. The floors measure 51.2 × 25.5 m at their edge [L]. Everything stands on one grid: 13 lines every 3.73 m about x 25.615 across the plaza front, 6 lines every 3.80 m about y 12.75 in the depth. Fins, window bars and the slots of the podium lie on it.

## Heights

| What | z |
|---|---|
| Front doors under the link to Claudia Nance [M] | 15.08 |
| Doors of the cafe: at the north-west corner, on the plaza side [M] | 15.30, 15.075 |
| Upper doors on the side of Clifton Road; walk before them [M] | 20.40; 20.35 to 20.55 |
| Floors of the tower [M] | 20.65, 24.55, 28.40, 32.22, 36.05, 39.88, 43.70, 47.50 |
| Top floor edge; parapet [L] | 51.2; 51.68 |

## What makes the house

* **Tower**: eight floors of concrete that stand 1.35 m out over the walls. Their edge leans, has gone dark with the weather and lies between two light lips; the underside is salmon and falls to the wall. At every corner a notch 1.32 m wide with a glass corner in it.
* **Fins**: free posts of .48 m square before every line of the grid, parallel to the wall at head and foot and turned by a quarter of a circle between them; their arrises are straight, so they are slimmest half way up.
* **Between two fins**: panel of light concrete, a pair of blue-green panes at one side, a dark strip of glass above.
* **Podium**: walls of long stone panels in level stripes (light, grey, rough) with a tall glazed slot on every line of the grid, round black floodlights under the coping, creeper hanging over the south part.
* **Name**: "Grace Crum Rollins Building" in the granite course and "ROLLINS SCHOOL OF PUBLIC HEALTH" below it, on the end wall beside the front doors, with a big round lamp.
* **Cafe** at the west end: sheet metal, two tall windows, a window that stands out over the doors, a thin roof plate round the corner.
* **Street side**: one storey higher; a walk of concrete from the pavement (20.56) to a pair of doors (20.40) in a deep recess under a striped lintel, banks of soil on both sides of it, terraces with pairs of kerbs on the grid beyond them. On the left (south-east) of the walk a raised bed with a low wall of light precast concrete all round, .14 m over the soil (`rsph2/004`); a low kerb closes the gap between this wall and the end of the wall of split stone (the 2025 aerial shows light kerbs there), and the soil outside slopes down along that wall. The wall of split stone at the south end belongs to the north platform of R. Randall and stands in that script.
* **Roof** [lidar, 2025 aerial]: an oval screen of white ribs, .66 m apart, bent inwards at the head (51.2 to 56.3), open at the top. In it a machine house (roof 56.3, edge 56.8), a large unit turned by 35 degrees (top 54.2), three round tanks (52.4 to 53.0), ducts and smaller boxes along the machine house (53.2 to 54.8): heights from the lidar of 2018, outlines from the lidar and the aerial of 2025.

## Doors

| Door | Campus (x, y) | Level |
|---|---|---|
| Front doors, set back under the link | (62.89, 730.34) | 15.08 |
| Cafe, north-west corner | (49.43, 763.66) | 15.30 |
| Terrace door beside the cafe [I] | (48.21, 755.01) | 15.08 |
| Upper doors on the side of Clifton Road | (89.34, 745.44) | 20.40 |

Ground asked for: `.cache/work/centre/grace-rollins_terrain.json` (the small concrete plaza between the round lawn of the School of Nursing and the cafe, the floor south of the bridge, the bed with the yew hedge, the levels behind the doors).

**Soil and slab on the side of Clifton Road lie on the ground as it is drawn**, not on the measured one: the end of the walk runs out flush on the pavement at local y 50.6, the beds on both sides of it and the soil along the terrace wall come down to the lawn at their outer edge (`bank` in `_rsph_parts.py`). The ground module lets the ground down under the floors of a model and about a metre round them, and it ends round them with an upright face up to the floors of the *last* export (`tools/ground/bake.ts`, risers). So: publish the ground first, then export this script; and `cut_floors` keeps every new floor at least as high as the old one along those edges, else the faces stand out of it as dark strips. On the steep bank at the north end (88–92, 766–770) they stand above the floor that they were drawn for: there the soil reaches .6 m further out than that floor and comes down to the lawn over them. `tools/ground` run again on the new export must not let the lawn down a second time at (88, 768), (90.5, 766.4), (112.2, 756) and (110.3, 752.5).

## Fit

Against the lidar of 2018: roof .12 m (median), outline 1.41 m (median, 1.96 at worst; the lidar sees the edge of the floors, the outline of the map the walls).

## Not certain, not modelled

* Plan of the podium: from the ground-floor plan in the brief of the school, lidar and two solved photographs.
* Guessed: the terrace door beside the cafe, the rooms behind the slots, what the machines inside the roof screen are, the soil and the four bushes beside the walk to the upper doors, the east and north side of the raised bed there, the gravel terraces towards Clifton Road (known from the aerial only), the road side of the south podium.
* The sign wall with the names and the number 1518 stood in 2010 (`rsph2/004`) before the walk to the upper doors. The photograph of 2022 (`rsph/067`) shows the new wall of split stone and plants in its place: it is gone and not modelled.
* **Balustrades** at the mouth of the walk to the upper doors (`rsph2/004`, about 2010; `rsph/067`, 2022; one curve fitted to eleven brackets in the first and fourteen fins in the second, largest error 1.1 pixel, 2.4 at the last fin): fins of light precast concrete, one every .30 m, .135 m wide, .20 m deep, 1.1 m high with bevelled heads, the last five towards the house falling to .74 m; a closed panel between them .17 m lower; a steel rail at .86 m on the side of the walk on a bracket at every third fin, which ends at the road in an upright S, .87 m long, along the pavement. Each is about 10 m long: the east one from local (31.2, 40.75) to (31.7, 50.85), the west one from (28.15, 41.2) to (29.0, 50.3), both .3 m further west than measured, so that the east one stands on the edge of the paving. The walk is 2.6 to 3 m wide between them. The aerial of 2025 shows a second light strip west of the west one, which no photograph shows: the model paves it too.

## For the next export

* The slot beside the upper doors (local 32.9, 26.2) has no back between its foot (20.1) and its glass (21.3): one looks through the house there, but only from the bed right in front of it. In `striped`, let the dark panel behind the glass reach down to `Z[i]` when there is no sill, and .04 m further to both sides.
* At local (9.1, 35.0) a splinter of the drawn ground, 2 cm wide and 18 cm long, comes through the soil at the foot of the terrace wall: let the second bump in `base` rise .30 instead of .22, round (9.10, 35.05) with a radius of .8.

## Photographs

`.cache/ref/centre/rsph/` 001–010, 067, 082, 084; `.cache/ref/centre/rsph2/` 001–010 and others (Emory filming locations, Flickr; `sources.txt`); aerials of 2025. None of them is shipped.
