# Sunken walk, lawn wall and pergolas at 1599 Clifton Road

The corner of Clifton Road in front of 1599 Clifton Road, across from the Rollins School of Public Health. A lawn lies level at 17.6 behind a curved retaining wall; along its south-east edge a walk runs in from the crossing at the height of the pavement, below the lawn, and climbs to it at its far end in one straight flight. Two pergolas of the same kind stand on the lawn, one beside the walk, one along its north-west edge.

* `tools/buildings/landmarks/centre_clifton_road_walk.py` (slug `clifton-road-walk`, no OSM outline): floor of the walk, stair with hand rails, parapet, wall of the lawn, both pergolas. 4,325 / 2,390 / 492 triangles.
* `.cache/work/centre/clifton-road-walk_terrain.json`: the ground around it. The model opens the ground under the walk and the stair itself (`b.pit(..., open=True)`), so the file has no `lower`.

Before that the ground tool had taken the edges of the pergola and of the walk in the laser survey for four retaining walls that crossed the walk, and had laid a slope between them.

Marks: [M] measured, [S] seen, [G] guess. Heights are game heights (NAVD88 minus 280 m).

## Frame and sources

Origin campus (−43.31, 792.68), the south corner of the southern pergola; x along the walk to the north-east (58.23° counter-clockwise from east), y to the north-west over the lawn.
campus = (−43.31 + 0.5265 x − 0.8501 y, 792.68 + 0.8501 x + 0.5265 y).

* **Raw lidar of 2018**, every return with its strength and its number. The slats let most of the light through, so the floor, the flight and the piers below them are seen as well. A strong single return is a solid top; the weak ones beside it, hit by half a beam, give the edge to about ±10 cm.
* **Aerial of October 2025** (NAIP, 0.3 m): the piers and arms by their shadows on the lawn and by their pale tops. It has no detail of anything thinner than half a metre, and leans: at the height of the slats 2.5 m to the east.

No photograph from the ground was found that shows the place. No street view was used.

Fit of the finished model to the returns (nearest height within 0.25 m in plan): floor 0.00 m in the middle, nine in ten within 0.05; parapet 0.00, 0.04; tops of the piers +0.01, 0.09; slats −0.01, 0.04; flight −0.03, 0.09; lawn wall −0.05, 0.07.

## Walk and walls

| Part | Plan (x, y) | Heights |
|---|---|---|
| Floor, 2.2 m clear | x −1.75…17.0, y −0.72…1.50 | 14.15 at the mouth, 14.11, 14.20 at the stair [M] |
| Flight, 1.4 m clear | first riser x 17.00, last 22.04, y 0.12…1.50 | 14.20 to 17.58 [M]; 19 risers of 0.178 and treads of 0.28 m, which is 7 and 11 inches [G: the slope is measured, not the single step] |
| Parapet along the walk, 0.8 m thick | y −1.52…−0.72, x −1.75…17.5 | top level at 15.05 to x 2.2, rising to 16.46 at x 7.4, level to x 10.4, rising to 17.72 at x 15.2 [M] |
| Parapet along the stair, 0.9 m thick, one thickness further in | y −0.78…0.12, x 16.95…26.6 | top 17.72; beyond the stair it is the edge of the lawn. Its end lies under trees [G] |
| Wall of the lawn, 0.4 m thick | outer face: along the walk y 1.50 to the corner (−2.2, 1.5), a curve over (−4.0, 3.2), (−6.0, 5.4), (−6.9, 9.5), (−5.5, 14.9), (−1.6, 17.9), then y 18.4 under the second pergola to x 18, where the ground reaches the lawn | top 17.80, falling to 17.66 on the north-west side [M]; thickness ±10 cm |

The walk is narrower than it looks from above (3 m from edge to edge of what shows between the walls), and the flight is narrower than the walk, because the parapet steps inwards by its own thickness.

## Pergolas

Both are built the same way: a row of broad piers along the middle line, arms lying across their tops, and a flat roof of slats that is open over every pier.

| Part | Southern | North-western |
|---|---|---|
| Middle line | y 2.46 | y 17.50 |
| Slats | x 0…22.53, 3.4 m wide, top 21.87 [M] | x 2.25…20.05, 3.4 m wide, top 21.87 [M] |
| Piers, 1.9 m deep, top 21.10 [M] | x 1.05–2.97, 8.32–9.20, 13.60–14.50, 19.72–21.68 | x 3.30–4.05, 9.70–12.85, 18.45–19.22 |
| Arms, 4.9 m long, top 21.48 [M] | x 1.40, 2.70, 8.76, 14.05, 20.10, 21.35 | x 3.68, 9.95, 12.55, 18.84 |

* That the piers are solid down to the ground is measured at four of them (returns from their north-east faces at 19.1 to 19.8) and seen at three others (shadows on the lawn).
* The south-east faces of the southern piers lie over the wall of the walk; nothing stands in the walk.
* The two pale stripes beside the second pergola in the aerial are no roofs: the laser hits the ground there (17.2 to 18.0) and the pale stripe is a paved path along the drive.

## Guesses

* Materials and colours: smooth concrete for the walls, cast stone for the piers (their tops send back about a third less light than those of the walls, so they are not of the same material), dark metal for the arms, silvery wood for the slats.
* Section of the arms (tapering, 0.16 m broad), the four long beams, the slats (0.09 m square every 0.30 m, across the roof). Measured is only that a third of the light is stopped.
* Pipe rails on both sides of the stair.
* There is no guard rail on the wall over the walk, although it is 3.7 m high: the laser shows nothing above it. A thin dark rail would not show.
* No joints, lamps, benches or plants: nothing shows them.

## Not modelled

A low rail or wall runs between the slope and the pavement of Clifton Road, its top about 0.95 m over the ground: campus (−40.5, 785.1), (−34.3, 796.5), (−27.0, 809.1) and on to the north-east. The laser follows it over 40 m, nothing says what it is.
