# Goodrich C. White Hall (Emory no. 1380, OSM way 41109069)

Lecture halls, 1977 (Morris Hall and Peter Norris). Two-storey exposed-concrete building between the Administration Building and Emerson Hall; low flat roofs, brick plazas. Labels: **[S]** seen, **[M]** measured (lidar 2018 ±0.15 m; photogrammetry ±0.3), **[I]** inferred. NE (plaza) and SW (Dowman Drive) fronts well covered; SE arcade partly; NW side not photographed.

**Local frame**: origin campus (−149.6, 0.1); u = 34.6° CCW from east (NE, towards Convocation Hall and Cannon Chapel), v = 90° left (NW). x = −149.6 + 0.823u − 0.568v, y = 0.1 + 0.568u + 0.823v. z = lidar metres.

## Massing, all roofs flat [M]
| Part | u | v | top z |
|---|---|---|---|
| upper storey, main | −16.0…+18.9 | −22.4…+22.8 | 288.05 |
| ... cut back in the E corner | +4.5…+18.9 | only from −18.3 | (roof there 284.05) |
| ... NE block A | …+21.4 | −18.3…−11.1 | 288.05 |
| ... cross arms | −22.9…+21.4 | +2.5…+10 | 288.05 |
| lower storey, SW strip | −24.5…−16 | −26…+3.5 | 284.05 |
| lower storey, SE strip | −24…+4.5 (to +18.9 in the E corner) | −26…−22.4 | 284.05 |
| lower storey, NW strip | −19.9…+18.8 | +22.8…+27.8 | 284.05 |
| NE entrance canopy (beam front) | 18.9…23.0 | −11…+2.5 | 284.05 |
| SE arcade | −27.4…+22.1 | −32.3…−26.7 | 282.5 |
| NW service box | −12.0…+3.6 | 27.8…31.4 | 277.4 at the front, 279.3 at the house (sloping) |

A 0.7 m slot open to the sky separates arcade and building. Upper roof grey cap sheet in strips 1.0 m wide (first read as a batten-seam membrane), see **Roof and rear sides**; parapet edge 0.15 m dark metal.
Ground: SE and E 277.9; Dowman side 277.5; NE plaza 277.2; NW side falls 274 (u −20) → 270.1 (u +5 to +20), so there the building shows three storeys.

## Fronts
All walls: **smooth grey cast concrete**, form panels 1.2 m wide with fine vertical joints, tie holes 3 cm on a 0.6 m grid, horizontal pour lines, slight stains under edges. No ornament. All frames dark bronze-black.

- **NE front, to the plaza** (faces 55°) [S,M], left to right as seen (SE→NW): blank end wall of the arcade (v −32.3…−27, to 282.5); recess under a deep beam (bottom 282.0) with a curtain wall of four bays × three rows, white curtains, door in the right bay (v −26…−18.5, at u 18.9); **block A**, upper storey projecting to u 21.4, blank; **entrance bay** v −11…+2.5: continuous beam at u 23.0, z 282.5–284.05, on piers 0.55 m wide at v −4.8 and +1.6, bays behind it glazed (glass at u 19.8, head 282.2, floor 279.35), brown wood soffit, main glass doors between the two piers with a white WHITE HALL transfer above; upper wall set back to u 18.9 with **strip windows 284.6–286.4** in two groups of five panes (1.27 m each) with a 0.4 m concrete pier at v −4.1 and a corner return at block A, blank concrete above to 288.05; **block to the NW** (v +2.5…+10) blank, projecting to u 21.4; then lower wing with ribbon windows 1.9 m high at the main floor, walls running down to a basement door as the ground falls.
- **Plaza stairs** in front of the entrance: lower flight 6 granite risers (277.2→278.25), brick landing, upper flight 6 risers (278.3→279.3); lower flight wider and skewed by about 8°, 14 m wide, upper 8.5 m; sloping concrete parapets 0.4 m thick with **broad flat black steel handrails** (0.3 m deep plate); planters with concrete walls 0.9 m high and clipped hedges both sides.
- **Right of the plaza stairs** there is no yard, no stair and no railing [S, five photographs]. The parapet of the upper flight meets the right-hand pier of the canopy, and behind it lies a planted bed, up to the blank wall and on to the sunk court: clipped hedge along the front wall, dense evergreen shrubs before the blank wall, two large maples and a smaller one. The shrubs hide the soil next to the parapet and whatever lies between pier and building; solid soil at about 279.0 there is [I]. The black handrail at the far right end of the planter wall (`back_06`) is the top of the steps down to the sunk court, which the model has.
  *State of the game, 22 December, open*: `tools/ground/footprints.py` takes the ring of planter walls and building for a house, so this bed (campus (-134.9, 16.2), (-129.3, 20.0), (-127.8, 22.4), (-131.6, 28.3), (-132.9, 28.7), (-138.7, 30.3), (-141.3, 31.0), (-145.7, 27.9), (-141.1, 21.3), (-139.3, 22.5); 146 m²) counts as the inside of White Hall. All but the strip behind the front wall therefore carries the plain concrete of a passage instead of soil (read from the ground data, not yet looked at in a picture), and the ground beside the parapet falls to 274.5 (-5.5 in the game) at (-132, 18), where a visitor slides under the terrace. The bed has to be taken out of that outline; its soil heights are in `.cache/work/quad/white-hall_terrain.json` (plaza-right) but end 0.13 m short of that point. Untested lines for the repair: `.cache/work/quad/white-hall_bed_proposal.txt`.
