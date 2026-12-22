"""Eastern grey squirrel, sculpted from proportions (skull 62 mm, femur 50, tibia 62, hind foot 62, humerus 37, radius 40 mm; head and body 25 cm, tail 22 cm).
Standing pose, millimetres, Z forward, Y up, X left. The surface is the mean level of the hair tips, not the skin."""
import numpy as np
from clay import Clay

# ---- joints ------------------------------------------------------------------------------------------------------------
J = dict(pelvis=(0, 84, -55), spine1=(0, 90, -28), spine2=(0, 88, 15), neck=(0, 90, 54), head=(0, 101, 76), jaw=(0, 93, 90), ear=(12.5, 118, 87),
         uarm=(17, 64, 47), farm=(21, 40, 19), hand=(20, 9.5, 45), fingers=(20.5, 4.5, 59), thigh=(16, 78, -62), shin=(27, 50, -21), foot=(24, 13, -70),
         tail1=(0, 90, -90))
J = {k: np.array(v, float) for k, v in J.items()}
TAIL = 7; TAIL_LEN = 222.0
BONES = ['pelvis', 'spine1', 'spine2', 'neck', 'head', 'jaw', 'earL', 'earR', 'uarmL', 'farmL', 'handL', 'fingersL', 'uarmR', 'farmR', 'handR', 'fingersR', 'thighL', 'shinL', 'footL', 'thighR', 'shinR', 'footR'] + [f'tail{i + 1}' for i in range(TAIL)] + ['nut']
B = {b: i for i, b in enumerate(BONES)}
PARENT = [-1, 0, 1, 2, 3, 4, 4, 4, 2, 8, 9, 10, 2, 12, 13, 14, 0, 16, 17, 0, 19, 20, 0, 22, 23, 24, 25, 26, 27, 10]
H = J['head']

def head_parts(c):
    """Head: profile measured on photographs, with cheeks, brow, whisker pads, chin and eye sockets."""
    b = B['head']; o = (H[2], H[1])
    #        z     y     w     up    dn   e
    c.loft([(-14, 0, .5, .5, .5), (-12, 0, 7, 6, 8), (-8, 0, 12, 12.5, 13.5), (-3, 0, 15.6, 17, 17), (4, 0, 18.2, 20.6, 18.6), (12, 0, 19.2, 22.4, 18.8, 2.1), (20, -.2, 19, 22.8, 18.4, 2.15), (26, -.4, 17.9, 22.2, 17.8, 2.15), (32, -.8, 16.1, 20.8, 16.4, 2.1), (38, -1.3, 14, 18.8, 14.6, 2.1),
            (44, -1.9, 12, 16.2, 12.6, 2.1), (50, -2.4, 10.4, 13.2, 10.6, 2.15), (55, -2.7, 9.2, 10.3, 8.8, 2.2), (59, -2.8, 7.6, 7.8, 6.9, 2.2), (62, -2.8, 5.2, 5.2, 4.4, 2.2), (63.8, -2.8, .5, .5, .5)], k=9, bone=b, origin=o)
    c.ell(H + (12.4, -7.5, 14), (8, 10.5, 13), k=8, bone=b)                             # cheek
    c.ell(H + (12.4, 12.6, 22), (4.2, 3.4, 9.5), z=(-.22, -.2, 1), k=6, bone=b)         # brow above the eye
    c.ell(H + (5.4, -5.2, 54.5), (5, 4.8, 6), z=(-.24, 0, 1), k=4, bone=b)              # whisker pad
    c.ell(H + EYE + (2.6, .2, .6), (5.2, 5.6, 6.4), z=(-.36, -.1, 1), k=2.0, bone=b, cut=True)   # eye socket
    c.ell(H + (13, 12.5, 4), (5, 6, 5), k=8, bone=b)                                    # root of the ear
    c.ell(H + (0, -10.8, 48.5), (5.4, 3.4, 6.4), k=3.5, bone=B['jaw'])                  # chin
    c.ell(H + (0, -.8, 62), (4.2, 3.3, 2.3), k=1.8, bone=b)                             # nose pad
    c.cone(H + (0, -9.7, 67), H + (0, -8.8, 47), 1.0, .4, k=1.4, bone=b, cut=True)      # mouth
    c.cone(H + (0, -4.0, 65), H + (0, -9.4, 62.4), .7, .7, k=1.2, bone=b, cut=True)     # cleft of the upper lip
    c.ell(H + (2.5, -.9, 64.2), (1.3, .8, 1.3), k=.8, bone=b, cut=True)                 # nostril

def grid(nu, nv, fn, flip=False):
    """Quad grid fn(u, v) -> point, u and v from 0 to 1."""
    u, v = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing='ij'); p = np.array([fn(a, b) for a, b in zip(u.ravel(), v.ravel())]); i = np.arange(nu * nv).reshape(nu, nv)
    a, b, c, d = i[:-1, :-1].ravel(), i[1:, :-1].ravel(), i[1:, 1:].ravel(), i[:-1, 1:].ravel(); f = np.vstack([np.c_[a, b, c], np.c_[a, c, d]]); return p, f[:, ::-1] if flip else f, np.c_[u.ravel(), v.ravel()]

EAR_H = 26.0
def ear_frame():
    up = np.array([.42, .88, -.22]); up /= np.linalg.norm(up); face = np.array([.66, -.15, .74]); face -= up * face.dot(up); face /= np.linalg.norm(face); side = np.cross(up, face); return up, side, face
