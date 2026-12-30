# Whitehead Biomedical Research Building (1941)

Long, bent laboratory block (HOK, 2001, eight storeys, way 43318133) between the ravine and the brick passage to 1462 Clifton Road. One knows it by four things: the **two-storey arcade** across the east end, the **huge eave**, black underneath, on an arc with a slope of mixed red tiles above it, the **ring of large windows** under the eave, and pale smooth walls with an even grid of tall windows.

Model: `tools/buildings/landmarks/centre_whitehead.py` with `_whitehead_parts.py` (slug `whitehead`), things on the roof `tools/buildings/roofs/whitehead.json`, poses `tools/buildings/poses/whitehead.json`. Triangles LOD0/1/2 70 046 / 12 936 / 2 148 (before the work on the roof 59 988 / 12 346 / 1 645), shadow proxy 376, collision 904. Roof against the lidar 0.04 m, outline 0.38 m (medians, `check.py`; the outline counts the gutter of the great eave, whose edge the laser met only in places).

Marks: [M] measured, [S] seen, [G] guess. Heights are game heights (NAVD88 minus 280 m).

## Frame

Origin campus (94.500, 545.648) = middle of the south front, x along it to the east, y into the house, turned −2.2274°. campus = (94.5 + 0.99924 x + 0.03887 y, 545.648 − 0.03887 x + 0.99924 y).
The house is a middle part (|x| < 15.86) and two wings bent back by 14°; p runs along a wing from the middle of the house, q into it: x = ±(0.9703 p − 0.2419 q), y = 0.2419 p + 0.9703 q. The two halves mirror each other, only the south corner differs (p 50.79 in the east, 50.63 in the west).
Photographs 001, 002, 003, 004, 007, 008 and 1462clifton/006, 007, 010 solved together with the plans of the architects and tied to the lidar of 2018; edges lie on the pictures within 1 to 4 pixels. The outline of OpenStreetMap is 0.8 m too far north.

## Upper storeys

* **Grid** [M]: axes 10 feet (3.048 m), storeys 14 feet (4.267 m). Windows 1.372 m wide, two panes by four; sill/head from below 12.27/14.30, 15.88/18.60, 20.15/22.92, 24.42/27.19, 28.69/31.46, 32.95/35.73. Middle part: ten axes, x = ±1.52 + 3.05 k; wings: eight at p = 21.13 + 3.05 k, then a closer pair (45.90 and 48.18; west 45.70 and 47.97) with rose-grey panels between its storeys. No other window has such panels.
* **Bays at the bends** [M]: x 15.86 to 19.64, 0.17 m out, two and three lights wide, rose-grey between the storeys.
* **Corner bays** [M 002, 007]: square, glazed on both sides; south side three lights, post, two lights; end side two lights, post, three lights. Roof 40.68, edge 40.80, lower than the eave.
* **Belts** [M]: 15.41 to 15.68 and 19.25 to 20.04; ledge 36.78 to 37.90 in two courses with a groove. Joints at every floor (23.59, 27.85, 32.09) and in pairs every 6.10 m.
* **Top storey** [M]: windows 2.2 m wide, 38.00 to 40.17, ten in each part, slim piers between them; heads 40.80, a frieze of blocks 0.76 m long, on it a thin slab, underside 41.36, edge up to 41.53, 0.20 m out [rectified pieces of 004 and 007]. What stands on the slab: see below.
* **East and west end** [M east, S west]: four piers from p 55 to 56.53 (q 2.55 to 22.38), three bays of windows 4.5 m wide between them, over them a small roof of pale rose metal on brackets (42.40 to 42.98; its arms run back over the gable walls to p 50.4). The aerial of 2025 shows the west end from the side: the same piers and bays. The old remark "windowless stair block" was wrong.
* **North side** [M plan and lidar]: no photograph. Flat wall, slab and parapet as in the south. The laser hit the sills of nearly every window: places as on the plan of a typical floor, heights as in the south from 20.15 up, but the lowest row has its sills at 16.6 (17.2 over the goods lifts). Closed below. Panes and colours as in the south [G].

## Roof and rear sides

