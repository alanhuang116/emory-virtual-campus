"""Skyway over Lowergate Drive (OSM ways 40543944 and 293658371): the glass walk from the hospital tower to Clinic A, on along the clinic's lobby to the Lowergate East parking deck and to Winship.

Four parts, one storey, one roof: the curved corridor at the tower ("ring"), the bridge over Lowergate Drive with its ramp, the corner block at Clinic A, and the long slanting bridge that ends at the
stair tower of the deck and sends an arm north to Winship.

MEASURED. Plan: lidar of 2023, the edge lies where the strength of the returns falls to one half (within 5 cm on the skyway over Clifton Road). Heights of the roof, of the ledge below the glass, tops of
the signs: lidar. Ring and bridge (posts, transoms, floor, foot, tubes, columns): the dusk photograph of the opening, camera fitted to 1 px; lidar and photograph agree within 10 cm. North side of the slanting
bridge, its column, the lift box: three aerial photographs of 2024. The roofs carry nothing but that box; puddle marks and drains stand in tools/buildings/roofs/clinic-skyway.json. SEEN: colours,
tubes, form of the edges, the western sign. GUESSED: rhythm of the posts east of the bridge, cladding of the lift shaft, that the arm stands free, the partner of the column, handrails; the two eastern
signs are blank because no picture shows their text.

Frame: metres east and north of the campus point (370, 120), heights above 280 m as everywhere. See _skyways.py for the glass."""
import glob, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _skyways import *

O = np.array([370.0, 120.0]); CEIL, CLAD = "plaster_ceiling", "metal_panel_light"
CLINIC = any(not os.path.basename(f).startswith("_") for f in glob.glob(os.path.join(ROOT, ".cache", "buildings", "*clinic-a*.npz")))   # until Clinic A has a model its plain stand-in reaches to the glass of the corner block: the glass then stands in front of it
line = lambda *v: (lambda x: np.interp(x, v[0::2], v[1::2])); loc = lambda *p: np.array(p, float) - O
b = Building("clinic-skyway", "Skyway over Lowergate Drive", osm=("way/40543944", "way/293658371", "lidar/5582"), origin=O, angle=0.0); b.services = None; stand(b)
b.foot_ok(7, "a bridge: its floors hang over the road"); b.foot_ok(12, "a bridge: its walls end over the road")

