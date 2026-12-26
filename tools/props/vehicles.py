"""Present-day American traffic without brand marks: bodies as implicit surfaces from side, plan and section curves (see SPEC), cut into paint, glass,
lamps and trim, then reduced. s = metres from the front bumper, y = height, x = half width. Local -Z is forward, origin = middle of the car on the ground."""
import hashlib, inspect, json, os, pickle, sys
import numpy as np
from scipy import ndimage as nd
import solid as S
from solid import smax, smin, step, bump, curve, poly_sd, Outline
from kit import *
from materials import ID as I
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); CACHE = os.path.join(ROOT, ".cache", "props", "veh"); REG = {}; PX = 100   # line atlas: pixels per metre

def rounded(pts, keep=66., n=5):
    """A closed outline drawn as flowing curves between its real corners (turns of more than `keep` degrees)."""
    p = np.asarray(pts, float); k = len(p); d = np.diff(np.r_[p, p[:1]], axis=0); a = np.degrees(np.arctan2(d[:, 1], d[:, 0])); turn = np.abs((a - np.roll(a, 1) + 180) % 360 - 180); hard = turn > keep; o = []
    for i in range(k):
        b, c = p[i], p[(i + 1) % k]; u = p[i - 1] if not hard[i] else 2 * b - c; v = p[(i + 2) % k] if not hard[(i + 1) % k] else 2 * c - b; m = np.hypot(*(c - b)); t0 = (c - u) / max(np.hypot(*(c - u)), 1e-9) * m; t1 = (v - b) / max(np.hypot(*(v - b)), 1e-9) * m
        for t in np.arange(n) / n: o.append(tuple((2 * t ** 3 - 3 * t * t + 1) * b + (t ** 3 - 2 * t * t + t) * t0 + (3 * t * t - 2 * t ** 3) * c + (t ** 3 - t * t) * t1))
    return o


SPEC = {}
SPEC["sedan"] = dict(L=4.88, W=1.84, H=1.45, ax=(.955, 3.775), R=.335, tw=.215, arch=.038,
    body=[(.10, .215), (.035, .27), (.006, .38), (0, .50), (.012, .62), (.045, .70), (.115, .765), (.30, .825), (.70, .895), (1.10, .945), (1.45, .985), (2.4, 1.0), (3.4, 1.03), (4.05, 1.075), (4.45, 1.095), (4.70, 1.10), (4.79, 1.085), (4.80, 1.03), (4.79, .92), (4.80, .80), (4.845, .70), (4.875, .60), (4.88, .46), (4.865, .34), (4.81, .25), (4.55, .215), (3.6, .20), (1.2, .19), (.4, .195)],
    gh=[(1.16, .88), (1.36, .985), (1.75, 1.195), (2.10, 1.355), (2.35, 1.425), (2.70, 1.45), (3.10, 1.437), (3.45, 1.392), (3.80, 1.300), (4.20, 1.155), (4.48, 1.06), (4.4, .85), (1.3, .80)],
    plan=[(0, .56), (.04, .68), (.12, .77), (.28, .845), (.55, .893), (.95, .915), (1.5, .92), (3.4, .92), (3.9, .915), (4.3, .885), (4.62, .83), (4.80, .745), (4.88, .62)],
    inset=[(.18, .075), (.24, .045), (.32, .028), (.45, .012), (.60, 0), (.70, .002), (.80, .012), (.88, .030), (.95, .062), (1.02, .115), (1.12, .20)],
    ghw=[(.80, .86), (1.0, .795), (1.10, .757), (1.20, .713), (1.30, .662), (1.38, .613), (1.46, .55)], ghn=[(1.2, .06), (1.7, .015), (2.2, 0), (3.2, 0), (3.8, .03), (4.5, .13)], fz=.15, rz=.10, gz=(.13, .12), crown=.045, rcrown=.03, belt=(1.0, 1.045),
    dlo=[(1.60, 1.005), (1.78, 1.085), (2.08, 1.245), (2.32, 1.335), (2.60, 1.372), (3.05, 1.368), (3.35, 1.325), (3.66, 1.225), (3.98, 1.10), (3.93, 1.068), (3.3, 1.035), (2.4, 1.012)], pillars=[(2.60, 2.71, .02), (3.47, 3.53, -.02)],
    ws=(1.0, 1.372, .062), rw=(1.115, 1.372, .075), rwn=.15, rws=3.52, lamp=[(.44, .655), (.60, .69), (.80, .745), (.90, .765), (.91, .705), (.80, .640), (.62, .605), (.47, .600)], drl=[(.45, .628), (.62, .635), (.91, .722), (.91, .705), (.62, .616), (.46, .608)], lens=[(.59, .660, .024), (.70, .688, .024)], lampback=.62, amber=(.50, .62),
    grille=[(0, .575), (.42, .585), (.50, .625), (.44, .655), (0, .668)], bars=2, grilled=.022, intake=[(0, .265), (.58, .275), (.50, .455), (.30, .485), (0, .49)], vent=[(.66, .30), (.80, .36), (.79, .52), (.70, .47)],
    tail=[(.38, .985), (.60, 1.0), (.90, 1.02), (.92, .90), (.72, .865), (.52, .905), (.38, .93)], tailfront=4.42, tailbar=[(.40, .965), (.62, .975), (.90, .99), (.90, .965), (.62, .95), (.40, .945)], plate=(4.80, .86), diff=[(0, .18), (.70, .18), (.60, .40), (0, .42)], reflect=(.71, .47), fuel=(4.12, .895),
    door=(1.52, 2.655, 3.50), hood=(.78, .18), doorlow=.315, seats=(2.25, 3.12), rails=0, clad=0)
SPEC["csuv"] = dict(L=4.60, W=1.86, H=1.69, ax=(.93, 3.62), R=.36, tw=.225, arch=.045,
    body=[(.12, .28), (.045, .34), (.010, .46), (0, .60), (.010, .74), (.035, .85), (.09, .925), (.22, .975), (.55, 1.03), (.95, 1.075), (1.30, 1.10), (2.3, 1.115), (3.3, 1.14), (4.0, 1.165), (4.35, 1.175), (4.47, 1.16), (4.505, 1.08), (4.515, .95), (4.53, .82), (4.575, .73), (4.60, .62), (4.60, .48), (4.57, .36), (4.47, .29), (4.2, .26), (3.3, .24), (1.3, .235), (.5, .25)],
    gh=[(1.02, 1.0), (1.22, 1.10), (1.55, 1.285), (1.88, 1.465), (2.12, 1.575), (2.38, 1.64), (2.75, 1.675), (3.20, 1.685), (3.70, 1.67), (4.08, 1.635), (4.24, 1.585), (4.33, 1.44), (4.42, 1.24), (4.47, 1.10), (4.3, .9), (1.2, .9)],
    plan=[(0, .60), (.03, .72), (.10, .80), (.25, .865), (.55, .905), (.95, .925), (1.5, .93), (3.3, .93), (3.9, .922), (4.25, .895), (4.48, .85), (4.60, .72)],
    inset=[(.20, .085), (.28, .05), (.38, .028), (.50, .012), (.65, 0), (.80, 0), (.92, .012), (1.0, .032), (1.08, .07), (1.16, .13), (1.25, .22)],
    ghw=[(.9, .87), (1.08, .825), (1.2, .795), (1.32, .765), (1.42, .738), (1.52, .708), (1.60, .67), (1.68, .60)], ghn=[(1.2, .06), (1.7, .015), (2.2, 0), (3.5, 0), (4.0, .022), (4.4, .065)], fz=.13, rz=.07, gz=(.12, .08), crown=.04, rcrown=.025, belt=(1.10, 1.15), sculpty=.60, crease=.94, sill=.36, lip=.30,
    dlo=[(1.50, 1.115), (1.68, 1.20), (1.98, 1.375), (2.18, 1.475), (2.42, 1.535), (2.8, 1.565), (3.3, 1.565), (3.72, 1.545), (3.97, 1.51), (4.09, 1.475), (4.0, 1.34), (3.89, 1.225), (3.78, 1.19), (3.3, 1.165), (2.4, 1.135)], pillars=[(2.52, 2.63, .015), (3.42, 3.52, -.01)],
    ws=(1.11, 1.585, .060), rw=(1.17, 1.54, .085), rwn=.45, rws=4.1, lamp=[(.43, .835), (.60, .865), (.80, .905), (.91, .925), (.93, .865), (.80, .80), (.62, .775), (.46, .785)], drl=[(.45, .80), (.62, .79), (.92, .88), (.92, .865), (.62, .775), (.46, .785)], lens=[(.57, .825, .025), (.69, .848, .025)], lampback=.60, amber=(.49, .60),
    grille=[(0, .60), (.36, .60), (.43, .73), (.38, .855), (0, .87)], bars=0, mesh=1, grilled=.028, intake=[(0, .36), (.56, .37), (.50, .50), (0, .51)], vent=[(.66, .43), (.82, .48), (.82, .60), (.67, .56)],
    tail=[(.50, 1.035), (.66, 1.05), (.93, 1.09), (.93, .93), (.72, .90), (.56, .945)], tailfront=4.24, tailbar=[(.53, 1.015), (.66, 1.028), (.93, 1.06), (.93, 1.035), (.66, 1.005), (.545, .995)], plate=(4.52, .82), diff=[(0, .2), (.80, .2), (.74, .50), (0, .52)], reflect=(.76, .59), fuel=(3.96, 1.0), gate=(.72, .62, 1.62),
    door=(1.46, 2.575, 3.47), hood=(.80, .14), doorlow=.36, seats=(2.30, 3.18), privacy=1, floor=.56, seattop=1.52, rails=(1.692, .60, 2.35, 3.95), clad=(.36, .055), wheel=1, seamf=.80, seamr=.88)
