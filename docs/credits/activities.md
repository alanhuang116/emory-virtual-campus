# Walking, bicycle, frisbee, shuttle

All code in `src/player/` and in `src/play/bike.ts`, `frisbee.ts`, `shuttle.ts`, `wayout.ts` and `plugs.ts` was written for this game. It uses no library but three.js (MIT licence). The models of the bicycles, the disc and the shuttle are listed in `props.md`, the sounds in `audio.md`.

## Shipped data

| File | What | Source and author | Licence | What we changed |
|---|---|---|---|---|
| `public/assets/play/shuttle.bin` | the two lines the shuttle drives, their stops, stop signs, lights and speeds | streets, lanes, bus stops, signs and crossings: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright | Open Database License (ODbL) 1.0; the lines derived from it may be used under the same licence | lanes from `tools/props/roads.py`, smoothed so that a bus of 10.7 m can drive them and stays off the kerbs (`tools/play/shuttle_path.py`) |
| `public/assets/world/plugs.json` | invisible plates in front of openings through which one would walk into a hollow house | computed from our own models of the buildings (`buildings.md`) | as the models | `node tools/play/check.mjs pits --seal` |

The two lines are made up for this game. They are not the routes or the timetable of the real shuttle, and the shuttle bears no name or mark of its operator.

## Published measurements and methods behind our own code

* Flight of the disc: lift and drag read off the wind tunnel curves in J. R. Potts and W. J. Crowther, "Disc-wing aerodynamics", ICAS 2000, https://icas.org/ICAS_ARCHIVE/ICAS2000/PAPERS/POSTERS/ICA0212P.PDF.
* Mass, moments of inertia and damping of the disc: S. Hummel, "Frisbee Flight Simulation and Throw Biomechanics", University of California, Davis, 2003, https://research.engineering.ucdavis.edu/biosport/?p=87. The numbers were compared with those in FrisPy by T. McClintock (MIT licence), https://github.com/tmcclintock/FrisPy; no code was taken over.
* Ranges and angles our flights are compared with in the tests: W. J. Crowther and J. R. Potts, "Simulation of a spin-stabilised sports disc", Sports Engineering, 2007, https://doi.org/10.1007/BF02844198; P. Lissaman and M. Hubbard, "Maximum range of flying discs", Procedia Engineering, 2010, https://doi.org/10.1016/j.proeng.2010.04.027.
* Finding out what is inside a house whose walls have gaps: A. Jacobson, L. Kavan and O. Sorkine-Hornung, "Robust inside-outside segmentation using generalized winding numbers", 2013 (`dev/ride-shell.ts`).
* The narrowest line that separates inside from outside: E. A. Dinic, "Algorithm for solution of a problem of maximum flow in networks with power estimation", 1970 (`dev/ride-seal.ts`).
