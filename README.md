<picture>
  <source media="(prefers-color-scheme: dark)" srcset="public/assets/ui/logo-white.png">
  <img src="public/assets/ui/logo-ink.png" width="390" alt="Emory University, Department of Environmental Sciences, Emory College of Arts and Sciences">
</picture>

# Emory Virtual Campus

**[Open the campus](https://alanhuang116.github.io/emory-virtual-campus/)** · [Promo Video, two minutes](https://alanhuang116.github.io/emory-virtual-campus/year/) · [Drone Experience, one minute](https://alanhuang116.github.io/emory-virtual-campus/drone/) · [中文说明](README.zh-CN.md)

Walk the Emory University campus in Atlanta in your browser. The ground, the buildings, the paths and the trees stand where surveys put them; you choose the hour, the season and the weather, and go wherever you like. There are no tasks. It is meant for people who think of visiting Emory and want to know what being there feels like.

![The Quadrangle on a spring morning](docs/images/quad-spring.jpg)

| | |
|---|---|
| ![Autumn sun beside Carlos Hall](docs/images/quad-autumn.jpg) | ![Glenn Memorial in the late afternoon](docs/images/glenn-memorial.jpg) |
| ![Woodruff Library on a summer morning](docs/images/library.jpg) | ![Cox Bridge at Asbury Circle](docs/images/cox-bridge.jpg) |
| ![Rain](docs/images/rain.jpg) | ![Snow](docs/images/snow.jpg) |
| ![Night](docs/images/night.jpg) | ![The campus from the air](docs/images/aerial.jpg) |

> Presented by Emory Environmental Sciences. The campus here is a model, not an official map or guide of Emory University. For anything you plan, use the official pages, which the game links to.

## What you can do

* Walk, run and jump, sit on benches and lawns, or look through your own eyes.
* Take a bicycle from any rack, or ride the campus shuttle: 13 stops on two lines along the real streets.
* Talk with students, professors and staff, who answer aloud (the voices are made by a computer), wave to them, and ask for the way.
* Throw a frisbee with students on the Quad, or get a ball passed by those who kick one about.
* Play: guess where on campus you have been set down, throw darts against a student, measure trees by bringing a line to their tops, blow soap bubbles into the wind. Or sit down, let a drone go from your palm, and fly.
* Walk up to any tree and look at it: how tall it was when it was measured from the air, what kind it probably is, and something worth knowing about that kind.
* Come across what goes on out of doors: football, yoga in the morning, a class on the grass, dancers who rehearse, student groups at their tables.
* Read what 55 buildings and places are and what is behind the entrances of 32 of them, with links to the sources, or let a guide read it to you. Look closely at 14 works of outdoor art.
* Find your way with the map, the small map and the compass; dots on the ground lead to the door you choose, or touch a place on the map and fly there. Five suggested walks, none of them compulsory; one of them, by the Department of Environmental Sciences, is about shade, ivy, sun, soil and water.
* Change the time of day, the season and the weather: sun, clouds, rain, thunderstorm, fog, snow. Or let the campus follow the real weather of Atlanta (Settings).
* Take photographs with a free camera.
* Use it in English or Chinese, with mouse and keyboard or on a touch screen.

| Key | |
|---|---|
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> and mouse | walk and look |
| <kbd>Shift</kbd> (hold) | run, and after two seconds sprint |
| <kbd>W</kbd> <kbd>W</kbd> (twice, quickly) | keep running |
| <kbd>C</kbd> | stroll |
| <kbd>Space</kbd> | jump |
| <kbd>E</kbd> | use, sit, talk, read, get on |
| <kbd>V</kbd> | through your own eyes, or from behind |
| <kbd>Q</kbd> | wave, cheer, clap, point, sit down, selfie |
| <kbd>M</kbd> | map |
| <kbd>N</kbd> (hold) | names of what you see |
| <kbd>T</kbd> | time and weather |
| <kbd>P</kbd> | photo mode |
| <kbd>F</kbd> or the button at the bottom right | sit down and let the drone fly. It goes where you look: hold the left mouse button or <kbd>W</kbd>; <kbd>Space</kbd> and <kbd>C</kbd> lift and lower it straight. <kbd>F</kbd> again: exit, and it flies home by itself |
| <kbd>G</kbd> | end what you are doing: a game (or press *Exit game* at the top right), the frisbee, the bicycle, the route |
| <kbd>H</kbd> | help |
| <kbd>Esc</kbd> | menu |

## What it needs

A browser. A phone, a tablet, a Chromebook, an old or a new laptop, a gaming computer: the page times the device and chooses the most lifelike picture that it can still move well: 60 frames a second with a graphics card, 30 to 60 without one, a little less on laptops of 2015. Nothing to install, no account.

* **You see the campus at once.** The first view of the Quadrangle was computed in advance; look around in it while the living campus is built behind it and takes over at the same spot.
* **It stays smooth.** While you walk, the page adjusts the size of the picture before anything stutters. Before your first steps a card tells you which quality it has chosen. `Ultra` shows the campus at its best; if it stutters, go down one step at a time in the settings.
* **Where 3D graphics are missing or hopelessly slow**, you get the campus in pictures: you step from place to place through views computed in advance.
* **The first visit downloads** 16 to 36 MB before you can start, depending on the quality; the rest follows while you walk. After that the campus opens without downloading anything, even without a connection.

It is tested in Chrome, Edge, Firefox and Safari, back to Safari 15.4, Firefox 94 and Chrome 98, on simulated iPhones and iPads, and with imitations of weak phones and laptops. It has not been tried on many real devices yet. If it runs badly on yours, please open an issue and name the device.

## How real is it?

The shape of the ground comes from an airborne laser survey with a point about every half metre. About 9,000 trees on and around the campus stand at their measured positions with their measured height and crown. Paths, stairs, building outlines, benches, lamps and signs come from OpenStreetMap, the laser survey and aerial photographs of October 2025. Well-known buildings are modelled one by one from photographs and measurements. The roofs of all buildings on campus, which the drone looks down on, follow the laser survey and the aerial photographs down to skylights, stair heads and the larger machines.

People are invented, tree species are partly guessed, and buildings away from the centre are simpler. [What is measured, what is estimated, what is missing](docs/KNOWN_GAPS.md) says it exactly.

## Run it yourself

```sh
npm install
npm run dev        # http://localhost:5173
npm run build      # dist/, plain static files
```

Every push to `main` builds the site and publishes it with GitHub Pages (`.github/workflows/pages.yml`). `dist/` runs on any static web server and from any folder.

| Folder | Content |
|---|---|
| `src/` | the game: TypeScript and three.js, no game engine |
| `public/assets/` | everything it downloads, made by the tools below |
| `tools/` | Python and Node scripts that turn surveys, map data and photographs into the assets |
| `data/` | texts about places with their sources, walks, dialogue, hand-made corrections |
| `docs/` | [how it is built](docs/ARCHITECTURE.md), [what the game is](docs/GAMEPLAY.md), [how it looks](docs/STYLE.md), [sources of the texts](docs/SOURCES.md), building briefs |
| `dev/` | pages for checking single parts |

How everything can be made again from GitHub alone, should the working copy be lost: [docs/REBUILD.md](docs/REBUILD.md).

## Hosting

GitHub Pages allows about 100 GB of traffic a month, roughly 2,000 first visits. For more visitors, put `dist/` on a web server or a content network of your own.

## Data, models and licences

* Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The files derived from it (`public/assets/world/map.json`, `names.json`, `nav.json`, outlines of buildings and paths) are available under the same licence.
* Ground, building heights and trees: U.S. Geological Survey, 3D Elevation Program (public domain).
* Aerial photographs: U.S. Department of Agriculture, National Agriculture Imagery Program (public domain).
* People: [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT), changed. They walk and run by joint movements measured on 24 walkers and 31 runners: Fukuchi, Fukuchi and Duarte, [walking](https://doi.org/10.6084/m9.figshare.5722711), [running](https://doi.org/10.6084/m9.figshare.4543435), CC BY 4.0. What they do together outdoors was recorded from people as well, most of it by the [Carnegie Mellon University Graphics Lab](http://mocap.cs.cmu.edu): the data used in this project was obtained from mocap.cs.cmu.edu; the database was created with funding from NSF EIA-0196217.
* Textures, sounds, music and fonts: listed one by one in [docs/credits](docs/credits), all CC0, public domain, CC BY or SIL Open Font License.
* Photographs of Emory were used to measure and compare. None of them is contained in the game or in this repository.

The names Emory University, its buildings and marks belong to Emory University. The logo of the Department of Environmental Sciences stands here with the permission of the department; it is not covered by any licence of this repository.

The owner has not chosen a licence for the program code yet. Until then all rights are reserved: you may read it and run it, but ask before you reuse it.
