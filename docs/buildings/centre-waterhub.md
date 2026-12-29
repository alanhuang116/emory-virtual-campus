# WaterHub: the glasshouse and the lower site

Emory's plant for used water, opened on 17 April 2015. It lies on both sides of Peavine Creek Drive: the **glasshouse** on a small car park of Campus Services below the railway, with a sunk yard and the tanks of three bioreactors behind it, and the **lower site** behind the left field of Chappell Park and the Beta Theta Pi house: five planted concrete beds, the lid of a clarifier, two pump stations and two cabinets. The map knows only a point (node/4457974969, inside the glasshouse); no outline is drawn, so no crude house was ever generated here. Peavine Facility, EHSO Warehouse and Campus Services Building D, which stand round it, are other houses and older.

Script `tools/buildings/landmarks/centre_waterhub.py` with `_waterhub_parts.py` (plants, letters, light bake). Two models: `waterhub` and `waterhub-wetlands`.

Marks: **[S]** seen in a photograph, **[M]** measured (lidar of 2018, or a photograph with a solved camera), **[P]** read off the site plan in the project overview (sheet 9, drawn before the plant was finished), **[I]** inferred or guessed. Heights are game heights, z = NAVD88 - 280 m, and therefore negative. x and y are local metres in the frames below; "campus" means x east, y north.

| Frame | origin (campus) | x | y |
|---|---|---|---|
| Glasshouse | (-313.91, 607.74), middle of the south gable | along the gable to the east-south-east (-23.5 degrees) | into the house, north-north-east |
| Lower site | (-353.84, 540.37), west end of the wall between the two rows of wetland cells | along the rows to the south-east (-36.64 degrees) | north-east |

Corners in campus metres. Glasshouse: south-west (-319.5, 610.2), south-east (-308.3, 605.3), north-east (-302.0, 619.8), north-west (-313.2, 624.7); north end of the tanks (-309.9, 632.4) and (-298.7, 627.5). Lower site: beds from (-345.9, 550.9) (north) to (-344.2, 537.2) (east) and (-356.3, 537.3) (west), lid of the clarifier to (-351.8, 529.8) (south).

## Glasshouse, measured

| What | Value | |
|---|---|---|
| Plan | 12.19 x 15.85 m, 40 x 52 feet, 193 m2 or 2,080 square feet; the last 3.85 m lie over the control room; with yard and tanks 24.2 m long | [M] |
| Roof | plain gable, 6 in 12 (26.6 degrees): z = 0.40 - 0.5 x distance from the middle; ridge 0.40, gutter -2.59 to -2.67, its outer edge 6.24 m from the middle | [M] |
| Grid | glazing bars every 0.6096 m (2 feet) in the gable, the sides and the roof, caps 45 mm wide; galvanised columns 72 x 70 mm behind every second bar; trusses every 3.66 m (12 feet) | [M] |
| Sill | glass begins at -6.06; aluminium strip, beige band, thin line down to -6.19 | [M] |
| Base wall | smooth painted concrete, foot -7.12 at the west corner, -7.55 at the east corner of the gable | [M] |
| Floor | -6.87, level with the asphalt before the east door | [M] |
| Tank deck | -4.22, walls round it to -3.17 | [M] lidar |

Cameras: `waterhub-front-4` of the Office of Sustainability (4014 px wide, rms 3.8 px), Emory Magazine 2020 from the south-east (1.1 px), floor picture of 2023 (2.4 px), inside from the north-west 2016 (4.4 px). Outer edges fit within 1 to 5 cm, the inside within about 10 cm.

