# The Ridge (graduate and professional student housing, phase 1)

Two residential blocks on the corner of North Decatur Road and Haygood Drive, opened in July 2024: cream and grey stucco, five storeys, low red shingle roofs behind white eaves, grey granite on the public ground floors, and one square tower on each block. Architect Ayers Saint Gross, developer and operator American Campus Communities, contractor Juneau Construction, interiors Moody Nolan; about 283 000 sq ft, 535 beds, ground broken in September 2022, ribbon cut on 13 August 2024, LEED Gold 2025. Address 1945 Ridgewood Drive NE; leasing office and community centre 1649 North Decatur Road.

**What the OSM outlines are.** Both ways are finished buildings of phase 1, none is a car park or a building site:

| OSM way | what | model |
|---|---|---|
| `way/1268449468` | **west block**, H-shaped, towards Haygood Drive and the parking deck | `tools/buildings/landmarks/centre_the_ridge.py`, slug `the-ridge` |
| `way/1268449467` | **east block**, Z-shaped, on the corner North Decatur Road/Haygood Drive, with community centre and leasing office | `centre_the_ridge_east.py`, slug `the-ridge-east` |
| `way/1268449469` | parking deck of the same project, campus (599, 211), about 33 m high in campus heights, white stair towers | not modelled here |

**Phase 2** (383 beds, L-shaped, round the north side of the deck, about campus x 600..700, y 160..270; opening planned for summer 2027): under construction. The aerial of 2025 shows the excavation and a yellow crane near (655, 215); Emory News of 14 October 2025 shows renderings; the operator's page in July 2026 says "Phase 2 coming soon". No picture of the state at the end of 2026 was found, so nothing of it is modelled.

Marks: **[M]** measured on eleven pictures solved together (`tools/buildings/poses/the-ridge.json`, `the-ridge-east.json`: 1.1 to 3.4 px; plan +-0.10 to 0.15 m, heights +-0.05 m); **[N]** measured on the aerial of 2025 only, which shows the north-west and south-west fronts at a flat angle (+-0.4 m); **[S]** seen; **[I]** inferred from the opposite or the neighbouring front. Heights z = NAVD88 - 280. The lidar of 2018 is older than the building.

## Frames
- **W** (west block): origin campus (742.10, 167.38), x at 142.455 degrees = along the north-east side to the north-west, y into the building = to the south-west.
- **B** (east block): origin campus (772.60, 99.28), x at 27.621 degrees = along North Decatur Road to the north-east, y to the north-west.
- **A** (second wing of the east block): origin campus (718.19, 112.05), 52.455 degrees. A to B: x_B = -42.293 + .9075 x - .4200 y, y_B = 36.535 + .4200 x + .9075 y.

The OSM outlines are the **eaves**; the walls stand about 1.45 m inside.

## Levels [M] (the same in both blocks)
| what | z |
|---|---|
| white belt over the ground floor | 23.19..23.35 |
| thin joints in the stucco at the floors | 26.70, 30.05; just above the window heads 25.9, 29.2, 32.55, 35.93 |
| lower white belt | 33.22..33.40 |
| white sill band of the fifth floor | 34.08..34.21 |
| window sills | 20.47, 24.26, 27.58, 30.92, 34.28; windows 1.55 to 1.57 high |
| gutter | west 37.05..37.35, east 36.7..37.0; soffit at the wall 37.26 and 36.97 |
| red roof | 6 : 12, 2.45 m wide, top about 1.25 m over the gutter, a white cap, behind it a white membrane deck at about 37.6 |
| towers | west top 40.2..40.5, east 40.95 |
| ground floor of stucco | white sill belt 20.29..20.45, granite below to the ground (about 19.45), cream stucco above |
| ground floor of granite (community centre) | granite to 22.8, cream stone belt 22.8..23.2 with joints, cap 23.2..23.35 |
| ground | terraces and courts 19.0..19.5; main entrance 19.28; Decatur Road front 18.9 (north) to 19.3; north tip 18.1 |