Work of December 2026. Laser of 2018, aerial of October 2025, obliques of June 2024, photographs 004, 007, 008 and 138 (from the SSW, 2019 or later) with solved cameras. d is the distance inward from the circle of the front (middle x 0.22, y 139.19).

* **Slope of tiles** [M, 0.047 m rms on 2 000 points]: part of a flat cone, height 44.117 + 0.5439 d (28.5 degrees), from d -2.75 to a rounded ridge at 48.70. Below it 1.7 m of standing seams from 42.45 down to 41.88, a gutter 0.3 m wide, rim 42.0, 4.5 m before the wall. The tiles are a mixture (`roof_tile_blend`), the metal is a pale rose (`roof_metal_rose`), lighter than the tiles in every picture; "red metal" in older notes was wrong.
* **Raking ends** [M lidar 0.15 m, S 004, 007, June 2024]: the edge runs from (55.2, 6.5) back to (42.4, 14.6), at 45 degrees to the wing, and stands free over the low roof. South of the wall line it has a closed side and a board 0.55 m wide below; behind that line only a board 0.34 m deep under the tiles. Below it 004 shows the sky (p 45.4 to 50.3, 42.32 to 42.72), as far as a pier on the corner of the wall, black from below, light from the other sides.
* **Under the eave** [S 004, 007]: 0.55 m dark behind the gutter, a dull rose board 1 m wide (rising from 41.55 at the gutter to 41.77), then the black space under the tiles. Brackets of two ribs at every second column (x 3.05, 9.14, 15.24 and mirrored, p 19.61 + 6.096 k), underside 42.07, short ones under them at 41.84, a pair askew at each corner; golden brown, a third as bright as the board.
* **Parapet** [M lidar 42.06 to 42.18, S 007]: 0.12 m behind the wall, round the ends and the north; under the raking ends dark, 42.32. In the photographs slab and parapet seem 0.2 m higher than in the laser (slab 41.31 there); which is right stays open.
* **Storey of the machines** [M lidar; S 008, June 2024]: white membrane falling 2 cm a metre to the north from 48.58; kerb 0.55 m wide, 48.9 along ends and wings, 48.4 in the middle; end walls square to the wings, light up to two grooves at 45.3, grey panels 1.55 m wide above; two wide intakes in the north wall (x -9.1 and 9.5) where the laser went in up to 0.6 m.
* **Eight stacks**, the mark of this roof [M lidar 0.05 m; 008 and 138 agree within 0.2 m]: (-20.53, 15.98), (-18.39, 15.41), (18.33, 15.45), (20.64, 15.96) painted cream, top 51.90, on square kerbs, with a dark slot and a motor in the south; (-10.14, 13.98), (10.00, 14.06), 52.25, and (-10.20, 18.65), (10.31, 18.40), 52.10, bare steel on a foot that turns from square to round. All are laboratory fans with a wind band 1 m high and up to 1.7 m wide round the mouth.
* **Row of three fans** [M lidar; S 138 and three dark mouths in the aerial; not yet there in 008]: air box x -0.08 to 1.58, y 13.75 to 19.25, top 50.4, wind bands 2 m wide up to 53.42, weather hoods at both ends. The highest thing on the house.
* **Raised part in the west** [M]: p 31.35 to 40.95, q 9.5 to 16.05, top 49.47, under the same membrane; on it two round openings, a hatch with a yellow rail [138] and one wide fan.
* **41 more things** in `tools/buildings/roofs/whitehead.json`, each with what shows it: four fans, a relief vent, two goose-necks at (-24.65, 26.2 and 28.2), thin pipes, conduits, the trace of a machine that is gone, dirt; on the low roof in the west an air handler and a chiller side by side (p 44.8 to 48.0, q 9 to 13.4, tops 44.4). No walkway pads: the aerial, with the white roof stretched in every band, shows no strips (0.3 m to a pixel; pads as white as the roof would not show).
* **Low roofs**: grey, half as light as the big one (aerial with its shadows opened: albedo 0.28).
* **Toward the yard in the north** (ground there 9.8 to 10.3) no photograph exists. [Plan]: lorries back up to a platform on the level of the ground floor at p 44.5 to 50.4 (the laser found one roof over it and the block beside it, p 32 to 50.9), a second platform with a lift stands in the strip at x -6.8 to -2.0, a path ends at the wall of the block at p 38; on the aerial five vehicles stand before these walls. [G]: steel shutters in both places, two steel doors, louvres, lamps, the concrete foot.
* **Guessed besides**: colours of the north side; panes there; two doors of the machine storey; all drains; the open side of the rail round the hatch; how far one thin pipe stands behind the ridge.
* **Left out**: something at (-22.3, 23.9) with its top at 51.8, only in the laser of 2018; a low white thing at x -21.9 to -19.5 in 138; two cylinders about 1.1 m wide that 008 shows just over the ridge at its right end (pixels 830, 277 and 842, 279): on the stair tower of the O. Wayne Rollins Research Center, or gone before 2018.
* **Seen from the air** all three levels are closed (`above.py` and a finer count with rays): what is still marked are edges seen edge-on, a few centimetres wide, and sides that the ground or the neighbour covers. At the far level a dark face stands under the raking ends, where near by one sees brackets, pier and sky, and one flat ceiling (18.2) lies over the whole arcade.
* **Seen from the ground** (`peep.py` from all its 381 places, also without the marks of the backs): closed on 30 December 2026 are the gap between the glass wall and the vaults of the arcade, the underside and the beam ends beside its two corner columns (they stand 0.03 and 0.04 m behind the wall above), the corner above the southern inner pier, the wall under the footbridge at the corner of the house, the coping at the head of the stairs. Left in the strict list of that night: a slit of 2.6 cm behind the top blade of a louvre toward the yard, joints of 1.5 cm at most, corners of 5 by 4 cm at four windows (heights 23.0 to 24.1). Not the house but the ground: at (26.4, 0.2, 9.45) its step ends 0.07 m before the end wall of the gallery.

