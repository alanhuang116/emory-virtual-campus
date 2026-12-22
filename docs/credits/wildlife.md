# Squirrels, birds and insects

## Shipped data

| File | What | Source | Licence |
|---|---|---|---|
| `public/assets/life/life.bin.gz`, `life.json` | shape, skeleton and three levels of detail of the eastern grey squirrel, an acorn | our own model, written as code (`tools/life/squirrel_*.py`, `clay.py`, `geo.py`, `fur.py`, `pack.py`). Proportions from usual field guide figures (head and body about 25 cm, tail about 22 cm) | part of this project |
| `public/assets/life/atlas.ktx2`, `atlas_n.ktx2` | colour and surface of the coat, hair cards, tail | computed hair by hair by our own code (`tools/life/fur.py`, `squirrel_paint.py`, `squirrel_cards.py`), no photographs | part of this project |

All movements are our own work, keyed as code (`src/world/life/clips.ts`). There are no sounds in this module: it only tells the audio module who calls and where, see `audio.md`.
Photographs, films and museum scans of real animals were only looked at for comparison; none is shipped and none was traced.

## Published methods and knowledge behind our own code

* Surface of the modelled body: W. E. Lorensen and H. E. Cline, "Marching Cubes", SIGGRAPH 1987, as implemented in scikit-image (BSD 3-clause; used when building, not shipped); levels of detail reduced with meshoptimizer by Arseny Kapoulkine (MIT; used when building, not shipped).
* Change from one movement to the next: D. Bollo, "Inertialization: High-Performance Animation Transitions in Gears of War", Game Developers Conference, 2018.
* Dissolve pattern: J. Jimenez, "Next Generation Post Processing in Call of Duty: Advanced Warfare", SIGGRAPH 2014 (interleaved gradient noise).
