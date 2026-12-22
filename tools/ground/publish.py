"""Put a finished build in place at once: .cache/ground/stage -> public/assets, and its records into world.json (only the keys that the build has written)."""
import json, os, shutil
from gcommon import *


def main():
    n = 0
    for d in ("ground", "world"):
        for f in sorted(os.listdir(os.path.join(STAGE, d))):
            a, b = os.path.join(STAGE, d, f), os.path.join(ROOT, "public", "assets", d, f); shutil.copyfile(a, b + ".tmp"); os.replace(b + ".tmp", b); os.remove(a); n += 1
    r = os.path.join(STAGE, "record.json")
    if os.path.exists(r):
        f = os.path.join(WORLD, "world.json"); w = json.load(open(f, encoding="utf8"))
        for k, v in json.load(open(r, encoding="utf8")).items():
            o = w; *path, last = k.split(".")
            for q in path: o = o[q]
            o[last] = v
        json.dump(w, open(f + ".tmp", "w", encoding="utf8"), indent=1); os.replace(f + ".tmp", f); os.remove(r)
    print("published", n, "files")


if __name__ == "__main__": main()
