# Any visitor, any device

The goal: **whoever opens the page, on whatever they have in their hands, moves over the campus smoothly.** Realism stays the aim on every
device; what changes is how much of it is computed while one walks and how much was computed before.

## What a visitor gets

| Class | Examples | What runs |
|---|---|---|
| No WebGL 2 or no WebAssembly, or hopelessly slow | very old PC, remote desktop, blocked graphics driver, phone of 2015 | **the campus in pictures**: views computed in advance with the full lighting, one steps from place to place; the first after 2 s |
| `mini` | computers of 2012 and before; whatever is too slow for `medium` | the living campus, smallest version |
| `low` | whatever has 3 GB of memory or less: a phone would close the page if it wanted more | the living campus |
| `medium` | the few that are too slow for `high`: cheap phones (Galaxy A13, Moto E), the cheapest Chromebooks; whoever has told the browser to save data | the living campus: real lawn, 190 people, soft shadows, light between things |
| `high` | **ordinary phones** (iPhone 11, Galaxy A52), tablets, laptops of 2015 to 2020 (Intel HD/UHD 600): light make | everything: denser lawn, 330 people, clouds with depth |
| `ultra` | **ordinary laptops** (UHD 700, Iris Xe, Apple M1 and later) and **new phones** (iPhone 15, Galaxy S23): light make (below). Every graphics card: in full | everything at its finest, 440 people; a strong card draws two pixels for every point of an ordinary screen |

The numbers of people are those of a quick processor. A slow one gets fewer, down to 45 of 100 (`crowded()` in `src/core/quality.ts`): people are what keeps it busiest, and the picture stays as fine as it is.

**The richest campus that still moves well** is the aim, and that is what everybody gets who changes nothing. Until 22 December 2026 sixty pictures a second came before everything else; since then the page begins one or two qualities higher, on phones as on
computers, and since 23 December **nobody who chooses nothing sees less than `high`** unless the device really cannot carry it. Without a graphics card that means 30 to 60 pictures a second in place of 60, on laptops of 2015 a little less; with one it stays at 60. Whoever likes it
smoother or finer chooses one of the five in the settings.

Every class sees the same first thing: a view of the starting place that was **computed in advance** and can be looked around in after
one or two seconds; one can even go on from there, picture by picture. The living campus is built behind it and takes over at the same spot, in the same light, without a cut.

## How the page chooses

Everything is in `src/core/quality.ts` and `src/core/engine.ts`.

1. **Before loading**, `bench.ts` times a small piece of work on the card and on the processor (0.2 s): so many times slower than the development machine. With `COST`, what a busy frame of every quality takes there, and the real number of
   pixels of this screen, `best()` takes **the quality that looks most like the real place while the picture still moves well**. That is `budget()`: 60 pictures a second as long as the picture is crisp, and fewer the smaller it is drawn, down to `targetFps` (28 at
   `medium`, 36 at `high`, 44 at `ultra`; in the light make 28 and 36). A richer campus in a softer picture beats a poorer one in a crisp picture, up to a point (`GIVE`, judged by eye): with about half of the pixels along a side the richer one still looks more real, because the picture chain
   builds the full picture from several frames. **Below `high` (`LEAST`) it goes only where a frame of `high` would take the card more than 35 ms or the script more than 22 at the smallest size of the picture (`BEAR`)**; then `medium` up to 42 and 26 ms, and only after that what still moves well.
   Little memory sets an upper limit (`highest()`): what the browser calls 2 GB (up to 3) `low`, 4 GB `high`; so does a visitor who has told the browser to save data (`medium`); `ultra` on a phone or tablet only where it is as fast as those of the last two or three years, which have the memory for it. `ultra` needs 1.1 times the speed
   (`SPARE`): the test is not better than that, and the programs of a second quality cost a first visitor some seconds.
   **The light make** (`LIGHT`): whatever has no graphics card of its own gets `high` and `ultra` with the same trees, people and light, but without four samples for a pixel, with smaller shadow maps, the shade between things in every second frame, and at `ultra` a lawn that ends
   at 48 m, the clouds of `high` and fewer leaves one by one. That saves two fifths of a frame and 100 MB, and hardly anything is to be seen of it. Devices that are only just quick enough for `high` (from 80 times slower on) get a little less of what grows (`SPARING`). Tried and given up: fewer blades
   and leaves in a small picture. With half of them the lawn looks flat even at 350 lines, and only a tenth of the fixed part is won. **A strong graphics card** (about a GeForce RTX 3060 and up) on a screen with one pixel for a point draws `ultra` 1.5 to 2 times as large as it is shown (`minDpr`): paving, window bars and leaves stay clear while one runs.