def morph(base, s, y, x, **over):
    """A related body: lengths follow the (from, to) pairs in s, heights scale by y, widths by x."""
    b = dict(SPEC[base]); a0, a1 = np.array(s, float).T; S_ = lambda v: float(np.interp(v, a0, a1)); sy = lambda P: [(round(S_(u), 4), round(v * y, 4)) for u, v in P]; xy = lambda P: [(round(u * x, 4), round(v * y, 4)) for u, v in P]
    for k in ("body", "gh", "dlo"): b[k] = sy(b[k])
    for k in ("lamp", "drl", "grille", "intake", "vent", "tail", "tailbar", "diff"):
        if b.get(k): b[k] = xy(b[k])
    b["plan"] = [(S_(u), v * x) for u, v in b["plan"]]; b["ghw"] = [(u * y, v * x) for u, v in b["ghw"]]; b["ghn"] = [(S_(u), v) for u, v in b["ghn"]]; b["inset"] = [(u * y, v) for u, v in b["inset"]]; b["ax"] = tuple(S_(v) for v in b["ax"]); b["door"] = tuple(S_(v) if v else v for v in b["door"]); b["seats"] = tuple(S_(v) for v in b["seats"]); b["pillars"] = [(S_(u), S_(v), t) for u, v, t in b["pillars"]]
    for k in ("ws", "rw"): b[k] = (b[k][0] * y, b[k][1] * y, b[k][2])
    b["belt"] = tuple(v * y for v in b["belt"]); b["lens"] = [(u * x, v * y, r) for u, v, r in b.get("lens", [])]; b["plate"] = (S_(b["plate"][0]), b["plate"][1] * y); b["tailfront"] = S_(b["tailfront"]); b["rws"] = S_(b.get("rws", b["L"] / 2))
    if b.get("reflect"): b["reflect"] = (b["reflect"][0] * x, b["reflect"][1] * y)
    if b.get("fuel"): b["fuel"] = (S_(b["fuel"][0]), b["fuel"][1] * y)
    if b.get("gate"): b["gate"] = (b["gate"][0] * x, b["gate"][1] * y, b["gate"][2] * y)
    if b.get("rails"): r = b["rails"]; b["rails"] = (r[0] * y, r[1] * x, S_(r[2]), S_(r[3]))
    b["H"] *= y; b["W"] *= x; b["L"] = float(a1[-1]); b["floor"] = b.get("floor", .4) * y; b["seattop"] = b.get("seattop", 1.36) * y; b.update(over); return b
SPEC["lsuv"] = morph("csuv", [(0, 0), (.93, .98), (1.5, 1.60), (2.575, 2.72), (3.5, 3.72), (3.62, 3.99), (4.60, 5.03)], 1.056, 1.07, R=.385, tw=.25, wheel=0, clad=(.34, .0), mesh=0, bars=4, barglow=.55, grille=[(0, .66), (.44, .665), (.50, .76), (.48, .895), (0, .905)], intake=[(0, .36), (.70, .37), (.66, .50), (0, .51)], vent=0,
    lamp=[(.53, .80), (.54, .905), (.72, .93), (.97, .955), (.98, .87), (.80, .835)], drl=[(.53, .80), (.54, .905), (.56, .905), (.55, .815), (.80, .845), (.80, .833)], lens=[(.64, .872, .026), (.76, .885, .026)], tail=[(.74, 1.18), (.96, 1.20), (.98, .84), (.78, .80), (.72, .92)], tailbar=[(.79, 1.15), (.86, 1.155), (.87, .84), (.81, .83)], tailfront=4.70, reflect=(.80, .56), pillars=[(2.66, 2.78, .015), (3.58, 3.72, -.01)], winline=1)
SPEC["ev"] = dict(L=4.52, W=1.85, H=1.60, ax=(.88, 3.66), R=.345, tw=.235, arch=.036,
    body=[(.12, .215), (.05, .27), (.012, .38), (0, .50), (.012, .61), (.05, .71), (.13, .785), (.30, .85), (.65, .915), (1.0, .955), (1.35, .985), (2.3, 1.01), (3.2, 1.06), (3.9, 1.12), (4.20, 1.15), (4.36, 1.155), (4.42, 1.13), (4.425, 1.03), (4.42, .90), (4.44, .78), (4.50, .66), (4.52, .54), (4.51, .40), (4.46, .30), (4.2, .235), (3.3, .20), (1.2, .19), (.45, .195)],
    gh=[(.92, .88), (1.16, .985), (1.60, 1.225), (2.00, 1.415), (2.34, 1.53), (2.70, 1.59), (3.05, 1.60), (3.40, 1.572), (3.75, 1.50), (4.05, 1.405), (4.30, 1.285), (4.40, 1.17), (4.2, .9), (1.1, .8)],
    plan=[(0, .50), (.03, .64), (.10, .75), (.25, .835), (.52, .893), (.90, .918), (1.4, .925), (3.2, .925), (3.75, .918), (4.1, .885), (4.36, .82), (4.52, .62)],
    inset=[(.18, .075), (.25, .045), (.34, .026), (.47, .010), (.62, 0), (.74, .002), (.84, .014), (.92, .035), (.99, .068), (1.07, .115), (1.18, .20)],
    ghw=[(.82, .86), (1.0, .80), (1.12, .765), (1.24, .728), (1.35, .688), (1.45, .642), (1.53, .585), (1.60, .50)], ghn=[(1.1, .06), (1.6, .015), (2.1, 0), (3.2, 0), (3.8, .035), (4.35, .12)], fz=.17, rz=.12, gz=(.14, .12), crown=.05, rcrown=.03, belt=(1.01, 1.07),
    dlo=[(1.40, 1.01), (1.60, 1.10), (1.98, 1.305), (2.25, 1.42), (2.55, 1.485), (2.95, 1.505), (3.30, 1.475), (3.62, 1.395), (3.92, 1.275), (4.02, 1.19), (3.90, 1.14), (3.2, 1.075), (2.3, 1.03)], pillars=[(2.50, 2.60, .02), (3.42, 3.49, -.02)],
    ws=(1.0, 1.50, .062, 2.05), rw=(1.18, 1.52, .085, 3.5), rwn=.14, rws=3.62, roof="glass", lamp=[(.50, .655), (.66, .70), (.80, .745), (.89, .775), (.90, .735), (.80, .69), (.66, .645), (.52, .625)], drl=[(.52, .645), (.66, .675), (.89, .765), (.89, .752), (.66, .662), (.52, .632)], lens=[(.66, .675, .020), (.75, .702, .020)], lampback=.52, amber=(.42, .52),
    intake=[(0, .25), (.56, .26), (.50, .345), (0, .36)], tail=[(.52, 1.045), (.70, 1.06), (.90, 1.095), (.92, .99), (.74, .955), (.56, .985)], tailfront=4.08, tailbar=[(.54, 1.03), (.70, 1.04), (.90, 1.07), (.90, 1.05), (.70, 1.018), (.545, 1.01)], plate=(4.42, .88), diff=[(0, .18), (.70, .18), (.62, .38), (0, .40)], reflect=(.70, .45), gate=(.68, .66, 1.12),
    door=(1.36, 2.55, 3.42), hood=(.80, .22), doorlow=.32, seats=(2.18, 3.02), floor=.46, seattop=1.40, rails=0, clad=0, wheel=4, fin=0)
SPEC["hatch"] = morph("csuv", [(0, 0), (.93, .87), (1.5, 1.42), (2.575, 2.52), (3.5, 3.36), (3.62, 3.50), (4.60, 4.32)], .862, .966, R=.322, tw=.205, arch=.036, wheel=0, clad=0, rails=0, privacy=0, mesh=0, bars=2, barglow=.4, lip=.24, sill=.30, grille=[(0, .60), (.44, .605), (.44, .665), (0, .675)], intake=[(0, .27), (.62, .28), (.54, .46), (0, .47)], vent=0, grilled=.018, frame=.014,
    lamp=[(.45, .605), (.62, .60), (.80, .635), (.885, .665), (.885, .765), (.70, .735), (.46, .69)], drl=[(.47, .625), (.62, .62), (.80, .655), (.80, .642), (.62, .607), (.47, .612)], lens=[(.58, .665, .026), (.70, .685, .022)], tail=[(.60, .965), (.88, .985), (.89, .80), (.66, .77), (.58, .84)], tailbar=[(.63, .935), (.80, .945), (.80, .92), (.65, .91)], tailfront=4.05, reflect=(.70, .45), diff=[(0, .16), (.68, .16), (.60, .36), (0, .37)])
SPEC["minivan"] = dict(L=5.17, W=1.99, H=1.74, ax=(1.0, 4.06), R=.35, tw=.235, arch=.040,
    body=[(.12, .24), (.045, .30), (.008, .42), (0, .55), (.012, .68), (.045, .78), (.12, .85), (.30, .92), (.65, .985), (1.0, 1.03), (1.3, 1.06), (2.4, 1.075), (3.6, 1.10), (4.4, 1.125), (4.85, 1.135), (4.99, 1.12), (5.03, 1.04), (5.04, .90), (5.06, .78), (5.13, .68), (5.17, .56), (5.165, .42), (5.12, .31), (4.8, .25), (3.7, .23), (1.4, .225), (.5, .225)],
    gh=[(.86, .95), (1.06, 1.055), (1.45, 1.27), (1.82, 1.46), (2.12, 1.585), (2.45, 1.67), (2.9, 1.72), (3.5, 1.74), (4.15, 1.725), (4.62, 1.685), (4.80, 1.62), (4.89, 1.45), (4.97, 1.22), (5.01, 1.06), (4.7, .9), (1.1, .85)],
    plan=[(0, .58), (.03, .72), (.10, .82), (.25, .895), (.55, .95), (1.0, .985), (1.6, .995), (4.0, .995), (4.5, .985), (4.85, .95), (5.05, .88), (5.17, .72)],
    inset=[(.18, .085), (.26, .05), (.36, .028), (.50, .012), (.65, 0), (.80, .002), (.90, .012), (.98, .032), (1.05, .065), (1.13, .12), (1.22, .20)],
    ghw=[(.9, .925), (1.05, .885), (1.18, .855), (1.30, .825), (1.42, .795), (1.53, .762), (1.62, .72), (1.72, .64)], ghn=[(1.0, .06), (1.6, .015), (2.2, 0), (4.1, 0), (4.6, .025), (4.95, .07)], fz=.15, rz=.07, gz=(.15, .08), crown=.045, rcrown=.03, belt=(1.06, 1.11), sculpty=.56, crease=.91,
    dlo=[(1.36, 1.07), (1.58, 1.185), (1.94, 1.375), (2.18, 1.485), (2.45, 1.555), (2.9, 1.595), (3.5, 1.605), (4.2, 1.585), (4.55, 1.54), (4.66, 1.42), (4.64, 1.25), (4.5, 1.165), (3.6, 1.115), (2.4, 1.09)], pillars=[(1.80, 1.86, .02), (2.56, 2.66, .01), (3.62, 3.74, -.01)],
    ws=(1.07, 1.60, .062), rw=(1.16, 1.60, .085), rwn=.42, rws=4.6, lamp=[(.50, .70), (.66, .735), (.86, .80), (.97, .84), (.98, .775), (.84, .715), (.66, .665), (.53, .655)], drl=[(.52, .675), (.66, .68), (.96, .795), (.96, .78), (.66, .667), (.53, .658)], lens=[(.65, .702, .025), (.77, .738, .025)], lampback=.66, amber=(.54, .66),
    grille=[(0, .60), (.42, .61), (.48, .66), (.42, .72), (0, .735)], bars=2, grilled=.020, intake=[(0, .30), (.66, .31), (.58, .50), (0, .52)], vent=0,
    tail=[(.60, 1.09), (.76, 1.10), (.96, 1.13), (.98, .92), (.80, .885), (.64, .95)], tailfront=4.76, tailbar=[(.64, 1.06), (.78, 1.07), (.95, 1.095), (.95, 1.07), (.78, 1.045), (.65, 1.035)], plate=(5.03, .86), diff=[(0, .18), (.78, .18), (.70, .44), (0, .46)], reflect=(.80, .52), gate=(.80, .60, 1.66), fuel=(4.12, .985), privacy=1,
    door=(1.42, 2.61, 3.70), hood=(.84, .16), doorlow=.32, lean=.02, seats=(2.25, 3.20), floor=.50, seattop=1.46, rails=(1.742, .66, 2.5, 4.4), clad=0, wheel=0, fins=4.0)


