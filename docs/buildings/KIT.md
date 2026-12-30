# The building kit (`tools/buildings/kit`)

How to model one Emory building exactly, in one Python script of 100 to 250 lines, and get every level of detail, the collision mesh, the shadow proxy, ambient
occlusion and texture coordinates for free. The file format is fixed in `docs/ARCHITECTURE.md`, "Building geometry contract"; this page is about writing the scripts.

* **Worked example:** `tools/buildings/landmarks/quad_candler_library.py`. Read it first, with `.cache/shots/candler-library/` open beside it. It uses nearly everything below.
* Smallest example: `landmarks/_example_cottage.py` (20 lines). Every part once: `landmarks/_example_catalogue.py`.
* Complete list of builders with all parameters: at the end of this page, or `api.py window steps` for a search.

All commands run from the project root; `PY` stands for `.cache/tools/venv/Scripts/python.exe -X utf8` (without `-I`, the scripts import the kit).

## The way to work

```
PY tools/buildings/survey.py way/51287336 --front 36 --slug callaway     # 1. frame, footprint, roof planes, photo, sections -> survey.jpg
   write tools/buildings/landmarks/quad_callaway.py                      # 2. massing and roof first, then facades, then the entrance; what stands on the roof goes into roofs/callaway.json (ROOFS.md)
PY tools/buildings/landmarks/quad_callaway.py                            # 3. builds in 1 to 6 s, prints triangles and warnings
PY tools/buildings/check.py callaway                                     # 4. roof and outline against lidar and 2025 photo -> check.jpg
PY tools/buildings/camera.py callaway 0/4/60 30/10/70 "0/2/14/27/-2/3" --sheet 2      # 5. look at it: azimuth/elevation/distance[/x/y/z target[/fov]]
PY tools/buildings/photo.py compare callaway                             # 6. photograph | render | edges on the photograph, for every solved photo
```

