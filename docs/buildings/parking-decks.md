# Parking decks

Thirteen decks, all built by `tools/buildings/generate.py` (`gen/deck.py`). None has a drawing or a plan that we could find. What each of them looks like from the air comes from data, not from rules:

| File | What it holds |
|---|---|
| `tools/buildings/gen/deck_tops.json` | One entry per deck, key = number in the map. `table`: lines that replace those of the ordinary tables (towers, stairs, rails, solar roofs, parts read off a picture). `pin`: outlines, towers and entrances where they stood in December 2026. `tops`: rows of places, islands, arrows, joints, walls, posts, lamps, stains |
| `tools/buildings/gen/decktop.py` | Draws the open top deck from `tops`; the keys are explained at its head |
| `tools/buildings/gen/deckparts.py` | Parts that follow no rule: lift towers, half-round stairs, greenhouses, the glass dish, steel lattices, screens; keys at its head |
| `tools/buildings/gen/deck_inside.json` (`deck_inside.py`) | Places along the outer walls of the covered storeys, for cars that one sees through the openings |

Sources: orthophoto of October 2025 (put upright at the height of each deck; what stands h metres over the deck leans h × 0.33 m to the east), lidar of 2018, slanted aerial photographs of June 2024 for six decks, the small pictures of the campus map.

Entrances, doors and footings stay where they are: `pin` and `ordinary/placed.json` hold them, whatever the map or the ground does later. The one new opening is the footbridge from the Whitehead building into Michael Street (31.0, 563.9), floor 13.0, sill down to the bridge at 12.9.

## Roof and rear sides

**Measured on every deck:** slopes of the floors (planes through the lidar, better than 0.1 m, repeated in every storey), rows of places with their slant, spacing and ends, hatched islands, arrows, lamp masts, middle walls, roofs and heights of towers and stair heads. **By rule on every deck:** the grey tone of single slabs, tyre tracks in the bends, oil stains (their places are real where `spots` names them), drains, the lamps under the ceilings, the storeys below the top deck.

| Deck | Measured or seen | Guessed |
|---|---|---|
| Michael Street `way/236930964` | Greenhouse in two gables with whitewashed panes, link, tiled house, white barrels; lift towers, half-round open stairs at three corners, square frame over the north tower | Inside of the greenhouse; how the stairs meet the ground |
| Lowergate East `way/41169856` | West side: tall tower with a column of green glass and small side windows, glass prism beside it, two stair towers with open storeys, roof heights; two stair heads. White bands with two tan boards as rails | West side of the glass prism below 13 m; sill heights of the small windows |
| Peavine `way/40859914` | Solar roofs: panels 1.92 m wide, gaps 0.2 m, direction and outline; round roof on a glass drum, two white towers, small white house | Rows of places under the solar roofs; masts of the roofs |
| Fishburne `way/41556695` | One dark solar roof 51 × 58 m, three stair heads with white roofs, piers as high as the rails, three white boards as rails | Rows under the solar roof |
| South `way/51306581` | Three towers set askew with a high wall, a half-round and a square room (lidar and photograph); red-brown lattices in a zigzag and pale screens on the west side | Screens on the north side; look of the concrete. No picture from the ground was found |
| East `way/887239246` | Twelve tables of solar panels, two towers, cream islands | Sides: no picture found; bays and rails by rule |
| Gambrell `way/41169864` | Tower with a sunken yard for machines and a roof over the lift doors, light stair head, piers that stand 0.6 m over the parapet | Machines in the yard |
| Physicians `way/112921498` | Tower with a tiled hip roof and a pit for machines, spiral ramp round an open well, middle wall, three masts | The open stair at the north-east corner is seen from above and in the lidar only; it hangs 3.4 m over the walk, how it reaches the ground is unknown |
| Children's hospital `way/51313248#deck` | Split levels with two ramps at each end, brick corner at the north-west, two white boxes on it, brick tower in the east | Which places were for patients |
| 1525 Clifton Road `way/98280772` | Slopes, sunken middle, low walls, posts, blue places | All four sides follow the levels, their rails are a rule |
| Ridgewood `way/1268449469` | Four white tower heads, closed parapets 2 m high with openings of 1.1 m between them, piers | Tone of the concrete |
| `way/210894778` | Two levels, brick bands, islands, places for disabled drivers. The low roof is one closed sheet in the lidar and on the photograph; cars reach it from the third storey of the high part through the gap in the wall at (-514.3, 900.9), which the outline of the map shows too | The short slope in that gap (9.93 to 10.4 m); the ramps between the storeys below the low roof |
| `way/887239257` | The southern half (the photograph and the lidar end along a line through the middle of the deck): one level floor at 22.6 without a ramp mouth, closed walls 1.4 m high, the gate in the south-east with its crosswalk, 23 square places along the south wall, the blue one, two masts | The northern half; the storeys below. In truth level aprons lead into both of them from the falling street in front, at (-243.6, 941.2) and (-274.1, 950.9); neither the model nor the ground has these two openings yet |

