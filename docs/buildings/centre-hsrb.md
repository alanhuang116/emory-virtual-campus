# Health Sciences Research Building I (3232), II (3238) and Brumley Bridge

A family of three on Haygood Drive: white veined marble in courses of 0.61 m with single grey blocks strewn over it, glazed top storeys set back under thin wide roofs that end in metal blades, timber soffits, red boxes for the machines. **HSRB I** (ZGF with Stanley Beaman & Sears, contractor Brasfield & Gorrie, 2013) is a low zigzag of two wings, four storeys and one below ground; marble, pink marble and granite came from Portugal, the red boxes are hung with flat Ludowici **clay tiles**. **HSRB II** (HOK, contractor JE Dunn, 2023) is seven storeys high in the west and six in the east, two wings with an atrium between them that opens to a garden court in the south-east. **Brumley Bridge** carries two storeys across the road to the Children's Center.

Models: `tools/buildings/landmarks/centre_hsrb_1.py` (slug `hsrb-1`, ways 167773028 and 167773027, with the bridge, the café and the loading yard) and `centre_hsrb_2.py` (slug `hsrb-2`, way 1268449466, with the glazed hall between the houses, the stairs to the road, the court and the garden stairs); common parts in `_hsrb_parts.py`. Triangles (LOD0/1/2, shadow proxy, collision): HSRB I 50 003 / 9 164 / 1 665, 390, 504; HSRB II 59 995 / 9 262 / 1 962, 353, 1 429. State of 29 December 2026: HSRB I 11:19, HSRB II 12:28.

Marks: [M] measured, [S] seen, [G] guess (every guess is also a `b.note` in the scripts). Heights are game heights (NAVD88 minus 280 m).

## Frame and how it was measured

Both houses use one frame: origin campus (552.72, 395.20), x along Haygood Drive to the **south-east**, y away from the road to the **north-east**.
campus = (552.72 + 0.80696 x + 0.59061 y, 395.20 − 0.59061 x + 0.80696 y). The road front looks to −y, the court of HSRB II to +x.

* HSRB I: sixteen photographs solved together and tied to the lidar of 2018 (`tools/buildings/poses/hsrb-1.json`, 0.1 to 2 px). Roof against the lidar 0.16 m, outline 0.15 m (medians).
* HSRB II is younger than the lidar. Six photographs (`poses/hsrb-2.json`, 0.2 to 3 px) and the two aerials of 16 June 2024, tied to the measured kerbs of Haygood Drive and to HSRB I. Heights agree within 0.1 m between the photographs, because the design grid shows up in all of them: **storeys of 14 feet (4.267 m), courses of 2 feet (0.6096 m), axes of 10 feet on the road side, 10½ feet in the north wing and in HSRB I, 25 feet in the west wing of HSRB I, risers of 6 inches**.
* Least certain [M ±0.8 m]: the west corner of HSRB II. Photographs ceext and 046 put it about 1 m further back and east than it is modelled, enr3 1 m towards the road, the aerials 0.5 to 0.85 m the other way. Depth of portal, glazed hall and marble tower: ±0.5 to 1 m.

## HSRB II

Floors 20.80 (L1), 25.07, 29.33, 33.60, 37.87, 42.13; the storey below L1 opens to the west and north (13.3).

| Part | Plan (x, y) | Heights |
|---|---|---|
| Road front | 81.4 m: straight 30.4 m, arc of 52.3 m radius, straight 34.4 m; west corner (−79.0, 12.9), east corner (0.56, 0.82) | marble 23.6 to 42.75 |
| West end | (−79.0, 12.9) to (−72.1, 35.35), then a recess with the stair hall | as the front |
| North wing | north face from (4.0, 68.2) to (−23.7, 66.7), balconies on an arc of 56.7 m radius to (−44.8, 61.4), marble to (−65.5, 51.6) | |
| Top storey | glass 0.6 m behind the marble, deep fins on every axis | 42.75 to 45.45 |
| Eaves | reach 3.07 m, blades on brackets | timber soffit 45.45, thin edge above it |
| Roof | deck 46.95, parapet 48.88 | southern red box 54.47, small one 57.0, northern box 53.99, its screen 54.4 |
| Marble stair tower | x −0.92…4.4, y 14.25…25.1 | 50.86 |
| Skylight | leaf shape 21 × 9 m over the atrium, leaning to the north-west | plane 55.1 + 0.1665 (x + 23.7) − 0.2685 (y − 30.8) |
| Glazed hall to HSRB I | x 4.4…17.4, y 23.5…28.4 | 38.48 |
| Portal of pink marble before it | x 6.95…14.95, y 20.4…23.5, piers 0.5 m | beam 28.6 to 29.4 |

