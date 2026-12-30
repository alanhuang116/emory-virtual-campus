# Gameplay: a campus to explore freely

**Decision of the owner, 22 December 2026:** no welcome task, no tasks at all, nothing the visitor has to do. They open the page and walk wherever they like; a few key hints at the start are enough.
**And of 23 December 2026:** the very first visit begins with the shortest lesson possible: how to walk, `Q`, `V`, and the whole of it can be skipped.
**And of 25 December 2026:** before the first step everybody is told which picture quality he has, that `ultra` is the best way to see the campus, and to go down step by step should it stutter. Whoever has `ultra` already hears nothing of it.
**And of 26 December 2026:** the lesson also shows the map, and says that it teleports. Whoever points at a spot on the map is asked whether he wants to be there, and then he flies down to it out of the map. A roof refuses, water leads to its shore, and nobody is set down in an odd place.

So the rule for everything here is: **the campus never asks, it only answers.** It plays like a calm open-world game without quests: you always know where you are and how to get
somewhere, and within a minute's walk there is something that reacts when *you* touch it. (The exceptions: the lesson and the card about the quality, both on the first visit only, and the question on the map, which nobody hears who has not pointed at a spot himself.) What does not exist: tasks, journal, tracker, stamps, ranks, records, collections, quizzes,
offers, people who call the visitor over, notices that celebrate something, glowing pillars, coins, cartoon icons. (The games of section 4, which the owner asked for on 28 December 2026, do count points; but only whoever picks one hears of them, and nothing outside them keeps count.)

Types shared by all modules: `src/play/contracts.ts`. If a type is missing something you need, tell main; do not work around it in private.

## 1. The first minute

1. Opening flight, choose a character, **Start**. The visitor stands on the Quad and can go at once.
2. Whoever comes for the first time and does not have `ultra` finds one card in between (`src/ui/finest.ts`): his present quality as five bars, and three ways out of it: **Choose Ultra** (one touch, the campus is made ready behind the last picture and the lesson waits for that), **Keep** what he has (also `Esc`, `B`), **Open Settings**.
   It asks once: an answer is noted in his browser (`emory-campus.finest`), and whoever closes the page without one finds it again. On later visits it is one line for nine seconds, and only while the page chooses by itself and has not chosen `ultra`; whoever has picked a lighter one himself is left in peace. Where a quality of his own choice falls below
   some 25 pictures a second, one line, once, says where to go down a step. What the device cannot hold at all is taken back: docs/ANY_DEVICE.md, "How the page chooses", 6.
3. On the very first visit a small plate near the lower edge teaches four things, one after the other (`src/ui/lesson.ts`): **walk** (`W A S D` or the arrow keys; the keys light up under the fingers), **a gesture** (`Q`), **through whose eyes one looks** (`V`), **the map** (`M`), of which it says at once that it also teleports.
   Each is learned by doing it, in any order, and the yellow rule on top of the plate shows in four parts how far it has come: about ten seconds for whoever follows it. `Enter` ends all of it at once (`B` on a controller, *Skip* under the thumb), what nobody
   tries goes by itself, nothing is held back meanwhile, and it does not come back on later visits. `H` shows every key at any time; a line of keys then stands on the picture for half a minute. On touch the two thumb areas are drawn faintly, and the button that is meant is yellow.
4. That is all. No camera is taken away, no one stops the visitor, nothing else opens by itself.

## 2. On the screen

All of it belongs to the interface (`src/ui`), fed by `UIHost.play: Play`. Settings, *On-screen help*: **Full** (default), **Quiet** (fades when nothing happens), **Off** (photographers).

