# Large generated buildings: roofs and rear sides

The big houses of the campus that `tools/buildings/generate.py` builds by rule from outline, lidar and tables, looked at again for the drone view (from 25 to 90 m above the ground). What a rule cannot know is in three places:

* `tools/buildings/ordinary/own.json`, `centre.json`, `quad.json`: colours of the walls, pieces of different height, parapets.
* `tools/buildings/gen/special.py`: one function per house that needs more (`SPECIAL`), and the parts they share: `lid` (flat roof whose parapets differ from side to side), `joints`, `slats` (louvres), `Band` (long band of windows), `rails`, `catwalk`, `ship_ladder`, `shutter` (roll-up door that nobody can use), `streaks` (dirty lines of the valleys of a roof, cut into it), `paved` (raised deck beside a house, with or without a pool).
* `tools/buildings/roofs/<slug>.json`: everything that stands on the roof, each thing with what it was seen on.

Marks: [M] measured in the laser survey of 2018 or in a solved photograph, [S] seen in an aerial photograph (USDA NAIP of 2019, 2021, 2023 and October 2025), [G] guess. Heights are game heights (NAVD88 minus 280 m). Local frames: x along the front, y into the house.

## O. Wayne Rollins Research Center (1510 Clifton Road)

Slug `g-o-wayne-rollins-research-center-42562695`, function `rollins()`. Frame: origin campus (129.09, 591.73), x along the front toward the lawn from the south-east end (0) to the north-west end (135.45), y toward the railway (34.84).

### Roof and rear sides

* **Roof** 37.2 of pale grey membrane whose sheets run along the house [M, S]; parapet 38.38 toward the lawn and round the south-east block, 37.95 toward the railway [M]. White covers over the joints of the house at x 48.3, 48.9, 71.5, a raised one at x 73.6 [M, S]; flat glass roof over the entrance, x 61.8 to 69.3 [M]. Terrace on the fifth storey, x 6.9 to 21.8, open to the sky, with louvres at its back [M, S].
* **Penthouses** x 41.5 to 96.6 and 108.4 to 135.45, y 6.25 to about 17, roof 41.15 [M]. Where they stand flush with the wing they are precast concrete with a field of brown louvres, elsewhere light metal siding [S].
* **Three exhaust towers** toward the railway, floors of their yards 42.2, screens 44.2 to 44.25, ten steel stacks up to 51.15 [M]: x 0.2 to 6.9 (south end), x 55.6 to 73.8 (two shafts with a gap 4.8 m wide between them), x 128.3 to 135.45 (north end). Platforms of grating at 42.7 round them [M]. Stair glass at the corner of the northern tower [M, S]; at the middle tower it is read from a bright strip in the aerial of 2025 [G].
* **Rear side**: galleries. Walls with bands of windows at y 27.75 and 33.8, before them beams of precast concrete 1.55 m high in the planes y 28.62 and 34.84 (tops 19.6, 23.9, 28.2, 32.5, 36.8), steel grating between [M]. Struts under the beams [S, their size G].
* **South-east end**: above the lowest storey (z 15.3) the walls stand 1.25 m, in the court 1.5 m farther out than the outline of the map [M]. The outline, the ground and the doors were left as they are.
* **Lowest storey toward the railway**: windows, two shutters and two fields of louvres are guesses [G]; its two doors are where they were.
* Front: the steps between the fields of glass were 0.65 m too low and are right now (photographs 004, 005, 006 with solved cameras, 1 to 11 pixels).

39,040 / 2,936 / 1,226 triangles before, 37,096 / 10,709 / 1,504 now. The seam to the Whitehead Building: its glass link is drawn by the other model.

## 1462 Clifton Road

Slug `g-1462-clifton-road-43318134`, function `clifton_1462()` (the terrace, stairs and brick lane before it: `terrace_1462()`, not touched here). Frame: origin campus (122.0, 649.29), x along the front to the south-east, y into the house.

### Roof and rear sides

* **Heights** [M]: main house roof 32.87, parapet 33.85 toward the front and 33.7 behind; mechanical hall on it, roof 37.0; wing roof 19.6, parapet 20.1; penthouse of the wing 22.25, parapet 22.75. The wing really covers x -0.55 to 42.35 and y -0.65 to 35.65; the strip x 41 to 43.3, y 34.3 to 43.4 of the outline is no building and is a flat pad now.
* **On the roofs**: 76 entries, every one with what it was seen on: air shafts sunk into the mechanical hall, the group of exhaust fans in its middle, intake hoods, units and ducts on the front strip, hatch, drains, stains [M for places and heights, S for what they are].
* **South end** (x 106 to 127): canopy 1.7 m deep over the whole end, loading yard with container, compactors and platform [M, S]. The two roll-up doors, the steel door and the louvres there are guesses [G]. The recorded docks at y 4.3 and 11.6 stand where the aerials show trees; they were left.
* **Rear and end walls** carry the panels of the front on [S in the slanting photograph of 2024 for the rear, G for the lowest storey].
* Known to be missing: the low wall with sloping glass before the last three bays of the plaza side (x 87 to 106); the door in the north wall of the wing with its small yard.

