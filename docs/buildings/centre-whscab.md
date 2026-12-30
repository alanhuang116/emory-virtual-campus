# Woodruff Health Sciences Center Administration Building (WHSCAB, 1440 Clifton Road, 1976)

A concrete triangle north of the School of Medicine. Two almost windowless legs stand along the School of Medicine and Clifton Road; between them a glass front of 55 m looks at the medical plaza under three stepped roofs with strips of red tile. The main entrance is an 18 m high porch at the corner of Clifton Road.

Marks: **[M]** measured, **[S]** seen in photographs, **[I]** inferred. Heights NAVD88 (game Y = height - 280). Model: `tools/buildings/landmarks/centre_whscab.py`.

## Frame [M]
Origin campus (217.73, 376.59), turned 225.62 degrees: x along the plaza front to the south-west, y into the building. The legs lie .78 degrees off the campus grid, the porch on their diagonal.

## Heights
| Part | Height | Source |
|---|---|---|
| Lower floor, door of the round tower | 289.95 | M lidar |
| Plaza under the overhang, lobby floor | 294.79 | M lidar |
| Porch floor (five steps of .18 m below it) | 294.71 | M lidar |
| Soffits of the three stepped roofs | 303.17, 308.6, 313.3 | M three cameras |
| Ledges behind them | 304.8, 309.7, 315.25 (main roof) | M lidar |
| Top of the high walls | 319.07 | M lidar, aerial medicine/044 |
| Soffit of the porch | 313.0 | M aerial and lidar |

## What stands where
* **Plaza front** [M, S]: glass line 5 m behind the edge of the soffit, bronze posts every 1.83 m, transoms at 297.1, 297.5, 299.4 and 301.4; two pairs of doors; about 25 round down lights; ribbon windows of 29 panes in both upper storeys. The front is a trapezium: its ends follow the legs.
* **Legs** [M, S]: 5.5 and 7 m wide, panel joints every 1.55 m from 295.09. The first 20 m of the south leg are a deep trough behind walls .38 m thick.
* **Porch** [M]: wall on the diagonal 40.73 m long between the legs, glass from 6.64 to 19.08 and from 26.4 to 33.85 m, a block 5.1 m deep between them with the name in three lines. Two beams meet over one three-sided pier (two sides of 5.23 m).
* **Round tower at the fountain court** [M, S]: a sixteen-sided glass drum, radius 2.42 m, with eight upright metal plates that stand out .37 m, on a ring wall; two single doors side by side toward the court.
* **Low block** at the far end of the plaza with two broad dark openings; **auditorium** toward the court: its fourteen rows of seats show outside as concrete steps [M lidar, S].

## Guessed [I]
Down lights and lettering style of the porch, that the glass right of the name has no doors, the row of bollards on the street side. The shield above the name is left out on purpose.

## Roof and rear sides

Seen from the air. Places from `medicine/044` (camera solved, pulled out flat, good to 0.3 m), checked against the lidar of 2018, two oblique aerials of June 2024 and the aerial of October 2025. List: `tools/buildings/roofs/whscab.json` (49 things). Local frame of the model; heights are game heights.

* **Roofing** [M]: grey-brown cap sheet in strips along the front on the main roof, a darker one on the two legs and on the north terrace; grey membrane on the auditorium. No white membrane, only a few bright new patches beside the plant room (2025).
* **Main roof** [M lidar, 044]: the ridge wall is 0.55 m thicker toward the back than before (y 13.1 to 13.65), with upright joints every 3.3 m and louvres; behind it the front row of tiles, a sunken gutter and the rear slope of tiles, all laid out again from the lidar. Plant room of dark concrete x -47.8 to -40.5, y 21.6 to 26.8, tied to the beam in front by two red-brown steel struts high above the roof. The three grey boxes of the older model were never there.
* **Small things** [S]: three ladders, a camera on the corner of the trough, a hatch, a pale box with a pipe, two small caps, seven dark vent pipes, ten drains, brown rings of old puddles.
* **Rear sides** [S 044]: the long wall on Clifton Road and the two legs keep their panel joints right round the corners; the deep trough of the south leg and the end walls are painted white inside; the auditorium shows its concrete steps (thirteen risers), a platform on piers and four low round rims.
* **Guessed** [I]: the section of the two struts, what the pale box is for, the exact shape of the four rims, the colour of the floor of the trough, drains of the auditorium and some of the main roof. In the lidar the piers of the platform end near y -35.9, in the model at -35.4; left alone because the ground is cut for it.

**Sources**: whscab/001, 002, 005, 006; medicine/_037, 044 (an aerial of about 2008, not of 2024: the trees and the neighbours show it); a very small picture of the entrance on Emory's map; lidar of 2018. **Fit**: cameras .4 to 2.3 px; roof median .08 m, outline .29 m. **Blind**: the long blank wall on Clifton Road and the inner corner of the roofs are seen only from the air. **Map check**: the OSM outline (way 40859913) agrees to about .3 m and contains the round tower and the auditorium; it leaves out the low block, which stands 2.4 m in front of it; its name lacks the word "Center".
