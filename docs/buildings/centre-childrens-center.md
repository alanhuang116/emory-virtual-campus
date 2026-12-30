# Emory Children's Center (2015 Uppergate Drive)

Slug `childrens-center`, script `tools/buildings/landmarks/centre_childrens_center.py`, OSM way/51313252, Emory building no. 2172. Architect The S/L/A/M Collaborative (Atlanta), builder Turner Construction; opened in September 2004, dedicated in December. Five storeys above ground and a basement, 140,000 to 153,000 square feet: a clinic of Emory and Children's Healthcare of Atlanta on the ground floor, offices and laboratories of the Department of Pediatrics above. The house stands unchanged on the orthophoto of October 2025.

State of 29 December 2026: modelled, roofs finished. Heights are game heights (NAVD88 minus 280). Frame S (south wing and the whole model): origin (540, 284.66), angle -36.4°, x runs along the street front to the south-east, y into the house, the ridge is y 0, `datum` 0; the street front looks to azimuth 216.4°. Frame N (north wing, same section): origin S(-37.305, 19.509), turned by -50.94°, x runs along its west front to the south. Marks: [M] measured, [I] inferred.

## What makes it this house

* **Two long wings under low red tiled roofs** that meet at the entrance in an angle of 129°. The eaves hang out two metres, on the slope away from the street the middle of each roof is raised a little, like a long dormer.
* The **entrance front**: a tall frame of buff stone with one window through three storeys, curtain walls beside it, over it a **loggia on paired round columns** under a thin flat roof that sails far out.
* The **canopy of glass on white steel** along the whole street front, folded in a shallow V, hung on slanting rods.
* Pale smooth render, divided by joints; **the ground floor in a darker tan, the top floor set back in a grey-brown coat** over a sill band; dark grey rain pipes, one between every two windows, that bend outwards to the eaves.
* The square block behind the north wing with a flat roof, the number **2015** and the **Brumley Bridge** to the Health Sciences Research Building (the bridge belongs to `centre_hsrb_1.py`).
* Silver exhaust stacks: three on the shaft at the south-east end, one on the north shaft, four in the yard of the plant between the roofs (the thickest of them, on the plant room, is younger than 2005).

## Measures

| | value | from |
|---|---|---|
| wings | street front y -11.42, back wall 11.1, eaves -13.47 and 12.92; gables x -12.36 and 19.0 (S), -14.4 and 17.15 (N) | lidar, less the 0.38 m by which its edges lie outside [M] |
| roofs | ridge 45.02, slope 1:2; raised part 1:3 for x -6.6 to 12.6 (S), -8.1 to 11.1 (N) | planes through the lidar, each within 0.12 m [M] |
| bays | 6.05 m; windows 2.86 x 2.04, sills 21.30, 25.63, 29.98; top floor 34.45 to 37.0, sill band 33.87 to 34.15 | photograph of about 2005, camera 0.6 px [M] |
| ground floor | windows 2.13 x 1.77 at 17.40, 0.5 deep, pale lintel to 19.50, a slit 1.94 m to either side; wall lamps at 19.8 | the same and the photograph of the door, 1.0 px [M] |
| stone front | x -27.0 to -15.68, y -9.6, top 34.87, middle 34.42; opening x -23.87 to -18.80 up to 32.26 | the same [M] |
| loggia | roof x -28.95 to -14.12, y -11.85 to -5.0, underside 37.41, edge 37.55; a rim 2.7 m wide in front and 2.1 m on the left rises inwards to 37.77 round a flat part at 37.63 | the same, lidar [M] |
| canopy | x -25.75 to 19.0, front edge y -15.75 and -16.7; 21.08 at the front, 20.70 in the valley, 21.25 at the wall | photograph, lidar [M] |
| south-east end | bay to x 20.86, shaft to 42.4, lower part with a glazed corner | aerial pictures of June 2024, lidar [M] |
| north end | bay to x -20.3 (N), shaft x -20.5, lower part x -16.4, dock with an open steel frame | the same [M]; doors of the dock [I] |
| block at the bridge | x -30.95 to -17.55, y 12.97 to 37.4, top 37.47; windows at y 21.95, 27.4, 32.85; dark shade 36.20 to 36.36 over the low windows of the top floor | aerial picture of 2013, 1.6 px, lidar [M] |
| stacks | S(20.08, -1.42 / 0.15 / 1.70) to 48.1, r 0.52; N(-17.45, -0.33) to 47.95, r 0.62; N(18.06, -0.9) r 0.42 and N(18.0, 0.3) r 0.34 to 47.9; S(-15.87, -1.3) to 46.15, r 0.72; S(-13.87, -1.7) to 46.85, r 0.48 | rings of laser points for the two thick ones; mouths and shadows in the orthophoto of October 2025 (sun azimuth 136°, 38° high) and the photograph of about 2005 for the others; the bright metal gives the laser hardly any return: do not take them out because the lidar is empty there [M], tops within 0.3 m |

