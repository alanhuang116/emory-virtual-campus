# Emory Virtual Campus: how the pieces fit

A browser game-like walk through the real Emory University Atlanta campus, for people who want to visit.
Two rules outrank everything else:

1. **True.** Positions, heights, roof shapes, trees and facts come from measurement or a citable source. If something is
   guessed, it is written down as a guess (`docs/KNOWN_GAPS.md`), not passed off as real.
2. **Smooth on an ordinary laptop.** `medium` quality is the reference for the budgets below: integrated graphics of 2015 at 30 fps, an ordinary phone at 50. An ordinary laptop of today gets `ultra`, in its light make
   (`docs/ANY_DEVICE.md`). A beautiful feature that breaks the budget is scaled down or moved to `ultra`.

The look to aim for is a photograph of the campus on a real day: correct sun, soft sky light, believable materials,
nothing toy-like, nothing glowing, no oversaturated "game" colours.

## World frame

* Campus metres: transverse Mercator at 33.7908 N, 84.3243 W (`tools/geo/common.py`). x = true east, y = true north.
* three.js world: **X = east, Y = up, Z = −north**, metres. `Y = elevation − BASE_ELEV` (see `public/assets/world/world.json`).
* Detailed core box: x −620…820, y −480…960. Scenery ring: x −1700…2100, y −1500…2300.
* Angles: heading 0 = north, 90 = east.

## Modules and owners

Each module lives in its own folder and is owned by one agent at a time. **Edit only files you own.** If you need a change
in someone else's file, say so in your final report (or message `main`), and work around it meanwhile.

| Folder | What | Runtime entry |
|---|---|---|
| `src/core`, `src/render`, `dev/stage.ts`, `tools/shot.mjs`, `tools/geo` | contracts, loop, lighting core, post, harness, geodata | owner: main |
| `src/sky` | sun/moon, atmosphere, clouds, weather, precipitation, exposure | `SkySystem` |
| `src/world/terrain*`, `ground*` | terrain mesh, ground materials, roads, water | `TerrainSystem` |
| `src/world/buildings*`, `tools/buildings` | building generator, landmark models, facade materials | `BuildingSystem` |
| `src/world/vegetation*`, `tools/vegetation` | trees, shrubs, grass, seasons | `VegetationSystem` |
| `src/world/props*`, `src/world/flags*`, `tools/props` | lamps, benches, signs, vehicles, railings; the two flags: cloth computed in a worker (`flags/cloth.ts`), drawn by `flags/look.ts` | `PropSystem` |
| `src/characters`, `tools/characters` | avatars, animation, crowd, NPC behaviour | `CrowdSystem`, `AvatarLibrary` |
| `src/player`, `src/play/bike.ts`, `frisbee.ts`, `shuttle.ts`, `src/world/life*` | controller, camera, input, the way down out of the map (`descent.ts`; its first half is `src/ui/dive.ts`); bicycle, frisbee, shuttle; squirrels, birds | `PlayerSystem`, `LifeSystem` (owner: activities) |
| `src/play` (the rest) | tasks, talk, markers, guided walks, photo tests, saving; contracts in `contracts.ts` | `PlaySystem` (owner: gameplay) |
| `src/ui`, `src/audio` | HUD, map, panels, menus, sound | `UISystem`, `AudioSystem` |
| `data/content` | places, facts, visitor info (EN + 中文) with sources | JSON |

What there is to do on campus: `docs/GAMEPLAY.md`. How the interface looks: `docs/STYLE.md`.

Every runtime entry implements `GameSystem` from `src/core/types.ts` and takes everything it needs from `GameContext`.
Do not reach into another module's internals; use `ctx.env`, `ctx.world`, `ctx.events`, `ctx.quality`.

## Lighting core (read `src/render/globals.ts` and `src/render/shaderCore.ts`)

Importing `shaderCore.ts` extends **all** `MeshStandardMaterial`/`MeshPhysicalMaterial`: cascaded sun shadow, cloud shadow,
sky SH ambient × baked sky visibility, ground bounce, lamp light, wetness, snow, aerial haze. You get this for free.

