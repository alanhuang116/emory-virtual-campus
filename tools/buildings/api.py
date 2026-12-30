"""List of everything the building kit offers, with parameters, taken from the code itself.

    python tools/buildings/api.py                 the whole list
    python tools/buildings/api.py window steps    only entries whose name or description contains one of the words
    python tools/buildings/api.py --write         refresh the list at the end of docs/buildings/KIT.md"""
import inspect, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import openings, roofs, shapes, site, classical, mesh, survey, building, walls
try: from kit import fittings
except ImportError: fittings = None
from kit import roofscape

DOC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "docs", "buildings", "KIT.md"); MARK = "<!-- list of builders, written by tools/buildings/api.py -->"


def sig(f, skip=("self",)):
    try: s = inspect.signature(f)
    except (TypeError, ValueError): return "(…)"
    out = []; star = False
    for p in s.parameters.values():
        if p.name in skip: continue
        if p.kind is p.KEYWORD_ONLY and not star: out.append("*"); star = True
        if p.kind is p.VAR_POSITIONAL: star = True
        v = "" if p.default is p.empty else "=" + _short(p.default); out.append({p.VAR_POSITIONAL: "*", p.VAR_KEYWORD: "**"}.get(p.kind, "") + p.name + v)
    return "(" + ", ".join(out) + ")"


def _short(v):
    for n in ("ALL", "MID", "FINE", "FAR", "COARSE"):
        if v is getattr(mesh, n): return n
    s = re.sub(r"(?<![\d])0\.(\d)", r".\1", repr(v)); return s if len(s) < 34 else "…"


def doc(f): d = inspect.getdoc(f) or ""; return re.sub(r"\s+", " ", d).strip()


def entry(name, f, text=None): t = text if text is not None else doc(f); return f"* `{name}{sig(f)}`" + (f"  \n  {t}" if t else "")


def methods(cls, only=None, prefix="", skip=()):
    out = []
    for n, f in cls.__dict__.items():
        if n.startswith("_") or n in skip or (only and not only(f)): continue
        g = f.fget if isinstance(f, property) else getattr(f, "__func__", f)
        if isinstance(f, property): out.append((n, f"* `{prefix}{n}`" + (f"  \n  {doc(g)}" if doc(g) else "")))
        elif callable(g): out.append((n, entry(prefix + n, inspect.unwrap(g))))
    return out


def cls_entry(c): t = doc(c); return entry(c.__name__, c.__init__, t)


def groups():
    src = lambda m: (lambda f: getattr(inspect.unwrap(f), "__code__", None) is not None and os.path.samefile(inspect.unwrap(f).__code__.co_filename, m.__file__))
    B, W, F, R, Q, S = building.Building, walls.Walls, walls.Facade, roofs.Roof, mesh.Part, survey.Survey
    yield "Building `b`", [("Building", cls_entry(B))] + methods(B, skip=("finish", "to_world", "main", "ground_along"))
    yield "A run of walls `w = b.walls(...)`", methods(W, skip=("finish",))
    yield "One side of it, a facade `f`", methods(F, skip=("build", "surface"))
    yield "Openings: everything that is cut into a wall", [(c.__name__, cls_entry(c)) for c in (openings.Opening, openings.Window, openings.Door, openings.Curtain, openings.Void, openings.Panel, openings.Niche)] + [("LOZENGE", entry("LOZENGE", openings.LOZENGE))]
    yield "Fillings of a window light", [(c.__name__, cls_entry(c)) for c in (openings.Sash, openings.Fixed, openings.Casement, openings.Leaf, openings.Louver, openings.Solid, openings.Fan)]
    yield "Mouldings: `Profile` step by step", methods(shapes.Profile, skip=("ab", "simplified"))
    yield "Mouldings: ready-made profiles `P`", methods(shapes.P, prefix="P.")
    yield "Drawing by hand: every `p` and `b`", methods(Q, src(mesh), skip=("main", "flat", "to_part", "counts", "emit")) + methods(Q, src(shapes))
    yield "Joinery by hand", methods(Q, src(openings)) + [("sector", entry("sector", openings.sector))]
    yield "Ornament", methods(Q, src(classical)) + [(n, entry(n, getattr(classical, n))) for n in ("polygon", "spiral")]
    yield "Roofs `r = b.roof(...)`", [("stage", entry("stage", roofs.stage))] + methods(R, skip=("finish",)) + [("offset_ring", entry("offset_ring", roofs.offset_ring))]
    yield "Flat roofs and what stands on roofs", methods(Q, src(roofs))
    yield "Steps, ramps, terraces, railings, lamps, pipes", methods(Q, src(site))
    if fittings: yield "Small things on walls, at doors and on flat roofs", methods(Q, src(fittings))
    yield "Machines and everything else on roofs (see ROOFS.md; common to all: tint, seed, far, solid, shadow, drop, slope, lod)", methods(Q, src(roofscape))
    yield "Measuring `s = b.survey`", methods(S) + [(n, entry(n, getattr(survey, n))) for n in ("footprint", "ground_height", "emory_outline", "main_angle")]


def text(words=()):
    out = []
    for title, items in groups():
        k = [t for n, t in items if not words or any(w.lower() in (n + t).lower() for w in words)]
        if k: out += [f"### {title}", ""] + k + [""]
    return "\n".join(out)


if __name__ == "__main__":
    a = [v for v in sys.argv[1:] if v[:2] != "--"]
    if "--write" in sys.argv:
        s = open(DOC, encoding="utf8").read(); h = s.split(MARK)[0].rstrip() + "\n\n" + MARK + "\n\n" + text().rstrip() + "\n"; open(DOC, "w", encoding="utf8", newline="\n").write(h); print(f"{DOC}: {h.count(chr(10))} lines")
    else: print(text(a) or "nothing found")
