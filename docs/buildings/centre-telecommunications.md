# Telecommunications Building

Low service building behind Cox Hall, on the lane beside the west wing of the hospital. Script `tools/buildings/landmarks/centre_telecommunications.py`, OSM way 112912641 (the map shows only the old house, not the row of blocks in front of it).

Marks: **[S]** seen, **[M]** measured (lidar 2018, 5 to 10 cm), **[G]** guess.

**Sources:** the lidar; the aerial photograph of October 2025 (the dark red metal roof, the pale flat strip); one picture of 140 by 105 pixels on the campus map (`.cache/ref/centre/emap/1800.jpg`), taken in the lane from the south-west corner. Its camera was worked out from ten points of the model: campus (137.7, 165.2), 1.8 m above the lane, looking 40° east of north, 38° from top to bottom; the points come back within 1.2 pixels.

## Frame
Origin campus (144.65, 186.08), x along the lane to the north-east (28.5° from east), y into the building, z = elevation minus 280 m. The old house stands turned by another 6.9° (`m2f` in the script).

| Part | plan | roof / parapet | |
|---|---|---|---|
| White block | x -6.25..2.3, y -10.85..-1.3 | 5.2 / 6.0 | [M] sizes, [S] stucco, two maroon bands, window of small panes round the corner over stepped sills, brick that climbs up below it on the lane side |
| Brick block | x 2.3..15.1, y -11.1..-1.3 | 6.2 / 7.05, pointed gable on the front wall 8.8 at x 8.9 | [M]; [S] brick, maroon band and lintels, narrow tall windows |
| Last block | x 15.1..22.25, y -10.95..-1.3 | 5.2 / 6.0, raised piece 6.4 | [M]; walls, window and service door [G] |
| Old house | behind them, 27 by 6 to 10 m | one slope from 4.3 in the front down to 2.6 at the back | [M]; dark red metal [S] from the air; walls, door and windows [G] |
| Flat roof over the passage to the hospital | x 22..31.4, y -2.9..0.3 | 4.05 to 4.3 | [M]; open below it, the ground of the lower yard was seen from both sides [M] |
| Stair down to the yard behind | x 23.5..28.5, y -4.3..-2.2 | from 1.93 to -0.72, landing at 0.5 from x 25.5 to 26.75 | [M] from 40 last returns; material [G] |
| Wall between the two yards | along y -4.36 from x 23.5 to 31.4 | top 2.0 to 2.3, foot -0.72 | [M]; the railing on it 1.1 m high [M]; its end at the hospital [G] |
| Store one floor down | 17 by 9 m behind the old house | flat, -0.1 to 0.3 | [M]; doors and grilles [G] |

**Ground:** the lane lies at 1.4 in the west and 2.0 at the end, the yard before the stair at 2.0 to 2.3, the yard behind at -0.7 to -1.1, the lane behind Cox Hall at -5.0, the alley between the wings of the hospital at 2.3 to 3.0 [M]: all from last returns that the survey left unclassified, because no point there carries the class "ground". What the yards and the alley are paved with is a guess.

## Roof and rear sides
Work of December 2026: `centre_telecommunications.py` and `tools/buildings/roofs/telecommunications.json`. Front, steps and ground floor are unchanged.

**Sources.** Drone photograph `studentcenter/138.jpg` (about 2016), which looks over Cox Hall onto the three blocks (camera in `centre-cox-hall.md`); aerial photograph of October 2025 for the low roofs behind, all in the shade of the hospital; one of the three oblique views of June 2024 (`a_53816769879`; a wing of the hospital hides the rest of the house) for the colour of the roofs; lidar 2018 for heights.

- **Three blocks** [M]. Long parapets 0.5 m thick with tops of weathered grey concrete, short ones under maroon metal, no parapet where a block stands against a higher neighbour. Red ladder from the white block up to the brick block. White block: two condensing units and a smaller one, a small dish. Brick block: two large units (1.5 m high), a grey dish on a leaning post, pipe and cable. Last block: unit 3.6 x 1.8 x 1.15 m and a duct 0.8 m high that bends aside and meets the parapet behind (lidar), small blocks along the east parapet (138).
- **Colour of the flat roofs** [M]. The three blocks are not white: 138 shows them grey brown and dirty, 2024 gives (171, 154, 148) for the white block and (156, 139, 135) for the brick block beside (235, 217, 205) for the white deck of Cox Hall, and in the shade of 2025 they are as dark as the asphalt of the lane, a third of the white roof of the store. So `roof_gravel` at its darkest and `roof_gravel_dark`; that it is gravel is read off the speckled look in 138 [I]. The strip above the front and the store are white (`roof_membrane`).
- **Old house** [M]. One slope of crimson metal with standing seams, from 4.14 under the kerb of the flat strip to 2.57 at the back wall. The colour is the mean of `brick_oxblood` at its lightest tint, drawn with very dense coordinates so that no brick is left (`even()` in the script): it comes closest to the even crimson of 138, does not gloss white in the sun as `paint_brickred` does, and `roof_metal_red` is brown. A crimson `roof_metal_*` in the table of materials would be cleaner.
- **Store one floor down** [M]. Low metal edge of 0.1 m, no parapet. Four round fans in a row, a white box and a white strip along the wall came after 2018 (2025); their kinds are a guess.
- **Guessed.** All walls, windows, doors, grilles and rain pipes at the back; drains.
- **Seen, but not built.** In 138 the west wall of the white block looks like dark brown brick below the maroon band, here it is white stucco. In the lidar the parapets behind the blocks stand 0.3 to 0.4 m nearer to the lane and the eastern ones 0.3 m farther east.