# ---------------------------------------------------------------------------------------------- plan (campus metres)
C, R = np.array([356.934, 123.827]), 13.125                                                                                                          # the ring: circle of the glass, street side inside
RING = [-25.8, -28.4, -33.1, -36.6, -40.2, -43.6, -47.1, -50.7, -55.3, -59.8, -64.5, -69.2, -73.9, -78.7, -83.3, -89.6, -95.9, -102.3]              # its posts, degrees; the first one is the joint with the bridge
on = lambda a: np.c_[C[0] + R * np.cos(np.radians(a)), C[1] + R * np.sin(np.radians(a))]
A = np.array([385.0, 132.5]); d = unit(np.array([52.0, 17.5])); n = np.array([-d[1], d[0]]); at = lambda u, v: A + np.multiply.outer(np.asarray(u, float), d) + np.multiply.outer(np.asarray(v, float), n)   # the slanting bridge: u along, v across
S0, S1 = lambda u: at(u, 0) + np.multiply.outer(.60 + .003 * np.asarray(u, float), n), 4.48                                                          # south glass, north glass
aw = line(159.6, 432.88, 162, 432.82, 168, 432.70, 174, 432.50, 180, 432.42, 186, 432.36, 192, 432.0); ae = line(159.04, 436.77, 162, 436.80, 168, 436.64, 174, 436.54, 180, 436.28, 192, 436.02)          # glass of the arm over y
END, TOWER, LOBBY = 188.3, 441.25, 21.03                                                                                                             # joint with the arm in the model of Winship (_winship_parts.skyway: same glass, open end to open end), stair tower of the deck, u of the lobby's corner
# north and west side in one line, the outside on the right: down the arm, along the slanting bridge, over the lobby's roof round the corner block, across the road, round the ring
y = np.linspace(END, 159.6, 25); P1 = np.c_[aw(y), y]; P2 = fillet(P1[-1], at(52.07, S1), at(LOBBY, S1), 8.63, 9)
P3 = space([P2[-1], at(LOBBY, S1)], 20)[1:]; STRIP = np.array([(385.6, 137.45), (380.2, 137.9), (378.75, 139.4), (378.75, 150.35)]); P4 = np.c_[np.linspace(376.8, 370.06, 7), np.full(7, 150.35)]
yw = np.r_[np.linspace(150.35, 140.5, 9)[1:], 134.5, 133.39, 132.28, 131.17, 130.06, 128.95, 127.76, 126.54, 125.13, 123.98, 122.82, 121.70, 120.58, 119.29]; P5 = np.c_[np.where(yw > C[1], C[0] + R, C[0] + np.sqrt(np.maximum(R * R - (yw - C[1]) ** 2, 0))), yw]
parts = [P1, P2[1:], P3, STRIP, P4, P5, on(np.array(RING))]; k = np.cumsum([0] + [len(p) for p in parts]); iArc, iSl, iLob, iBl, iCor, iJ = k[1] - 1, k[2] - 1, k[3] - 1, k[4], k[5] - 1, k[6]    # last points of the arm, the arc and the slanting bridge, first point of the block's north glass, its corner, the joint
PN = np.vstack(parts); iS0, iS1 = iCor + 8, iCor + 9; iE = len(PN) - 1                                                                              # the clad lift shaft lies between iS0 and iS1
if not CLINIC: f = np.clip((PN[:, 1] - 129) / 4.5, 0, 1) * (np.arange(len(PN)) >= iBl); PN[:, 0] -= .5 * f * (np.arange(len(PN)) >= iCor); PN[:, 1] += .4 * f * ((np.arange(len(PN)) <= iCor) & (PN[:, 0] < 377))
N = Front(b, PN - O)
# south and east side: from the tower's glass link up to the bridge, round the inner corner, along the slanting bridge
from scipy.interpolate import PchipInterpolator
t = np.array([109.5, 111, 112.5, 114, 115.5, 117, 118.5]); E0 = space(np.c_[PchipInterpolator(t, [377.0, 376.05, 375.47, 375.22, 375.22, 375.36, 375.6])(np.linspace(109.5, 118.5, 60)), np.linspace(109.5, 118.5, 60)], 8)
E1 = space([(375.6, 118.5), (375.82, 120.8), (375.9, 123.05)], 4)[1:]; E2 = arc((385.666, 123.046), 9.766, 180, 108.8, 10)[1:]; u1 = (TOWER - A[0] + n[0] * -.78) / d[0]; E3 = S0(np.linspace((E2[-1] - A) @ d, u1, 52)[1:])
S = Front(b, np.vstack([E0, E1, E2, E3]) - O); jJ, jB, jS = 8, 12, 22                                                                                 # joint with the tower, end of the bridge, start of the slanting part
y = np.linspace(159.04, END, 25); W = Front(b, np.vstack([[(TOWER, 155.61)], fillet((441.0, 155.61), (436.765, 155.61), (436.765, 175), 3.43, 5), np.c_[ae(y), y][1:]]) - O)                                  # the arm's east side
G = lambda F: F.P + O; uN, uS = ((G(F) - A) @ d for F in (N, S)); xN, yN = G(N).T; xS, yS = G(S).T; yW = G(W)[:, 1]; i = np.arange

