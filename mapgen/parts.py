"""What every area file shares: the building blocks, the few numbers two areas must agree on, and the colours.

1 unit = 1 inch. x is east, y is north, z is up. Players go east through the ravine and come back west underneath it.
A room is a list of floor outlines ("cells"). Walls are not listed: build_map.py puts one along every cell edge that no other
cell touches, and a step, cliff or lintel where two touching cells differ in height. To move a wall, move a corner.
"""
from dataclasses import dataclass
from math import cos, pi, sin

NAME = 'zm_ravine'
WALL = 64          # thickness of walls and floors
PLAYER = 72        # standing height

# --- where the areas meet. Change one of these only together with everybody who works on a neighbouring area. ---
RAVINE_TOP = 4800           # height of the grey ravine walls; Ricky's go up to about 9600
EDGE_X = 6400               # the cliff edge: the ravine ends and the drop begins, floor height 0
EDGE_Y = (-205, 155)        # south and north side of the ravine there, so the drop is 360 wide
DEEP = -1500                # floor of the drop's bottom, the dark arena and the library hall
ARENA_X = (2400, 6400)      # west and east wall of the dark arena; it lies under the ravine
ARENA_Y = (-2000, 2000)
ARENA_TOP = -900            # highest its roof may be; the ravine floor above needs the rest
GATE_Y = (-80, 80)          # the library gate, a doorway 240 high in the arena's west wall
HALL_X = (500, 2300)
BOSS_FLOOR = -1800          # lower than the hall, or the room would stick up through the ravine

# Flat paint, one colour per area, then one per kind of marker. Red, green, blue from 0 to 1.
COLOURS = {
    'landing': (.42, .42, .42), 'wreckage': (.50, .40, .28), 'cliff': (.52, .50, .22), 'pit': (.24, .40, .22),
    'arena': (.20, .30, .50), 'hall': (.34, .24, .48), 'boss': (.46, .20, .20),
    'barrier': (.95, .40, .05), 'perk': (.85, .10, .55), 'pap': (.95, .80, .10), 'shop': (.10, .75, .20),
    'teleporter': (.15, .45, 1), 'crystal': (.10, .90, .85), 'statue': (.08, .08, .10), 'carving': (.80, .75, .65),
}


@dataclass(frozen=True)
class Cell:
    area: str
    outline: tuple        # corners, counter-clockwise seen from above, bulging outward everywhere
    floor: float
    top: float            # how high its walls go
    roof: bool = False


@dataclass(frozen=True)
class Block:
    """A plain box that stands in for something built later. at is the middle of its underside."""
    name: str
    colour: str
    at: tuple
    size: tuple           # along x, along y, up; before turning
    turn: float = 0       # degrees, counter-clockwise


@dataclass(frozen=True)
class Slope:
    """A ramp: corners as in a cell, each with its own height."""
    area: str
    corners: tuple        # (x, y, z)
    thick: float = 24


@dataclass(frozen=True)
class Rock:
    """A solid standing upright: outline as in a cell, and a height below and above, one number or one per corner."""
    area: str
    outline: tuple
    low: object
    high: object


@dataclass(frozen=True)
class Light:
    """A lamp baked into the map. The grey map needs some in the closed rooms; the arena loses its own once it is dark."""
    at: tuple
    radius: float = 1400
    stops: float = 15     # brightness, each step doubles it
    colour: tuple = (1, .95, .85)


@dataclass(frozen=True)
class View:
    """Where the camera stands for a picture, and what it looks at."""
    name: str
    eye: tuple
    target: tuple


def rect(x0, y0, x1, y1):
    return ((x0, y0), (x1, y0), (x1, y1), (x0, y1))


def ring(x, y, radius, sides):
    """A round room. radius reaches the middle of each side, so the first and last sides are flat towards east and west."""
    r = radius/cos(pi/sides)
    return tuple((round(x+r*cos(pi*(2*i+1)/sides)), round(y+r*sin(pi*(2*i+1)/sides))) for i in range(sides))


def posts(name, x, y, width, turn, z=0, height=200):
    """Two posts and a beam: a barrier that stands open. The opening runs along x before turning."""
    a = turn*pi/180
    side = width/2-12
    return [Block(f'{name}, left post', 'barrier', (x-side*cos(a), y-side*sin(a), z), (24, 24, height), turn),
            Block(f'{name}, right post', 'barrier', (x+side*cos(a), y+side*sin(a), z), (24, 24, height), turn),
            Block(f'{name}, beam', 'barrier', (x, y, z+height), (width, 24, 24), turn)]


PERK, WALL_GUN, BOX = (56, 40, 96), (72, 12, 40), (96, 40, 40)
