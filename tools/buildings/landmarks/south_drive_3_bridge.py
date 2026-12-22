"""Cart bridge of the golf course over the creek at the south edge of the map, way 224161225. s along the deck from its south-west end, o to the left; the model comes from cart() in _footbridges.py.

MEASURED in the lidar of 2018: the axis (1 to 1.2 m beside the line of the map), width, height with its camber, no rail. SEEN on the aerial of 2021: beige-grey boards with two lengthwise tracks,
pale concrete pads at both ends. GUESSED: steel beams, timber kerbs, abutments."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE, S_, Z_, W = [(-285.63, -466.98), (-274.34, -449.51)], [0, 1.4, 3.4, 6.4, 10.4, 14.4, 18.4, 20.8], [-17.27, -17.205, -17.14, -17.095, -17.06, -17.08, -17.15, -17.25], 1.5


def build(): return cart("drive-3-bridge", "Cart bridge 3", LINE, S_, Z_, W)


if __name__ == "__main__": build().save(budget=(4000, 1000, 300), check="--check" in sys.argv)