`check.py`: roof median 0.05 m, outline median 0.25 m. The longer distances it lists are places where the laser hits the canopy or the ground under the wide eaves, the plant between the roofs, and the cornice slabs of the bays at the ends, which the lidar itself shows as drawn.

## Doors

| Door | local (x, y) | level | what leads to it |
|---|---|---|---|
| **Entrance**, sliding glass door between two fixed leaves, in the stone front [M] | (-21.36, -8.62) | 16.26 | concrete forecourt from the lay-by, round a granite planter |
| Door at the back of the link between the wings [I] | (-15.16, 12.11) | 16.25 | nothing: a way out to the wooded slope |

## Photographs

* `.cache/ref/centre/childrens-center/web/peds_hr_ecc.jpg` (480 x 325, about 2005): the entrance and both wings. The most important one, everything on the street side is measured on it.
* `web/choa_ecc_hero.jpg` (before October 2019): door, planter, name of the house. `web/peds_left_unmirrored.png`: entrance from the west; the department had printed it as a mirror image.
* `.cache/ref/centre/hsrb-1/en13.webp` and `bg6.jpg` (2013): the block at the bridge from the air and from the lawn.
* Solved cameras of all five: `tools/buildings/poses/childrens-center.json`. Addresses and dates: `sources.txt` in the folder. Many pictures on the net under the name of this house show the HSRB instead.

Colours, compared in overcast light with the photograph of 2005: walls, stone, the tan block and the grey-brown top floor within 5 to 10 % of the white wall beside them. The tiles are orange, not red: `roof_tile` with tint 255 comes nearest (`roof_tile_red` is far too dark and too red).

## Roofs

Machines, drains and stains: `tools/buildings/roofs/childrens-center.json`; tiles, metal edges, cooling tower, plant room, stacks and screens: the script. The orthophoto of October 2025 lies 0.35 m (x) and 0.7 m (y) off at this height, after every point is moved by 0.33 m for each metre of its height; the oblique photographs of June 2024 fit to a pixel (0.2 m, 14 corners).

* **Yard of the plant** (37.62) between the gables, behind screens of pale metal: cooling tower at S(-21.95, 2.35), parallel to the north wing, 6.2 x 4.4 m, deck 4.7 m over the yard, on a basin 1.75 m high [M]; two fans flush with the deck, five broad blades each (ten dark spots in the photograph) [M]; a grating along both long sides, level with the deck (the laser goes through it) [M]. Plant room x -19.9 to -15.5, y -3.05 to 1.05, roof 41.25; between it and the gable a rendered shaft up to 42.85 [M]. Its door, three thin pipes on the plant room and the drains are typical [I].
* **Loggia**: white all over in the photograph of 2025 (sRGB 243, 247, 246 on the rim, 237, 241, 241 on the flat part), half as bright again as the other roofs: `roof_tpo`; a dark line runs along the inner edge of the rim at x -27.3 [M]. The dark hollow that the oblique photographs seem to show there is the back of the screen of the yard, and the white band right of it the thick stack.
* **Tiles**: pale strips of sheet metal at the foot of the steps beside the raised parts and along the gables [M].
* **Flat roofs**: old membrane that has gone cream (sRGB 214, 205, 193 in the photograph of 2025); no roofing of the table has this colour, `cast_stone` with tint 215 has, clouds included. On the block at the bridge grey and dark patches of standing water round two drains, brightness measured metre by metre (61 to 97 % of the roof round them) [M]. No machine stands on it.
* **North end**: duct in the shape of a C on the bay, two round open vents on the dock [M places and height; I kind].

## Not known

* West front of the north wing: only its southernmost bay is on a photograph, the four others repeat it on the grid of the south wing.
* Back of the south wing: windows from two aerial pictures; its ground floor stands behind trees and is a guess.
* Left side of the curtain wall beside the entrance, wall behind the loggia right of its glass, ground floor of the block at the bridge.
* Doors and posts of the loading dock.
* The granite blocks at the lay-by: number and row from two photographs, places within a metre.
* The **white box beside the walk** behind the house, middle S(-7.9, 38.6), 2.75 x 5.4 m, parallel to the house: newer than the lidar of 2018, on the photographs of June 2024 and October 2025. Place and size are measured (0.2 m); its lid lies at 19.2, 2.3 m over the grass (0.2 m), from the parallax between the three photographs after they are tied together at the corner of the pavement S(-12.9, 43.8). Below the lid the pictures are dark, so louvres, the double door towards the drive and the small vent are a guess.

## Ground and planting

Wanted from the ground and the props: `.cache/ref/centre/childrens-center/terrain_wanted.json` and `props_wanted.json`. The most important: before the entrance the ground is drawn green and brown in patches; there is a light concrete forecourt there, red brick under the canopy and in the lay-by, a bed of bark with liriope to the west, two clipped hedges beside the door and a weeping maple in the planter.