def _bed(c, r, ax, y, s):
    """Pickup: hollow bed and the slot between cab and bed."""
    x1, y0, s0, s1 = c.p["bed"]; b = np.maximum(np.maximum(ax - x1, y0 - y), np.maximum(s0 - s, s - s1)); r = smax(r, -b, .03); gap = np.maximum(np.maximum(np.abs(s - c.p["slot"]) - .012, .62 - y), .80 - ax); return smax(r, -gap, .008)
SPEC["pickup"] = dict(L=5.90, W=2.03, H=1.95, ax=(.96, 4.64), R=.405, tw=.275, arch=.062, bed=(.79, .92, 3.90, 5.78), bedtop=1.37, slot=3.835, fx=_bed,
    body=[(.14, .43), (.05, .49), (.012, .62), (0, .80), (.004, 1.0), (.018, 1.12), (.06, 1.195), (.22, 1.24), (.9, 1.275), (1.5, 1.30), (2.2, 1.31), (3.65, 1.32), (3.86, 1.345), (3.95, 1.37), (5.0, 1.385), (5.7, 1.395), (5.83, 1.39), (5.865, 1.35), (5.87, 1.1), (5.865, .84), (5.885, .76), (5.90, .66), (5.89, .55), (5.80, .50), (5.4, .55), (4.9, .52), (3.6, .43), (1.4, .42), (.5, .44)],
    gh=[(1.40, 1.20), (1.58, 1.29), (1.95, 1.53), (2.25, 1.725), (2.42, 1.825), (2.65, 1.895), (3.0, 1.935), (3.4, 1.94), (3.62, 1.905), (3.70, 1.82), (3.745, 1.60), (3.80, 1.30), (3.7, 1.1), (1.5, 1.1)],
    plan=[(0, .80), (.03, .88), (.09, .93), (.20, .965), (.45, .995), (.96, 1.012), (1.6, 1.015), (4.6, 1.015), (5.3, 1.01), (5.7, .995), (5.86, .96), (5.90, .90)],
    inset=[(.35, .10), (.45, .06), (.55, .035), (.70, .012), (.85, 0), (1.05, 0), (1.15, .012), (1.23, .030), (1.30, .055), (1.38, .09), (1.46, .16)],
    ghw=[(1.1, .93), (1.28, .895), (1.42, .862), (1.55, .828), (1.67, .795), (1.77, .76), (1.86, .71), (1.94, .63)], ghn=[(1.5, .05), (2.0, .012), (2.4, 0), (3.6, 0), (3.8, .01)], fz=.09, rz=.025, gz=(.11, .05), crown=.03, rcrown=.028, belt=(1.30, 1.33), sculpty=.78, sculpt=.018, crease=1.16, sill=.55, lip=.50, kb=.06, flare=.022, archin=.60,
    dlo=[(1.86, 1.325), (2.04, 1.44), (2.30, 1.615), (2.48, 1.735), (2.68, 1.80), (3.0, 1.83), (3.38, 1.83), (3.55, 1.80), (3.60, 1.70), (3.63, 1.40), (3.60, 1.345), (2.7, 1.335)], pillars=[(2.72, 2.83, .008)],
    ws=(1.30, 1.835, .070), rw=(1.42, 1.80, .13), rwn=.5, rws=3.6, lamp=[(.70, .86), (.70, 1.06), (.98, 1.08), (1.0, .88)], drl=[(.70, .86), (.70, 1.06), (.725, 1.06), (.725, .885), (.99, .905), (.99, .883)], lens=[(.80, 1.0, .036), (.80, .925, .030)], lampback=.32, amber=(.24, .32),
    grille=[(0, .80), (.64, .80), (.67, .90), (.66, 1.09), (0, 1.11)], bars=3, barglow=.62, barmat="chrome", surround=.012, intake=[(0, .52), (.60, .53), (.56, .64), (0, .65)], fog=[(.78, .60, .045)],
    tail=[(.84, 1.31), (1.02, 1.31), (1.02, .94), (.84, .94)], tailfront=5.70, tailbar=[(.90, 1.27), (.97, 1.27), (.97, 1.12), (.90, 1.12)], reverse=[(.88, 1.04), (1.0, 1.04), (1.0, .98), (.88, .98)], plate=(5.87, .68), diff=[(0, .48), (1.0, .48), (1.0, .79), (0, .79)], gate=(.80, .84, 1.355), fuel=(4.12, 1.08),
    door=(1.78, 2.775, 3.72), lean=.0, hood=(.88, .10), doorlow=.52, seamf=.70, seats=(2.50, 3.22), floor=.78, seattop=1.70, dash=.0, rails=0, clad=0, wheel=2, privacy=1, tris=(1100, 340, 120, 40), mirs=1.25, cabend=3.78, lift=.3, fins=3.2)
SPEC["van"] = dict(L=5.98, W=2.06, H=2.55, ax=(1.02, 4.77), R=.345, tw=.235, arch=.040,
    body=[(.12, .28), (.04, .36), (.006, .50), (0, .66), (.010, .82), (.04, .97), (.12, 1.07), (.35, 1.155), (.70, 1.225), (1.0, 1.27), (2.4, 1.30), (4.0, 1.32), (5.4, 1.32), (5.85, 1.31), (5.92, 1.25), (5.925, 1.0), (5.925, .74), (5.955, .66), (5.98, .58), (5.97, .46), (5.92, .38), (5.6, .36), (4.0, .34), (1.5, .30), (.5, .27)],
    gh=[(.62, 1.10), (.84, 1.225), (1.16, 1.52), (1.48, 1.83), (1.76, 2.08), (2.0, 2.27), (2.25, 2.41), (2.6, 2.495), (3.2, 2.535), (4.4, 2.55), (5.4, 2.54), (5.72, 2.51), (5.84, 2.42), (5.88, 2.2), (5.92, 1.6), (5.93, 1.25), (5.7, 1.0), (.9, 1.0)],
    plan=[(0, .66), (.03, .78), (.10, .87), (.25, .945), (.55, .995), (1.0, 1.022), (1.7, 1.03), (5.2, 1.03), (5.7, 1.015), (5.88, .985), (5.98, .90)],
    inset=[(.25, .075), (.33, .045), (.43, .025), (.60, .008), (.80, 0), (1.10, .004), (1.25, .018), (1.40, .06), (1.5, .12)],
    ghw=[(1.0, 1.01), (1.25, .995), (1.6, .965), (1.9, .935), (2.15, .90), (2.32, .865), (2.45, .80), (2.55, .70)], ghn=[(.8, .10), (1.4, .045), (2.0, .010), (2.6, 0), (5.4, 0), (5.8, .02), (5.95, .06)], fz=.14, rz=.03, gz=(.16, .04), crown=.035, rcrown=.03, belt=(1.28, 1.31), sculpty=.66, sculpt=.014, crease=1.05, sill=.42, lip=.40, kg=.13,
    dlo=[(1.20, 1.31), (1.42, 1.50), (1.70, 1.765), (1.90, 1.925), (2.10, 2.0), (2.40, 2.02), (2.47, 1.95), (2.47, 1.36), (2.40, 1.315)], pillars=[(1.50, 1.56, .0)],
    ws=(1.27, 2.08, .080), rw=(1.42, 2.02, .16), rwn=.5, rws=5.6, rwsplit=.07, lamp=[(.60, .80), (.70, .93), (.90, 1.02), (1.0, 1.05), (1.0, .90), (.86, .82), (.72, .755)], drl=[(.62, .80), (.72, .775), (.86, .84), (.86, .855), (.72, .795), (.63, .815)], lens=[(.78, .88, .040)], lampback=.52, amber=(.42, .52),
    grille=[(0, .68), (.52, .70), (.55, .80), (.46, .90), (0, .92)], bars=3, barglow=.3, intake=[(0, .38), (.72, .39), (.66, .54), (0, .55)], fog=[(.80, .50, .040)], tail=[(.88, 1.40), (1.0, 1.40), (1.02, .96), (.90, .96)], tailfront=5.80, tailbar=[(.92, 1.36), (.98, 1.36), (.98, 1.22), (.92, 1.22)], reverse=[(.92, 1.10), (1.0, 1.10), (1.0, 1.02), (.92, 1.02)], plate=(5.93, .92), diff=[(0, .3), (1.0, .3), (1.0, .72), (0, .72)], gate=(.90, .74, 2.44), split=1,
    door=(1.16, 2.52, 3.86), lean=.0, hood=(.80, .14), doorlow=.40, clad=(.44, 0.), seats=(2.28, 0), floor=.78, seattop=1.72, dash=.02, wheelx=-.42, rails=0, wheel=3, mirs=1.5, cabend=2.75, lift=.3, fin=0, px=.8, tris=(800, 280, 110, 40))