Go round 3 to 6 until a stranger could not tell which is which at arm's length. Judge like a critic: proportions, window rhythm, depth of shadow, cornice, roof
pitch, tile scale, then colour. **How long:** a plain Quad building about 20 minutes of agent time, a complicated one (Carlos Museum, Cannon Chapel, Woodruff) about
45. If a building takes longer, a part is missing in the kit: ask for it instead of building it by hand (write to the kit's author through `main`).

Order of truth: measured lidar (roofs, eaves: 5 cm) > photographs with a solved camera (facades: 1 to 5 cm near, 10 cm far) > the dossier `docs/buildings/<zone>-<slug>.md`
> a guess. **Every guess gets a line `b.note("...")`**; it ends up in `docs/KNOWN_GAPS.md`.

The first run after a change of the kit compiles its inner loops and takes up to a minute longer.

## Frame, units, levels

* Metres. x runs to the right along the front as you stand before it, y goes **into** the building, z is up. "Out of the wall" is therefore **-y**.
* `datum=0` keeps z equal to the heights of the lidar, the terrain and the dossiers of this project (elevation minus 280 m). Leave it so.
* `survey.py` proposes `origin` and `angle`. Polygons and wall paths go **counter-clockwise** seen from above; faces are counter-clockwise seen from outside.
* **Outlines round the Quad follow the eaves, not the walls.** The usual way: take the eave line from the lidar, subtract the overhang measured on a photograph
  (1.33 m at Candler), and give the wall line to `b.walls`, the overhang to `b.roof`.
* Levels of detail: `lod=` takes `ALL`, `FINE` (0: up to 60 m), `MID` (0 and 1), `COARSE` (1 and 2), `FAR` (2: beyond 200 m). All builders choose sensibly by themselves;
  you need it only for things you draw by hand.
* **Check the direction of the frame** before the first facade: a long straight eave in the lidar must run parallel to x or y (`survey.py` prints the angle it found; the outlines of
  the map are up to 1.2° off, which is 1.5 m at the end of a long front).
* Frames nest: `with b.at(x, y, z, rot=90) as p:` or, on a wall, `with f.on(u, z) as p:`. Inside, the same rules hold: x right, y into the wall, z up.

## Walls

```python
w = b.walls([(0, 0), (30, 0), (30, 14), (0, 14)], z1=12.4, mat="marble_slab")     # goes down into the ground by itself
w.zone(-9, 1.7, "stucco_cream")                                                   # another material between two heights, on all sides
w.band(1.7, P.watertable(.3, .12), "marble_white")                                # a moulding all round, lower edge at 1.7
w.band(3.2, P.belt(.22, .07), "marble_pink", sides=[w.front], gaps=[(w.front, 12, 18)])
w.quoins(2, 12, "marble_white")
f = w.front                                                                       # or w[0], w.back, w.left, w.near(x, y)
f.row(win, v=1.2, us=f.sym(2.1, 5.3, 8.5), use="classroom", rooms=3)              # centres and their mirror images; three windows share a room
f.put(door, f.L / 2, 1.07)
with f.on(14, 9.5) as p: p.letters("BOWDEN HALL", .3, "sign_dark")                # x = u, y = into the wall, z = height
```

* `u` runs to the right along one side, `v` is the height above the datum. Openings are cut out of the wall, never laid on it; overlaps stop the build with their position.
* Things proud of the wall: `f.pier(u0, u1, z0, z1, out)` returns a wall run of its own (`.front_side` takes openings and bands). `wrap=` takes it round a corner.
  Give the same step to bands with `breaks=[(side, u0, u1, out)]`. Candler's entrance pavilion shows all of this.
* Deep recess with something at its back: `n = f.recess(Void(3.9, 8.1, shape="round", depth=.45), u, v)`, then `n.put(...)` with the middle at `n.L / 2`.
* Stone fields: `Panel(w, h, mat, depth, field=(mat2, w2, h2))`, lozenges with `field=(mat2, LOZENGE(.5, .9))`.
* `f.pier` leaves the wall behind it closed. If its front has openings, cut a `Void` into the wall behind them, else the rooms are black.
* Courses that must start or end somewhere: `b.walls(..., uv0=(du, dv))` moves the pattern of the shader, `uvk=(ku, kv)` stretches it (drawn size / wanted size of a stone).
* Gables: `r.eaves(w)` raises the walls to the roof by itself; by hand `f.gable((f.L / 2, 14.2))`.
* Small rings inside a frame (cupolas, bays, kiosks): `with p.shell(ring, 3.0) as s: s.front.put(...)`.
* Closed rings throw a shadow by themselves, open wall paths do not: add the mass they enclose, `b.shadow(*prism_mesh(ring, z0, z1))` (`from kit.mesh import prism_mesh`).
* A wall that rises out of a mound collides only where it is drawn: two runs above each other need `collide=True` on the upper one too, else a visitor walks in from the higher side.

## Windows and doors

```python
W1 = Window(1.05, 2.04, Sash(3, 2, 2), depth=.17, sill=dict(h=.12, out=.05), surround=(P.flat(.14, .03), "marble_pink"), use="office")
W2 = Window(2.4, 2.0, Fixed(2, 3), div_x=[-.4, .4], div_z=[1.4], mat="aluminium", frame=.05, mullion=.05)
AR = Window(2.2, 4.1, Sash(3, 3, 3), shape="round", fan=Fan(rings=((.33, .025), (.66, .1)), spokes=((0, .66, 6, None), (.66, 1, 8, None))))
D1 = Door(2.1, 3.5, leaves=2, leaf=Leaf("gpp", (.62, .74)), transom=.8, transom_cols=5, mat="wood_door", surround=(P.architrave(.3, .1), "marble_white"), use="lobby")
CW = Curtain(9, 3.4, cols=6, rows=[.62, .74], spandrel=(1,), doors={2: Leaf("g", ())})
```

* Width and height are those of the **hole in the wall**; `v` is its lower edge. `depth` is the reveal down to the frame: 0.10 to 0.18 m on old buildings, and the most
  important number for a convincing facade.
* Count the panes on the photograph: `Sash(columns, rows above, rows below)`. Same window everywhere? Make it once, place it many times; exceptions with `swap={index: other}`.
* Shapes: `rect, segment, round, ellipse, gothic, circle` or your own outline. Lights that differ: `lights={(column, row): Louver()}`.
* `use=` says what the room behind is for (table below); `rooms=` how many windows look into the same room. Doors are reported to the game by themselves.
* `Curtain(cols=, rows=)`: a number means equal fields, a list gives the **positions** of the bars as fractions of the width or height ([.62, .74]: bars at 62 and 74 %), not the sizes of the fields.
* What one window costs near the camera: double-hung sash with a sill 112 triangles, without sill 76, `Fixed(1, 2)` 62, the same with `frame=0` 46, a sill drawn as a plain box 10. With more than 150 windows this
  decides the budget: the fine window where people pass, the plain one above.
* Lamps and lanterns (`p.lamp`, `p.lantern`, `p.wall_lantern`) report themselves as lights; other light sources with `p.mark("light", x, y, z, light="spot")`.

## Mouldings and ornament

* A `Profile` is drawn from the wall at the bottom to the wall at the top, (out, up): `Profile().by(.03).by(0, .25).cyma(.055, .12, True).by(0, .07).to(0, .47)`.
  Ready-made ones are in `P`. Lay it along anything: `w.band`, `b.sweep(path, profile, mat, z=...)`, `p.surround(outline, ...)`, `surround=` of an opening.
* `pilaster, column (tuscan, doric, ionic, corinthian), pediment, bracket, keystone, dentils, balustrade, urn, vault, dome, cupola, letters`.
* Free shapes: `extrude, revolve, loft, slab, solid(boolean(a, b))`. Curved concrete vaults and shells (Cannon Chapel) are best built with `slab` or `loft`, with their real thickness.
* No logos, no seals; names of buildings in plain letters are fine.

## Roofs

```python
r = b.roof(walls=w, overhang=1.2, z=12.7, pitch=24)                                          # hip roof over any outline, L, T and U included
r = b.roof(walls=w, overhang=.5, z=9.1, pitch=35, gables=[1, 3], mat="roof_slate")           # edges 1 and 3 become gables
r = b.roof(ring, z=12.72, stages=[stage(run=.95, rise=.16), stage(run=.3, rise=.28, mat="copper_brown"), stage(pitch=26.3, to=16.8)], deck="roof_membrane")
r.eaves(w, mat="wood_soffit", rafters=dict(step=.6, w=.09, h=.15, tail="ogee"))
r.gutter(P.gutter(), "copper_brown")
b.flat_roof(ring, 9.0, "roof_gravel", parapet=.9)                                            # give the walls z1 = 9.9
```

* `z` is the height of the covering at the eave line; read it and the pitch off `survey.py` (z at the eave = the plane's equation at the eave).
* Stages go from the eave up: skirt, step, main slope, flat deck. Different pitches per side: `pitches={2: 19}`.
* Clay tiles get real ends at the eaves and real caps on hips and ridges near the camera. Do not add your own. One tile is 0.2096 m wide and 0.2667 m long in the shader as in the geometry (Spanish tile, 9 by 13
  inches less the overlap); roofs drawn by hand with `roof_tile` need UVs in metres with v along the slope from the eave, then the courses meet the ends.
* `r.eaves(w)` lets the soffit follow the slope; `slope=False` makes the level box of the eaves, which ends with a cheek at the gables, where the soffit always follows the slope.
* Where a roof runs into a wall or another roof: `tiles=dict(skip=(1, 2))` leaves the tile ends of these edges away.
* On the roof: `with r.on(x, y) as p:` stands on the slope, `b.at(x, y, r.height(x, y))` stands upright. `r.dormer, p.chimney, p.skylight, p.equipment`.
* **Machines, vents, hatches, skylights, ducts, drains, patches do not belong into the script** but into `tools/buildings/roofs/<slug>.json`: one line for each, about fifty kinds, measured with `roofmap.py` and looked at with
  `roofview.py`. All about it in `ROOFS.md`. (`b.survey.bumps(r.height)` and `p.equipment, p.exhaust_fan, p.duct` of older scripts still work and draw the new devices.)

## Steps, ramps, terraces, railings

```python
with b.at(15, 0, 1.07) as p:                                       # origin: the upper level, at the wall
    p.steps(4.2, 6, rise=.15, run=.32, landing=1.5, mat="step_stone", cheeks=dict(w=.4, h=.5, mat="granite"))
    p.handrail([(-1, -1.5, 0), (-1, -3.4, -.9)], end=.3)
b.garden_wall([(0, -6), (12, -6)], top=1.1); b.terrace(ring, .6)   # both follow the ground
```

`steps(w, n)` has n risers and n - 1 treads: the upper level itself is the last tread. The flight is open at its back, so it must touch a wall or a landing there. Write doors and landings with fixed heights once
they fit; a script that asks `b.ground()` for them moves its floors by a few centimetres with every new ground.

**Joint between your floor and the drawn ground.** Where the model paves (`b.paving`), the ground of the game ends a few centimetres before or below your edge, and from some places one looks through
that joint into the sky: a white line on the asphalt. Let the edge run on under the ground: half a metre outward at `min(b.ground(x, y) - .06, edge + .05)`, then 0.35 m straight down, same material
(`skirt()` in `centre_clinic_a.py`; the strip `E, O` in `centre_hospital_gallery.py`). Where steps go down from a pavement, give the top flight a `landing=` that reaches back to where ground and landing are level.
`holes.py SLUG` finds such joints (lines RIM).

Rails: `kind="pipe|pickets|glass|bars|bar"`; for long fences on roofs and decks take fewer sides, `n=(6, 4, 3)`, and `flange=False`.

Measure the ground first (`b.ground(x, y)`): the lowest riser reaches below it by itself (`below=`). Everything people walk on is a gentle ramp in the collision mesh:
faces that look up are floors, all others block. `steps`, `ramp`, `terrace`, `deck`, `garden_wall` and railings with `collide=True` do it right; for your own floors use
`p.collide_quad(...)`. Trees, benches, bins, street lamps and paths belong to other modules. A bridge between two buildings belongs to the one that carries it.

## Materials, tint and seed

Material names and ids live in `tools/buildings/materials.json` (append only, never renumber). In a script you always use the name;
a typo stops the build and suggests the nearest name.

Easily confused:

| material | use it for |
|---|---|
| `marble_slab` (0) | the calmer, coursed white, grey and pink Georgia marble of the Quad, for example Callaway |
| `marble_calico` (52) | broken-range ashlar with small pink and cream pieces, for example Convocation Hall |
| `marble_white` (1) | smooth pale marble: trim, columns, Candler Library |
| `marble_pink` (51) | window surrounds, bands, friezes, pilasters |
| `marble_grey` (2) | grey marble base courses |
| `granite` (4), `granite_ashlar` (54) | plain rough granite; `granite_ashlar` for rough coursed bases, garden walls and gate piers |
| `terracotta_cream` (57) | old eave brackets and soffits |
| `roof_tile` (28), `roof_slate` (53) | red clay tile; slate on Rich, Schwartz and Glenn |
| `copper_brown` (55), `roof_copper` (34) | copper that is still brown; copper with a green patina |
| `zinc_panel` (56) | zinc cladding |

What the shader reads from each vertex (`em` = material, tint, seed, ambient occlusion):

| | walls, trim, roofs | glass |
|---|---|---|
| **tint** | 128 = neutral; lower = darker and cooler, higher = lighter and warmer (about ±20 % at the ends) | what the room is used for, see below |
| **seed** | one value per building is enough; the kit sets it from the slug | one value per room; the kit sets it, you say how many windows share a room |

Room use (`use=` on a window or a row of windows):

| use | tint | | use | tint |
|---|---|---|---|---|
| `office` | 10 | | `lobby`, `atrium`, `stair` | 90 |
| `classroom` | 30 | | `bedroom` | 110 |
| `lab` | 50 | | `church`, `hall` | 150 |
| `library` | 70 | | not given | 128 |

Another tint for a group of pieces: `with p.at(tint=100) as q:` (works for steps, boxes, everything drawn inside). Colours are judged in `dev/world.html`, not in the plain viewer.

**Do not model joints in flat walls and roof planes.** Courses, slab, brick and tile joints and their relief come from the shader, which lays them out
from the UVs in metres. What does need geometry at LOD0: real tile edges at eaves, ridge and hip caps, and everything that casts a shadow
(reveals, mouldings, sills, quoins that stand proud).

**One glass quad per pane at LOD0**, not one per sash: each pane then tilts a little by itself and reflects the sky differently, as real windows do.
The kit's windows do this for you; keep it in mind when you build glass by hand.

### Glass one can see through

`glass_clear` (175) is glass without a room behind it: canopies, rails, bus shelters, the sides of a footbridge or of a glazed gallery. The game shows what stands behind it, a little dimmed, under a mirror
image of the sky, some dust and a glint of the sun. All such panes of the campus are one draw call, so use as many as the real thing has.

* **One sheet per pane, as a plain face:** `p.poly(ring, "glass_clear", lod=ALL)`. It is seen from both sides: no second sheet for the back, no box with a thickness (the packer drops doubled sheets and
  the narrow edges of thin boxes).
* It works wherever there is a `glass=`: `b.handrail(line, kind="glass", glass="glass_clear")`. `canopy(..., glass=True)` and rails in ordinary window glass become see-through by themselves: the packer
  takes every pane that is drawn from both sides for a free-standing one. `glass_frosted` stays as it is.
* **Not for windows.** There has to be something to see behind it: floor, far side, posts, the wall with the doors. A pane in the wall of a building stays `glass_window` or `glass_curtain`; those bring their
  room along, behind clear glass one would look into the hollow model.
* Tint: 128 = clear; lower = grey glass, almost black at 0; higher = white print or frosting, plain white at 255. `with p.at(tint=170) as q:` suits a canopy with a dotted pattern.
* It casts no shadow and does not stop anybody. Give rails and shelters their collision as usual (`collide=True`), and model the frame: it alone carries the shape beyond 75 m on small and 200 m on good
  devices, where the panes have faded out.

## Small things: what comes by itself, what you place

**By itself, at LOD0, with every build:**

* **Eased edges.** All outer edges of stone, plaster and concrete up to 7.5 m above the ground lose 10 to 16 mm and catch the light: wall corners, the edges of window and door
  openings, mouldings and their corners, sills (which also slope), quoins, lintels, keystones, step nosings, every `box`, `extrude`, `plate` and `revolve`. Brick, metal and wood
  stay sharp. `bevel=0` on a single piece or `b.bevel = 0` on the building switches it off. It costs about 8 % more triangles.
* **Mouldings stop** at doors, windows and passages in their way. `across=True` if one really runs on in front.
* **Doors** get hinges, a lock, a kick plate (wood and paint) and a closer (closed service doors). `Leaf(hardware=False)`, `plate=`, `closer=` change that.
* **Services.** After the last line of your script the kit puts a card reader beside every door, a camera near every entrance, a lamp over service doors, a few taps and vents, a conduit
  at the back, only on wall that a ray test finds flat and free, always in the same place. `b.services = "house"` for a dwelling (tap, vent, electricity meter), `b.services = None` for
  none. A note for `KNOWN_GAPS.md` is written by itself. What you place yourself within a few metres replaces the automatic one.
* Ridge and hip tiles are a shade darker than the field.

**You place, where a photograph shows it** (`with f.on(u, z) as p:` on a wall, `with b.at(x, y, z) as p:` on the ground or a roof):

| | |
|---|---|
| on the wall | `hose_bib, fire_connection, vent(w, h), junction_box, conduit([(0, .3), (0, 2.2)]), cabinet, weep_holes(x0, x1), expansion_joint(z0, z1), camera("dome" or "bullet"), wall_light("pack", "flood" or "sconce"), wall_lantern, plaque(w, h, "two\nlines"), downpipe(z0, z1, shoe=True), ladder(h)` |
| at the door | `Door(..., button=True)` for a step-free entrance (push plate), `number="550"`, `Leaf(handle="long")`; `card_reader, push_button, canopy(w, d, rods=2), door_number` by hand |
| on the ground | `area_drain, window_well(w), splash_block, bollard, planting_edge(path)` |
| on a flat roof | nothing by hand: `roofs/<slug>.json`, see `ROOFS.md`. A railing with `handrail(..., kind="pipe", rails=2, h=1.07)`; `r.snow_guards()` on a slope |
| in brick | `lintel=dict(h=.2032, soldier=True, mat="brick_red", splay=.07)`: standing bricks over an opening; `p.soldier(x0, x1, z)` along a wall |

Something missing? Two lines and a photograph to the kit's author; do not build it by hand.

## Budgets

| | goal | what helps |
|---|---|---|
| LOD0 | up to 60 000 triangles for a big landmark, 15 000 to 30 000 for the others | `PY landmarks/x.py --where` lists the cost of every line and window type |
| LOD1 | 5 000 (up to 9 000 with more than 150 windows) | `lod=FINE` for what nobody sees at 60 m; `tol=(0, .03, .2)` on long bands |
| LOD2 | **about 600** (phones see all buildings with 80 000 triangles together, `docs/ANY_DEVICE.md`) | `b.thrift = "far"`, see below; `lod2=False` on basement windows; bands flatter than 20 cm vanish by themselves |
| shadow, collision | 400 each | only the big masses |

Silhouettes of the three levels must match: look at `--lod 1` and `--lod 2` once.

### The far stage at half the price: `b.thrift = "far"`

One line before the first wall: `b.thrift = "far"`. At LOD2 the walls are then closed faces, every window and door is a flat quad on them (glass on wall, two materials for doors and
curtain walls), shallow recesses (up to 0.8 m) are left out with their openings moved forward, and loose pieces smaller than 1 m vanish. Near and middle stage stay as they are.
Measured: Harris Hall 2 032 → 1 110, Dobbs 1 608 → 1 086, Carlos Hall 1 045 → 565, Bowden 990 → 655, Math and Science 2 573 → 1 758. What is left above 600 is
drawn by hand: put `lod=MID` on it (steps, rails, lamps, thin bands, everything under 1 m).

* `lod2=False` on an opening takes it out of the far stage here as well (closed wall).
* For a single run of walls: `b.walls(..., thrift="far")`; `thrift=True` also makes the middle stage of that run flat.
* `b.thrift = True` (ordinary buildings): middle and far stage are both flat; the middle one is the far one plus what is larger than 0.3 m. Pieces with `lod=(1,)` then vanish, unless
  they are drawn inside `with b.middle_only() as p:`.
* Something that must survive in the far stage although it is small: draw it with `lod=FAR` and at least 1 m long.
* `r.eaves(..., far_mat=)`: material of the fascia in the far stage, where the gutter in front of it is no longer drawn.

## What the script tells the game

The numbers in `meta` that other modules read. Doors, lamps, benches and exits come from the openings and fittings; the rest is one line each.

* `b.entrance = (x, y)`: the main door, first in `meta.doors`. Without it the widest door comes first. `Door(..., kind="exit")` and `kind="service"` land in `meta.exits`.
* `b.pit(ring, z)`: the drawn terrain is lowered to z inside this ring: open basement stairs, area ways, floors of a deck below the grass. `open=False` if something lies above it.
  The ground draws an upright face of its own all along the ring (only plain houses `g-…` are spared): your walls stand 5 cm or more inside it, and a door leaf that is set back from such a wall must not reach the ring either.
* `b.paving.append(ring)`, ring in **campus** metres (`np.round(b.campus(ring), 2).tolist()`): "the ground module shall pave this", for a walk from your landing to the next path. Never draw slabs
  on the terrain yourself.
* **Floors near the ground cut the earth.** The ground module removes the terrain under every surface of your model that looks up and lies between 0.9 m below and 7 cm above it. Change
  a landing, a pit or a terrace of a finished building, and the ground must be built again, else a hole shows: say so when you hand over.
* `b.cars`: places on a deck where the game may park one, `[east, north, height of the floor, compass heading of the nose]`. `b.mark("clock" | "view" | "seat" | "light", x, y, z, d)` for a clock face, a
  good place to look from, a bench, a light source.
* Entrances of decks, passages and courts must be walkable in the collision mesh: everything that looks up is floor, everything else blocks; slots narrower than a foot are traps.

## Checking

* `check.py SLUG`: goal is a median roof error and a median outline error under 0.15 m; with the numbers from `survey.py` you should get 0.05 to 0.10 m.
  It lists the worst spots in your own coordinates. Buildings newer than 2018 have no lidar: use `data/geo/measured_heights.json` and the photographs.
* **Roof edges and the lidar beam.** A beam is about 0.85 m wide here and counts as roof as soon as it touches the roof, so the outermost roof points lie 0.38 m outside the true edge
  (measured on 149 free edges of the campus). `survey.edge()`, `snap_outline()` and the outline test of `check.py` take that off since 22 December, 02:50; numbers read earlier, or by eye from the
  points, do not: move such a ring in with `offset_ring(ring, -.38)` and raise the eave by `.38 * tan(pitch)`, then the planes of the roof stay where they are. A size fixed with photographs wins.
* Views of `camera.py`: `30/12/1.2x` (1.2 times the size of the building), `@az/dist/x/y/z` as a visitor sees it (eyes 1.65 m above the ground), `d0/20/9` the first door from 9 m, 20° beside
  its axis; `fov` is vertical. Several slugs or wildcards give a contact sheet (`"g-*" 25/10/1.1x --sheet 4`). `--query "hour=9.5"` is the light of 9:30, `--query "near=1"` switches the levels by distance.
* `script.py --check` also looks for flicker (two materials in one plane) and faces that show their back.
* `holes.py SLUG` (1 to 5 s) walks round the finished house with its neighbours and the live ground: HOLE = one sees the back of a face, RIM = the edge of a floor or step with nothing below it, WAY IN = a visitor
  can walk through a wall. Every line ends with a `__view(...)` for the console of `dev/world.html`. Look before you change something: rails, places inside a neighbour and drive-throughs are listed too.
* `peep.py SLUG` (1 to 2 minutes) is the finer sister. The game draws front faces only: it marks every face that a visitor on the walks sees from behind (`.cache/buildings/backs/SLUG.json`; the packer gives those
  a second, reversed copy) and lists what stays open after that. Run it after every export: old marks do not belong to the new file any more. `--stale` finishes what is missing, but names that begin with `g-` must be written out.
  Close a body yourself where two parts meet: a box that stands proud of the wall needs its underside (`skip=""`), a wall path its return to the next wall, a roof or floor that reaches past the wall below it a soffit and an
  edge board. Reveals of windows without a frame, louvers, fascias and the back of gutters close by themselves.
* `dev/building.html?slug=...&lod=0` in the browser: orbit with the mouse; `&show=ao|nrm|uv|mat|seed`, `&wire=1`, `&col=1` collision, `&shd=1` shadow proxy, `&hour=17.5`.
* `build_all.py` builds all scripts side by side and prints one line for each. Run it once before you hand over.

### The ground floor

`PY tools/buildings/foot.py SLUG --pic` holds windows, doors and the foot of the walls against the drawn terrain, the steps and the footpaths of the map
(rules: `docs/buildings/GROUND_FLOOR.md`). It lists every finding with its place in the frame of your script, worst first, and draws a plan with paving, contour
lines (0.5 m), doors and numbered findings to `.cache/shots/<slug>/foot.jpg`. `save(check=True)` runs it too. It takes a second; `--all` does the whole campus in five.

* It believes `b.door(...)` points: a door that is not registered is not checked, and its glass counts as a window. Give `w=`.
* "wall ends above the ground": lower `z0` (or `below=`); the ground next to a wall often falls away behind steps and in drainage hollows.
* "m of planting on the way from the door": your landing ends before the paving of the map begins. Extend it, or lay a short walk.
* "the easiest way out has a jump": usually the last riser, because the terrain is lower than you assumed. Ask `b.ground(x, y)` at the foot of the steps.
* "a wall covers the door": two parts of the house share that stretch of wall, and the plain one stands in front. Lead the ring of one part round behind the other (`way/51290993` in `own.json`) or move the door.
* A photograph wins over a rule: `b.foot_ok(4, "basement windows 0.2 m above the bed, photo NAME", x=12.0, y=-0.3, r=8)` moves such findings to the end as explained.

### Comparing with a photograph

1. Find a photograph below `.cache/ref` and read six to twelve points off it that you know in your frame (roof corners from the lidar, corners of the plinth):
   `PY tools/buildings/photo.py crop NAME x0 y0 x1 y1 3` shows a zoomed piece with pixel rulers.
2. `PY tools/buildings/photo.py solve SLUG NAME "27.6,-1.9,12.7=812,344" ...` finds position, direction and lens. `--level` for pictures with parallel verticals, `--shift` for
   cropped ones, `--stretch` for corrected ones. An error under 5 px is good. Before the first build of the script give the frame: `photo.py frame SLUG ox oy angle`.
3. `photo.py flat SLUG NAME x0,y0 x1,y1 z0,z1 60` pulls a wall out flat and to scale: measure windows and mouldings there, 1 px = 1.7 cm. This replaces guessing.
4. `photo.py compare SLUG` puts photograph, render and the edges of the render on the photograph side by side.
5. For the last centimetres `bundle.py SLUG` solves several photographs and unknown points together (`poses/<slug>.points.json`; Candler has an example with known heights
   entered as `"value~sigma"`).
   `"mode": "lens"` also finds the distortion of a wide-angle picture, `"eye": [10.6, 0.15]` tells it how high the photographer stood (ground + 1.6 m).
   High in the air: the three aerials of June 2024 are calibrated already, `tools/photo/campose.py wall|roof|look aerial_ne|aerial_mid|aerial_east ...`.

Photographs are for looking and measuring only; nothing made from them may ship.

## The usual mistakes

* Wall path clockwise: the build stops with a message. A hole ring or `poly` the wrong way round: the face is invisible from outside; `--check` finds it.
* Forgetting that out is **-y**: a box from `y=0` to `y=-.1` stands proud of the wall, `y=.1` is buried.
* Using the OSM outline as the wall line: the building becomes 1 to 1.5 m too fat all round and the windows too far apart.
* `z` of the roof taken at the ridge or at the wall instead of at the eave line.
* Two materials in the same plane: put things 4 mm in front of the wall, or cut them in as a `Panel`.
* `gaps=` written by hand for every door: no longer needed, mouldings stop by themselves.
* Windows by eye from an oblique photograph: they come out too narrow and too low. Use `photo.py flat`.
* Reveals too shallow, muntins too fat (real ones are 20 to 25 mm), cornices too small.
* All windows with `room=` the same number: every room shows the same blinds. Leave `room` out.
* Balusters, lamps and brackets at LOD1: use `--where` when LOD1 is over 5 000.
* Letters or quads flush with the wall (`y=0`): give them `y=-.004` or `raised=.02`.
* A function of your own called `P`, `stage` or `run` hides the helper of the kit with the same name: write `PR = P` first, or choose another name.
* Two people writing the same `.npz` at once, or one program writing it twice: Windows answers "Access is denied". Give tests a name that starts with `_`; the packer leaves those out.
* A script that does things at import time: everything belongs into `build()`, which returns the building without saving it. `build_all.py` calls it.

## Ordinary buildings

About two hundred houses, halls, offices, clinics and parking decks (199 on 22 December; 37 of them after photographs, 30 more with corrections in a table, the rest by rule alone) are built by `tools/buildings/generate.py` (code in `tools/buildings/gen/`).

```
PY tools/buildings/generate.py way/51282722 --check      # these; --near 40: the 40 nearest to the walks; --all: every one of the core
PY tools/buildings/gen/table.py way/51282722             # everything that is known about one: table line, facts, what is usual for its kind
PY tools/buildings/camera.py "g-*" 25/12/1.1x --sheet 5 --out .cache/shots/all
```

1. `gen/masses.py` finds wings, eaves, ridges and pitches in the lidar (`pieces` in the table overrule it when trees or a demolished house confuse it).
2. `gen/build.py` puts storeys, windows in regular axes, the entrances where the footpaths arrive, plinth, steps, ramp, canopy, down pipes, roof units and chimneys on them, with the ground floor of
   `docs/buildings/GROUND_FLOOR.md`. `gen/special.py`: hand-written fronts for the few that everybody passes. `gen/deck.py`: parking decks with floors, ramps, stair towers and entrances
   for cars and for people on foot, found from the driveways and footpaths of the map.
3. Tables in `tools/buildings/ordinary/`: `centre.json`, `quad.json` (read off photographs by their authors), `own.json` (corrections made while building; wins). One line:
   `{id, name, sign, use, z0, storeys, low, floor, eave, top, front, entrance, wall:[{mat, to}], plinth, window:{kind, w, h, sill, step, panes}, windows:[...], bands, glass, pilasters, portico, roof, chimney,
   doors:[{kind: main|side|exit|service|dock|garage, at: [east, north] | xy, side, z, w, h, mat, cover}], pieces:[{box | ring, kind, gables: "LRFB", z, pitch, overhang, parapet}], like, skip, photo, note}`.
   Leave out what you do not know: what is usual for the kind of building is filled in.
   Less common keys: `front` (compass heading of the front; also fixes the frame of the house, which otherwise turns with the main door), `entrance: false` and `exits: false` (no doors by rule, only those in `doors`),
   `shift: [east, north]` (metres by which the outline of the map has to move to lie under the roof of the lidar), `tallest` (what stands higher than this above the ground is a tree), a piece with three gables,
   `gables: "LRB"`, for a lean-to roof that falls to the fourth side. An id may carry `#name` with a key `ring` for a part that the map does not know. The keys of parking decks (`plates`, `least`, `stairs`, `towers`, `garages`, `piers`, `rails`, `edge` ...) are described at the head of `gen/deck.py`.
   `gen/special.py`: `@special("way/...")` runs after the doors and the glass; `g.reserve`, `g.free` and `f.bare = "all"` keep the windows by rule out of a front that is drawn by hand.

As soon as somebody models one by hand (`osm=` in its script), the generated file is removed.
Give all houses of a run in one call and count the files afterwards (198 on 30 December). Two runs at the same time used to remove each other's files, because the clean-up took a house that was just being registered for one made by hand; `table.modelled()` now leaves out every name that begins with `g-`.

### Roofs and rear sides of the ordinary houses

`ordinary/houses.json` holds what the aerial photograph of October 2025 and the lidar of 2018 tell about each house (162 rows; it is read last and wins). `gen/house.py` draws what follows from it and what every such house has; `gen/rim.py`
gives the true ground for houses that stand partly outside the fine terrain grid (there `survey.ground_height` keeps the last value of the edge, and walls hung up to six metres above the ground the game draws).

Keys of a row, besides those above:

| key | what it does |
| --- | --- |
| `skin: {mat, tint}` | covering of the sloping roofs, measured on the sunlit slopes of the photograph; `flat: {mat, tint}` the same for flat roofs |
| `pieces: [...]` | also `name`, `mat`, `tint` (covering of this piece alone), `wall`, `gable` (materials), `windows: false`, `blank: true`, `ledge` (metres of a flat edge before the slope begins), `coping`, `attic: false`, `stand: true` (its gable wall stands above a lower roof beside it). `gables` takes letters or the numbers of ring edges |
| `chimney: [{xy, h or top, w, d, mat, pots, rot}]` | `h` above the roof, `top` as a height; `stack: "typical"`: one brick stack at the ridge where trees hide the roof |
| `dormers: [{x, y, w, h, kind, pitch, win, n, wall, mat}]` | dormers of any size; the front stands at (x, y) and looks down the slope there, so keep the point off small facets |
| `on: [...]` | single things in the words of ROOFS.md, beside the small things by rule |
| `wells: [{box, z, mat, wall, floor}]` | a level floor for machines cut into a slope, at every stage, or an open notch in the eave when `box` reaches beyond the wall and `floor` does not |
| `yards: [{box, mat}]`, `patio` | an open sheet or terrace where the outline of the map has no house: the ground is cut out along that outline, so the sheet has to close it |
| `units`, `small`, `attic`, `back`, `fill: false` | switch off roof units, small roof things, gable louvres, back doors, or the windows against long blank walls |

By rule, and therefore typical but not observed: ridge caps, metal valleys, one to three vent pipes and low attic vents on the slope away from the street, a louvre or a small window in each gable, a back door with a stoop or a wooden deck, a kitchen
window, the condenser, and something in every stretch of wall longer than about five metres that would be blank: small windows on a house, on other buildings a high window, a louvre, a steel door with its light or the cabinet of the meters. A house with a file in `tools/buildings/roofs/` gets none of the small roof things by rule. Two gabled halves that meet back to back
end on the common ridge; a gable that meets a higher neighbour runs on until the neighbour's slope is as high, or becomes a hip if it never is (unless the piece says `stand`).

With a file of their own in `tools/buildings/roofs/` (places of machines, vents, skylights and hatches from the photograph, heights from the lidar; whatever says `"seen": "typical"` is a guess): the shops of Emory Village and North Decatur Road
(1401 to 1403, 1451, 1459 Oxford Road, the bank, 1545, 1556, 1574, 1685 North Decatur Road), 6, 8, 10, 11, 13, 18, 20 and 22 Eagle Row, Tufts House, the Marcus Hillel Center and five flat roofs farther out.

Known to be off: the front eave of 11 Eagle Row lies up to 3 m farther out than in the model (a deep porch), the right eave of the Glenn youth building one metre farther in, 1685 North Decatur Road is 2 to 3.5 m too deep at the front, the entrance block of 1545
about 2 m too far left. Outlines, doors and ground floors were left as they had been checked.

## Working together

One file per building: `tools/buildings/landmarks/<zone>_<slug_with_underscores>.py` with a `build()` function; slug in `Building(...)` with hyphens. Camera poses go to
`tools/buildings/poses/<slug>.json`. Do not edit the kit: ask for what you need (a two-line description and a photograph), it is usually there within minutes, and all
other buildings profit. The kit only grows; names and parameters that exist keep their meaning.

<!-- list of builders, written by tools/buildings/api.py -->

### Building `b`

* `Building(slug, name=None, *, osm=(), origin=(0, 0), angle=.0, datum=.0, floors=(.0,))`  
  b = Building("candler-library", "Candler Library", osm=["way/43317371"], origin=(41.27, 67.18), angle=-54) origin: campus metres (x east, y north) of the local zero point. angle: direction of the local x axis, degrees counter-clockwise from east. x runs to the right along the front as you face it, y goes into the building, z is up. datum: world Y of z = 0; keep it 0 and all heights are the lidar's. floors: heights of the storey floors, needed by the rooms behind the windows.
* `middle_only()`  
  In a thrifty building: what is drawn here with lod=(1,) belongs to the middle stage only (which otherwise repeats the far one).
* `survey`  
  Lidar in this building's frame.
* `local(p)`  
  Campus metres to local plan coordinates.
* `campus(p)`  
  Local plan coordinates to campus metres.
* `footprint(osm_id=None)`  
  OSM outline in local coordinates (follows the eaves round the Quad).
* `ground(x, y)`  
  Height of the drawn terrain above the datum at a local point.
* `walls(path, z1, z0=None, mat='marble_white', *, closed=True, name=None, tint=None, thick=.0, inner=None, shadow=True, collide=True, below=.45, lod=ALL, uv0=(0, 0), uvk=(1, 1), thrift=False)`  
  Walls along a plan path that goes counter-clockwise round the building, up to z1 (one height or one per side). z0: their foot; None = `below` metres under the lowest ground along each side. closed=False: an open run (porch, wing against another wall). name: shows up in messages. tint: 0..255, 128 neutral. thick + inner: also draw the inside, that far behind, in this material (arcades, parapets seen from within). shadow, collide: leave out of the shadow proxy or the collision mesh. lod: levels of detail it appears in. uv0: shifts the pattern of the wall material (courses, panel joints) to the left and down by this many metres, so that joints meet sills at measured heights; one side alone: f.uv0 = np.array([du, dv]). uvk: scale of the pattern along and up the wall: 1.049 draws courses of 0.438 m as 0.4175 m (drawn / wanted); one side: f.uvk = np.array([ku, kv]). Rooms behind windows stay where they are. thrift: in the middle and far stage this run is a closed wall with its windows as flat pictures on it, about a third of the triangles; "far": only in the far stage. For the whole building set b.thrift = "far" (or True) before the first wall.
* `roof(ring=None, z=.0, pitch=None, *, walls=None, overhang=.0, stages=None, mat='roof_tile', to=None, gables=(), pitches=None, deck=None, holes=(), name=None, tint=None, tiles=None, caps=True, shadow=True, valley=None)`  
  Roof over an eave line `ring`, or over `walls` plus `overhang`. z: height of the covering at the eave. pitch in degrees (up to the ridge, or to the height `to`), or a list of stages. gables: numbers of the edges that rise as gables. pitches: {edge: degrees} for slopes steeper or flatter than the rest. deck: material of the flat top. holes: plan polygons cut out. tiles: False = no modelled tile ends. caps: tiles on ridges and hips. valley: material of the metal strip in the valleys (default copper_brown under tiles, slates and copper, none in woven shingles; "" = none). Edge i of the roof lies over side i of the walls.
* `note(text)`  
  A guess that should end up in docs/KNOWN_GAPS.md.
* `pit(ring, z, open=True)`  
  The drawn terrain is lowered to z inside this plan polygon (local coordinates): open basement stairs, floors of a parking deck. open=True: nothing lies above it, the hole is seen from outside.
* `foot_ok(rule, why, x=None, y=None, r=3.0)`  
  A photograph shows that a rule of docs/buildings/GROUND_FLOOR.md does not hold here: foot.py lists such findings (within r metres of x, y; without a place: everywhere) as explained.
* `save(budget=(60000, 5000, 600), check=False, quiet=False)`  
  Finish, bake and write .cache/buildings/<slug>.npz. Prints one line of statistics; check=True also looks for flicker and inverted faces.

### A run of walls `w = b.walls(...)`

* `facing(which, tol=20)`  
  All sides that look 'front' (-y), 'back', 'left' or 'right' in the building frame, or toward an angle in degrees (0 = +x).
* `front`
* `back`
* `left`
* `right`
* `near(x, y)`  
  The side closest to a plan point.
* `zone(z0, z1, mat, tint=None)`  
  Another material between two heights on every side.
* `route(sides=None, gaps=(), breaks=())`  
  Plan paths along the wall faces. sides: indices or Facades (default all); gaps: (side, u0, u1) left out; breaks: (side, u0, u1, out) where the path steps forward, for example round pilasters. Returns [(points, closed)].
* `band(z, profile, mat, *, sides=None, gaps=(), breaks=(), out=.0, lod=ALL, tint=None, tol=(.0, .03, .15), min_out=(.0, .025, .2), across=False)`  
  A moulding round the building with its lower edge at height z: belt course, water table, cornice, pilaster entablature. It stops by itself at doors, windows and passages in its way (across=True: it runs on in front of them).
* `quoins(z0, z1, mat, *, corners=None, h=.35, long=.62, short=.36, out=.03, gap=.0, lod=MID, tint=None)`  
  Corner blocks, alternating long and short, from z0 to z1 on the outer corners (or the listed corner numbers).

### One side of it, a facade `f`

* `on(u=.0, z=.0, y=.0, lod=None)`  
  `with f.on() as p:` work on the wall: x = u to the right, y into the wall, z = height above datum.
* `point(u, out=.0)`  
  Plan position of u on this wall, `out` metres in front of it.
* `u_of(x, y)`  
  Position along this wall of a plan point.
* `sym(*us)`  
  Positions and their mirror images about the middle of the wall.
* `put(op, u, v, *, room=None, use=None, floor=None, mirror=False, tint=None)`  
  Set one opening: u = its centre, v = height of its sill (bottom edge).
* `row(op, v, us=None, *, n=None, between=None, first=None, step=None, rooms=1, use=None, floor=None, skip=(), swap=None)`  
  A row of equal openings with exceptions. Give centres `us`, or n with `between=(u0, u1)` (even bays), or first + step. skip: indices to leave out; swap: {index: other opening}; rooms: how many neighbouring windows look into one room. Returns the centres.
* `grid(op, vs, us, *, skip=(), swap=None, **kw)`  
  Rows at sill heights vs times centres us. skip: {(row, bay)}, swap: {(row, bay): opening}.
* `corner(end, out)`  
  Plan point `out` metres in front of both walls that meet at this wall's start (end=0) or end (end=1).
* `pier(u0, u1, z0, z1, out, *, wrap=(0, 0), mat=None, top=True, name=None, collide=None, tint=None)`  
  A piece of the wall that stands `out` metres proud between u0 and u1: pilaster, pedestal, corner strip, shallow bay. Returns its own Walls run, so it takes openings, zones and bands like any other wall: .front_side is its front, the sides before and after are the flanks. wrap=(left, right): it goes round the corner at that end of the wall and covers this much of the neighbouring wall (u0 = 0 or u1 = L then).
* `recess(op, u, v, *, margin=.12, mat=None, name=None)`  
  Cut a deep recess with `op` (a Void or any Opening without filling; its depth says how deep) and return the wall at its back as a new Facade, so that doors, windows and mouldings can be set there. The middle of the recess is at u = back.L / 2; heights stay heights above the datum.
* `zone(z0, z1, mat, tint=None)`  
  Another material between two heights (base course, frieze...). Later zones win.
* `gable(*pts)`  
  Raise the top edge: points (u, z) from left to right, for example f.gable((L/2, 11)) for a simple gable.
* `cheap(l)`  
  Is this wall a closed face with painted openings at level l? thrift=True: in the middle and far stage, "far": in the far one only.

### Openings: everything that is cut into a wall

* `Opening(w, h, *, shape='rect', rise=None, depth=.15, reveal=None, sill=None, surround=None, lintel=None, key=None, hood=None, shutters=None, extra=None, use=None, lod2=True, segs=(16, 8, 4), collide=True)`  
  A hole of width w and height h. shape: 'rect', 'segment' (flat arch, needs rise), 'round' (half-round head), 'ellipse' (rise), 'gothic' (pointed), 'circle', or a list of (x, z) points. depth: how far the reveal goes back before anything fills it. reveal: material of the reveal (default: the wall). sill: dict(h, out, ext, mat). surround: (profile, material) or (profile, material, 'all'). lintel: dict(h, ext, out, mat, splay, soldier); soldier=True: a row of standing bricks. key: dict(w, h, out, mat, top). hood: dict(kind 'flat'|'tri'|'seg', h, out, ext, mat, lift). shutters: dict(w, mat). extra(p): your own geometry in the local frame. use: what the room behind is for.
* `Window(w, h, light=None, *, div_x=(), div_z=(), lights=None, fan=None, frame=.06, mullion=.09, muntin=.022, mat='paint_white', glass='glass_window', frame_out=.0, **kw)`  
  A glazed opening: an outer frame, optional mullions and transoms, and a filling for every light. light: filling of all lights, for example Sash(4, 3, 3), Fixed(2, 3), Casement(...). div_x, div_z: centre lines of mullions and transoms (metres from the middle / from the sill). lights: {(column, row): filling} for exceptions, rows counted from the bottom. fan: Fan(...) for a half-round head; its base is a transom at the springing line. frame: width of the outer frame, mullion: width of the divisions.
* `Door(w, h, *, leaves=2, leaf=None, transom=.0, transom_cols=1, side=.0, side_light=None, mat='wood_door', frame=.07, mullion=.07, step=.0, mark=True, kind='door', button=False, reader=True, number=None, **kw)`  
  A doorway. leaves: number of leaves; leaf: Leaf(...); transom: height of a glazed strip above the leaves, with `transom_cols` panes; side: width of glazed side lights. The kit records the door for the runtime (position, heading) unless mark=False. button: a push plate for wheelchair users beside it. reader: a card reader beside it (both find a free piece of wall by themselves). number: painted on the transom or leaf.
* `Curtain(w, h, cols=4, rows=3, *, cap=(.06, .1), hcap=None, mat='aluminium', glass='glass_curtain', spandrel=(), spandrel_mat='glass_dark', doors=None, edge=True, depth=.05, **kw)`  
  Curtain wall or shopfront. cols, rows: numbers, or lists that say where the cuts lie, as rising fractions of the whole ([.3, .54, .84]: four rows); cap: (width, how far it stands out) of the mullions; hcap: the same for the transoms; spandrel: {row numbers from the bottom} closed with `spandrel_mat`; doors: {column: Leaf} in the bottom row.
* `Void(w, h, passage=True, **kw)`  
  An open passage or arcade arch: only the lined hole. People can walk through it unless passage=False.
* `Panel(w, h, mat, depth=.02, *, field=None, **kw)`  
  A field of another stone, or a blind recess. depth > 0 recessed, 0 flush, < 0 standing proud. field: a second stone let into it, as (material, width, height) in the middle or (material, outline points); LOZENGE(w, h) gives a diamond outline.
* `Niche(w, h, back='round', **kw)`  
  Half-round niche with a quarter-sphere top (for statues), or a flat-backed recess with back='flat'.
* `LOZENGE(w, h)`  
  Diamond outline round the origin, for Panel(field=(mat, LOZENGE(.5, .9))).

### Fillings of a window light

* `Sash(cols=3, top=2, bottom=None, *, split=.5, stile=.045, rail=.035, foot=.07, muntin=None)`  
  Double-hung window: `cols` panes wide, `top` rows in the upper sash and `bottom` rows in the lower one. The upper sash stands in front.
* `Fixed(cols=1, rows=1, stile=.045, muntin=None)`  
  Fixed glazing, cols x rows panes. cols or rows may be a list for uneven panes: where the cuts lie, as rising fractions of the whole ([.3, .54, .84]: four rows).
* `Casement(leaves=2, cols=2, rows=4, stile=.05, muntin=None)`  
  Side-hung leaves next to each other, each with its own frame and cols x rows panes.
* `Leaf(fields='gp', rows=(.6,), cols=1, stile=.12, kick=.2, handle='pull', hand='right', hmat='aluminium', muntins=(1, 1), *, hardware=True, plate=None, closer=None)`  
  One door leaf. rows: heights of its fields from the top as fractions; fields: 'g' glass or 'p' panel, one letter per row (and column). handle: 'pull', 'long' (tall tube), 'bar' (across), 'lever', 'knob' or None. Hinges, lock and, on wood and paint, a kick plate come by themselves; hardware=False: none. plate: kick plate yes or no. closer: door closer on the outside (default only on closed service doors).
* `Louver(pitch=.11, mat='louver', blade=.09)`  
  Slanted blades.
* `Solid(mat=None, recess=.02)`  
  A closed panel instead of glass (spandrel, blind light).
* `Fan(rings=((.55, .05),), spokes=…, n=14, stilt=.0, bar=None)`  
  Glazing of a half-round head, radii as fractions of the glass radius. rings: [(radius, bar width)] concentric bars; spokes: [(r_from, r_to, number of equal parts or list of angles, bar width)]. stilt: height of the straight piece between the transom and the springing line of the arch; rings then stand on legs. bar: height of the transom.

### Mouldings: `Profile` step by step

* `to(a, b=None)`
* `by(da=.0, db=.0)`
* `back(a=.0)`  
  Straight back to the wall at the current height.
* `curve(da, db, convex=True, n=5, join=False)`  
  A quarter of an ellipse. join: runs on smoothly from the curve before it.
* `ovolo(da, db, n=5)`  
  Convex quarter round.
* `cavetto(da, db, n=5)`  
  Concave quarter round.
* `cyma(da, db, reversa=False, n=4)`  
  S-curve. Recta (crown of a cornice): convex below, concave above. Reversa: the other way round.
* `torus(h, out=None, n=4)`  
  Half round of height h.
* `scotia(da, h, n=4)`  
  Hollow between two rolls; ends da further out (usually negative, going up).
* `height`
* `depth`
* `scaled(out=1.0, up=1.0)`
* `moved(da=.0, db=.0)`
* `flipped()`  
  Upside down (a base becomes a cap).
* `then(other)`  
  Stack another profile on top of this one.

### Mouldings: ready-made profiles `P`

* `P.band(out, h)`  
  Plain square band.
* `P.belt(h=.18, out=.07)`  
  Belt course: fillet, face, small cove and a sloping top.
* `P.watertable(h=.25, out=.12)`  
  Top of a base course: a roll with a long sloping back.
* `P.sill(h=.12, out=.08)`  
  Window sill with a drip and a sloping top.
* `P.cornice(h=.6, out=.55)`  
  Classical cornice: bed mould, corona, crown.
* `P.architrave(w=.16, out=.06)`  
  Moulded surround of an opening, drawn from its outer edge (a) to the opening. Use with surround().
* `P.flat(w=.12, out=.03)`  
  Plain flat surround.
* `P.attic_base(h=.3, out=.1)`  
  Column or pilaster base: plinth, torus, scotia, torus.
* `P.cap(h=.25, out=.1)`  
  Tuscan pilaster cap: necking, ovolo, abacus.
* `P.coping(w_out=.06, h=.12)`  
  Outer edge of a parapet coping with a drip.
* `P.gutter(h=.13, out=.13)`  
  Ogee eave gutter.

### Drawing by hand: every `p` and `b`

* `at(x=.0, y=.0, z=.0, rot=.0, *, mirror=False, scale=1.0, tilt=None, seed=None, room=None, use=None, tint=None, floor=None, uv=None, lod=None)`  
  Work in a moved frame: `with p.at(3, 0, 1.2, rot=90): p.box(...)`. rot turns counter-clockwise seen from above. `tilt=(ax, ay)` leans the frame about its x and y axis; `mirror` flips x. For glass inside: `floor` = height of the storey floor, `room` = random number of the room, `use` = what the room is for (see ROOM_USE).
* `lod(levels)`  
  Everything inside goes only to these levels of detail.
* `edge(mat, x=.0, y=.0, z=.0)`  
  Width of the bevel on a stone edge at this point of the current frame; 0 for other materials and high above the ground.
* `put(other, x=.0, y=.0, z=.0, rot=.0, *, mirror=False, room=None, use=None, tint=None, floor=None, lod=ALL, col=True, marks=True)`  
  Place a finished part (a window, a column, a lamp...) at a position. Cheap: build once, put many times. Walls inside it take the seed of this building; glass takes `room`, `use` and `floor`; `tint` shifts everything but glass. col, marks: take over its collision, and its named points (doors, lights) with its shadow.
* `mark(kind, x=.0, y=.0, z=.0, d=(0, -1, 0), **extra)`  
  Remember a named point: kind 'door', 'light', 'seat' or 'view'. d = the way it faces (default: toward you). (kind 'thing' stays inside the kit, see services.py.)
* `poly(pts, mat, holes=(), uv=None, tint=None, seed=None, lod=ALL)`  
  A flat polygon, counter-clockwise seen from outside. `uv`: None = natural, or an array for all points, holes included.
* `quad(a, b, c, d, mat, uv=None, tint=None, seed=None, lod=ALL)`
* `box(x0, x1, y0, y1, z0, z1, mat, skip='', tint=None, seed=None, lod=ALL, top=None, collide=False, bevel=None, fall=.0)`  
  Axis-aligned box. `skip` leaves out hidden faces: F front (-y), B back, L left, R right, T top, D bottom. `top`: other material on top. fall: the top slopes down toward the front by this much, as on sills and copings. Stone and concrete boxes get bevelled edges at LOD0 by themselves; bevel=0 switches that off, or give a width in metres.
* `grid(P, mat, uv=None, sharp_u=None, sharp_v=None, flip=False, tint=None, seed=None, lod=ALL, uv_done=False)`  
  A quad mesh P[i, j, 3]: i runs to the right and j up when seen from outside. Smooth except across the lines listed in `sharp_u` (indices i) and `sharp_v` (indices j). uv defaults to arc length along i and j.
* `tris(P, I, mat, crease=35.0, uv=None, tint=None, seed=None, lod=ALL)`  
  Any triangle mesh; normals are smoothed across edges flatter than `crease` degrees. uv defaults to box projection.
* `collide(P, I)`  
  Triangles for the walk-around collision mesh, in the current frame.
* `collide_quad(a, b, c, d)`
* `collide_box(x0, x1, y0, y1, z0, z1)`
* `shadow(P, I)`  
  A closed solid for the far shadow cascades, in the current frame.
* `shadow_box(x0, x1, y0, y1, z0, z1)`
* `sweep(path, profile, mat, *, z=.0, closed=False, up=(0, 0, 1), caps=True, cut=(None, None), curve=26.0, lod=ALL, tol=(.0, .03, .15), min_out=(.0, .025, .2), path_tol=(0, .02, .3), u0=.0, tint=None, seed=None, bevel=None)`  
  Run a profile along a path with mitred corners. Stone gets eased edges at LOD0 by itself (bevel=0: none, or a width in metres). path: points in plan (x, y) at height z, or (x, y, z). Going counter-clockwise round a building, the profile stands out to the outside. up: the direction of b (default vertical; for a surround in the wall plane use up=(0,-1,0), or just call surround()). cut: normals of the end faces (default square cuts). curve: joints that turn less than this many degrees are shaded round.
* `pipe(path, r, mat, *, n=(8, 4, 0), closed=False, caps=True, lod=MID, z=.0, squash=1.0)`  
  A round bar along a 3-D path (handrails, downpipes, posts). n: sides per level of detail, 0 = leave out. squash flattens it vertically.
* `bar(path, w, h, mat, *, closed=False, caps=True, lod=MID, z=.0, under=False)`  
  A square bar of width w and height h along a path; `under`: it hangs below the path instead of being centred on it.
* `surround(outline, profile, mat, *, closed=False, y=.0, lod=MID, **kw)`  
  Moulding round an opening in the wall plane. outline: (x, z) points, counter-clockwise seen from outside when closed, or from the right foot over the head to the left foot when open. Profile: a = away from the opening, b = out of the wall.
* `extrude(ring, z0, z1, mat, *, holes=(), top=True, bottom=False, cap_mat=None, crease=30.0, tint=None, seed=None, lod=ALL, tol=(0, .02, .25), collide=False, bevel=None, skip=())`  
  Prism over a plan polygon (counter-clockwise; holes too). Stone gets eased edges at LOD0 by itself (bevel=0: none, or a width in metres). skip: numbers of hidden sides that are left out at LOD0.
* `plate(ring, d, mat, *, tint=None, lod=MID, bevel=None)`  
  Plate of any outline standing d proud of the wall plane, with eased edges near the camera. ring: (x, z) points, counter-clockwise seen from the front.
* `revolve(profile, mat, *, n=(20, 10, 6), arc=(0, 360), caps=True, tint=None, seed=None, lod=ALL, tol=(0, .02, .12), flutes=0, flute_depth=.03, flute_z=None)`  
  Turned shape: profile a = radius, b = height, from the bottom up. n: sides per level of detail (0 = leave out).
* `loft(sections, mat, *, closed=True, caps=True, smooth_u=True, smooth_v=True, tint=None, seed=None, lod=ALL)`  
  Skin over a list of rings with equal point counts, each (n, 3), counter-clockwise seen from the end it grows toward.
* `solid(mesh, mat, crease=30.0, lod=ALL, collide=False, **kw)`  
  Draw a (P, I) solid, for example the result of boolean().

### Joinery by hand

* `frame(x0, x1, z0, z1, w, y, yb, mat, lod=ALL, outer=.0)`  
  Rectangular frame seen from the front: face at depth y, inner edges running back to yb. w: width, or (left, right, bottom, top). outer: also draw the outside edges, reaching back to this depth (for a sash standing in front of something).
* `mbar(x0, z0, x1, z1, w, y, yb, mat, lod=FINE, ends=False)`  
  Straight bar between two points of the window plane. Wide ones (mullions, transoms) are square; glazing bars under 45 mm are chamfered to a ridge like the real ones, which also saves a third of the triangles; high above the ground they are drawn flat.
* `marc(cx, cz, r, w, a0, a1, y, yb, mat, n=8, lod=FINE)`  
  Curved glazing bar or arched frame: centre line radius r, from angle a0 to a1 (degrees, 0 = right, 90 = up).
* `soldier(x0, x1, z, h=.2032, mat='brick_red', *, y=-.004, splay=.0, lod=MID)`  
  Row of standing bricks over an opening or along a wall, from x0 to x1, foot at z; splay: the row leans outward at both ends by this much (flat arch).
* `panes(xs, zs, y, glass, lod=FINE, tilt=True, under=True)`  
  One glass quad per pane between the cut positions xs and zs. under: high above the ground the outer panes run 3 cm under the frame.
* `pane(ring, y, glass, lod=FINE, k=.0)`  
  One glass pane of any shape: ring of (x, z), counter-clockwise.
* `sector(cx, cz, r0, r1, a0, a1, n=4)`  
  Outline of a piece of a fan between two radii and two angles (degrees), counter-clockwise.

### Ornament

* `slab(outline, x0, x1, mat, *, crease=35.0, lod=ALL, tol=(0, .015, .1), tint=None, skip='', ends=True)`  
  A side view (y, z) extruded from x0 to x1: brackets, rafters, cheek walls, bench ends. skip 'L' or 'R' leaves an end face out.
* `pilaster(w, h, d=.12, mat='marble_white', *, base=None, cap=None, trim=None, flutes=0, panel=None, lod=ALL)`  
  Flat pilaster on a wall: centred on x = 0, standing on z = 0, h high in all, d proud of the wall. base, cap: Profiles that run round its three free sides (None = attic base and Tuscan cap in proportion to w, False = none). trim: material of both. panel: dict(margin, depth, mat, frame) sunk field.
* `column(r, h, order='tuscan', mat='marble_white', *, top=.84, flutes=None, base=None, trim=None, n=(20, 10, 6), collide=True, half=False)`  
  Free-standing column, foot in the origin, h high in all; r = radius at the foot. order: tuscan, doric, ionic, corinthian or 'plain' (no base or capital). flutes: number of hollows (default 20 for doric, 24 for ionic and corinthian, 0 otherwise; pass 0 for smooth shafts). half: engaged half column.
* `pediment(w, rise, mat, *, profile=None, tympanum=None, kind='tri', base=True, depth=.0, returns=.0, lod=ALL)`  
  Pediment on a wall plane: w wide between the wall corners, standing on z = 0 with its field in y = 0. kind: tri, segment or 'open' (no field). profile: cornice used for the sloping and (base=True) the level members. depth: the field lies this far behind the wall plane.
* `bracket(w, d, h, mat, *, kind='scroll', outline=None, cap=.0, lod=MID, tint=None)`  
  Bracket or console hanging on a wall under something: top at z = 0, d deep, h high, w wide. kind: scroll, console, block, ogee, knee, or your own `outline` of (y, z) in metres. cap: thickness of a small plate on top of it (then the whole is lower by that).
* `keystone(w0, w1, z0, z1, out0, out1, mat, *, kind='scroll', lod=MID)`  
  Keystone at the head of an arch, centred on x = 0: w0, out0 at the bottom, w1, out1 at the top. kind: plain or scroll (carved S-shape with side rolls).
* `dentils(path, mat, *, w=.07, h=.09, d=.06, step=.12, z=.0, out=.0, closed=False, lod=FINE, tint=None)`  
  Row of small blocks along a plan path (stone to the right of the path's outside, like sweep), bottom at z.
* `balustrade(path, h=.95, mat='limestone', *, z=.0, closed=False, kind='turned', spacing=.27, r=.075, rail=(.24, .14), plinth=(.24, .14), pier=.34, pier_step=3.2, pier_cap=.06, ends=True, collide=True)`  
  Stone balustrade along a plan path (centre line, or 3-D points for a slope). Piers stand at every corner and at most pier_step apart; pier=0: none.
* `urn(h, mat, *, kind='urn', n=(14, 8, 5), plinth=.0)`  
  Turned finial: urn, ball, pineapple or vase, h high, standing on the origin (on a square plinth of that height).
* `vault(x0, x1, y0, y1, z, mat, *, kind='groin', rise=None, n=12, lod=ALL)`  
  Ceiling seen from below over a bay: 'barrel' (axis along y), 'barrel-x', 'groin' or 'flat'. z: height of the springing; rise: default half the span.
* `dome(r, h, mat, *, z=.0, n=(32, 16, 8), ribs=0, rib_mat=None, rib=.14, top=.0, seg=10, lod=ALL)`  
  Half dome of radius r and height h on z. top: radius of the opening at the crown (for a lantern). ribs: number of raised ribs.
* `shell(ring, z1, z0=.0, mat='siding_white', **kw)`  
  A small ring (or open run) of walls inside the current frame, with the same facades as b.walls(): `with p.shell(ring, 3.0) as w: w.front.put(...)`. For cupolas, dormers, penthouses, kiosks. It is finished when the block ends.
* `cupola(w, h, *, sides=4, mat='paint_white', opening=None, sill=.35, base=.0, base_mat=None, cornice=None, roof='dome', roof_h=None, roof_mat='roof_copper', finial=.8, finial_mat=None, pilasters=False)`  
  Lantern or cupola on the origin: w = distance between opposite sides, h = height of its walls. opening: any Window, Louver opening or Void put into every side. roof: dome, pyramid, ogee or flat; base: height of a plain base below it (reaching down 1 m further into the roof).
* `letters(text, h, mat, *, x=.0, z=.0, y=-.004, raised=.0, font='STIXGeneral', weight='normal', width=None, align='center', tracking=.0, lod=FINE)`  
  Lettering on the plane y (just in front of the wall): capital height h, its foot at z. raised > 0: solid letters that thick. width: squeeze or stretch the line to this width. tracking: extra space between the letters, as a share of the capital height. Names of buildings only, never logos or seals.
* `polygon(r, n, start=None)`  
  Regular polygon ring, counter-clockwise, flat side to the front; r = distance to the flats.
* `spiral(r, turns=2.25, n=30, inner=.18, start=90.0, ccw=True)`  
  Scroll line of a volute, from the outside in: (x, z) points round the origin.

### Roofs `r = b.roof(...)`

* `stage(run=None, rise=None, pitch=None, to=None, mat=None, ends=None)`  
  One slope of a roof, from the eave up. Give run + rise, run + pitch, pitch + to (height where it stops) or only pitch (up to the ridge). ends: draw tile ends along its lower edge (default: only at the eave).
* `height(x, y)`  
  Height of the roof surface over a plan point.
* `on(x, y, flat=False)`  
  Work on the roof at a plan point: x along the eave, y up the slope, z out of the roof (flat=True: z stays vertical, y level).
* `lines(tiled=False)`  
  Where facets meet, as dict(ridge=[(a, b)], hip=[...], valley=[...]) of 3-D segments. tiled: only between slopes that carry ridge tiles.
* `wall_gap(walls)`  
  Plan area between the eave line and the walls.
* `rim()`  
  The outer edge of the roof as a closed 3-D line: level along the eaves, up and down along the gables.
* `carry(walls, drop)`  
  Raise the walls until they meet the underside of the roof; walls under a gable get its outline.
* `eaves(walls, *, drop=.1, slope=True, mat='wood_soffit', fascia=None, fascia_mat=None, far_mat=None, rafters=None, lod=ALL)`  
  Underside of the overhang. slope: boards follow the roof (exposed rafters), else level at the eave. drop: how far below the tiles. fascia: Profile hung on the outer edge (default a plain board that closes the edge). far_mat: its material in the far stage, that of a gutter which is no longer drawn there. rafters: dict(step, w, h, mat, inset, tail).
* `along(walls, step, *, inset=.0, ends=.35, edges=None, count=None)`  
  Evenly spaced stations along every eave: yields (edge, plan point on the eave, rot, distance to the wall). For brackets and rafters.
* `rafters(walls, *, step=.6, w=.09, h=.15, mat='wood_soffit', inset=.06, tail='cut', ends=.35, edges=None, lod=MID, tint=None, into=.05)`  
  Exposed rafter tails under a sloping soffit, from the wall to just short of the eave. tail: 'square', 'cut' (plumb and splayed), 'ogee', or your own underside as points (distance from the tail end, height below the soffit), for example [(0, 0), (0, -.12), (.6, -.12), (.6, -.24)].
* `gutter(profile, mat, *, drop=.05, lod=MID, edges=None)`  
  Gutter hung on the eave line.
* `snow_guards(rows=2, step=.6, *, first=.45, gap=.35, mat='copper_brown', edges=None)`  
  Small metal fins in rows above the eaves of the main slope, `first` metres up from its lower edge.
* `step_face(k, h, mat, lod=MID)`  
  Vertical board along the lower edge of stage k, for example the face of a built-in gutter.
* `dormer(x, y, w, h, *, kind='gable', pitch=35.0, window=None, wall='siding_white', mat=None, over=.12, face=.0, sill=.0)`  
  A dormer whose front stands at plan point (x, y), w wide and h high to its eave. kind: gable, hip, shed or segment (flat arched head).
* `offset_ring(ring, d)`  
  Plan polygon moved outward by d with sharp corners (d < 0: inward). Edge numbers stay the same, so side 1 of the walls lies under edge 1 of the roof.

### Flat roofs and what stands on roofs

* `flat_roof(ring, z, mat='roof_membrane', *, parapet=.0, thick=.3, wall_mat=None, coping=None, coping_mat=None, tint=None, holes=())`  
  Flat roof at height z inside a wall ring. parapet: height of the wall above the roof (its inner face and coping are drawn here; give the outer wall z1 = z + parapet).
* `skylight(w, l, h=.35, *, kind='ridge', mat='roof_copper', glass='glass_frosted', bays=6, curb=.25)`  
  Skylight standing on the local ground plane, w across (y) and l long (x), centred. kind: 'ridge' (lantern with sloping glass), 'flat', 'shed'.
* `chimney(w, d, h, mat, *, cap_mat='limestone', pots=0, below=1.5)`  
  Chimney stack on a roof, centred on the local origin, reaching `below` metres under it.

### Steps, ramps, terraces, railings, lamps, pipes

* `steps(w, n, rise=.15, run=.32, mat='step_stone', *, landing=.0, sides=False, cheeks=None, nosing=.02, side_mat=None, below=.5, lod=ALL, collide=True)`  
  Flight of n risers going down toward you. z = 0 is the upper level (door sill), y = 0 the wall behind; landing: depth of the platform on top. sides: True = steps go down on both sides as well (three-sided flight), w is then the width of the platform. cheeks: dict(w, h, mat, cap, slope) side walls of that width standing h above the platform (slope=True: following the steps). below: how far the lowest riser reaches under the last level, so that it never floats over uneven ground.
* `ramp(a, c, w, mat='step_concrete', *, thick=None, curb=.1, below=.4, rail=None, side_mat=None)`  
  Sloping walk from point a (x, y, z) to c, w wide. curb: raised edges. rail: dict for handrail() on both sides. below: its sides reach that far down; thick: instead a free slab of that thickness (footbridge).
* `terrace(ring, z, mat='paver_brick', *, wall_mat='granite', below=.6, z0=None, coping=None, coping_mat='limestone', edges=None, collide=True)`  
  Raised platform over a plan polygon (counter-clockwise). below or z0: how far down its walls go. coping: Profile round its edge (default a thin slab, False for none). edges: indices of the sides that show a wall (default all).
* `garden_wall(path, top, mat='granite_ashlar', *, thick=.4, base=None, coping=.1, coping_mat=None, over=.04, closed=False, collide=True, ends=True)`  
  Free-standing or retaining wall along a plan path (its centre line). top: height, or one per point (the top then slopes between them). base: height of the foot; None = 0.4 m under the ground (needs a Building), so it follows sloping ground.
* `handrail(path, *, h=.9, r=.022, mat='bronze_dark', kind='pipe', post=1.4, posts=None, rails=1, end=.0, spacing=.12, closed=False, glass='glass_curtain', collide=False, z=.0, n=(8, 6, 5), flange=True)`  
  Railing along a foot line (points x, y, z). kind: 'pipe' (round top rail on posts, `rails` rails), 'pickets' (flat rail and thin uprights), 'glass' (panes under the rail) or 'bars' (horizontal rails). posts: distances along the path, else about every `post` metres and at every corner. end: the top rail runs on level by this much past the last posts, then turns down (as at the foot of stairs). n: sides of the top rail, the lower rails and the posts; flange: a flat ring round the foot of every post.
* `lamp(h=2.4, *, kind='globe', mat='bronze_dark', globe=.2, glass='lamp_glow', base=.16, mark=True, collide=True)`  
  Lamp standing on the origin. kind: 'globe' (post with a ball), 'lantern' (post with a glazed lantern), 'arms' (three globes on a cross arm). The runtime gets its position as a light.
* `lantern(x, y, z, w, h, mat='bronze_dark', glass='lamp_glow', sides=4)`  
  Glazed lantern standing on z: tapering panes between corner bars, a small roof and a knob; for posts, wall brackets and ceilings.
* `wall_lantern(*, w=.11, h=.45, out=.22, mat='bronze_dark', glass='lamp_glow', mark=True)`  
  Lantern on a wall bracket; origin at the back plate in the wall face.
* `downpipe(z0, z1, *, x=.0, mat='copper_brown', r=.05, off=.09, head=True, kind='round', jog=None, shoe=False)`  
  Downpipe on a wall at x with a leader head at its top z1 and straps. jog: (z, dy): below height z the pipe stands dy further out, for example over a base course. shoe: its foot bends outward at z0 (over a splash_block); otherwise it runs into the ground.
* `awning(w, d, h, mat='paint_black', *, valance=.2, kind='slope')`  
  Fabric awning on a wall: top edge at z = 0, w wide, d deep, dropping h. kind: slope or barrel.
* `deck(ring, z0, z1, mat='concrete_smooth', *, top=None, under=None, fascia=None, collide=True)`  
  Slab with a finished underside: balcony, canopy, bridge deck, porch roof. fascia: Profile round its edge, from z0 up (default plain).

### Small things on walls, at doors and on flat roofs

* `disc(x, y, z, r, d, mat, n=8, lod=FINE, r1=None)`  
  Round piece standing d out of the wall plane y, centred on x, z. r1: radius of its front (default the same).
* `hose_bib()`  
  Garden tap; about 0.5 m above the ground.
* `fire_connection()`  
  Fire department connection: two capped inlets on a plate, about 0.9 m above the ground.
* `vent(w=.35, h=.2, mat='aluminium')`  
  Louvred outlet with a flat frame, centred on x = 0 with its lower edge at z = 0. Larger openings: Window(w, h, Louver()).
* `conduit(path, r=.013, mat='aluminium', *, box=True, strap=1.2)`  
  Surface conduit along points (x, z) on the wall, with straps and a junction box at its end.
* `junction_box(x=.0, z=.0, w=.12, h=.12, d=.065, mat='aluminium')`  
  Electrical box on the wall, centred.
* `cabinet(w=.8, h=1.5, d=.35, mat='metal_panel_light', *, legs=.1)`  
  Utility cabinet or transformer against the wall, standing on z = 0.
* `weep_holes(x0, x1, *, step=.6, w=.01, h=.06)`  
  Row of open head joints at the foot of a brick wall, lower edge at z = 0.
* `expansion_joint(z0, z1, *, w=.016, mat='sign_dark')`  
  Vertical sealed joint in a long wall.
* `camera(kind='dome', mat='paint_white')`  
  Security camera on a short arm: 'dome' or 'bullet'. Usually 3 to 4 m up, near doors and corners.
* `wall_light(kind='pack', *, mat='bronze_dark', mark=True)`  
  Light on a wall: 'pack' (box over a service door), 'flood' (small tilted projector), 'sconce' (half round, shining up and down). Lanterns: wall_lantern().
* `plaque(w, h, text=None, *, mat='bronze_dark', letters='paint_cream', size=None, d=.018)`  
  Plate on the wall, centred, with lines of plain text (separate them with a line break). Never a logo or a seal.
* `card_reader()`  
  Black card reader with its small light; 1.1 m above the floor, 0.2 m beside the frame.
* `push_button()`  
  Square steel plate that opens the door for wheelchair users; 0.95 m above the floor.
* `door_number(text, h=.09, mat='paint_white')`  
  House or room number on the wall, frame or glass, foot at z = 0.
* `canopy(w, d, t=.18, mat='metal_panel_dark', *, rods=2, rise=1.0, under=None, glass=False, lights=True)`  
  Flat canopy over a door: its underside at z = 0, d deep, w wide, hung on tie rods that reach `rise` metres up the wall. glass: a glazed plate in a steel frame.
* `area_drain(s=.35)`  
  Square grating flush with your own paving (origin = its middle, z = the paving).
* `window_well(w, d=.9, h=.16, mat='step_concrete')`  
  Kerb with a steel grating in front of a basement window; origin on the ground at the wall, below the middle of the window.
* `planting_edge(path, *, w=.1, h=.1, mat='step_concrete', closed=False)`  
  Low kerb round a planting bed at the foot of the building; follows the ground (call it on the Building itself). path: plan points.
* `bollard(h=.95, r=.057, mat='bronze_dark')`  
  Steel bollard with a domed top.
* `splash_block(w=.3, d=.75, mat='step_concrete')`  
  Concrete tray under a downpipe, origin on the ground at the wall.
* `ladder(h, w=.45, mat='aluminium', *, off=.18, above=1.0)`  
  Fixed ladder on a wall from z = 0 to h, its rails running `above` metres on.

### Machines and everything else on roofs (see ROOFS.md; common to all: tint, seed, far, solid, shadow, drop, slope, lod)

* `rooftop_unit(w=None, d=None, h=None, *, tons=7.5, fans=None, hood=True, flip=False, curb=.36, mat='hvac', **common)`  
  Packaged rooftop unit on a kerb: condenser coil and fans at the right end, fresh-air hood at the left end, doors in front. Give tons (3, 5, 7.5, 10, 12.5, 15, 20, 25, 40, 60) or w, d, h. fans: (along w, along d). flip: mirrored, condenser at the left. mat: hvac (grey) or hvac_tan (beige).
* `air_handler(w=7.5, d=2.6, h=2.9, *, sections=None, curb=.35, hood=True, walk=False, pipes=2, flip=False, mat='metal_panel_light', **common)`  
  Large custom air handler built of sections: seams with battens, doors with windows, intake louvres under a hood at the left end, insulated pipes into its front. walk: catwalk of grating with a rail along the front. pipes: how many. flip: intake at the right.
* `condenser(w=.9, d=.9, h=1.0, *, fans=None, stand=.12, mat='hvac', **common)`  
  Split-system condensing unit: louvred cube with a fan on top (w > 1.5: two fans in a row), on sleepers of height stand, with its two refrigerant lines. Large and flat (w 4.5, d 2.3, h 1.2, fans (4, 2)) it is a dry cooler.
* `mini_split(w=.95, d=.36, h=.85, *, stand=.12, mat='paint_ivory', **common)`  
  Outdoor unit of a split system that blows forward: flat box with one fan in its front (h > 1.1: two above each other), on two feet.
* `chiller(w=6.0, d=2.25, h=2.6, *, fans=None, stand=.3, flip=False, mat='hvac', **common)`  
  Air-cooled chiller: rows of fans on a deck, slanting coils under it, compressors and a control panel at the left end, on steel dunnage. fans: (along w, along d).
* `cooling_tower(w=3.0, d=3.0, h=3.2, mat='hvac', *, cells=1, stand=None, rail=True, ladder=True, pipes=True, **common)`  
  Cooling tower: cells side by side along x, each w wide, with louvres in front and behind, basin, fan stack (h reaches its rim), guard rail, ladder at the right end and the warm water pipes on top. stand: height of the steel under it (default a tenth of h).
* `lab_exhaust(n=3, w=None, d=1.9, h=5.0, *, pitch=1.8, plenum=None, r=None, band='paint_white', mat='hvac', **common)`  
  Laboratory exhaust: a row of n fans on one shared plenum, each with a nozzle and a bell-mouthed wind band that throws the plume high. h: to the rim of the wind bands.
* `exhaust_stack(r=.2, h=4.5, *, guys=3, cone=True, base=None, mat='galvanized', **common)`  
  Tall thin exhaust stack with bolted flanges, a nozzle at its mouth and guy wires. base: height of a square box (fan or damper) it stands on.
* `blower(w=1.7, d=1.2, h=1.7, *, stand=.25, flip=False, mat='hvac', **common)`  
  Centrifugal exhaust fan (utility set): snail-shaped housing blowing up at its right side, motor under a cover at the front, round inlet behind, on a steel frame.
* `mushroom_fan(w=.75, h=.7, *, d=None, up=False, curb=.3, mat='galvanized', **common)`  
  Roof exhaust fan with a spun aluminium hood on a square kerb, w = diameter of the hood. up: blows upward through an open drum with a screen (kitchens) instead of down under the hood.
* `relief_vent(w=1.2, d=1.2, h=.8, *, curb=.25, mat='hvac', **common)`  
  Gravity ventilator: low square or long hood with louvred sides and a shallow hipped cap, for relief and intake air.
* `louver_house(w=2.4, d=1.8, h=1.5, *, curb=.3, mat='metal_panel_light', **common)`  
  Penthouse of louvres over a shaft: storm louvres on all four sides between corner posts, flat lid that sticks out.
* `turbine_vent(w=.4, h=.6, *, d=None, mat='galvanized', **common)`  
  Turbine ventilator: a ball of curved vanes on a round neck, turned by the wind.
* `vent_pipe(r=.055, h=.4, *, mat='paint_grey', **common)`  
  Plumbing vent with a lead boot; stands upright on a slope too, its flashing follows the roof.
* `flue(r=.13, h=1.3, *, cap='rain', mat='galvanized', **common)`  
  Flue of a boiler or a water heater: round pipe with a storm collar. cap: 'rain' (cone hat), 'tee' (closed drum) or None.
* `gooseneck(w=.45, d=.9, h=.9, *, round=False, curb=.2, mat='galvanized', **common)`  
  Duct that rises from the roof and bends over so that rain stays out; its screened mouth looks down at the front. round: a pipe instead of a square duct.
* `roof_dormer(w=1.4, h=1.2, *, shape='gable', pitch=None, front='window', wall='paint_white', mat='roof_tile', over=.12, cover=None, rise=None, **common)`  
  Dormer on a slope of tiles, slates or shingles. Its place is the middle of the foot of its front, and it looks down the slope by itself; h: height of the front up to the eave; how far it runs back follows from the slope. shape: gable, hip or shed. front: window, louver or solid. Low and small (shape shed, w 0.8, h 0.3, front louver, wall and mat galvanized) it is one of the vents of an attic. mat: the roofing of the slope.
* `roof_chimney(w=1.0, d=.65, h=1.6, *, pots=1, cap='limestone', mat='brick_red', step=True, **common)`  
  Chimney stack of brick or stone with a corbelled head, a cap and round clay pots. Its foot follows the slope by itself; h is measured where its middle stands.
* `duct_run(path, w=.8, h=.6, *, z=None, round=False, mat='galvanized', flex=False, every=2.6, cap=(True, True), **common)`  
  Air duct along points (x, y) or (x, y, height of its middle), w wide and h high (round: w = diameter), with flanged joints, steel stands and rounded elbows. z: height of the middle where a point gives none (default 0.4 m clear of the roof). mat: galvanized, insulation_white (jacketed) or paint_white. flex: a dark flexible sleeve at its first end.
* `pipe_run(path, r=.09, n=1, *, gap=None, z=.45, mat='insulation_white', every=2.6, valve=False, tail=True, **common)`  
  Pipes along the roof, n side by side: white insulation by default, elbows, blocks or strut stands under them. z: height of their middle. valve: a hand wheel near the start. Points: (x, y) or (x, y, z); a vertical piece is two points above each other.
* `gas_pipe(path, r=.035, *, z=.2, every=2.4, **common)`  
  Yellow gas pipe on rubber blocks, with a shut-off cock at its last point.
* `cable_tray(path, w=.45, *, z=.4, cables=True, every=2.4, **common)`  
  Ladder-type cable tray of galvanised steel on stands, with black cables lying in it.
* `electrical_box(w=.8, d=.3, h=1.5, *, legs=.45, doors=None, mat='paint_grey', **common)`  
  Electrical cabinet on a strut frame: doors, handles, a warning label, conduits down into the roof. Small ones (w = 0.3, h = 1.1, legs = 0.6) are disconnect switches.
* `roof_hatch(w=.9, d=1.1, h=.35, *, rail=False, mat='galvanized', **common)`  
  Roof hatch: insulated kerb, lid with a rounded edge, hold-open arm. rail: yellow safety rail with a gap at the front.
* `dome_skylight(w=1.2, d=1.2, h=.45, *, n=(1, 1), gap=.5, shape='dome', glass='glass_frosted', frame='hvac', **common)`  
  Skylight of plastic or glass on a kerb. shape: 'dome', 'pyramid', 'flat' or 'ridge' (long gable, along x). n: number in a row along x and along y, `gap` apart; w, d = one of them. glass: glass_frosted is greyish like old plastic; paint_white for the white domes, glass_dark for tinted ones.
* `smoke_vent(w=1.25, d=2.5, h=.45, *, mat='galvanized', **common)`  
  Smoke vent: kerb with two lids side by side and a gutter between them.
* `bulkhead(w=3.0, d=4.0, h=2.8, *, mat='stucco_grey', top='roof_membrane', door='F', louver='R', coping='aluminium', **common)`  
  Small house on a roof for a stair or a lift machine: walls, low metal edge, steel door with a lamp on side `door`, louvre on side `louver` (F, B, L, R or None).
* `roof_door(w=.95, h=2.1, *, lamp=True, mat='paint_grey', **common)`  
  Steel door with a frame, a sill and a lamp above it, for the wall of a penthouse: origin in the wall face at the foot of the door, front = -y.
* `caged_ladder(h=4.0, w=.45, *, cage=None, off=.2, above=1.07, mat='galvanized', **common)`  
  Fixed ladder on a wall from z = 0 to h, rails running `above` higher; a cage from 2.2 m on when it is higher than 4 m (cage = True or False decides it). Origin in the wall face, front = -y.
* `crossover(w=.8, d=2.6, h=1.1, *, mat='galvanized', rail='paint_safety_yellow', **common)`  
  Steps over a pipe or a parapet: stairs up and down along y with a grating on top at height h, rails on both sides.
* `walkway(path, w=.76, *, mat='roof_walkpad', **common)`  
  Strip of walkway pads on the membrane along points (x, y); two pads wide with w = 1.52.
* `guard_rail(path, h=1.07, *, mat='paint_safety_yellow', feet=True, closed=False, post=2.4, **common)`  
  Free-standing guard rail along points (x, y): two pipes on posts, each on a heavy round foot.
* `fall_anchor(h=.45, *, w=.3, d=.3, **common)`  
  Anchor post for a safety line: flashed foot, round post, forged ring.
* `lightning_rods(path, h=.35, *, step=6.5, z=.0, closed=False, **common)`  
  Lightning protection: pointed rods every `step` metres along points (x, y) with a bare conductor lying between them. z: height of the surface it runs on (top of a parapet).
* `whip_antenna(h=3.0, *, w=.05, d=.05, foot=True, **common)`  
  Thin white rod aerial on a short steel post.
* `panel_antennas(h=3.0, n=3, *, w=1.6, d=1.6, size=1.4, mat='paint_ivory', **common)`  
  Mobile phone aerials: n tall flat panels round a steel mast on a ballasted frame, with radio boxes behind them.
* `satellite_dish(w=1.8, h=None, *, d=None, up=45.0, mesh=False, mat='paint_ivory', **common)`  
  Satellite dish of diameter w that looks toward -y, `up` degrees above the horizon, on a pipe with a ballasted frame; turn it with rot (toward the south here).
* `roof_camera(h=1.6, *, w=.3, d=.3, **common)`  
  Turning camera dome on an arm at the edge of a roof.
* `davit(h=2.4, d=1.6, *, w=.4, arm=True, mat='paint_safety_yellow', **common)`  
  Davit for window washers: a socket on the roof and, with arm, the mast and the boom that reaches out over the edge toward -y.
* `equipment_screen(path, h=2.4, *, closed=False, mat='louver', z=.25, frame='galvanized', bay=2.4, brace=True, cap='aluminium', **common)`  
  Screen round machines along points (x, y), going counter-clockwise round them so that its good side looks outward: panels of `mat` (louver, metal_ribbed, metal_panel_light...) from z to h, a cap on top, and behind them steel posts with braces down to the roof.
* `platform(w=3.0, d=2.0, h=.6, *, rail=('F', 'B', 'L', 'R'), mat='galvanized', stair=False, **common)`  
  Steel platform with a grating floor at height h on beams and posts. rail: sides that get a guard rail. stair: steps down at the front in the middle.
* `roof_patch(w=2.0, d=1.4, *, mat='roof_membrane', seam=True, **common)`  
  Patch of newer or older roofing, flat on the roof; it takes the roofing under it, a little lighter or darker (or give tint, 128 = as in the table). A dark line of bleeding seam runs round it when near.
* `roof_stain(w=3.0, d=2.0, *, mat='roof_membrane', dark=-95, **common)`  
  Dirt that a pond leaves when it dries: a flat uneven round shape, darker than the roof it lies on (dark: by how much, 128 would be a fifth), with a darker rim.
* `equipment_ghost(w=2.2, d=1.5, h=.16, *, mat='roof_membrane', capped=True, **common)`  
  Trace of a machine that has gone: its kerb covered with a flat lid (capped), or only a square of cleaner roofing with a rim.
* `tank(r=.6, h=1.8, *, lid='dome', stand=.15, mat='paint_ivory', **common)`  
  Upright round tank or drum on a round foot: water, expansion or gas tank. lid: 'dome', 'flat' or 'open' (a round wall round an empty space). A band and a pipe on it when near.
* `sleepers(w=2.0, d=1.6, h=.2, *, n=2, mat='steel_rusty', **common)`  
  Beams left on a roof, or laid for a machine to come: n of them along x.
* `roof_drain(r=.17, *, h=.12, sump=1.1, mat='roof_membrane', **common)`  
  Roof drain: domed strainer in a clamping ring, in the middle of a square of dirtier roofing.
* `scupper(w=.35, h=.2, *, d=.02, lip=True, mat='copper_brown', **common)`  
  Overflow through a parapet: dark opening with a metal lining. Origin at the foot of the opening in the wall face, front = -y; lip: a spout that sticks out.
* `parapet_trim(path, h=.6, *, z=None, thick=.3, closed=True, joint=3.0, coping='aluminium', skirt='roof_membrane', band=.3, cover=False, **common)`  
  Finish of an existing parapet on its roof side. path: the inner foot line of the parapet, (x, y) going counter-clockwise round the roof; h: height of the parapet above the roof. Draws the strip of membrane that is turned up with its metal bar, a darker gutter line at the foot, and the joints of the coping (cover: a whole new coping of width `thick` as well).
* `solar_rows(w=6.8, d=4.4, h=.5, *, rows=None, tilt=10.0, mat='solar_array', **common)`  
  Solar modules in rows along x on low ballasted frames, tilted toward -y. Modules are 1.7 by 1.0 m; rows: how many (default: as many as fit in d).
* `equipment(w, d, h, *, mat='hvac', louvers=True, curb=.15, kind=None, tint=None, **kw)`  
  Machine of measured size, w by d by h, centred on the local origin. It becomes what usually has this size (packaged unit, air handler, condensing unit, cabinet) or `kind` of the catalogue in docs/buildings/ROOFS.md. louvers=False: a plain box on a kerb, for ducts, lids and kerbs.
* `exhaust_fan(r=.35, h=.7, mat='hvac', **kw)`  
  Mushroom fan on a square kerb of half width r; see mushroom_fan().
* `duct(path, w=.6, h=.5, mat='hvac', *, feet=2.4, **kw)`  
  Air duct along 3-D points (its middle line); see duct_run(). feet: distance of its stands, 0 for none.

### Measuring `s = b.survey`

* `local(p)`
* `campus(p)`
* `pick(x=None, y=None, z=None, roof=True)`  
  Mask of points inside the given (low, high) ranges.
* `edge(axis, guess, inside, along, z=None, deep=2.5, beam=.38)`  
  Where a roof ends, to a few centimetres. axis 'x' or 'y': the coordinate that is constant along the edge; guess: its rough value; inside: +1 if the roof lies on the larger side; along: range of the other coordinate. The number of points grows linearly inward; the edge lies `beam` inside the place where that line starts (see BEAM). For a sloping roof read the height of the eave at this corrected line.
* `plane(x, y, z=None)`  
  Robust plane through the roof points in a box. Returns dict(a, b, c: z = a x + b y + c, pitch in degrees, rms, n).
* `snap_outline(ring, search=1.8, min_len=2.0, z=None, square=True)`  
  Move every edge of a rough outline (local frame) onto the edge of the roof in the lidar. Edges are first made parallel to the axes (square=True). Short edges keep the position they had. Returns the new ring.
* `bumps(height, min_h=.45, cell=.6, min_n=4, skip=())`  
  Clusters of roof points standing above the model: rooftop units, vents, ducts. height(x, y) = modelled roof. Returns dicts(x, y, w, d, rot, z0, h).
* `footprint(osm_id)`  
  Outline from data/geo/buildings.json in campus metres. Around the Quad it follows the eaves, not the walls.
* `ground_height(x, y)`  
  Drawn ground at campus points, with its steps.
* `emory_outline(number)`  
  Emory's own outlines by building number, campus metres. A third source, for measuring only; some are shifted by a metre or two.
* `main_angle(ring)`  
  Direction of the walls in degrees, -45..45: the length-weighted mean of all edges modulo 90.
