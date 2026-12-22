"""Build every building, side by side, and print one line for each.

    python tools/buildings/build_all.py                       all scripts in tools/buildings/landmarks (files starting with _ are examples and are left out)
    python tools/buildings/build_all.py candler callaway      only scripts whose name contains one of the words
    options: --jobs 6   processes at a time;   --nocheck   skip the comparison with the lidar;   --stale   only scripts newer than their .npz

Every script defines build(), which returns its Building (or a list of them) without saving; save() is called here. The list of finished buildings with the measured
errors is .cache/buildings/index.json."""
from __future__ import annotations
import concurrent.futures as cf, glob, importlib.util, os, sys, time, traceback
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2"); os.environ.setdefault("NUMBA_NUM_THREADS", "6")
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
ROOT = os.path.abspath(os.path.join(HERE, "..", "..")); OUT = os.path.join(ROOT, ".cache", "buildings")


def one(script, check=True):
    """Run one landmark script; never raises."""
    t = time.time()
    try:
        sp = importlib.util.spec_from_file_location("landmark_" + os.path.basename(script)[:-3], script); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m); b = m.build(); out = []
        for q in b if isinstance(b, (list, tuple)) else [b]:
            q.save(quiet=True, **({"budget": m.BUDGET} if hasattr(m, "BUDGET") else {})); r = dict(slug=q.slug, tris=q.stats["tris"], warnings=q.stats["warnings"], notes=q.notes, script=os.path.basename(script), osm=q.osm)
            if check:
                import check as c
                r.update({k: v for k, v in c.measure(q.slug, picture=False).items() if k not in ("edges", "spots", "missing")})
            from kit.building import register
            register(q.slug, script=r["script"], **{k: r[k] for k in ("median", "p90", "edge_median", "edge_worst") if k in r})
            out.append(r)
        out[0]["seconds"] = round(time.time() - t, 1); return out
    except BaseException as e: return [dict(slug=os.path.basename(script)[:-3], script=os.path.basename(script), error=f"{type(e).__name__}: {e}", trace=traceback.format_exc(limit=-4), seconds=round(time.time() - t, 1))]


def main():
    a = sys.argv[1:]; jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 6; words = [v for i, v in enumerate(a) if v[:2] != "--" and (i == 0 or a[i - 1] != "--jobs")]; t = time.time()
    S = [f for f in sorted(glob.glob(os.path.join(HERE, "landmarks", "*.py"))) if not os.path.basename(f).startswith("_") and (not words or any(w in os.path.basename(f) for w in words))]
    if "--stale" in a:
        made = {}
        for f in glob.glob(os.path.join(OUT, "*.npz")): made[os.path.basename(f)[:-4]] = os.path.getmtime(f)
        S = [f for f in S if made.get(os.path.basename(f)[:-3].split("_", 1)[-1].replace("_", "-"), 0) < os.path.getmtime(f)]
    if not S: return print("nothing to build")
    print(f"{len(S)} scripts, {jobs} at a time\n{'building':<28}   LOD0   LOD1  LOD2   seconds"); rows = []
    with cf.ProcessPoolExecutor(jobs) as ex:
        for f in cf.as_completed([ex.submit(one, s, "--nocheck" not in a) for s in S]):
            for r in f.result():
                rows.append(r)
                if "error" in r: print(f"{r['slug']:<28} FAILED: {r['error']}\n{r['trace']}"); continue
                print(f"{r['slug']:<28} {r['tris'][0]:>6} {r['tris'][1]:>6} {r['tris'][2]:>5} {r.get('seconds', 0):>7}" + (f"   roof median {r['median']:.2f} p90 {r['p90']:.2f}" if "median" in r else "") + (f"   outline median {r['edge_median']:.2f} worst {r['edge_worst']:.2f}" if "edge_median" in r else "") + (f"   {r['note']}" if "note" in r else ""), flush=True)
                for w in r["warnings"]: print("     !", w)
    bad = sum("error" in r for r in rows); print(f"{len(rows) - bad} built, {bad} failed, {time.time() - t:.0f} s")


if __name__ == "__main__": main()
