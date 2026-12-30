# Roofs: what stands on them, and how it gets there

The drone flies 25 to 90 m above the ground and looks at the campus from 20 to 300 m. From there the roof is the largest thing a building shows, and a roof is never empty: rooftop units,
condensers, exhaust fans, ducts, pipes, hatches, skylights, drains, patches. This page is for everybody who puts these things on a building. No script has to be changed for it: one small file per
building, `tools/buildings/roofs/<slug>.json`, names each device and its place, and `Building.save()` puts it on the roof. The rule above all others: **what stands on the roof of the real building
stands on ours, in its place, at its size; and nothing else of any size.** People who work there look down on these roofs from their own windows.

`PY` stands for `.cache/tools/venv/Scripts/python.exe -X utf8`; everything runs from the project root.

* `tools/buildings/kit/roofscape.py` draws the devices (tables at the end of this page; pictures of all: `.cache/roofs/parts/sheet1.jpg` to `sheet4.jpg`, made by `PY tools/buildings/roofparts.py`).
* `tools/buildings/roofmap.py` measures what is really there: photograph, laser points and model in one frame, with a list of everything that sticks out of the roof.
* `tools/buildings/kit/roofjson.py` reads the file, puts the devices down, checks them and complains.
* `tools/buildings/roofview.py` builds the house and shows it from above and from two sides, beside the photograph, before and after.
* `tools/buildings/skyphoto.py` shows the same house in three oblique photographs taken from the air on 16 June 2024 (by Tony Webster, on Wikimedia Commons under the numbers 53816769879, 53839381683 and 54126144753; they lie in `.cache/ref/aerial` and are not published here), beside the model from the very same place and with the sun of that evening (`--hour` for another one): the best judge of facades, of colours and of what a machine is.

Three finished files to learn from: `roofs/math-science.json` (a laboratory: fans, stacks, units, pipes), `roofs/rich.json` (slate, gravel and membrane: few machines, much roofing) and
`roofs/emory-university-hospital.json` (large machines on eleven roofs); and `roofs/g-1385-oxford-road-51289875.json` for an ordinary house of `generate.py`.

## The way to work

```
PY tools/buildings/roofmap.py rich                                   # 1. measure: .cache/roofs/rich/sheet.jpg and things.json, 1 to 10 s
PY tools/buildings/roofmap.py rich --window -20 4 -5 14              # 2. look closer: sheet_window.jpg, the same four pictures of 15 x 10 m
PY tools/buildings/roofmap.py rich --window -20 4 -5 14 --heights    # 3. the heights of the laser there as numbers: this is how a machine is measured (--rot 30 turns the table)
   write tools/buildings/roofs/rich.json                             # 4. every device by hand, each with "seen": how you know
PY tools/buildings/roofview.py rich --build --before                 # 5. builds with and without the file, prints what is wrong, makes .cache/roofs/rich/view.jpg
PY tools/buildings/roofview.py rich --window -20 4 -5 14             # 6. closer; once more with --lod 1, which is the stage a drone sees most of the time
PY tools/buildings/skyphoto.py rich --before                         # 7. .cache/roofs/rich/sky.jpg: oblique photograph, before and now from the same place (--window X0 Y0 X1 Y1 --z 11 for a part, --lod 1)
```

Go round 2 to 6 until photograph and model show the same things in the same places. An ordinary house takes 5 to 10 minutes, a laboratory with forty machines 30. `roofview.py` runs the right
script by itself: `landmarks/<script>.py`, or `generate.py <osm>` for the ordinary houses. If you change the script of the building as well, pass `--before` a copy of the old model instead:
copy `.cache/buildings/<slug>.npz` to `_before-<slug>.npz` first, then `--before _before-<slug>`; `skyphoto.py` takes the same `--before`.

**Several people in one copy** do not disturb each other as long as everybody keeps to the files of his own buildings: `roofs/<slug>.json` and the landmark script. All pictures and lists go into the folder of the building,
the list of buildings is merged, and at most three browsers draw at the same time (the others wait their turn, so a picture may take a little longer; `EMORY_PAGES` in the environment changes the number). Two things are shared by all and changed by nobody on the way: `kit/` with the
tools, and `materials.json`. If a device lacks something, say so in the hand-over instead of changing it. Put `nice -n 15` before every command that builds or draws.

**Do not copy `things.json` into the file.** The list finds nearly everything that is large, but about half of what it names that the model lacks is something else: a branch, a railing, the edge of a parapet, a
step in the roof. It says where to look. What it is, how it is turned, where its fans are and what is too small for the laser, only the pictures tell.

## Reading the pictures

`sheet.jpg` has four parts in one frame, the frame of the script: x to the right along the front, y up the page into the building, a line every 5 m. Buildings larger than 62 m also get `sheet_1.jpg`, `sheet_2.jpg` … of about 50 m each.

| part | what it shows |
| --- | --- |
| photograph 2025 | the aerial photograph of October 2025, 0.3 m per pixel. A small arrow says which way tall things lean, an orange one which way shadows fall. |
| finds | the photograph with frames round everything found. **Red**: the laser saw it and the model has nothing there: put it in. **Green**: the model has something there. **Yellow**: only a spot in the photograph, too small or too new for the laser. **Blue**: the model has it and the laser shows bare roof: take it away, unless the photograph shows it (built after 2018). The thin second frame is where the photograph shows the top of a tall thing. |
| lidar 2018 | every laser point, coloured by its height above the roof of the model: blue is lower, light blue is the roof itself, green +2 m, red +5 m and more. White outlines: devices the model has already. |
| model | the model straight from above, with the sun where it stood for the photograph. |