37,941 / 8,799 / 1,963 triangles before, 47,126 / 10,848 / 1,891 now.

## The Emory Clinic, 1525 Clifton Road

Slug `g-the-emory-clinic-1525-clifton-road-98280771`, function `clinic_1525()`. Frame: origin (114.43, 807.85), angle -45.62.

### Roof and rear sides

* **Roofs** [M]: one large hip of red clay tile, eaves 50.8, ridge 55.4, over the main house; lower hips over the wing with a flat yard of machines between them. The three false ridges and the row of boxes of the rule are gone. 26 entries on the roof [M, S].
* **Front** after a photograph (bands of windows between white concrete, tall red frame with an arch at its foot) [S]; ribbons of the sides and of the rear carry its rule on [G]; door on the roof and pipes [G].
* The outline is about 1.3 m too far east. The real main entrance is in the middle of the main front (campus about (141.0, 783.9), floor 27.4), with planted terraces before it that belong to the ground.

38,103 / 1,934 / 904 before, 27,304 / 3,979 / 703 now.

## 1547 Clifton Road

Slug `g-1547-clifton-road-98284098`, function `clifton_1547()`. Frame: origin (98.54, 833.68), angle -45.34.

### Roof and rear sides

* Two storeys of offices on a drawn-back lower storey [M]; the body stands 1.2 m farther west than the outline, the storey below stays on it. Flat roof with parapet, stair head, units, 13 entries [M, S].
* West side with its bands of windows from the slanting photograph [S]; east side, openings of the lower storey and the door of the stair head [G].

5,500 / 411 / 235 before, 8,531 / 3,660 / 499 now.

## Center for Rehabilitation Medicine

Slug `g-center-for-rehabilitation-medicine-51282222`, function `rehab_center()`. Frame: origin (330.53, 444.05), angle 0.31.

### Roof and rear sides

* **Roofs** [M]: dark old gravel, not white membrane [S]; main roof and tower at the west end 39.0, lower ones 34.4, round stair head at the east side, yard with a cooling tower behind a screen wall, four long flat skylights along the parapets, a terrace with eight round lights in the north. 31 entries.
* **Sides**: board-marked concrete with long ribbons of glass, porch at the north-west corner, loggias and drawn-back corner from the slanting photographs of 2024 [S]; west end from a small photograph [S]; south side in the same manner [G]; glass at the back of the porch, pipes, hatch [G].

20,833 / 1,664 / 690 before, 16,396 / 5,156 / 760 now.

## House number 10 of the institute (central plant)

Slug `g-51291639`, function `power_plant_10()`. Frame: origin (-111.27, 790.3), angle 163.22.

### Roof and rear sides

* **Cooling towers** in the middle [M]: one large with two fans, three single ones in a row, one with four and one with two fans of tan panels, one more beside it; pipes and steel between them [S]. Seven exhaust stacks with long roof slots along the south hall [M, S]. 50 entries, large.
* **Chimney** of brick, top 62.6, with a low white house and a porch at its foot, outside the footprint [M, S]. Vaulted sheet-metal canopies along the south side [M, S].
* South side after a photograph of 2006 [S]; louvres, shutters and piers of the other walls and the windows west of the chimney [G]. A steel stair tower of that photograph is gone in 2018 and is left out.

22,454 / 1,126 / 683 before, 21,446 / 5,345 / 1,246 now.

## Apartment house at the east edge

Slug `g-51311473`, function `mansard_house()`. Frame: origin (437.72, -208.41), angle 179.75.

### Roof and rear sides

