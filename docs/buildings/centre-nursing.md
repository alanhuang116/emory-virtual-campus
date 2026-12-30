# Nell Hodgson Woodruff School of Nursing (1515, street number 1520)

Two cream blocks under wide hipped roofs of clay tile, opened in January 2001: a tall one of five storeys between a round lawn and Clifton Road, which stands eight metres deep in the slope (from the road only three storeys show), and a low one of three storeys on University Road. A white glazed joint connects them. Trim of Rosa Borba marble. Model: `tools/buildings/landmarks/centre_nursing.py`, slug `nursing`, way 40860286. Triangles (LOD0 / 1 / 2): 40 216 / 8 544 / 774.

Marks: [M] measured (lidar of 2018; photographs 001, 005, 006 and 014 solved together with it, 0.8 to 1 px, see `tools/buildings/poses/nursing.json`), [S] seen, [G] guess (every guess is also a `b.note` in the script). Heights are game heights (NAVD88 minus 280 m).

## Frames

* **B** (whole building): origin campus (17.78, 818.52), x along the lawn front to the south-east, y toward Clifton Road. campus = (17.78 + 0.5361 x + 0.8441 y, 818.52 − 0.8441 x + 0.5361 y).
* **A** (low block, turned by 4.17°): B = (4.87 + 0.9974 x + 0.0727 y, −24.63 − 0.0727 x + 0.9974 y).

## Shape [M]

| | eave line | eave z | pitch | ridge z | walls |
|---|---|---|---|---|---|
| tall block (B) | x 0…60.0, y 0.45…31.65 | 36.49 | 14.5° | 40.53 | x 2.20…57.83, y 2.65…29.45 |
| low block (A) | x 0.15…27.21, y 0.37…; the north-east edge runs parallel to the tall block (yB −0.87) | 28.93 | 14.1° | 32.10 | x 1.95…25.42, y 2.03…, yB −2.46 |
| joint (B) | x 8.7…29.57 | flat, 28.55 | | | y −2.46…2.65 |

Floors 15.57, 19.9, 24.0, 28.3, 32.4. Check against the lidar: roof median 0.02 m, outline median 0.36 m. The "+17 m" findings of `check.py` are lidar points of the ground under the deep eaves.

## Roof and rear sides

* **Tiles** [M]: one clay tile on both blocks, as light in the aerial of 2025 as in the model; no dormers, no roof windows, no hatch (the laser shows bare tiles where the first model had one).
* **Machine well** in the ridge side of the tall roof [M]: x 22.55..26.65, y 12.05..14.0, floor 37.2, white rim 0.13 m wide: laser points 37.1..37.3 inside it, a white rectangle with deep shade in the aerial. Two exhaust fans in it stand for laser tops at 38.6..38.8 [G: kind and size]; they are drawn in the script, there is no roof file for this house.
* **North-east edge of the low roof** [M]: the covering is cut off along the tall block, and its edge climbs above the level gutter from 28.93 at x 33 to 29.46 at x 9; a brown board closes the gap.
* **Roof of the joint**: flat, in deep shade between the two eaves: grey membrane; a light line crosses it at x 11.3 in the aerial (a kerb in the model; the end wall may stand there instead of at x 8.7) [G].
* **Rear sides**: Clifton Road and the stairs are measured, see below. The north-west ends of both blocks are drawn with the window rows of the sides that are seen [G]; no photograph and no oblique aerial of 2024 shows them.

## Walls

