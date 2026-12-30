# Winship Cancer Institute of Emory University (1751, street number 1365 Clifton Road, Building C)

A long cream house under a hipped roof of red-brown clay tile, opened in July 2003 (Stanley Beaman & Sears with NBBJ): five storeys on the drive to the north, six on the garden side to the south. A tower with a hipped cap stands over the entrance, a flat glass canopy before it, a projecting head at the east end, a yard with three cooling towers at the west end. The glazed skyway of 2012 to the clinic arrives in the middle of the south side. Model: `tools/buildings/landmarks/centre_winship.py` with `_winship_parts.py`, `_winship_roofs.py` and `tools/buildings/roofs/winship.json`, slug `winship`, way 112921497. The healing garden behind it is a model of its own: `centre_winship_garden.py` with `_winship_garden_parts.py`, slug `winship-garden`.

Triangles (LOD0 / 1 / 2): `winship` 44 350 / 8 158 / 1 017, `winship-garden` 12 401 / 2 419 / 391.

Marks: [M] measured (lidar of 2018; photographs 003, 004, 005 and 009 solved together with it, 1.1 px, see `tools/buildings/poses/winship.json`), [S] seen, [G] guess (every guess is also a `b.note` in the script). Heights are game heights (NAVD88 minus 280 m).

## Frame

Origin campus (493.95, 236.94), x along the north front **to the west**, y into the house **to the south**.
campus = (493.95 − 0.99912 x + 0.04188 y, 236.94 − 0.04188 x − 0.99912 y).

## Shape [M]

| Part | x | y | z |
|---|---|---|---|
| Long block, walls | −0.05…87.72 | 0.60…29.04 | top 35.30 |
| Head, walls | 0.55…20.11 | −10.35…0.60 | box on its north side x 6.2…14.3, 0.52 m deep, to 28.25 |
| Eave line | −1.88…89.75 (head −1.28…22.14) | −1.45…31.07 (head −12.38) | tiles 35.94, soffit 35.08, pitch 33.65° |
| Cut in the roof behind the ridge | 10.3…77.5 | 10.75…18.87 | rim 44.10, floors 41.5…41.7, deep yard x 30.55…47.80 at 36.55 |
| Tower, walls | 49.39…57.80 | −2.80…5.75 | coping 41.87…42.47, open slit to 44.16 |
| Cap of the tower | 47.28…59.89 | −4.87…7.82 | eave 45.02, pitch 34.4°, small flat top 48.5 |
| Low house at the west end | 87.72…98.95 | −0.07…20.45 | 18.5 |
| Screen of the cooling towers on it | 87.72…97.57 | 1.47…20.45 | 27.3, between y 10.35 and 19.3 only 26.0 |
| Glass canopy | 29.14…59.14 | −9.10…−0.37 | top of the glass 20.36 at the drive, 20.05 at the house |

Floors 10.24, 14.60, 18.96, 23.32, 27.68, 32.04. Check against the lidar: roof median 0.05 m, outline median 0.48 m. The "+22 to +26 m" findings of `check.py` are laser points of plants and low roofs under the deep eaves of the south side, which also move the outline found there by half a metre.

## Walls

* Cream stucco above, grey-brown below; the colour changes under a white belt at 22.88 (north side and head) and at 18.52 (south side, west and east end). A second belt under the top storey at 31.55.
* Windows 1.12 m wide, two lights with a cross bar, white frames, coated glass that looks blue in every photograph, glass 0.24 m deep, white sill 0.13 m. Rows (sill, height): 32.82/1.60, 28.55/2.08, 24.19/2.08, 19.85/2.03. Three in every bay of 9.6 m, 3.05 m apart. North front: axes at the middle of the bays 24.8, 34.4, 44.0, 63.2, 72.8, 82.4 and 3.05 m beside it, none behind the tower. West side of the head: y −8.05, −5.00, −1.95.
* Joints: dark level ones at 34.0, 29.95, 25.59 (south side also 21.23) and at 21.46, 18.62, 17.88, 15.77 in the entrance storey; pale ones at 24.07, 27.20, 28.42 and upright ones on the axis of every window. They stop at the openings.
* Entrance storey on the drive: in the bays 24.8, 34.4, 44.0, 63.2, 72.8 and on the west side of the head glass over two storeys, 7.24 m wide, 14.30…21.98, in white frames, a white panel with a ledge at 18.48…19.13 between the storeys. A door stands in the bay 72.8 (x 75.08).
* South side: nine bays from x 0.8; under every axis one upright opening of 1.12 × 6.80 m from 10.83, glass, white panel, glass, white panel.
* Down pipes 12 cm thick, 0.27 m before the wall, held by collars, today dark brown (bright copper in 2005): x 29.6, 39.2, 48.8, 58.4, 68.0, 77.6, 87.38 on the front, y −9.72 on the west side of the head. They run through a slot 0.6 m wide in the eaves; a plate of metal lies on the wall behind them under the soffit, a solid box where they pass the belt.
* Boxed eaves 2.05 m deep: white edge 0.56 m high, grey-brown soffit with joints every 1.6 m, dark gutter.

