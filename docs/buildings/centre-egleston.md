# Former children's hospital: `egleston-west`, `egleston-south`

Two houses of the children's hospital that moved away in September 2024 and has been closed since: no name, no emblem and no sign on either.

| slug | what | script | OSM |
|---|---|---|---|
| `egleston-west` | brown brick wings of six storeys round open courts at Clifton Road, cream cornice, steep rims of rose metal | `centre_egleston_west.py` | way/51313248 |
| `egleston-south` | block of 2007: cream precast panels, glass drum and canopy at the entrance off Uppergate Drive, landing pads on the higher part in the north, brick tower | `centre_egleston_south.py` | way/122487428 |

Small helpers come from `centre_hospital.py` and `centre_clinic_b.py`. Triangles (LOD0/1/2, shadow proxy, collision), December 2026: `egleston-west` 48 362 / 7 694 / 1 729, 636, 550; `egleston-south` 35 122 / 7 254 / 829, 728, 778.

Marks: **[M]** measured, **[S]** seen in a photograph, **[I]** a guess. Heights z = NAVD88 - 280 m.

## Frames
- `egleston-west`: origin campus (340, 345), x to the east, y to the north (1.6 degrees). The west wing has a frame of its own, `B(x, y)` in the script: origin campus (327.8, 391.2), x along the wing to the south-east (-59.5 degrees).
- `egleston-south`: origin campus (409.9, 284.2), x to the east, y to the north (.35 degrees).

## Roof and rear sides
Work of December 2026: the two scripts and `tools/buildings/roofs/egleston-west.json`, `egleston-south.json` (every device there says in `seen` how it is known).

**Sources.** Lidar of 2018 for every wall line, parapet and roof; the vertical aerial of October 2025, which leans 0.35 to 0.38 m to the east for each metre of height and therefore shows the walls that look west; two oblique photographs of June 2024 (Tony Webster), which look from the north-east to the south-west and show the north and the east sides; one photograph of the south entrance of about 2007.

### egleston-west
- **Heights** [M lidar, 0.1 m]. Parapet 40.15; behind it a gutter walk and wells at 39.07; cream curb of the rose slopes 40.95, their head and the high flat roofs 43.3; penthouse with a tent roof of rose metal; terrace 23.0 with a parapet of 23.92 along the whole south side (in the west only as far as y 3); porch and emergency yard about 19.2. The curb and the head of the slopes are given corner by corner in the script (0.15 m).
- **Colours.** High roofs dark grey-green gravel, walks and wells brown-grey gravel, slopes rose standing-seam metal, both after the two photographs of 2024 and the one of 2025. The kit has no metal of just this shade: `roof_metal_red` at its palest is the nearest; the real sheets are rosier (about 148/105/112 in the sun), `roof_metal_rose` is much too pale.
- **Devices** [M lidar, S 2024 and 2025]: long white air handlers in the well of the centre wing (41.3, 20.9), in the south-west wing (16.2, 12.1) and on the west wing; white insulated ducts that run round them with their bends; on the court side of the west wing two wide white ducts that rise out of the slope and bend over the parapet with a round back (2 m wide, 40.2 at the slope, 40.97 over the parapet; they are in the script); lift shaft of 4.3 x 5.9 m, stair head with a rose gable, near the point of the tent roof a dark louvre that lies in the slope, white boxes and mushrooms in the wells. Drains, two hatches, pads and the smallest vents are guesses.
- **Roof before the south wall**, x 36.1 to 48.9, y -1.3 to -11.8 (`dock()` in the script) [M lidar 0.2 m, S aerial of 2025]: white deck that rises from 20.45 to 21.3 toward the east, upstand of 21.65 behind it, a flat strip along the wall and a grey one in the west (20.95) with a guard rail (21.85). The ground under and beside it lies level at 15.2 in the lidar, so it is probably a yard for lorries. In no photograph: what stands below it (the seven posts are a guess), doors behind it. A second, small pale canopy at the car park (x 0.1 to 4.3, y -1.3 to -5.4) is younger than the lidar: its place is from the aerial of 2025 (0.4 m), its height of 3.1 m and its two posts are guesses.
- **Walls.** Rows of windows with sills at 18.8, 22.9, 26.6, 30.45, 34.25. North and east sides after the photographs of June 2024 (0.3 m); walls that look west after the aerial of 2025 (0.3 to 0.5 m along the wall). [I]: windows of the walls that look south, everything below 19 m, all doors.
- **Stair and lift tower in the corner of the emergency yard**, x 67.55 to 71.8, y 58.6 to 65.8, roof 36.8, parapet 37.3 [M lidar]: it belongs to the parking deck next door (`g-51313248-deck`), whose model has only a box without it. Brown brick and a pale roof in the photographs, the sides are not seen.

### egleston-south
- **Heights** [M lidar]. Main roof 34.73, parapet 35.55; higher part in the north 41.6, parapet 42.2; brick tower 52.45, parapet 53.2; roof of the link 20.05; eave of the glass drum with four pale hoods.
- **Landing pads** [M lidar, S 2024, 2025]. Two raised square decks with pale crosses on them, yellow bars laid across since the house was closed, nets on frames round them (grey, much darker than the decks), a long walkway that rises toward them from the lift tower, a landing with a caged ladder down to the main roof, flat pale boxes between them.
- **Main roof** [M lidar, S]. Penthouse of precast panels; the loop of white insulated ducts with an air handler west of it, a second air handler with three ducts east of it, a chiller with two rows of fans, the C-shaped duct in the north; dark walkways 0.65 m wide two metres behind the parapets and across the roof.
- **Low wing** in the east with one long cooling tower of four fans (x 76.4 to 93.6, y 54.4 to 62.3).
- **Canopy at the entrance** [S 2025]: six white bays with open strips between them, through which the ground shows in the aerial.
- **Walls.** East and north sides after the photographs of June 2024 (0.3 m); places and widths of the windows of the west side after the aerial of 2025 (0.5 m); their bars, the whole ground floor of that side and the service doors are guesses.

### What is known to be wrong
Outlines and ground floors were not touched in this work. Against the lidar:
- `egleston-south`: the north wall stands about 0.6 to 1.4 m too far south at the ground (really y 85.2 to 86, here 84.6); the north-west corner of the brick tower is cut about 2 m too much (really from (-0.8, 79.9) to (2.3, 83.6)), its north side stands at 89.6 (here 89.1); the outlines of the south block are 0.35 m larger than here.
- `egleston-west`: the slanted wall over the emergency yard really ends at (51.1, 55.5) and goes on to (48.3, 55.5), here at (48.31, 57.6); south wall of the north-east wing over the east court y 34.6 for x 50.2 to 56.3 and 33.2 beyond, here 32.91; the roof of the emergency yard (19.2) really ends in the east at x 65.3 (y 53 to 62.5) and 68.6 (y 62.5 to 71), its northern edge runs along y 71 for x 49.5 to 70.5, and east of it an open yard lies at 15.2 to 15.8 (x 66 to 71, y 54 to 62).
