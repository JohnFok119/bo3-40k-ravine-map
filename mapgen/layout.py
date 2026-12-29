"""Every size, position and colour of the map. 1 unit = 1 inch. x is east, y is north, z is up.

A room is a list of floor outlines ("cells"). Walls are not listed: build_map.py puts one along every cell edge that no
other cell touches, and a step, cliff or lintel where two touching cells differ in height. To move a wall, move a corner.
"""
from dataclasses import dataclass
from math import cos, pi, sin

NAME = 'zm_ravine'
WALL = 64          # thickness of walls and floors
RAVINE_TOP = 1800  # height of the ravine walls
DEEP = -1500       # floor of the pit bottom, dark arena, hall and boss room
PLAYER = 72        # standing height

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
    has_floor: bool = True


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


# --- 1 to 3, the ravine ---------------------------------------------------------------------------------------------
# Each stage is 1200 long and 1200 wide (it was 600; Johnny found it far too narrow); stage 2 runs north-east. Between two
# stages is a gap 480 wide with two bends (a Z), so a corner always hides most of one stage from the other.
LANDING = rect(-600, 0, 600, 1200)
GAP_A = (rect(-560, 1200, -80, 1440), rect(-560, 1440, 400, 1920), ((400, 1440), (860, 1700), (520, 2040), (400, 1920)))
WRECKAGE = ((1340, 1220), (2188, 2068), (1340, 2916), (492, 2068))
GAP_B = (((2160, 2096), (2300, 2236), (1960, 2576), (1820, 2436)),
         ((2300, 2236), (2460, 2236), (2460, 2716), (2100, 2716), (1960, 2576)),
         rect(2460, 2236, 3160, 2716), rect(2680, 2716, 3160, 2916))
CLIFF = rect(2640, 2916, 3840, 4116)

# --- 4, the pit -----------------------------------------------------------------------------------------------------
# 900 across with cut corners, so four of its walls are flat and 600 long.
PIT_X, PIT_Y, PIT_HALF, PIT_SIDE = 3240, 4630, 450, 300
PIT = tuple((PIT_X+x, PIT_Y+y) for x, y in (
    (-PIT_SIDE, -PIT_HALF), (PIT_SIDE, -PIT_HALF), (PIT_HALF, -PIT_SIDE), (PIT_HALF, PIT_SIDE),
    (PIT_SIDE, PIT_HALF), (-PIT_SIDE, PIT_HALF), (-PIT_HALF, PIT_SIDE), (-PIT_HALF, -PIT_SIDE)))
PIT_LIP = rect(PIT_X-PIT_SIDE, 4116, PIT_X+PIT_SIDE, PIT_Y-PIT_HALF)  # the cliff edge itself
RAMP_WIDTH = 160
RAMP_RUNS = 6      # sloped stretches, one per long wall; the way in at the top is a flat ledge

# --- 5 to 7 ---------------------------------------------------------------------------------------------------------
# One straight line east from the pit: MID is its y, and each room starts where the last one ends.
MID = PIT_Y
FLIP_X = PIT_X+PIT_HALF
FLIP = rect(FLIP_X, MID-120, FLIP_X+200, MID+120)  # an open doorway that stands in for the flip until ravine-C3
ARENA_X = FLIP_X+200
ARENA = rect(ARENA_X, MID-1000, ARENA_X+2000, MID+1000)
HALL_X = ARENA_X+2100
HALL_DOOR = rect(HALL_X-100, MID-80, HALL_X, MID+80)
HALL = rect(HALL_X, MID-160, HALL_X+1800, MID+160)
BOSS_X, BOSS_RADIUS = HALL_X+1900+1200, 1200
BOSS_DOOR = rect(HALL_X+1800, MID-80, HALL_X+1900, MID+80)
BOSS = ring(BOSS_X, MID, BOSS_RADIUS, 16)

CELLS = [
    Cell('landing', LANDING, 0, RAVINE_TOP),
    *(Cell('landing', c, 0, RAVINE_TOP) for c in GAP_A),
    Cell('wreckage', WRECKAGE, 0, RAVINE_TOP),
    *(Cell('wreckage', c, 0, RAVINE_TOP) for c in GAP_B),
    Cell('cliff', CLIFF, 0, RAVINE_TOP),
    Cell('cliff', PIT_LIP, 0, RAVINE_TOP),
    Cell('pit', PIT, DEEP, RAVINE_TOP),
    Cell('pit', FLIP, DEEP, DEEP+240, roof=True),
    Cell('arena', ARENA, DEEP, DEEP+600),
    Cell('hall', HALL_DOOR, DEEP, DEEP+240, roof=True),
    Cell('hall', HALL, DEEP, DEEP+1200),
    Cell('boss', BOSS_DOOR, DEEP, DEEP+240, roof=True),
    Cell('boss', BOSS, DEEP, DEEP+1600),
]