* Radiometry: noon sun illuminance ≈ 5, clear-sky irradiance on a horizontal plane ≈ 1. Use real albedos (white marble 0.65–0.75, concrete 0.4,
  asphalt 0.06–0.1, grass 0.05–0.12 linear, brick 0.15–0.25). Never fix a dark scene by raising albedo or adding lights.
* Per-material switches: `material.userData.em = { wet, snow, translucency }`.
* Custom `onBeforeCompile`: call `injectCore(shader, material)` first, then patch. Set `customProgramCacheKey` to something unique.
* Hand-written `ShaderMaterial`: spread `G` into `uniforms`, include `EM_PARS`, finish with `emAtmosphere(colour, worldPos)`, output **linear HDR**
  (no tone mapping, no sRGB conversion; the post chain does both).
* Only `DirectionalLight` 0 lights the scene. Do not add three.js lights. By night there are emissive surfaces, a map of the light of all lamps and lit windows (`uEmLampTex`, baked by `tools/geo/windows.mjs` and `tools/geo/bake_lamps.py`),
  and from `medium` on the lamps next to the visitor one by one, with the shadows of what stands and moves under them (`src/render/lamps.ts`; `EM_LAMPS` in `globals.ts` takes their share out of the map). In fog and rain the air round them shines (`post.ts`, `HALO_FRAG`).
* Wind, season, weather, time: read the `uEm*` uniforms so everything moves together.
* Shadows: cascades 0–1 (≤ 42 m) draw normal `castShadow` meshes, houses in the level of detail in which they are seen. Cascade 2 draws **only** objects with layer `LAYER_SHADOW_PROXY` (9) enabled,
  so give big things a cheap proxy on that layer (`mesh.layers.set(9)`, or `enable(9)` if the mesh itself is cheap).
  On foot the maps lie round the visitor. In the drone's view and in photo mode they lie round the place the lens looks at (`ctx.gaze`; null on foot), and cascade 2 draws the houses themselves (`LAYER_SHADOW_ROOFS`, 12) instead of their proxies.
* The map of the light of all lamps has pages below the map of the ground, one for each open top of a parking deck (`lamps.decks` in `world.json`): its lamps light the deck and the cars there, not the street below.

## Shared data files (built by `tools/geo`, owner: main)

* `public/assets/world/world.json`: `baseElev`, boxes, and the file list below with sizes. World Y = elevation − 280 m everywhere.
* `world/terrain_core.bin.gz` (1 m) and `terrain_outer.bin.gz` (8 m): height grids, row 0 = north edge, column 0 = west edge, samples on the
  corners (`x = x0 + col·res`, `y = y1 − row·res`). **Always read them through `loadTerrain(assets)` in `src/world/terrainData.ts`** (height, normal, texture);
  `assets` is `new Assets(renderer)` from `src/core/assets.ts` (inflates `.gz`, KTX2, meshopt).
* `world/trees.bin.gz`: every tree found in the lidar. Structure of arrays, N from `world.json`: Float32 `x[N] z[N] y[N] height[N] crownRadius[N]`,
  then Uint8 `evergreen[N]` (0–255, a weak ranking), Uint8 `setting[N]` (0 forest, 1 open lawn, 2 street or path edge, 3 beside a building, 4 outer ring)
  and Uint8 `base[N]` (crown base height / tree height × 255, measured). Crown radii are leaf-on radii of October 2025; positions, heights and crown bases come from the 2018 lidar.
  Aerial photos lean: in the 2025 photo everything above the ground is displaced east by 0.27 m per metre of height (`tools/geo/canopy.py`).
