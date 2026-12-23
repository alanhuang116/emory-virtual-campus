# Squirrels, birds and insects

## Shipped data

| File | What | Source and author | Licence |
|---|---|---|---|
| `public/assets/life/life.bin.gz`, `life.json` | shape, skeleton and three levels of detail of the eastern grey squirrel; an acorn | our own model, written as code (`tools/life/squirrel_*.py`, `clay.py`, `geo.py`, `fur.py`). Proportions from the usual figures of field guides (head and body about 25 cm, tail about 22 cm) | part of this project |
| the same files | shape, skeleton and three levels of detail of seven kinds of birds | our own models, written as code (`tools/life/bird_*.py`); lengths from field guides, the outline of the body measured on the scans listed below | our part: part of this project; the scans: CC BY 4.0 |
| `public/assets/life/atlas.ktx2`, `atlas_n.ktx2` | coat and tail of the squirrel; house sparrow, cock and hen; butterflies, moth, bee | computed hair by hair and feather by feather by our own code (`fur.py`, `squirrel_paint.py`, `squirrel_cards.py`, `bird_paint.py`, `insect_paint.py`), no photographs, no scans | part of this project |
| the same files | plumage of robin, cardinal, blue jay, crow, red-tailed hawk and pigeon | the six scans listed below, unrolled, cleaned and completed | CC BY 4.0, https://creativecommons.org/licenses/by/4.0/ |

## Scans of birds

| Bird | Name of the work | Author | Address |
|---|---|---|---|
| American robin | **"American Robin"** | Min Jang | https://sketchfab.com/3d-models/american-robin-552994f9499445fa899c2f223beba46e |
| Northern cardinal | **"Nothern Cardinal Male"** | Min Jang | https://sketchfab.com/3d-models/nothern-cardinal-male-077430ae3fcc430184f66a64f447213b |
| Blue jay | **"Blue Jay - Cyanocitta cristata"** (specimen MLZ:Bird:65124) | MooreLab | https://sketchfab.com/3d-models/blue-jay-cyanocitta-cristata-bbe937f9a0ea441496159d8f7821d07f |
| American crow | **"American Crow"**, from the educational collection of the Carnegie Museum of Natural History | Innovation Studio | https://sketchfab.com/3d-models/american-crow-56e3d41fcab24b6699abf536419b7c47 |
| Red-tailed hawk | **"Red-tailed Hawk"**, from the same collection | Innovation Studio | https://sketchfab.com/3d-models/red-tailed-hawk-a0154c1dde464e54a8017998c1afd4f3 |
| Rock pigeon | **"pigeon - 3dModel - Free"** | velvel | https://sketchfab.com/3d-models/pigeon-3dmodel-free-e3ee02557a7d43a59ac030f5292aa2d3 |

All six: Creative Commons Attribution 4.0 International, https://creativecommons.org/licenses/by/4.0/ . The authors have nothing to do with this game and do not endorse it.

**What we changed:** the colours of each scan were unrolled into a picture along the body, labels, seams, gaps and faded patches taken out, brightness and tones corrected towards the living bird, and the relief of the feathers computed anew. Painted by our code: the open wings and the tails of all six, the closed wings of robin, blue jay and crow, the bars on the wing of the pigeon, bills, legs and eyes. The shape is a new model in the posture of a living bird; nothing of the original meshes is shipped.

## Our own work

All movements (gaits, wingbeats, landings, feeding, preening) and the behaviour are ours, written as code (`src/world/life/*.ts`). There are no sounds in this module: it only tells the audio module who calls and where, see `audio.md`.
Photographs, films and other models of real animals were only looked at for comparison; none is shipped and none was traced. That holds for the squirrel as well: no scan went into it.

## Published methods and knowledge behind our own code

* Runs and pauses of the robin on a lawn: F. H. Heppner, "Sensory Mechanisms and Environmental Clues Used by the American Robin in Locating Earthworms", The Condor 67, 1965.
* Wingbeats, speeds, sizes, flocks and seasons of birds and insects: usual figures of field guides, rounded.
* Surface of the modelled bodies: W. E. Lorensen and H. E. Cline, "Marching Cubes", SIGGRAPH 1987, as implemented in scikit-image (BSD 3-clause; used when building, not shipped); levels of detail reduced with meshoptimizer by Arseny Kapoulkine (MIT; used when building, not shipped); scans read with trimesh (MIT; used when building, not shipped).
* Change from one movement to the next: D. Bollo, "Inertialization: High-Performance Animation Transitions in Gears of War", Game Developers Conference, 2018.
* Dissolve pattern: J. Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014 (interleaved gradient noise).