2. **Behind the start picture**, `engine.settle()` times real frames of the campus at two sizes of the picture. That tells what depends on the number of pixels and what does not. It then sets quality and size once, before anybody sees the campus.
   Too rich a quality is changed at once, and so is too poor a one: a richer one that would hold is made before the visitor sees the campus, unless this device has come down from it within the last week (`campus.auto.3` in localStorage; up to `high` it is tried again all the same).
   It also learns how often this browser draws at all: 30 times a second when a phone saves its battery. Firefox and Safari do not time the graphics card; there the page waits for each of these frames instead (`PerfProbe.hard`).
3. **While one walks**, the governor moves the size of the picture in small steps, never the content. Down to three quarters of the size it holds 60 pictures; below that, detail and frame rate give way together, down to `targetFps` at the smallest size.
   Only when even that does not help for some seconds, or the script is too slow (from `high` downwards: only below some 22 pictures a second), a lighter quality is made ready while the last picture stays (as a still in front of the canvas, `still()`: the canvas is cleared and drawn on for practice). That takes 2 to 10 seconds in which nobody can walk, so it must be worth it: in browsers that do
   not time the card the measured time is only a hint (much too long while anything else is busy), pictures that come in time overrule it, and the change needs three times as much patience. Firefox on Windows makes its programs one after
   the other (12 to 18 s until the campus stands; the finer programs of the buildings are left out there), so beyond `high` it needs 1.4 times the speed, and it practically never changes by itself.
4. The visitor can choose any of the five qualities in the settings, on every device; then only the size of the picture follows the device. The pictures cannot be chosen (until 23 December 2026 they could): the campus is there to walk about in.
   On the first visit a card says which quality the page has chosen and recommends `ultra` (`src/ui/finest.ts`, docs/GAMEPLAY.md). A choice made while the campus is still being built counts as well: it is taken up between two steps (`suit()` in `src/main.ts`), so nothing is made ready twice.
   Whatever quality comes next begins with the size of the picture that this device should be able to hold (`begins()`: the pace that step 2 has measured, and what the last frames have taken). Until 25 December 2026 it began with the full size, and on an imitated middle phone `ultra` needed
   four seconds with ten to sixteen pictures each until the governor had found the right one.
   His own choice is never changed because it is slow. Where step 3 would go down, he is told once that the settings have a lighter one (`quality:strained`; an imitated cheap phone in `ultra`: 15 pictures a second, and the line after some six seconds).
5. **A device on which even `mini` would stumble stays with the pictures.** Mostly step 1 knows that beforehand. Where the test was wrong, the first four pictures of the campus tell (`Game.warm`, `crawls()`), or step 2 (`hopeless()`): then the living campus
   does not take over, the visitor goes on in pictures where he is, and for a week every visit on this device begins with them. When the graphics system is lost while the campus is being built, a lighter quality is tried once, and after that the pictures come, as they do when it is lost for the third time
   within five minutes later on. They do without the graphics system then: Safari may stand still for long when it is asked again.
   A link on the opening page of the pictures and the qualities in the settings lead to the living campus all the same; whoever has chosen that is never sent back.
6. **A phone or tablet that has not got the memory** says nothing: it closes the page, and the browser loads it again in the same tab. So a note lies in the store of that tab (`campus.open`) as long as the campus is to be seen, and goes when the visitor leaves,
   reloads or looks at something else. A page that finds it begins one quality lighter, and for a week no richer one is tried on this device, however fast it is (`most`). The same when the phone takes the graphics system from the page while he is looking at it.
   This holds for a quality of his own choice too, or it would end the same way at every visit: the page chooses by itself again from then on, one quality lighter, and one line tells him so (`Engine.eased`). iPads that call themselves a Mac count as tablets here (`closes()`).

## Budgets