**Tones.** Measured on the orthophoto of 2025, deck by deck: a lane is at most 2.5 % darker than the places beside it, a cream island is 5-10 % warmer than the concrete, a pale one 2-8 % lighter. The shader of the places darkens lanes by 7 % and the tracks of the tyres by 15 %, so `decktop.py` gives lanes a lighter concrete (`LANE`, `WEAR`).

**Daylight inside.** The kit measures how open a place is within five metres only, so floors ten metres behind the wall came out as bright as the street and looked like bands of blue glass from the air. `dim()` in `gen/deck.py` lowers the openness of everything inside with the distance from the outer wall while the house is saved. At night the lamps light the storeys as before.

**Seen from behind.** A drone looks into every hole of a deck. So `gen/deck.py` also draws the parapet round a ramp that lies as a hole in a level floor, the outer side of a parapet round the roof of a tower, the outer sides of a stair well where it stands inside the storeys, and floors and ceilings right up to the bands of the facade at the middle stage. On the top deck the rails have their inner side. At the middle stage bands, piers, corner posts and closed walls have a dark inner side three millimetres behind the outer one, for one looks through the open storeys at the far wall; two faces with a wider gap show a slit from above, and nearer than two millimetres the export joins them. `tools/buildings/above.py` and `openings.py` tell whether anything large is left (openings.py counts a deck 13 m away only when TOUCH is raised: without its neighbour one looks through the pit of the Gambrell deck at buried walls of Lowergate and the other way round); boards and rails of the lower storeys get their second side when they are packed.

**Where two slopes meet.** Halfway up they pass each other at the same height. `meet=True` in deck_tops.json (South: the aerial shows the wall run on; Fishburne: under the solar roof, taken from South) keeps the wall there; without it there is a gap where cars change over, as the aerial shows at way/210894778. Columns stand only in the piece of floor they belong to, never in a ramp that is cut out of its middle.

**Cars.** `meta.cars` lists the real places of every open top. The game parks cars from the front of the list, so the order is scattered (`finish()` in `gen/decktop.py`): by chance, a little sooner near the doors, places for disabled drivers later; the two tops of Peavine and of way/210894778 share one order. Places in which a lamp, a post or a house of the deck stands are listed as `taken` in deck_tops.json: painted, but without a car. `deck_inside.py` names such places when it finds new ones. The aerial of October 2025 shows hardly any cars up there (shares in deck_tops.json, `full`).

**The lowest storey.** Inside the walls a deck has a floor of its own, below or above the ground outside, so the two never meet by themselves. Below an entrance or the landing of a stair the wall goes on down to that floor, at an inner corner of the outline the inner faces of the two walls meet in a joint, and a kerb covers the slit along the foot of every wall (`gen/deck.py`). Where the ground outside lies higher than the floor of an open bay, a low wall holds it back (`DECK_WALLS=1` prints them all). `pin.least` in deck_tops.json holds the lowest storey where the ground of today would ask for one more, and `pin.aprons` the slab before every entrance, with its length and its heights: the ground is cut out exactly where it lies, so a slab of another shape opens a gap to the street. `node tools/gaps.mjs --decks` walks through all storeys that a visitor can reach and lists every place where one looks out of the model.

**The middle stage** (what one sees from a drone) carries the lines, islands, arrows, masts and rails too, as strips three centimetres above the concrete: nearer than that they flicker.
