# Trees, shrubs, lawns and what lies on them

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/vegetation/leaf_half.ktx2`, `leaf_top.ktx2`, `leafn_half.ktx2`, `leafn_top.ktx2` | twigs, boughs and single leaves of 13 kinds of trees and 5 kinds of shrubs and ground covers: colour, outline, surface | built from scanned leaves by ambientCG (Lennart Demes), https://ambientcg.com: LeafSet001, 002, 003, 012, 013, 014, 016, 017, 018, 019, 022, 024, 028, 029, each at `https://ambientcg.com/a/<name>` | CC0 1.0 | leaves cut out, recoloured to measured summer leaves, bent and set on branches by our own generator, rendered with Blender (`tools/vegetation/sprites.py`, `tiles.py`, `pack_tiles.py`, `encode.py`) |
| the same files | leaves of tulip poplar, sweetgum and American holly, pine and cedar needles, bracts, petals, clover, bare twigs | drawn and modelled by our own code (`tools/vegetation/sprites_custom.py`, `tiles.py`) | part of this project | |
| `public/assets/vegetation/bark_half.ktx2`, `bark_top.ktx2`, `barkn_half.ktx2`, `barkn_top.ktx2` | bark of ten kinds: colour, depth and surface | ambientCG (Lennart Demes): Bark002, Bark007, Bark009, Bark012, each at `https://ambientcg.com/a/<name>` | CC0 1.0 | tone matched to the species, scaled, packed (`tools/vegetation/pack_bark.py`, `encode.py`) |
| the same files | | Poly Haven, Charlotte Baglioni: https://polyhaven.com/a/bark_willow_02, https://polyhaven.com/a/sakura_bark, https://polyhaven.com/a/japanese_camphor_bark, https://polyhaven.com/a/chinese_hackberry_bark, https://polyhaven.com/a/chinese_cedar_bark; Poly Haven, Dimitrios Savva: https://polyhaven.com/a/pine_bark | CC0 1.0 | the same |
| `public/assets/vegetation/models.bin.gz`, `shapes.bin.gz`, `models.json` | shapes of 33 trees and 11 shrubs and ground covers | grown by our own code (`tools/vegetation/treegen.mjs`, `shrubgen.mjs`, `build.mjs`) | part of this project | |
| `public/assets/vegetation/placement.bin.gz`, `woods.bin.gz`, `woods_ring.bin.gz`, `rings.bin.gz` | which kind of tree stands where, tree rings | computed from the measured trees below (`tools/vegetation/assign.py`, `woods.py`, `rings.py`); the kinds are a plausible guess, not a survey; some eighty trees were corrected by hand after photographs and building plans (`edits.json`) | part of this project | |
| `public/assets/vegetation/climbers.bin.gz` | ivy and young climbers on retaining walls | grown by our own code (`tools/vegetation/climbers.py`) on the walls of the ground data, see there | part of this project | |
| `public/assets/vegetation/shrubs.bin.gz` | shrubs, lily turf and flower beds along walls, on islands and at the main gate | planted by our own code (`tools/vegetation/shrubs.py`): where the lidar survey named below saw low plants they stand there with the measured height, the rest is a guess in the manner of photographs of the campus; the outlines of beds and walls come from the ground and building data, see there | part of this project | |
| `public/assets/world/trees.bin.gz` | place, height, crown radius and crown base of 110,861 trees | measured in the lidar survey "GA Statewide B3 2018" of the U.S. Geological Survey, 3D Elevation Program, https://registry.opendata.aws/usgs-lidar/ ; brought up to date with the aerial photograph of October 2025 of the National Agriculture Imagery Program, U.S. Department of Agriculture, https://planetarycomputer.microsoft.com/dataset/naip | public domain (works of the U.S. government) | single trees found in the point cloud, crown widths and new or felled trees taken from the photograph (`tools/geo/build_trees.py`); about 700 trunks moved off walks and streets |

Grass blades, clover, dandelions, the leaves and flowers of lily turf, the plants of the flower beds, ferns, ivy, fallen leaves, pine straw and bark chips round the player are made by our own code while the game runs.
Photographs of the campus and of trees were only looked at for comparison, none is shipped and none was traced.

## Published knowledge behind our own code

* Growth forms, sizes and habits of the trees: R. M. Burns and B. H. Honkala (editors), "Silvics of North America", Agriculture Handbook 654, U.S. Department of Agriculture, Forest Service, 1990 (public domain); Fire Effects Information System, U.S. Forest Service.
* Branching: A. Runions, B. Lane and P. Prusinkiewicz, "Modeling Trees with a Space Colonization Algorithm", Eurographics Workshop on Natural Phenomena, 2007.
* Random numbers in shaders: M. Jarzynski and M. Olano, "Hash Functions for GPU Rendering", Journal of Computer Graphics Techniques 9 (3), 2020.
* Leaf colours: measured by eye against photographs; order of magnitude of reflectance and transmittance after S. Jacquemoud and F. Baret, "PROSPECT: A model of leaf optical properties spectra", Remote Sensing of Environment 34, 1990.
