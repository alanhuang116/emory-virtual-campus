# Health Sciences Research Building I (3232), II (3238) and Brumley Bridge

A family of three on Haygood Drive: white veined marble in courses of 0.61 m with single grey blocks strewn over it, glazed top storeys set back under thin wide roofs that end in metal blades, timber soffits, red boxes for the machines. **HSRB I** (ZGF with Stanley Beaman & Sears, contractor Brasfield & Gorrie, 2013) is a low zigzag of two wings, four storeys and one below ground; marble, pink marble and granite came from Portugal, the red boxes are hung with flat Ludowici **clay tiles**. **HSRB II** (HOK, contractor JE Dunn, 2023) is seven storeys high in the west and six in the east, two wings with an atrium between them that opens to a garden court in the south-east. **Brumley Bridge** carries two storeys across the road to the Children's Center.

Models: `tools/buildings/landmarks/centre_hsrb_1.py` (slug `hsrb-1`, ways 167773028 and 167773027, with the bridge, the café and the loading yard) and `centre_hsrb_2.py` (slug `hsrb-2`, way 1268449466, with the glazed hall between the houses, the stairs to the road, the court and the garden stairs); common parts in `_hsrb_parts.py`. Triangles (LOD0/1/2): HSRB I 50 003 / 9 164 / 1 665, HSRB II 59 996 / 9 262 / 1 962. State of 29 December 2026, 09:55.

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
* Two ramps with steel rails: west from 16.95 to 18.32 in a loop (6.6 %), east from 18.32 to 19.44 (one in twelve, then half). Two walks without rails, under 5 %, go round the last two flights [aerials, OpenStreetMap].
* **Court** 20.80, falling 0.8 % beyond (0.5 x + 0.87 y = 36): pale concrete, four mulched beds, a curved seat wall, tables [M]. **Garden stairs** down to Andrews Circle: 6 + 8 + 6 + 5 risers, 16.72 to 20.54, across the arms of a looping walk. Places from the aerials, heights derived from the two ends: walks at one in twenty [G ±0.2 m].
* **East of the court** [M, both aerials and 027, ±0.5 m]: a walk of pale concrete, 3 to 5 m wide, runs round a big bed of 150 m² with day lilies and five young trees; mulch and more lilies along its outer edge, tables on it. This part belongs to the ground of the game, not to the model, whose paving runs out to it in a slope of half a metre.
* **West and north side** [M, both aerials of June 2024, ±0.3 m]: a footway of pale concrete, 2.45 m wide, along Andrews Circle, another of 2.05 m down the west side to a loop round an oval bed (6 × 15 m) before the west plaza; planted strips of 3 to 8 m between footway and wall; a pad of concrete before each of the two service doors. The west arm of Andrews Circle, which the lidar still has, is gone: young trees stand in mulch there. Autumn 2023 (enr3) is a little older than this: no loop, no footway on the west side, only a pale strip 0.9 m wide along the foot of the wall.
* **Terrace** in the north 20.80 behind a granite wall, top 21.25, 4 to 6 m above the road.

### Doors

Campus coordinates of the middle of the opening; the direction is the compass bearing one looks to when coming out.

| Door | Campus | Looks to | Level | From |
|---|---|---|---|---|
| **Portal on the road, main entrance**, two doors | (574.8, 408.2) | 216° | 20.80 | stairs or ramps from the pavement (15.4) |
| Same hall, court side, two doors | (577.6, 412.1) | 36° | 20.80 | court |
| Atrium | (572.7, 439.8), (577.5, 439.8) | 179° | 20.80 | court |
| North wing, east end | (592.6, 444.3) | 114° | 20.64 | court |
| West porch beside the letters | (501.0, 448.8) | 234° | 13.21 | brick path from the road |
| Service, north side | (531.4, 476.3), wide one (556.3, 471.4) | 11° | 14.50, 15.20 | Andrews Circle |

**Where one sees best which houses these are**: on the south pavement of Haygood Drive at (534.3, 356.4), looking to 27°: the marble front of HSRB II with the red box over it on the left, portal and glazed hall in the middle, HSRB I with the bridge on the right. Second choice, for the garden court: on the walk at (613.1, 416.7), looking to 286°: atrium with its balconies in the middle, glazed hall and café on the left, north wing on the right.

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
* **Loading yard**: floor 14.84 falling 2.8 % to the south-east [M lidar]; south wall top 19.34 at y 70.25, west wall 18.79 at x 31.25, then a curved wall along the service drive to (618.6, 461.0) campus [aerials; in 2018 the drive still ran 8 m further south]. In the north the floor meets the drive up to x 39, east of that a low wall holds the lawn, which lies up to a metre higher [G]. Two rolling doors, sill 14.25. A shaft under a grating at 19.42 before the north end [S bg4].
  The yard is a pit in the ground (14.4). The game draws an upright face of its own along the rim of a pit, so the walls stand 9 cm in front of that rim, and their feet have a fixed height: the ground behind them is four metres higher than the floor.
* Machines in the roof well: outlines from the aerials, height 44.6 from the lidar. The white dome at (53.1, 80.0) is younger than 2018, its height a guess.
* **Round the house** [S 001, 010, tk4, tk5, tk7, bg1, bg6; M vertical aerial]: no paving along the walls. In the south mulch from the bridge to the entrance walk, up to 4 m deep, with an evergreen hedge before the glazed stair hall, low shrubs west of it and red-leaved ones at the corner; lawn from there to the pavement. In the east mulch and shrubs between wall and walk, a pad for bicycles south of the side door. Before the wall with the name a narrow strip of mulch, then lawn.
* Doors (campus; the bearing one looks to when coming out): **main entrance (634.8, 366.3), 126°**, at 20.80; side door (646.4, 391.3), 126°, at 20.80; café (598.7, 412.0), 36°, at 20.78; steel doors at the foot of the west wing (566.1, 375.6) and of the bridge pier (578.1, 367.2), both 216°, at 17.95; rolling doors of the yard, 306°, at 14.25.