* **Windows** [M]: sills 25.68, 29.95, 34.21, 38.48, singles 1.46 × 2.44 m, 0.42 m deep, the uppermost 0.55 m a closed enamelled field that hides the ceiling. Pairs and groups of four or five stand in one sunk frame of smooth marble over all four storeys, with closed fields at every floor and ceiling. Positions along the front (u from the west corner) are in `road_wing`.
* **Band of glass** under the marble 20.72 to 23.6, 0.4 m back; closed green fields before walls (`FIELDS`), which of its rooms are lit in the evening (`ROOMS`) from photograph 046.
* **Foot** [M 037, ceext]: pale coursed stone, top 20.36, coping 20.70, foot at the ground, that is 13.0 in the west; one bay (u 17…24) where closed green fields reach down to 14.55, dark after dusk [M 046]. In the north and north-west a podium of dark granite, top 21.4.
* **Atrium** [M 026, 027]: glass from (−5.44, 28.27) to (−13.31, 43.49), 17.1 m, 7 × 7 panes, bars at 23.5, 26.55, 29.65, 32.8, 35.9, 39.0, 42.15, 45.29; low windows in a white wall beneath; white canopy of fifteen slanting blades at 45.25 to 45.5. Behind it five storeys of white balconies round a leaf-shaped well, a white stair shaft with dark tongues, a planted wall, a timber ceiling [M from one night photograph, 0.7 m]; furniture and doors free [G].
* **North side**: granite podium, doors and louvres known from a design view only [G].

### Outside

* **Stairs to the road** [M, 0.02 to 0.5 m]: 32 risers of 6 inches in seven flights that turn from 35° to square. Foot 15.43 at (1, −13), landings 16.19, 16.95 (with bicycle rings), 17.56, 18.32, 19.39 to 19.46, 19.77 to 19.80, 20.41; forecourt rising to 20.80 at the portal.
* Two ramps with steel rails: west from 16.95 to 18.32 in a loop (6.6 %), east from 18.32 to 19.44 (one in twelve, then half). Two walks without rails, under 5 %, go round the last two flights [aerials, OpenStreetMap]. Four beds of mulch lie in the turns of the ramps, at campus (550.4, 389.7), (563.0, 386.5), (561.7, 395.7) and (570.7, 396.5) [ceext, aerial of October 2025].
* **Court** 20.80, falling 0.8 % beyond (0.5 x + 0.87 y = 36): pale concrete, four mulched beds, a curved seat wall, tables [M]. **Garden stairs** down to Andrews Circle: 6 + 8 + 6 + 5 risers, 16.72 to 20.54, across the arms of a looping walk. Places from the aerials, heights derived from the two ends: walks at one in twenty [G ±0.2 m].
* **East of the court** [M, both aerials and 027, ±0.5 m]: a walk of pale concrete, 3 to 5 m wide, runs round a big bed of 150 m² with day lilies and five young trees; mulch and more lilies along its outer edge, tables on it. This part belongs to the ground of the game, not to the model, whose paving runs out to it in a slope of half a metre.
* **West and north side** [M, both aerials of June 2024, ±0.3 m]: a footway of pale concrete, 2.45 m wide, along Andrews Circle, another of 2.05 m down the west side to a loop round an oval bed (6 × 15 m) before the west plaza; planted strips of 3 to 8 m between footway and wall; a pad of concrete before each of the two service doors. The west arm of Andrews Circle, which the lidar still has, is gone: young trees stand in mulch there. Autumn 2023 (enr3) is a little older than this: no loop, no footway on the west side, only a pale strip 0.9 m wide along the foot of the wall.
* **West corner** [M, aerial of October 2025, ±0.4 m]: a small plaza of pale concrete, red brick only in the strip of 4 m before the wall and the west porch, and in one narrow band across the walk; the last 4.5 m before the porch are a ramp of the same brick, 7 %, which belongs to the model [slope G]; a bed with evergreens between plaza and pavement; south of it a curved walk of pale concrete, 1.6 to 2.2 m wide, from the pavement at (487, 433) to the walk before the house at (505, 432). That walk has a band of red brick, 0.3 to 1.6 m wide, along its outer side from (507.5, 430) to (519.5, 409). The band and the paving before the porch are there in enr3 (autumn 2023) already. In October 2025 the band has the colour of the brick plazas of the campus (red 197, green 173, blue 165; the plazas 183 to 191, 165 to 173, 157 to 168; the concrete beside it 229, 234, 233). The plaza lies in the shade there; brick and concrete were told apart by the ratio of red to blue.
* **Below Brumley Bridge** [S 046, ceext; aerial of October 2025]: mulch from the pavement up to the wall, one narrow walk through it. In 2013 (bg1, bg6, cdm1) it was grass. Never a broad pavement.
* **Terrace** in the north 20.80 behind a granite wall, top 21.25, 4 to 6 m above the road.

