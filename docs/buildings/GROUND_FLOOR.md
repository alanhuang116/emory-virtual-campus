# The ground floor must make sense

Owner's wish, 22 December: "the first floor of the buildings must be logical". A visitor walks up to the ground floor, so it is the part of a building that is looked at from two metres.
These rules hold for every building in the campus core: models made by hand, generated buildings and the simple stand-ins. A photograph always wins over a rule.

## Levels

1. **The main entrance sets the level.** Ground-floor level = threshold of the main entrance = the paving outside it, or the top of its steps. Not the average of the terrain.
2. **Slopes.** Much of Emory stands on a slope. A building there has entrances on two levels: name them (upper and lower entrance). Where the ground falls away, a lower storey shows only when at least 2.4 m of wall stand free; then it has windows and doors of its own. With less than that the plinth simply gets higher.
3. **Storey heights.** Teaching buildings and libraries 3.9 to 4.5 m, laboratories up to 4.8 m, residence halls 2.9 to 3.3 m, shops 4 to 5 m. The windows of the ground floor stand on the same axes as those above.

## Windows

4. The sill lies at least 0.6 m above the ground outside, along the whole width of the window. Nothing glazed touches or enters the ground, a step, a ramp, a planting bed or a roof next door.
5. Where the ground rises above that line the window is left out: plain wall. Only if a photograph shows it: a light well with kerb and railing.
6. Shop fronts, lobbies and glass walls may start at the floor, but then a paved strip runs along them at that level.

## Foot of the wall

7. Every wall goes at least 0.3 m into the drawn terrain. No floating corner, no gap.
8. A plinth (base course of stone, concrete or soldier-course brick) stands 3 to 8 cm proud, 0.4 to 0.9 m high, with a level top edge. On a slope it steps down in jumps, at a pier or corner, never as a slanting line.
9. A strip of about half a metre along the wall is gravel, mulch, planting or paving, not lawn growing into stone. Down pipes end at the ground in a shoe or a drain.

## Doors

10. **Main entrance.** Where the widest footpath reaches the building (`entrance` nodes and `public/assets/buildings/doors.json`). Double door, each leaf 0.9 m, 2.1 to 2.4 m high, transom and side lights where the bay is wider; canopy, portico or recess; a lamp on each side; the name of the building where the photograph has it.
11. **The way in.** The landing is level, at least 1.5 x 1.5 m, and paved. It meets the footpath within 3 cm, or steps lead up (rise 15 to 17 cm, tread 30 cm or more, handrails from four steps on), and there is a ramp (1:12, landing every 9 m) or a second, level entrance.
12. A footpath leads to every door. No door opens onto lawn, a slope, a hedge, a tree or a bench.
13. **Other doors.** One emergency exit per side longer than 40 m: a single metal door, one lamp, a small landing. Where a service road or a car park touches the building: a service door, and a roller door in large buildings, with bollards.
14. A door never cuts a window or a pier; it takes the place of the window in its bay.

## Behind the glass

15. Lobby behind entrances, then what the building is for: classroom, office, laboratory, reading room, lounge. Bedrooms only in residence halls and only from the first upper floor, or with blinds down on the ground floor.
16. In the evening lobbies and stairs are lit, most offices are dark.

## Kinds

* **Residence hall:** porch or canopy with a glazed door, bicycle rack near by, blinds.
* **Parking deck:** open bays with a parapet of 1.1 m, one entrance and exit for cars with barrier and height bar, stair tower with a glass door, no windows.
* **Hospital, clinic:** canopy for cars before the entrance, automatic sliding doors, ambulance entrance on the side of the road.
* **Shops in Emory Village:** glass from 0.45 m, recessed door, sign band, awning; brick piers between the shops.
* **Houses:** front door with two to five steps or a porch towards the street, walkway to the pavement, crawl-space plinth of 0.4 to 0.8 m, garage door at the drive.

## Check

`python tools/buildings/foot.py [slug or way-id | --all]` compares every opening, door and wall foot of the finished building with the drawn terrain, the steps and the footpaths, and prints what breaks rules 4, 7, 8, 11, 12 and 14.
A building is finished when its list is empty or every remaining line is explained by a photograph. `--all` prints one line per building and the total for the core.

## Areaways and light wells

The survey's ground runs through gratings and to the floor of light wells. `tools/geo/pits.py` closes such hollows next to walls at the level around them (103 places). If your building has a real open areaway, sunken court or outside stair that you model with its walls and railing, add its polygon to "keep" in `data/geo/terrain_patches.json`; if the level is wrong, give points under "set". Then run `tools/geo/build_terrain.py` and tell the ground agent.