# ---------------------------------------------------------------------------------------------- heights, one per point
RIDGE = line(108.5, 20.62, 110, 20.52, 113, 20.38, 116, 20.22, 119, 19.98, 122, 19.76, 125, 19.57, 128, 19.40, 131, 19.25, 134, 19.21); far = line(150, 18.98, 159, 18.91, 186, 18.80)                      # lidar roof over y: ring, bridge, block; arm
along = lambda F, I, z0, z1: np.interp(F.s, F.s[[I[0], I[1]]], [z0, z1])
roofN = np.where(i(N.N) <= iArc, far(yN), np.where(i(N.N) < iSl, along(N, (iArc, iSl), far(159.6), 19.23 - .0047 * 45.8), np.where(i(N.N) <= iLob, 19.23 - .0047 * uN, RIDGE(yN))))
roofS = np.where(i(S.N) <= jS, RIDGE(yS), 19.21 - .0047 * uS); roofW = np.minimum(far(yW), 18.95)
RAMP = line(109.5, 12.70, 118.12, 13.08, 131.3, 13.95); SLOPE = lambda u: 13.95 + .0175 * np.maximum(u - 20, 0); arm = line(159.6, 14.57, 192, 14.47); ang = np.degrees(np.arctan2(yN - C[1], xN - C[0]))
RFOOT = line(-102.3, 11.96, -85.6, 12.17, -68.8, 12.41, -54.2, 12.66, -41, 12.87, -25.8, 13.08)                                                      # foot of the glass on the ring
footN = np.where(i(N.N) <= iArc, arm(yN), np.where(i(N.N) < iSl, along(N, (iArc, iSl), 14.57, SLOPE(45.8)), np.where(i(N.N) <= iLob, SLOPE(uN), np.where(i(N.N) < iJ, RAMP(yN), RFOOT(ang)))))
footS = np.where(i(S.N) <= jS, RAMP(yS), SLOPE(uS)); footW = np.where(yW < 159, 14.59, arm(yW))
RIM, MIDDLE, CEILING = .30, 16.58, 17.85                                                                                                             # top of the white edge above the roof, level transom, ceiling (a dark space above it reflects the sky)

# ---------------------------------------------------------------------------------------------- glass
FIELD = 4.1                                                                                                                                          # one field of the truss: two tubes that lean together, their feet FIELD metres apart
def nodes(a, c, first="lo"): k = max(2, 2 * int(round((c - a) / FIELD))); return np.linspace(a, c, k + 1)
sN = lambda v: float(np.interp(-v, -yN[iCor:iJ + 1], N.s[iCor:iJ + 1])); sR = lambda a: N.s[iJ] + np.radians(RING[0] - a) * R
nRing = np.array([sR(a) for a in (-25.8, -36, -44, -52, -60.5, -69, -77, -85.6, -95, -102.3)]); nBridge = np.array([sN(v) for v in (134.5, 132.4, 130.4, 128.4, 126.35, 124.3, 122.3, 120.35, 118.12)]); nBlock = np.array([sN(v) for v in (150.35, 148.6, 146.2, 143.6, 141.2)])
nArm, nSouth, nEast, nNorth, nTower = nodes(N.s[0], N.s[iLob]), nodes(S.s[jJ], S.s[-1]), nodes(W.s[1], W.s[-1]), nodes(N.s[iBl], N.s[iCor]), nodes(S.s[0], S.s[jJ])
def front(F, roof, foot, i0, i1, use, nd, room=128):
    """Glass, transoms and what one sees behind them between two points. nd: nodes of the truss along the front, below and above in turn."""
    f = foot + .80; e = roof + RIM; F.glaze([foot, f, np.full(F.N, MIDDLE), np.full(F.N, CEILING), e - .92, e - .27], "bvubb", [f - 1.8, f, f, f, f], room, i0, i1, use=use, bays=nd[0::2], plain=(3,))
    F.zigzag(nd, f - .02, e - .60, w=.27, top=CEILING); a, c = F.s[i0], F.s[i1]; F.bands([(a, c)], f + .86, .035, "aluminium"); F.bands([(s, s + .03) for s in np.arange(a + 1.1, c - .2, 2.35)], f + .1, .76, "aluminium")