class Car:
    def __init__(c, name):
        c.name = name; p = c.p = {k: ([((-.3 if a == 0 else a), b) for a, b in v] if k in ("grille", "intake", "diff", "tailbar", "tail") and v else v) for k, v in SPEC[name].items()}; c.L, c.H = p["L"], p["H"]; c.body = Outline(p["body"], .02, spline=0); c.gh = Outline(p["gh"], .03); c.plan = curve(p["plan"]); c.ins = curve(p["inset"]); c.ghw = curve(p["ghw"]); c.ghn = curve(p["ghn"]); c.fx = p.get("fx")

    def hw(c, s, y):
        """Half width of the lower body with its sculpting."""
        p = c.p; w = c.plan(s) - c.ins(y); a, b = p["ax"]; mid = step(a + .40, a + 1.0, s) * (1 - step(b - 1.0, b - .40, s))
        w = w - p.get("sculpt", .020) * bump(y, p.get("sculpty", .47), .085) * mid + .008 * bump(y, p.get("crease", .835), .028) * step(.5, 1.1, s) + .010 * bump(y, .285, .05) * mid
        for z in (a, b): r = np.hypot(s - z, y - p["R"]); ra = p["R"] + p["arch"]; w = w + p.get("flare", .014) * np.exp(-np.maximum(r - ra, 0) / .05) * (r > ra - .02)
        return w

    def f(c, x, y, z):
        p = c.p; s = z + c.L / 2; ax = np.abs(x); u = ax / .9; mid = c.L / 2; front = s < mid
        sb = np.where(front, s - p["fz"] * np.minimum(u, 1.1) ** 2.2 * (1 - step(.5, 1.6, s)), s + p["rz"] * np.minimum(u, 1.1) ** 2.2 * step(c.L - 1.5, c.L - .4, s)); yb = y + p["crown"] * np.minimum(u, 1.1) ** 2.4 * step(.55, .8, y)
        hood = .010 * bump(ax, p["hood"][0] - .20, .05) * (1 - step(1.0, 1.5, s)) * step(.62, .8, y); g1 = c.body(sb, yb - hood); g2 = (ax - c.hw(s, y)) * .97; b = smax(g1, g2, p.get("kb", .075))
        k = np.clip((mid + .3 - s) / .8, -1, 1); sg = s - np.where(k > 0, p["gz"][0], p["gz"][1]) * np.minimum(ax / .7, 1.2) ** 2 * k; h1 = c.gh(sg, y + p["rcrown"] * np.minimum(ax / .6, 1.3) ** 2 * step(1.15, 1.4, y)); h2 = (ax - (c.ghw(y) - c.ghn(s))) * .90; g = smax(h1, h2, p.get("kg", .10)); r = smin(b, g, p.get("ku", .030))
        for m, d, lo, hi in c.dents: r = r + d * (1 - step(-.012, .006, m(ax, y))) * step(lo - .05, lo, s) * (1 - step(hi, hi + .05, s))
        for q in p["ax"]: rr = np.hypot(s - q, y - p["R"]); r = smax(r, np.minimum(p["R"] + p["arch"] - rr, (ax - p.get("archin", .56))), .010)
        return c.fx(c, r, ax, y, s) if c.fx else r

    dents = ()
    def full(c, pts): return [(a, b) for a, b in pts] + [(-a, b) for a, b in pts[::-1] if a > 0]

    def dent_list(c):
        """Shallow recesses pressed into the front and rear: (outline distance, depth, from s, to s)."""
        p = c.p; Q = lambda k, r=.015: (lambda a, b: poly_sd(p[k], a, b, r)); D = []
        if p.get("grille"): D.append((Q("grille", .03), p.get("grilled", .030), 0, .45))
        if p.get("intake"): D.append((Q("intake", .02), .045, 0, .45))
        if p.get("vent"): D.append((Q("vent", .015), .030, 0, .6))
        if p.get("diff"): D.append((Q("diff", .02), .035, c.L - .5, c.L + 1))
        if p.get("plate"): y = p["plate"][1]; pl = [(-.02, y - .10), (.205, y - .10), (.225, y + .10), (-.02, y + .10)]; D.append(((lambda a, b: poly_sd(pl, a, b, .02)), .018, c.L - .6, c.L + 1))
        return D

    def build(c):
        """Marched half body (x >= 0), vertices, triangles, material: paint, or the dark inside of the wheel wells and the floor."""
        p = c.p; lo, hi = (0, .12, -c.L / 2 - .06), (p["W"] / 2 + .08, c.H + .08, c.L / 2 + .06); v, t = S.march(c.f, lo, hi, p.get("res", .0165)); v[np.abs(v[:, 0]) < 1e-3, 0] = 0
        a = v[t][:, :, 0]; t = t[~(a <= 1e-9).all(1)]                                  # drop the flat cap on the mirror plane
        m = np.full(len(t), I["paint"]); ra = p["R"] + p["arch"]
        for q in p["ax"]: z = v[:, 2] + c.L / 2; d = np.maximum(np.maximum(np.hypot(z - q, v[:, 1] - p["R"]) - ra - .03, v[:, 0] - c.hw(z, v[:, 1]) + .016), p.get("archin", .56) - .05 - v[:, 0]); v, t, m = S.cut(v, t, m, d, m == I["paint"], I["under"], c.f)
        n = np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12); ce = v[t].mean(1); m[(n[:, 1] < -.75) & (ce[:, 1] < p.get("sill", .34))] = I["under"]
        if p.get("bed"): x1, y0, s0, s1 = p["bed"]; m[(ce[:, 0] < x1 + .012) & (ce[:, 1] > y0 - .02) & (ce[:, 2] + c.L / 2 > s0 - .012) & (ce[:, 2] + c.L / 2 < s1 + .012) & ((n[:, 1] > .7) & (ce[:, 1] < y0 + .05) | (ce[:, 1] < c.p["bedtop"] - .03) & (np.abs(n[:, 1]) < .5))] = I["under"]
        return v, t, m

    # ---- what is glass, lamp, black trim … on the skin, as functions of the surface point; drawn into the views below
    def regions(c, x, y, s, n):
        p = c.p; L = c.L; mid = L / 2; Q = lambda pts, a, b, r=0.: poly_sd(pts, a, b, r); no = np.zeros(x.shape, bool); off = lambda y, k: c.ghw(y) - k; nx, ny, nz = np.abs(n[..., 0]), n[..., 1], n[..., 2]; R = dict(glass=no.copy(), black=no.copy(), lamp=no.copy(), amber=no.copy(), chrome=no.copy()); D = np.zeros(x.shape)
        def pane(y0, y1, k): ys = np.linspace(y0, y1, 9); return [(-off(y, k), y) for y in ys] + [(off(y, k), y) for y in ys[::-1]]
        side = (nx > .42) & (y > p["belt"][0] - .16); dlo = rounded(p["dlo"]); black = R["black"]; w = p.get("frame", .016); inner = Q(dlo, s, y, .025); black |= side & (Q(dlo, s, y, .02) < w); g = side & (inner < -.004)
        for a, b, t in p["pillars"]: g &= (s < a + t * (y - 1.2) * 5) | (s > b + t * (y - 1.2) * 5)
        if p.get("winline"): R["chrome"] |= side & (np.abs(Q(dlo, s, y, .02) - w - .006) < .006) & ((y < p["belt"][0] + .06) if p["winline"] == 1 else True)
        R["glass"] |= g; ws, rw = p["ws"], p.get("rw"); f = (s < mid) & (nz < -.25) & (y > ws[0] - .06); black |= f & (Q(pane(ws[0] - .012, ws[1] + .010, ws[2] - .016), x, y, .04) < 0); R["glass"] |= f & (Q(pane(ws[0] + .034, ws[1] - .030, ws[2] + .020), x, y, .06) < 0)
        cowl = p.get("cowl"); black |= f & (y < ws[0] + .02) & (Q(pane(ws[0] - .05, ws[0] + .03, ws[2] + .02), x, y, .01) < 0) if cowl else no
        if rw: b = (s > p.get("rws", mid)) & (nz > p.get("rwn", .24)) & (y > rw[0] - .06); black |= b & (Q(pane(rw[0] - .010, rw[1] + .012, rw[2] - .016), x, y, .05) < 0); R["glass"] |= b & (Q(pane(rw[0] + .025, rw[1] - .022, rw[2] + .016), x, y, .06) < 0) & (np.abs(x) > p.get("rwsplit", -1))
        if p.get("roof") == "glass": e = (ny > .8) & (y > c.H - .22); black |= e & (s > p["ws"][3]) & (s < p["rw"][3])
        F = (s < 1.25) & ((nz < -.2) | (s < p.get("lampback", .6) + .15)); B = (s > L - 1.15) & ((nz > .15) | (s > L - .65)); ra = p["R"] + p["arch"]; cl = p.get("clad", 0)
        if cl: yl, wa = cl[:2]; k = (y < yl) | (np.minimum(*[np.hypot(s - q, y - p["R"]) for q in p["ax"]]) < ra + wa); k &= ~((nx < .35) & (s > .9) & (s < L - .9)); black |= k; D[k] = .30
        under = y < p.get("lip", .255); black |= under; D[under] = .26
        if p.get("grille") and p.get("grillemat") != "paint":
            q = F & (Q(p["grille"], x, y, .03) < .004); black |= q; g0 = np.array(p["grille"]); y0, y1 = g0[:, 1].min(), g0[:, 1].max(); k = max(1, p.get("bars", 5)); t = (y - y0) / (y1 - y0) * k; D[q] = (.10 + p.get("barglow", .50) * (np.abs(t - np.round(t)) * (y1 - y0) / k < .0085))[q]
            if p.get("mesh"): u, v = x / .045, (y - y0) / .032; hx = np.maximum(np.abs(((u + .5 * (np.floor(v) % 2)) % 1) - .5) * 2, np.abs((v % 1) - .5) * 2); D[q] = np.where(hx > .72, .36, .06)[q]
            if p.get("surround"): R["chrome"] |= F & (np.abs(Q(p["grille"], x, y, .03) - .012) < p["surround"])
        for key, r in (("intake", .02), ("vent", .015)):
            if p.get(key): q = F & (Q(p[key], x, y, r) < .004); black |= q; v = (y / .030) % 1; D[q] = np.where(v < .22, .24, .07)[q]
        for X, Y, r in p.get("fog", ()): q = F & (np.hypot(x - X, y - Y) < r); R["lamp"] |= q; D[q] = np.clip(.95 - 9 * np.hypot(x - X, y - Y), .1, 1)[q]
        if p.get("diff"): q = B & (Q(p["diff"], x, y, .02) < .006); black |= q; D[q] = .28
        if p.get("lamp"):
            d = Q(p["lamp"], x, y, .012); q = F & (d < 0) & (s < p["lampback"]); R["lamp"] |= q; black &= ~q; black |= F & (d < .006) & (d >= 0) & (s < p["lampback"] + .006); D[q] = (.16 + .10 * np.clip(-d / .03, 0, 1))[q]
            for X, Y, r in p.get("lens", ()): e = np.hypot(x - X, y - Y); k = q & (e < r * 1.25); D[k] = np.where(e < r * .86, .55 + .35 * np.clip(1 - e / r, 0, 1), np.where(e < r, .78, .08))[k]
            if p.get("drl"): k = q & (Q(p["drl"], x, y, .004) < 0); D[k] = 1.
            if p.get("amber"): k = q & (s > p["amber"][0]) & (s < p["amber"][1]) & (d < -.012); R["amber"] |= k; D[k] = .5
        if p.get("sidemark"): a, b, y0, y1 = p["sidemark"]; k = (nx > .5) & (s > a) & (s < b) & (y > y0) & (y < y1); R["amber"] |= k; R["lamp"] |= k; D[k] = .5
        if p.get("tail"):
            d = Q(p["tail"], x, y, .015); q = B & (d < 0) & (s > p["tailfront"]); R["lamp"] |= q; black &= ~q; black |= B & (d < .009) & (d >= 0) & (s > p["tailfront"] - .009); D[q] = (.20 + .12 * ((x / .012 % 1) > .5) * (nz > .5))[q]
            if p.get("tailbar"): k = q & (Q(p["tailbar"], x, y, .006) < 0); D[k] = 1.
            if p.get("reverse"): k = q & (Q(p["reverse"], x, y, .005) < 0); R["chrome"] |= k; R["lamp"] &= ~k; D[k] = .8
        if p.get("reflect"): X, Y = p["reflect"]; k = B & (np.abs(x - X) < .075) & (np.abs(y - Y) < .017); R["lamp"] |= k; D[k] = .3; black &= ~k
        if p.get("paintx"): p["paintx"](c, R, D, x, y, s, n)
        R["black"] = black & ~R["lamp"]
        ink = R["black"] | R["lamp"]                                                  # the tone runs on past each part so that no fringe shows
        if ink.any(): D = D[tuple(nd.distance_transform_edt(~ink, return_distances=False, return_indices=True))]
        if p.get("privacy"): D[R["glass"] & (s > p["door"][1])] = .25                 # dark factory tint behind the front doors, read by FRAG_THIN
        return R, D

    def views(c):
        """Maps of the skin seen from the side, above, front and rear: {view: (h, w, 8)} = glass, lamp, black, chrome | gap, gap, amber, tone. Distances in metres, row 0 = top."""
        p = c.p; L, W, H = c.L, p["W"] / 2 + .05, c.H + .06; o = {}; G = lines_for(c.name)
        for v0, (a1, b1) in {**dict(side=(L, H), top=(L, W), front=(W, H), rear=(W, H)), **(dict(left=(L, H)) if p.get("asym") else {})}.items():
            v = "side" if v0 == "left" else v0; px = PXV[v] * p.get("px", 1.); w, h = int(round(a1 * px)), int(round(b1 * px)); A, Bb = np.meshgrid((np.arange(w) + .5) / px, b1 - (np.arange(h) + .5) / px); step_ = .025
            K = {"side": np.arange(p["W"] / 2 + .08, .2, -step_), "top": np.arange(c.H + .07, .2, -step_), "front": np.arange(-.06, 1.9, step_), "rear": np.arange(L + .06, L - (2.7 if p.get("bed") else 1.9), -step_)}[v]; pt = {"side": lambda k: (k, Bb, A), "top": lambda k: (Bb, k, A), "front": lambda k: (A, Bb, k), "rear": lambda k: (A, Bb, k)}[v]
            f = lambda k: (lambda q: c.f(np.broadcast_to(q[0], A.shape), np.broadcast_to(q[1], A.shape), np.broadcast_to(q[2], A.shape) - L / 2))(pt(k)); prev = f(K[0]); hit = np.full(A.shape, np.nan)
            for k0, k1 in zip(K[:-1], K[1:]): cur = f(k1); new = np.isnan(hit) & (prev > 0) & (cur <= 0); hit[new] = (k0 + (k1 - k0) * prev / np.maximum(prev - cur, 1e-9))[new]; prev = cur
            ok = ~np.isnan(hit); ij = nd.distance_transform_edt(~ok, return_distances=False, return_indices=True); hit = hit[tuple(ij)]; A2, B2 = A[tuple(ij)], Bb[tuple(ij)]
            for _ in range(3): q = {"side": (hit, B2, A2), "top": (B2, hit, A2), "front": (A2, B2, hit), "rear": (A2, B2, hit)}[v]; e = c.f(q[0], q[1], q[2] - L / 2); hit = hit + np.clip(e, -.02, .02) * (1 if v in ("front",) else -1) * .9
            q = {"side": (hit, B2, A2), "top": (B2, hit, A2), "front": (A2, B2, hit), "rear": (A2, B2, hit)}[v]; P = np.stack(q, 2); N = S.grad(c.f, (P - [0, 0, L / 2]).reshape(-1, 3), .006).reshape(P.shape); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
            import cv2
            up = lambda a: cv2.resize(a.astype(np.float32), (w * SS, h * SS), interpolation=cv2.INTER_LINEAR).astype(float); P4, N4 = up(P), up(N); R, D = c.regions(P4[..., 0] * (-1 if v0 == "left" else 1), P4[..., 1], P4[..., 2], N4); dn = lambda a: cv2.resize(a.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA)
            def sd(m): return np.full(m.shape, 9.) if not m.any() else np.full(m.shape, -9.) if m.all() else (nd.distance_transform_edt(~m) - nd.distance_transform_edt(m)) / (SS * px)
            g = G[v0]; g = cv2.resize(g.astype(np.float32), (w, h), interpolation=cv2.INTER_LINEAR); o[v0] = np.stack([dn(sd(R["glass"])), dn(sd(R["lamp"])), dn(sd(R["black"])), dn(sd(R["chrome"])), g[..., 0], g[..., 1], dn(sd(R["amber"])), dn(D)], 2)
        return o