TITLES = {'landing': '1 Landing zone', 'wreckage': '2 Wreckage', 'cliff': '3 Cliff edge', 'pit': '4 Pit',
          'arena': '5 Dark arena', 'hall': '6 Library hall', 'boss': '7 Boss room'}


def pit_ramp():
    """A ledge along the south wall, then six runs clockwise (west, north, east, south, west, north) to the bottom."""
    w, h, s = RAMP_WIDTH, PIT_HALF, PIT_SIDE
    inner = s-w*(2**.5-1)  # half the length of a long side, measured on the inner rim
    drop = -DEEP/RAMP_RUNS
    slopes, path = [], []

    def turned(quarter, points):  # quarter turns clockwise from the south wall
        for _ in range(quarter % 4):
            points = [(y, -x, z) for x, y, z in points]
        return tuple((PIT_X+x, PIT_Y+y, z) for x, y, z in points)

    def corner(quarter, z):  # flat, from the west end of this wall round the cut corner to the next wall
        k = h-w
        parts = [((-inner, -h), (-inner, -k), (-s, -h)), ((-s, -h), (-inner, -k), (-k, -inner), (-h, -s)),
                 ((-h, -s), (-k, -inner), (-h, -inner))]
        for part in parts:
            slopes.append(Slope('pit', turned(quarter, [(x, y, z) for x, y in part])))

    run = [(-inner, -h), (inner, -h), (inner, -h+w), (-inner, -h+w)]
    slopes.append(Slope('pit', turned(0, [(x, y, 0) for x, y in run])))
    corner(3, 0)  # the ledge's other end
    path.append(turned(0, [(0, -h+w/2, 0)])[0])
    z = 0
    for i in range(RAMP_RUNS+1):
        if i:
            low = z-drop
            slopes.append(Slope('pit', turned(i, [(x, y, low if x < 0 else z) for x, y in run])))
            path.append(turned(i, [(inner, -h+w/2, z)])[0])
            path.append(turned(i, [(-inner, -h+w/2, low)])[0])
            z = low
        if i < RAMP_RUNS:  # the last run ends on the floor
            corner(i, z)
        path.append(turned(i, [(-(h+s-w)/2-20, -(h+s-w)/2-20, z)])[0])
    return slopes, path


SLOPES, RAMP_PATH = pit_ramp()


def posts(name, x, y, width, turn, z=0, height=200):
    """Two posts and a beam: a barrier that stands open. The opening runs along x before turning."""
    a = turn*pi/180
    side = width/2-12
    return [Block(f'{name}, left post', 'barrier', (x-side*cos(a), y-side*sin(a), z), (24, 24, height), turn),
            Block(f'{name}, right post', 'barrier', (x+side*cos(a), y+side*sin(a), z), (24, 24, height), turn),
            Block(f'{name}, beam', 'barrier', (x, y, z+height), (width, 24, 24), turn)]


PERK, WALL_GUN, BOX = (56, 40, 96), (72, 12, 40), (96, 40, 40)
HALL_PERKS = ('Juggernog', 'Speed Cola', 'Double Tap', 'Quick Revive', 'Stamin-Up', 'Mule Kick', 'Deadshot')
_south, _north = MID-160, MID+160  # hall walls