### Doors

Campus coordinates of the middle of the opening; the direction is the compass bearing one looks to when coming out.

| Door | Campus | Looks to | Level | From |
|---|---|---|---|---|
| **Portal on the road, main entrance**, two doors | (574.8, 408.2) | 216° | 20.80 | stairs or ramps from the pavement (15.4) |
| Same hall, court side, two doors | (577.6, 412.1) | 36° | 20.80 | court |
| Atrium | (572.7, 439.8), (577.5, 439.8) | 179° | 20.80 | court |
| North wing, east end | (592.6, 444.3) | 114° | 20.64 | court |
| West porch beside the letters | (501.0, 448.8) | 234° | 13.21 | pale walk and plaza from the pavement (11.8), brick before the wall |
| Service, north side | (531.4, 476.3), wide one (556.3, 471.4) | 11° | 14.50, 15.20 | Andrews Circle |

**Where one sees best which houses these are**: on the south pavement of Haygood Drive at (534.3, 356.4), looking to 27°: the marble front of HSRB II with the red box over it on the left, portal and glazed hall in the middle, HSRB I with the bridge on the right. The game uses this one. Second choice, in the garden court: (604.5, 433.5), looking to 272°: atrium with its balconies in the middle, glazed hall on the left, north wing on the right. (An earlier choice, (613.1, 416.7), now has a tree before it.)

## HSRB I

Floors 20.80, 25.07, 29.33, 33.60; yard 14.2 to 14.9.

| Part | Plan (x, y) | Heights |
|---|---|---|
| West wing, walls | 20.51…34.80, −7.89…31.21 | marble 21.30 to 34.23, parapet 39.75 |
| Its eaves | 18.02…37.29, −10.34…33.78 | tip 37.56, soffit 36.95 |
| Lift tower at the bridge | 34.28…38.91, −7.56…0.40 | 41.96 |
| Glazed link | 34.80…46.19, 23.02…27.0 | 38.49 |
| Stair tower in the corner of the court | 46.19…59.27, 18.26…28.14 | 41.90 |
| East wing, walls | west side x 49.90 (53.82 south of the tower), east side x 81.81, 85.14 and 77.85, y −7.91…87.85 | as the west wing |
| Its eaves | 51.36…87.24, from y −10.38; reach 2.47, blade 0.64 | tip 37.41, soffit 36.80 |
| Red boxes, solar panels on them | both sides of the well x 55.06…72.76, y 35.4…59.4 | 44.72 |
| Glazed stair hall in the south front | 57.79…71.10, y −7.91 | glass 20.64 to 36.79, sun shelves at 24.95, 29.20, 33.50 |
| North end: glass, grey-brown metal box over it | 57.08…70.89, to y 89.47 | glass to 36.9, box 41.97 |
| Café | 17.30…34.34, to y 41.21 | beam 24.90 to 25.62 |
| Entrance on the east side, porch | y 22.36…27.51 at x 85.14 | 20.80 to 23.87 |