class Bus(Car):
    """Low-floor transit bus: a rounded box; the colours (white, blue, two gold lines) follow the height in the shader."""
    def __init__(c, name): c.name = name; p = c.p = SPEC[name]; c.L, c.H = p["L"], p["H"]; c.fx = None
    def hw(c, s, y): w = c.p["W"] / 2; y = np.asarray(y, float); return w - .045 * np.clip((y - 1.9) / 1.0, 0, 1) ** 2 - .16 * np.clip((y - 2.72) / .6, 0, 1) ** 1.6 - .02 * np.clip((.6 - y) / .3, 0, 1)
    def f(c, x, y, z):
        p = c.p; s = z + c.L / 2; ax = np.abs(x); u = ax / 1.28; side = ax - c.hw(s, y); fr = -(s - .10 * np.minimum(u, 1.1) ** 2.2 - .16 * step(1.1, 2.9, y) + .05 * step(.9, .3, y)); re = s - c.L + .05 * step(1.6, 3.0, y); r = smax(smax(side, fr, .34), re, .16); r = smax(r, y - p["roofy"] + .05 * u ** 2 + .25 * (1 - step(0, .7, s)), .22); r = smax(r, .30 - y, .05)
        for q in p["ax"]: rr = np.hypot(s - q, y - p["R"]); r = smax(r, np.minimum(np.maximum(p["R"] + p["arch"] - rr, -9), ax - p["archin"]), .010)
        return r
    def dent_list(c): return []
    def regions(c, x, y, s, n):
        L = c.L; no = np.zeros(x.shape, bool); D = np.zeros(x.shape); nx, nz = np.abs(n[..., 0]), n[..., 2]; ax = np.abs(x); front = (nz < -.5) & (s < 1.2); rear = (nz > .5) & (s > L - 1); side = ~front & ~rear & (nx > .3); Q = lambda x0, y0, x1, y1, a, b, r=.05: poly_sd([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], a, b, r); R = {k: no.copy() for k in ("glass", "black", "lamp", "amber", "chrome")}
        R["black"] |= (front | side & (s < .9)) & (Q(-1.262, 1.14, 1.262, 2.98, ax + c.p["W"] / 2 - c.hw(s, y), y, .14) < 0); R["glass"] |= front & (Q(-1.17, 1.20, 1.17, 2.52, x, y, .12) < 0) & (ax > .014)
        kerb = (x > 0).mean() > .5; panes = [(1.72, 2.96), (3.10, 4.52), (6.02, 7.18), (7.30, 8.46), (8.58, 9.40)] if kerb else [(.46, 1.36), (1.72, 2.96), (3.10, 4.52), (4.66, 5.90), (6.02, 7.18), (7.30, 8.46), (8.58, 9.40)]
        for a, b in panes: d = Q(a, 1.36, b, 2.30, s, y, .10); R["black"] |= side & (d < 0); R["glass"] |= side & (d < -.045) & (np.abs(y - 2.065) > .014)
        if kerb:                                                                      # two glazed double doors
            for a, b in ((.48, 1.52), (4.68, 5.88)): e = side & (Q(a, .42, b, 2.42, s, y, .05) < 0); mid = (a + b) / 2; R["black"] |= e; R["glass"] |= e & ((Q(a + .08, .56, mid - .04, 2.30, s, y, .04) < 0) | (Q(mid + .04, .56, b - .08, 2.30, s, y, .04) < 0))
        d = np.minimum(*[np.hypot(s - q, y - c.p["R"]) for q in c.p["ax"]]) - c.p["R"] - c.p["arch"]; e = side & (d < .07) & (y < 1.3); R["black"] |= e; D[e] = .22; R["black"] |= rear & (Q(-.95, 1.85, .95, 2.62, x, y, .10) < 0); low = (y < .40) | (front & (y < .56)) | (rear & (y < .60)); R["black"] |= low; D[low] = .24; e = rear & (Q(-.85, .72, .85, 1.55, x, y, .03) < 0); R["black"] |= e; D[e] = np.where((y / .055 % 1) < .35, .26, .10)[e]
        for X, Y, r, am in ((.95, .80, .085, 0), (1.12, .82, .045, 1), (.74, .80, .070, 0)):
            d = np.hypot(ax - X, y - Y); k = front & (d < r); R["lamp"] |= k; D[k] = np.where(d < r * .8, .75, .12)[k]; R["amber"] |= k & bool(am)
        for X in (0, .28, 1.0): k = (front | (n[..., 1] > .3)) & (s < 1.0) & (Q(X - .05, 3.02, X + .05, 3.06, ax, y, .005) < 0); R["lamp"] |= k; R["amber"] |= k; D[k] = .5
        for Y, am in ((1.72, 1), (1.54, 0), (1.36, 0)): d = np.hypot(ax - 1.12, y - Y); k = rear & (d < .072); R["lamp"] |= k; D[k] = .6; R["amber"] |= k & bool(am)
        R["black"] &= ~R["lamp"]; ink = R["black"] | R["lamp"]; D = D[tuple(nd.distance_transform_edt(~ink, return_distances=False, return_indices=True))]; return R, D
    def fittings(c, q):
        p = c.p; L = c.L; h = L / 2; m = []; r = RECTS["dest"]; T = ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3])); z = lambda y: on_surface(c, .3, y, True) - .012
        if q < 3: a, b = z(2.60), z(2.86); m += [quad((.80, 2.60, a), (-.80, 2.60, a), (-.80, 2.86, b), (.80, 2.86, b), I["screen"], T)]
        if q < 2: x = p["W"] / 2 - .01; m += [quad((x + .004, 2.525, -h + 2.9), (x + .004, 2.525, -h + 1.8), (x - .012, 2.697, -h + 1.8), (x - .012, 2.697, -h + 2.9), I["screen"], T)]
        if q < 2:
            for sx in (-1, 1): m += [tube(fillet([(sx * 1.10, 2.62, -h + .22), (sx * 1.36, 2.62, -h - .10), (sx * 1.38, 2.38, -h - .14)], .06, 2), .018, 5, I["trim"]), box(.22, .44, .10, .03 if q == 0 else 0, I["trim"], (sx * 1.38, 1.94, -h - .14))] + ([box(.19, .40, .004, 0, I["mirror"], (sx * 1.38, 1.96, -h - .088))] if q == 0 else [])
        if q == 0:
            m += [tube([(sx * .10, 1.18, z(1.18) - .02), (sx * .72, 1.80, z(1.80) - .02)], .011, 4, I["trim"]) for sx in (-1, 1)]; k = RECTS["plate1"]; e = on_surface(c, .1, .69, False) + .012; m.append(quad((-.1525, .615, e), (.1525, .615, e), (.1525, .767, e), (-.1525, .767, e), I["plate"], ((k[0], k[1]), (k[2], k[1]), (k[2], k[3]), (k[0], k[3]))))
            f = -h - .06; m += [tube(fillet([(-.72, .62, f), (-.72, 1.02, f - .03), (.72, 1.02, f - .03), (.72, .62, f)], .05, 2), .014, 4, I["steel"])] + [tube(fillet([(x_, .58, f + .02), (x_, .52, f - .12), (x_ + .02, 1.0, f - .14), (x_ + .16, 1.0, f - .14), (x_ + .18, .60, f - .06)], .04, 2), .012, 4, I["steel"]) for x_ in (-.56, -.18, .24)]   # folded bicycle rack
        return m
    def interior(c):
        k = I["busseat"]; L = c.L; m = [box(2.4, .02, L - .5, 0, I["busfloor"], (0, .36, 0))]
        for i in range(7):
            z = -L / 2 + 2.6 + i * .95; y = .38 if i < 4 else .75
            for x in (-.80, .80):
                if x > 0 and 5.0 < z + L / 2 < 6.9: continue
                m += [box(.82, .10, .42, 0, k, (x, y + .36, z)), box(.80, .62, .06, 0, I["busfabric"], (x, y + .42, z + .22))]
        return m + [box(.55, .7, .5, 0, k, (-.7, .75, -L / 2 + 1.2)), box(.5, .62, .10, 0, k, (-.7, 1.35, -L / 2 + 1.5)), box(2.2, .42, .30, 0, k, (0, .75, -L / 2 + .42))] + [rod((x, .4, z), (x, 2.7, z), .017, 5, I["busyellow"]) for x in (-.42, .42) for z in (-2.6, .4, 2.4)]