## Arcade

* Floor 11.20, red brick right up to the glass, flush grey stone round the piers. Front of the piers p 56.53, glass p 51.30, clear walk 3.35 m [M 003, plan].
* **Piers** 1.54 m wide (q 2.55, 8.65, 14.74, 20.84 and on), slightly battered, on grey granite 1.5 m high; courses of 0.72 m. Three wide bays with flat **segment vaults** (crown 18.44 outside, 18.88 inside) and a narrow open slot with a straight lintel at both corners.
* Cylinder lamps of cream glass on four cables, one in each bay, 15.5 to 17.4.
* **Glass wall** in dark bronze, 6.6 m high; the **main entrance** is a double door in the middle bay, name in small capitals on the band above it [S 001].

## Walk, gallery and footbridge in the south and west

* **Walk** [M]: pale pavers, level 11.30 from the plaza to x = −41, then rising to 12.18 at the west end. Its wall stands on an arc of 165.3 m radius through (0, −3.72), top 12.44, from the head of the stairs on 13.42. Lamps on the wall about every 12 to 15 m, globes at 17.0 [M 008; two in the west from the plan].
* **It is no retaining wall** [M]: from x = −38.9 to 26.4 only a band of 2.1 m is there (lower edge 10.35, photograph 004), below it one looks into a dark gallery. The laser hit the ground up to two metres behind the line of the wall.
* **Loading dock** [M, S 008]: the gallery from x = −38.9 to −15.4, floor at 5.0 to 5.3, lit after dusk; a drive comes in from the street (plan). Platform in its east part read off photograph 008. Piers at the marks of the plan (−27.1, −15.4, 0, 15), doors and rear wall are guesses.
* **Footbridge** to the Michael Street deck [M lidar]: from (−54.0, 11.0) to (−64.2, 15.8), floor 12.2 to 12.9, 3.0 m wide outside, solid walls 1.2 m high; crosses Rollins Way. OpenStreetMap does not have it. Underside G.
* **Stairs** at the west end [plan, lidar]: three flights of thirteen steps, 2.4 m wide, from (−39.0, 0.3) to (−55.4, 5.9), 11.30 to 5.0.
* East of x = 26.4 the wall is solid; before it three stepped planters of rough stone with small trees (soil 9.65, 10.6, 11.4), the last runs on along the plaza.
* **Round bed** before the south-east corner [M 005]: centre campus (155.24, 554.0), granite kerb of radius 2.70, flush ring to 3.25. The plaza rises there 1.8 % to the east and 1.5 % to the south.

