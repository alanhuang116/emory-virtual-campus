"""Put a finished build in place at once: .cache/ground/stage -> public/assets, its records into world.json (only the keys that the build has written), and the models of its stairs
and walls -> .cache/buildings (then the buildings have to be packed again: node tools/buildings/pack/pack.mjs, or tools/refresh.mjs)."""
import json, os, shutil, time
from gcommon import *


def swap(a, b):
    """Windows refuses while another program (a web server) reads the file; try for a few seconds."""
    for i in range(40):
        try: return os.replace(a, b)
        except PermissionError:
            if i == 39: raise
            time.sleep(.25)


def pieces():
    """The models of stairs and walls (pieces.py) lie with those of the buildings, where the packer finds them; a tile without any of them now loses its old file."""
    A, B = os.path.join(WORK, "pieces"), os.path.join(ROOT, ".cache", "buildings"); new = {f for f in os.listdir(A) if f.startswith("ground-") and f.endswith(".npz") and ".tmp" not in f} if os.path.isdir(A) else set()
    if not new: return
    for f in sorted(new): shutil.copyfile(os.path.join(A, f), os.path.join(B, f + ".tmp")); swap(os.path.join(B, f + ".tmp"), os.path.join(B, f))
    for f in sorted(os.listdir(B)):
        if f.startswith("ground-") and f.endswith(".npz") and f not in new: os.remove(os.path.join(B, f))
    shutil.copyfile(os.path.join(A, "ground_pieces.json"), os.path.join(B, "ground_pieces.json.tmp")); swap(os.path.join(B, "ground_pieces.json.tmp"), os.path.join(B, "ground_pieces.json")); print("  models of stairs and walls:", len(new))


def main():
    n = 0
    for d in ("ground", "world"):
        for at, _, files in os.walk(os.path.join(STAGE, d)):
            to = os.path.join(ROOT, "public", "assets", os.path.relpath(at, STAGE)); os.makedirs(to, exist_ok=True)
            for f in sorted(files): a, b = os.path.join(at, f), os.path.join(to, f); shutil.copyfile(a, b + ".tmp"); swap(b + ".tmp", b); os.remove(a); n += 1
    A, B = os.path.join(STAGE, "flat"), os.path.join(WORK, "flat")   # the flat pieces of what is public: drawn.py reads them for other tools
    if os.path.isdir(A):
        os.makedirs(B, exist_ok=True)
        for f in sorted(os.listdir(A)): shutil.copyfile(os.path.join(A, f), os.path.join(B, f + ".tmp")); swap(os.path.join(B, f + ".tmp"), os.path.join(B, f)); os.remove(os.path.join(A, f))
    r = os.path.join(STAGE, "record.json")
    if os.path.exists(r):
        f = os.path.join(WORLD, "world.json"); w = json.load(open(f, encoding="utf8"))
        for k, v in json.load(open(r, encoding="utf8")).items():
            o = w; *path, last = k.split(".")
            for q in path: o = o[q]
            o[last] = v
        json.dump(w, open(f + ".tmp", "w", encoding="utf8"), indent=1); swap(f + ".tmp", f); os.remove(r)
    pieces()
    print("published", n, "files")


if __name__ == "__main__": main()