* Windows on axes of 3.20 m in the east wing (sills 25.70 and 29.97, 1.46 × 2.44 m), in pairs on axes of 25 feet in the west wing; frames of pale grey metal, in the shade as light as the marble, in the sun about half as light [M tk5, 011, bg6]; a thin string course at 23.87; foot of brownish-pink stone up to 21.30.
* The red walls: flat clay tiles about 0.28 m wide in courses of about 0.34 m, a red metal fin every 6.4 m [M tk5, tk7].
* **Brumley Bridge** [M]: x 24.20…35.35, y −8.7…−58.9 (173 feet with its piers), deck 37.7, underside an arc of 133.4 m radius with its crown at 27.3, clad in boards of brown satin metal 0.465 m wide. The shield on the middle windows is left out.
* **Loading yard**: floor 14.84 falling 2.8 % to the south-east [M lidar]; south wall top 19.34 at y 70.25, west wall 18.79 at x 31.25, then a curved retaining wall along the service drive to (618.6, 461.0) campus [aerials of June 2024, but misread: it stands too far out, see "Known differences"; in 2018 the drive still ran 8 m further south]. In the north the floor meets the drive up to x 39, east of that a low wall holds the lawn, which lies up to a metre higher [G]. Two rolling doors, sill 14.25. A shaft under a grating at 19.42 before the north end [S bg4].
  The yard is a pit in the ground (14.4). The game draws an upright face of its own along the rim of a pit, so the walls stand 9 cm in front of that rim, and their feet have a fixed height: the ground behind them is four metres higher than the floor.
* Machines in the roof well: outlines from the aerials, height 44.6 from the lidar. The white dome at (53.1, 80.0) is younger than 2018, its height a guess.
* **Round the house** [S 001, 010, tk4, tk5, tk7, bg1, bg6; M vertical aerial]: no paving along the walls. In the south mulch from the bridge to the entrance walk, up to 4 m deep, with an evergreen hedge before the glazed stair hall, low shrubs west of it and red-leaved ones at the corner; lawn from there to the pavement. In the east mulch and shrubs between wall and walk, a pad for bicycles south of the side door. Before the wall with the name a narrow strip of mulch, then lawn.
* Doors (campus; the bearing one looks to when coming out): **main entrance (634.8, 366.3), 126°**, at 20.80; side door (646.4, 391.3), 126°, at 20.80; café (598.7, 412.0), 36°, at 20.78; steel doors at the foot of the west wing (566.1, 375.6) and of the bridge pier (578.1, 367.2), both 216°, at 17.95; rolling doors of the yard, 306°, at 14.25.

## Glass and night

* Glass of HSRB II in the photographs: a green solar glass, dark or blue seen straight on (037), bright mint at a slant (ceext). `glass_petrol` in the marble and `glass_curtain` below it are the nearest in the kit: a little too green straight on, too dark at a slant. Closed fields are enamel of a dark green behind the same glass; bars in the band are charcoal.
* In every night photograph (bg1, cdm1, 033, 026, 046) the rooms shine **golden**. So every window names its room: `behind()` in `_hsrb_parts.py` holds numbers which the dice of the window shader (`bInside` in `src/world/buildings/glass.glsl.ts`) turn into rooms with golden lamps that burn all night, laboratories with such lamps behind the clearer glass of the ground floor, or dark offices. Whoever changes those dice has to search these numbers again. Dark windows stand where 046, bg1 and cdm1 show them, elsewhere by chance (15 to 20 %).
* Marks for the light on the ground: portal, entrances, both glass halls, atrium.

## Shadow proxies and collision

* Beyond 42 m, and on the shadow map of the whole campus, the game does not draw the shadow of the model but of its proxy. The eaves are in it as thin sheets, 0.45 m farther out and 0.10 m lower than they are (`eave_shade()`): `bSunShadow` in `src/world/buildings/material.ts` lifts every point 0.55 m off its wall before it asks for the sun, and with this shift the shade on a wall ends where it ends near by. Tested with eight positions of the sun: difference 0.01 to 0.02 m (medians), mostly under 0.15 m, 0.4 m with the sun nearly overhead. Whoever changes that lift has to change `eave_shade()` as well.
* Roofs lie at their own height between thin fences that stand for the parapets; the white canopy of the court, the portal and the blade over the stair hall are in the proxy too. Not in it: the metal box over the north end of HSRB I (its shade jumps by up to 3 m on a summer morning).
* One walks on the heaps of the planting beds (28° at the rim), not through them.

## Ground

The lidar of 2018 is older than HSRB II and its garden. The ground was therefore corrected on 29 December 2026 after two orders, `.cache/work/centre/hsrb-1_terrain.json` (09:29) and `.cache/work/centre/hsrb-2_terrain.json` (12:22, 100 surfaces; copy in `.cache/ref/centre/hsrb-2/hsrb-2_terrain_next.json`): heights on the 1 m grid, walks, beds, lawns, the curved wall at the service drive. Before that it lay up to 3 m too low before the portal and in the garden. Ground line at the walls of HSRB II: 13.0 at the west corner, 13.2 before the low bay, 15 to 19.5 behind the bank in the east, 20.8 in the court, 14.4 to 15.2 on Andrews Circle.