Graphics times are those of the development card (RTX 4090), measured with `tools/tiers.mjs` at five busy places: fixed + per million pixels drawn + per million pixels shown. A cheap phone or an old Intel laptop needs 100 to 180 times as long, a middle
phone 90 times, an Iris Xe 20 to 45 times. Script times are those of the development machine while running (`tools/parts.mjs`, `tools/laptop.mjs`); a middle phone needs 4 times as long, a cheap one 8 times.

| Whole picture | `mini` | `low` | `medium` | `high` | `ultra` |
|---|---|---|---|---|---|
| graphics, ms, December 2026 | 0.071 + 0.062 + 0.015 | 0.110 + 0.054 + 0.044 | 0.25 + 0.083 + 0.055 | 0.46 + 0.13 + 0.09 | 0.86 + 0.14 + 0.10 |
| in the light make | | | | 0.355 + 0.10 + 0.064 | 0.53 + 0.112 + 0.062 |
| limit for the fixed part | **0.09** | 0.13 | 0.3 | 0.5 | 1 |
| pixels shown at most | 0.8 million | 1.1 | 2.4 | 3.8, light 3 | 8.4, light 4.5 |
| script of a frame, ms | **≤ 2** | ≤ 2.7 | ≤ 4 | ≤ 4.5 | ≤ 5 |
| draws, with multi-draw / without (Firefox, some phones) | ≤ 32 / 90 | ≤ 50 / 200 | ≤ 75 / 350 | | |
| triangles, shadow maps included, mean of the frames | **≤ 300,000** | ≤ 600,000 | ≤ 1,330,000 | | |
| WebGL calls of a frame (`calls.mjs`) | ≤ 500 | ≤ 750 | ≤ 1,200 | | |
| memory on the graphics card (`memory.mjs --dist`) | **≤ 130 MB** | ≤ 220 MB | ≤ 430 MB | light ≤ 620 MB | light ≤ 690 MB |
| memory of the page's process (`footprint.mjs`) | **≤ 400 MB** | ≤ 550 MB | ≤ 750 MB | ≤ 750 MB | ≤ 750 MB |
| download before the first living picture | **≤ 11 MB** | ≤ 18 MB | ≤ 26 MB | | |
| programs | ≤ 45 | ≤ 70 | ≤ 85 | | |

On the Quadrangle, the richest place, the mean was 205,000 triangles at `mini`, 417,000 at `low` and 1,326,000 at `medium` on 30 December 2026. At `medium` every second frame also draws the wide shadow map, so 1,090,000 and 1,560,000 take turns:
houses near by throw their shadow there in the finest level, in which they are seen. The middle level has flat walls and would put every window that is set back into a shade that is not there. The finer shadow costs 0.04 of 1.5 ms on the
development card. `__perf.sample` tells the triangles of its last frame only: take several samples, or count frame by frame.

Shares at `mini`. µs and triangles include what the module draws into shadow maps.

| Module | µs | draws | triangles | graphics memory | download before the first step | script, ms at `--slow 4` |
|---|---|---|---|---|---|---|
| trees, shrubs, lawn, cover | 60 | 6 | 90,000 | 25 MB | 2.2 MB | 0.8 |
| ground | 25 | 4 | 90,000 | 22 MB | 2.0 MB | 0.5 |
| buildings | 30 | 8 | 80,000 | 30 MB | 2.5 MB | 0.8 |
| people (with poses) | 10 | 3 | 9,000 | 12 MB | 0.9 MB | 1.0 |
| props, traffic | 8 | 3 | 14,000 | 8 MB | 0.6 MB | 0.4 |
| animals | 2 | 1 | 1,000 | 1.5 MB | 0 | 0.2 |
| sky, clouds, weather | 10 | 2 | – | 6 MB | 0.1 MB | 0.5 |
| picture chain | 25 | 3 | – | 14 MB | – | 0.4 |
| player, bicycle, shuttle, camera | – | – | – | – | – | 0.8 |
| interface: compass, round map, hints | – | – | – | – | – | 1.0 |

`low` gets twice the shares of `mini`, except where a module is already below that. Whoever stays under a share leaves room for others; whoever cannot,
says so with numbers.