front(N, roofN, footN, 0, iLob, SKY, nArm); front(N, roofN, footN, iBl, iCor, HOUSE, nNorth); front(N, roofN, footN, iCor, iS0, HOUSE, nBlock); front(N, roofN, footN, iS1, iCor + 12, HOUSE, nBridge[:3]); front(N, roofN, footN, iCor + 12, iJ, SKY, nBridge[2:]); front(N, roofN, footN, iJ, iE, HOUSE, nRing)
jL = int(np.argmin(np.abs(uS - LOBBY))); front(S, roofS, footS, 0, jJ, HOUSE, nTower); q = int(np.argmax(yS > 131)); cutS = lambda j: nSouth[np.argmin(np.abs(nSouth[0::2] - S.s[j])) * 2]
j1, j2 = (int(np.argmin(np.abs(S.s - cutS(j)))) for j in (q, jL)); front(S, roofS, footS, jJ, j1, SKY, nSouth[nSouth <= cutS(q) + .01]); front(S, roofS, footS, j1, j2, HOUSE, nSouth[(nSouth >= cutS(q) - .01) & (nSouth <= cutS(jL) + .01)]); front(S, roofS, footS, j2, S.N - 1, SKY, nSouth[nSouth >= cutS(jL) - .01])
front(W, roofW, footW, 0, W.N - 1, SKY, nEast)

# ---------------------------------------------------------------------------------------------- white metal
top = lambda r: r + RIM; EDGE = {0: ROOF_EDGE[0] + [(-.25, -.36)], 1: [(-.02, -.27), (.27, -.18), (.27, 0), (-.25, 0), (-.25, -.36)], 2: ROOF_EDGE[2]}; far1 = {1: 16.0}      # the edge stands 30 cm above the roof, so it has an inner face as well
for F, roof in ((N, roofN), (S, roofS), (W, roofW)): F.edge(EDGE, top(roof), every=far1)
N.edge(FOOT, footN, i0=0, i1=iLob, every=far1); N.edge(FOOT, footN, i0=iBl, i1=iE, every=far1); S.edge(FOOT, footS, every=far1); W.edge(FOOT, footW, every=far1)
for F, roof, foot, J in ((N, roofN, footN, [iLob, iBl, iCor, iJ, iE]), (S, roofS, footS, [0, jJ, S.N - 1]), (W, roofW, footW, [0])):       # white blades at the posts, broad posts at the joints and corners; the arm runs on into the model of the Winship Institute
    F.fins(foot, top(roof) - .27, np.setdiff1d(np.r_[0:iLob, iBl:iE] if F is N else i(F.N), J), far=3); F.fins(foot, top(roof) - .27, J, w=.22, a0=-.05, a1=.18, flange=0, lod=MID)
a, c = N.P[iS0], N.P[iS1]; z = lambda i, v: [*N.P[i], v]; lo, hi = footN[iS0], top(roofN)[iS0] - .27                                                     # the lift shaft: metal panels in the plane of the glass
b.quad(z(iS0, lo), z(iS1, lo), z(iS1, hi), z(iS0, hi), CLAD, lod=ALL)
with b.at(*a, 0, rot=np.degrees(np.arctan2(*(c - a)[::-1]))) as p:
    L = float(np.hypot(*(c - a)))
    for v in np.linspace(lo, hi, 5)[1:-1]: p.quad((0, -.012, v - .01), (L, -.012, v - .01), (L, -.012, v + .01), (0, -.012, v + .01), LINE, lod=FINE)
    for u in np.linspace(0, L, 4)[1:-1]: p.quad((u - .01, -.012, lo), (u + .01, -.012, lo), (u + .01, -.012, hi), (u - .01, -.012, hi), LINE, lod=FINE)
I = np.r_[iLob:iBl + 1]                                                                                                                                # above the lobby's roof: a plain white strip
for i0, i1 in zip(I[:-1], I[1:]): b.quad(z(i0, 17.15), z(i1, 17.15), z(i1, top(roofN)[i1] - .27), z(i0, top(roofN)[i0] - .27), WHITE, lod=ALL)

# ---------------------------------------------------------------------------------------------- roofs and ceilings
def inner(F, J, d): return F.P[J] - F.m[J] * d
def cover(pieces, roof, tint=165):
    """Roof (or ceiling) over the area inside the given pieces of the fronts: (front, points, heights) or (None, places, heights)."""
    q, z = zip(*[(P if F is None else inner(F, P, .2 if roof else .36), h if F is None else h[P]) for F, P, h in pieces]); q, z = np.vstack(q), np.concatenate(z); return lid(b, q, z, "roof_tpo", tint=tint) if roof else soffit(b, q, z, CEIL)      # white membrane: 219 211 197 on the block, 232 221 207 on the bridge in the aerial of 2025