| Element | What it does |
|---|---|
| **Round map**, bottom left, about 200 px at 1080p | walkways, buildings, player with view cone, route line, places with category icons, bicycles, shuttle stops. Key `Z` cycles the range 90 / 180 / 360 m. The route goal stays on the rim with its direction. With a mouse the key `M` stands on the rim too, below at the right, and makes room when the north or the goal comes past; it opens the large map, from which one can be carried anywhere. |
| **Compass strip**, top | headings, places as ticks with names when looked at, route goal with distance. |
| **Name of the place** | when the visitor enters a place: its name and one line, for six seconds, once per place and visit. `E` opens the page about it. Never over the middle of the view. |
| **Names of buildings**, hold `N` (long press on touch) | names and distances float over every known place in view, as if the visitor asked "what is that?". Nearest and most important first, no overlaps. The most useful thing we can give a future visitor; make it beautiful. |
| **Route**, only when the visitor chose a goal on the map or asked somebody the way | inlaid discs on the ground, turn hints under the compass ("left after White Hall", in 40 m), a small sign over the goal with the distance. Ends on arrival or with `G`. |
| **Drone** (`src/ui/fly.ts`), bottom right | one press, and he sits down and lets it fly. With a mouse it is a round sign across from the round map and made like it, with its key `F`. It always stands there, on foot, on wheels, on a bench, in a talk and in a game (but not in the one that asks where he is), and beside the open menu, where the pointer is free; what is going on comes to its end first. On touch it is a button below the row of buttons, there while he could really start, yellow and with its name until he has flown for the first time, then only its sign. Never with a controller. While the battery is on its charger it says how far that has come, and so does its rim. |
| **Way out of a game** (`src/ui/exit.ts`), top right | *Exit game* with its key `G`, from the first moment of a game to its last: also with an instrument at the eye, over the map on which one guesses, and beside the open menu, where the pointer is free. On touch it stands below the row of buttons, far from both thumbs. While somebody waits for the shuttle it says *Stop waiting*. The menu has a line for it, and on the page *Games* the one that is being played shows it instead of *Start*. |
| **Prompt** | one line for the thing in reach: `E` *Sit*, *Read*, *Ride*, *Board*, *Say hello*. |
| **Talk** | lower third: name, line, up to four answers with keys 1 to 4 (also mouse, pad, touch). The camera moves gently; walking away ends it. |
| **Key hints of an activity** | bicycle: `S` brake and back, `Space` hop, `B` bell, `E` get off. Shown for the first ten seconds of a ride, then only with `H`. What a game needs stands there as long; the way out of it has a place of its own and stays. |

Keys: `WASD`/arrows walk (1.95 m/s), mouse looks, `Shift` run (4.2 m/s, after two seconds growing to 6.2) while it is held, or tapped once until the next stop, `W` twice quickly keep running, `C` stroll (1.3 m/s), `Space` jump (half a metre, at a run in the middle of the stride), `E` use, `V` first or third person (on touch the eye beside the button to run, or two fingers), `M` map, `G` out of a game, no more route, off the bicycle, `N` names,
`Z` round-map range, `Q` gestures, `F` drone, `B` bell, `T` time and weather, `P` photo, `H` help, `Esc` menu, `1` to `4` answers. Everything also with gamepad and touch.

**How he moves.** A key changes at once from left to right, and a hand shakes the mouse ten times faster than anybody can turn round. Between them and the legs stands a person (`src/player/steer.ts`): one change of direction goes through almost at once; whoever wants to
go back comes to a stand, turns and goes; and the more often it goes to and fro, the calmer he gets, straight on or on the spot. He turns with his feet, stays upright in a curve, and only a runner leans into it, a few degrees. A jump out of a stand goes down into the knees
first, a jump at a run is a longer stride off one foot and onto the other, and both end in hips and knees (`src/characters/hop.ts`).

**Stairs.** The body goes up a smooth ramp, the feet stand on the treads that are drawn (`src/characters/feet.ts`, with their list from `tools/characters/treads.mjs`). He slows down before the first edge as anybody would and then takes one tread with every step, or two when he runs; every foot chooses
a place where the whole shoe fits, is lifted over the edges on the way there, comes down flat on the way up and with the ball first on the way down, and stays where it is, also when he stops, turns round or goes back in the middle of a flight. His legs do not cross: a foot that has to go further, or to the side, goes round the one he stands on, along the bend he runs, and before a wall he sees it coming and turns in beside it instead of being thrown aside. The students do the same wherever a visitor is near enough to see their feet (`src/characters/climb.ts`, one to six at a time, by the quality chosen); further away they
only stay on the ramp. All of them keep to the part of a stair that has steps under both feet and no wall in the way (`tools/characters/stairs.mjs`).
The same tool leads the students past the low walls, hedges, posts and benches beside other walks and keeps them away from open edges. Whoever is pushed aside there, or turns round, stops at the edge and goes back; nobody of them steps over it.

**Snow keeps what steps on it** (`src/world/prints.ts`, `src/world/snow.ts`). Every shoe that comes down leaves a print: the visitor's own, those of the people within 21 m of him, and the tyres of his bicycle a line. The last 1,600 of his steps stay (500 to 1,100 on small devices), so he finds the loop he has walked
again; snowfall fills them within a quarter of an hour, and they go when it melts. One measure says how much snow lies at a place, for the prints and for the sound alike: steps and tyres crunch only where there is some, not on ground that cars, a roof or an evergreen have kept bare. The soles are four of our own making, not those of the shoes one sees. Hats, shoulders and backpacks turn white while it snows and are
clear again a minute after the last flake; it lies on cars, buses and bicycles as long as on the ground, but not in a cabin, and whoever drives has wiped the panes.

