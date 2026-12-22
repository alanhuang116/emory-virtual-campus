"""Run the ground pipeline in order: python tools/ground/build_all.py [first step] [last step].  Work files go to .cache/ground, results to public/assets/ground
(by the last step, publish)."""
import os, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
STEPS = ["evidence", "fit_ways", "smooth_ways", "segment", "redness", "layout", "footprints", "flats", "walls", "final", "heights", "bridges", "kerbs", "mesh2d", "soil", "pack", "macro", "walk", "publish"]

if __name__ == "__main__":
    a = STEPS.index(sys.argv[1]) if len(sys.argv) > 1 else 0; b = STEPS.index(sys.argv[2]) + 1 if len(sys.argv) > 2 else len(STEPS)
    for s in STEPS[a:b]:
        t = time.time(); r = subprocess.run([sys.executable, "-I", "-X", "utf8", "-W", "ignore", "-u", os.path.join(HERE, s + ".py")] if s == "mesh2d" else [sys.executable, "-I", "-X", "utf8", "-W", "ignore", "-u", "-c", f"import sys; sys.path.insert(0, r'{HERE}'); import {s}; {s}.main()"], cwd=os.path.dirname(os.path.dirname(HERE))); print("==", s, "exit", r.returncode, round(time.time() - t, 1), "s", flush=True)
        if r.returncode: sys.exit(r.returncode)