back = np.array([loc(354.2, 109.5), loc(377.0, 109.5)]); j3 = int(np.argmin(np.abs(yS - 131))); w3 = iCor + 12
for roof, hN, hS, hW, hb in ((True, roofN - .03, roofS - .03, roofW - .03, RIDGE(np.array([109.5, 109.5])) - .03), (False, footN - .24, footS - .24, footW - .24, np.array([11.72, 12.46]))):
    cover([(N, i(w3, N.N), hN), (None, back, hb), (S, i(1, j3 + 1), hS)], roof)                                                                         # ring and bridge
    cover([(N, i(iLob, w3 + 1), hN), (S, i(j3, jL + 1), hS)], roof, 120)                                                                                  # corner block and the bridge beside the lobby
    cover([(N, i(0, iLob + 1), hN), (S, i(jL, S.N), hS), (W, i(0, W.N), hW)], roof)                                                                  # slanting bridge and arm
x0, x1, y0, y1 = 1.05, 4.15, 14.35, 20.55; b.box(x0, x1, y0, y1, 19.1, 19.92, CLAD, skip="BT", bevel=0, lod=ALL); b.poly([(x0, y0, 19.92), (x1, y0, 19.92), (x1, y1, 19.92), (x0, y1, 19.92)], "roof_tpo", tint=190, lod=ALL)   # head of the lift shaft on the roof

def seam(p, q, zp, zq, w=.022):
    """Open joint of the ceiling: a dark line a little below it."""
    p, q = np.asarray(p, float), np.asarray(q, float); t = unit(q - p); m = np.array([-t[1], t[0]]) * w / 2; b.grid(np.array([[[*(p + m), zp - .012], [*(p - m), zp - .012]], [[*(q + m), zq - .012], [*(q - m), zq - .012]]]), LINE, lod=FINE)
for m in range(w3 + 2, iJ + 1, 2): q = inner(S, i(j3 + 1), .36); q = (np.interp(yN[m] - O[1], q[:, 1], q[:, 0]), yN[m] - O[1]); seam(inner(N, m, .36), q, footN[m] - .24, RAMP(yN[m]) - .24)       # across the bridge at every second post
for o in range(jL + 1, S.N - 12, 2):
    p = inner(S, o, .36); h = inner(N, int(np.argmin(np.abs(uN[iSl:iLob + 1] - uS[o]))) + iSl, .36) if uS[o] < 45 else None
    if h is not None: seam(at(uS[o], .96) - O, at(uS[o], 4.12) - O, footS[o] - .24, SLOPE(uS[o]) - .24)

# ---------------------------------------------------------------------------------------------- columns
column(b, loc(372.40, 118.50), [*loc(374.35, 118.42), 12.86], low=7.87, sink=.25); column(b, loc(370.95, 118.50), [*loc(368.62, 118.62), 12.86], low=7.87, sink=.25)                                                    # the pair at the joint with the tower: photograph
for v in (4.0, 1.12): p = at(32.3, v) - O; column(b, p, [*p, SLOPE(32.3) - .24])                                                                      # slanting bridge: the northern one seen from the air, its partner guessed
# The arm has no columns here: the aerial picture shows none on its west side, and the drive to Winship runs beneath it. Its tubes, one storey deep, span the 29 m to Winship.

# ---------------------------------------------------------------------------------------------- signs
def disc(p, x, z, r, mat, y, n=28, lod=FINE):
    t = np.radians(np.arange(n) * 360 / n); p.poly(np.c_[x + r * np.cos(t), np.full(n, y), z + r * np.sin(t)], mat, lod=lod)