The surfaces were drawn after the aerials of June 2024 and checked, side by side, against the **aerial photograph of October 2025** (`.cache/geo/naip_reg.tif`, 0.3 m, with infrared), the newest source for ground and trees. It took out what the automatic map had wrong (asphalt and concrete up to the walls on the west and north side of HSRB II, bands of concrete 2 to 3 m wide along almost every wall of HSRB I, a broad pavement below Brumley Bridge) and what had been drawn wrong by hand (brick over the whole west plaza, concrete in the four beds between the ramps). An entry of the order knows no holes: a bed inside a walk has to be an entry of its own, after the walk. All stairs, ramps and pavings of the models were checked against the ground: they land, or lie 6 to 16 cm above it with closed edges.

What stands outside and is not part of the models is listed with places, accuracy and photograph in `.cache/ref/centre/hsrb-2/props_wanted.json` (12:06): 26 lanterns and a lamp in the court, bicycle rings, benches, blue phones, hydrants, chairs and tables in the east of the court, azaleas, hedges, low shrubs, lilies, and what of the older data is gone. `trees.add` has 58 trees, `trees.drop` 26 older ones that no photograph since 2023 shows any more. `shrubs.py` plants every bed by a rule of its own; five `bare` entries in `tools/vegetation/edits.json` keep it out of the four beds between the ramps (mulch with one tree each: ceext, October 2025) and out of the big bed in the court (day lilies and young trees: 027). `ways` are the ways people take through the court, to the café and to both entrances, clear of walls, beds and tables for a body of 0.4 m radius.

Between x −68 and −32 the kerb of Haygood Drive now stands up to 2.7 m further into the road than in 2018 (photograph enr3). North of the loading yard of HSRB I the lidar has a mound of 1 to 1.5 m round (636, 448); the aerials show a level fenced place with five large pale units of about 4 × 8 m there, (632…658, 442…460), and two containers (646.6, 440.5), (651.0, 442.3). None of these is modelled.

## Known differences from the photographs

* Pale cloth shades hang half-way down in many windows on the west side, in the crown and on the bridge of HSRB I (037, 046, enr3); the model has none there.
* Glass of the kit: seen at a slant too dark and bluish instead of mint, straight on uniformly teal, without single clouds and trees in it. The stair hall of HSRB I is greyer and clearer than in 001 and 010, at night cream instead of golden; the windows of the bridge are greener than in bg6. The glass of the atrium mirrors less sky than in 027, the white canopy over it is darker from below.
* No difference, though 011 seems to show one: the red brick before the café in that photograph is the old patio. Since the court was built (027 of 2023, aerial of October 2025) pale concrete lies there.
* The red walls are drawn with the kit's shingles: real tiles are 0.28 × 0.34 m, flat and more orange.
* The mass of tall evergreen shrubs between the court and the loading yard of HSRB I ((616, 431) to (629, 421); bg4 of 2013, lidar of 2018, both aerials of June 2024) had gone by October 2025: a few young trees stand there now, and one looks from the court into the yard. The game shows the state of 2025.
* The walk of the west loop runs up to 1.3 m too far west near (539, 389), and its inner corner near (543, 384) is sharper than it is.
* **The curved retaining wall beside the service drive of HSRB I stands 1 to 2.5 m too far north-east, and its top is 0.6 to 1.4 m too low.** The aerials of June 2024 look from the north-east onto its pale face; that face was taken for a footpath beside a lower wall. Solved again from both, foot and top in the frame of the house: (15, 89.9) 17.9; (17, 89.0) 18.0; (19, 88.2) 18.3; (21, 87.3) 18.7; (23, 86.1) 18.9; (25, 85.1) 19.2; (27, 84.1) 19.4; from there it bends into the west wall of the yard. Accuracy ±0.5 m, heights ±0.3 m. The photograph of October 2025 agrees: mulch reaches the top of the wall. There is no footpath in the game either: the entry for it in `hsrb-1_terrain.json` lies under a bed of `hsrb-2_terrain.json` and can go. The drive is as much too narrow as the wall is too far out.
* **Andrews Circle, south side, x 620 to 664**: the kerb of the game lies 2 to 2.5 m too far south. June 2024 and October 2025 show a pavement of 2.0 to 2.4 m there, from the mouth of the service drive eastward: north edge (627.3, 463.9), (633.1, 463.2), (639.9, 462.4), (645.0, 461.8), (649.8, 460.8), (653.2, 459.4), (657.0, 457.5), (660.1, 455.7), (664.0, 453.6); south edge (626.4, 461.9), (630.3, 461.4), (635.1, 460.7), (639.9, 460.0), (645.0, 459.3), (648.8, 458.7), (652.2, 457.5), (655.6, 455.7), (659.0, 453.4). The ground has lawn instead between x 626 and 648, and people cross it.
* The young trees before the houses look broader and denser than the real ones (ceext): the game draws a crown about 1.25 times as wide as the radius it is given (measured from above, in leaf). So they hide more of the stairs and the portal than in the photographs.
* LOD1 and LOD2 are larger than the kit asks for (5 000 and 600 triangles), HSRB I is larger than the 35 000 it was meant to have.