Things to know about the two sources:

* **Trust the laser for place and height, the photograph for what it is and for what has changed since 2018.** Laser heights are good to 3 cm and places to 0.2 m, but there are only two points
  per square metre and each beam is 0.85 m wide. A unit of 2 m is hit by eight points; a vent of 0.4 m by one or none; points reach 0.4 m beyond the edge of a thing.
* **Size.** The extent of the high points less 0.76 m is the least a thing can measure, its width in the photograph is about 0.3 m more than it measures; the truth lies between the two. Points over 4.0 x 2.9 m and a pale box
  of 3.7 x 2.6 m in the photograph make a unit of 3.4 x 2.3 m. For anything below 1 m take the size that such devices have (tables below), not what you read off.
* **The photograph is not upright.** What stands h metres above the roof appears 0.33 h farther east. The pictures are put right for the height of the roof, not for what stands on it: a cooling tower 6 m high shows its top 2 m
  from where it stands. After that the photograph is still up to 0.5 m off (0.8 m at worst); compare it with the edge of the roof beside the machine.
* **Shadows fall to the north-west and are about as long as the thing is high.** That is the way to measure whatever came after 2018, and to see that a pale spot is a machine and not a patch.
* Dark round spots on a pale box are fans: count them, they give the kind and the orientation. A pale box with one or two fans at one end is a packaged unit; a box all covered with fans is a chiller or a
  dry cooler; a grey cube of 1 m is a condensing unit; a white dot with a shadow is a mushroom fan or a vent; long pale lines are ducts (0.5 m and wider) or insulated pipes.
* Trees over a roof show as red points, and as finds with the remark "green in the photograph". Under them nobody knows; continue what can be seen, sparingly.
* A building newer than the laser survey shows nonsense in the lidar part (`roofs` in `things.json` is then metres off). Then only the photograph counts.
* **Colours.** `--window` prints for every plane of the roof in the window its height, the material the model has, its colour in the photograph (sRGB, put right for the haze) and the three materials that come nearest, each with the
  tint that hits it best. Below half in the sun the number is worth little: look at the oblique photograph. Colour does not tell the texture: a grey of 140 is gravel, cap sheet or old membrane, see *The right roofing*.
* **Eaves, edges and walls in the laser.** High points end 0.45 to 0.5 m beyond the outer edge of an eave and about 0.37 m beyond a parapet (the width of the beam): take that off before you move a roof. The wall under an eave is where the low points end.
* **The photograph shows walls too.** It leans, so walls that look to the west lie open in it, 0.33 m wide for every metre of height: the storeys and window columns of a rear wall that nobody has ever photographed can be read there, to about 0.4 m. For the
  same reason a tall neighbour in the west covers the roof beside it: what one sees there is the neighbour.
* The oblique photographs of `skyphoto.py` are good to 0.3 m and show both sides of a roof edge, the colour in full light, and the walls. Eight buildings are not in them (the three houses of public health, nursing, Clifton Tower, the Waterhub).

`things.json` has the same as numbers, one thing per line: `x y` (middle), `rot w d` (rectangle round it), `h` above the roof, `z` of the roof there, `points`, `sure` (0 to 1), `in_model`, a guess at the `kind`, and in `why` what speaks
against it. `roofs` lists every plane of the roof with `lidar_minus_model`: **more than 0.15 m on a large plane is a mistake in the script of the building; correct it there before you put anything on it**
(a parapet as well: `parapet` against `parapet_lidar`), and with its `colour` in the photograph, the `model_colour`, how much `brighter` it should be, how much of it lies in the sun, and what it `looks_like`.
`only_in_model` lists the devices of the model of which the laser saw nothing.

**How far to trust `sure`**, counted on the finished roofs of 65 houses (4 060 finds, December 2026): of the finds marked 0.9 and more 93 in 100 stand in the models that people made, 78 between 0.6 and 0.9, 60 at 0.5, 24 below 0.3; of all from 0.5 on 76. A box wider
than 0.6 m both ways is nearly always there (89 in 100). A post 0.3 m wide and more than 4 m high is the edge of a wall, and a small thing within 1.5 m of the edge of a roof is a piece of a parapet more often than a vent: `why` says so. The laser is
from 2018 and has two or three points per square metre: three in ten of the things that people placed after the photographs are not in it, because they are too low or newer. Look at every pale spot in the photograph yourself.

## The file

`tools/buildings/roofs/<slug>.json`, one thing per line. A complete example, a row of shops in Emory Village (picture: `.cache/roofs/g-1385-oxford-road-51289875/view.jpg`):

```json
{"note": "Shop row in Emory Village, an ordinary house of generate.py. Places from the lidar of 2018 and the photograph of October 2025; the west edge is hidden under a tree.", "things": [
 {"remove": {"x": 11.1, "y": 23.0}, "seen": "one box for four machines"},
 {"remove": {"x": 4.6, "y": 18.3}, "seen": "plain box"},
 {"kind": "rtu", "x": 9.2, "y": 24.3, "rot": 90, "w": 3.0, "d": 2.1, "h": 1.45, "seen": "tops 1.4 m at x 8.2 to 10.2, y 22.8 to 25.8; white with a shadow at its right"},
 {"kind": "rtu", "x": 12.05, "y": 23.5, "rot": 90, "w": 2.6, "d": 1.7, "h": 1.55, "mat": "hvac_tan", "seen": "tops 1.4 to 1.6 m"},
 {"kind": "condenser", "x": 6.4, "y": 10.5, "w": 1.5, "d": 1.4, "h": 1.0, "seen": "tops 1.0 m"},
 {"kind": "mushroom", "x": 12.35, "y": 28.1, "w": 0.8, "h": 0.8, "up": true, "seen": "white dot with a shadow, came after 2018: kitchen exhaust"},
 {"kind": "gas_pipe", "path": [[7.6, 28.6], [7.6, 21.9], [10.9, 21.9], [10.9, 14.2]], "seen": "typical: feeds the units with gas heat"},
 {"kind": "drain", "x": 8.6, "y": 15.5}, {"kind": "stain", "x": 8.9, "y": 15.9, "w": 3.4, "d": 2.2, "seen": "darker area in the middle of the roof"},
 {"kind": "vent_pipe", "x": 7.6, "y": 13.6, "seen": "white dot"}, {"kind": "vent_pipe", "x": 9.4, "y": 8.2, "seen": "typical"},
 {"kind": "patch", "x": 7.4, "y": 21.2, "w": 1.3, "d": 1.9, "tint": 205, "seen": "lighter patch"}
]}
```