SPEC["bus"] = dict(cls="Bus", asym=1, L=10.70, W=2.59, H=3.34, roofy=3.30, ax=(2.15, 7.75), R=.485, tw=.285, arch=.06, archin=.80, sill=.30, px=.5, res=.030, belt=(1.31, 1.31), rim=.29, wheel=5, tris=(520, 220, 110, 44), livery=1, door=(0, 0, 0), cabend=10.2, dlo=[(.62, 1.31), (.62, 2.34), (10, 2.34), (10, 1.31)], seats=(0, 0))
PXV = dict(side=100, top=62, front=136, rear=136); SS = 4                          # map pixels per metre and supersampling


def lines_for(name):
    """Panel gaps as two signed fields per view; a gap runs where either field changes sign. Returns {view: (H, W, 2) array in metres, row 0 = top}."""
    p = SPEC[name]; L, H = p["L"], p["H"]; far = 9.
    if p.get("cls") == "Bus":                                                        # skirt panels and the engine door
        o = {}; W = p["W"] / 2 + .05
        for v, (w, h) in dict(side=(L, H + .06), left=(L, H + .06), top=(L, W), front=(W, H + .06), rear=(W, H + .06)).items():
            a, b = np.meshgrid((np.arange(int(w * 50)) + .5) / 50, h - (np.arange(int(np.ceil(h * 50))) + .5) / 50); f1, f2 = np.full(a.shape, far), np.full(a.shape, far)
            if v in ("side", "left"): f1 = np.maximum(((a + .12) % 1.42) - .71, b - 1.10); f1 = np.where(np.abs(f1) < .25, f1, far); f2 = np.where(b < 1.3, b - 1.095, far)
            o[v] = np.stack([f1, f2], 2)
        return o
    a, b, e = p["door"]; W = p["W"] / 2 + .05; g = lambda w, h: np.meshgrid((np.arange(int(w * PX)) + .5) / PX, h - (np.arange(int(np.ceil(h * PX))) + .5) / PX); R = {}; (z0, z1), ra = p["ax"], p["R"] + p["arch"]; y0 = p["doorlow"]
    s, y = g(L, H + .06); dl = poly_sd(rounded(p["dlo"]), s, y, .02); fl = p.get("frame", .016) + .018; fd = np.maximum(np.maximum(a - s, s - b), np.where(y < p["belt"][0], y0 - y, dl - fl)); lean = p.get("lean", .10); rear = e + lean * np.clip(y - .55, -.3, .6) - .16 * np.clip(.62 - y, 0, 1)
    rd = np.maximum(np.maximum(b - s, s - rear), np.where(y < p["belt"][0], y0 - y, dl - fl)) if e else 0 * s + far; rd = np.maximum(rd, ra + .045 - np.hypot(s - z1, y - p["R"])) if e else rd
    if p.get("slide"): u, v_, y_ = p["slide"]; rd = np.minimum(rd, np.abs(y - y_) + np.maximum(np.maximum(u - s, s - v_), 0)) if False else rd
    bf = np.maximum(s - (z0 - ra * .55 - .05 * (y - .5)), y - p.get("seamf", .72)) if p.get("seams", 1) else far + 0 * s; br = np.maximum((z1 + ra * .62) - s, y - p.get("seamr", .78)) if p.get("seams", 1) else far + 0 * s; R["side"] = np.stack([np.minimum(fd, bf), np.minimum(rd, br)], 2)
    fu = p.get("fuel")
    if fu: d = np.maximum(np.abs(s - fu[0]) - .075, np.abs(y - fu[1]) - .075); R["side"][..., 1] = np.minimum(R["side"][..., 1], d)
    hx, hs = p["hood"]; s, x = g(L, W); h = np.maximum(np.maximum(x - (hx - .10 * (1 - step(.1, .9, s))), hs + .10 * (x / .8) ** 2 - s), s - p["gh"][1][0] + .02 - p["gz"][0] * (x / .7) ** 2) if hx else far + 0 * s; tr = p.get("trunk"); k = np.maximum(np.maximum(x - tr[0], tr[1] - s), s - L - 1) if tr else far + 0 * s; R["top"] = np.stack([np.minimum(h, k), far + 0 * s], 2)
    x, y = g(W, H + .06); R["front"] = np.stack([far + 0 * x, far + 0 * x], 2); q = p.get("gate"); d = np.maximum(np.maximum(x - q[0] - .04 * step(.7, 1.0, y), q[1] - y), y - q[2]) if q else far + 0 * x; R["rear"] = np.stack([d, x + .0 if p.get("split") else far + 0 * x], 2); return R


def look(n): return np.stack([np.abs(n[:, 0]), np.maximum(n[:, 1], 0), np.abs(n[:, 2]) * 1.06 + 1e-6], 1).argmax(1)   # 0 side, 1 above, 2 front or rear; nothing is drawn from below


def uv_views(m, name, rects):
    """Map coordinates of painted faces, by the direction each face looks."""
    p = SPEC[name]; n = face_normals(m.P)[0]; k = look(n); L, W, H = p["L"], p["W"] / 2 + .05, p["H"] + .06; s, x, y = m.P[..., 2] + L / 2, np.abs(m.P[..., 0]), m.P[..., 1]; U, V = np.zeros_like(s), np.zeros_like(s)
    for v, sel, a, b, A, B in (("side", k == 0, s, y, L, H), ("top", k == 1, s, x, L, W), ("front", (k == 2) & (n[:, 2] < 0), x, y, W, H), ("rear", (k == 2) & (n[:, 2] >= 0), x, y, W, H)):
        r = rects[f"{name}:{v}"]; U[sel] = (r[0] + (r[2] - r[0]) * np.clip(a / A, .002, .998))[sel]; V[sel] = (r[1] + (r[3] - r[1]) * np.clip(b / B, .002, .998))[sel]
    if p.get("bed"): q = (k == 2) & np.where(n[:, 2] < 0, s.mean(1) > 3, (s.mean(1) < L - .9) & (y.mean(1) < p["bedtop"] + .02)); r = rects["neutral"]; U[q] = (r[0] + r[2]) / 2; V[q] = (r[1] + r[3]) / 2   # the gap behind the cab has no lamps
    m.T = np.stack([U, V], 2)
    if f"{name}:left" in rects: a, b = rects[f"{name}:side"], rects[f"{name}:left"]; q = (k == 0) & (n[:, 0] < 0); m.T[q] = (m.T[q] - a[:2]) / np.subtract(a[2:], a[:2]) * np.subtract(b[2:], b[:2]) + b[:2]
    return m


# ---------------------------------------------------------------- wheels and fittings
def wheel(q, R=.335, w=.215, rim=.235, spokes=5, dish=.03, mat="rim", style=0):
    """Wheel with its axis along X, outer face toward +X, centre at the origin. style 0 five twin arms, 1 five broad arms, 2 six arms (truck), 3 steel disc with holes, 4 aero cover."""
    n = (22, 15, 9, 5)[q] if R < .45 else (36, 16, 8, 5)[q]; h = w / 2; t, k = I["tyre"], I[mat]
    if q == 3: return join([lathe([(R, -h), (R, h), (0, h)], n, t, cap=False).rz(-90)])
    back = lathe([(0, -h * .86), (R - .02, -h)], n if q else 11, I["under"], cap=False).rz(-90)   # the inner side, seen under the car
    def face(m):
        """Far levels: the arms are drawn by the shader (SPOKES) from the place on the disc; whole fours in u carry the style."""
        m.T = np.stack([m.P[..., 2] / rim + 4 * style, m.P[..., 1] / rim], 2); return m
    if q == 2: return join([lathe([(R, -h), (R, h * .85), (rim, h)], n, t, cap=False).rz(-90), face(lathe([(rim, h), (0, h * .7)], n, I["rimfar"], cap=False).rz(-90)), back])
    if q == 1: return join([lathe([(R, -h), (R, h * .7), (R - .035, h), (rim, h * .9)], n, t, cap=False).rz(-90), lathe([(rim, h * .9), (rim * .86, h * .72)], n, k, cap=False).rz(-90), face(lathe([(rim * .86, h * .72), (0, h * .60)], n, I["rimfar"], cap=False).rz(-90)), back])
    m = [back, lathe([(R - .030, -h), (R, -h * .60), (R, h * .60), (R - .012, h * .86), (R - .045, h), (rim + .002, h * .90)], n, t, cap=False).rz(-90)]
    m += [lathe([(rim + .002, h * .88), (rim - .010, h * .93), (rim - .024, h * .78), (rim - .036, -h * .4)], n, k, cap=False).rz(-90), lathe([(rim - .03, -h * .2), (.0, -h * .2)], 8, I["under"], cap=False).rz(-90), lathe([(rim * .70, h * .10), (rim * .36, h * .16), (0, h * .30)], 12, I["disc"], cap=False).rz(-90)]
    y1 = rim - .013; g = []
    if style == 5: return join(m[:2] + m[3:4] + forged(R, w, rim, k))
    if style in (3, 4): m += [lathe([(y1, h * .80), (rim * .80, h * (.62 if style == 3 else .86)), (rim * .52, h * (.86 if style == 3 else .90)), (.05, h * (.62 if style == 3 else .92)), (0, h * (.62 if style == 3 else .92))], n, k, cap=False).rz(-90)]; arms = []
    else: arms = {0: [(360 * i / 5 + s * 9.5, .021, .016, s * 1.) for i in range(5) for s in (-1, 1)], 1: [(360 * i / 5, .046, .034, 0) for i in range(5)], 2: [(360 * i / 6, .040, .044, 0) for i in range(6)]}[style]
    z = lambda r: h * (.60 + .26 * ((r - .04) / (y1 - .04)) ** 1.6)
    for ang, W0, W1, tw in arms:                                                    # arm: dished bar with bevelled edges and a real depth
        rr = [.050, y1 * .62, y1]; f = []; ax = lambda r: tw * .030 * (r / y1) ** 1.5
        for a, b in zip(rr[:-1], rr[1:]):
            wa, wb = (W0 + (W1 - W0) * (r / y1) for r in (a, b)); za, zb, ca, cb = z(a), z(b), ax(a), ax(b); e = .007
            f += [[(za, a, ca - wa + e), (za, a, ca + wa - e), (zb, b, cb + wb - e), (zb, b, cb - wb + e)], [(za - .034, a, ca - wa), (za, a, ca - wa + e), (zb, b, cb - wb + e), (zb - .034, b, cb - wb)], [(za, a, ca + wa - e), (za - .034, a, ca + wa), (zb - .034, b, cb + wb), (zb, b, cb + wb - e)]]
        q_ = Mesh(f, None, k, 0, 30.); fn = face_normals(q_.P)[0]; g.append((q_ if (fn[0, 0] > 0) else q_.flipped()).rx(ang))
    m += g; m.append(lathe([(.070, h * .42), (.060, h * .66), (0, h * .685)], 10, k, cap=False).rz(-90)); return join(m)


