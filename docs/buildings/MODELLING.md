# Modelling a landmark: what counts

For the people (and agents) who write the scripts in `tools/buildings/landmarks/`. How the kit works is in `KIT.md`; what each building looks like is in its brief next to this file.

## The goal

The visitor walks past the building at 5 to 40 metres, in sun, rain and at night, and has perhaps stood in front of the real one. It must be *this* building, not one like it:
right size, right number of windows in the right places, right doors, right stone, right roof. The owner of the project asked for "absolute" realism and for finer modelling twice.

## One building, start to finish

1. Read its brief, look at **all** its photographs (`.cache/ref/...`, listed at the end of the brief), and run `survey.py`.
2. Massing and roof, `check.py`: roof median under 0.15 m, outline median under 0.15 m where there is lidar.
3. Facades, the ones people see first. Count windows and panes on the photographs; measure with `photo.py flat`; never space them "by eye".
4. The entrance: steps, rails, lamps, doors, lettering, canopy. This is what people walk up to; give it half of the triangles.
5. The sides and the back. Nothing may be blank just because no photograph shows it: continue the scheme and write `b.note("...")`.
6. Compare: at least two solved photographs per important side (`photo.py compare`), and `camera.py` from eye height at 4 m, 12 m and 40 m on every side people can reach.
7. `script.py --check` (no flicker, no inverted faces), `--where` for the budget, LOD1 and LOD2 looked at once.

Then the next building. Come back at the end and look at all of yours again with fresh eyes: the first is usually the one that needs it.

## What makes it look real

* Depth. Reveals 0.10 to 0.30 m, cornices that throw a shadow, frames behind the wall face, glass behind the frame.
* Things that run down and along the wall: downpipes with their kinks, gutters, vents, lamps, cameras, conduit, hose bibs, louvres, basement windows with their wells,
  handrails, door closers. Kit parts first; they are what separates a building from a model.
* Differences. The odd window that is a louvre, the blocked bay, the later extension in another brick, the ground that drops along one side.
* The foot of the building. Walls go into the ground everywhere; plinth and steps follow the terrain; no floating corners, no buried door.
* People height. Door handles at 1.0 m, rails at 0.9 m, risers 0.15 m.
* Material by material as in the brief, including the tint. If a stone or brick is missing or wrong in `materials.json`, ask the facade agent through `main` with a photograph.

## Doors, steps and collision

Doors on the ground must be reachable on foot: the landing in front of them is walkable and meets the drawn terrain within 3 cm, or steps and ramps lead there. The visitor cannot go inside;
glass doors show the room behind them (`use="lobby"`). Arcades, porches and passages that people can really walk through stay open, with ceiling and floor.
Paths, street stairs, free-standing walls away from the building, benches, lamps along paths and plants belong to other modules.

## Limits

* LOD0 up to 60 000 triangles for the big or famous ones, 15 000 to 30 000 for the others.
* No logos, seals or shields. Names of buildings in plain letters are fine.
* Nothing made from photographs ships. They are for measuring.
* Do not edit the kit, the materials or another building. Ask the kit's author; parts come back within minutes.
* Do not run the packer (`tools/buildings/pack/pack.mjs`); main repacks. Look at your building with `dev/building.html` and `camera.py`.
* One headless browser at a time per agent, and stop what you start. Temporary pictures go to `.cache/shots/<slug>/`.

## Hand over

One table: building, triangles LOD0/1/2, roof and outline error, photographs compared, what is guessed, what a visitor who knows the building would notice first. Honest beats complete.

## More photographs

Emory's digital library has hundreds of unobstructed old photographs (frontal, few trees, up to 5000 px) that solve cameras and blind sides better than the tourist pictures:
`https://digital.library.emory.edu/catalog.json?q=glenn+memorial&per_page=100` lists them (ids like `28380gb64h-cor`). For the picture read `https://curate.library.emory.edu/iiif/<id>/manifest`,
take `sequences[0].canvases[n].images[0].resource.service.@id` and append `/full/!2400,2400/0/default.jpg`. For Glenn Memorial it gave the rear front, the steeple at eye level and a basement
plan with dimensions. For looking and measuring only, like everything below `.cache/ref`; check what has been altered since. Ask slowly (one request at a time), as `campus-research-script/1.0`.
