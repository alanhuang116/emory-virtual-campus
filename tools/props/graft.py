"""Take the things of one place from a dry run and leave everything else as it stands.

    python -X utf8 tools/props/place.py --dry                            (about three minutes)
    python -X utf8 tools/props/graft.py X Y R [X Y R ...] [--look]       circles in campus metres; --look only says what would change
    python -X utf8 tools/props/pack_places.py, build_lib.py, check.py    (as in run.py)

place.py draws all its chances from one stream: a thing more or less at the start of the list and cars, bicycles and cups change places all over the campus.  Whoever has corrected one place takes only that place."""
import json, os, sys
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); OLD, NEW = os.path.join(ROOT, "data", "geo", "props.json"), os.path.join(ROOT, ".cache", "props", "props_dry.json")


def main():
    look = "--look" in sys.argv; C = np.array([float(a) for a in sys.argv[1:] if a != "--look"]).reshape(-1, 3); here = lambda p, more=0.: any(np.hypot(p["x"] - x, p["y"] - y) < r + more for x, y, r in C); say = lambda p: json.dumps(p, ensure_ascii=False)
    A, B = (json.load(open(f, encoding="utf8")) for f in (OLD, NEW)); new = [p for p in B if here(p)]; a, b = {say(p) for p in A if here(p)}, {say(p) for p in new}; gone = [say(p) for p in A if here(p) and say(p) not in b]; come = [say(p) for p in new if say(p) not in a]
    print(f"{len(gone)} things go"); print("\n".join("  " + s for s in gone)); print(f"{len(come)} things come"); print("\n".join("  " + s for s in come))
    rim = {say(p) for p in A if here(p, 1.5) and not here(p, -1.5)} ^ {say(p) for p in B if here(p, 1.5) and not here(p, -1.5)}; print(f"at the rim, where a group could be torn apart: {len(rim)}"); print("\n".join("  " + s for s in sorted(rim)))
    if look: return
    out, put = [], False                                                               # the new ones come where the first old one stood, the order of all others stays
    for p in A:
        if not here(p): out.append(p); continue
        if not put: out += new; put = True
    out += [] if put else new
    with open(OLD + ".tmp", "w", encoding="utf8") as d: d.write("[\n" + ",\n".join(say(o) for o in out) + "\n]\n")
    os.replace(OLD + ".tmp", OLD); print(len(A), "->", len(out), "things")


if __name__ == "__main__": main()
