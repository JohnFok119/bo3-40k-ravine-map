"""What every area file shares: the building blocks, the few numbers two areas must agree on, and the colours.

1 unit = 1 inch. x is east, y is north, z is up. Players go east through the ravine and come back west underneath it.
A room is a list of floor outlines ("cells"). Walls are not listed: build_map.py puts one along every cell edge that no other
cell touches, and a step, cliff or lintel where two touching cells differ in height. To move a wall, move a corner.
"""
from dataclasses import dataclass
from math import cos, pi, sin, sqrt, tau
from random import Random

NAME = 'zm_ravine'
WALL = 64          # thickness of walls and floors
PLAYER = 72        # standing height

# --- where the areas meet. Change one of these only together with everybody who works on a neighbouring area. ---
RAVINE_TOP = 640            # how high the unseen walls of the ravine go, and the drop's earth walls; above is only Ricky's rock
ROCK_TOP = 10560            # the highest his rock gets
EDGE_X = 6400               # the cliff edge: the ravine ends and the drop begins, floor height 0
EDGE_Y = (-205, 155)        # south and north side of the ravine there, so the mouth of the drop is 360 wide
CRACK_Y = (-145, 95)        # inside, the drop is 240 wide: in the game a player could not jump across 300
DEEP = -1800                # the drop's last ledge, the floor of the dark arena and the library hall: 4 runs of 450
ARENA_X = (2400, 6400)      # west and east wall of the dark arena; it lies under the ravine
ARENA_Y = (-2000, 2000)
ARENA_TOP = -250            # highest its roof may be; the ravine floor above needs the rest
GATE_Y = (-80, 80)          # the library gate, a doorway 240 high in the arena's west wall
HALL_X = (500, 2300)
BOSS_FLOOR = DEEP-300       # stairs lead down to it

# Flat paint, one colour per area, then one per kind of marker. Red, green, blue from 0 to 1.
COLOURS = {
    'landing': (.42, .42, .42), 'wreckage': (.50, .40, .28), 'cliff': (.52, .50, .22), 'pit': (.24, .40, .22),
    'arena': (.20, .30, .50), 'hall': (.34, .24, .48), 'boss': (.46, .20, .20),
    'perk': (.85, .10, .55), 'pap': (.95, .80, .10), 'shop': (.10, .75, .20),
    'teleporter': (.15, .45, 1), 'crystal': (.10, .90, .85), 'statue': (.08, .08, .10), 'carving': (.80, .75, .65),
}

# The game only lets players run on a wall whose material is a real one, so the wall marked 'grip' and no other. Any wall that
# is to be run on needs such a paint; every other paint has no surface type.
SURFACES = {'grip': 'rock'}

# Real materials: the Mod Tools' own, copied under our name with our tint. Name: (file in texture_assets, material, tint,
# size of one tile in units). The copy has no surface type, so nobody can wall-run on it; SURFACES may give it one.
STONES = {
    'earth': ('t7_dirt.gdt', 't7_dirt_rocky_01', (.62, .50, .34), 256),                     # walls of the drop
    'grip': ('t7_rock.gdt', 't7_rock_sand_crumbled_large', (1.25, 1.05, .70), 200),           # wall-run strips: lighter, coarser
    'slab': ('t7_stone.gdt', 't7_stone_flagstone_floor', (.36, .40, .48), 900),             # floor of the dark arena
    'ruin': ('t7_concrete.gdt', 't7_concrete_wall_blocks_wet', (.40, .42, .52), 256),       # masonry
    'pillar': ('t7_concrete.gdt', 't7_concrete_wall_weathered_01_wet', (.52, .55, .66), 256),
    'polished': ('t7_stone.gdt', 't7_stone_granite_cracked_dark_smooth', (.9, .9, 1.1), 512),  # floors of hall and boss room
    'books': ('t7_wood.gdt', 't7_wood_burned', (1.6, 1.3, 1.1), 200),                       # reads as rows of dark spines
    'shelf': ('t7_wood.gdt', 't7_wood_worn_dark_oak', (.30, .26, .28), 128),
    'stone': ('t7_stone.gdt', 't7_stone_travertine', (.34, .34, .42), 512),                 # the statue and the figures
    'barrier': ('t7_metal.gdt', 't7_metal_panel_rust_brown', (.9, .8, .75), 256),           # gates and what the players buy open
}
# The light of the closed rooms: no sun, and an eye that does not get used to the dark, or black would turn grey.
# ev is the brightness the picture is set for: higher is darker. Johnny tunes the darkness here.
DEEP_LIGHT = {'enablesun': 0, 'stops': -12, 'ev': 8, 'evmin': 8, 'evmax': 8, 'evcmp': 0}
HALL_EV = 7     # the same number for the library hall and the boss room
# The same for the drop, one number per run from the top, on the way from the moonlit ravine (about 6) to the black arena.
DROP_EV = 6.3, 6.7, 7.1, 7.5
# And how much of Ricky's haze is left in each run: it glows, so it has to go for the dark to come. None in the arena.
DROP_HAZE = .5, .25, .1, .03
# What each area's own floor, walls and roof are made of; an area that is not named keeps its flat colour.
# Ricky's rock (tools/rock.py) is what players see of the ravine. Under it lie his ground and walls nobody sees.
FLOOR_OF = {**dict.fromkeys(('landing', 'wreckage', 'cliff'), 'cut_dust'), 'pit': 'earth', 'arena': 'slab', 'hall': 'polished', 'boss': 'polished'}
WALL_OF = {**dict.fromkeys(('landing', 'wreckage', 'cliff'), 'clip'), 'pit': 'earth', 'arena': 'ruin', 'hall': 'ruin', 'boss': 'ruin'}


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
class Shape:
    """Any solid that bulges outward everywhere, given by its corners in any order."""
    area: str             # its paint
    points: tuple         # (x, y, z)


