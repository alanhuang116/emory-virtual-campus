"""The ordinary buildings of the campus core, built by rule from outline, lidar, facts and the tables in tools/buildings/ordinary (docs/buildings/KIT.md, "Ordinary buildings").

    python tools/buildings/generate.py way/51310163 way/41556695      these
    python tools/buildings/generate.py --near 40                      the 40 nearest to the walks that nobody has modelled
    python tools/buildings/generate.py --all                          every one of the core
    ... --check                                                       also ask foot.py about the ground floor of each

Result: .cache/buildings/g-<name>-<number>.npz like any landmark. A building that somebody models by hand later replaces its generated one."""
from __future__ import annotations
import glob, json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [p for p in (os.environ.get("EMORY_KIT"), HERE, os.path.join(HERE, "gen")) if p]  # EMORY_KIT: folder of a kit under development
if os.environ.get("EMORY_KIT"): import kit  # noqa: E401  before the other modules put the released one first
os.environ.setdefault("NUMBA_NUM_THREADS", "4")


def BUDGET(b, g):
    """Triangles per stage: large buildings may have more."""
    return (35000, 9000, 2200) if sum(s.poly.area for s in g.shells) > 1500 else (25000, 4800, 900)


def one(a):
    bid, check = a; t = time.time()
    try:
        from build import Gen
        from kit.building import register
        g = Gen(bid); b = g.build(); b.save(quiet=True, budget=BUDGET(b, g)); s = b.stats; r = dict(id=bid, slug=b.slug, name=b.name, use=g.sp["use"], tris=s["tris"], s=round(time.time() - t, 1), warn=s["warnings"], doors=len(g.done_doors))
        if not os.environ.get("EMORY_ROOT"): register(b.slug, generated=True); import covers; covers.lay(b.slug, os.path.join(HERE, "../../.cache/buildings"))
        if check: import foot; F, _ = foot.check(("_dev-" if os.environ.get("EMORY_ROOT") else "") + b.slug); r["foot"] = [f"rule {f.rule}: x {f['u']:.1f} y {f['v']:.1f} z {f.z:.2f} {f.text}" for f in F if not f.note and not f.get("ok")]
        return r
    except Exception as e:
        import traceback; return dict(id=bid, error=f"{type(e).__name__}: {e}", trace="\n".join(v[:170] for v in traceback.format_exc().splitlines()[-7:-1]), s=round(time.time() - t, 1))


def stale():
    """Generated files that nobody needs any more: the building has been modelled by hand since, or its name in the tables (and with it the name of the file) has changed."""
    import table
    n = 0
    for f in glob.glob(os.path.join(table.INDEX, "g-*.json")):
        q = json.load(open(f, encoding="utf8")); ids = q.get("osm", [])
        renamed = len(ids) == 1 and ids[0] in table.table() and q["slug"] != (now := table.spec(ids[0])["slug"]) and os.path.exists(os.path.join(table.INDEX, now + ".json"))
        if renamed or any(i in table.modelled() or i in table.TAKEN or i in table.briefed() or (table.table().get(i) or {}).get("skip") for i in ids): [os.remove(p) for p in (f, os.path.join(os.path.dirname(table.INDEX), q["slug"] + ".npz")) if os.path.exists(p)]; n += 1
    return n


def main(argv):
    import table
    ids = [a for a in argv if "/" in a and not a.startswith("--")]; chk = "--check" in argv
    if "--near" in argv: ids += [i for _, i in table.wanted(int(argv[argv.index("--near") + 1]))]
    if "--all" in argv: ids += [i for _, i in table.wanted()]
    if not ids: sys.exit(__doc__)
    t = time.time(); jobs = [(i, chk) for i in dict.fromkeys(ids)]
    if len(jobs) == 1: R = [one(jobs[0])]
    else:
        from multiprocessing import Pool
        with Pool(min(6, len(jobs))) as p: R = p.map(one, jobs, chunksize=1)
    bad = 0
    for r in R:
        if "error" in r: bad += 1; print(f"FAILED {r['id']}: {r['error']}\n{r['trace']}"); continue
        print(f"{r['slug'][:44]:44s} {r['use']:9s} {r['tris'][0]:6d} {r['tris'][1]:5d} {r['tris'][2]:4d}  {r['doors']} doors  {r['s']:4.1f} s" + (f"  ground floor: {len(r['foot'])}" if "foot" in r else "")); [print("    !", w[:200]) for w in r["warn"]]; [print("    ", w[:170]) for w in r.get("foot", [])[:14]]
    if not os.environ.get("EMORY_ROOT") and stale(): print("files of buildings that are modelled by hand, left out or renamed by now have been removed")
    print(f"{len(R) - bad} built, {bad} failed, {sum(r['tris'][0] for r in R if 'tris' in r)} triangles near, {time.time() - t:.0f} s"); return bad


if __name__ == "__main__": sys.exit(1 if main(sys.argv[1:]) else 0)