## Not known

No photograph shows it, or it cannot be measured in one. The models follow the rules of the parts that are known.

* **HSRB II, north side** (Andrews Circle): known from a design view and from the air only. Doors, louvres and the granite podium are guesses, and so is everything below 24 m on the west face of the north wing.
* **HSRB II, west corner**: the photographs disagree by up to 0.8 m. **Portal, glazed hall and marble stair tower**: depth uncertain by 0.5 to 1 m; the sides of the hall towards the court and the places of its doors are partly hidden in the only photograph of the court.
* **Atrium**: one night photograph from outside (026). Depths ±0.7 m; furniture, doors inside, the plants of the green wall one by one and the rooms behind the balconies are free.
* **Garden stairs and walks down to Andrews Circle**: places from the aerials, heights derived from both ends (±0.2 m); the rails are a guess.
* **Ground**: the walk round the big bed and the west side keep the heights of 2018; tables and a man in 027 hint that the walk may lie 0.2 to 0.4 m lower today. Lawn between the two wings of HSRB I and north of the link, planting along the café's east side: no photograph from near, laid by the rule of the parts that are known. What grows in the strips along Andrews Circle is not known. Below the eastern half of Brumley Bridge no photograph shows the ground (046 ends at the line (555, 363) to (582, 371.5)): mulch was laid up to the lawn that begins east of it. A pale strip in the shade between the wings of HSRB I, about (588, 370) to (597, 363), was seen in October 2025 only and was not drawn.
* **HSRB I, east side north of the main entrance**: seen from the air and in one photograph from afar (tk5, 2013). Its windows follow the front that is known.
* **Loading yard of HSRB I since 2018**: from the aerials of 2024 only. What the dark strip of 0.5 to 2 m at the foot of the curved wall is (plants, or a dark base) is not known; the low wall in the north, fences and lamps are guesses; the walls are bare concrete because a photograph of 2013 shows it so. What the five large units north of the yard are is not known.
* **White dome** on the north end of HSRB I: younger than the lidar, its height is a guess; so are the heights of the pipes and small machines on both roofs.
* **What lies in the rooms**: curtains, benches and lamps behind the windows come from the kit, not from photographs.
* **Trees**: places from the aerial of October 2025 and photographs (±1 m, on Andrews Circle ±1.5 m, the broad tree at (474.3, 466.2) ±2 m), heights from photographs and from the length of shadows (±1 m); the species are guessed from leaf and habit. Whether the red maple of the older data at (616.25, 415.75) still stands is uncertain: in October 2025 that place lies in the shade of the house.
* **Left out on purpose**: the shield and the university's name on the middle windows of Brumley Bridge.

## Photographs

* `.cache/ref/centre/hsrb-1/sources.txt` and `.cache/ref/centre/hsrb-2/sources.txt` list everything with addresses and authors; older ones in `../hsrb/` and `../hsrb2/`.
* HSRB II: ceext (south-east part from the road), 046 (the same at dusk), 037 (west part), enr3 (from the air, from the north-west), 027 (court), 026 (atrium at night). 049 and 022 are design views and were not measured. 027 was taken from 2.9 m above the ground; in the game that point lies in the crown of the young beech (620.3, 422.3), so a view from the same place shows leaves (from the height of the eyes the court is open). Ground and trees: aerial photograph of October 2025 (`.cache/geo/naip_reg.tif`), two aerials of 16 June 2024.
* HSRB I: bg6, bg1, cdm1 (road side), 033, 010, 009 (stair hall), 001, 007, 034 (bridge), tk4, tk5, tk7 (south-east corner, tiles), 006, 008, 011 (café), bg4 (north-west side), en13 (from the air), 032.