(The file itself has a few units more.) Beside `things` the file may have a `note`, and `"large": true` or `false`, see *Allowances*.

### Every entry

| key | meaning |
| --- | --- |
| `kind` | one of the tables below |
| `x`, `y` | middle of the device in the frame of the script (the numbers of the pictures) |
| `rot` | degrees, counter-clockwise seen from above. At 0 the front of the device looks toward -y and its right end toward +x; at 90 the front looks toward +x, at 180 toward +y, at 270 toward -x |
| `z` | leave it out: the device stands on whatever roof is drawn there, and a kerb on a sloping roof reaches down to it by itself. Give it (height above the datum) only for something that stands on a thing the tool cannot see |
| `up` | lifts it by so many metres on purpose, for a machine on dunnage or on a platform |
| `path` | instead of `x`, `y` for ducts, pipes, trays, rails, screens, walkways, parapets: points `[x, y]`, or `[x, y, height above the roof]` |
| `repeat` | `[n, dx, dy]`: n of them, each farther by dx, dy |
| `seen` | how you know: "tops 1.4 m", "white dot with a shadow", or "typical" for what nobody can see. Write it always; the next person needs it |
| `ok` | the reason why a warning about this thing is no mistake, "stands across the parapet, the laser leaves no doubt". It silences the warnings of this one entry; the build counts them |
| the device's own | `w`, `d`, `h` and the others of the tables. An unknown name stops the build and lists the right ones |
| `tint` | 128 as the material is; 0 a fifth darker, 255 a fifth lighter. Without it every machine gets a slightly different grey |
| `solid`, `shadow`, `far` | `false`: nobody bumps into it / it throws no shadow beyond 40 m / it is not drawn from far. The defaults are right nearly always |
| `lod` | `"near"` or `"mid"` for something that should not reach the farther stages |

**Paths.** Heights along a path are heights **above the roof**, because that is what one knows; `z` of a duct or a pipe is the height of its middle for all points that give none. Two points above each other make a vertical piece:
`[[2, 1, 0.3], [2, 1, 2.6], [6, 1, 2.6]]` rises 2.3 m and then runs along x. If the path should not follow the roof under its first point, `level` gives the height of the surface (above the datum).

### Taking old things away

Many scripts have boxes on their roofs that are wrong or too plain. `{"remove": {"x": 4.6, "y": 18.3}}` takes away the whole device that stands at this point (body, kerb, fans, pipes, collision box and shadow, at every stage). When a point is
not enough: a box `"w", "d", "rot"` or a circle `"r"` round it, only pieces that lie inside completely; `"mat": "hvac"` for one material; `"z": [lo, hi]` for a range of heights. The tool refuses to take away parts of the house itself (nothing
but sky would be under them), and when it finds nothing it lists the nearest pieces with their places. If you work on the script of the building anyway, delete the line there instead.
The old helpers `equipment()`, `exhaust_fan()`, `duct()` still work and draw the new devices, so a box that is right in place and size can stay.

### Pitched roofs

Everything of the tables may stand on a slope; what needs a kerb gets one that reaches down to the slope. Two devices are made for it:

* `dormer`: `x`, `y` is the **middle of the foot of its front**. Without `rot` it looks down the slope, its depth comes from the slope, its roofing from the roof it stands on. `w` and `h` are the size of its front; `shape` gable, hip or shed;
  `front` window, louver or solid. A small one, `{"kind": "dormer", "x": 4, "y": 2.2, "shape": "shed", "w": 0.8, "h": 0.3, "front": "louver", "wall": "galvanized", "mat": "galvanized"}`, is an attic vent. Where the script has a dormer already, leave it alone.
* `chimney`: `h` is measured above the roof where its middle stands; `pots` 0 to 4, `mat` the brick of the house.

Both throw no shadow of their own beyond 40 m unless they are large, and both are cheap enough (70 and 110 triangles) for a house to have all of its own.

### The right roofing

`{"roofing": {"x": -6, "y": 18, "mat": "roof_gravel", "tint": 40}, "seen": "same grey brown as the roof round it"}` gives the roof that lies open to the sky at this point another material, another `tint` or both, at every stage; the membrane that is turned up
at its parapets goes with it. `"all": true` takes every roof of the building that has the same material now. Only the look changes: a roof at the wrong height or of the wrong shape is mended in the script. This is the
change that shows most from the air, so do it first: half of the flat roofs of the campus have the wrong colour. Look at both photographs before you believe a number.