### South gable, towards the road [S, M]
- Six rows of panes; cross bars at -5.07, -4.02 and -2.98 over the full width, -1.94 (x +-3.66) and -0.86 (x +-1.22).
- Flat bars crossed in four bays behind the glass: x +-(3.66 to 4.88) in three rows, x +-(1.22 to 2.44) in four rows.
- White letters on the glass: EMORY in a serif face, 1.94 m wide, z -1.33 to -0.82; WATERHUB in a thin sans, 2.17 m wide, z -4.00 to -3.63. The coloured drop beside it and a line of small print are left out (no logos).
- White corner posts, taupe flashing under the roof edge, small weather mast at the ridge.

### East side, towards the car park [S, M]
- y 0 to 7.6: glass on the base wall; three rows, the second one (z -5.73 to -5.06) frosted. X of thin rods between y 3.66 and 7.32.
- y 7.62 to 11.45: aluminium shop front, brownish grey, one door leaf y 9.31 to 10.12 in a wide frame, head -4.74, glass above it. Flat steel canopy on two posts (y 8.51 and 10.70, tops -3.57), tray 0.86 m deep at -4.56, hung on four rods, a small round lamp in it.
- y 11.45 to 24.2: beige rendered wall up to -3.17 (glass over it as far as the glasshouse goes), flush cream double door y 11.76 to 13.62, louvre, two light drum lamps (y 11.45 and 15.06), two dark tan sliding leaves y 15.96 to 19.04 on a track with a stepped cover. Green mesh fence on top from y 16 on, a step higher over the tanks.
- A small beige box under the gutter at y 7.36 is on the picture of 2020 only.

### West side [S from inside, P, I]
No photograph from outside. From inside (2023) one sees the same bars without the frosted row and the same shop front opposite the eastern one; the plan shows both doors and the gate of the yard, y 16.4 to 19.3. That there is no canopy and that the wall beside the gate is plain is a guess.

### North end, yard and tanks [M lidar, P]
- Sunk yard y 16.2 to 19.5 at floor level, open to the sky: a big box x -1.5 to 2.2 with a stack (after the plan the disc filter), two machines on the east side (what they are is not known), a shelf on the west side. The plan draws the blowers indoors, in the north-east corner behind the flush double door and its louvre.
- Tank deck y 19.5 to 24.2, 12 m wide, divided into three tanks after the plan (first one without oxygen in the west, then two aerated ones). On it two round light tanks 1.7 and 1.3 m across: the larger one carries the words "Control Tank" in the only photograph taken up there (Emory Magazine 2020) [S], the second is taken for the carbon filter [I]. Boxes along the south edge have the places and heights of the lidar; that the high and the low one in the west are the rotary screen follows from the plan, which leads the raw water there [I]. One steel hatch over every tank [S one, I the others], green pipe rails [S].

### Inside [S 2016, 2020, 2023; M]
- Two L-shaped planters of painted concrete, 0.71 m high, wall 0.3 m thick: along the long sides to y 7.90 and towards the middle to y 3.69; a pond x +-0.9 between them at the gable with a little waterfall of field stones.
- Floor: a blue map of the campus, 1 : 133, houses pale, the pipes of the reclaimed water pink, with names of the plants it reaches. The outlines are those of the real houses from `data/geo/buildings.json`; two shields on it are left out.
- White shade cloth in pleats, level in the middle at -1.53, falling towards the eaves; galvanised trusses at y 3.66 and 7.32, lower chord -2.93; long rails and pipes on them, three with lamps; three banners (left without their marks); two drum fans before the control room, a small orange one on the east bed.
- Control wall at y 12.0, cream, ceiling -3.15: two doors, two screens, steel cabinet, table with a blue cloth.
- **Plants** [S for kinds, height and zone; I for single plants]: bananas up to the cloth in the two corners at the gable, elephant ears and taro round the pond, canna and ginger-like stands between, umbrella papyrus along the long sides, split-leaf philodendron and pale-edged shrubs on the ends, floating leaves on the pond. In the front half of the beds they stand 1.5 to 2.3 m high over the soil, as in the photograph of the front. 29,814 triangles near, 4,638 in the second stage.

