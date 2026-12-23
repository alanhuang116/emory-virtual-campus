# Buildings: shapes, materials, windows, doors

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/buildings/near/*.bin.gz`, and parts of `mid_*`, `far_*`, `shadow.bin.gz` | the famous buildings, modelled one by one: Candler Library, Carlos Hall, Carlos Museum, Bowden Hall, Convocation Hall, Administration Building, Callaway Memorial Center, Cannon Chapel, Candler School of Theology, Boisfeuillet Jones Center, White Hall, Emerson Hall, Atwood Chemistry Center, Mathematics and Science Center, Oxford Road Building, Woodruff Library, Goizueta Business School, Rich Building, Cox Hall, Emory Student Center, Alumni Memorial University Center, Glenn Memorial, Schwartz Center, School of Medicine, Harris, Hopkins, Smith and Thomas Halls, Dobbs Common Table, WoodPEC, Haygood-Hopkins Gate, Lawley Fountain and all bridges; more follow | our own models, written as code in `tools/buildings/kit/` and `tools/buildings/landmarks/`. Outlines and heights from the sources in the next two rows; details measured in photographs that were only looked at, see below | part of this project; outlines as in the next row | |
| `mid_*.bin.gz`, `far_core.bin.gz`, `far_outer.bin.gz`, `far_rim.bin.gz`, `shadow.bin.gz`, `index.json`, `buildings.json`, `doors.json`, `colliders.bin.gz`, `soup.bin.gz`, `panes.bin.gz` in the same folder | outlines, names, uses and entrances of about 5,600 buildings, covered bridges between them | © OpenStreetMap contributors, https://www.openstreetmap.org/copyright | Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/ ; the outlines derived from it may be used under the same licence | projected to metres, simplified, given walls, floors, roofs, doors and steps by our own code (`tools/buildings/pack/`) |
| the same files | heights and shapes of the roofs; about 1,000 small buildings that are missing in OpenStreetMap | lidar of the U.S. Geological Survey, 3D Elevation Program (3DEP), project "GA Statewide B3 2018", https://www.usgs.gov/3d-elevation-program, taken from https://registry.opendata.aws/usgs-lidar/ | public domain | roof planes fitted to the point cloud (`tools/buildings/pack/surfaces.py`) |
| the same files | colours of roofs, buildings that are new or gone | National Agriculture Imagery Program (NAIP), Georgia, October 2025, U.S. Department of Agriculture, https://naip-usdaonline.hub.arcgis.com, taken from https://planetarycomputer.microsoft.com/dataset/naip | public domain | only the mean colour of each roof is used; no pixels are shipped |
| `albedo_top.ktx2`, `normal_top.ktx2` (and `_half`), `albedo_mini.ktx2` in the same folder | colour and surface of the materials | listed in the next table | CC0 1.0, or part of this project | |
| `walls_top.ktx2` (and `_half`), `slabs.bin.gz` | marble walls as seen from a distance; size, place and kind of each block | computed by our own code (`tools/buildings/textures/layout.py`) | part of this project | |
| `rooms_top.ktx2` (and `_half`) | rooms behind the windows, a leaded window, a row of trees for reflections | rooms: our own models, written as code and rendered with Blender (`tools/buildings/textures/rooms.py`); window and trees drawn by our own code (`panes.py`) | part of this project | |
| `macro.ktx2`, `macro_mini.ktx2` | soft clouds, rain streaks, stains, fine grain | computed from noise by our own code (`build.py`) | part of this project | |

## Materials

Built by `tools/buildings/textures/`. The scans are under CC0 1.0, https://creativecommons.org/publicdomain/zero/1.0/.

| Surface | Source | Author | What we changed |
|---|---|---|---|
| Georgia marble, eight kinds: white, lavender grey, slate and white, pink, veined grey, white with ochre, peach, white with lavender veils | computed by our own code (`marble.py`); colours matched by eye to photographs | part of this project | |
| limestone, brick, white marble with blue-grey flecks, asphalt shingles, rough granite blocks | computed by our own code (`layers.py`) | part of this project | |
| stucco | https://polyhaven.com/a/white_stucco | Amal Kumar (Poly Haven) | colour made neutral, large stains evened out, clouds and contrast added |
| slate roofs | https://polyhaven.com/a/grey_roof_tiles_02 | Rob Tuytel (Poly Haven) | colour made neutral, evened out |
| smooth concrete, cast stone, paint and metal | https://ambientcg.com/a/Concrete034 | ambientCG (Lennart Demes) | colour made neutral, made repeatable, pores added |
| board-marked concrete | https://ambientcg.com/a/Concrete044A | ambientCG (Lennart Demes) | colour made neutral, evened out |
| polished granite | https://ambientcg.com/a/Granite002A | ambientCG (Lennart Demes) | colour made neutral, evened out |
| gravel roofs | https://ambientcg.com/a/Gravel040 | ambientCG (Lennart Demes) | colour made neutral, evened out |
| wooden doors and eaves | https://ambientcg.com/a/Wood060 | ambientCG (Lennart Demes) | turned, colour made neutral |

Joints between blocks, seams, dirt, rain streaks, glass, blinds, the lights in the windows and the water of the fountain are computed while the game runs (`src/world/buildings/`).

Carved and cast letters on the buildings are shapes made from two typefaces: **STIX Fonts**, Copyright (c) 2001-2010 by the STI Pub Companies, portions copyright (c) 1998-2003 by MicroPress, Inc. and (c) 1990 by Elsevier, Inc., https://www.stixfonts.org, SIL Open Font License 1.1; and, for house numbers, **DejaVu Sans**, based on Bitstream Vera, Copyright (c) 2003 by Bitstream, Inc., https://dejavu-fonts.github.io/License.html. The typefaces themselves are not shipped with the buildings.

## Looked at, not shipped

Photographs were used to measure windows, doors and mouldings, to check colours and to compare our pictures with. No part of them is in the game, and no texture was traced from them:

* Emory Undergraduate Admission, [online campus tour](https://visitour.io/emory-university/atlanta-campus-tour/the-quadrangle-quad); Emory University, Film Management, [film locations](https://filming.emory.edu/film-locations/index.html); [Emory News Center](https://news.emory.edu/)
* pictures by many authors on Wikimedia Commons and Flickr
* aerial photographs of 16 June 2024 by Tony Webster (CC BY 2.0), also used to measure the height of buildings that are younger than the lidar survey

University shield, seal and logos are left out on purpose, also where they are carved in stone.

## What is measured and what is a guess

* **Famous buildings:** outline from OpenStreetMap, heights from the lidar survey, usually within 0.15 m. Fronts that stand on photographs are measured on them. Sides that no photograph shows repeat the measured ones or are filled in by eye; these guesses are noted in the script of the building (`tools/buildings/landmarks/`).
* **All other buildings:** outline and position are real. The height is measured in the full survey for about 470 buildings of the core and in a thinned copy of it for about 3,700 farther out. For 8 younger buildings it was read off aerial photographs. For about 1,500 it follows from the number of floors in OpenStreetMap or from the size of the building.
* **Their walls are a guess:** material, colour, windows, floors and mouldings follow the use of the building and typical ones on this campus, except where the material is known from photographs. Doors stand where OpenStreetMap has an entrance or where a walk leads to the wall.
* **Rooms behind the windows are invented.** They show no real room, and which lights are on is chance and the hour of the day.

## Published methods behind our own code

* Rooms behind flat windows: J. van Dongen, "Interior Mapping: A New Technique for Rendering Realistic Buildings", Computer Graphics International, 2008.
* Roof planes: O. Aichholzer, F. Aurenhammer, D. Alberts and B. Gärtner, "A Novel Type of Skeleton for Polygons", Journal of Universal Computer Science 1 (12), 1995.
* Stone and stains: K. Perlin, "Improving Noise", SIGGRAPH 2002; S. Worley, "A Cellular Texture Basis Function", SIGGRAPH 1996.
* Change between levels of detail: J. Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014 (interleaved gradient noise).
* Used when building, not shipped: scikit-image (BSD 3-clause), Shapely (BSD 3-clause), Earcut by Mapbox (ISC), meshoptimizer by Arseny Kapoulkine (MIT), Blender (GPL; pictures made with it are free to use).