BLOCKS = [
    *posts('Barrier A', -320, 1320, 480, 0),
    *posts('Barrier B', 2060, 2336, 480, 135),
    *posts('Pit gate', PIT_X, PIT_Y-482, 600, 0),  # spans the whole cliff edge
    *posts('Hall door', HALL_X-50, MID, 160, 90, DEEP),
    *posts('Boss door', HALL_X+1850, MID, 160, 90, DEEP),
    Block('Wall gun 1', 'shop', (-594, 500, 40), WALL_GUN, 90), Block('Wall gun 2', 'shop', (594, 700, 40), WALL_GUN, 90),
    Block('Quick Revive', 'perk', (-576, 850, 0), PERK, 90),
    Block('Juggernog', 'perk', (930, 2478, 0), PERK, 45),
    Block('Magic box, stage 2', 'shop', (1750, 1658, 0), BOX, 45),
    Block('Speed Cola', 'perk', (2664, 3516, 0), PERK, 90), Block('Magic box, stage 3', 'shop', (3816, 3616, 0), BOX, 90),
    Block('Teleporter, landing zone', 'teleporter', (0, 90, 0), (128, 128, 4)),
    Block('Teleporter, dark arena', 'teleporter', (HALL_X-220, MID+250, DEEP), (128, 128, 4)),
    *(Block(f'{perk}, hall', 'perk', (HALL_X+160+i*200, _north-20, DEEP), PERK) for i, perk in enumerate(HALL_PERKS)),
    Block('Pack-a-Punch', 'pap', (HALL_X+1590, _north-24, DEEP), (96, 48, 80)),
    Block('Ammo refill', 'shop', (HALL_X+1590, _south+24, DEEP), (72, 48, 40)),
    *(Block(f'Crystal {side} {i+1}', 'crystal', (HALL_X+60+i*200, y, DEEP), (24, 24, 88), 45)
      for i in range(9) for side, y in (('north', _north-18), ('south', _south+18))),
    # The giant winged statue faces the door from the far side of the boss room.
    Block('Statue, foot', 'statue', (BOSS_X+850, MID, DEEP), (320, 480, 120)),
    Block('Statue, body', 'statue', (BOSS_X+870, MID, DEEP+120), (200, 260, 620)),
    Block('Statue, head', 'statue', (BOSS_X+840, MID, DEEP+740), (150, 130, 150)),
    Block('Statue, left wing', 'statue', (BOSS_X+960, MID+290, DEEP+420), (60, 420, 520)),
    Block('Statue, right wing', 'statue', (BOSS_X+960, MID-290, DEEP+420), (60, 420, 520)),
    Block('Statue, sword', 'statue', (BOSS_X+730, MID, DEEP+620), (40, 760, 50)),
    Block('Ready circle, boss door', 'carving', (HALL_X+1710, MID, DEEP), (120, 120, 2)),
]
# The round floor carving: rings of (radius, height). Low enough to walk over.
CARVING = (BOSS_X-370, MID, DEEP), ((400, 2), (260, 4), (120, 6))

START = [(-150+100*i, 260+90*j, 0) for j in range(2) for i in range(4)]  # up to 8 places, facing north
START_ANGLE = 90

# Where the developer jump puts a player: x, y, z and the way they look.
JUMPS = {'landing': (0, 260, 0, 90), 'wreckage': (820, 1910, 0, 45), 'cliff': (2920, 3010, 0, 90),
         'pit': (PIT_X, PIT_Y-370, 0, 90), 'arena': (ARENA_X+80, MID, DEEP, 0), 'hall': (HALL_X+70, MID, DEEP, 0),
         'boss': (BOSS_X-1090, MID, DEEP, 0)}

# The filmed walk, landing zone to boss room.
WALK = [(-200, 700, 0), (-320, 1150, 0), (-320, 1680, 0), (400, 1680, 0), (690, 1870, 0), (1340, 2068, 0),
        (1850, 2126, 0), (1990, 2266, 0), (2220, 2476, 0), (2920, 2476, 0), (2920, 2970, 0), (PIT_X, 3570, 0),
        (PIT_X, PIT_Y-530, 0), *RAMP_PATH, (PIT_X, MID, DEEP), (FLIP_X+30, MID, DEEP), (ARENA_X+400, MID, DEEP),
        (ARENA_X+1000, MID+550, DEEP), (ARENA_X+1700, MID, DEEP), (HALL_X+80, MID, DEEP), (HALL_X+900, MID, DEEP),
        (HALL_X+1730, MID, DEEP), (BOSS_X-1070, MID, DEEP), (BOSS_X-370, MID, DEEP), (BOSS_X+430, MID, DEEP)]

VIEWS = [
    View('landing', (420, 60, 170), (-320, 1200, 80)),
    View('wreckage', (680, 1900, 170), (1990, 2270, 80)),
    View('cliff', (2780, 2970, 190), (PIT_X, 4116, 20)),
    View('pit', (PIT_X, PIT_Y-420, 330), (PIT_X, PIT_Y+150, -500)),
    View('pit-bottom', (PIT_X-320, MID-250, DEEP+100), (PIT_X+380, MID+70, DEEP+330)),
    View('arena', (ARENA_X+90, MID-900, DEEP+240), (ARENA_X+1830, MID+350, DEEP+60)),
    View('hall', (HALL_X+30, MID, DEEP+90), (HALL_X+1800, MID, DEEP+170)),
    View('boss', (BOSS_X-1150, MID, DEEP+160), (BOSS_X+830, MID, DEEP+420)),
]
# Looking straight down on everything.
TOP_VIEW = (4820, 2780, 9200)