## Parts that repeat
- **W1** 1.68 m wide: two lights with a mullion of 9 cm, each with one undivided pane above (transom a quarter from the top) and the lower part halved by one thin bar. **W2** 0.84 wide: one such light. Cream-white frames, white sill 10 cm high and 7 cm out, 10 cm longer on both sides (none on the fifth floor, which sits on the band, none on the ground floor).
- **W3** 2.05 wide: a wide pane and a narrow side light (0.42) with a thick mullion (12 to 17 cm); the narrow light is on the side of the outer corner. On floors 3 and 4 it is tall (z 26.75..29.15, 30.1..32.5, with a low bar 0.75 above its foot), elsewhere 1.55 high.
- **Corner zone**: 3.3 to 4 m of grey stucco at every outer corner with one W3 per floor, white sill bands at the floor joints (26.65..26.75, 30.0..30.1), closed by an upright channel 0.3 m wide between thin white trims. Over granite the grey begins at z 25.95 (floor 2 cream, short W3), over stucco at 23.35 (tall W3 on floor 2 as well).
- **Bay**: 3.5 m wide, 0.3 m proud, grey, z 26.1..33.4 with a white cap at the lower belt; tall W3 with own sill on floors 3 and 4, W1 above and below in the plane of the wall.
- **Colour**: floors 2 to 4 cream, fifth floor all grey, corner zones, bays and recesses grey, everything white in between (belts, trims, gutter, pipes).
- White rectangular downpipes 14 x 10 cm: sloping elbow from the gutter to a small box under the soffit (z 36.6..37), second box 35.85..36.15, a kick-out over the granite base. Round white vent caps in groups of one to three at z 36.75, 33.0, 29.65, 26.3, 23.0.
- Ends of the residential wings: a dark recessed slot 1.2 m wide in the middle with the corridor windows, ground to eaves.
- No balconies anywhere. Roofs: rows of condensers 0.8 m square every 0.95 m on the white deck.

## West block (frame W)
**Wall line** [M, far sides N]: (1.20, 1.11) (8.67, 1.11) (8.67, 2.28) (11.2, 2.28) (11.2, 1.43) (15.14, 1.43) (15.14, 11.3) (37.95, 11.3) (37.95, 13.5) (41.34, 13.5) (41.34, -11.6) (58.46, -11.6) (58.46, 46.8) (57.4, 46.8) (57.4, 50.3) (60.45, 50.3) (60.45, 62.85) (50.6, 62.85) (50.6, 59.55) (33.05, 59.55) (33.05, 45.05) (37.45, 45.05) (37.45, 46.6) (41.1, 46.6) (41.1, 26.8) (38.5, 26.8) (38.5, 29.6) (17.7, 29.6) (17.7, 46.6) (21.1, 46.6) (21.1, 45.05) (26.05, 45.05) (26.05, 59.65) (8.0, 59.65) (8.0, 61.35) (-1.05, 61.35) (-1.05, 50.3) (2.3, 50.3) (2.3, 46.8) (1.2, 46.8).

**Eaves**: 1.35 to 1.5 m outside. No red band, but a white parapet, on the three inner sides of the south-west court (x 41.1, y 26.8/29.6, x 17.7 up to y 43.6), in the recess beside the tower and in the inner corner at (39.9, 13.5); a gap in the band at the notches y 46.8..48.9 of both long sides. **Tower** x 11.2..15.14, y 1.43..14.97, flat, 40.5.