@dataclass(frozen=True)
class Strip:
    """A patch of a straight wall along x that players can run on. y is the face of that wall."""
    y: float
    x: tuple
    z: tuple


@dataclass(frozen=True)
class Light:
    """A lamp baked into the map. The grey map needs some in the closed rooms; the arena loses its own once it is dark."""
    at: tuple
    radius: float = 1400
    stops: float = 18     # brightness, each step doubles it
    colour: tuple = (1, .95, .85)


@dataclass(frozen=True)
class Probe:
    """A spot whose surroundings are used for soft light and reflections nearby. A closed room without one borrows the sky's."""
    at: tuple
    radius: float = 1000


@dataclass(frozen=True)
class Thing:
    """Something the game's scripts work with: its keys as in Radiant (a place under 'origin' as (x, y, z)) and the solids it is
    made of, if any. The area of each solid is its paint, or the name of a stock material such as 'trigger' or 'clip'."""
    keys: dict
    solids: tuple = ()    # of Rock and Shape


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


# --- building with Shapes -------------------------------------------------------------------------------------------


def across(a, b):
    """Two directions at right angles to the line from a to b and to each other; the first one is level."""
    dx, dy, dz = (q-p for p, q in zip(a, b))
    size = sqrt(dx*dx+dy*dy+dz*dz)
    flat = sqrt(dx*dx+dy*dy)
    u = (-dy/flat, dx/flat, 0) if flat > .01*size else (1, 0, 0)
    v = tuple((dy*u[2]-dz*u[1], dz*u[0]-dx*u[2], dx*u[1]-dy*u[0])[i]/size for i in range(3))
    return u, v


def limb(paint, a, b, thick_a, thick_b, flat=1.0, corners=6):
    """A beam from a to b, thick_a and thick_b in radius at its ends. flat below 1 makes it a blade."""
    u, v = across(a, b)
    points = []
    for (x, y, z), r in ((a, thick_a), (b, thick_b)):
        for i in range(corners):
            c, s = r*cos(tau*i/corners), r*flat*sin(tau*i/corners)
            points.append((x+c*u[0]+s*v[0], y+c*u[1]+s*v[1], z+c*u[2]+s*v[2]))
    return Shape(paint, tuple(points))


def lump(paint, middle, size, seed, corners=11):
    """A rough boulder that fits in an ellipsoid of these three radii."""
    rng, points = Random(f'{seed}'), []
    for i in range(corners):  # spread evenly over a ball, then shaken a little
        z = 1-2*(i+.5)/corners
        turn, r = i*2.39996+rng.uniform(-.3, .3), sqrt(1-z*z)
        push = rng.uniform(.85, 1)
        points.append(tuple(m+s*push*k for m, s, k in zip(middle, size, (r*cos(turn), r*sin(turn), z))))
    return Shape(paint, tuple(points))


def crystal(x, y, z, height, radius, turn=0.0):
    """Upright, six-sided, pointed at both ends."""
    ring_at = lambda h: [(x+radius*cos(turn+tau*i/6), y+radius*sin(turn+tau*i/6), z+h) for i in range(6)]
    return Shape('crystal', ((x, y, z), *ring_at(height*.22), *ring_at(height*.62), (x, y, z+height)))
