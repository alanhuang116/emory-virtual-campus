# Rollins School of Public Health: R. Randall (1516), Grace Crum (1518), Claudia Nance (1522)

Three towers round a paved plaza at the north end of the south walk, between Clifton Road (north-east) and the hospital road (south-west). State of 29 December 2026: all three are modelled. This page holds what they share; measures, frames and façades stand in one file per house, and where an older number elsewhere differs, those files are right.

| House | Year | Slug and script | Facts | Top, game height |
|---|---|---|---|---|
| **R. Randall Rollins Building** | 2022 | `randall-rollins`, `centre_randall_rollins.py` | `centre-randall-rollins.md` | eaves 55.2, penthouse 61.4 |
| **Grace Crum Rollins Building** | 1995 | `grace-rollins`, `centre_grace_rollins.py` | `centre-grace-rollins.md` | parapet 51.7 |
| **Claudia Nance Rollins Building** | 2010 | `claudia-rollins`, `centre_claudia_rollins.py` | `centre-claudia-rollins.md` | parapet 51.6, penthouse 61.5 |

They could not look more different. Grace Crum: grey and beige concrete, a slab that stands far out on every floor, twisted fins between them. Claudia Nance: curved, the hollow side to the lawn one sheet of glass over a stone base, tiled roof with deep eaves. R. Randall: white panels and blue-green glass, a tiled roof that floats four metres out, a curved limestone hall towards the plaza, a portal of grey granite and pink marble.

Heights are game heights (NAVD88 minus 280). Coordinates are campus metres, x east, y north; headings are compass degrees of the outside of a door. Marks: [M] measured, [I] inferred; numbers in the table of doors are photographs (`rsph/`).

## What joins them

* **Bridge** between Claudia Nance and Grace Crum, first floor: curved glass front to the south, straight to the north, butterfly roof, three thick and two thin steel columns, blue-grey granite flags with a mauve border below it. People walk under it. It belongs to the script of Claudia Nance [M].
* **Link** between Grace Crum and R. Randall: two storeys of green glass between taupe metal bands, a mint strip with the letters ROLLINS PLAZA, a planted terrace on top. It belongs to the script of R. Randall [M 076].
* **North platform** and wall of split stone on Clifton Road, between Grace Crum and R. Randall: script of R. Randall [M 082].
* The older research buildings to the south-west (O. Wayne Rollins, Biochemistry Connector) and the School of Nursing to the north-west are not part of these models.

## Doors

| Door | Centre (x, y) | Level | Heading | What leads to it |
|---|---|---|---|---|
| **R. Randall, main door** in the portal [M 076] | (99.23, 685.11) | 15.66 | 236.5 | brick, flush |
| R. Randall, hall, single glass doors at both edges of the last two bays [M 085] | (112.84, 670.23), (115.98, 667.73), (118.71, 665.82), (122.12, 663.71) | 15.66 | 220, 217, 213, 210 | brick, flush |
| R. Randall, south-east entrance, sliding doors [M 048] | (144.26, 680.94) | 15.66 | 136.9 | two low steps down from the brick square (15.89), between cheeks of split stone |
| R. Randall, north doors [M 082] | (112.61, 731.64) | 20.72 | 321.2 | platform at 20.70 with stairs to Clifton Road |
| **Grace Crum, front doors** under the link [M 006] | (62.89, 730.34) | 15.08 | 241.4 | concrete, flush |
| Grace Crum, cafe [M] | (49.43, 763.66) | 15.30 | 323.4 | concrete, flush |
| Grace Crum, terrace door beside the cafe [I] | (48.21, 755.01) | 15.08 | 232.4 | concrete, flush |
| Grace Crum, upper doors on Clifton Road [M] | (89.34, 745.44) | 20.40 | 61.4 | level walk from the pavement |
| **Claudia Nance, main entrance** under the bridge [M 002] | (39.47, 731.78) | 15.00 | 105.0 | granite flags, flush |
| Claudia Nance, lobby, towards the lawn [M] | (35.68, 747.64) | 15.00 | 14.0 | concrete, flush |
| Claudia Nance, class rooms, fourth bay [M 010] | (10.89, 764.33) | 15.00 | 37.2 | concrete under the trellis |

**Where a visitor should arrive:** (89.3, 676.0), heading 36, on the south walk. From there one sees the tower of Grace Crum, the link with ROLLINS PLAZA, the portal with its door and the curved hall; two metres further south a tree hides the door. Second choice (136, 664), heading 10: the wall with EMORY ROLLINS SCHOOL OF PUBLIC HEALTH and the south-east entrance.

## Ground

