"""Write a texture of the props as two files: <name>.ktx2 with every level but the largest, which is all that the start of the game needs, and <name>_top.ktx2 with the largest alone,
fetched while the visitor already walks (src/world/props.ts `refine`).

    python -I -X utf8 tools/props/ktx2.py [name ...]        encode again from the pictures in .cache/props/tex; with --dry into .cache/props/dry"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cv2
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); TEX = os.path.join(ROOT, ".cache", "props", "tex"); OUT = os.path.join(ROOT, *((".cache", "props", "dry") if "--dry" in sys.argv else ("public", "assets", "props")))


def write(name, files, quality=2, rdo=1.):
    """files = one picture per layer. rdo: smaller files at the price of noise; outlines in the distance fields of the cars become wavy with it, so they go without."""
    exe = next(os.path.join(a, f) for a, _, fs in os.walk(os.path.join(ROOT, ".cache", "tools", "ktx", "app")) for f in fs if f in ("toktx.exe", "toktx")); half = []
    for f in files: im = cv2.imread(f, cv2.IMREAD_UNCHANGED); p = os.path.join(TEX, "half_" + os.path.basename(f)); cv2.imwrite(p, cv2.resize(im, (im.shape[1] // 2, im.shape[0] // 2), interpolation=cv2.INTER_AREA)); half.append(p)
    enc = ["--assign_oetf", "linear", *(["--layers", str(len(files))] if len(files) > 1 else []), "--encode", "uastc", "--uastc_quality", str(quality), *(["--uastc_rdo_l", str(rdo)] if rdo else []), "--zcmp", "20", "--"]; size = []
    for out, fs, mip in ((name, half, ["--genmipmap", "--filter", "box"]), (name + "_top", files, [])):
        p = os.path.join(OUT, out + ".ktx2"); subprocess.run([exe, "--t2", *mip, *enc, p + ".new", *fs], check=True); q = p + ".new"; q = q if os.path.exists(q) else q + ".ktx2"; os.replace(q, p); size.append(os.path.getsize(p) // 1000)
    print(name, *size, "kB")


def again(only=()):
    from materials import LAYERS
    for name, files, kw in (("detail", [k + ".png" for k in LAYERS], dict(rdo=1.6)), ("signs", ["signs.png"], {}), ("cars", ["cars0.png", "cars1.png"], dict(quality=3, rdo=0))):
        if not only or name in only: write(name, [os.path.join(TEX, f) for f in files], **kw)


if __name__ == "__main__": again([a for a in sys.argv[1:] if a[0] != "-"])