Windows, given as the coordinate along the wall (W1, W2 centre or edges, W3 edges; n = side of the narrow light):
- **North-east end** (y 1.11): W3 1.62..3.65 (n left), channel 4.42..4.72, blank cream wall to 8.6. **Recess** (y 2.28): slot windows 9.55..10.35 through the belts, z 23.45..25.83, 26.77..29.16, 30.07..32.46, 33.42..35.83. **Tower** front 13.1..14.5 (narrow light 0.28 left), z 22.0..24.2, 25.25..27.4, 28.55..30.7, 31.85..34.0, 35.1..37.28, grey above 34.17; its north-west side W2 at y 7.05..7.75 on every floor.
- **Porch** under this end: brick floor 19.45, three cream square columns 0.67 m at (1.27..1.95, 1.11..1.77), (1.27.., 4.4..5.06), (1.27.., 7.17..7.85) and one at (8.07..8.7, 1.11..1.77); lintel 22.55..23.2, white band above, ceiling 22.55. Back wall of granite; white glazed door with side light at y 6.2, x 1.5..3.0 (leaf 2.2..2.85).
- **Middle wing, court side** (y 11.3): pipe 15.25; W1 16.28..17.97; bay 19.37..22.74 (W3 20.3..22.37, n right; W1 20.37..22.06); W1 25.54..27.19; bay 28.68..32.1 (W3 29.68..31.68, n right; W1 29.6..31.26); pipe 33.1; W1 34.81..36.46; ground floor the same. Inner corner (y 13.5): W1 39.05..40.7, grey.
- **North-west wing, court side** (x 41.34), y: W2 12.55; W1 9.4; W2 6.3; W1 2.4; W1 -2.2; pipe -4.1; W2 -6.0; channel -7.33..-7.6; W3 -8.7..-10.75. Its **end** (y -11.6): W3 42.0..44.0 and 55.4..57.4, slot 49.05..50.25.
- **North-west front** (x 58.46) [N], y: W3 -8.7..-10.75; W2 -5.5; W1 -2.4; W2 .9; W1 4.05; W2 7.2; W2 10.25; bay 11.6..15.2; W2 16.6; W1 20.55; W2 24.3; bay 25.6..29.2; W2 30.6; W2 33.8; W1 37.0; W2 40.25; W1 44.1. **West arm** (x 60.45): W1 52.6; W2 57.5; W3 59.6..61.65; its south-west end (y 59.55) W2 33.8, W1 36.6, W2 39.8, slot 41.8..42.6, (y 62.85) W2 51.8, channel 56.3, W3 57.5..59.5.
- **South-east front** (x 1.2): channel 4.35; W2 5.8..6.5; W2 9.0..9.7 [M]; the rest hidden by trees, taken from the north-west front [I]. **South arm**: mirror image of the west arm about x 29.55 [I, three windows seen].
- **South-west court**: middle wing W2 36.75, pipe 34.8, next window 32.3; west side W2 31.3, pipe 32.7, W1 34.6, 38.4 [M on one picture]; the rest and the south-east side [I].

## East block (frame B; wing A where x_A, y_A is written)
**Wall line** [M, north-west sides N]: (1.05, .76) (23.78, .76) (23.78, 2.38) (30.24, 2.38) (30.24, .76) (57.6, .76) (57.6, 8.57) (56.2, 8.57) (56.2, 10.9) tower (59.4, 12.38) (56.16, 19.39) (52.55, 17.72) (17.94, 17.7) (6.39, 42.67) (13.77, 46.09) (11.03, 51.99) (13.06, 52.93) (10.11, 59.31) (-40.95, 35.68) (-40.95, 32.9) (-50.8, 32.9) (-50.8, .9) (-35.2, .9) (-35.2, 20.44) (-7.45, 33.28) (3.2, 10.27) (1.05, 10.27).