* **Roof** [M]: slopes of grey shingles round a sunken flat roof of white membrane, lined with pale metal; dormer gables in front; lower wing with a flat white roof, a stepped edge and an aluminium coping. Rows of small condensers on sleepers, stair heads with wooden cladding, pipes. 23 entries; most rows are one entry with a repeat. A second pale strip in the west part of the photograph is a double image of the photograph: the laser has no roof there.
* **Balconies** and gables of the front from the slanting photographs [S]; the other sides in the same manner, storey heights below the top one, pipes [G].
* **Pool deck in the court** (`paved()`): height 5.40 with a spread of 4 cm, its edges and the outline of the water, which leaves a gap in the points of the lidar [M]; pale paving, parasol and turquoise water in the aerials of 2019, 2021, 2023 and 2025 [S]; the brick wall that holds it up, coping, railing and the depth of the basin [G]. The water is enamelled glass, because real water cannot stand in one model with windows. A smaller terrace before the front, x 21.7 to 30.1, y -3.3 to the wall, height 5.44 [M], its wall and railing [G].

54,843 / 3,306 / 1,625 before, 57,219 / 10,347 / 2,224 now.

## The high school

Slug `g-51290850`, function `high_school()`. Frame: origin (748.92, 263.21), angle -27.73.

### Roof and rear sides

* **Roof** [M, S]: steep slate roof with a cupola and two broad chimneys over the middle, slate gables across both pavilions, flat pale roofs with white parapet wall and two air handlers between them, four large skylights on the deep wing. 22 entries.
* **Front** after photographs (Wikimedia Commons, sources beside them) [S], rear walls after the slanting photographs of 2024 [S]; outer sides of the pavilions, sides of the deep wing, hatch, gas pipe, drains [G]. The end wall of the deep wing (y 42) is blank brick with a chimney breast in its middle [S]; below about 27 a hall with a red gabled roof stands before it in reality.
* The real entrance is up a double flight of about ten steps (floor about 23.1); the recorded door is at 21.03. Gymnasium and hall behind (y > 42) and the covered walk (y 29.3 to 33.7, top 21.5) are not modelled.

20,350 / 1,465 / 713 before, 37,428 / 5,480 / 1,126 now.

## House number 20 of the institute (fan-shaped offices)

Slug `g-236932644`, function `fan_house()`. Frame: origin (-102.17, 830.76), angle -26.85.

### Roof and rear sides

* **Plan and heights** [M]: a fan 25 to 38 m wide, roof 40.65 behind a broad pale coping 41.2; a blade wall through the whole house up to 46.87; behind it a small tower 45.2 whose white roof falls to the front.
* **Roof** of grey gravel with the dirty lines of its valleys, six crosses round the drains, the same in the aerials of 2019, 2021, 2023 and 2025 [S]; they are cut into the roof by `streaks()`. Three machines, fans, pipes [M, S]. 17 entries.
* **West side** with bands of green glass and sun blades, curved glass corner, blank pale front [S]; windows of the pale base, of the east side and the whole rear, side of the tower door [G].
* A raised curved foot bridge (deck 22.6 to 22.8, about 3 m wide, campus (-137.5, 916) - (-110.7, 913.5) - (-87.3, 904.5) - (-70.3, 893.6)) is not built.

29,936 / 1,957 / 773 before, 15,203 / 4,615 / 926 now.

## House number 34 of the institute (goods house)

Slug `g-236932648`, function `goods_house()`. Frame: origin (-179.56, 617.57), angle -8.57.

### Roof and rear sides

* A long body with a curved rear wall, two lower wings and two dock canopies [M]; pale walls [S]. The real front edges lie about 1 m farther forward than the outline; the main door moved with its wall. Roof: units, fans, darker fields of new roofing, 26 entries [M, S].
* Windows, joints, shutters, hatch, drains [G]; the shutters are where trucks stand in the photographs.

15,013 / 894 / 458 before, 11,597 / 3,118 / 767 now.

## 1554 North Decatur Road (drug store of the village)

Slug `g-1554-north-decatur-road-51303158`, function `drug_store()`. Frame: origin (-273.19, -314.94), angle 18.61.

### Roof and rear sides

* White flat roof -11.15 [M], tall front with a moulded cornice that returns 4 m along both sides, arcade with columns before it, after a photograph of the front [S, M for depths]; the sign is left out. Four units, condensers in pairs, vents, two stains at the right edge: 23 entries [M, S].
* Right side blank with three lamps (slanting photograph of 2024) [S]. Number of columns and shop windows, left side, rear wall, hatch, drains [G]. Two steel boxes stood in the lane behind in 2018 [M].

4,170 / 236 / 166 before, 7,501 / 1,898 / 374 now.

## House number 43 of the institute (by its form the emergency generator house)

Slug `g-334022744`, function `generator_house()`. Frame: origin (-88.12, 779.9), angle -121.55.

### Roof and rear sides