* The plaza lies between 14.7 (west) and 15.7 (portal), the drive at the south corner of Claudia Nance at 13.9, the side of Clifton Road at 19 to 20.6. The lowest storey is buried on that side.
* Wanted from the ground: `.cache/work/centre/{randall,grace,claudia}-rollins_terrain.json` (heights, paving, beds). The lidar of 2018 still shows the house that stood in the place of R. Randall.
* The models draw their own floors at the doors, under the bridge and on the street side. A floor of a model has to end in an **upright** edge: `tools/ground/footprints.py` takes every sloping strip near the ground for a floor and sinks the ground under it.
* The narrow dark line across the plaza is grey stone (`rsph/002`, `rsph2/005`, `rsph2/006`) and belongs to the model of Claudia Nance. The ground still draws red brick under it (`brickRun` in `grace-rollins_terrain.json`); plain concrete is enough there.
* The light concrete band across the brick before the south-east entrance, 7.9 m from the wall and .38 m wide, is real (photograph 048). It also covers the seam between the brick of the model and the brick of the ground.

## Not known

No photograph shows these parts, or only at a slant. They are guesses.

* **R. Randall Rollins Building**
  * The stairs from the north platform to Clifton Road: seven steps are concluded from the sloping cap of the stone wall that hides them.
  * A pair of doors in the lower storey of the link, which the plan of the architects has towards the small paved court; the model keeps the front closed there.
  * The windows towards the narrow court between this house and Grace Crum, and the narrow windows in the notches of the white storeys.
  * The planted slope at the east corner and its nine bushes. Photograph 048 shows that it is planted, not with what.
  * The machines inside the roof screen, and the rooms behind the glass except the hall. The painting in the hall repeats its colours, it is not a copy.
* **Grace Crum Rollins Building**
  * The terrace door beside the cafe, the rooms behind the tall slots of the podium, what the machines inside the oval screen are (their heights and outlines are measured).
  * The street side: the gravel terraces with their kerbs are known from the aerial only, and so is the road side of the south podium. The soil and the bushes beside the walk to the upper doors are made up; the raised bed there has a low wall on the side of the walk in photograph `rsph2/004`, its other sides are concluded.
* **Claudia Nance Rollins Building**
  * The windows of the west block, of the north-west side of the tower and of the last bay of the road side come from one slanting aerial view; how they are divided is a guess.
  * The words over the main entrance cannot be read in any photograph; the name of the house is assumed.
  * The five columns of the bridge stand where five photographs place them, within about .3 m.
  * The oval slatted "pod" in the lobby and the service yard on the hospital road (known from a plan only) are left out.

## Left out on purpose

* Shields and emblems. The names of the houses and of the school are plain letters.
* Free-standing things. What the photographs show is listed with its evidence in `.cache/ref/centre/randall-rollins/props_wanted.json`: lamps, light bollards with a white dish, bicycle racks, bowls with small trees, clipped shrubs, young trees, and the trees of the survey of 2018 that are gone. The two **precast seat walls** along the south walk (`rsph2/008, 009`, both older than R. Randall; .5 m high, a rounded cap .45 m wide on a base that stands back, louvred boxes in the base) belong to the model of R. Randall: they stand where the aerial of 2025 shows their light tops, the east one from (91.2, 680.5) to (76.5, 700.9), the west one from (71.6, 699.4) to (79.2, 688.3), good to .7 m. The solved cameras of the two photographs put them about .8 m further west. The aerial shows another light line further south, from (90.2, 671.5) to (92.2, 668.7) and on to (97.4, 661), and the photographs show the west wall going on to the south: how far is not known, so these parts are left out.
* On Clifton Road: the sign wall with the number 1518 of the photograph of 2010, which is gone in the one of 2022. The two balustrades at the mouth of the walk to the upper doors of Grace Crum are in the model of that house.

## Colours (approximate sRGB, neutral light)

White panels of R. Randall 224 220 212; limestone hall 205 194 176; granite portal 128 128 130; pink marble frame 196 150 130; bronze frames 74 62 54; blue-green glass 70 110 120, enamel strips 150 190 176. Claudia Nance limestone 214 206 190, frames 92 90 88, tile 150 92 72. Grace Crum concrete 178 168 156, slab edges 120 116 112, panels 190 172 158, stone bands 150 144 136.

## Notes on the sources

* Photographs `.cache/ref/centre/rsph/`, `rsph2/`, `rsph3/` with their `sources.txt`; none of them is shipped. The files 002 and 005 of `rsph/` are squeezed: multiply y by 1.5. 047 is stitched from several pictures: use it together with another one, not alone.
* The 2025 aerial leans due east by .35 m per metre of height, confirmed on all three roofs.
* Map check. `data/geo/buildings.json` holds the shape and height of the house that stood in the place of R. Randall. The OSM outline of R. Randall has the right shape but lies 1.04 m too far west and .77 m too far north. Claudia Nance lies 1.2 m too far north in OSM, Grace Crum 5.5 m too far west.
* Speckles on the panes, small dark dots on the sky part of a reflection, are not made by the models: `bMirror()` in `src/world/buildings/glass.glsl.ts` adds a leaf noise that passes the threshold where no tree stands. Every house with large panes has them.
