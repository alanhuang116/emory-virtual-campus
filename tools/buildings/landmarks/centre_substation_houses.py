"""The two small houses at the west side of the substation (centre_substation.py): the control house (lidar/5592) and the small house at the south-west corner (lidar/5600).

x and y are turned by 8.0 degrees (counter-clockwise from east) like both houses, origin (549.5, 66.4), heights = NAVD88 - 280.
MEASURED: raw lidar of 2018: the four slopes of each roof (all 17.5 degrees, rms 2 cm), their ridges (22.40 and 21.77), the level edge round each of them (21.09 and 20.50). The outlines of data/geo/buildings.json,
cut from the same points, are 1.1 m too wide on every side (the spot of the laser), and that of the small house is not turned: hence models of their own instead of lines in ordinary/centre.json.
SEEN (two oblique photographs of June 2024 from the north-east, aerial photograph of 2025): red tiles, hipped, level edge (pale grey, 0.2 to 0.3 m), smooth cream walls like those of the yard, no brick; the yard wall goes over into the
east and north wall of the small house; a wide grey opening near the south end of the control house, on the side of the yard; a car in front of the south end of the small house.
GUESSED: every door and louvre except the wide grey one, the walls that face the street (west and south: no photograph shows them), kind of the wide door."""
import os, sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")]
from kit import *
from _bridges import stand

b = Building("substation-houses", None, osm=["lidar/5592", "lidar/5600"], origin=(549.5, 66.4), angle=8.0, floors=(15.3,)); b.services = None; stand(b)
b.foot_ok(12, "houses of the power company: closed, nobody goes in")
FACE, CAP, FT, TILE, STEEL = "stucco_ivory", "concrete_smooth", 150, "roof_tile", "paint_grey"
PITCH, RIM = 17.5, .20                                                    # slope of the tiles, width of the level edge round them


def steel(w=1.0, h=2.15, n=1): return Door(w, h, leaves=n, leaf=Leaf("p", (), handle="lever"), mat=STEEL, frame=.06, depth=.12, mark=False, reader=False)
def vent(w=1.2, h=.8): return Window(w, h, Louver(pitch=.1, mat="metal_panel_light", blade=.07), mat="metal_panel_light", frame=.06, depth=.1)
def shutter(w, h): return Panel(w, h, "siding_grey", depth=.14)           # wide door, its slats lie level


def house(name, x0, x1, y0, y1, eave):
    w = b.walls([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], eave - .16, mat=FACE, tint=FT, name=name); w.south, w.east, w.north, w.west = w[0], w[1], w[2], w[3]
    b.box(x0 - .06, x1 + .06, y0 - .06, y1 + .06, eave - .16, eave, CAP, tint=112, bevel=0); e = RIM - .02
    b.roof([(x0 + e, y0 + e), (x1 - e, y0 + e), (x1 - e, y1 - e), (x0 + e, y1 - e)], z=eave + .03, pitch=PITCH, mat=TILE, name=name + " roof"); return w


c = house("control house", -4.30, 4.40, -10.50, 10.90, 21.09); g = 15.44   # floor a hand above the gravel of the yard
f = c.east; at = lambda y: f.u_of(4.40, y); f.put(shutter(3.4, 3.5), at(-6.6), g); [f.put(steel(), at(y), g) for y in (-2.6, 6.4)]; [f.put(vent(), at(y), g + 3.2) for y in (.4, 3.4, 9.0)]; f.put(vent(), at(-9.4), g + 3.2)
f = c.west; zw = max(b.ground(-4.8, y) for y in (6.0, 7.0, 8.0)) + .05; f.put(steel(), f.u_of(-4.30, 7.0), zw); [f.put(vent(), f.u_of(-4.30, y), g + 3.6) for y in (-7.0, -2.3, 2.3)]

s = house("small house", -3.53, 5.02, -43.52, -28.97, 20.50)
f = s.south; zs = max(b.ground(x, -44.0) for x in (-1.6, 0, 1.6)) + .04; f.put(shutter(3.0, 2.7), f.u_of(0.0, -43.52), zs); f.put(steel(), f.u_of(3.4, -43.52), max(b.ground(x, -44.0) for x in (2.9, 3.4, 3.9)) + .04); [f.put(vent(), f.u_of(x, -43.52), 18.9) for x in (-1.6, 2.6)]
f = s.west; [f.put(vent(), f.u_of(-3.53, y), 18.9) for y in (-40.6, -36.2, -31.9)]
b.note("Houses of the substation: doors and louvres guessed (only one wide grey opening is seen), walls toward the street never photographed")

if __name__ == "__main__": b.save(budget=(9000, 1500, 300), check="--check" in sys.argv)
