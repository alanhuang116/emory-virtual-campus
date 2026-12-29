# Street furniture, signs, vehicles, bicycles and works of art

## Shipped data

| File | What | Source | Licence |
|---|---|---|---|
| `public/assets/props/lib.bin.gz`, `lib_mid.bin.gz`, `lib_fine.bin.gz` | all models: lamps, benches, bins, bicycle racks, signs, shelters, fences, poles, sports equipment, small things, cars, vans, shuttle bus with its cabin, delivery van, golf cart, bicycles, flying disc, things held in the hand, works of art | our own models, written as code in `tools/props/` (Python). Dimensions from Emory's published design guidelines, from photographs that were only looked at, and from typical sizes of such things. Three human figures are based on the Rocketbox library, see below | part of this project |
| `public/assets/props/detail.ktx2`, `detail_top.ktx2` | fine structure of wood, stone, concrete, metal, cloth and other surfaces | computed from noise by `tools/props/textures.py`, no photographs | part of this project |
| `public/assets/props/signs.ktx2`, `signs_top.ktx2` | faces of building signs, street signs, traffic signs, boards and maps | drawn by `tools/props/atlas.py`; set in the fonts named below. Building and street names are plain text. Traffic signs follow the Manual on Uniform Traffic Control Devices, U.S. Federal Highway Administration, https://mutcd.fhwa.dot.gov (a work of the U.S. government) | part of this project; the traffic sign designs are in the public domain |
| `public/assets/props/cars.ktx2`, `cars_top.ktx2` | gaps, lamps and windows of the vehicles | drawn by `tools/props/carmaps.py`. The vehicles are typical shapes without a maker, no real model is copied | part of this project |
| `public/assets/props/places.bin.gz`, `data/geo/props.json` | where each thing stands, overhead wires and traffic lanes | roads, bicycle parking, benches, bus stops, emergency phones, boards, works of art and other points: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright. Corrected and completed by eye from two public domain sources: aerial photo, National Agriculture Imagery Program (NAIP), October 2025, U.S. Department of Agriculture; lidar survey "GA Statewide B3 2018", U.S. Geological Survey, 3D Elevation Program. Every entry in `props.json` names its source; "inferred" means placed by a rule | Open Database License 1.0 |
| `public/assets/props/lamps.json` | positions of the lamps for the light at night | computed from the file above | Open Database License 1.0 |

The files with `_mid`, `_fine` and `_top` hold the closer models and the full size of the same pictures. They are loaded while the visitor already walks, and only as far as the device has a use for them.

No logos, shields or seals and no trade marks of car or bicycle makers are shown.

## Human figures

The statues "Robert W. Woodruff" (`Medical_Male_03`) and "An American Dream" (`Sports_Female_01`, `Sports_Female_02`, `Sports_Male_04`) start from avatars of the **Microsoft Rocketbox Avatar Library**, © Microsoft Corporation, https://github.com/microsoft/Microsoft-Rocketbox, MIT licence.
Changes: posed anew, turned into one closed surface, clothes, hair, faces, hat, shoes and ball modelled by us, reduced, shown as bronze. The original textures are not used. The skeleton of Dooley is entirely our own model.

## Things held in the hand

Folding drone and its remote control, darts, dartboard on an easel, soap bubbles, laser hypsometer: our own models, written in `tools/props/handheld.py`. Each is a typical form put together from the proportions of several makes; none is a copy of one product, and none carries a name.
The board and its place follow the usual measures of the game (451 mm across, middle at 1.73 m, line at 2.37 m). Photographs on Wikimedia Commons were only looked at, for shapes and materials; none of them is part of this project.

## Works of art on campus

What the game shows are simplified models of our own. They mark where a work stands and give an idea of it; they are not reproductions, and no scan, photograph or texture of a work was used. The works belong to their artists and owners.

| Work | Artist | Year |
|---|---|---|
| An American Dream | Wayne Southwick | 1992 |
| Construction #200 | José de Rivera | 1980 |
| Director's Chair | George Beasley | 2003 |
| Dooley Goes on Forever | Matthew Palmer | 2008 |
| Emory Bench | Horace Farlowe | 2002 |
| Gravity Monument | Gravity Research Foundation (Roger W. Babson) | 1962 |
| Resting Figure | Amy Pleasant | 2023 |
| Robert W. Woodruff | William Joseph Thompson | 1983 |
| Source Route | George Trakas | 1979 |
| Stone Grove | Richard Nonas | 1997 |
| Tower One | Sol LeWitt | 2003 |
| Untitled (bronze chair) | Kyle Dillehay | 2003 |
| Untitled (steel bench) | Harold Rittenberry | 2002 |
| Whisper Chair | Jim Gallucci | 2003 |

Sources for names and years: `data/content/art.json` and `docs/SOURCES.md`.

## Fonts on the signs

* Libre Franklin, Copyright 2020 The Libre Franklin Project Authors, https://github.com/googlefonts/Libre-Franklin, SIL Open Font License 1.1.
* Open Sans (narrow width, on small traffic signs), Copyright 2020 The Open Sans Project Authors, https://github.com/googlefonts/opensans, SIL Open Font License 1.1.
* Sorts Mill Goudy, Copyright (c) 2010 Barry Schwartz, https://github.com/theleagueof/sorts-mill-goudy, SIL Open Font License 1.1.

The fonts are drawn into the picture of the signs; font files are not part of this folder.

## Tools

Models are reduced with meshoptimizer by Arseny Kapoulkine, https://github.com/zeux/meshoptimizer, MIT licence.
Numbers come from NumPy, SciPy, scikit-image, Shapely and Numba; none of their code is shipped.