**Big map** (`M`): search, filters for places, food, bicycles, shuttle stops, art, step-free ways; for every place *Show me the way* and *Teleport there*. Places the visitor has been to carry a small tick, nothing more.
A click, a tap or `Enter` on any spot sets a pin and asks **Teleport here?**, with what the ground there is called and how far it is on foot (`src/ui/there.ts`). One more touch and he is on his way; a click elsewhere moves the pin, `Esc` takes it away. The card stays on the part of the map that can be seen, moves the map a little where there is no room for it, and whatever button it would cover steps aside.

**Where one comes to stand** (`src/ui/arrival.ts` for what the map knows, `src/play/landing.ts` for what the campus knows):

- A roof is refused, in words, and so is everything beyond the campus. The sign of a place or its name leads to the walkway in front of it, with the eyes on the building.
- Water leads to the nearest shore, a roadway or a railway to the pavement beside it, a bridge onto the bridge. Among the unnamed houses at the edge of the campus nobody lands in a private garden, but on the pavement before it.
- From the spot itself outwards in rings, the first place wins that is level, has room for the shoulders, is no planted bed, shrub, stair or closed yard, and from which one can walk away. Then the best view is looked for: free in front, no wall, trunk, rail or low crown between the camera and the visitor. It takes about a millisecond.
- Nobody comes down among people who stand or sit together, nor with one of them before the lens; and whoever walks is not put within seven metres of the place in that moment.
- The place he asked for is the one that greets him, by name and with its card, also where the wall of a neighbour is nearer, until he has walked 14 m from where he came down.
- 900 random points of the map: none ended in water, in a house, in a bed, on a roadway or on the rails.

**The way down** takes a little over two seconds and has no cut in it:

- The page slides away, the lettering goes, and the map itself plunges toward the pin and turns until up is where he will look (`src/ui/dive.ts`). The browser does this part by itself, so it stays smooth while a slow telephone is busy with the new place.
- When the place has been drawn, the campus lies under the map, seen from the same point: every roof, path and crown under its own picture. The map melts away over it, and the lens comes down in one curve to where it belongs, behind his shoulder or into his eyes (`src/player/descent.ts`). It takes a way without walls; where there is only a roof or the deck of a bridge above the place, it is dark for that moment.
- The pin leaves a ring of Emory Yellow on the ground (`src/ui/landring.ts`). It keeps its size on the screen, closes round the place, and runs out over the ground when his feet touch it. He comes down with the lens, arms out, and takes it up with his knees.
- One hears it: three rising notes, the wind, the feet on what lies there, two warm notes. A telephone gives a short tap at the beginning and at the end, a controller a short rumble.
- Any key, finger or stick makes it short; the second half of a double click does not. `Esc`, the map key or a telephone that is turned end it at once, and he stands there. Whoever has asked his system for less motion stands there without all this.

**Suggested walks** are a list on the map page: choosing one draws the route and the stops; leaving it costs nothing. Whoever teleports to a stop, by its name or by its icon, has come there; its card opens, and its narration begins, when he stands there and not on the way down. On a phone the card shows two lines of the text; on one lying down it is a single line, its name and three signs (the voice, the words, the way out), so that he stays in the picture.

**The environment walk** (`environment`, second in the list: *Sun, soil and water*, 环境漫步) is the department's own: 11 stops over about 2.7 km, from the Math and Science Center, where Environmental Sciences has the top floor, to the WaterHub. Each stop speaks of one thing that can be seen there or lies underfoot (shade, ivy, solar panels, a renovated building,
a rain garden, compost, heat kept in the ground, a lawn that is a roof, bicycles, reclaimed water), and no two neighbouring stops share a subject. Every fact has its source in [SOURCES.md](SOURCES.md) (S251 to S269, and S123, S182 and S219), and like the other walks it asks nothing of anybody.

## 3. Things that answer

* **Benches, chairs, low walls, lawns** (`Q`, sit anywhere on grass). Sitting lets the view drift slowly and time run faster if wanted ("stay until sunset").
* **Students**: `E` to say hello. Small talk that fits place, hour, weather and season; *Where is ...?* (they point in the true direction, name the first turn, and the route appears if wanted); *What is this building?*; *What do you like here?* Sixteen of them, invented like all the others, have a name, a major and lines of their own.
* **Voices** (`src/audio/voices.ts`, `src/ui/listen.ts`; how they were made: [credits/voices.md](credits/voices.md)). What people say is heard as well as read, in English and in Chinese, from where they stand, and their lips go with it. Beside the texts about places, works of art and the stops of a walk stands *Listen*: a guide reads them aloud, only when he is
  asked to. There is never more than one voice, and it stops when the visitor goes on, leaves or puts the text away. Nothing is fetched before the first word, and then line by line, some ten to sixty kilobytes each. What is put together on the spot, the way to a door for instance, stays in writing. Every voice was made by a computer and imitates nobody.