- **North Decatur Road, south part** (y .76), x: W3 1.41..3.36 (n left); channel 4.32..4.53; W2 6.6; W2 8.5; pipe 9.7; bay 10.63..14.16 (W3 11.2..13.3, n left; W1 11.47..13.14); W2 15.5; W2 18.7; W1 21.03..22.8. Ground floor: granite with windows in cream stone frames 1.65 m wide (glass 1.2 wide, z 19.9..22.07, bar 21.6), centres 4.1, 8.0, 12.9, 16.6, 19.0, 21.6.
- **Main entrance**: recess x 23.78..30.24, back y 2.38, grey, one W1 per floor from x 26.0; storefront in the plane y 1.65: side light 24.5..25.6, double door 25.7..27.5 (19.25..21.75), side light to 28.5, transom lights to 22.15, cream panels to 23.0; flat canopy, soffit 22.9, front edge y -.75, cream fascia 0.7 m with a white cap, round downlights; door at campus (795.4, 113.1).
- **North Decatur Road, north part**: W1 30.77..32.47; W1 35.6..37.3; W2 40.2; bay 41.9..45.7 (W3 42.86..44.84, n right; W1 43.2..44.93); pipe 46.5; W1 47.4..49.1; W2 52.4; channel 53.65..54.0; W3 55.0..57.1 (n right). Ground floor: three-light window in a stone frame 39.5..44.5, granite to 48.9, then the **glazed corner lobby**: glass 18.91..21.91, transom 21.34..21.43, cream panels 21.95..22.87, mullions about every 1.15 m, round the corner to the tower; canopy over it as at the entrance from x 46.3.
- **North-east end** (x 57.6), y: W3 1.4..3.42; channel 4.29..4.62; dark letters **EMORY** 5.18..6.95, z 32.1..32.5.
- **Tower** (frame A: x 78.0..82.14, y -64.63..-56.91): windows on the north-east and south-east faces near the east corner, z 36.53..38.98, 34.29..35.82, 30.04..32.44, 26.78..29.13, 24.22..25.78, 19.04..21.44; north-west face blank, white glass door at the ground (campus (812.7, 141.6)); ground floor granite, cream near the east corner.
- **Court side of the Decatur wing** (y 17.7), x: W2 51.0; W1 46.93..48.67; bay 42.25..45.85 (W3 42.93..45.0, n at 45; W1 43.45..45.2); W2 41.1; pipe 39.6; W1 36.27..38.0; bay 29.6..33.3 (W3 30.6..32.65, n at 30.6; W1 31.27..33.0); W2 28.35; W1 24.33..26.1; pipe 23.4; W1 20.85..22.6; W2 18.6. Ground floor granite: framed window 49.1..51.2; two wide openings with roll-up doors 40.8..45.0 and 32..35.9 (z 19.0..22.0); two narrow framed windows 20.5..22.2, 18.1..19.5.
- **Middle wing, terrace side** (x_A 46.75), y_A: W2 -40.2; pipe -39.6; bay -38.8..-35.2 (W3 -37.9..-35.8; W1 -37.85..-36.1); W2 -33.8; W2 -30.65; pipe -28.6; W1 -27.45; W2 -24.2; W1 -20.35; W1 -16.0. Ground floor: glass set back 0.75 m between granite piers, and the **breezeway** y_A -25.3..-17.4, which one can walk through to the other court.
- **Middle wing, south-west side** (x_A 30.25), y_A: W1 -20.0; W2 -23.8; W1 -27.1; pipe -28.8; W2 -30.7; W2 -34.5; W1 -37.4; pipe -39.2; W2 -40.5; ground floor: breezeway, storefront with door -30.6..-34.2, glass -36.4..-38.4.
- **North-west wing**, court side (y_A -17.59), x_A: W1 1.8; pipe 4.2; W1 6.5; bay 8.9..12.5 (W3 9.84..11.87, n left; W1 9.7..11.4); W2 13.4; W2 17.1; W1 20.0; W1 23.4; pipe 24.9; W2 26.3. **North-west front** (y_A -1.34) [N], x_A: W1 1.8; W1 6.5; bay 8.9..12.5; W2 13.5; W2 17.2; W1 20.0; bay 21.9..25.5; W2 26.4; W1 30.6; W1 35.25; W2 39.1; bay 40.7..44.3; W2 45.5; W2 48.5; W1 51.3; W3 54.2..56.25. North-east ends (x_A 57.12 and 54.88): W3 near the corner, slot between, W1.
- **South-west leg**, court side (x -35.2), y: W3 1.4..3.4; channel; W1 7.3; W2 11.2; W1 14.3. Road end (y .9): W3 at both corners, slot in the middle [I]. South-west front (x -50.8) [N], y: W3 2.4; W1 7.6; stair with windows between the floors 11.5; W2 15.25; W1 18.4; W2 21.5; W2 24.55; W1 27.75; W2 30.75.

## Colours
Stucco cream #D8D2C4 in the sun and a neutral, slightly lilac grey #A9A6A4 (ratio of the two about 0.7); trims, gutter, pipes white; granite light grey, rough ashlar; stone belts and window frames cream; soffits beige with joints; roof red-brown to orange shingles, about #9C5B4A in the sun; glass a little teal with white blinds. Kit: `stucco_smooth`, `stucco_grey`, `paint_white`, `granite_ashlar`, `cast_stone`, `roof_membrane`.

## Around the house
Terraces and courts are paved with brick in herringbone; along North Decatur Road a concrete walk with edges of red brick and wooden benches; in the south-west court of the east block a round planter with a stone wall and a group of trees; north-east court of the east block higher than the lawn, with a stone retaining wall and a black rail; black lamp posts with banners; a concrete fire lane between the two blocks; a blue emergency pole at the north tip. The ground in the 2018 lidar is older than all this: see the heights above.

## Not known
Windows of the south-east front of the west block behind the trees, of the gap between its two south-west arms, of the inner sides of its court and of the north-west end of the south-west leg; everything on the south-west side of the breezeway behind the glass.

Pictures: `.cache/ref/centre/the-ridge/sources.txt`.
