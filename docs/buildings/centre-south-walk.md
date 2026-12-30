# South walk of the Rollins School, terrace of 1462 Clifton Road and the brick passage

The way everybody takes to the Rollins School of Public Health from the south: a paved walk between two low walls of washed concrete, with skylights in the lawn beside it; at its south end the terrace before the door of 1462 Clifton Road (School of Dentistry), framed by low walls of speckled dusky red granite; from the terrace a wide flight of steps between granite walls down to a passage of red brick between 1462 and the Whitehead Building, which climbs at its far end to the Bio Bridge.

Two models and one order for the ground:

* `tools/buildings/landmarks/centre_south_walk.py` (slug `south-walk`): seat walls, skylights, lamp poles, the low wall at the north foot of 1462, the walls round the maple beside the stairs, kerbs of the tree pits, trench drain, kerbs and railings at the head of the bridge. It has no doors and no floor: the ground draws all paving. 8,854 / 2,278 / 492 triangles.
* `terrace_1462()` in `tools/buildings/gen/special.py`, called by `clifton_1462()` (way 43318134, slug `g-1462-clifton-road-43318134`): terrace, ramp of slabs, granite walls, stairs, planter, lower glass door. The house itself was not touched. 37,941 / 8,799 / 1,963 triangles with the house.
* `.cache/work/centre/south-walk_terrain.json`: paving, beds, heights. Things and plants that belong to the game: `.cache/ref/centre/south-walk/props_wanted.json`. Both are written by scripts, `sw_ground.py` and `sw_props.py` in `.cache/ref/centre/south-walk/scripts/`: change the numbers there, not in the files.

Marks: [M] measured, [S] seen, [G] guess. Heights are game heights (NAVD88 minus 280 m).

## Frame and sources

One frame for both models, that of 1462: origin campus (122.0, 649.29), x along the west front of the house to the south-south-east (compass 151.2°), y into the house (61.2°).
campus = (122 + 0.4818 x + 0.8763 y, 649.29 − 0.8763 x + 0.4818 y).