* **Bicycles** from the real racks, **shuttle stops**, **frisbee on the Quad**: section 4.
* **Sculptures and monuments**: title, artist, year, what to look for.
* **Doors of landmarks**: what is inside, link to the official page with opening hours. We do not pretend to enter.
* **Notice boards and map kiosks**: general information that stays true, and a link to the official events calendar. Never invented events.
* **Blue-light phones**: what they are for. No alarm is raised.
* **Look at this tree** (`E`, `src/play/treetalk.ts`, `treelook.ts`). Offered to whoever stands still before a trunk, after benches, doors and people. He lays a hand on the bark and looks up to the top, and the picture with him; in first person one sees the hand. The card gives height,
  width of the crown, the probable kind, and facts that each have a source (`data/content/trees.json`). Height and width were measured from the air in 2018; the kind is estimated, and the card says so. Where branches hang low he looks from outside them.
* **The real weather of Atlanta** (Settings, or *Now in Atlanta* on the time-and-weather panel; off by default, and the choice holds for this visit only, so that every visit begins on a fine autumn morning; whoever comes back within half an hour to a page that his phone had closed is still on the same visit, and the campus goes on following Atlanta). Hour, day of the year, moon and weather are those of this moment
  (`src/ui/live.ts`). The nearest airport (DeKalb-Peachtree, ten kilometres north; two others if it says nothing) reports clouds, rain, snow, fog, thunder, wind and temperature; the page asks the US National Weather Service every ten minutes, and only while this
  is switched on. Rain falls as hard as reported, flags and trees follow the true wind, people dress for the true temperature, and the line under the round map shows it. Whoever then chooses an hour, a season or a weather by hand lets go of it.
* **Camera** (`P`): free camera, formats, time and weather at hand; the caption names what is in the picture.

## 4. Activities, all of them only when the visitor starts them