def forged(R, w, rim, k):
    """Polished truck wheel: dished disc with ten round hand holes, nuts with their green indicators, hub."""
    h = w / 2; n = 36; m = [lathe([(rim + .002, h * .90), (rim - .012, h * .97), (rim - .030, h * .80), (rim - .040, h * .20)], n, k, cap=False).rz(-90), lathe([(rim - .036, h * .22), (rim * .62, h * .46), (rim * .50, h * .52), (rim * .36, h * .52), (rim * .355, h * .80), (rim * .30, h * .92), (0, h * .94)], n, k, cap=False, S=30.).rz(-90)]
    for i in range(10):
        a = i * 36.; m.append(disc(10, .026, I["under"], y=h * .335 + .003).move(rim * .755, 0, 0).tf([[1, 0, 0], [-.46, 1, 0], [0, 0, 1]]).move(0, .46 * rim * .755, 0).ry(a).rz(-90)); m.append(lathe([(.0150, h * .52), (.0150, h * .70), (.010, h * .76), (0, h * .76)], 6, k, cap=False).move(rim * .43, 0, 0).ry(a + 18).rz(-90)); m.append(box(.030, .003, .008, 0, I["foliagegreen"], (rim * .43 + .020, h * .52 + .001, 0)).ry(a + 18).rz(-90))
    return m


def mirror(c, q):
    p = c.p; s, y = p.get("mir", (p["dlo"][0][0] + .16, p["dlo"][0][1] + .055)); k = p.get("mirs", 1.); x = float(c.hw(np.array(s), np.array(min(y, p["belt"][0] - .02)))) if not p.get("mirx") else p["mirx"]
    b = box(.200 * k, .128 * k, .105 * k, .036 if q == 0 else 0, I["paint"], S=60.).warp(lambda v: np.c_[v[:, 0], v[:, 1] * (1 - .9 * v[:, 0]) + .10 * v[:, 0], v[:, 2] * (1 - 1.6 * v[:, 0]) + .16 * (v[:, 0] + .1)]); m = [b]
    if q == 0: m += [box(.150 * k, .092 * k, .004, 0, I["mirror"], (.0, .020, .056 * k + .014)).ry(-6), box(.11, .026, .07, .010, I["trim"], (-.10 * k, -.018, .0)).rz(8)]
    a = join(m).move(x + .085 * k, y - .035, s - c.L / 2); return [a, a.mirror(0)]


def on_surface(c, x, y, front):
    """Depth z of the front or rear skin at a point of the front view."""
    zs = np.linspace(-c.L / 2 - .05, 0, 900) if front else np.linspace(c.L / 2 + .05, 0, 900); d = c.f(np.full(900, x), np.full(900, y), zs); i = int(np.argmax(d < 0)); return float(zs[i])


def fittings(c, q):
    p = c.p; m = []; L = c.L
    if q < 2: m += mirror(c, q)
    if p.get("plate") and q < 2: z = on_surface(c, .02, p["plate"][1], False) + (.028 if q else 0); r = RECTS["plate0"]; m.append(quad((-.1525, p["plate"][1] - .076, z + .022), (.1525, p["plate"][1] - .076, z + .022), (.1525, p["plate"][1] + .076, z + .022), (-.1525, p["plate"][1] + .076, z + .022), I["plate"], ((r[0], r[1]), (r[2], r[1]), (r[2], r[3]), (r[0], r[3]))))
    if q == 0:
        a, b, e = p["door"]; hy = p.get("handle", p["belt"][0] - .115)
        for s in ((b - .17, e - .10) if e else (b - .17,)):
            x = float(c.hw(np.array(s), np.array(hy))); h = box(.022, .030, .20, .009, I["paint"], S=60.).move(x + .016, hy - .015, s - L / 2); m += [h, h.mirror(0)]
        if p.get("bars") and p.get("grille"):
            g = np.array(p["grille"]); y0, y1 = g[:, 1].min(), g[:, 1].max()
            for y in np.linspace(y0, y1, p["bars"] + 2)[1:-1]:
                xs = np.linspace(0, .9, 200); ins = poly_sd(p["grille"], xs, np.full(200, y), .03) < -.01; x1 = xs[ins].max() if ins.any() else 0
                if x1 > .08: X = np.linspace(-x1, x1, 9); m.append(tube([(x, y, on_surface(c, abs(x), y, True) - .012) for x in X], .0085, 4, I[p.get("barmat", "chrome")], cap=False, flat=(1.4, .8), ph=np.pi / 4))
        if p.get("fin", 1) and len(p.get("gh", ())) > 3: s = p.get("fins", L * .70); g = np.array(p["gh"][:-2]); y = float(np.interp(s, g[:, 0], g[:, 1])); m.append(prism([(0, -.02), (.17, -.02), (.155, .040), (.135, .048)], .030, I["paint"], .006).ry(-90).move(0, y - .012, s - L / 2))
        if p.get("rails"):
            for sx in (-1, 1): y0, x0, s0, s1 = p["rails"]; m.append(tube(fillet([(sx * x0, y0 - .05, s0 - L / 2), (sx * x0, y0, s0 - L / 2 + .10), (sx * x0, y0 + .008, (s0 + s1) / 2 - L / 2), (sx * x0, y0 - .008, s1 - L / 2 - .10), (sx * x0, y0 - .06, s1 - L / 2)], .06, 3), .014, 6, I["trim"], flat=(1, 1.3)))
    return m


# Where the driver's hips are along the car, the floor under the cushions and how far the back rests lean (degrees), in the types that also drive; src/play/riders.ts sets people on these seats.
FRONT = {"sedan": (2.31, .30, 16), "csuv": (2.29, .50, 12), "ev": (2.25, .40, 14), "pickup": (2.53, .70, 11)}


def interior(c):
    """What shows through the glass: seats, dash, steering wheel."""
    p = c.p; L = c.L; k = I["cabin"]; m = []; s1, s2 = p["seats"]; hip, fl, tilt = FRONT.get(c.name, (s1 + .07, p.get("floor", .40), 14)); g = np.array(p["gh"]); i = g[:, 1].argmax(); roof = lambda s: float(np.interp(s, g[:-2, 0], g[:-2, 1])); si, co = np.sin(np.radians(tilt)), np.cos(np.radians(tilt))
    def seat(x, s, w=.50):
        z = s - L / 2; back = z + .11 - .205 * si / co + .07 / co; top = min(p.get("seattop", 1.36), roof(s + .37) - .13, roof(s + .23) - .11); h = min(.70, (top - fl - .32) / co); o = [box(w, .16, .50, 0, k, (x, fl + .02, z - .15), S=60.), box(w * .94, h, .14, .055, k, S=60.).rx(tilt).move(x, fl + .10, back)]
        y = fl + .115 + h * co; hr = top - y; return o + ([box(.24, min(.19, hr), .09, .03 if s == hip else 0, k, S=60.).rx(tilt - 5).move(x, y, back + h * si + .02)] if hr > .08 else [])
    for x in (-.36, .36): m += seat(x, hip)
    if s2: m += seat(-.36, s2 + .07, .56) + seat(.36, s2 + .07, .56)
    d = p["ws"][0] - p.get("dash", .02); sf = float(np.interp(d + .035, g[:i + 1, 1], g[:i + 1, 0])) + p["gz"][0] * .9; w = float(c.ghw(d)) * 2 - .16; zf = sf - L / 2; zw = hip - .37 - L / 2; e = max(.2, min(.5, zw - zf - .13)); sx = p.get("wheelx", -.37); yw = max(d - .05, fl + .60)
    m += [box(w, .30, e, 0, k, (0, d - .30, zf + .02 + e / 2), S=60.), tube([(sx + .180 * np.cos(a), yw + .180 * np.sin(a) * .90, zw - .180 * np.sin(a) * .42) for a in np.linspace(0, 2 * np.pi, 12)[:-1]], .015, 4, k, closed=True), box(w, .02, L * .46, 0, I["under"], (0, max(fl - .12, .25), 0))]
    return m


RECTS = {}; MAPS = {}
def car_key(name): return hashlib.md5((inspect.getsource(S) + inspect.getsource(Car) + (inspect.getsource(Bus) if "cls" in SPEC[name] else "") + inspect.getsource(lines_for) + repr((PXV, SS)) + repr({k: (v if not callable(v) else inspect.getsource(v)) for k, v in SPEC[name].items()})).encode()).hexdigest()


def cached(name, tag, fn):
    os.makedirs(CACHE, exist_ok=True); k = car_key(name); p = os.path.join(CACHE, f"{name}.{tag}.pkl")
    if os.path.exists(p):
        a, r = pickle.load(open(p, "rb"))
        if a == k: return r
    r = fn(); pickle.dump((k, r), open(p, "wb")); return r


def make(name): c = globals()[SPEC[name].get("cls", "Car")](name); c.dents = c.dent_list(); return c
def maps(name): return cached(name, "maps", lambda: make(name).views())