**How to get there: leave out what nobody notices on a small or poor screen, in this order.** Work repeated every frame although nothing changed
(maps, poses of people far away, shadows of things that stand still) → things hidden behind buildings → detail smaller than two pixels → pieces of grass, litter and
gravel → cheaper shading (one texture instead of three, no relief, no rooms behind windows, a single view of a far tree instead of three blended) → fewer things.
The last thing to go is what makes the place recognisable: buildings, paths, big trees, people. It must still look like a photograph, taken with an old phone.

## What every phone can do

`tools/limits.mjs` checks these. They hold for **all** tiers, because a new phone runs `high`, and the fastest `ultra`.

* WebGL 2 can be relied on. Nothing beyond it can: `WEBGL_multi_draw`, 32-bit float with smooth sampling, anisotropy, timer queries, parallel compiling, S3TC and BPTC may all be missing
  (KTX2 files are turned into ASTC or ETC2 there; **no texture may exist only as S3TC/BPTC**).
* At most **200 uniform vectors** in a fragment program (Snapdragon phones stop at 224) and 200 in a vertex program. Tables belong in a texture or a uniform buffer.
* At most 16 textures in a program, 15 varyings, 16 attributes, textures of 4096, 256 layers.
* `highp` where a position, a distance or a time is computed; phones really use 16 bits for `mediump`.
* Phones draw in tiles: every change of the render target costs a full copy. Join passes; clear or invalidate what is not needed again.
* No `readPixels`, no waiting for the graphics card while somebody walks.
* While the campus is being built, work goes to the card in portions, with a mark (`fenceSync`) behind each: the next portion follows when the last but two is done (`Portions` in `src/core/pace.ts`). **A mark behind mere uploads or
  compiling is reported after 250 ms in Chrome and never in Firefox and Safari** as long as this canvas draws nothing. One point drawn into a small unseen framebuffer in front of the mark, and all of them report it within 5 to 15 ms.
  That alone took the start in WebKit from 33 to 19 s and a change of quality from 40 to 6 s. WebKit on Windows now and then keeps the last marks to itself until something more is drawn behind them; a change of quality while
  somebody plays then stood for half a minute, until the time was up. So whoever waits draws another point whenever nothing has been reported for 50 ms: 1 to 2.5 s. Whoever needs a mark takes `Portions`.
* Between Windows and the card stands Direct3D: numbers without normalising in attributes that a program reads as `float` make it compile the program a second time at the first picture (use `uvec4` with `gpuType = THREE.IntType`, or normalise).
* A phone may take the graphics context away (switching apps, too little memory). The page then starts again by itself; nothing may throw in between, or go on building. The browser's own word (`webglcontextlost`) comes late, up to half a minute in
  Safari, and until then everything new is null there, which three.js cannot take. So `Engine.taken()` stands before everything that draws or makes something, and whoever notices first tells the page. `check.mjs torn` takes the graphics system away at every stage.

## Old browsers

The build is made for Safari 14, Firefox 78, Chrome 87 and later (`build.target` in `vite.config.ts`). What those lack is added in `src/core/old.ts` (first import of the page and of every worker): `at`, `findLast`, `structuredClone`, a wrong clock
in old Safari; files are unpacked by `src/core/inflate.ts` where the browser cannot (Safari before 16.4, so iPhones that stay at iOS 15). Not to be used without a way round: `scheduler`, `WeakRef`, `OffscreenCanvas` with WebGL, `Array.prototype.toSorted`,
regular expressions that look behind, class fields that rely on being defined after the parent's constructor. `tools/browsers.mjs --driver DIR` runs the visit in an old engine.

## Links opened inside another app

LinkedIn, WeChat, Instagram and many others show a link in a browser of their own: on an iPhone the engine of Safari, with whatever rules the app lays down. On 28 December 2026 the film page stood still there (iPhone 17 Pro, LinkedIn): a crossed-out
sign in place of the film, although the same film played when it was opened by itself. An app with a web view in Apple's simulator, tried with one setting after the other, gave that very picture only with a **rule that forbids media inside pages**
(`WKContentRuleList`, resource type `media`). Strict mode, lockdown mode, films that may not start by themselves, a page that is loaded before it is shown: all of them play. That LinkedIn has such a rule is our conclusion; LinkedIn has not said so. With the ways below the film plays there again: tried by hand on that phone the same day.

Under this rule, in iOS 26.5 and 27.2:

| What the element is given | |
|---|---|
| the address of a file, of a list of pieces, of a subtitle file, or `blob:` | refused at once, error 4 |
| a file as an object (`srcObject = blob`) | says nothing and never begins |
| a source as an object (`srcObject = new ManagedMediaSource()`), filled with pieces by hls.js | **plays** |
| the whole file written into the address (`data:`) | **plays**, for sound and for subtitles |

What a page fetches itself is not touched by it. So:

* **The film pages** go through the ways one after the other, from the press on the button on: Safari's own list of pieces, the one file, pieces that the page fetches and hands over as an object, and last the film opened by itself. What was refused before
  the press does not count. After nine seconds without a picture a line under the film leads to the file; the few signs behind it say what was refused, so that a screenshot is enough to find the reason.
* **The music** (`src/audio/music.ts`), the only thing on the campus that plays through an element, takes its second way when the first is refused with error 4. `tools/audio/music-check.mjs --forbidden` plays a visit under such a rule. Steps, voices, birds and rain are unpacked by the page itself and never meet it.
* Whatever is to play through `<video>` or `<audio>` in future has to be tried under such a rule as well.

**The sheet.** LinkedIn shows the page in a sheet that a finger can pull down and away. Until 28 December a finger that moved down on the map, on the picture to look around in, on the dial of the day or in photo mode would have taken it along and in the end closed the visit. Tried
with a real sheet and real fingers in the simulator (iOS 26.5): `touch-action: none` alone does not help, the sheet follows for 207 to 359 pixels; a touch that the page takes for itself (`preventDefault()` on `touchstart`) leaves it where it is. `keep()` in `src/ui/press.ts` does that
for everything that the style sheet marks with `touch-action: none`, walking and every button for a thumb included. Such a touch makes no click and moves no focus, so those places listen to pointer events. Texts and lists that are longer than the screen stay with the browser.
`tools/play/fingers.mjs` goes over every screen point by point and names what the page has left to the app.

**What else is missing there.** A web view inside an app has no service worker: a second visit fetches again what the ordinary cache has not kept, and there is no visit without a line. Full screen, sharing and the lock screen's card for the music may be missing too; nothing depends on them.

## Shared values: one block for all programs

Setting the same uniforms again for 40 to 80 programs in every frame took a slow phone a quarter of its script time. So (`src/render/share.ts`, `globals.ts`):

* All shared **values** (`uEmTime`, `uEmWind`, `uEmSunDir`, the shadow matrices, the lens …) lie in the uniform block `EmShared`, filled once in a frame. Get them by including `EM_PARS` (values, textures, functions) or
  `EM_SHARED` (values only). **Never declare `uniform … uEmSomething` yourself**: the program would not link.
* Shared **textures** stay ordinary uniforms: spread `...G` into the uniforms of a hand-written material. They keep a texture unit of their own (16 and up), so nothing is bound again.
* Whoever changes a value of `G` **while a picture is being drawn** (between shadow maps, before a picture of their own) calls `flushShared()` before going on. Before every `renderer.render` it happens by itself.
* A new shared value goes into `G` **and** into `BLOCK`; both in `globals.ts`.
* A hand-written material that is drawn with the visitor's lens only, never into a shadow map or a flat picture, puts `EM_LENS_VERTEX` (vertex) and `EM_LENS` (fragment) after `EM_PARS`: `viewMatrix`, `projectionMatrix`,
  `cameraPosition` then come from the block and three.js no longer sets them. Materials that go through `injectCore` have that already.
* Shadow matrices are `uEmCascade[ i ]`, with bias, lift, size and the lift of houses in `uEmCascadeFit[ i ].xyzw`; do not declare `directionalShadowMatrix`.
* Objects with nothing to draw (`_multiDrawCount`, `instanceCount`, `count` or `drawRange.count` of 0) cost nothing: `share.ts` drops them before a program is set up.
* `flat` values must be the same at all three corners (Direct3D takes the first, WebGL the last; asking for the last costs a fifth of the frame on every Windows machine).

## Memory

Phones close a page that wants too much, without a word. So: hand a buffer or a decoded file over to the graphics card and **let go of the copy in memory** (`onUpload`, transfer instead of copy, no cached `ArrayBuffer`),
keep numbers in the smallest type that will do, load the `_top` and `_late` files only from `medium` upwards, and free what a smaller tier does not use.