- **SW front, Dowman Drive** (faces 235°) [S]: one-storey beam front at u −24.5: beam 282.6–284.05 with bronze serif letters GOODRICH C. WHITE HALL (0.35 m high) over the entrance; piers 0.6 m; entrance recess 7 m wide at v −4…+3, then to the right (SE) glazed bays 5.5 m wide, blank upper wall set back 8.5 m behind, the blank two-storey cross arm (to 288.05) at the left. Stairs like the plaza side: 5 + 5 granite risers from brick 277.5 to 279.35, first flight 13 m wide; black plate rail also along a ramp in front of the bays to the right.
- **SE arcade** (faces 145°) [S one view]: covered walk with square concrete portal frames every 4.5 m, 3.6 m high inside, brick floor, planter boxes between the outer piers, bronze letters GOODRICH C. WHITE HALL on the end lintel.
- **NW side** [I]: concrete with ribbon windows; a low box before its two middle bays, measured in December 2026, see **Roof and rear sides**.

## Roof and rear sides
Second look of December 2026, for visitors who fly (lidar 2018, oblique aerial photographs of June 2024, vertical one of October 2025). Places in the frame of the script: x along the plaza front, y into the house, z = lidar - 280. This replaces the older remarks on a batten-seam roof with ten vents.
- **Upper roof** [M]: old mineral cap sheet, dull grey, laps every 0.914 m along x (counted in the photograph); it sags up to 0.15 m toward nine drains, each in a square of new white sheet of 1 to 1.4 m; expansion joint with a cover at x 36.5-36.9; a paler strip along the edges, about thirty pale strips of repair, a pale pinkish square at (30.9, 28.0) where a machine has stood. Only three small white fans stand up here: (29.45, 35.4), (29.7, 21.0), (30.4, 22.8), 0.4 to 0.7 m high.
- **Lower roofs and arcade** [M]: smooth pale grey sheet inside a low metal edge, no machines.
- **Box in the ravine** (north-west side) [M]: stands before the two middle bays, outside at x 63.7 and y 19.45 to 35.0, that is campus (-164.5, 28.0) to (-177.3, 19.1). The edges come from laser pulses that struck roof and ground at once, corrected by the same reading at the known walls of the house (0.2 m); the photograph of June 2024 puts the front at x 63.6. An earlier remark here, x 64.0 and y 19.0 to 33.5, was read off the outermost points and is wrong. End walls about 0.6 m thick, tops in one straight line from z -0.70 at the house to -2.39 at the front, paler than the roof; pale sheet from x 61.1 outwards, -1.56, -1.79, -2.58, -2.64.
  Between x 60 and 61.1 no laser pulse came back from the roof (about 28 were due), two came from inside, 1 m above the floor, and both aerial photographs show a bright strip there: sloping glass under the sills of the ribbon windows. Its slope, frame and bars and the louvre in the front are [I]. A tree covers the street end in 2024; there the lidar of 2018 counts.
- **Walls**: plaza front, Dowman front and arcade after photographs. The side to the ravine was photographed only from its corners; its rows of windows continue those that are seen [I]. Vent pipes and the drains of the lower roofs are [I].

## Materials, sRGB (overcast, neutral)
Concrete 160,160,154 (range 145–182), warmer when wet or in the evening, about 140,132,118 (estimate); a roof beam 133,124,109, a block 145,140,127 (sampled). Granite steps 131,132,127, treads 130,132,128, sawn grey speckled, blocks 1.8–2.4 m long, 0.15 × 0.38 m. Brick paving 169,125,101 overcast, 175,113,96 after rain, mixed red, rust and dark bricks 0.1 × 0.2 m in basket-weave/herringbone with running-bond border. Glass 48,53,47; frames 45,42,36 (estimate); strip windows reflect sky 70,86,93. Soffit 55,48,35.

## Surroundings
NE plaza: open brick square shared with Convocation Hall and Cannon Chapel, cast-iron drain grate; **bronze eagle with raised wings on a grey concrete pedestal** (1.4 × 1.4 × 1.1 m) in a bed at the Cannon Chapel side, white pipe rail beside it; black acorn lamps; three upright hornbeams in the planters, two large maples at the NW block. Dowman side: maple left of the stairs, bronze-globe lamp, small trees in the hedge bed.

Main photographs: `film_mc_whitehall_exterior_back_01/02/06/07/09` (NE), `tour_8170` and `…front_01/06` (SW), `…side_01` (arcade).
