"""Shot 3: the drone lifts off from the clearing. STARTER: the drone is only a stand-in block. Replace it."""
from forest import *

FRAMES = 192      # 8 s at 24 fps
EXPOSURE = 1.0

def drone():
    """TODO: model the real drone from reference/wigand.jpg. Keep the origin at its centre.
    Real size: about 0.30 m from motor to motor on the diagonal, props 0.178 m across."""
    return cube(.24, .24, .06)

def build():
    build_set(); x, y, _ = CLEARING; g = gh(x, y)
    pad = cyl(.55, .02, 96); pad.data.materials.append(rubber); pad.location = (x, y, g + .05)
    d = drone(); d.name = 'DRONE'
    if not d.data.materials: d.data.materials.append(poly)
    d.location = (x, y, g + 1.45); d.rotation_euler = (.10, .05, .6)
    light('AREA', (x - 1.6, y + 1.9, g + 3.2), d.location, 60, (.6, .78, 1), .6)    # rim from behind
    light('AREA', (x + 2.4, y - 2.2, g + 3.0), d.location, 22, (.58, .74, 1), 1.0)  # soft key
    for src, aim, w in [((x - 2.5, y + 9), (x - .8, y + 1), 12000), ((x + 1.5, y + 10), (x + .6, y + 2.5), 14000)]:
        shaft(src, aim, w)
    camera((x + .75, y - 1.5, g + 1.85), (x - .05, y + .1, g + 1.38), 32, focus=d.location)