def ear(nu=6, nv=5, back=False):
    """Left ear: a cupped leaf, mouth to the front and side."""
    up, side, face = ear_frame(); base = H + (13.0, 12.2, 5.0)
    prof_u = [0, .12, .3, .5, .68, .82, .93, 1]; prof_w = [6.6, 8.2, 9.3, 9.3, 8.3, 6.6, 4.4, 1.5]
    def fn(u, v):
        s = v * 2 - 1; w = np.interp(u, prof_u, prof_w); lean = -4.5 * u * u; cup = (1 - u) ** .8 * 7.5 + 1.8; th = (1.5 * (1 - u) + .5) * (1 - s * s) ** .5
        d = lean + cup * (s * s - .72) * (w / 9) - (th if back else 0) ; return base + up * (u * EAR_H) + side * (s * w * (1 - .06 * cup / 8)) + face * d
    return grid(nu, nv, fn, flip=not back)

EYE = np.array([12.7, 3.6, 26.0]); EYE_R = 6.2
def eye(n=8, m=5):
    """Left eyeball: the cap that can show between the lids."""
    ax = np.array([.90, .20, .38]); ax /= np.linalg.norm(ax); a = np.cross((0, 1, 0), ax); a /= np.linalg.norm(a); b = np.cross(ax, a)
    return grid(m, n + 1, lambda u, v: H + EYE + EYE_R * (ax * np.cos(u * 1.35) + np.sin(u * 1.35) * (a * np.cos(v * 2 * np.pi) + b * np.sin(v * 2 * np.pi))))

def body(half=True):
    c = Clay()
    #        z    y    w    up   dn   e
    c.loft([(-97, 88, .5, .5, .5), (-94, 88, 8, 8, 9), (-86, 86.5, 19, 18, 22), (-73, 84.5, 28.5, 27, 32), (-56, 83.5, 33.5, 31.5, 38), (-36, 83.5, 34.5, 32.5, 41, 2.1), (-12, 84, 33, 30, 42, 2.15), (10, 84, 30.5, 26.5, 41, 2.15),
            (30, 84.5, 28, 23.5, 37, 2.1), (48, 87, 24, 21, 30), (62, 93, 18, 17, 23), (74, 98, 8, 8, 9), (77, 99, .5, .5, .5)], k=6, bone=B['spine1'])
    c.cone((0, 89, 46), (0, 101.5, 80), 22, 17.2, k=14, bone=B['neck'], flat=(1, 0, 0), amount=.92)
    c.cone((0, 78, 58), (0, 90, 84), 17, 12.5, k=10, bone=B['neck'])                                      # throat
    head_parts(c)
    # fore limb
    c.ell((15.5, 78, 41), (8.5, 24, 18), z=(0, .35, 1), k=12, bone=B['spine2'])                          # shoulder blade
    c.cone(J['uarm'] + (1, 1, -1), J['farm'], 15.0, 10.6, k=9, bone=B['uarmL'], flat=(1, 0, 0), amount=.78)
    c.cone(J['farm'], J['hand'], 10.2, 6.4, k=5, bone=B['farmL'], flat=(1, 0, 0), amount=.9)
    c.cone(J['hand'] + (0, -.5, 0), J['fingers'] + (0, 0, 1), 4.9, 4.4, k=4, bone=B['handL'], flat=(0, 1, .35), amount=.72)
    c.ell(J['fingers'] + (0, 0, 1), (7.2, 3.6, 5), k=3, bone=B['fingersL'])
    # hind limb
    c.ell((22.5, 69, -52), (17.5, 30, 35), x=(1, .12, 0), z=(.2, -.52, .83), k=11, bone=B['thighL'])   # haunch
    c.cone(J['thigh'] + (5, -6, 6), J['shin'] + (-1.5, 1, -5), 22, 15.5, k=9, bone=B['thighL'], flat=(1, 0, 0), amount=.72)
    c.cone(J['shin'] + (-.5, 0, -2), J['foot'] + (0, 1, 0), 14.2, 7.0, k=8, bone=B['shinL'], flat=(1, 0, 0), amount=.82)
    c.cone(J['foot'] + (0, -5.5, -1), J['foot'] + (1.2, -8, 34), 5.9, 5.2, k=4, bone=B['footL'], flat=(0, 1, 0), amount=.86)
    c.ell(J['foot'] + (1.4, -8.2, 36), (7.4, 4.2, 7), k=3, bone=B['footL'])
    # tail root
    c.cone((0, 87, -84), (0, 91, -112), 13, 7.5, k=12, bone=B['tail1'])
    return c

if __name__ == '__main__':
    import sys, os, time
    sys.path.insert(0, os.path.join(os.path.dirname(__file__), '../../.cache/life/py')); import glb
    from clay import mesh, grad
    t = time.time(); c = body(); h = float(sys.argv[2]) if len(sys.argv) > 2 else .8; v, f = mesh(c, (0, -4, -122), (52, 142, 152), h); print('mesh', v.shape, f.shape, round(time.time() - t, 1), 's')
    def both(v, f): return np.vstack([v, v * (-1, 1, 1)]), np.vstack([f, f[:, ::-1] + len(v)])
    n = grad(*c.pack(), v); v2, f2 = both(v, f); out = [dict(v=v2 * .001, f=f2, n=np.vstack([n, n * (-1, 1, 1)]))]
    for q in (ear(), ear(back=True), eye(24, 12)): a, b = both(q[0], q[1]); out.append(dict(v=a * .001, f=b))
    glb.save(sys.argv[1], out)