* **Raw lidar of 2018** (single returns, `kit/survey.py`): every line and top of a wall, the floors, the flights, lamps of the terrace. Lines ±5 to 10 cm, floors ±2 cm.
* **Photographs** with solved cameras, `tools/buildings/poses/south-walk.json`: 1462clifton/001, 006, 007, 008, 009, 010 (the university's page for film crews, 2018 to 2019) and rsph/047 (2022). They fit to 1 to 7 pixels of 1200. rsph/084 and rsph2/008, 009 only looked at.
* **Aerials**: USDA NAIP of September 2019, November 2021, October 2023 and October 2025. Roofs lean over the walk in all of them; things one metre high stand about one metre too far east in the one of 2025.

What is modelled is the state of today where the aerial of 2025 shows it, otherwise that of the photographs.

## The walk

| Part | Plan (x, y) | Heights |
|---|---|---|
| Walk, 4.4 m clear between the noses of the walls | x −8.6…31.9 | 15.20 to 15.33, 5 to 8 cm lower on the side of the lawn [M] |
| East seat wall | nose from (−9.01, −9.88) to (31.70, −5.59), return to (−8.76, −3.91) | top 15.78 [M] |
| West seat wall | nose from (−8.90, −14.07) to (30.10, −10.23), returns to y −19.42 at both ends | top 15.90, foot course to 15.46 [M] |
| Wall south of the way to the O. Wayne Rollins Research Center | x 31.21…31.99, y −12.1…−19.42 | top 15.80 [M] |
| Corner north of the gap at the bicycles | (−17.65, −15.0) to (−22.42, −15.4) | top 15.93 [M] |
| Plain walls behind the beds | y −19.72 | 16.10 and 16.15 [M] |
| Skylights | high edge at (−5.45, −5.72), (6.90, −5.97), (18.90, −5.77) | 16.38, 16.42, 16.47 [M] |
| Low wall at the north foot of 1462 | x −0.69…−0.45, y 0…28 | 16.03, then 16.16 [M]; slabs behind it 15.70 [G, level from 36 returns between 15.67 and 15.85] |

* **Seat walls** [M rsph/047, 009, lidar]: 0.78 m wide, a rounded cap of pale washed concrete 0.28 m high over a browner base set back by 0.12 m. Joints of the cap every 1.83 m in the east, every 3.01 m in the west, there with a small louvred box low on the base beside each.
* The brief gave 5.1 m between the walls and pavers of 0.30 m. Measured: 4.4 m, and **pavers of 8 inches (0.203 m)** in straight rows [M rsph/047, 008].
* **Skylights** [M rsph/047 and 084]: a body of blue-grey stone with leaning sides, on it an upright rim with one pane; highest toward the walk (compass 240°), falling by 15°, about 2.7 m long.
* **Lamp poles** [M, crossed lines of 008 and 009]: six grey poles in a row 13.4 m apart behind the west wall, a clear ribbed cylinder under a flat lid at 19.9; the fourth had lost its lamp. Whether they still stand after 2019 is not known [G].

## The terrace

| Part | Plan (x, y) | Heights |
|---|---|---|
| Pavers, 12 inches, half bond, 5.8° off the front of the house | x 31.9…47.6, from the curved wall to y −5.55 | 15.29 [M] |
| Slabs along the house: a ramp from the walk to the door | x 32.1…47.45, y −5.2…−0.72 | 0.0304 x + 0.0237 y + 14.452, at most 15.75 [M] |
| Granite slope between the two, one in three, wider at every lamp | y −5.55 to −5.23, −4.91, −4.58, −4.27 | [M] |
| Three cage lamps on granite blocks | x 34.9, 39.15, 43.4, y −5.43 | block 15.76, lamp 16.4 [M] |
| North wall with its return along the house | x 31.9; y −0.53 to x 37.3 | 16.40 [M] |
| Ledge along the house, slabs behind it | x 32.1…43.3, y −0.72 | 15.83, 15.81 [M] |
| Curved west wall, 0.42 m thick | (31.5, −10.15), (38, −10.95), (49.9, −8.66) | 16.40 to 16.30 [M] |
| Sloping glass behind it, white bars 1.2 m apart | 1.3 to 1.7 m wide | 16.24 to 15.85 |
| Parapet over the lower door | x 47.61 | 16.30 [M] |
| Entrance floor and doors | doors at y 2.0, x 44.82, 45.82, 47.27, 48.27 | 15.75 [M] |

* **Granite**: material `granite_pink`; its colour is that of the walls in the shade of 006 (red to green 1.7, red to blue 2.0). The material draws a joint every 0.9 × 0.6 m by itself; `granite()` builds the near stage of pieces that stay inside one field of that pattern, so that only the real joints show.
* **Pavers**: every stone is a face of its own over a dark bed, so the joints are real. Colour `limestone_buff`: today the pavers are pale beige, a third lighter than those of the walk [M aerial of October 2025]. In the aerial of September 2019 both have one colour, in photograph 009 they are browner.
* **The row of pale blocks** in the aerial of 2025 (128, 615.5) to (137.5, 603.5) is no row of benches. It was there in 2019 already; in 2021 and 2023, when the whole terrace lies in the shade, it alone shines blue: glass that mirrors the sky. The lidar has it as a slope from 16.24 down to 15.85 behind the wall. Position and slope [M], bars and edge [G]: no photograph shows it.
* Hoop rail at x 43.2, telephone of the campus police on the pier at x 43.4, sixteen ribbed lamps low on the walls and beside the stairs [M 006, 009, ±0.1 m where measured].

## Stairs and passage

* **Stairs** [M]: 9 risers of 0.158 m from x 47.6, a landing at 13.87 (x 50.5…52.6), 16 risers of 0.16 m to 11.31 at x 59.0; washed concrete with tan pebbles. The two walls are not parallel: the east one runs on y −5.43 and falls from 16.30 to 12.42, the west one steps down in six blocks (15.50, 14.88, 14.25, 13.65, 13.08, 12.52) from y −8.5 to −11.7. Railings 0.87 m over the nosings.
* **Under the terrace** [M 010, emap/102]: glass front at x 47.70 with a double door on 11.35, over it a granite planter with grasses, top 15.45. What lies behind the glass [G].
* **Passage** [M]: red brick in herringbone, 11.17 to 11.35, a shallow valley in the middle. Two tree pits with kerbs of blue-grey granite, x 73.08…79.67 and 81.68…88.27, y −4.97…−2.88, kerb 11.46. A trench drain from (93.30, −12.75) to (93.62, −5.45), then the ramp to the bridge, 11.32 to 12.28, between granite kerbs with black railings 0.70 m high; the passage goes on level below them on both sides.
* **Bed of the maple** beside the stairs: soil 13.45 falling to 11.7 [M]; wall toward the upper bed 15.62 [M]. Low wall in front of the maple and the steel door under the upper bed at (51.36, −16.95), where the lower path ends [G].
* **Bed of the tall tree** at the head of the bridge: kerb 11.47, low wall behind it 11.92 [M, height of the kerb G].

## Doors

Campus coordinates; the bearing is the one looked to when coming out.

| Door | Campus | Looks to | Level |
|---|---|---|---|
| Entrance of 1462 on the terrace, four leaves | (145.3, 611.0), (145.8, 610.1), (146.5, 608.8), (147.0, 608.0) | 241° | 15.75 |
| Glass front under the terrace, two leaves | (142.2, 606.0), (143.0, 606.4) | 151° | 11.35 |
| Woodruff Health Sciences Center Library | (153.8, 590.6) to (155.5, 587.6) | 241° | 11.37 |

## Ground

23 surfaces, 20 sets of heights, 3 soils, 11 walls; the walls of the order are the lines where the ground jumps, with the heights of the ground on both sides, not the tops of the masonry.

* Surfaces [S photographs, aerial of 2025; edges ±0.3 m, along walls ±0.1 m]: walk `squares`; plaza, curved path and way to the O. Wayne Rollins Research Center `concrete`; passage `brickHerr`; lawn between walk and house; beds `bed` and `bark`. Kinds of mulch and the planting of the banks [G].
* Along the north foot of the house (campus (135, 655), 94 m², 68 m² of it outside the outline of the house): the strip behind the low wall. The wall is in rsph/047 and in the lidar, the level behind it is measured, **the slabs are a guess**: no photograph looks over the wall. The model draws them at 15.70; the ground lies at 15.60 under them.
* Path between plaza and 1462: level with the plaza, 15.45 to 15.65 [M rsph/047], up to 0.4 m higher than in the lidar of 2018, which is older than the plaza.
* The polygons reach 0.30 m into the houses; the pipeline cuts the houses out.

## Things and plants

`props_wanted.json`: 74 things go (tables, chairs, umbrellas, cups, pots, news box: no photograph shows any), 40 come (three posts with glass acorns, six banners on the grey poles, five teak benches, six bins, seven iron lids, bicycles and racks), each with its photograph and accuracy. Trees are those of October 2025: `make` changes kind and size of six trees of the survey, `move` then shifts the same six to where the photographs have them; six are added, three entries of `edits.json` are replaced. The conifers and evergreens of 2018 behind the west wall are gone in 2025 and stand in `trees_2018`, not for use.

Stand-ins: willow oak for the light-green tree over the stairs (looks like a lacebark elm), red maple for the bronze Japanese maple and for the four columnar hornbeams in the pits.

## What a change has to keep in mind

* `osm=["way/775044182", "lidar/5453"]` in the walk's model must stay: way 775044182 is the hall below the walk. Both are in `UNDERGROUND` of `tools/ground/edits.py`; without them the ground takes the seat walls round the bed for a house.
* The floors of the wing of 1462 and the feet of its walls follow the ground of the game. After every new ground export the house once more, then run `peep.py` for it again: its list belongs to that one export.
* Terrace, stairs and entrance are one surface to walk on. Tested with a body of 0.32 m, steps of 0.45 m: from the walk through the gap (31.9, −7.5) over the terrace to all doors, down the stairs, through the passage and up to the bridge.

## Known differences

* Curved wall of the terrace: joints every 1.9 m in the model; photograph 009 shows two of them 2.9 m apart, at x 35.0 and 37.9 (3.55 and 6.47 m from the north end). One step light is missing, on the same wall at x 32.3, height 15.52.
* The granite looks a little darker in the sun than in 009. The kit has no material between `granite_pink` and `cast_stone_rose`.
* 1462 itself (not part of this work): the wing has seven bays of 6.04 m, the model six; its soffit is at 18.51 and its fascia at 19.99, in the model 18.35 and 19.6; the panels between the slots are tan aggregate, in the model bare concrete; the low wall with sloping glass before the last three bays (x 87…106) is missing; the north wall stands 1.3 m too far south and has no door, although a forecourt (y 28.3…33.4) leads to one.
