"""Cart bridge of the golf course over the creek at the south edge of the map, way 224161222. s along the deck from its north end, o to the left; the model comes from cart() in _footbridges.py.

MEASURED in the lidar of 2018: the axis (1 to 1.2 m beside the line of the map), width, height with its camber, no rail. SEEN on the aerial of 2021: beige-grey boards with two lengthwise tracks,
pale concrete pads at both ends. GUESSED: steel beams, timber kerbs, abutments."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE, S_, Z_, W = [(-213.99, -433.34), (-215.47, -446.38)], [0, 1.7, 4.7, 6.7, 8.7, 11.7, 13.1], [-16.66, -16.60, -16.555, -16.545, -16.56, -16.605, -16.67], 1.4


def build(): return cart("drive-2-bridge", "Cart bridge 2", LINE, S_, Z_, W)


if __name__ == "__main__": build().save(budget=(4000, 1000, 300), check="--check" in sys.argv)