Whoever leaves the page gives the graphics context back at once (`pagehide` in `src/core/engine.ts` and `src/views/view.ts`): Firefox otherwise keeps the campus of every visit, measured about 1 GB more with each reload.
A page that only goes into the browser's store for "back" (`persisted`) keeps everything and goes on when it is shown again. The note where he was, with the picture of what he saw last, has to be taken before the context goes.

## Tools

| | |
|---|---|
| `node tools/laptop.mjs --machine phone-weak,phone,phone-new,tablet,laptop-old,laptop,laptop-new,desktop --dist DIR` | plays on an imitation of a device: steps of the start, what quality the page chooses, how smooth it runs, every long frame with its cause, whatever the page said to him; `--own ultra` with a quality of his own choice, `--then ultra` when he chooses it on the campus: second by second how soon it moves well; `--trace 12` also what the browser did. Slow graphics units are not equally slow in everything: `--still 0.6` (as it is) makes the part of a frame that does not depend on the number of pixels 0.6 times as slow as the rest, `--still 1` is the worst case |
| `node tools/visit.mjs` (through `browsers.mjs`, `safari.mjs`) | one visit, the same for every browser: start, walk, run, jump, places, rain, snow, night, another quality, map |
| `node tools/browsers.mjs chromium firefox webkit --dist DIR [--size 390x844@3 --touch] [--query auto] [--short] [--driver DIR]` | the visit in other browsers, also old ones |
| `node tools/devices.mjs --dist DIR` | 34 visitors with their screens, languages and ways of steering, with pictures |
| `node tools/flaky.mjs` | bad lines and missing files: every part of the campus may fail without stopping the rest, and program and style sheet of the beginning may break off twice each |
| `node tools/again.mjs --dist DIR` | a second visit, the way to the film and back, and a visit without a connection |
| `node tools/views/render.mjs` | takes all pictures of "the campus in pictures" again: the start and the net of places; before every release, about twelve minutes with five pages of a browser (2 GB each on the graphics card); `--only start` for the first one alone, `--only cox-hall,w012` for single places. `--most 77` is the room in MB for all of them: what is left goes into finer pictures for large screens. At the end it lays all places out on sheets in `.cache/views/sheets` (`node tools/views/sheets.mjs`): look at them before a release, the spots are chosen by rules |
| `node tools/views/check.mjs [start,early,…] --dist DIR` (or `--url https://…`, the published page) `[--browser firefox] [--driver DIR] [--mbit 1.6 --slow 6 --size 390x844@3]` | the picture at the start and the change to the living campus, the pictures as the whole visit (all ways into them: no WebGL, a weak device, a graphics system that is lost or draws nothing), a key held from the opening page until one walks on the living campus, the paces, finer pictures and sound on a quick line only, coming back after a reload, a phone that has closed the page (`killed`), a graphics system that goes at any stage of building (`torn`), another quality while one walks (`change`), jumps over a slow line. The list of names is at the head of the file |
| `node tools/play/finest.mjs [take,keep,settings,early,again,ultra,own,pad,slow,choose] --dist DIR [--browser firefox]` | the card about the quality on the first visit: who sees it, what its buttons do, what comes later; a choice while the campus is being built |
| `node tools/tiers.mjs --dist DIR [--query light]` | what every quality costs, for `COST` in `src/core/quality.ts`; with `--query light` the light make, for `LESS` |
| `node tools/cost.mjs --quality mini --views quad,cox` | time, draws and triangles of every material, shadow maps apart |
| `node tools/parts.mjs --dist A,B` | script time by part of the game, exact enough to compare two builds; half a minute |
| `node tools/cpu.mjs --quality mini --size 390x844@3 --touch` | script time while running, by file and function |
| `node tools/calls.mjs --quality mini` | WebGL calls of a frame |
| `node tools/shaders.mjs --query "quality=mini" --dist DIR` | which programs are made, when, and how long each takes |
| `node tools/memory.mjs`, `node --experimental-websocket tools/footprint.mjs --dist DIR --quality mini` | memory on the card; memory of the page as a visitor's browser really needs it |
| `node tools/limits.mjs --quality mini` | programs and textures against what phones guarantee |
| `node tools/perf.mjs`, `node tools/loading.mjs` | whole frames, loading |
| `node tools/gaps.mjs --dist DIR` | walks along every path and looks for slits and holes: pixels below the horizon in which nothing was drawn; `--show 24 --to DIR` takes pictures of the largest; `--decks` does the same inside the parking decks, on every storey to which one can walk |