* `world/surface.bin.gz`: Uint8 surface class, 0.5 m cells over the core box, row 0 = north. Class list in `world.json`, names as `SurfaceType`.
* `world/nav.json`: walkway graph. `nodes: [x, z][]`, `edges: [a, b, width, kind][]`, `kinds: string[]`. Heights come from the terrain; ways on bridges and decks carry theirs as a fifth entry, from `a` to `b` at equal distances. The roof over a covered walk is no deck: people walk under it.
* `world/map.json`: outlines for the 2D map: `buildings`, `areas`, `paths`, in campus metres (x east, y north).
* `world/names.json`: names for "where am I": `streets: [{n, w, p}]` (polylines, width in metres) and `areas: [{n, zh?, k, r, p}]` (rings, smallest first), campus metres.
* `data/geo/buildings.json`: footprints with lidar heights: `id, name, kind, footprint, holes, ground{min,mean,max}, roof{p10,p50,p90,max,pitched}, tags`.
  Heights are world Y. `lidarCover` < 0.5 means: not there yet (or only partly) when the lidar was flown in 2018. OSM footprints sit within about 1 m of the lidar,
  but some shapes are coarse or outdated: trust lidar and the 2025 photo over OSM.
* `data/geo/thickets.json`: where shrubs and young trees cover the ground so that nobody mows (`tools/geo/thickets.py`): `areas: [{what, ring, holes}]`, campus metres. The ground draws them as floor of the woods, `tools/vegetation/thickets.py` plants them.
* `.cache/geo/roof_half.npz` (`z`: highest building return per 0.5 m cell, world Y, NaN = none) and `dem_half.npz` (`z`: bare ground, metres NAVD88, 0.5 m corner samples); both over the core box, row 0 = north.
* `tools/geo/osm.py`: `osm.load()`, `osm.coords()`, `osm.polygons()` give every OSM object in campus metres.
* **Use `.cache/geo/naip_reg.tif`** (georeferenced in campus metres, shifted 1 m west so that it lines up with the lidar) instead of `naip_core.tif`.
* `.cache/geo/lidar_core.npz` (`xyz`, `cls`, `rn`, `nr`, `intensity`; 9.4 M points, class 2 ground, 3–5 vegetation, 6 building, 17 bridge, z = metres NAVD88). Photo: RGB+NIR, 0.3 m, October 2025.
  In the aerial photo everything in shade is dark blue-green; compare with the lidar before believing a colour.

## Building geometry contract

Geometry tools (`tools/buildings/**`) write one intermediate file per building, `.cache/buildings/<slug>.npz`; the runtime side packs those into `public/assets/buildings/` and draws them.
That keeps modelling and rendering independent.

* Arrays for each level `L` in 0, 1, 2: `posL` float32 [N,3] world X, Y, Z; `nrmL` float32 [N,3]; `uvL` float32 [N,2] **in metres**; `emL` uint8 [N,4] = material id, tint 0–255, seed 0–255,
  ambient occlusion (255 = open); `idxL` uint32 [M,3], counter-clockwise from outside. Also `shadow_pos`/`shadow_idx` (closed, ≤ 400 triangles), `col_pos`/`col_idx` (collision: walls, steps, railings, decks; coarse),
  and `meta`, a JSON string `{slug, name, osmIds[], bbox, doors:[{x,y,z,heading}], lights:[{x,y,z,kind}], seats:[…]}`.
* LOD0 is for ≤ 60 m: every reveal, mullion, moulding, step and tile edge that a visitor would notice (≤ 60 k triangles for a big landmark, two or three of them near at once). LOD1 60–200 m: openings with flat inset panes, main cornices, roof shape (≤ 5 k).
  LOD2 beyond: massing, roof and flat window quads or facade shading (≤ 600). Silhouettes of the three must match.
* UV: walls u = metres to the right seen from outside, continuous round corners, v = height above the building datum, so that courses line up. Roofs u along the eave, v up the slope from the eave.
  Glass u = metres along the wall, v = height above that storey's floor (interior mapping needs it); `seed` differs per room.
