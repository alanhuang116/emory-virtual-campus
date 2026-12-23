# Interface and maps

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/ui/fonts/crimson.woff2`, `crimson-italic.woff2` | titles | Crimson Pro 1.003 by Jacques Le Bailly (Baron von Fonthausen). Copyright 2018 The Crimson Pro Project Authors, https://github.com/Fonthausen/CrimsonPro | SIL Open Font License 1.1 | cut to the characters used here (`tools/ui/fonts.py`) |
| `public/assets/ui/fonts/opensans.woff2` | text and labels | Open Sans 3.003 by Steve Matteson. Copyright 2020 The Open Sans Project Authors, https://github.com/googlefonts/opensans | SIL Open Font License 1.1 | cut to the characters and widths used here |
| `public/assets/ui/fonts/song.woff2`, `song-more.woff2` | Chinese titles | Noto Serif SC 2.003 by Ryoko Nishizuka, Frank Grießhammer, Wenlong Zhang and others. (c) 2017-2024 Adobe; Copyright 2012 Google Inc., https://fonts.google.com/noto/specimen/Noto+Serif+SC | SIL Open Font License 1.1 | cut to the characters used here and to light weights, renamed "Campus Song" |
| `public/assets/world/map.json`, `nav.json`, `names.json` | outlines and names of buildings, streets, walks, lawns and water on the big map, the round map and the compass; the network of walks for routes | © OpenStreetMap contributors, https://www.openstreetmap.org/copyright | Open Database License (ODbL) 1.0, https://opendatacommons.org/licenses/odbl/1-0/ ; the data derived from it are offered under the same licence | cut to the campus, projected to metres, cleaned, Chinese names added by us |
| `public/assets/ui/relief.webp`, `relief-half.webp`, `relief-small.webp` | shading of roofs and slopes on both maps, in three sizes | computed by `tools/ui/relief.py` from the lidar survey "GA Statewide B3 2018" of the U.S. Geological Survey, 3D Elevation Program, https://registry.opendata.aws/usgs-lidar/ | public domain | shaded from the north-west like a printed map |
| `src/ui/icons.ts` | all icons and signs | drawn for this project | part of this project | |
| `public/icon.svg`, `public/icons/` | the sign in the browser's tab and on the home screen of a phone: a marble front with a tile roof and an arched door | drawn for this project (`tools/ui/icons.mjs`) | part of this project | no emblem of the university |

The full text of the font licence with the three copyright notices lies beside the fonts: `public/assets/ui/fonts/OFL.txt`.

## Software that runs in the page

| Library | What it does here | Author | Licence |
|---|---|---|---|
| three.js 0.187, https://threejs.org | draws the campus | three.js authors | MIT |
| three-mesh-bvh 0.10, https://github.com/gkjohnson/three-mesh-bvh | finds walls and floors quickly | Garrett Johnson | MIT |
| meshoptimizer 1.1, https://github.com/zeux/meshoptimizer | unpacks shapes | Arseny Kapoulkine | MIT |
| Basis Universal, https://github.com/BinomialLLC/basis_universal | unpacks textures | Binomial LLC | Apache 2.0 |
| ktx-parse, https://github.com/donmccurdy/KTX-Parse, and zstddec, https://github.com/donmccurdy/zstddec-wasm | read texture files | Don McCurdy; Zstandard by Meta Platforms, Inc. | MIT; Zstandard BSD |
| Earcut 3.0.2, https://github.com/mapbox/earcut | cuts outlines into triangles | Mapbox | ISC |

The interface itself uses no framework. The full texts of these licences: `public/assets/ui/software.txt`.

## Emory

Colours and the choice of typefaces follow Emory's public brand guide, https://brand.emory.edu, so that visitors feel at home; logo, shield, seal and wordmark belong to Emory University. The logo of the Department of Environmental Sciences (Emory College of Arts and Sciences) stands on the first page, in the menu, on the help page and here, as the department supplied it and with its permission; no other mark is used. The logo is not covered by any licence of this repository.

## Published methods behind our own code

* Shortest ways on the network of walks: E. W. Dijkstra, "A note on two problems in connexion with graphs", Numerische Mathematik 1, 1959.
* Walking time: 1.35 m/s, an ordinary easy pace.
