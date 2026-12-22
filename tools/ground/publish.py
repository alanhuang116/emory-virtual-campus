"""Put a finished build in place at once: .cache/ground/stage -> public/assets, and its records into world.json (only the keys that the build has written)."""
import json, os, shutil, time
from gcommon import *


def swap(a, b):
    """Windows refuses while another program (a web server) reads the file; try for a few seconds."""
    for i in range(40):
        try: return os.replace(a, b)
        except PermissionError:
            if i == 39: raise
            time.sleep(.25)


def main():
    n = 0
    for d in ("ground", "world"):
        for at, _, files in os.walk(os.path.join(STAGE, d)):
            to = os.path.join(ROOT, "public", "assets", os.path.relpath(at, STAGE)); os.makedirs(to, exist_ok=True)
            for f in sorted(files): a, b = os.path.join(at, f), os.path.join(to, f); shutil.copyfile(a, b + ".tmp"); swap(b + ".tmp", b); os.remove(a); n += 1
    r = os.path.join(STAGE, "record.json")
    if os.path.exists(r):
        f = os.path.join(WORLD, "world.json"); w = json.load(open(f, encoding="utf8"))
        for k, v in json.load(open(r, encoding="utf8")).items():
            o = w; *path, last = k.split(".")
            for q in path: o = o[q]
            o[last] = v
        json.dump(w, open(f + ".tmp", "w", encoding="utf8"), indent=1); swap(f + ".tmp", f); os.remove(r)
    print("published", n, "files")


if __name__ == "__main__": main()