### Round it [S, M]
- Two **solar arrays** of twelve panels on one mast each: east of the south-east corner, centre (-301.0, 607.6), and west of the house, centre (-320.7, 623.4). Edges after the lidar.
- Three olive **cabinets** (transformer) on a pad, (-321.1, 615.3); yellow post (-320.7, 612.9); black fluted bollard at the south-east corner (-308.1, 604.6).
- Asphalt in front and on the east side, a concrete lane on the west side, a strip with pine straw towards the road, on the east a planted strip with a kerb between asphalt and EHSO Warehouse.

## Lower site, measured

The plan (sheet 9) laid over the raised beds in the lidar: turned by -5.9 degrees and enlarged by 1.066 as one piece. A shift of 0.2 m or a turn of 1 to 2 degrees fits clearly worse. Both photographs of April 2020, solved together with these lines, agree within 1.9 of 2560 pixels and moved the walls by 4 cm at most.

| Bed | what it is [P] | gravel | top of the walls | between the middle lines of the walls |
|---|---|---|---|---|
| r1 | hydroponic reactor, receives the water from the glasshouse | -10.37 | -10.22, up to 1.3 m over the ground in the north-west | 7.9 x 3.0 to 3.8 m |
| r2 | second reactor | -10.49 | -10.34 | 7.8 x 2.9 to 3.8 m |
| r3 | third reactor | -10.66 | -10.51 | 7.8 x 2.9 to 3.8 m |
| w1 | demonstration wetland, two cells | -10.71 | -10.65 | 7.9 x 2.9 to 3.8 m |
| w2 | demonstration wetland, two cells | -10.85 | -10.80, 20 cm over the ground | 7.8 x 2.9 to 3.7 m |

- Walls 25 cm thick, broken edges, sun-bleached concrete [S]. Five beds 132 m2 (1,420 square feet), with the lid of the clarifier 160 m2 (1,725); the news speak of 1,800 square feet.
- **Lid of the clarifier**: flat concrete south of w2, z -10.97, 8 to 9 x 3.5 m together with the paving before the cabinets [S its western metre, P]. The double hatch in it is a guess.
- **Pump stations** [P]: clarifier (-348.9, 530.1), 2.46 m across; sewer (-349.3, 525.4), 2.2 m across. Flat round lids; their look is a guess.
- **Reuse tank**: below the wetland cells, round lid at (-352.4, 540.9) [P].
- Pipes of the wetland cells: round pale blue-green lids, 0.47 m across, four; the one at (-352.6, 538.1) and a small white cap beside it are seen, the others follow the plan.
- **Dark blue cabinet**, 5.13 x 1.10 m, top -8.67, nine sections with vents, pale cap, middle (-356.0, 541.1) [S, M: 5.2 m in the lidar]. The sports letters on it are left out. What it switches is not known.
- **Lower cabinet** beside it, 1.15 x 1.10 m, top -9.18, wrapped in a picture of plants [S]; the picture is redrawn with other leaves.
- **Plants** [S April 2020]: horsetail 0.9 to 1.2 m high, thick right up to both sides of the walls in r3 and w1, thin in w2; half dry grass in clumps at the west end of w2; stiff fan palms (needle palm or dwarf palmetto) over the partition of w2 near (-351.5, 536.9); dry stalks on dark gravel. r1 and r2 are on no photograph: horsetail as in the others with arrow arum and iris of the published list [I]. 40,734 triangles near, 4,670 in the second stage: more than the 30,000 and 4,000 that were asked for; fewer stems let the gravel shine through.
- Seen but not built: brown mulch west of the lid; an oval pale lid near (-358.1, 534.6); a low block near (-358.7, 536.3); the fence of the ball field behind the cabinets, pale grey-green cloth with an orange-yellow cap; a row of tall evergreen trees behind them and a lighter tree to the right.

## Ground and doors

