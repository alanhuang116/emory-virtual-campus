# Ground: terrain, lawns, walks, streets, kerbs, stairs

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/world/terrain_core.bin.gz`, `terrain_outer.bin.gz`, `public/assets/ground/height_core.bin.gz`, `heights.bin.gz` (the same heights, smaller, for the browser) | shape of the ground on a 1 m grid, 8 m further out | lidar of the U.S. Geological Survey, 3D Elevation Program (3DEP), project "GA Statewide B3 2018", https://www.usgs.gov/3d-elevation-program, taken from https://registry.opendata.aws/usgs-lidar/ | public domain | ground points only, smoothed; streets and walks fitted separately (`tools/geo/build_terrain.py`, `tools/ground/heights.py`) |
| `public/assets/ground/t0/*.bin.gz`, `t1/*.bin.gz`, `far.bin.gz`, `cuts.bin.gz`, `walk.bin.gz`, `cushion.bin.gz`, `solid.bin.gz`, `public/assets/world/surface.bin.gz`, the stairs and garden walls in `public/assets/buildings` | where walks, plazas, streets, kerbs, beds, stairs, bridges and sports fields lie | roads, paths, stairs, crossings, bridges, streams, pitches: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright | Open Database License (ODbL) 1.0; the layout derived from it may be used under the same licence | widths, edges and materials read from the aerial photo below, kerb heights from the lidar, mistakes corrected by hand (`tools/ground/edits.py`) |
| the same files, and `public/assets/ground/macro*.ktx2`, `far*.ktx2`, `outer*.ktx2`, `albedo_low.webp` | edges and colours of the real surfaces, seen from the air; lines, arrows and crossings on the streets | National Agriculture Imagery Program (NAIP), Georgia, October 2025, U.S. Department of Agriculture, https://naip-usdaonline.hub.arcgis.com, taken from https://planetarycomputer.microsoft.com/dataset/naip | public domain | shadows and haze removed, only slow changes of colour are kept (`tools/ground/macro.py`) |

Textures in `public/assets/ground/detail*.ktx2` (colour and height) and `detail_n*.ktx2` (surface), built by `tools/ground/textures.py` and cut into smaller sizes by `tools/ground/ktxsplit.py`. All sources are scans under CC0 1.0.

| Surface | Scan | Author | What we changed |
|---|---|---|---|
| lawn between the blades | https://ambientcg.com/a/Grass004 | ambientCG (Lennart Demes) | colour made neutral, contrast raised |
| pine straw | https://ambientcg.com/a/PineNeedles001 | ambientCG (Lennart Demes) | single needle clusters cut out and laid in layers by our own code |
| soil | https://polyhaven.com/a/dirt_floor, https://ambientcg.com/a/Ground067 | eye-candy.xyz (Poly Haven); ambientCG (Lennart Demes) | blended |
| concrete | https://ambientcg.com/a/Concrete048, https://polyhaven.com/a/concrete_pavement | ambientCG (Lennart Demes); Charlotte Baglioni (Poly Haven) | blended, pits added |
| worn concrete with visible stones | https://polyhaven.com/a/concrete_pavement | Charlotte Baglioni (Poly Haven) | sewn from the parts without joints |
| asphalt | https://polyhaven.com/a/asphalt_02 | Rob Tuytel (Poly Haven) | sewn from the parts without cracks |
| brick, sand grain on its face | https://polyhaven.com/a/concrete_pavement | Charlotte Baglioni (Poly Haven) | grain only; bricks, joints and colours are drawn by our own shader |
| gravel | https://ambientcg.com/a/Gravel035 | ambientCG (Lennart Demes) | |
| bark mulch | https://polyhaven.com/a/wood_chip_path | Dimitrios Savva (Poly Haven) | recoloured |
| stone setts | https://ambientcg.com/a/PavingStones046 | ambientCG (Lennart Demes) | |
| fallen leaves, woodland floor | https://ambientcg.com/a/LeafSet007, LeafSet012, LeafSet027, LeafSet028, LeafSet030, PineNeedles001 (each at `https://ambientcg.com/a/<name>`) | ambientCG (Lennart Demes) | single leaves cut out, aged and scattered by our own code; twigs, humus and moss are drawn by it |

Cracks, joints, stains, patches, puddles, paint, tyre marks and the colours of brick are computed by our own code (`src/world/terrain/shader.ts`).

## Looked at, not shipped

Photographs of the campus, among them aerial photographs of June 2024 by Tony Webster (CC BY 2.0), were used to check colours, joints, road markings and sports lines. No part of them is in the game.

## Published methods behind our own code

* Image quilting: A. A. Efros and W. T. Freeman, "Image Quilting for Texture Synthesis and Transfer", SIGGRAPH 2001 (`tools/ground/textures.py`).
* Relief: F. Policarpo, M. M. Oliveira and J. L. D. Comba, "Real-Time Relief Mapping on Arbitrary Polygonal Surfaces", I3D 2005.
* Random numbers in shaders: D. Hoskins, "Hash without Sine", 2014, https://www.shadertoy.com/view/4djSRW (MIT licence).
* Gradient noise for dithering: J. Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014.
* Triangulation at run time: Earcut, Mapbox (ISC licence), as shipped with three.js.
* Simplified meshes, worked out before publication: meshoptimizer by Arseny Kapoulkine (MIT licence), used by `tools/ground/bake.ts`; the program itself is not shipped with the ground.