## Toward the O. Wayne Rollins Research Center in the north

No photograph shows this corner; everything is from the lidar of 2018, the two plans and the aerial of 2025. Frame of that house: u to the east along its south sides, v away from this house, local x = 0.8572 u − 0.5150 v, y = 0.5150 u + 0.8572 v (31°).

* **Glazed link** [M]: u 44.65 to 48.60 from the wall of the east wing (p 37.8 to 42.0) to that house, campus (125.6, 581.8), (129.6, 582.6), (125.6, 590.0), (122.2, 588.1); roof 37.1, floors 19.85, 24.1, 28.35, 32.6 (the laser went through the glass and hit their edges). Division of the glass and colours G: it has the glass and the rooms of the other windows of this house. Not the use `gallery`, which brings the teal coat of the bridge over Clifton Road with it.
* **Lobby** under it [plan]: wall of glass to the plaza in the same plane, floor 11.3; flat canopy at 15.3, 1.35 m deep and 4.3 m long [M; it let part of the laser through, so probably glass]. The plan shows no door in it, none is drawn.
* **Low roofs** [M]: 15.35 over the laboratories in the court between the houses. Service strip 15.5 between the west block and that house, with the box of two goods lifts at 16.9 (x −12.3 to −6.45, y to 36.6). West block behind the west wing p 32 to 50.9, roof 15.5.
* **Stair and lift tower** of that house: drawn by its own model (`g-o-wayne-rollins-research-center-42562695`) since 30 December 2026.
* For that house: its west side has shelves 1.2 m deep at every floor (15.5, 19.9, 24.2, 28.4, 32.6, 36.9), and the real south wall of its eastern part stands 1.25 m nearer to this house (v 22.5) than in OpenStreetMap [M lidar].
* What rises to 17 to 24 m in the court beside it are trees (2018), most of them gone in 2025.

## Doors

| Door | Campus | Looks to | Level | From |
|---|---|---|---|---|
| **Main entrance** in the arcade | (142.18, 568.32) | 78° | 11.20 | brick passage, flush |
| Loading dock below the walk, open front | (55.7, 548.1) to (79.0, 543.2) | south | 5.0 | street |

Closed shutters and steel doors toward the yard in the north are parts of the wall, not doors of the game. Way 775044182 is another bridge 25 m farther north (Biochemistry Connector, part of the south walk), not the link above.

## Colours

Measured in sunlit photographs: smooth wall 226 214 196, panels of the bays 168 154 146, granite cool grey, tiles 176 110 92 as a mixture of about (200 160 130), (176 110 92) and (140 105 100) from tile to tile. Materials: `stucco_ivory` (smooth walls), `cast_stone`, `cast_stone_rose`, `step_granite`, `paint_cream` (window frames), `paint_umber` (glass wall of the arcade, black under the eave); roof: `roof_tile_blend`, `roof_metal_rose` (tint 255, still 7 % darker than in the aerial), `roof_tpo`, `roof_membrane_grey`; `concrete_mauve` (board under the eave), `wood_door` (brackets), `copper_dark`; machine storey `metal_pewter`; stacks `paint_cream` and `galvanized`.

## Known gaps

1. Slab and parapet of the top floor: 0.2 m between the laser and the photographs.
2. Guesses: colours and glass of the link in the north, rear wall, doors and piers inside the gallery, underside of the footbridge, everything toward the yard but the places of its openings.
3. The hanging lamps look white by day, in the photographs they are cream.
4. The deck of Michael Street has a closed parapet where the footbridge arrives (campus (30.6, 562.7) to (31.3, 565.1), its floor there 13.0).

Orders for ground and things: `.cache/ref/centre/whitehead/terrain_wanted.json`, `props_wanted.json` (written by `work/orders.py` there).
Sources: whitehead/001 to 008 (`sources.txt`), 1462clifton/006, 007, 010, photograph 138 of the Student Center, obliques of June 2024, ground plan and typical floor by HOK, lidar 2018, aerial October 2025.