- Both glass doors stay shut. East door (-304.4, 614.2), west door (-315.6, 619.1). Glass, base wall, fences and beds stop the visitor; one can walk round everything.
- **Level before the east door**: in the photograph the asphalt meets the shop front level, the drawn ground lies up to 13 cm too low. Entry for the list `SET` in `tools/ground/edits.py`:
  `dict(what="WaterHub, asphalt before the glass door on the east side, level with the shop front (photograph waterhub-front-4)", points=[(-305.29, 612.28, -6.87), (-303.73, 615.85, -6.87), (-301.99, 615.10, -6.97), (-303.54, 611.52, -6.97)])`
- **Pits** in the meta of the models: floor of the glasshouse, yard, tank deck; beds with the lid of the clarifier as one pit, pad of the cabinets. Until the ground is built again, grass stands in the beds.
- **Tree** at campus (-350.1, 538.5) in `new_trees` (height 6.4 m) stands in the wetland cells: it has to go; the photographs show no tree within the beds.
- Shrub patches on the drawn ground over r1 and the west end of r3 (about -348.5 to -341, 543.8 to 550.4) do not exist. An asphalt patch between the lid of the clarifier and its pump station (about -355.5 to -348.7, 529 to 535) should be concrete or grass.
- Red brick patch between the glasshouse and EHSO Warehouse (about -301.5 to -296, 611 to 626): in the photograph a planted strip with a kerb.
- No footpath leads to the lower site; the kerb of Peavine Creek Drive is 10 to 12 m to the east.
- The point of the map (-309, 616) lies inside the glasshouse. A good place to stand is (-306.8, 600.3), looking north-west at the gable and the open east side.

## What is guessed

West and north side of the glasshouse; everything in the yard and on the tanks except their places and heights, the round tank and one hatch; that three rows of lamps burn after dark; every single plant; plants of r1 and r2; hatch in the lid of the clarifier; look of both pump stations; three of the four round lids. A block east of the yard (x 6.4 to 10.7, y 15 to 19.2) shows in the aerial photograph of 2025 but not in the lidar of 2018 and is not built. The white box at x -16.4 to -12.2, y 4.4 to 7.6 belongs to Peavine Facility.

## Treatment process

For the texts of the environment topic. Every sentence carries its source; [square brackets] are conversions or explanations of mine. All pages were read on 28 and 29 December 2026. 1 US gallon = 3.785 litres. Where the sources disagree, see below.

**In short.** The WaterHub is a treatment plant on the campus that turns raw sewage into reclaimed water for heating, cooling and flushing toilets ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)). Colonies of microbes that live on the roots of plants and on other surfaces clean the water ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)). It copies what happens in swamps, marshes and wetlands ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)). It was the first plant of its kind in the United States ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).

### Where the water comes from
- The waste water is taken from the northernmost of the University's three sewer lines ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- That line carries the sewage of the Health Sciences Research Building, most of the new freshman halls and the Health Sciences quad across the railway ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- It is a mixture of water from toilets and water from sinks, showers and washing machines ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Rain that runs off the glasshouse is caught and treated as well ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Without the WaterHub the line would carry it to the city's R.M. Clayton plant ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).

### The way of the water, step by step