| material | colour as it is (sRGB) | what it is |
| --- | --- | --- |
| `roof_tpo` | 214, near white | new white membrane, seams every 2 to 3 m; clinics, hospital tower, new houses |
| `roof_membrane` | 186, pale grey | white membrane after some years; the most common flat roof here |
| `roof_membrane_grey` | 147, grey | old or grey membrane |
| `roof_capsheet` | 133, grey, mineral grains | rolled bitumen with a granule surface, strips 1 m wide with dark laps; shops, small flat roofs |
| `roof_epdm` | 92, dark grey | black rubber, dusty; plain, with a few seams |
| `roof_gravel` | 148/145/139 | small stones, neutral grey; laboratories and older halls |
| `roof_gravel_tan` | 154/142/127 | the same, warm brownish grey, even; hospital, tower, many roofs of the last thirty years. Tint 0 to 40 for the old ones |
| `roof_gravel_dark` | 108/109/100 | the same, old and grown over with algae |
| `roof_gravel_brown` | 110/100/88 | brown stones, for example the ballast round a roof garden |
| `roof_sedum` | 99/89/64 | low stonecrop of a planted roof, brown-red and green as in autumn and winter |
| `roof_tile`, `_red`, `_wine`, `_blend`, `_pale` | 141/94/80, 131/72/63, 120/62/60, 157/127/122, 162/112/98 | round clay tiles, from brown-red over dark to bleached |
| `roof_tile_flat`, `_flat_pale`, `_flat_brown` | 114/76/72, 150/117/109, 110/83/75 | flat clay tiles |
| `roof_shingle_grey`, `_light`, `_dark`, `_brown`, `_tan` | 112, 148/144/139, 84, 111/102/93, 131/120/109 | asphalt shingles of the small houses |
| `roof_slate`, `roof_slate_mixed`; `roof_metal`, `_dark`, `_red`, `_rose`; `roof_copper` | 110, 108/105/102; 125, 66, 111/83/79, 172/141/139; 136/166/154 | slate; standing seam; green copper |

Machines and what belongs to them: `hvac`, `hvac_tan`, `galvanized`, `steel_rusty`, `metal_ribbed`, `insulation_white` (u along the pipe), `coil` (fins of a condenser), `fan` (uv from −1 to 1: a slowly turning fan), `grating`, `roof_walkpad` (strips to walk on), `paint_safety_yellow`.

`tint` moves each of them by a fifth in brightness at most (0: four fifths, 255: six fifths); if that is not enough, it is another material. On pitched roofs change something only when both photographs agree that it is wrong.

### What the tool says

Errors stop the build: unknown kind or parameter (with the nearest right name), no roof under it, nothing to remove. Warnings do not, but **a finished file has none**, except when you can say why:

* *hangs / sinks … above / into the roof*: a `z` that does not fit. Leave `z` out.
* *lies beyond the edge of the roof*: moved or turned the wrong way; often the 0.33 h of lean has been read off the photograph.
* *stands in … higher than the roof beside it*: in a wall, a parapet, or in an old box that has to be removed first.
* *stands on hvac, the top of an old box*: remove that first; or it is meant (a fan on a unit), then give `z`.
* *stands on glass*, *stands on the ground*, *no wall behind it*, *stand in each other*, *runs through*: as it says.
* *N of them at things of the roof file* after a remark of `--check`: these overlapping or inverted faces come from the devices, not from the house.

## What a real roof looks like

Put down in this order; most of the realism comes from the first two and the last.

1. **The large machines**, each one: place, size, turn, number of fans. Units on one roof are mostly from one maker and stand parallel to the walls, but not all the same size, and rarely in a perfect row.
2. **What joins them.** A machine alone on a bare roof looks like a toy. Packaged units blow straight down and need nothing but a gas pipe, a conduit with a disconnect switch (`electrical`, w 0.3, legs 0.6) and a few walkway pads; air handlers on
   laboratories have ducts and insulated pipes; chillers and cooling towers have pairs of thick white pipes that lead to a wall or into the roof; condensers have their thin line set (drawn with them).
3. **The way up.** Every flat roof above the first floor has one: a `bulkhead` or a door in a penthouse wall, or a `hatch`, or a `ladder` on a wall from the next roof. Pads (`walkway`) run from there to the machines.
4. **Small things** the photograph shows as dots: fans, vents, flues, drains, hatches, skylights. One toilet core under the roof gives one to three `vent_pipe`s and one `mushroom`; kitchens an upblast fan (`"up": true`) over a stain; boilers
   a `flue`; laboratories rows of `stack`s, `blower`s or `plume_fans`.
5. **The roofing.** Drains at the low points (one per 100 to 250 m², or `scupper`s through the parapet), `stain`s where the photograph is darker round them, `patch`es where it shows them, a `ghost` where a machine has gone.
   Two or three such marks on a roof are right; ten make it look ill.

What nobody can see but every such roof has (a gas pipe to gas units, a disconnect switch at a unit, a drain at the low point, a hatch) may be added with `"seen": "typical"`, sparingly and small. **Never invent anything larger than half a
metre.** A roof that is bare in the photograph stays bare: slate, tile and shingle roofs of the old buildings have a few vents, a lightning rod and snow guards, no machines. No names, logos or labels of makers.

## Can one look into the house?

The game draws every face from its front only. Where a look from the air meets the back of a face first (a parapet without an inner side, a wall missing behind a stair head, a step between two roofs that nobody closed)
one looks into the hollow building, or through it at the lawn behind.

```
PY tools/buildings/above.py rich          # marks the faces that are seen from behind; the packer gives them a second side
PY tools/buildings/openings.py rich       # the openings themselves, whole, with their places
```

