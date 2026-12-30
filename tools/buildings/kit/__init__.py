"""Building kit: see docs/buildings/KIT.md. `from kit import *` gives a modeller everything needed."""
from .mesh import ALL, COARSE, FAR, FINE, MID, MAT, ROOM_USE, Part
from .shapes import P, Profile, boolean, box_profile, solid_box, solid_cylinder, solid_prism
from .openings import LOZENGE, Casement, Curtain, Door, Fan, Fixed, Leaf, Louver, Niche, Opening, Panel, Sash, Solid, Void, Window, sector
from .classical import polygon, spiral
from . import fittings, roofscape, site
from .roofs import TILE_U, TILE_V, Roof, offset_ring, stage
from .walls import Facade, Walls
from .survey import Survey, emory_outline, footprint, ground_height, main_angle
from .building import Building
