# Emory Virtual Campus

**[Open the campus](https://alanhuang116.github.io/emory-virtual-campus/)** · [中文说明](README.zh-CN.md)

Walk the Emory University campus in Atlanta in your browser. The ground, the buildings, the paths and the trees stand where surveys put them; you choose the hour, the season and the weather, and go wherever you like. There are no tasks. It is meant for people who think of visiting Emory and want to know what being there feels like.

![The Quadrangle on a spring morning](docs/images/quad-spring.jpg)

| | |
|---|---|
| ![Autumn sun beside Carlos Hall](docs/images/quad-autumn.jpg) | ![Glenn Memorial in the late afternoon](docs/images/glenn-memorial.jpg) |
| ![Woodruff Library on a summer morning](docs/images/library.jpg) | ![Cox Bridge at Asbury Circle](docs/images/cox-bridge.jpg) |
| ![Rain](docs/images/rain.jpg) | ![Snow](docs/images/snow.jpg) |
| ![Night](docs/images/night.jpg) | ![The campus from the air](docs/images/aerial.jpg) |

> This is an independent project. It is not an official site of Emory University and is not endorsed by it. For anything you plan, use the official pages, which the game links to.

## What you can do

* Walk, run and jump, sit on benches and lawns, or look through your own eyes.
* Take a bicycle from any rack, or ride the campus shuttle: 13 stops on two lines along the real streets.
* Talk with students, professors and staff, wave to them, and ask for the way.
* Throw a frisbee with students on the Quad.
* Read what 55 buildings and places are and what is behind the entrances of 32 of them, with links to the sources. Look closely at 14 works of outdoor art.
* Find your way with the map, the small map and the compass; dots on the ground lead to the door you choose. Four suggested walks, none of them compulsory.
* Change the time of day, the season and the weather: sun, clouds, rain, thunderstorm, fog, snow.
* Take photographs with a free camera.
* Use it in English or Chinese, with mouse and keyboard or on a touch screen.

| Key | |
|---|---|
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> and mouse | walk and look |
| <kbd>Shift</kbd> | run faster |
| <kbd>Space</kbd> | jump |
| <kbd>E</kbd> | use, sit, talk, read, get on |
| <kbd>V</kbd> | through your own eyes, or from behind |
| <kbd>Q</kbd> | wave, cheer, clap, point, sit down, selfie |
| <kbd>M</kbd> | map |
| <kbd>N</kbd> (hold) | names of what you see |
| <kbd>T</kbd> | time and weather |
| <kbd>P</kbd> | photo mode |
| <kbd>G</kbd> | end what you are doing: the route, the bicycle, the frisbee |
| <kbd>H</kbd> | help |
| <kbd>Esc</kbd> | menu |

## What it needs

A current browser with WebGL 2 (Chrome, Edge, Firefox, Safari) and an ordinary laptop. The game picks a quality level, watches the frame rate and lowers its own picture before it stutters. The first visit downloads about 27 MB before you can start; the rest follows while you walk.

It was built on a fast computer with the work per frame limited to what a laptop with integrated graphics should manage. If it runs badly on yours, please open an issue and name the computer.

## How real is it?

The shape of the ground comes from an airborne laser survey with a point about every half metre. About 9,000 trees on and around the campus stand at their measured positions with their measured height and crown. Paths, stairs, building outlines, benches, lamps and signs come from OpenStreetMap, the laser survey and aerial photographs of October 2025. Well-known buildings are modelled one by one from photographs and measurements.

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

## Hosting

GitHub Pages allows about 100 GB of traffic a month, roughly 2,000 first visits. For more visitors, put `dist/` on a web server or a content network of your own.

## Data, models and licences

* Map data © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). The files derived from it (`public/assets/world/map.json`, `names.json`, `nav.json`, outlines of buildings and paths) are available under the same licence.
* Ground, building heights and trees: U.S. Geological Survey, 3D Elevation Program (public domain).
* Aerial photographs: U.S. Department of Agriculture, National Agriculture Imagery Program (public domain).
* People: [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT), changed.
* Textures, sounds, music and fonts: listed one by one in [docs/credits](docs/credits), all CC0, public domain, CC BY or SIL Open Font License.
* Photographs of Emory were used to measure and compare. None of them is contained in the game or in this repository.

The names Emory University, its buildings and marks belong to Emory University. The shield, seal and wordmark are not used here.

The owner has not chosen a licence for the program code yet. Until then all rights are reserved: you may read it and run it, but ask before you reuse it.