* **Bicycle**: he turns the bars, his shoulders follow them, his eyes are in the bend before them, and the bicycle comes round and leans a little, eight degrees at most: somebody on the way to class, no racer; coasting, brakes, hop, bell; people step aside; no umbrella up there, both hands are on the bars; slower on grass, stairs are refused. There is one way to ride, and it is the fast one: forward alone brings him to 8.3 m/s on the flat, no second key, and on touch the button to run makes room for the eye; into a bend he takes some speed off by himself and goes on behind it, hills are felt. At a standstill he walks it, astride, a foot on the ground on either side (`src/player/astride.ts`): out of the rack, back, or round to one side, the bars first; where something is in the way he lifts the front wheel round. His feet stay where they are put down and the wheels roll as far as he goes: nothing slides, and nothing of the bicycle goes through him: the bars turn as far as his body leaves room, his hips move aside for the inner grip, his foot goes round the pedal on its way up. Leave it anywhere: the stand swings down from under the left chain stay, its foot rests on the ground, and where that slopes the bicycle leans a little more or a little less. It stays there; it returns to its rack when far away.
* **Frisbee on the Quad**: two or three students throw a disc. Stand near and the prompt offers *Join in*: turn to the disc and press `E` when it arrives, hold to aim and let go to throw. The disc really flies (lift, drag, wind). When it begins to rain you throw it back to them, and that was it.
* **Shuttle**: wait at a stop (skippable), get in, look out of the window while it drives a real street, get off at the next or a later stop. Unbranded white and blue. Somebody drives it, others sit in it already, as many as at that hour in any other shuttle; the seat with the best view and those before it stay free.
* **Drone** (`F`, its button on the picture, the last but one of the gestures, or the page *Games*): one movement from the lawn into the air and back (`src/play/drone/`), and the only picture of the campus that may look like science fiction.
  * *Letting it go.* Whoever rides gets off, whoever holds an umbrella folds it. Under trees, below a roof, before a wall or on a street he walks the few steps to where the sky is open and nothing drives, and of such places he takes the first from which he sees it all the way up; or he is told that there is none near him. He sits down (on a bench he sits already), takes the drone out of the side pocket of his bag, unfolds it on his palm and holds it out; it rises from
    the hand, and he takes the controller out of the other pocket (`script.ts`). Meanwhile the lens goes round him and over his shoulder. The drone hangs before him for a moment and
    goes on by itself, back and up; the lens looks after it, follows it into the sky and goes in at its camera while it still climbs, some 15 m above the lawn. So the first picture out of the drone is taken from where one has just seen it fly to, and nothing jumps; it comes to rest at about 18 m and lifts its eye from him to the campus. Eight seconds the first time,
    five and a half later on, three for whoever presses something; and whoever takes the sticks while it climbs has it at once.
  * *Steering.* It flies where one looks, and one hand is enough. The mouse, the right thumb or the right stick turns it and lifts and lowers its lens; ahead (the left mouse button, `W`, the left thumb, the left stick) goes where that lens points, up and down as well, at most 9 m/s steep and 14 with the quick key. From one degree above the horizon to nine below it stays level and passes
    softly into the true direction by 8 above and 20 below, so that one can look a little down on the campus and keep one's height. Two lines on the glass say so at the first flight, for seven seconds. `Space` and `C` and the triggers of a controller lift and lower it straight, without turning the lens, and the line of keys below names them; a thumb has no buttons for it. Beside the pilot the same hand turns it and moves it up and down.
  * *In the air* (`flight.ts`): 12 m/s, 22 with `Shift`, at most 120 m over the ground, as the rules for pilots have it. It keeps its place by itself, answers a little late, leans into every change of speed and drifts in the gusts of the wind there is. It touches nothing: it slides along walls and over roofs, goes round crowns, and under a bridge where there is
    room. The walls that somebody on foot knows end at twelve metres and carry no roofs; therefore the houses have a map of their heights for whoever flies (`tools/buildings/pack/tops.mjs`, `roofs.ts`, 360 KB). It comes from the net at the first flight, while he looks up whether the sky is free.
  * *On the glass* (`src/ui/drone.ts`, all of it in one canvas): heading, horizon, speed, height, the wind, whatever comes too near, the way back, and the names of the houses one can see from there. With a mouse or a controller a line of keys stands below as long as one flies; after nine seconds, when it has been read, it lets the campus show through.
  * `E`, the **laser scan** (`src/render/lidar.ts`): a ring of light runs out from the drone, and behind it the campus is a cloud of points, coloured by height as in a survey from the air; the numbers of trees and houses it has come over are counted from the lists the campus is built from. `V` shows the pilot: he sits there with the controller, and the drone is where it flies.
  * `F` again brings it **home**: over everything in between, and down as it went up. It comes to his palm, he folds it, puts both things away and gets up. Half a kilometre takes six seconds; so time runs faster then, and the picture says how much.
  * *The battery* (`battery.ts`, on the glass `src/ui/cell.ts`). One lasts about four minutes, less at full speed, a little more while it hovers. It stands above at the left: what is in it, the time that leaves, and a golden mark for what the way home takes from where the drone is now. Touched twice it is the button that brings the drone home. Three quarters of a minute before it has to
    turn round it says so, once; the last ten seconds are counted, to be seen and heard; then it flies home by itself, whatever the sticks say, and only the view can still be turned. An empty battery is charged in the bag on the way to somewhere else: some 150 m from where he got up, on foot, by bicycle, with the shuttle or over the map, it is full again, and the campus says so. Until then it
    does not fly, and the answer says how far it still is. Whoever brings it home early keeps what is left. A photograph, the map and the menu cost nothing.
  * With *reduced motion* the lens does not travel: a few still pictures, and nothing flies by itself except the way home.