| | Step | Where | What happens |
|---|---|---|---|
| 1 | Pump station | lower site, (-349.3, 525.4) ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | A pump station below the ground lifts the raw waste water ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). It is taken out at the lower site and pumped up to the tanks behind the glasshouse ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)). |
| 2 | Rotary screen | on the roof of the tanks behind the glasshouse ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)) | A screen of 6 mm holds back the rubbish ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). |
| 3 | First bioreactor, without oxygen | western of the three closed tanks ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | Microbes settle on honeycombed plastic pellets that drift in the water and take out carbon ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)). Water that comes back all the time from the planted tanks brings nitrate, and the microbes turn it into harmless nitrogen gas ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). |
| 4 | Second and third bioreactor, with air | middle and eastern tank ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | Coarse air bubbles feed the microbes, which remove a large part of the organic load, and drive out smelly gases ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). The lids are air-tight, and the air leaves through activated carbon ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). |
| 5 | Planted tanks in the glasshouse | the two beds, first the eastern, then the western one ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | Plants stand on racks over the tank, and microbes live on their roots ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). Below the roots hang curtains of a special fabric, because roots reach only a few feet down ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)). Fine bubbles bring oxygen ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). The rest of the organic load goes and nitrification is completed [ammonium has become nitrate] ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). |
| 6 | Planted tanks in the open | r1, r2, r3 at the lower site ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | The water flows downhill across the road into more tanks of the same kind ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)). They are here because the bedrock at the upper site lies shallow ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). |
| 7 | Clarifier | below the concrete lid beside w2 ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | In still water the solids sink, helped by upright plates and a little iron or aluminium, which also binds phosphorus ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). Part of the sludge goes back to the beginning, a small part to the city sewer ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). |
| 8 | Disc filter | yard between glasshouse and tanks ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)) | Back at the upper site the water passes a felt filter that holds the last solids ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). |
| 9 | Ultraviolet light | control room ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | Ultraviolet light destroys the germs that are left ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). A small amount of chlorine keeps the pipes clean ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)); the county asked for it ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)). |
| 10 | Storage | below the wetland cells at the lower site ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) | A part of the finished water is stored in an underground tank for 50,000 gallons [190 m3], the rest goes out at once ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)). |
| 11 | Distribution | from the lower site under the campus ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)) | Pumps send it through the northern part of the campus ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)). The pipes are purple, the colour for reclaimed water ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)). |

**Side branch: the demonstration wetland** (w1 and w2, four cells). A small stream of screened water, about 2,000 gallons [7.6 m3] a day, is taken from the first bioreactor to it ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). Its four cells are 8 feet [2.4 m] deep and filled with gravel and roots ([High Performing Buildings, step 6](https://www.hpbmagazine.org/how-the-waterhub-works-step-6/)). They are filled and drained by turns 8 to 18 times a day ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)), like a marsh between the tides ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)), so that air reaches the microbes by itself ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)). The method was pioneered by the Tennessee Valley Authority ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)). It needs little energy but much land and suits rural areas and developing countries ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)). It was made as an opportunity for research by the Center for Global Safe Water at the Rollins School of Public Health ([Emory News, Apr 2015](https://news.emory.edu/stories/2015/04/new-water-recycling-center-opens-emory-campus-saving-400000-gallons-daily)). In the flow diagram its water joins the main stream before the clarifier ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)).

### What the plants and the microbes do
- The roots are above all a home for microbes; what the plants themselves take up of nitrogen and phosphorus is incidental ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- 2,000 to 3,000 kinds of microorganisms live in the plant: bacteria, protozoa, tiny many-celled animals and small crustaceans ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Small animals that graze on the microbes keep the amount of sludge down ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)).
- No waste water lies open anywhere, and the plant does not smell ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)).
- Racks, a layer of light expanded shale and the plants themselves cover the planted tanks; the shale filters what is left of the smell ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)).
- The seven tanks of the lower site [three planted reactors and four wetland cells, by the plan] are up to 25 feet [7.6 m] deep; only their upper few feet show ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Published plants of the glasshouse: angel's trumpet, ginger, scarlet rosemallow, giant calla lily, native water canna, "Longwood" [probably the water canna of that name], taro, umbrella palm, Mexican papyrus, elephant ear ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Published plants outdoors: Mexican petunia, common rush, arrow arum, lords-and-ladies, duck potato, pickerel weed, mallow, water willow, golden club, acanthus, iris ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Horsetail is one of the many plants that help to break down waste ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)).
- Those who run the plant say that their biggest job is trimming the plants ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)).

