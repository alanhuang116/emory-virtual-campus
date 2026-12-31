"""The whole ground, step by step, in this order:

  .cache/tools/venv/Scripts/python.exe -X utf8 tools/ground/build_all.py                  everything (about half an hour)
  .cache/tools/venv/Scripts/python.exe -X utf8 tools/ground/build_all.py heights          from one step to the end
  .cache/tools/venv/Scripts/python.exe -X utf8 tools/ground/build_all.py heights bake     from one step to another

Work files go to .cache/ground, finished files wait in .cache/ground/stage (look at them with dev/ground.html?stage=1) until the step publish puts all of them into public/assets at once.
After it the stairs, garden walls and the railway have to be packed with the buildings: node tools/buildings/pack/pack.mjs, or tools/refresh.mjs.
A new model of a building, or a changed one: from footprints.  New orders of the modellers (*_terrain.json): from walls.  A correction in edits.py: from final.
A single place (places.json, or a list in late.py): from late, with LATE_FROM=final_x.pkl, the layout as `final` left it before those corrections; copy final.pkl to final_x.pkl whenever `final` has run anew."""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
STEPS = ["evidence", "fit_ways", "smooth_ways", "segment", "redness", "layout",  # what the aerial photo, the map and the laser survey say
         "footprints", "flats", "walls", "stairs", "final", "late",              # houses, walls, stairs; the layout of all surfaces; corrections place by place
         "heights", "kerbs", "banks", "bridges", "mesh2d", "soil", "macro", "walk",  # the shape; kerbs; no paving on steep banks; triangles; litter and wear; slow colours; what one walks on
         "pack", "lanes", "markings", "heights_small", "pieces", "far", "rims", "bake", "raised",  # the files of the browser; what of the drawn ground lies over the height grid
         "publish",
         "rails"]  # the railway: small models that lie on the finished ground
PLAIN = {"walls", "stairs", "pieces", "rails"}  # they load parts of tools/buildings and run as scripts


def command(s):
    if s == "bake": return ["node", os.path.join(HERE, "bake.mjs"), os.path.join(".cache", "ground", "stage"), os.path.join(".cache", "ground", "stage", "ground")]
    if s == "raised": return ["node", os.path.join(HERE, "raised.mjs"), "--stage"]
    if s in PLAIN: return [sys.executable, "-X", "utf8", "-W", "ignore", "-u", os.path.join(HERE, s + ".py")]
    if s == "mesh2d": return [sys.executable, "-I", "-X", "utf8", "-W", "ignore", "-u", os.path.join(HERE, s + ".py")]  # starts processes of its own
    return [sys.executable, "-I", "-X", "utf8", "-W", "ignore", "-u", "-c", f"import sys; sys.path.insert(0, r'{HERE}'); import {s}; {s}.main()"]


if __name__ == "__main__":
    a = STEPS.index(sys.argv[1]) if len(sys.argv) > 1 else 0; b = STEPS.index(sys.argv[2]) + 1 if len(sys.argv) > 2 else len(STEPS)
    for s in STEPS[a:b]:
        t = time.time(); r = subprocess.run(command(s), cwd=ROOT); print("==", s, "exit", r.returncode, round(time.time() - t, 1), "s", flush=True)
        if r.returncode: sys.exit(r.returncode)
