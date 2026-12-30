# North Decatur Building (1784 North Decatur Road)

Slug `north-decatur`, script `tools/buildings/landmarks/centre_north_decatur.py`, OSM way/41169865, Emory building no. 1784. Six storeys of offices and class rooms, about 126,000 square feet, opened about 1997 (year not confirmed, architect not found). The Emory Police Department has its door on the west side (Suite G01 in the university's own contact pages; `docs/SOURCES.md` says it moved to 1547 Clifton Road: check before a sign or a text names it).

State of 29 December 2026: modelled, roofs finished. Heights are game heights (NAVD88 minus 280). Local frame: origin (594.62, -58.45), angle 92.39°, x runs north along the curved front, y goes west into the house, `datum` 0. Marks: [M] measured, [I] inferred.

## What makes it this house

* The **curved front to the car park** (east): bands of teal windows between pale enamelled glass and rows of enamel with fine level lines that look like louvres, thin white bars, white light shelves on the southern half, a white parapet 2.4 m high in front of the terrace of the sixth floor, and over that terrace a **free-standing white ring beam** on round columns, tied back to the house by square beams.
* The **notch with the entrance** between the southern half and the main front, 1.9 m deep, three storeys high above a flat canopy.
* The **straight white side to Lowergate Drive** (west): 28 square windows at the south end, two fields of glass, long ribbons at the north end; it hangs out 1.1 m over a glazed ground floor with round white columns, one every 9.144 m (30 ft).
* The **stair tower at the street corner**: a nose of glass between two white walls, 41.7 high.
* The high roof with its deep eaves over the sixth floor and the plant yard under it at the north end, solar panels in two fields.
* The footbridge to the Lowergate South deck is a model of its own (`centre_decatur_footbridge.py`). It ends in a recess in the west wall, x 30.68 to 33.78, 20.47 to 24.3, 0.30 deep, which this model leaves open for it.

## Measures

| | value | from |
|---|---|---|
| floors | 12.00, 16.48, 20.594, 24.708, 28.822, 32.936 (storeys of 4.114 m) | lattice of the west wall in the orthophoto of October 2025 (5 ft modules) and photographs 002, 005; the transoms of the stair tower in 375733294 lie at the same heights (2 cm) [M] |
| rows of glass above a floor | enamel -0.16 to 0.71, window to 2.21, lined enamel to 3.64, white band 0.31 | photographs 001, 002 [M] |
| curve | centre (42.5, 42.0), glass R 41.0 (main), 40.4 (south part), 39.1 (notch); uprights every 2.186°, a pair on every column line | photograph 001, camera tied to the 30 ft grid, 0.7 px [M] |
| parapet of the terrace | R 41.3, 30.95 to 33.30 | lidar, 001 [M] |
| ring beam | R 40.75 to 41.2, 36.42 to 37.42 | lidar centre R 41.15, photograph 001 0.4 m nearer to the house: the mean is drawn, 0.2 m from either [M] |
| roofs | main 37.42, high 41.48 (underside 40.55), terrace 33.2, stair towers 41.7 and 41.6 | lidar [M] |
| south stair tower | x 1.0 to 7.1, y 30.3 to 34.2; the nose x -0.32 to 1.0, y 30.84 to 33.74 | lidar (the roof is half a metre narrower on both sides south of x 1), 375733292 and 375733294 [M] |
| solar panels | rows every 1.533 m across the house, tilted ten degrees to the south; 18 rows on the main roof (high edges at x 9.3 + 1.533 k, west end y 33.4), 14 on the high roof (x 40.3 + 1.533 k, y 24.0), 237 panels of 1.0 x 2.03 m | counted and measured in the pictures of June 2024 and October 2025, laid flat on the two roofs [M]; tilt [I] |

`check.py`: roof median 0.06 m, outline median 0.22 m. The longer distances it lists are the edges of the plant yard, the cooling tower and the terrace under the ring beam, where the laser hits several levels.

## Doors

| Door | local (x, y) | level | what leads to it |
|---|---|---|---|
| **Entrance**, glass double door in the notch [M 001] | (31.18, 4.57) | 16.42 | landing at 16.40, concrete walk from the south-east, black railing with level bars on its north side |
| **Police**, glass double door between the fourth and the fifth upright [M 002] | (32.05, 33.86) | 11.92 | concrete yard behind a black picket fence, under the footbridge |
| Single glass door at the south end of the west side [M 005] | (8.38, 33.86) | 11.92 | concrete at the street corner |
| White flush door in the stair tower [M 005] | (4.75, 34.2) | 11.94 | the same concrete, two bins and a lamp in front of it |

## Photographs

* `.cache/ref/centre/northdecatur/` 001, 002, 005, 006 and `.cache/ref/centre/north-decatur/` (lobby, hall, auditorium): the university's film office, 17 June 2019. The camera of 001 is kept under `.cache/ref/bridges/ndb/mc_ndb_exterior_01.jpg`.
* `.cache/ref/centre/north-decatur/karta/`: from a car on North Decatur Road, 27 March 2019 (KartaView, CC BY-SA). The only pictures of the stair tower.
* Solved cameras of all five: `tools/buildings/poses/north-decatur.json`. Photograph 002 was straightened and cropped by the photographer, so the flat wall alone leaves the place of its camera open along a line; the vanishing point of the footbridge fixes it, three metres behind the edge of the parking deck. Addresses and dates: `sources.txt` in the folder.

Colours: the film office's pictures are graded towards teal. Glass is `glass_petrol`; the pale enamel is `spandrel_mint` lightened (tint 176), in the picture it is a shade bluer (sRGB about 157, 186, 198 beside a white wall of 169, 178, 189).

## Roofs

Machines: `tools/buildings/roofs/north-decatur.json`; roofing, metal edges, the raised joint, the slanting low wall and the solar panels: the script. Places and heights from the lidar of 2018, kinds from the oblique photographs of June 2024 and the orthophoto of October 2025 (it lies 0.7 m too far south at this height).

* **Plant yard** at the north end (37.42): cooling tower with two fans side by side at (66.35, 11.3), top 4.8 m over its well, two thick white pipes behind it [M]; chiller with two rows of six fans at (67.8, 20.65), 7.0 x 2.6 x 2.9 m [M]; four pipes on a low rack before it, a small upright tank, three small condensers (one is younger than 2018) [M places; I kinds].
* **High roof** (41.48): head of a stair or lift at (36.75, 23.5), 5.0 x 4.45 x 2.25 m [M], a white square vent of 2.55 m and a long one beside it [M; I kind], two large round fans at (36.1, 20.2) and (57.0, 19.95), three small ones [M].
* **Pale spots between the rows** of panels at every joint are drawn as ballast blocks [I].
* Typical, not seen: roof doors of the two stair towers, drains, vent pipes, the way of the pipes under the plate round the well, the steel stand of the tower.

## Not known

* North side: windows and enamel are read from two oblique aerial pictures; its ground floor is a guess.
* East side of the north part below the second floor (hidden by the parked cars and the slope) and the northern half of the glazed ground floor behind the footbridge repeat their neighbours.
* South part of the curve below the second floor: a plain white base as far as the trees let it be seen.

## Ground and planting

Wanted from the ground and the props: `.cache/ref/centre/north-decatur/terrain_wanted.json` and `props_wanted.json`. The most important: the drawn ground stands up to 0.75 m too high along the west side between x 9 and 34 (local), half a metre up the glass; the lidar has 11.93 to 11.98 there. On the other side the granite retaining wall of the ground ends 2.2 m before the curved front, at (584.0, -43.6); it should run on to the house.