### How much
- It can recycle up to 400,000 gallons [1,500 m3] a day, nearly 40 percent of the campus's need ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- That makes up to 146 million gallons [553,000 m3] a year ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- In 2011 the campus used about 390 million gallons [1.48 million m3] ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)).
- The real amount changes with the need for cooling: in the week of 10 to 16 March 2016 the users took 478,000 gallons in all, almost nothing on Sunday and about 165,000 on Wednesday [read off the chart] ([weekly report 10-16 Mar 2016](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/TheHubReport_Vol%20II_No%2011.pdf)).
- Recycled since the start: more than 43 million gallons by April 2016 ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)), 160 million by July 2018 ([Emory News, Jul 2018](https://news.emory.edu/stories/2018/07/emorys-waterhub-earns-2018-idea-innovation-award)), 200 million by October 2018 ([Emory News, Oct 2018](https://news.emory.edu/stories/2018/10/emory-receives-prestigious-national-campus-sustainability-award)), 300 million by April 2020 ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)), 425 million by July 2023 ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)), 500 million [1.9 million m3] by November 2026 ([H2O Innovation, Nov 2026](https://www.wateronline.com/doc/h-2-o-innovation-acquires-the-emory-waterhub-expanding-its-model-for-owning-and-operating-water-wastewater-infrastructure-0001)).
- In 2023 it replaced 104 million gallons of drinking water [about 285,000 a day] ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- The store lasts for seven hours of heating and cooling on average if the city water fails ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- When a water main broke in 2018, the plant supplied more than 700,000 gallons in three days ([Atlanta Journal-Constitution 2020, on Emory's site](https://sustainability.emory.edu/after-5-years-emory-waterhub-a-model-for-water-reuse/)).

### Where it goes
- It goes to the steam plant and the chiller plants, which heat and cool over 70 buildings, and to toilets in some residence halls ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)).
- 85 percent goes to these utility plants ([Atlanta Journal-Constitution 2020, on Emory's site](https://sustainability.emory.edu/after-5-years-emory-waterhub-a-model-for-water-reuse/)).
- There it makes up for water that is lost by evaporation ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)).
- The report of March 2016 names four users: the chiller plants Michael Street, Quad and Woodruff Memorial, and the steam plant ([weekly report 10-16 Mar 2016](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/TheHubReport_Vol%20II_No%2011.pdf)).
- Raoul Hall was the first residence hall planned for it ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)).
- In 2020 it supplied 75 percent of the water that the cooling towers needed ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- The water is dyed blue as a sign that it is not for drinking ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)); the county required it ([Atlanta Journal-Constitution 2020, on Emory's site](https://sustainability.emory.edu/after-5-years-emory-waterhub-a-model-for-water-reuse/)).
- The purple network is 4,400 feet [1.3 km] long ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)), with pipes of 8 and 6 inches [20 and 15 cm] ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- The floor of the glasshouse shows its way over the campus ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)).

### Why it matters
- Atlanta relies on the smallest watershed in the nation for a metropolitan area of its size ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)), that of the Chattahoochee ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- Emory's goal was to use half as much drinking water in 2025 as in 2015 ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)), and it calls the WaterHub a critical part of that ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).
- Six years passed until another institution in the United States had a plant like it ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)).

### Quality and energy
- The design lowers the oxygen demand (BOD) from 266 to below 5 mg/l, suspended solids from 350 to below 5 mg/l and nitrogen (TKN) from 65 to below 5 mg/l, with a turbidity below 3 NTU ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)).
- In its first ten months it used more than 400,000 kWh, of which 6,500 came from its own solar panels; most of the energy pumps the finished water over the campus ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)).
- In the week of March 2016 it used 950 kWh a day ([weekly report 10-16 Mar 2016](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/TheHubReport_Vol%20II_No%2011.pdf)).