## Roof and rear sides

Work of December 2026 for the view from the air. What lies behind the ridge is in `_winship_roofs.py`, the machines (28 things) in `roofs/winship.json`. Frame as above: x to the west, y to the south.

**Sources.** Lidar of 2018: heights ±0.05 m, outlines ±0.2 m. Oblique photographs of June 2024, from the north-east. Vertical aerial of October 2025, which leans to the campus east by 0.37 m for every metre of height and so shows the west end of the house under its eaves.

- **Tiles** [M]. Red-brown and very even in every aerial, on the north slope too: 138/83/79 in the aerial of 2025 once the haze is taken off, 136/65/59 in the sun in photograph 004. `roof_tile_wine` at its palest has that colour and gets the least lichen from the shader; `roof_tile_red` came out blotched on the north slope. One single vent with a pale collar, on the eastern slope.
- **Well behind the ridge** [M]. x 10.3…77.5, y 10.75…18.87, cream walls under a white rim at 44.10. Two level white floors, 41.68 in the north falling to 41.50 in the south, between them the deep yard with kerbs at 41.94. A ledge along the northern wall, 0.4 m wide, at 42.85 over the floors and 40.39 in the yard, is in every cell of the lidar.
- **Machines in the yard** [outlines and heights M, what they are G]. A long one, x 33.3…46.1, y 13.7…17.7, top 39.05, from which four white elbows climb over the southern edge to 41.4 (x 37.3, 39.7, 42.0, 44.3); boxes with tops at 37.77, 38.28, 38.55 and 39.37 round it; pipes up the northern wall. At the east end of the well three white round fans, two of 2018 and a larger one that came later.
- **White house in the western hip** [M]. x 80.35…85.6, y 9.55…19.6, roof 42.06 behind an edge at 42.23, louvres to the west.
- **Cap of the tower** [M 2025]. Its flat top is a white rim round something grey, 1.9 × 2.1 m.
- **Low house with the cooling towers** [M]. Roof 18.49, floor behind the screen 19.17, screens 27.33 and 26.0, decks of the towers 25.96, rims of the fans 26.2, catwalk 23.40, pipes at 24.84 along the eastern side.
- **Canopy over the drive** [S 2024]. From above a flat pale green, a little brighter than the roofs; sheets that look up only, so from below it is the milky glass it was.
- **West end** [M ±0.3 m, October 2025]. Not three windows a bay as on the long sides: axes y 20.95, 14.8, 11.75, 5.75 and 2.7, one behind the yard and two in each of the other bays, the rest blank; the white belt at 18.5; two of the tall openings of the south side, with white panels at 10.7 and 14.1, at y 23.2 and 24.95.
- **South side** [M photographs 010, 011, 2025]. As described under “Walls”; the skyway has a pale grey roof at 18.8 between white edges.
- **Guessed.** What each machine is, its doors, louvres and pipes; the ladder into the yard; the drains; the top row of windows of the west end, which hides under the eaves; all of the low house below its roof.

## Entrance [M]