def reduced(name):
    def go():
        c = make(name); p = c.p; v, t, m = c.build(); n = S.normals(c.f, v, .006); lo = p.get("tris", (900, 300, 110, 36)); a = np.zeros(len(v), bool); b = a.copy(); a[t[m == I["paint"]]] = True; b[t[m == I["under"]]] = True; edge = np.flatnonzero(a & b); locks = []
        for k in (16, 8, 4, 2):                                                        # keep the wheel arches round: evenly spaced fixed points
            L = []
            for q in p["ax"]:
                z, y = v[edge, 2] + c.L / 2 - q, v[edge, 1] - p["R"]; on = np.abs(np.hypot(z, y) - p["R"] - p["arch"]) < .012; e = edge[on & (np.abs(v[edge, 0] - c.hw(v[edge, 2] + c.L / 2, v[edge, 1]) + .016) < .006)]; an = np.arctan2(v[e, 1] - p["R"], v[e, 2] + c.L / 2 - q)
                if len(e): L += [int(e[np.abs(an - w).argmin()]) for w in np.linspace(an.min(), an.max(), k + 1)]
            locks.append(np.unique(L))
        return S.reduce(v, n, t, m, [(lo[0], .004), (lo[1], .012), (lo[2], .035), (lo[3], .10)], locks=locks)
    return cached(name, "mesh", go)


def glassy(m, name, mp):
    """Which faces of a body with map coordinates touch a window."""
    n = face_normals(m.P)[0]; k = look(n); view = np.where(k == 0, np.where((n[:, 0] < 0) & ("left" in mp), 4, 0), np.where(k == 1, 1, np.where(n[:, 2] < 0, 2, 3))); hit = np.zeros(len(m), bool); g = np.linspace(0, 1, 7); w = np.array([[(1 - a) * (1 - b), a * (1 - b), a * b, (1 - a) * b] for a in g for b in g])
    for i, v in enumerate(("side", "top", "front", "rear", "left")):
        if v not in mp: continue
        r = RECTS[f"{name}:{v}"]; q = view == i; G = mp[v][..., 0]; h, wd = G.shape; T = np.einsum("ij,njk->nik", w, m.T[q]); u = np.clip(((T[..., 0] - r[0]) / (r[2] - r[0]) * wd).astype(int), 0, wd - 1); y = np.clip(((1 - (T[..., 1] - r[1]) / (r[3] - r[1])) * h).astype(int), 0, h - 1); hit[q] = (G[y, u] < .008).any(1)
    return hit


def rects(): RECTS.update(json.load(open(os.path.join(ROOT, ".cache", "props", "atlas.json")))["rects"]); RECTS.update(json.load(open(os.path.join(ROOT, ".cache", "props", "cars.json")))); return RECTS
def skin(name, q, off=0.):
    """Both halves of the painted body at one level, moved inward by `off`, with map coordinates."""
    P, N, t, m = reduced(name)[q]; P, N = P.astype(float), N.astype(float)
    if q: N = S.normals(make(name).f, P, (0, .022, .045, .07)[q])                      # farther levels shade the broad form, not the small dents they no longer have
    h = S.to_mesh(P - N * off, N, t, m.astype(int)); mid = np.abs(h.P[..., 0]) < 2e-3; h.N[mid] *= [0, 1, 1]; h.N /= np.maximum(np.linalg.norm(h.N, axis=2, keepdims=True), 1e-9); return uv_views(join([h, h.mirror(0)]), name, RECTS)


def meshes(name):
    """All levels of one car: [(body with fittings, wheels)]. Expensive steps are cached under .cache/props/veh."""
    p = SPEC[name]; c = make(name); rects(); mp = maps(name); out = []; a0, a1 = p["ax"]; Wt = p["W"] / 2 - p["tw"] / 2 - .022; nu = RECTS["neutral"]; nu = ((nu[0] + nu[2]) / 2, (nu[1] + nu[3]) / 2)
    for q in range(4):
        b = skin(name, q); w = [wheel(q, p["R"], p["tw"], p.get("rim", p["R"] * .70), p.get("spokes", 5), style=p.get("wheel", 0)).move(Wt, p["R"], s - c.L / 2) for s in (a0, a1)]; w += [x.mirror(0) for x in w]; w = join(w); own = hasattr(c, "fittings"); g = [shade(x) if x.N is None else x for x in (c.fittings(q) if own else fittings(c, q))]
        if q == 0: g += [shade(x) if x.N is None else x for x in (c.interior() if own else interior(c))]
        g = join(g) if g else None
        if g is not None: pa = np.isin(g.M, [I["paint"]]); g.T[pa] = nu
        if q == 0:                                                                     # real windows: holes in the skin, a glass copy, and the lining seen through them
            hit = glassy(b, name, mp) & (b.M != I["under"]); gl = pick(b, hit).mat(I["carglass"]); b.M[hit & (b.M == I["paint"])] = I["paintcut"];  ins = skin(name, 1, .035); y, z = ins.P[..., 1].mean(1), ins.P[..., 2].mean(1) + c.L / 2; ins = pick(ins, (ins.M == I["paint"]) & (y > p["belt"][0] - .22) & (z > p["dlo"][0][0] - .45) & (z < p.get("cabend", c.L - .55))).mat(I["cablining" if p.get("livery") else "cabinskin"]).flipped(); b = join([b, gl, ins])
        if p.get("livery"): b.M[b.M == I["paint"]] = I["paintbus"]; b.M[b.M == I["paintcut"]] = I["paintbuscut"]
        out.append((b if g is None else join([b, g]), shade(w)))
    return c, out


def pick(m, k): r = Mesh(m.P[k], m.T[k], m.M[k]); r.X = m.X[k]; r.S = m.S[k]; r.N = None if m.N is None else m.N[k]; return r
_M = {}


def register(name):
    def both(q):
        if name not in _M: _M[name] = meshes(name)
        return _M[name][1][q]
    p = SPEC[name]; src = car_key(name) + hashlib.md5("".join(inspect.getsource(f) for f in (wheel, forged, mirror, fittings, interior, meshes, skin, uv_views, glassy)).encode() + repr(FRONT).encode() + open(os.path.join(ROOT, ".cache", "props", "cars.json"), "rb").read()).hexdigest() if os.path.exists(os.path.join(ROOT, ".cache", "props", "cars.json")) else "0"
    REG[name] = dict(fn=lambda q: both(q)[0], extra=lambda q: both(q)[1], lods=(11, 30, 80, 420), near=2, proxy=1, shade=(p["W"] * .92, p["L"] * .98, .8), box=(p["W"], p["H"], p["L"]), car=1, axles=[p["ax"][0] - p["L"] / 2, p["ax"][1] - p["L"] / 2, p["W"] / 2 - p["tw"] / 2 - .022, p["R"]], version=src, ao=1.2)
    REG[name + ":wheel"] = dict(fn=lambda q: shade(wheel(q, p["R"], p["tw"], p.get("rim", p["R"] * .70), p.get("spokes", 5), style=p.get("wheel", 0))), lods=(11, 30, 80, 420), near=2, version=src, ao=.3, ground=False)


def cart(q):
    """People-carrying golf cart: three rows, canopy, folding windscreen."""
    RECTS.update(json.load(open(os.path.join(ROOT, ".cache", "props", "cars.json")))); nu = RECTS["neutral"]; nu = ((nu[0] + nu[2]) / 2, (nu[1] + nu[3]) / 2); P, C, K = I["paint"], I["cabintan"], I["trim"]; b = lambda r: r if q == 0 else 0; m = []; zf, zr = -1.32, 1.02
    if q == 3: m = [box(1.2, .55, 3.3, 0, P, (0, .28, 0)), box(1.25, .07, 2.9, 0, I["buswhite"], (0, 1.84, .05)), box(1.0, .5, .5, 0, C, (0, .8, 0))]
    else:
        m += [box(1.16, .07, 3.1, 0, K, (0, .27, .05)), box(1.14, .50, .46, b(.11), P, (0, .33, -1.46), S=60.).warp(lambda v: np.c_[v[:, 0] * (1 - .10 * (v[:, 2] < -1.5)), v[:, 1] - .10 * np.clip((-1.40 - v[:, 2]) / .3, 0, 1) * (v[:, 1] > .5), v[:, 2]]), box(1.20, .30, .80, b(.07), P, (0, .34, 1.12), S=60.), box(1.18, .24, .52, b(.04), P, (0, .34, .10), S=60.), box(1.18, .24, .46, b(.04), P, (0, .34, -.62), S=60.)]
        for z in (-.58, .14, .92): m += [box(1.10, .11, .46, b(.04), C, (0, .60, z), S=60.), box(1.08, .40, .08, b(.035), C, S=60.).rx(-10).move(0, .74, z + .25)]
        m += [box(1.26, .055, 2.95, b(.025), I["buswhite"], (0, 1.86, -.02), S=60.)]; n = 6 if q == 0 else 4; m += [rod((sx * .55, .60, z0), (sx * .57, 1.87, z1), .016, n, K, cap=False) for sx in (-1, 1) for z0, z1 in ((-1.24, -1.02), (.44, .46), (1.40, 1.36))]
        if q < 2: m += [quad((.54, .86, -1.22), (-.54, .86, -1.22), (-.55, 1.84, -1.04), (.55, 1.84, -1.04), I["glass"]), quad((-.54, .86, -1.215), (.54, .86, -1.215), (.55, 1.84, -1.035), (-.55, 1.84, -1.035), I["glass"])]
        if q == 0: m += [tube([(-.28 + .17 * np.cos(a), .93 + .15 * np.sin(a), -1.0 + .08 * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 13)[:-1]], .012, 5, K, closed=True), rod((-.28, .93, -1.0), (-.28, .74, -1.28), .018, 5, K), *[lathe([(.055, 0), (.045, .02), (0, .026)], 10, I["headlamp"], cap=False).rx(-90).move(sx * .40, .60, -1.70) for sx in (-1, 1)], *[box(.10, .05, .02, 0, I["taillamp"], (sx * .46, .52, 1.525)) for sx in (-1, 1)], *[tube(fillet([(sx * .56, .74, z + .10), (sx * .56, .90, z + .08), (sx * .56, .90, z - .16)], .04, 2), .013, 5, K) for sx in (-1, 1) for z in (-.44, .28, 1.06)]]
    g = join([shade(x) if x.N is None else x for x in m]); g.T[g.M == P] = nu; w = [wheel(min(q + (q == 0) * 0, 3), .235, .20, .135, style=3).move(.50, .235, z) for z in (zf + .06, zr)]; return join([g, shade(join(w + [x.mirror(0) for x in w]))])


MOVING = ("sedan", "csuv", "ev", "pickup", "bus")                                            # the types that also drive
for n in SPEC: register(n)
for n in MOVING: REG[n]["beam"] = -SPEC[n]["L"] / 2
for n in SPEC:
    if n not in MOVING: del REG[n + ":wheel"]
REG["cart"] = dict(fn=cart, lods=(9, 24, 60, 260), near=2, proxy=1, shade=(1.15, 3.2, .8), box=(1.2, 1.9, 3.5), car=1, version=hashlib.md5((inspect.getsource(cart) + inspect.getsource(wheel)).encode()).hexdigest() + REG["sedan"]["version"][:4], ao=.9)