* Smooth ivory stucco with fine dark joints: tall block at 24.17, 28.43, 32.50, low block at 24.17 and 19.90; a joint draws the outline of the panel (1.62 m wide) round the windows of the lower rows. Sills a shade browner than the wall.
* Windows of two lights with a cross bar 0.63 m under the head, 1.18 m wide, glass 0.32 m deep. Rows (top of the sill, height): 16.35/2.21, 20.62/2.23, 24.81/2.33, 29.07/2.18, 33.16/2.18. Axes on the lawn front (xB): 34.60, 37.97, 41.33, 44.75, 49.80, 52.44, 55.09, above the low roof also 4.94, 7.58, 10.22, 15.50, 18.14, 24.15, 26.76, 29.44; one more at 39.66 in the top row. Low block: seven columns every 2.641 m from yA 5.10.
* Ground storey of the tall block: cast stone with open level joints 7.5 cm high at 15.86, 16.62, 17.98, 19.35 (flat above, sloped below), marble belt at 19.91. The low block has a base to 17.82 with joints at 15.89, 16.18, 16.65.
* Marble moulding under the eaves 35.47 and 27.82. Soffit of pale boards that rises toward the wall, rafters every 1.2085 m (long sides of the tall block), 1.255 m (its ends) and 1.2755 m (low block), each on a short leg; dark louvres beside the wall in every third bay. Brown gutter, copper heads, copper down pipes on their way to green, 14 cm thick.

## Entrances

| Door | Campus | Level | Details |
|---|---|---|---|
| Lawn [M] | (42.5, 787.3) | 15.57 | marble arch 7.5 m high with a half-round window, three upright ones below it, segment-arched porch 4.6 m wide and 1.5 m deep, veined slabs on its cheeks, name on the lintel, two lanterns |
| Clifton Road [M] | (58.1, 806.9) | 24.00 | round arch 4.75 m wide and 11 m high, glass 1.63 m behind the wall, name on a white band, "1520" in white on the glass, two lanterns, plate of the fire main |
| Two arched doors of the low block [M] | (16.1, 781.2), (30.1, 788.7) | 15.57 | marble ring, fan light |

They face 237.6 degrees (lawn), 57.6 degrees (Clifton Road) and 151.8 degrees (low block).

## Outside, drawn by the model

* **Stairs** between the lawn (15.62) and Clifton Road along the south-east end [M, photograph 006 and lidar]: four flights of nine risers (first risers yB 4.03, 8.60, 13.45, 20.40), a fifth one of ten (31.6), two single steps (35.5 and 37.3) up to 22.82, width 2.2 m (xB 59.80…62.00), concrete cheeks, one iron rail on each side, beds of pine bark whose surface to walk on is the drawn slope; then a walk that turns north-west and meets the pavement at 22.95. The sign of the school stands in the first bed on the left.
* **Shaft** before the basement on Clifton Road under a steel grating at 23.38 (xB 45.4…57.6, yB 29.45…36), which turns the corner and ends beside the stairs as a cream plenum with a louvre [height and outline M, bars G].
* **Brick aprons** before the lawn doors and the concrete walk (1.85 m) round the lawn. The lawn is a circle of radius 8.05 m round campus (31.80, 770.32) [M]; the walk from there to the foot of the stairs is a guess.

## The ground

Done with `.cache/shots/nursing/nursing_terrain.json` (true points of the lidar): the ground meets all four thresholds within 0.01 m and 0.05 m on Clifton Road, and no window is covered. `b.pit` lowers it before the lawn front, where the lidar has no ground returns under the trees.

## Not known

* In no photograph: the north-west side of the low block and the north-west end of the glazed joint. They go on with the rows of the sides that are seen.
* The ground windows at the south-east half of the lawn front, hidden by trees: they repeat those beside the door.
* The front on Clifton Road is photographed only round its entrance; the rows beyond continue the measured grid of both corners.
* The bars of the grating over the shaft beside the stairs, and the walk from the round lawn to the foot of the stairs.

## Plants and furniture

`.cache/ref/centre/nursing/props_wanted.json`: seven low dish lights (no such kind yet), two globe lamps, three teak benches, two bins beside the lawn door, a litter bin on Clifton Road, a big bowl for plants, beds and trees, each with the photograph that shows it and its accuracy. Three trees 39 m high that are drawn beside the Claudia Nance Rollins Building do not exist: their laser points are its wall and the edge of its roof.

## Notes

* Photographs: `.cache/ref/centre/nursing/` (list in `sources.txt`). 006 and 014 are squeezed vertically.
* The building is not covered by the calibrated aerials of 2024; the vertical photograph of 2025 confirms the outline and the round lawn.