* **Tower**: over the belt a window of 2.92 × 12.12 m in four lights with a broad white post, a smaller one (3.20 m high) that breaks through the coping and ends in the open slit under the cap; at the foot another one, 2.90 × 4.88 m from 17.08, in a shallow niche.
* **Canopy**: flat, not curved. Milky green glass on 21 bars, five purlins, beams of rolled steel every 3.1 to 3.4 m on a girder with three posts (x 29.8, 39.3, 48.8; y −2.15), crossed rods, lamps beside the beams.
* **Vestibule** x 40.97…47.20, front y −1.62, roof 18.60: four sliding leaves 2.04 m high, a row of lights over them, narrow panes beside them. Threshold 14.84. The door is at campus (449.9, 236.7).
* Granite posts 1.0 m high at x 26.89 + 3.16 k (k 0…12), y −3.3; stone blocks before the feet of the pipes beside the tower.
* **Blue sign** x 40.90…41.40, y −13.65…−11.70, 18.68 high, on it a smaller piece with "1365" and a plate that runs out to a thin edge. The logo of the NCI and the smallest line are left out.
* **Two curved screens** before the bays 72.8 and 82.4, tops 16.12 and 16.04; one walks between them to the doors behind.

## Garden side

* The skyway (slug `clinic-skyway`) ends at campus y 188.3; the model carries it on to the south front with the same parts (`_skyways.py`). `clinic-skyway` has no end wall there any more.
* Below it the link of 2003, x 59.8…64.0, one storey (roof 14.15): west side [S, photographs 010 and 011], east side its mirror [G]. Under a porch of beams it has a glass front with double doors toward the west [outline M, the rest G]: the garden door, campus (431.8, 191.1), facing 267.6 degrees, on a landing at 10.74. A second glass door in its south end, campus (434.8, 188.2), facing 177.6 degrees, opens on the covered walk of the clinic at 10.80 [G]. The stair from the landing belongs to the garden.
* **One walks through the link** (`link` and `See` in `_winship_parts.py`). Both glass fronts are automatic doors whose leaves stand slid aside: 1.79 m (south) and 2.05 m (garden) wide and 2.25 m high to walk through. Floor 10.78, sills that slope to 10.80 and 10.756, so no step is higher than 2 cm; ceiling 13.72. The glass is clear (`glass_clear`), walls, floor and ceiling carry and stop, also the camera. Walls and ceiling are `concrete_lit`, bright under their lamps after dusk, its picture drawn out to one even tone (`Airy.save`) so that it reads as plaster; frosted glass mirrored trees and sky there. North end: closed double door to the institute, campus (433.3, 205.1), with a card reader; it is the door that the game knows (`mark("door")`), the two open ones are not. The whole inside is [G]. It is drawn in the nearest stage only; the other two show closed walls with pictures of the windows.
* Garden wall, top 10.90: (88.2, 32.3)–(66.63, 32.3)–(66.63, 40.3).

## What the ground has to do

`.cache/shots/winship/winship_terrain.json`, ready for the ground module (copy it to `.cache/work/centre/`): heights of the lidar, walls, brick, light bands, beds. The most important points:

* The terrace before the front is level with the doors (14.84) as far as 4 m from the wall and falls to 14.50 at y −10. The drawn ground lies 0.3 to 1.1 m too low there, because the canopy hid it from the laser.
* The drive comes in from the street at x 21…28.5 (the map draws lawn there), turns west under the canopy and leaves over x 60…71.
* Bed at the south wall 10.5…10.66 (drawn 9.2 to 10.1 in the west), walk in the garden 10.33 falling to 9.52, landing 10.74, path south of it 8.4. North of the landing the drawn ground still falls from 10.55 to 9.7 within the last 1.4 m; a sheet of mulch in the model (`passage`, 10.66 at the landing) bridges that ditch, so one steps down 8 cm instead of falling 1 m.
* The heights go on for 3 m behind the walls of the house. Without that the ground dips by 0.3 to 0.7 m at the foot of the wall and leaves the door in the bay 72.8 hanging.

The garden has its own file, `.cache/shots/winship-garden/winship_garden_terrain.json`. The turning circle of Clinic A is paved by its model: no wall of the ground belongs inside it (campus x 399.5 to 425.2, y 172 to 185.5).

## Vaughn-Jordan Healing Garden (built 2004 to 2006)

A small court between the south front of the house, the clinic and the glazed bridge, local x 63 to 92, y 32 to 47, on ground between 7.95 and 10.74. Same frame as the house.

**From where it is known.** Photograph 016 (2400 px, about 2016, from the east), 013 (soon after the opening, from above, the whole garden), 014 (the fall), 012 (the building site), the landscape plan 015 laid over them (x = 66.25 + (1252 − px)/39.17, y = 29.04 + (py − 66)/39.17 on the picture shrunk to 1600 px), and the raw lidar of 2018. The cameras of 016, 013 and 014 were solved together with it (4, 2.4 and 1.3 px).