Both look from 81 directions: sixteen all round at five heights above the horizon, and straight down. The marks heal what is small. An opening of a square metre or more belongs into the model: a second side does not help where the look leaves
the house again on its far side. Run `above.py` once more after the last export, because the packer does not use marks that are older than the building.

## Allowances

Extra triangles that a roof file may cost, printed at every build:

| | near (0 to about 30 m, up to 144 m on the strongest computers) | middle (what a drone sees mostly) | far | shadow |
| --- | --- | --- | --- | --- |
| ordinary building | 6 000 | 900 | 60 | 240 |
| more than 2 200 m² of plan, or `"large": true` | 14 000 | 2 000 | 120 | 600 |

If the middle stage is full, the smallest things are left out there, and the tool says how many. The way back under: fewer pads and rails, `"lod": "near"` for what is smaller than 0.4 m, one long `duct` instead of three.
`"large": true` is for laboratories and the hospital, where the machines are what the roof is about.

What happens by itself: every device has three stages; everything higher than 1 m gets a box that people and the drone bump into; big things are in the shadow proxy, so that they throw a shadow from afar too; ambient occlusion is baked round their feet. For
this the flat roofs of a building that has a file get finer triangles along their parapets and round the machines, which also makes such a roof cleaner in the open and darker at its edges than before. Patches and stains
are cut into the roof itself and can never flicker. Where a script draws its roof higher in the farther stages (a slab at the height of the parapet instead of a roof behind it), the devices are lifted with it.

## Common mistakes

* **Reading places off the photograph for tall things.** Use the laser for everything above 1.5 m; or read the foot, not the top.
* **Width and depth exchanged.** `w` is along the long side, where the doors are; turn the machine with `rot`, do not swap the numbers. The condenser fans of an `rtu` are at its right end; `"flip": true` puts them at the left.
* **Sizes taken from the table of heights as they are.** Take 0.5 to 0.8 m off, and compare with sizes that exist: units of 5 tons 1.9 x 1.2 m, 10 tons 2.25 x 1.5, 20 tons 3.9 x 2.2, 40 tons 6.4 x 2.4 m; a condensing unit 0.9 x 0.9 m.
* **Every small red frame made into a machine.** `why` says "thin and upright", "the edge of something as high or higher": that is a railing, a parapet, the edge of a wall that the model has 0.3 m farther in.
* **Two things in one place**, the old box and the new machine. Look for the warnings, and at the picture *before*.
* **Only looking near.** Look at `--lod 1` too: if something is missing or strange there, that is what the visitor sees.
* **The roof itself forgotten.** The best machines do not help on a roof that has the wrong colour, no parapet, or lies a metre too low. Compare the colour in `view.jpg` and `sky.jpg`; change it with a `roofing` entry.
* **Edges in the wrong colour.** The metal along the edge of a flat roof is white on one house, brown or plain aluminium on the next, sometimes from roof to roof. From the air it is the line that draws the house; look it up for each roof.
* **Machines without anything between them.** Look for the pale lines (ducts, pipes) and the darker strips (pads) in the photograph; they are what makes a roof look used.

## Devices

All sizes in metres. `-` means: chosen by the device from its size. Triangles near / middle / far at the default size; far, only large things have any. In the scripts of buildings the same devices are methods of `Part` with the same
parameters, `with b.at(x, y, z, rot=90) as p: p.rooftop_unit(tons=10)`; where the method has another name than the kind, the table says so.

<!-- devices: written by roofparts.py --table --write -->

### Air and cooling

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `rtu` | Packaged rooftop unit on a kerb: condenser coil and fans at the right end, fresh-air hood at the left end, doors in front. Give tons (3, 5, 7.5, 10, 12.5, 15, 20, 25, 40, 60) or w, d, h. fans: (along w, along d). flip: mirrored, condenser at the left. mat: hvac (grey) or hvac_tan (beige). In scripts: `rooftop_unit()`. | `w` -, `d` -, `h` -, `tons` 7.5, `fans` -, `hood` true, `flip` false, `curb` 0.36, `mat` hvac | 2.25 x 1.5 x 1.5 | 258 / 32 / 0 |
| `ahu` | Large custom air handler built of sections: seams with battens, doors with windows, intake louvres under a hood at the left end, insulated pipes into its front. walk: catwalk of grating with a rail along the front. pipes: how many. flip: intake at the right. In scripts: `air_handler()`. | `w` 7.5, `d` 2.6, `h` 2.9, `sections` -, `curb` 0.35, `hood` true, `walk` false, `pipes` 2, `flip` false, `mat` metal_panel_light | 7.5 x 2.6 x 2.9 | 264 / 64 / 10 |
| `condenser` | Split-system condensing unit: louvred cube with a fan on top (w > 1.5: two fans in a row), on sleepers of height stand, with its two refrigerant lines. Large and flat (w 4.5, d 2.3, h 1.2, fans (4, 2)) it is a dry cooler. | `w` 0.9, `d` 0.9, `h` 1.0, `fans` -, `stand` 0.12, `mat` hvac | 0.9 x 0.9 x 1 | 168 / 10 / 0 |
| `minisplit` | Outdoor unit of a split system that blows forward: flat box with one fan in its front (h > 1.1: two above each other), on two feet. In scripts: `mini_split()`. | `w` 0.95, `d` 0.36, `h` 0.85, `stand` 0.12, `mat` paint_ivory | 0.95 x 0.36 x 0.85 | 58 / 10 / 0 |
| `chiller` | Air-cooled chiller: rows of fans on a deck, slanting coils under it, compressors and a control panel at the left end, on steel dunnage. fans: (along w, along d). | `w` 6.0, `d` 2.25, `h` 2.6, `fans` -, `stand` 0.3, `flip` false, `mat` hvac | 6 x 2.25 x 2.6 | 528 / 48 / 10 |
| `cooling_tower` | Cooling tower: cells side by side along x, each w wide, with louvres in front and behind, basin, fan stack (h reaches its rim), guard rail, ladder at the right end and the warm water pipes on top. stand: height of the steel under it (default a tenth of h). | `w` 3.0, `d` 3.0, `h` 3.2, `mat` hvac, `cells` 1, `stand` -, `rail` true, `ladder` true, `pipes` true | 3 x 3.6 x 4.2 | 448 / 72 / 23 |
| `louver_house` | Penthouse of louvres over a shaft: storm louvres on all four sides between corner posts, flat lid that sticks out. | `w` 2.4, `d` 1.8, `h` 1.5, `curb` 0.3, `mat` metal_panel_light | 2.4 x 1.8 x 1.5 | 72 / 18 / 0 |
| `relief_vent` | Gravity ventilator: low square or long hood with louvred sides and a shallow hipped cap, for relief and intake air. | `w` 1.2, `d` 1.2, `h` 0.8, `curb` 0.25, `mat` hvac | 1.2 x 1.2 x 0.8 | 36 / 26 / 0 |
| `turbine` | Turbine ventilator: a ball of curved vanes on a round neck, turned by the wind. In scripts: `turbine_vent()`. | `w` 0.4, `h` 0.6, `d` -, `mat` galvanized | 0.4 x 0.4 x 0.6 | 128 / 28 / 0 |