def arrow(p, x, z, r, turn, mat, y, w=.075):
    """Arrow in a disc: shaft and two barbs; turn: 0 points to the right, 90 upwards."""
    c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
    for q in ([(-.62, -.5 * w / r), (.58, -.5 * w / r), (.58, .5 * w / r), (-.62, .5 * w / r)], [(.70, 0), (.12, .58), (.12 - w / r, .58 - .35 * w / r), (.70 - 1.45 * w / r, 0)], [(.70, 0), (.70 - 1.45 * w / r, 0), (.12 - w / r, -.58 + .35 * w / r), (.12, -.58)]):
        q = np.array(q) @ np.array([[c, s], [-s, c]]) * r; p.poly(np.c_[x + q[:, 0], np.full(4, y), z + q[:, 1]], mat, lod=FINE)
def sign(p, L, H=1.24):
    """Dark blue box in front of the glass, its face in the plane y = 0, 34 cm deep."""
    p.box(0, L, 0, .34, 0, H, "paint_hospital", bevel=0, lod=MID); p.quad((0, 0, 0), (L, 0, 0), (L, 0, H), (0, 0, H), "paint_hospital", lod=FAR); p.box(-.02, L + .02, -.03, .36, H, H + .03, "paint_cream", bevel=0, lod=FINE)
x = 370.06 - .42
with b.at(*loc(x - (0 if CLINIC else .08), 130.5), 13.93, rot=-90) as p:                                                                              # west side, seen on the photograph; its text stands where the photograph shows it
    sign(p, 7.8); u = lambda v: 130.5 - v
    for text, h, z, w in (("Lowergate East Parking", .215, .79, 2.42), ("Patients & Visitors", .19, .49, 1.72)): p.letters(text, h, WHITE, x=u(125.60) - w / 2, z=z, y=-.012, font="DejaVu Sans", weight="bold", width=w)
    disc(p, u(128.33), .87, .17, "spandrel_teal", -.010); p.letters("P", .19, WHITE, x=u(128.33) + .005, z=.775, y=-.022, font="DejaVu Sans", weight="bold"); disc(p, u(125.12), .74, .30, WHITE, -.010); arrow(p, u(125.12), .74, .30, 90, "paint_hospital", -.022)
q = S.P[jJ] + O; h = unit(np.array([.30, 4.55]))
with b.at(*loc(q[0] + .42, 118.6), 13.52, rot=np.degrees(np.arctan2(h[1], h[0]))) as p: sign(p, 6.3)
with b.at(*(S0(39.0) - n * .42 - O), 14.26, rot=np.degrees(np.arctan2(d[1], d[0]))) as p: sign(p, 12.0)

# ---------------------------------------------------------------------------------------------- light from the ceiling at the tower, shadow
for a in (-52, -68, -84): p = C + (R + 1.3) * np.array([np.cos(np.radians(a)), np.sin(np.radians(a))]) - O; h = float(RFOOT(a)) - .24; t = np.radians(np.arange(12) * -30); b.poly(np.c_[p[0] + .10 * np.cos(t), p[1] + .10 * np.sin(t), np.full(12, h - .01)], LIGHT, lod=FINE); b.mark("light", p[0], p[1], h - .05, light="spot")
mass(b, np.vstack([N.P[w3:], back, S.P[1:j3 + 1]]), np.r_[footN[w3:], 11.96, 12.70, footS[1:j3 + 1]] - .24, np.r_[roofN[w3:], 20.5, 20.5, roofS[1:j3 + 1]] + .2)
mass(b, np.vstack([N.P[iLob:w3 + 1], S.P[j3:jL + 1]]), 13.71, 19.45); mass(b, np.vstack([N.P[:iLob + 1], S.P[jL:], W.P]), np.r_[footN[:iLob + 1], footS[jL:], footW] - .24, np.r_[roofN[:iLob + 1], roofS[jL:], roofW] + .25)

b.note("Skyway over Lowergate Drive: guessed are the rhythm of the posts east of the bridge, the cladding of the lift shaft at Clinic A, that the arm has no columns, one column of the slanting bridge and the handrails; two signs are blank because their text is unknown")
if "--hold" in sys.argv: b.slug = "_" + b.slug
b.save(budget=(15000, 3400, 700), check="--check" in sys.argv)