* Material names and ids: `tools/buildings/materials.json` (append only; never renumber).
* One stands on `col_*`, not on what is drawn. Where a visitor gets to a drawn floor that no solid carries, or where a level solid hangs over it, `tools/buildings/pack/underfoot.mjs` puts that right while packing (kerbs and beds of the ground: `tools/ground/raised.mjs`). It finds floors, not walls: walls, parapets and railings that stop people still belong into `col_*`.

## Budgets at `medium`, whole frame, shadows included

| | draw calls | triangles | download |
|---|---|---|---|
| terrain + ground | 12 | 150 k | 6 MB |
| buildings | 130 | 450 k | 12 MB |
| vegetation | 60 | 450 k | 8 MB |
| characters | 50 | 130 k | 9 MB |
| props | 55 | 110 k | 4 MB |
| activities, wildlife, markers | 8 | 20 k | 1 MB |
| sky, weather, UI | 12 | 20 k | 2 MB |

GPU: whole frame ≤ 1.4 ms on the development RTX 4090 at 1280×720 (≈ 20–25× slower on Iris Xe). JS ≤ 4 ms per frame.
Merge, instance, use texture arrays; allocate nothing per frame; no work on the main thread longer than 8 ms after loading.
`high`/`ultra` may add detail but the same assets must scale down.

## Assets

* Runtime files go to `public/assets/<module>/`. No file over 25 MB (GitHub limit is 100 MB; big files also hurt loading).
* GitHub Pages does not compress binaries: ship meshopt-compressed GLB, WebP/KTX2 textures, or gzip your own `.bin.gz` and load with `ctx.assets.bytes()`.
* Sources, downloads and work files stay in `.cache/` (git-ignored). Scripts that build assets live in `tools/<module>/` and must be re-runnable.
* Licences: only public domain, CC0, MIT/BSD/Apache, ODbL (OSM) or CC-BY material may ship. Record each item in `docs/credits/<module>.md`
  (name, author, URL, licence). Photos found on the web are for looking at, never for shipping or tracing textures from.
* No Emory logos, shield or seal in the scenery. The interface carries the logo of the department that presents the campus, nothing else (docs/STYLE.md). Names of buildings in plain text are fine.

## Checking your own work

* `node tools/shot.mjs --page dev/<yours>.html --out .cache/shots/<name>.jpg --query "quality=medium&hour=16"` renders in real Chrome with the real GPU
  in about four seconds. See the header of the file for `--steps`, `--eval`, `--perf`. Then open the image with the Read tool and look at it critically.
* `dev/stage.ts` gives you the game's lighting on an empty stage; make your own `dev/<module>*.html/.ts` pages.
* Compare against reference photographs side by side, not against your memory. Iterate until a stranger would believe it.
* `node tools/ground/floors.mjs` compares, wherever a visitor gets to, the drawn floor with the height of his shoes, without a browser (about a minute; one building or a box: seconds). Run it after packing: nobody may sink in or float.
* `node tools/play/check.mjs doors`, `pits`, `ways` walk the finished solids: holes in houses, places without a way out, footpaths that end at an edge. `node tools/characters/treads.mjs` finds the steps of all stairs for the feet.
* `npx tsc --noEmit` must pass for the files you own.
* Python: `.cache/tools/venv/Scripts/python.exe -I -X utf8 script.py` (numpy, scipy, shapely, trimesh, rasterio, opencv, bpy 4.5 available).
* Keep each command under about a minute; split long jobs and run the parts side by side. Do not run more than two Chrome or Blender jobs at once, other agents share this machine.

## Other rules

* No personal data anywhere: no names or e-mail of the project owner in code, commits, requests or user agents (use `campus-research-script/1.0`).
* Do not commit or push; main does that. Do not run `npm install` in the project root; ask main, or install tools under `.cache/tools/<module>` with `npm --prefix`.
* Textures: `node tools/ktx.mjs` makes KTX2 (single or array); GPU memory matters more than download on integrated graphics.
* Files people read (README, info panels) are plain and factual. The publisher is Emory Environmental Sciences; nothing here claims to speak for the whole university.