## Glass and night

* Glass of HSRB II in the photographs: a green solar glass, dark or blue seen straight on (037), bright mint at a slant (ceext). `glass_petrol` in the marble and `glass_curtain` below it are the nearest in the kit: a little too green straight on, too dark at a slant. Closed fields are enamel of a dark green behind the same glass; bars in the band are charcoal.
* In every night photograph (bg1, cdm1, 033, 026, 046) the rooms shine **golden**; the kit's use `lab` gives a cool light.
* Marks for the light on the ground: portal, entrances, both glass halls, atrium.

## Ground

The lidar of 2018 is older than HSRB II and its garden. The ground was therefore corrected on 29 December 2026 after `.cache/shots/hsrb-1/hsrb-1_terrain.json` and `.cache/shots/hsrb-2/hsrb-2_terrain.json` (heights on the 1 m grid, walks, beds, lawns, the curved wall at the service drive); before that it lay up to 3 m too low before the portal and in the garden. Ground line at the walls of HSRB II: 13.0 at the west corner, 13.2 before the low bay, 15 to 19.5 behind the bank in the east, 20.8 in the court, 14.4 to 15.2 on Andrews Circle. A second look at the surfaces the same morning (heights untouched, 09:46) took out what the automatic map had wrong: asphalt and concrete up to the walls on the west and north side of HSRB II, a strip of old red brick before the café, a band of concrete 2 to 3 m wide along almost every wall of HSRB I. All stairs, ramps and pavings of the models were checked against it: they land, or lie 6 to 16 cm above it with closed edges.

What stands outside and is not part of the models (26 lanterns, benches, blue phones, bicycle rings, 45 young trees, azaleas, hedges and low shrubs, lilies, tables in the east of the court, and what of the older data is gone) is listed with places, accuracy and photograph in `.cache/ref/centre/hsrb-2/props_wanted.json`. Between x −68 and −32 the kerb of Haygood Drive now stands up to 2.7 m further into the road than in 2018 (photograph enr3); a low white retaining wall (0 to 0.7 m) runs from (504.3, 430.6) to (497.0, 441.0). North of the loading yard of HSRB I the lidar has a mound of 1 to 1.5 m round (636, 448); the aerials show a level fenced place with white tanks there, about (628…644, 442…456), and two containers (646.6, 440.5), (651.0, 442.3). None of these is modelled.

## Not known

No photograph shows it, or it cannot be measured in one. The models follow the rules of the parts that are known.

* **HSRB II, north side** (Andrews Circle): known from a design view and from the air only. Doors, louvres and the granite podium are guesses, and so is everything below 24 m on the west face of the north wing.
* **HSRB II, west corner**: the photographs disagree by up to 0.8 m. **Portal, glazed hall and marble stair tower**: depth uncertain by 0.5 to 1 m; the sides of the hall towards the court and the places of its doors are partly hidden in the only photograph of the court.
* **Atrium**: one night photograph from outside (026). Depths ±0.7 m; furniture, doors inside, the plants of the green wall one by one and the rooms behind the balconies are free.
* **Garden stairs and walks down to Andrews Circle**: places from the aerials, heights derived from both ends (±0.2 m); the rails are a guess.
* **Ground**: the walk round the big bed and the west side keep the heights of 2018; tables and a man in 027 hint that the walk may lie 0.2 to 0.4 m lower today. Lawn between the two wings of HSRB I and north of the link, planting along the café's east side: no photograph from near, laid by the rule of the parts that are known. What grows in the strips along Andrews Circle is not known.
* **HSRB I, east side north of the main entrance**: seen from the air and in one photograph from afar (tk5, 2013). Its windows follow the front that is known.
* **Loading yard of HSRB I since 2018**: from the aerials of 2024 only. Height of the curved wall ±0.3 m, the low wall in the north, fences and lamps are guesses; the walls are bare concrete because a photograph of 2013 shows it so.
* **White dome** on the north end of HSRB I: younger than the lidar, its height is a guess; so are the heights of the pipes and small machines on both roofs.
* **What lies in the rooms**: curtains, benches and lamps behind the windows come from the kit, not from photographs.
* **Trees**: places and heights are measured (±1 m, on Andrews Circle ±1.5 m), the species are guessed from leaf and habit.
* **Left out on purpose**: the shield and the university's name on the middle windows of Brumley Bridge.

## Photographs

* `.cache/ref/centre/hsrb-1/sources.txt` and `.cache/ref/centre/hsrb-2/sources.txt` list everything with addresses and authors; older ones in `../hsrb/` and `../hsrb2/`.
* HSRB II: ceext (south-east part from the road), 046 (the same at dusk), 037 (west part), enr3 (from the air, from the north-west), 027 (court), 026 (atrium at night). 049 and 022 are design views and were not measured.
* HSRB I: bg6, bg1, cdm1 (road side), 033, 010, 009 (stair hall), 001, 007, 034 (bridge), tk4, tk5, tk7 (south-east corner, tiles), 006, 008, 011 (café), bg4 (north-west side), en13 (from the air), 032.