### Exhaust and vents

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `plume_fans` | Laboratory exhaust: a row of n fans on one shared plenum, each with a nozzle and a bell-mouthed wind band that throws the plume high. h: to the rim of the wind bands. In scripts: `lab_exhaust()`. | `n` 3, `w` -, `d` 1.9, `h` 5.0, `pitch` 1.8, `plenum` -, `r` -, `band` paint_white, `mat` hvac | 5.4 x 1.9 x 5 | 692 / 130 / 20 |
| `stack` | Tall thin exhaust stack with bolted flanges, a nozzle at its mouth and guy wires. base: height of a square box (fan or damper) it stands on. In scripts: `exhaust_stack()`. | `r` 0.2, `h` 4.5, `guys` 3, `cone` true, `base` -, `mat` galvanized | 0.4 x 0.4 x 4.5 | 166 / 23 / 0 |
| `blower` | Centrifugal exhaust fan (utility set): snail-shaped housing blowing up at its right side, motor under a cover at the front, round inlet behind, on a steel frame. | `w` 1.7, `d` 1.2, `h` 1.7, `stand` 0.25, `flip` false, `mat` hvac | 1.7 x 1.2 x 1.7 | 192 / 50 / 0 |
| `mushroom` | Roof exhaust fan with a spun aluminium hood on a square kerb, w = diameter of the hood. up: blows upward through an open drum with a screen (kitchens) instead of down under the hood. In scripts: `mushroom_fan()`. | `w` 0.75, `h` 0.7, `d` -, `up` false, `curb` 0.3, `mat` galvanized | 0.75 x 0.75 x 0.7 | 98 / 24 / 0 |
| `flue` | Flue of a boiler or a water heater: round pipe with a storm collar. cap: 'rain' (cone hat), 'tee' (closed drum) or None. | `r` 0.13, `h` 1.3, `cap` rain, `mat` galvanized | 0.35 x 0.35 x 1.3 | 122 / 22 / 0 |
| `gooseneck` | Duct that rises from the roof and bends over so that rain stays out; its screened mouth looks down at the front. round: a pipe instead of a square duct. | `w` 0.45, `d` 0.9, `h` 0.9, `round` false, `curb` 0.2, `mat` galvanized | 0.45 x 0.9 x 0.9 | 76 / 34 / 0 |
| `vent_pipe` | Plumbing vent with a lead boot; stands upright on a slope too, its flashing follows the roof. | `r` 0.055, `h` 0.4, `mat` paint_grey | 0.11 x 0.11 x 0.4 | 40 / 10 / 0 |
| `chimney` | Chimney stack of brick or stone with a corbelled head, a cap and round clay pots. Its foot follows the slope by itself; h is measured where its middle stands. In scripts: `roof_chimney()`. | `w` 1.0, `d` 0.65, `h` 1.6, `pots` 1, `cap` limestone, `mat` brick_red, `step` true | 1 x 0.65 x 1.6 | 110 / 31 / 0 |