No test makes a sound: somebody may sit beside the machine. Chrome is mute anyway when it runs without a window; for Firefox and WebKit `tools/hush.mjs` does it (`SILENT`, `hush`), and every new tool has to use it.

Nothing here replaces a real phone. Graphics cards of phones draw in tiles, share their memory with the processor and grow hot; the limits above leave room for that.

## What was really tried, 22 and 23 December 2026

| Where | What | Result |
|---|---|---|
| Windows PC: Chrome 159, Firefox 162, WebKit 27 (Playwright) | the whole visit, every path of the campus walked, all pictures | good |
| the same PC slowed down to phone, tablet, laptops of three ages (`laptop.mjs`) | start, quality chosen, 12 s of running, with the richer choice of 23 December | new phone `ultra` 60 pictures a second, new laptop `ultra` 55, ordinary laptop `ultra` 43, tablet `high` 41, ordinary phone `high` 36, laptop of 2015 `high` 27, cheap phone `medium` 29, graphics card `ultra` 60; an estimate, not a phone |
| the same PC: Chromium 98 and 109, Firefox 94 and 115, WebKit 15.4, 16.0, 16.4 and 17.0 | the short visit | good |
| Safari on Macs with Intel processors (virtual, GitHub), macOS 15 and 26 | the whole visit; these machines have no graphics card, so in pictures | good |
| **Safari on a Mac with an Apple processor** (virtual, GitHub), macOS 15 | the whole visit in the living campus: walk, run, jump, four places, rain, snow, night, two qualities, map | good, 45 to 60 pictures a second, 30 to 38 at `medium` |
| iPhone 17, iPhone SE with iOS 18, iPad in Apple's simulator | the whole visit in pictures | good |
| Chrome and Firefox on Linux without a graphics card | start, places | good, but a picture and a half a second in Chrome: such a computer gets the pictures |

What these machines cannot show: the virtual Macs with Apple processors draw no canvas at all, not even a plain 2D one, and reading one ends their graphics process (`safari.mjs --blind` therefore takes no pictures from inside). Apple's **simulator** up to
iOS 26 ends the graphics process when a compressed texture is filled (an assertion in WebKit that is compiled for the simulator only), so the living campus cannot be tried there. In the simulator of **iOS 27.2** it runs: on 28 December 2026 it was built and handed over in a web view
inside an app, with the rule against media from above, without a fault, at `medium` and `low` on that slow virtual machine. **No real phone and no real iPad has been in our hands yet.**

## Tests before a release

Everything a visitor can do, on everything a visitor may hold. `tools/devices.mjs` goes through the table; a cell is only green if nothing is reported by the page, nothing covers
or cuts off anything else, and the frame rate holds.

* **Screens:** 360×640, 390×844 and 844×390, 768×1024 and 1024×768, 1024×600, 1366×768, 1920×1080, 2560×1440, 3440×1440; scale 1, 1.25, 1.5, 2, 3.
* **Browsers:** Chrome, Edge, Firefox, Safari (WebKit; on a Mac through GitHub's machines); graphics through Direct3D, Vulkan, Metal; without `WEBGL_multi_draw`; without WebGL 2.
* **Input:** mouse and keys, trackpad without mouse lock, touch, pen, game controller; German, French and Chinese keyboards.
* **Lines:** 1.6, 4, 25 Mbit/s and full speed; a broken line; a second visit; offline after the first visit.
* **What one does:** start, choose a figure, look, walk, run, jump, climb steps, sit, lie on the lawn, ride a bicycle, throw the disc, ride the shuttle, talk, read about a place, find the way, map, time, weather, season, photo, settings, language, help,
  credits, turn the phone, switch to another app and back, lose the graphics context, go to the edge of the campus, jump to every place.
* **Who one is:** first visit, returning, English or Chinese, reduced motion, large text, keyboard only, screen reader.
