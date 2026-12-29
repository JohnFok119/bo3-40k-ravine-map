"""Areas 1 to 3, the ravine: the room players move in, at the sizes of Ricky's "The Cut" (map/ravine/terrain.py). What they see is
his rock, put round it by tools/rock.py."""
from math import sin

from parts import EDGE_X, EDGE_Y, RAVINE_TOP, Block, Cell, View, posts

UNITS = 40  # per metre
# Ricky's table: metres along the canyon, metres wide.
PROFILE = ((0, 10), (6, 14), (21, 14), (37, 10), (52, 10), (69, 8), (87, 8), (105, 16), (117, 16), (133, 10), (146, 12),
           (155, 12), (160, 9))
SWAY = .89               # metres the middle line drifts to each side
STAGE_STARTS = {'landing': 0, 'wreckage': 45, 'cliff': 87}  # metres; the pinch (69 to 87) ends stage 2


def bank(m, side):
    """y of the canyon wall at m metres along; side 1 is north, -1 south."""
    for (a, wide_a), (b, wide_b) in zip(PROFILE, PROFILE[1:]):
        if a <= m <= b:
            half = (wide_a+(wide_b-wide_a)*(m-a)/(b-a))/2
            return round((side*half-SWAY*sin(m/12))*UNITS)
    raise ValueError(m)


assert (160*UNITS, bank(160, -1), bank(160, 1)) == (EDGE_X, *EDGE_Y)
_STATIONS = sorted({m for m, _ in PROFILE} | set(STAGE_STARTS.values()) | {29, 61, 78, 96, 125})


def _cells():
    for a, b in zip(_STATIONS, _STATIONS[1:]):
        area = [name for name, start in STAGE_STARTS.items() if start <= a][-1]
        yield Cell(area, ((a*UNITS, bank(a, -1)), (b*UNITS, bank(b, -1)), (b*UNITS, bank(b, 1)), (a*UNITS, bank(a, 1))),
                   0, RAVINE_TOP)


def middle(m):
    return (bank(m, 1)+bank(m, -1))/2


CELLS = list(_cells())
BLOCKS = [
    *(part for name, m in (('Barrier A', 45), ('Barrier B', 87), ('Pit gate', 159))
      for part in posts(name, m*UNITS, middle(m), bank(m, 1)-bank(m, -1), 90)),
    Block('Teleporter, landing zone', 'teleporter', (120, 0, 0), (128, 128, 4)),
]
START = [(300+90*j, -170+100*i, 0) for j in range(2) for i in range(4)]  # up to 8 places, facing east
START_ANGLE = 0
# Where the developer jump puts a player: x, y, z and the way they look.
JUMPS = {'landing': (300, 0, 0, 0), 'wreckage': (45*UNITS+100, middle(47), 0, 0), 'cliff': (87*UNITS+100, middle(89), 0, 0)}
WALK = [(m*UNITS, round(middle(m)), 0) for m in (*range(12, 156, 8), 158)]
VIEWS = [
    View('landing', (90, 0, 90), (45*UNITS, 0, 260)),
    View('wreckage', (45*UNITS+60, middle(46), 90), (87*UNITS, middle(87), 260)),
    View('cliff', (87*UNITS+60, middle(88), 90), (EDGE_X, 0, 260)),
]
TOP_VIEW = (EDGE_X/2, 0, 8000)  # looking straight down on the ravine