**Measured.**

* Fountain in two levels: outlines to 3 to 8 cm; copings 10.36 (upper) and 9.38 (lower); water 10.15 and 9.14; the water runs over a curved edge of dark granite slabs, 4 m long, at 10.02, in front of a wall of ledge stone.
* Terrace of small dark pavers in fields between pale engraved bands, 9.4 to 9.5, closed in the west by a curved wall; four teak benches and a white parasol on it, two more benches south of the fountain.
* The long plastered wall with a stone cap along the ramp, the ramp from 10.33 down to 9.5, the walk up to the landing, the bed between them.
* Two curved walls of ledge stone in the east, a round bed (1 m radius, campus (420.0, 191.2)), paving of washed concrete in two colours.
* The curved stair between the landing (10.74) and the garden (8.9): its two walls and its one rail.
* West part: a block with a stone seat, a low curving wall and a low straight one, four steps, the walk beside the clinic at 7.95.

**Entrance.** As far as plan, photographs and lidar show, there is no way in from the street, only through a building; no source says whether the garden is open to everybody. One comes from the public covered walk of Clinic A through the south door of the glazed link (434.8, 188.2) and out by its west door (431.8, 191.1) on the landing, or from the clinic through the annex, campus (398.7, 188.4), level 8.06. Every other side is closed by walls: the parapet of the covered walk stands 0.9 m above the walk and about 3 m above the garden. In the game one takes the first of these two ways, in and out; the door of the annex stays closed. Landing, stair, terrace, ramp and the walk beside the clinic hang together, 460 m² to walk on.

**The pools** have a bottom to stand on, 0.35 m below the water.

## Not known

* *House*: the west end and the low house under the cooling towers are in no photograph from the ground. The aerial of October 2025 shows two rows of windows, the belt and the lowest white panels of the west end; its top row, the doors and louvres and the low house below its roof are guesses; outline, heights and the three fans are measured. The same for the east end below the third storey, the bars of the tall windows on the north side of the head and the east side of the passage under the bridge, a mirror of its west side.
* *Link to the garden*: outline and roof are measured, the glass front with the garden door is known from the air only, the south door is a guess. No photograph shows the inside: floor, ceiling, lamps, skirting, mats, the sliding doors and the closed door to the institute are made up, plain and in the manner of the house.
* *Garden*: treads and risers of the curved stair (only its walls and its rail are seen; number and place of the steps come from the plan, their height from the lidar). The texts on the pavers and on the blue panel, which are drawn as rows of small strokes or left out. The band of paving under the benches along the west wall. The west part as it is today: it was photographed in 2004 to 2006, and the lidar of 2018 only shows that it still stands. The blue parasol is right to 0.5 m, the blue panel to 0.4 m. Where the two colours of the washed concrete meet west of the fountain comes from the plan. That the small lamps in the walls burn at night is an assumption, and so is the depth of the pools.
* *South of the garden*: a pale low wall or ramp behind the shrubs in photograph 016 could not be explained and is left out.
* *Below the glazed bridge, campus x 440.5 to 446.5, y 168 to 178*: no laser point and no photograph. The ground falls there from 10.7 to 7.9; whether a bank or a wall does this is not known. The last measured point of the parapet lies at (442.5, 179).

## Plants and furniture

`.cache/ref/centre/winship/props_wanted.json`: chairs, tables, two white parasols and two blue posts before the front, the bench and the bin of the garden, plants and trees, each with the photograph that shows it and its accuracy. Six benches, both parasols and the blue panel of the garden are part of the model.

## Notes

* Photographs: `.cache/ref/centre/winship/` (list in `sources.txt`). 001 is another house (the clinic of 1937).
* In no photograph from the ground: west end (seen from the air, see “Roof and rear sides”), east end below the third storey, north side of the head, south side east of the skyway. The aerials of June 2024 show the north and east side from above.
* A flat roof of 2.6 × 2.7 m beside the skyway (x 55.9…58.5, y 29…31.7, top 14.9) is only in the lidar and is left out. In the aerial of October 2025 a round, very bright spot of 1.2 m lies over it at the edge of the eaves; it may be a glint of the sun and is left out too.