### Who
- Sustainable Water designed it, Reeves Young built it ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)), McKim & Creed was the engineer ([Emory News, Apr 2016](https://news.emory.edu/stories/2016/04/emory-wins-prestigious-2016-us-water-prize-waterhub-reclamation-facility)).
- It was dedicated on 17 April 2015 ([Emory News, opening](https://news.emory.edu/stories/2015/04/photos-waterhub-celebrates-grand-opening)) and has been at work since May 2015 ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)).
- Emory paid nothing in advance and buys the water under a contract ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)).
- In November 2026 H2O Innovation bought the plant and goes on running it for Emory ([H2O Innovation, Nov 2026](https://www.wateronline.com/doc/h-2-o-innovation-acquires-the-emory-waterhub-expanding-its-model-for-owning-and-operating-water-wastewater-infrastructure-0001)).
- More than 5,000 people have visited it ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)); the Office of Sustainability no longer gives tours and passes requests on to the operator ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)).

### Where the sources disagree
- Time for the whole way: 18 hours ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)), 12 to 18 ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)), 12 to 24 ([Atlanta Journal-Constitution 2020, on Emory's site](https://sustainability.emory.edu/after-5-years-emory-waterhub-a-model-for-water-reuse/)), 24 ([Emory News, Feb 2015](https://news.emory.edu/stories/2015/02/epa-head-visits-emory-waterhub-school-law)).
- Reserve in the store: 3 to 6 hours ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)) or seven ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)).
- Stream to the demonstration wetland: about 2,000 gallons a day ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) or 2,500 ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)). The magazine and the news of 2023 list it as a step after the planted tanks ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)) ([Emory News, Jul 2023](https://news.emory.edu/stories/2023/07/how-emory-works-waterhub)); plan and diagram show a side branch that leaves the first bioreactor ([project overview](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/WaterHub%20at%20Emory_Project%20Overview.pdf)) ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)), and Emory's engineer calls the two "parallel treatment systems, purposefully kept separate" ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)).
- Size of the glasshouse: nearly 2,000 square feet ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)), 2,100 ([Department of Energy](https://betterbuildingssolutioncenter.energy.gov/implementation-models/reusing-site-water-at-emory-university)), 2,200 ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)), 3,200 ([Atlanta Journal-Constitution 2020, on Emory's site](https://sustainability.emory.edu/after-5-years-emory-waterhub-a-model-for-water-reuse/)); measured here 2,080 under glass and 3,175 with yard and tanks, which may explain the last figure.
- Amount: 300,000 gallons a day were expected in January 2015 ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)), 400,000 is the figure since ([Emory News, Apr 2015](https://news.emory.edu/stories/2015/04/new-water-recycling-center-opens-emory-campus-saving-400000-gallons-daily)).
- Plant that would treat the water otherwise: R.M. Clayton in Atlanta ([FAQ 2015](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/FAQ-WaterHub%20at%20Emory%20University-FINAL.pdf)) or DeKalb County ([Emory News, Jan 2015](https://news.emory.edu/stories/2015/01/new-waterhub-engages-power-nature-clean-wastewater)).
- Sun: "about 30 percent" of the energy ([Office of Sustainability](https://sustainability.emory.edu/programs/the-waterhub-at-emory-university/)), against 6,500 of more than 400,000 kWh in the first ten months ([High Performing Buildings 2016](https://www.hpbmagazine.org/waterhub-at-emory-university-atlanta/)).
- Number of steps: seven in the short version ([Emory Magazine 2020](https://news.emory.edu/features/2020/04/smarter-water-emorys-waterhub)), eleven in the diagram ([flow diagram](https://betterbuildingssolutioncenter.energy.gov/sites/default/files/How%20it%20works%20flow%20diagram.pdf)).

### Not found
Volume and depth of the single tanks; amount of chlorine and dye; measured quality of today; whether the demonstration wetland still runs in 2026; which residence halls use the water today; a photograph of the north side, of r1 and r2 or of the pump stations. Not reachable by a script and not tried again: mckimcreed.com, magazine.emory.edu, smartwatermagazine.com, news.wef.org, emorywheel.com.

## Colours (sRGB, from the photographs)

| Part | in the sun | in the shade |
|---|---|---|
| Base wall | 218 199 169 | 146 150 149 |
| Beige wall by the car park | 212 196 169 | |
| Sliding leaves | 192 167 120, 170 146 95 | |
| Flush door | 217 196 157 | |
| Glazing bars | 145 160 160 | 93 109 98 |
| Frosted row | 189 185 176 | 168 156 140 |
| Flashing and gutter | 144 128 114, 154 137 120 | |
| Shop front | 133 117 104 | 117 101 86 |
| Canopy | 145 146 141 | 92 104 118 |
| Olive cabinets | 112 131 69 | 27 30 22 |
| Shade cloth from below | 194 192 186 | 162 172 182 |
| Leaves inside | 179 182 123, 154 180 121 | 93 114 35, 107 142 104 |
| Bed walls of the lower site | 200-225 195-215 185-205 | 150 155 160 |
| Horsetail in the light | 120-150 160-190 20-60 | |
| Picture on the lower cabinet, sky | 105 155 195 | |

Kit: `paint_cream` (walls), `cast_stone_tan` (sliding leaves; lighter: flush door), `metal_pewter` (shop front), `hvac` (steel and bar caps), `aluminium`, `glass_clear`, `cloth_white`, `leaf_green` with some `paint_lime`, `concrete_smooth`, `asphalt` as gravel, `paint_navy`, `spandrel_teal`.

## The model

| | near | middle | far | plants | roof and outline |
|---|---|---|---|---|---|
| `waterhub` | 48,233 | 8,945 | 796 | 29,814 / 4,638 | `check.py`: roof median 0.47 m, outline median 0.26 m |
| `waterhub-wetlands` | 46,074 | 6,135 | 557 | 40,734 / 4,670 | no roof |

- The laser goes through the panes, so `check.py` calls floor and plants a roof. Measured the other way, from every laser point to the nearest surface of the model: glasshouse median 0.09 m (75 percent below 0.18), yard and tanks 0.10 m (0.27), lower site 0.08 m (0.16). First returns near the plane of the panes lie 4 cm below it.
- `holes.py` calls the double leaves and the mesh fence holes: false alarms, each has its back drawn as a face of its own.
- In the preview (`photo.py`, `camera.py`) the ground of the lower site has cells of 1 m and covers part of the beds; built anew with the pits it lies below them.
- **Snow**: the house is not in the map, so the weather takes its inside for open ground: snow whitens floor and plants, rain wets the floor (`open` in `src/world/buildings/simple.glsl.ts`). A dry box would cure it: centre campus (-310.75, 615.01), half sizes 6.05 x 7.9 m, turned by -23.5 degrees, from -7 up to 0.35 - 0.5 x distance from the middle line. A footprint in the map would darken the inside instead.
- **Missing in the kit** for better plants: a second, lighter leaf (tried in the preview: like `leaf_green` with the colour .15 .29 .045; the script takes it as soon as it is there under the name `leaf_bright`), leaves that let the light through, variegated leaves; also a cloth that lets light through, plain yellow, orange, pink and violet paint, purple pipe. In the photographs the leaves glow against the light, in the model they darken.

## Notes
- Photos: `.cache/ref/centre/waterhub/`, list with addresses, authors and dates in its `sources.txt`. Cameras: `tools/buildings/poses/waterhub.json`, `waterhub-wetlands.json`.
- Blind: west side from outside and north side of the glasshouse, the yard, both northern beds, the pump stations, the back of the cabinets.
- **Map check**: both sites are in the lidar of 2018 and in the aerial photograph of 2025, but not in OpenStreetMap. Position from the lidar, +-5 cm for the glasshouse, +-10 cm for the lower site.
