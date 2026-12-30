# Clifton Tower (1501 Clifton Road)

OSM way/42562735, slug `clifton-tower`. Script `tools/buildings/landmarks/centre_clifton_tower.py`, what stands on the roof in `tools/buildings/roofs/clifton-tower.json`.

A Howard Johnson hotel, bought by the university in 1979 for a residence hall, closed in 2014, renovated in 2019. Five storeys of brick painted white; four open galleries with black railings between two stair towers toward the road; a parking deck between house and road. Heights are game heights (NAVD88 minus 280). Marks: [M] measured in a photograph with a solved camera, [P] published floor plan, [L] lidar of 2018, [A] aerials of 2019, 2021, 2023 and 2025, [I] inferred.

## Frame

Origin (168.51, 777.44), turned by −45.79 degrees: x runs along the front to the right as one sees it from Clifton Road (south-east), y into the house.
`campus x = 168.51 + .6972 x + .7169 y`, `campus y = 777.44 − .7169 x + .6972 y`.

## Heights

| What | z |
|---|---|
| Floors [M, P] | 21.0, 23.80, 26.51, 29.22, 31.93 |
| Roof; its coping [L] | 34.72; 34.97 |
| Roof of the lift tower; its coping [L] | 36.12; 36.28 |
| Long canopy, balcony and its roof at the south-east end [L] | 24.08; 31.93, 34.66 |
| Parking deck, a plane through 3200 points [L, ±.03 m] | 21.115 − .0094 x + .0280 y |
| Cap of the walls round the deck [L] | 21.66, along the drive falling to 20.0 |

## Roof and rear sides

* **Roof** [A, L]: one sheet of white membrane (`roof_tpo`; it is there on all four aerials), 34.72, with a low parapet and a light metal coping on every side, also over the galleries. Next to nothing stands on it: a flue .48 m thick with a wider drum on top over the left tower [M], eight stacks 1.05 m high in one row at y 12.7 (their shadows are 1.1 m long in 2025; the bathrooms stand back to back below them in the plan), a few short pipes, two brown patches of leaves round drains, a flat white cover of 2.6 by 1.25 m behind the lift tower, a small round fan on the lift tower. Places to .3 m.
* **Back and north-west end** [P]: the four upper storeys of the back have eight windows each, the ends two, each window with the grille of an air conditioner under it, on both ends a narrow window for the stair. The edges of the floors show as smooth bands in the brick. In 2019 the bands were painted over with the brick.
* **Front**: white brick is all that the towers show; round vents and small hoods on the left one [M].
* **Parking deck** [L, A, M]: it used to be a front wall with nothing behind it. Now the deck itself is there, light concrete, level where the drawn ground falls away under it; inner faces and caps of its walls, the bend with the drive-in, the wall that falls with the drive along a curve, three lamps, fire connections. The painted bays follow the two rows of cars on all four aerials.
* **Guessed**: the first storey toward the deck (the head of one door is all that a photograph shows); no photograph shows the back or the north-west end, so gutters, meters and a back door there are not drawn; two of the four drains; what the cover behind the lift tower covers. Under the deck it is only dark.

## Ground asked for

The drawn ground sinks 1 to 2 m below the deck toward its walls and carries lawn, beds and asphalt there. The model covers it, but shrubs and trees that stand on it would grow through the concrete. The outline of the deck, campus metres: (153.5, 769.1), (184.3, 737.4), (190.3, 743.2), (198.4, 745.0), (195.9, 750.8), (194.6, 749.6), (172.8, 774.9), (171.4, 773.5), (167.1, 777.9), (164.9, 780.2). The drive goes on from there: (198.4, 745.0), (203.7, 746.3), (210.0, 747.5), (207.9, 748.8), (199.6, 747.4), (195.9, 750.8).

## Photographs

`.cache/ref/centre/clifton_tower/`: CliftonTower001 to 005, Clifton-Tower-2021-01 to 03, the floor plan of a typical storey; the solved camera of 001 is in `tools/buildings/poses/clifton-tower.json`. None of them is shipped.