### Ducts, pipes, electricity, tanks

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `duct` | Air duct along points (x, y) or (x, y, height of its middle), w wide and h high (round: w = diameter), with flanged joints, steel stands and rounded elbows. z: height of the middle where a point gives none (default 0.4 m clear of the roof). mat: galvanized, insulation_white (jacketed) or paint_white. flex: a dark flexible sleeve at its first end. In scripts: `duct_run()`. | `path`, `w` 0.8, `h` 0.6, `z` -, `round` false, `mat` galvanized, `flex` false, `every` 2.6, `cap` [True, True] | along a path | 116 / 24 / 0 |
| `pipes` | Pipes along the roof, n side by side: white insulation by default, elbows, blocks or strut stands under them. z: height of their middle. valve: a hand wheel near the start. Points: (x, y) or (x, y, z); a vertical piece is two points above each other. In scripts: `pipe_run()`. | `path`, `r` 0.09, `n` 1, `gap` -, `z` 0.45, `mat` insulation_white, `every` 2.6, `valve` false, `tail` true | along a path | 124 / 8 / 0 |
| `gas_pipe` | Yellow gas pipe on rubber blocks, with a shut-off cock at its last point. | `path`, `r` 0.035, `z` 0.2, `every` 2.4 | along a path | 84 / 6 / 0 |
| `cable_tray` | Ladder-type cable tray of galvanised steel on stands, with black cables lying in it. | `path`, `w` 0.45, `z` 0.4, `cables` true, `every` 2.4 | along a path | 98 / 8 / 0 |
| `electrical` | Electrical cabinet on a strut frame: doors, handles, a warning label, conduits down into the roof. Small ones (w = 0.3, h = 1.1, legs = 0.6) are disconnect switches. In scripts: `electrical_box()`. | `w` 0.8, `d` 0.3, `h` 1.5, `legs` 0.45, `doors` -, `mat` paint_grey | 0.8 x 0.3 x 1.5 | 54 / 10 / 0 |
| `tank` | Upright round tank or drum on a round foot: water, expansion or gas tank. lid: 'dome', 'flat' or 'open' (a round wall round an empty space). A band and a pipe on it when near. | `r` 0.6, `h` 1.8, `lid` dome, `stand` 0.15, `mat` paint_ivory | 1.2 x 1.2 x 1.8 | 212 / 80 / 0 |

### Ways up and about

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `bulkhead` | Small house on a roof for a stair or a lift machine: walls, low metal edge, steel door with a lamp on side `door`, louvre on side `louver` (F, B, L, R or None). | `w` 3.0, `d` 4.0, `h` 2.8, `mat` stucco_grey, `top` roof_membrane, `door` F, `louver` R, `coping` aluminium | 3 x 4 x 2.8 | 112 / 22 / 10 |
| `roof_door` | Steel door with a frame, a sill and a lamp above it, for the wall of a penthouse: origin in the wall face at the foot of the door, front = -y. | `w` 0.95, `h` 2.1, `lamp` true, `mat` paint_grey | 1 x 0.1 x 2.2 | 42 / 2 / 0 |
| `hatch` | Roof hatch: insulated kerb, lid with a rounded edge, hold-open arm. rail: yellow safety rail with a gap at the front. In scripts: `roof_hatch()`. | `w` 0.9, `d` 1.1, `h` 0.35, `rail` false, `mat` galvanized | 0.9 x 1.1 x 0.35 | 40 / 10 / 0 |
| `ladder` | Fixed ladder on a wall from z = 0 to h, rails running `above` higher; a cage from 2.2 m on when it is higher than 4 m (cage = True or False decides it). Origin in the wall face, front = -y. In scripts: `caged_ladder()`. | `h` 4.0, `w` 0.45, `cage` -, `off` 0.2, `above` 1.07, `mat` galvanized | 0.45 x 0.75 x 4 | 108 / 12 / 0 |
| `crossover` | Steps over a pipe or a parapet: stairs up and down along y with a grating on top at height h, rails on both sides. | `w` 0.8, `d` 2.6, `h` 1.1, `mat` galvanized, `rail` paint_safety_yellow | 0.8 x 2.6 x 1.1 | 208 / 50 / 0 |
| `walkway` | Strip of walkway pads on the membrane along points (x, y); two pads wide with w = 1.52. | `path`, `w` 0.76, `mat` roof_walkpad | along a path | 6 / 2 / 0 |
| `guard_rail` | Free-standing guard rail along points (x, y): two pipes on posts, each on a heavy round foot. | `path`, `h` 1.07, `mat` paint_safety_yellow, `feet` true, `closed` false, `post` 2.4 | along a path | 102 / 4 / 0 |
| `platform` | Steel platform with a grating floor at height h on beams and posts. rail: sides that get a guard rail. stair: steps down at the front in the middle. | `w` 3.0, `d` 2.0, `h` 0.6, `rail` [F, B, L, R], `mat` galvanized, `stair` false | 3 x 2 x 0.6 | 152 / 26 / 0 |
| `davit` | Davit for window washers: a socket on the roof and, with arm, the mast and the boom that reaches out over the edge toward -y. | `h` 2.4, `d` 1.6, `w` 0.4, `arm` true, `mat` paint_safety_yellow | 0.4 x 1.6 x 2.4 | 66 / 36 / 0 |
| `anchor` | Anchor post for a safety line: flashed foot, round post, forged ring. In scripts: `fall_anchor()`. | `h` 0.45, `w` 0.3, `d` 0.3 | 0.3 x 0.3 x 0.45 | 59 / 6 / 0 |

### Light, smoke, sun

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `skylight` | Skylight of plastic or glass on a kerb. shape: 'dome', 'pyramid', 'flat' or 'ridge' (long gable, along x). n: number in a row along x and along y, `gap` apart; w, d = one of them. glass: glass_frosted is greyish like old plastic; paint_white for the white domes, glass_dark for tinted ones. In scripts: `dome_skylight()`. | `w` 1.2, `d` 1.2, `h` 0.45, `n` [1, 1], `gap` 0.5, `shape` dome, `glass` glass_frosted, `frame` hvac | 1.2 x 1.2 x 0.45 | 52 / 12 / 0 |
| `dormer` | Dormer on a slope of tiles, slates or shingles. Its place is the middle of the foot of its front, and it looks down the slope by itself; h: height of the front up to the eave; how far it runs back follows from the slope. shape: gable, hip or shed. front: window, louver or solid. Low and small (shape shed, w 0.8, h 0.3, front louver, wall and mat galvanized) it is one of the vents of an attic. mat: the roofing of the slope. In scripts: `roof_dormer()`. | `w` 1.4, `h` 1.2, `shape` gable, `pitch` -, `front` window, `wall` paint_white, `mat` roof_tile, `over` 0.12, `cover` -, `rise` - | 1.4 x 3 x 1.6 | 71 / 11 / 0 |
| `smoke_vent` | Smoke vent: kerb with two lids side by side and a gutter between them. | `w` 1.25, `d` 2.5, `h` 0.45, `mat` galvanized | 1.25 x 2.5 x 0.45 | 76 / 12 / 0 |
| `solar` | Solar modules in rows along x on low ballasted frames, tilted toward -y. Modules are 1.7 by 1.0 m; rows: how many (default: as many as fit in d). In scripts: `solar_rows()`. | `w` 6.8, `d` 4.4, `h` 0.5, `rows` -, `tilt` 10.0, `mat` solar_array | 6.8 x 4.4 x 0.5 | 36 / 12 / 0 |

