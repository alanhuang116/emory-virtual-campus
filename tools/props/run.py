"""Everything of the props in the right order, after the ground, a building or a list of places has changed:

    python -X utf8 tools/props/run.py [--dry]            about two minutes; a second run is quicker, because models and compressed files are kept

library (only when a model has changed) -> places -> packing -> library again (which levels belong to its first file depends on what stands where a visit begins), at the same time the check.
Afterwards the lamps of the night have to be baked again, because lamps.json may have changed. With --dry everything goes to .cache/props/dry and the game stays as it is."""
import glob, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
HERE = os.path.dirname(os.path.abspath(__file__)); CACHE = os.path.join(HERE, "..", "..", ".cache", "props"); DRY = [a for a in sys.argv[1:] if a == "--dry"]


def step(name, last, *more):
    t = time.time(); r = subprocess.run([sys.executable, "-X", "utf8", "-W", "ignore", os.path.join(HERE, name), *more], capture_output=True, text=True, encoding="utf8", errors="replace"); L = r.stdout.rstrip().splitlines()
    print(f"{name} {time.time() - t:.0f} s"); print("\n".join("  " + l[:400] for l in L[-last:]))
    if r.returncode: sys.exit("FAILED\n" + r.stderr[-3000:])
    return L


if __name__ == "__main__":
    t = os.path.join(CACHE, "types.json"); model = [f for f in glob.glob(os.path.join(HERE, "*.py")) if os.path.basename(f) not in ("run.py", "place.py", "everyday.py", "sitedata.py", "pack_places.py", "check.py", "overlay.py", "campus.py", "room.py", "roads.py")] + [os.path.join(CACHE, "atlas.json")]
    if not os.path.exists(t) or max(map(os.path.getmtime, model)) > os.path.getmtime(t): step("build_lib.py", 1, *DRY)
    step("place.py", 1, *DRY); step("pack_places.py", 1, *DRY)
    with ThreadPoolExecutor(2) as two: [r.result() for r in (two.submit(step, "build_lib.py", 1, *DRY), two.submit(step, "check.py", 40, *([os.path.join(CACHE, "props_dry.json")] if DRY else [])))]
