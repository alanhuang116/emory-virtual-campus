"""Cart bridge of the golf course over the creek at the south edge of the map, way 224161121. s along the deck from its south-west end, o to the left; the model comes from cart() in _footbridges.py.

MEASURED in the lidar of 2018: the axis (1 to 1.2 m beside the line of the map), width, height with its camber, no rail. SEEN on the aerial of 2021: beige-grey boards with two lengthwise tracks,
pale concrete pads at both ends. GUESSED: steel beams, timber kerbs, abutments. The slab between this bridge and cart bridge 3 belongs to this model, for the drawn ground has only its edges."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _footbridges import *

LINE, S_, Z_, W = [(-269.51, -442.30), (-260.12, -424.87)], [0, 1.2, 3.2, 6.2, 10.2, 14.2, 18.2, 19.8], [-17.27, -17.235, -17.175, -17.12, -17.10, -17.135, -17.21, -17.28], 1.5


PAD = [(-270.70, -441.36), (-268.06, -442.78), (-268.10, -444.3), (-267.95, -448.65), (-272.55, -451.05), (-273.18, -450.47), (-275.70, -448.86), (-275.80, -447.7), (-276.0, -446.4), (-272.35, -440.95)]   # the slab between this bridge and cart bridge 3


def build(): b = cart("drive-1-bridge", "Cart bridge 1", LINE, S_, Z_, W); pad(b, PAD, -17.262); return b


if __name__ == "__main__": build().save(budget=(4000, 1000, 300), check="--check" in sys.argv)