* **Games** (`src/play/games/`, begun from the page *Games*). `G` or *Exit game* ends every one of them at any moment, and nobody is asked whether he is sure: he can walk on at once while his hands put away what they hold. Only darts are fetched and hung up first, three times as fast, and asked for a second time (*Leave at once*) he is free there too. The best result is kept on this device, and nobody else hears of it. Each game comes from the net when it is wanted.
  * **Where am I?** (`guess.ts`, `guess/`). Five times he is set down somewhere on campus, from easy to hard: twice near something famous seen from an unusual side, twice on an ordinary walk, once at the back of things. He looks round, walks or runs as he likes, and when he has an idea he takes out his telephone (`M`, the large thumb button *Map*, the view button of a
    controller): the map grows out of its screen. A click, a tap, the arrow keys with the space bar, or the left stick with A put a pin on it; `Enter`, the yellow button or X say "this is my guess". What counts is where he stands at that moment; how far he walked is told and costs nothing. Within 12 m there are 1000 points, then 1000·exp(−(d−12)/140), beyond 800 m
    none. The map glides to show both points, a line with the distance runs from his pin to the true place, and the card gives its name and one sentence from `places.json`. Until then nothing in the interface gives the place away. Places are found anew for every game (`places.ts`) and never written down: not on streets, steps, planted beds or decks, nor in glass
    porches or under low boughs. Those of the last three games are avoided, and after dark only places count from which a lit house is to be seen.
  * **Darts** (`darts.ts`, `darts/`): a board on an easel that students have carried out to the south terrace of the Student Center. It stands there only while somebody plays and is taken away when he is out of sight; no such board is known to stand there really. Regulation sizes, scored by where the tip really sticks. Three rounds of three darts against a student; another
    one keeps the score in chalk. Hold the main key to raise the dart, move the aim with mouse, finger or right stick, let go to throw. The ring drifts with breath and tremor, is calmest after 0.6 s and widens after 3 s. One `Thrower` (`thrower.ts`) moves both players. The main key makes the student's turn three times as fast. Over the right shoulder on wide pictures,
    with his own eyes on upright ones; `V` changes it. By night the lamps of the terrace are enough. Not in thunderstorms, heavy rain, strong wind or snow.
  * **How tall is this tree?** (`trees.ts`, `trees/`). Out of the side of his bag comes a laser hypsometer, and he measures five trees of his own choice as foresters do: level distance to the trunk, angle to the foot, angle to the top; height = distance × (tan top − tan foot). Hold the
    main key (or tap *Raise*) and the lens goes in at the eyepiece, about six times as large. Every number comes out of the picture: walls, people, leaves and fog stop the light, and where there is no number the eyepiece says why. Then his height stands beside the tree with that of the laser
    survey of 2018, and the card says where the difference comes from. From a good place the error is one to two percent, from too near far more. Also by night, in rain and snow; not in a thunderstorm or dense fog.
  * **Squirrel chase** (`squirrel.ts`, `squirrel/`). One of the grey squirrels that live on the campus anyway (`src/world/life/squirrels.ts`) is borrowed (`borrow` … `giveBack`): the game says where to and in what mood, the animal keeps its own gaits, climbing and tail. If none feeds within 60 m he is taken to the lawns west of the Quadrangle.
    Within 15 m he goes bent down, 1.12 m/s at most; `Quarry.wary` rises with his pace, his sudden turns and people who run past, and falls while he stands still; at 1, or nearer than 2.5 m, it bolts. It runs at up to 6.3 m/s (14 miles an hour, says Georgia's Department of Natural Resources), weaves, turns on the spot, jumps a low stone when shut in, and after
    seven seconds takes to a tree as soon as it would be there well before him. The chase ends when it is up, or when he has been more than 9 m behind for 1.5 s; then he stops with his hands on his knees to get his breath, while it peeks round the trunk and scolds. Played by a program, half of the rounds lasted longer than 14 s with a player who aims late and 36 s with one
    who thinks ahead. It always wins, and nobody ever touches it. Fingers and controllers get a lens that turns after it, the quicker the nearer it is to the edge of the picture; the mouse is left alone. Only by day, and not in heavy rain. What the card says about squirrels names its sources, and nothing is said about Emory's own, whom nobody has counted.
  * **Soap bubbles** (`bubbles.ts`, `bubbles/`). A bottle out of the side of the bag (or the pocket at the hip of whoever has none), three turns of the cap, and the wand comes up with a film in its ring. A tap blows a string of five to ten small ones; holding the key one large one, 12 to 18 cm, that trembles more and more and bursts when he wants too much; one dip is good
    for three breaths, and he may walk about meanwhile. Seen from outside he turns with small steps until the ring stands clear of his head, and the lens glides nearer; out of his own eyes he sees his hands. The bubbles fly with the real wind and with air that flows round people, thin at the top and break after 8 to 30 s: sooner in sun, later in damp air, at once on
    grass, leaves, walls, people, raindrops and each other; they freeze only from −5 °C down. They are drawn after the finished picture, at full size and with the depth of the same frame: two mirrors each in the colours of a soap film, worked out from the spectrum, showing a small picture all round that the campus itself paints, and the sun and the nearest lamps
    exactly. One draw call, at most 150 (medium 60, low 45, mini 32). Students look up, point, laugh and put out a finger, and birds on the lawn flit aside. Not in a thunderstorm, and not on a bicycle.
* **Gestures** (`Q`): wave, cheer, clap, point, sit on the grass, selfie; and at their end the drone and the page of games. People nearby answer.

## 5. People

Beyond the crowd: they look up when you run past, wave back, step out of the way, put up an umbrella when it rains or run for it, sit where the sun is in winter and in the shade in summer.
Groups fall silent and greet when you join. At class changes the walkways fill. Somebody plays frisbee, somebody reads. Nobody walks up to the visitor or calls them.

**Where they come from.** Along the walks, from somewhere the visitor cannot see, and they leave the same way (`src/characters/town.ts`). The buildings have no rooms, so nobody comes out of a door or goes into one: whoever appears does so at least 14 m from the next door, the last metres from a walk to a
door belong only to the route of the visitor, and ways that end at a wall are no ways for a stroll. Nobody appears or vanishes in plain view within 90 m; friends come and go together, so one of them in sight is enough for all to stay. How many people came, how far from the visitor and how near to a door was counted at twelve places.

**What they wear** (`src/characters/clothes.ts`, `tools/characters/clothes.json`). Everybody is dressed for the weather and for what they do. 26 of the 64 people have several sets of clothes, 156 in all, so the same face is met in shorts in July and in a parka in January.

* *Warm or cold.* The game reckons with 28 °C on a summer day, 18 in spring, 17 in autumn, 5 in winter and −1 in snow, six degrees less at night and three less in rain. Every set of clothes is made for a part of that: T-shirts, shorts and skirts for the summer; shirts and jumpers with long trousers for a mild day;
  jackets below about 13 °C; quilted jackets, parkas and coats below about 7, some with a knitted cap and gloves. Towards the end of its range a set is seen more and more seldom, and beyond it nobody wears it: no bare arms in winter, no coat in summer.
* *Rain.* Rain jackets with the hood down the back, one in three of them with an umbrella as well; nearly everybody else has one. What they do in it is told below.
* *Sport.* Shirt, shorts and knee socks for a kickabout; when it is cool, sleeves and tights under them. Leggings, joggers or shorts with a T-shirt and trainers for yoga, a dance, a run with friends and whoever throws a football or a disc; track suits and hooded jumpers on cool days. No club, number or maker's mark is on any of it.
* *When it changes.* As evening comes or rain begins, people change where nobody looks. When the visitor chooses another season, those in the picture fade over to other clothes within some seconds, while the trees change as well; whoever finds nothing to wear yet stays away until it is there. The passengers and drivers of shuttles and cars do the same.
* *The visitor's own figure* puts on a coat in winter and in snow and a rain jacket in the rain (all but one of the 27 to choose from), and takes them off again.
* *Who is there.* Nobody meets the same face twice within 26 m, whatever it wears; where people play or practise together 14 m will do, in other clothes.
* *What it costs.* Only what the weather asks for is downloaded: about 50 KB for a person far away, another 170 for one who comes near.

**When it rains** (`src/characters/npc.ts`, `shield.ts`; the visitor: `src/player/shelter.ts`, `src/characters/brolly.ts`). It does not begin for all in the same second: within some five seconds one after the other takes out an umbrella and opens it, gets up from the lawn, or starts to run; when it stops they take as long to notice.

* *Whoever has no umbrella runs*, the harder it rains the faster: at about 3 m/s in ordinary rain, 3.4 in a storm, bent forward a little, nearly half of those without a rain jacket with a hand over their head. Friends run together. Stairs slow them down as they do anybody, at the kerb they look as always, and they see others from farther away,
  so that nobody is run into. Under a roof they walk, and some wait there for a while. Those who train run on as before.
* *Whoever has an umbrella walks*, those who are late too. Friends keep a little more room between them. Somebody who stands alone under an umbrella, or waits for a shuttle with one, stays; everybody else goes. In a wheelchair one goes a third faster, and the friend beside it has the umbrella.
* *The visitor's figure* takes an umbrella out when it rains and there is no roof overhead, opens it before the chest and holds it in the left hand: standing, walking, running, in a jump, on stairs, on a bench, for a selfie with the phone in the other hand. Under a porch it is closed after a moment and carried; some seconds after the rain it is put away. On a bicycle,
  in a shuttle and while a disc is thrown there is none. Leaves are no roof, and snow is no rain. In first person no more than the rim is seen at the upper edge of the picture, and one hears drops on the cloth, softly.

**What they do together** (`src/characters/doings.ts`, `pastimes.ts`). Two throw a football and friends look on. Some stand in a ring and kick a ball from one to the next; whoever stands with them for a while gets it too, and whoever runs into it sends it off. Yoga on mats in the morning, a fitness class
on the soccer field, dancers who rehearse beside a loudspeaker, couples who dance salsa, a class that sits on the grass around a teacher with a flip chart, student groups at their tables before the Student Center where passers-by stop for a while, friends who take a picture of each other.
At the two coffee carts somebody sells, others wait in line and passers-by join them; whoever has had their turn stands aside and drinks, or goes on with the cup in their hand. Now and then three to five friends run past together.

* *Movements.* Every one was played by somebody once and recorded; nothing is keyframed. Those who dance or throw together were recorded together, so their hands really meet and the ball leaves one pair of hands and arrives in the other. A clock drives them, so nobody falls out of step however seldom somebody far away is looked at.
* *Where.* Twenty-odd places (`PLANS`), each level, off the ways and looked at one by one: the Quad and its terrace, the lawn of the library, Asbury Circle, the walk before the Student Center, McDonough Field, the soccer field, the trees beside the Math & Science Center, the lawn of the School of Medicine. Passers-by go round them.
* *When.* By daylight, in dry weather, the hours such places are used; some of it also on a dry winter day. When it begins to rain they leave, in twos and threes. They and their things are there before anybody can see the place, and go when nobody looks.
* *What we know.* That students read on blankets, play frisbee and football on the Quad ([Emory Wheel](https://emorywheel.com/?p=19746)), that classes outdoors belong there ([Emory Quadrangle](https://rsvp.emory.edu/quadrangle/index.html)), that student groups have tables at the Student Center ([tabling](https://studentcenter.emory.edu/reservations/tabling.html)), and that Asbury Circle is where the campus meets
  ([Wonderful Wednesday](https://lead.emory.edu/programs-and-events/traditions.html)). Which group is there at which hour is invented; none has a name and none is announced (section 3).
* *What it costs.* They come on top of the crowd, up to three for every ten of it; the movements are 1.1 MB in six files, fetched one after the other once the visitor looks round.

**On the streets** (`src/world/props/traffic.ts`, `crossings.ts`, `src/play/riders.ts`). Cars, pickups and shuttles on the real lanes, more by day and few at night.

* *They let people cross.* Wherever a footway or painted stripes lead over a lane, both sides ask the same list: whoever drives sees who is on the road or about to step on it and stands 1.9 m before the stripes; whoever walks sees who is coming, waits at the kerb for those who cannot stop any more and for the
  lights, and looks at the driver before they go. Nobody stops on the stripes, and nobody brakes harder than he has to. The visitor counts like everybody else, on foot and on a bicycle, and the shuttle he rides in keeps the same rules.
* *Somebody is inside.* A driver at every wheel, both hands on it, who looks where he turns, now and then into a mirror, and at the one he waits for. In the shuttles passengers look out, read their phones or talk to whom they are with; more of them when classes change. They are people of the crowd on seats that move:
  they get in while the vehicle is too far away to look through its panes and leave it when it is that far away again. Nobody gets on or off while the visitor looks on.

## 6. Life

Grey squirrels on the lawns that sit up, run in bursts and climb the nearest trunk when you come close; robins and crows that peck and take off; pigeons at the plaza; a hawk high over the Quad on clear days; butterflies and bees at
flower beds in summer; fireflies in June; crickets and tree frogs at night. All instanced, animated in the vertex shader or with a few bones, silent where nobody is.

Things come and go as well. On a dry day blankets lie on the lawns, bags and laptops on tables and benches, and two coffee carts stand at McDonough Plaza and Asbury Circle; when it rains or snows and at night they are gone. They go in and come out where the visitor does not look,
or at once when somebody changes the weather or the hour by hand (`"when": "fair"` in `data/geo/props.json`, `outside` in `src/world/props.ts`).

## 7. Who builds what

| Part | Files | Owner |
|---|---|---|
| Contracts, wiring in `src/game.ts` | `src/play/contracts.ts`, `src/play/boot.ts` | main |
| Talk, directions, markers, sights, photo captions, saving | `src/play/play.ts`, `talk.ts`, `directions.ts`, `photos.ts`, `interact.ts`, `save.ts` | gameplay |
| Bicycle, frisbee, shuttle, gestures and feel of the player | `src/play/bike.ts`, `frisbee.ts`, `shuttle.ts`, `riders.ts`, `src/player/*` | activities |
| Drone, laser scan | `src/play/drone/*`, `src/ui/drone.ts`, `src/render/lidar.ts` | drone |
| Squirrels, birds, insects | `src/world/life*.ts` | wildlife |
| Everything on the screen, sounds | `src/ui/*`, `src/audio/*` | interface |
| `Stage`, `Actor`, `AvatarMoves`, reactions | `src/characters/*` | characters |
| `PropSpots` and the models behind it | `src/world/props*.ts`, `tools/props/*` | props |
| `places.json`, `art.json`, dialogue, visit pages | `data/content/*` | content |

Every hook is optional: the game keeps running without any neighbour's part.

What an activity needs for a while comes from the same library as everything that stands on the campus: `props.thing(type, colour, solid)` makes one (a mat, a ball, a tent; `solid`: the visitor walks round it), `props.lay` puts it on the ground as it slopes there, `visible` hides it, `props.release` gives it back.
`props.clear(x, z, r)` tells whether a piece of lawn is free, `props.placed(type)` where the placed ones are and whether they are out at the moment. The models are in `tools/props/lively.py`.

## 8. Rules

* **Budget** for all of this at `medium`: 0.05 ms GPU, 0.4 ms JS, 20 k triangles, 8 draw calls on top of the budgets in `ARCHITECTURE.md`; 1 MB download.
* **Saving**: one versioned entry in `localStorage` (`campus.play`), written at most every two seconds; everything works when storage is blocked.
* **Comfort**: camera moves are short, eased and off with *reduced motion*; text at least 15 px; all colours also readable by shape.
* **Truth**: what is said about Emory is sourced. What is invented is recognisably a person's small talk.
