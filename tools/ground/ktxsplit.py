"""A KTX2 texture (ETC1S) in parts, so that the page can start with a small one: name_s.ktx2 holds everything but the largest level, name.ktx2 only the largest level.
Small devices start with name_q.ktx2, everything but the two largest levels, and add name_h.ktx2, the second largest alone.
The browser puts the parts together again (src/world/terrain/material.ts).    python tools/ground/ktxsplit.py file.ktx2 …
Layout: https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html"""
import struct, sys


def split(path, stem=None):
    b = open(path, "rb").read(); vk, size, w, h, depth, layers, faces, levels, scheme = struct.unpack("<9I", b[12:48]); assert b[:7] == b"\xabKTX 20" and scheme == 1 and levels > 1, path; stem = stem or path[:-5]
    dfd, dfdn, kvd, kvdn = struct.unpack("<4I", b[48:64]); sgd, sgdn = struct.unpack("<2Q", b[64:80]); L = [struct.unpack("<3Q", b[80 + 24 * i:104 + 24 * i]) for i in range(levels)]; per = max(layers, 1) * faces; G = b[sgd:sgd + sgdn]

    def write(name, a, z):  # levels a … z-1; the global data keeps its code books and only the image descriptions of these levels
        g = G[:20] + G[20 + 20 * per * a:20 + 20 * per * z] + G[20 + 20 * per * levels:]; n = z - a; at = 80 + 24 * n; out = bytearray(at); D, K = b[dfd:dfd + dfdn], b[kvd:kvd + kvdn]; d0 = at; out += D; k0 = len(out); out += K; out += bytes(-len(out) % 8); g0 = len(out); out += g; pos = []
        for i in range(z - 1, a - 1, -1): pos.append((len(out), L[i][1], L[i][2])); out += b[L[i][0]:L[i][0] + L[i][1]]
        out[:80] = b[:12] + struct.pack("<9I", vk, size, max(1, w >> a), max(1, h >> a), depth, layers, faces, n, scheme) + struct.pack("<4I", d0, len(D), k0 if K else 0, len(K)) + struct.pack("<2Q", g0, len(g))
        for i, p in enumerate(reversed(pos)): out[80 + 24 * i:104 + 24 * i] = struct.pack("<3Q", *p)
        open(name, "wb").write(out); return len(out) // 1000

    if stem.endswith("_s"): return write(stem[:-2] + "_q.ktx2", 1, levels), write(stem[:-2] + "_h.ktx2", 0, 1)  # from the half file alone
    return write(stem + "_q.ktx2", 2, levels), write(stem + "_h.ktx2", 1, 2), write(stem + "_s.ktx2", 1, levels), write(path if stem == path[:-5] else stem + ".ktx2", 0, 1)


if __name__ == "__main__":
    for f in sys.argv[1:]: print(f, *split(f), "kB")