### Masts and aerials

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `antennas` | Mobile phone aerials: n tall flat panels round a steel mast on a ballasted frame, with radio boxes behind them. In scripts: `panel_antennas()`. | `h` 3.0, `n` 3, `w` 1.6, `d` 1.6, `size` 1.4, `mat` paint_ivory | 1.6 x 1.6 x 3 | 178 / 54 / 0 |
| `dish` | Satellite dish of diameter w that looks toward -y, `up` degrees above the horizon, on a pipe with a ballasted frame; turn it with rot (toward the south here). In scripts: `satellite_dish()`. | `w` 1.8, `h` -, `d` -, `up` 45.0, `mesh` false, `mat` paint_ivory | 1.8 x 1.8 x 2 | 158 / 22 / 0 |
| `whip` | Thin white rod aerial on a short steel post. In scripts: `whip_antenna()`. | `h` 3.0, `w` 0.05, `d` 0.05, `foot` true | 0.06 x 0.06 x 3 | 35 / 6 / 0 |
| `roof_camera` | Turning camera dome on an arm at the edge of a roof. | `h` 1.6, `w` 0.3, `d` 0.3 | 0.3 x 0.3 x 1.6 | 80 / 6 / 0 |
| `lightning` | Lightning protection: pointed rods every `step` metres along points (x, y) with a bare conductor lying between them. z: height of the surface it runs on (top of a parapet). In scripts: `lightning_rods()`. | `path`, `h` 0.35, `step` 6.5, `z` 0.0, `closed` false | along a path | 46 / 0 / 0 |

### Screens and edges

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `screen` | Screen round machines along points (x, y), going counter-clockwise round them so that its good side looks outward: panels of `mat` (louver, metal_ribbed, metal_panel_light...) from z to h, a cap on top, and behind them steel posts with braces down to the roof. In scripts: `equipment_screen()`. | `path`, `h` 2.4, `closed` false, `mat` louver, `z` 0.25, `frame` galvanized, `bay` 2.4, `brace` true, `cap` aluminium | along a path | 68 / 10 / 0 |
| `parapet` | Finish of an existing parapet on its roof side. path: the inner foot line of the parapet, (x, y) going counter-clockwise round the roof; h: height of the parapet above the roof. Draws the strip of membrane that is turned up with its metal bar, a darker gutter line at the foot, and the joints of the coping (cover: a whole new coping of width `thick` as well). In scripts: `parapet_trim()`. | `path`, `h` 0.6, `z` -, `thick` 0.3, `closed` true, `joint` 3.0, `coping` aluminium, `skirt` roof_membrane, `band` 0.3, `cover` false | along a path | 10 / 2 / 0 |
| `scupper` | Overflow through a parapet: dark opening with a metal lining. Origin at the foot of the opening in the wall face, front = -y; lip: a spout that sticks out. | `w` 0.35, `h` 0.2, `d` 0.02, `lip` true, `mat` copper_brown | 0.35 x 0.3 x 0.25 | 22 / 2 / 0 |

### The roofing itself

| kind | what it is | parameters and their defaults | w x d x h | triangles |
| --- | --- | --- | --- | --- |
| `patch` | Patch of newer or older roofing, flat on the roof; it takes the roofing under it, a little lighter or darker (or give tint, 128 = as in the table). A dark line of bleeding seam runs round it when near. In scripts: `roof_patch()`. | `w` 2.0, `d` 1.4, `mat` roof_membrane, `seam` true | 2 x 1.4 x 0.02 | 10 / 2 / 0 |
| `stain` | Dirt that a pond leaves when it dries: a flat uneven round shape, darker than the roof it lies on (dark: by how much, 128 would be a fifth), with a darker rim. In scripts: `roof_stain()`. | `w` 3.0, `d` 2.0, `mat` roof_membrane, `dark` -95 | 3 x 2 x 0.02 | 31 / 6 / 0 |
| `ghost` | Trace of a machine that has gone: its kerb covered with a flat lid (capped), or only a square of cleaner roofing with a rim. In scripts: `equipment_ghost()`. | `w` 2.2, `d` 1.5, `h` 0.16, `mat` roof_membrane, `capped` true | 2.2 x 1.5 x 0.16 | 20 / 10 / 0 |
| `drain` | Roof drain: domed strainer in a clamping ring, in the middle of a square of dirtier roofing. In scripts: `roof_drain()`. | `r` 0.17, `h` 0.12, `sump` 1.1, `mat` roof_membrane | 0.4 x 0.4 x 0.12 | 92 / 0 / 0 |
| `sleepers` | Beams left on a roof, or laid for a machine to come: n of them along x. | `w` 2.0, `d` 1.6, `h` 0.2, `n` 2, `mat` steel_rusty | 2 x 1.6 x 0.2 | 20 / 20 / 0 |

<!-- end of devices -->