* One tall storey dug into the slope, four bays eight metres wide between pale piers, eight white hoods in a row on the roof, two over each bay; the roof falls to the rear behind walls of four heights (17.72, 17.84, 17.98, 15.9); L-shaped retaining wall of the yard [M, S]. 18 entries.
* What the house is for, the shutters, louvres, left front openings, rear louvres and scuppers [G].

10,145 / 510 before, 6,502 / 1,906 / 380 now.

## Row of white town houses

Slug `g-210683383`, function `town_row()`. Frame: origin (58.81, 890.47), angle 40.17.

### Roof and rear sides

* Thirteen houses 5.72 m wide, each 0.355 m higher than the one before, with a hipped roof of red tile, a terrace in front and a sunken well for the condenser behind [M, S]. The house was 6 to 10 m too low before. 20 entries.
* Storeys below the terraces, windows, doors, garage doors, depth of the balconies, vents and condensers in the wells [G].

13,042 / 1,030 / 350 before, 29,249 / 3,636 / 1,036 now.

## Steam plant

Slug `g-steam-plant-51283232`, function `steam_plant()`. Frame: origin (-47.64, 494.96), angle -15.61.

### Roof and rear sides

* Low gable of red metal 8.6 to 9.1, two stacks (radius 0.98, tops 21.4 and 21.1) with ring platforms at 16.65, a third thin stack to 19.3, four hooded ventilators, pipe rack, brown canopy, standing tank, covered pipe way, rear yard with its wall and machines [M, S]. Walls pale and blank after the slanting photograph of 2024, not red brick [S]. 20 entries.
* What the boxes are, thin pipes, louvres, the roll-up door in the east wall, doors at the platforms, heights of the white roof fans [G]. Points of the laser at x -5.9 to -3.5, z 12 to 19 are probably a plume of steam.

4,050 / 292 / 194 before, 10,757 / 3,372 / 636 now.

## Boiler house 9

Slug `g-boiler-9-51283241`, function `boiler_house()`. Frame: origin (-107.66, 527.52), angle -19.78.

### Roof and rear sides

* Red gable 8.2 to 8.76, stack (radius 0.68) to 24.7, tall white machine and a hood at the east wall [M, S]. What the machine is, louvres, side doors, pipes [G]. 3 entries.

3,682 / 198 / 148 before, 3,769 / 1,034 / 186 now.

## Yard of the campus services

Seven sheds between the railway and the services drive; frames in the table of the generator. Nobody can walk close to most of them, and every photograph has the yard in the shade.

### Roof and rear sides

* **EHSO warehouse** (`g-ehso-warehouse-51306550`, `safety_store()`): one plane of white membrane falling from -3.19 to -3.51, raised front edge [M]; five vents [S]; louvres, windows, side doors, rain pipes [G]. 2,728 / 124 / 90 before, 2,508 / 700 / 106 now.
* **Building A** (`-a-95475041`, `services_a()`): strip of red metal along the front, parapet, white roof with a large tan air handler, hatch [M, S]; windows, canopy, rear openings, drains, the dark line on the roof [G]. 6,382 / 424 / 288 before, 4,958 / 1,449 / 204 now.
* **Building B** (`-b-95475030`, `services_b()`): block with white membrane, tan lean-to, long monitor, low hall with gravel and units with stained surroundings [M, S]; everything on the front toward the yard, gas pipe, vents, drains [G]. The front moved 1.3 m forward to the measured wall. 7,162 / 428 / 282 before, 6,674 / 1,847 / 268 now.
* **Building C** (`-c-51278657`, `services_c()`): one plane of light red metal with a white flashing and one fan [M, S]; walls, docks, windows, louvres, rain pipes [G]. 5,800 / 396 / 212 before, 4,079 / 1,180 / 154 now.
* **Building D** (`-d-51315226`, `services_d()`): very low gable of light red metal, white rakes, four white ventilators, a pale plate beside the ridge, four west windows [M, S]; other windows, doors, rain pipes [G]. 3,647 / 216 / 138 before, 3,453 / 1,150 / 98 now.
* **Building E** (`-e-51307755`, `services_e()`): high tan gable, lean-to, white box, awning, openings of the west gable [M, S]; other openings, rain pipes, two vents [G]. 4,683 / 282 / 200 before, 3,853 / 1,156 / 162 now.
* **Building F, north shop** (`-f-north-shop-51288404`, `north_shop()`): flat hall, gabled hall with rose, white and brown roofing, shed, lean-to, thick jacketed pipe that leaves the house at the west end [M, S]; walls, doors, windows, posts of the pipe, vents, drains [G]. 7,479 / 350 / 257 before, 6,085 / 2,012 / 262 now.
