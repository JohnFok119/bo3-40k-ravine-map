"""Every size, position and colour of the map. 1 unit = 1 inch. x is east, y is north, z is up.

A room is a list of floor outlines ("cells"). Walls are not listed: build_map.py puts one along every cell edge that no
other cell touches, and a step, cliff or lintel where two touching cells differ in height. To move a wall, move a corner.
"""
from dataclasses import dataclass
from math import atan2, cos, degrees, hypot, pi, sin

NAME = 'zm_ravine'
WALL = 64          # thickness of walls and floors
RAVINE_TOP = 4800  # height of the ravine walls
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
# One straight canyon running east, after Ricky's "The Cut" (branch feat/the-cut-ravine, map/ravine/terrain.py). PROFILE is
# his table: metres along the canyon, metres wide. The scale is ours: 1.5 times as long and 2.5 times as wide as his 40
# units per metre, because Johnny found 600 wide far too narrow and Ricky's canyon is 320 to 640.
ALONG, ACROSS = 60, 100  # units per metre of the table
PROFILE = ((0, 10), (6, 14), (21, 14), (37, 10), (52, 10), (69, 8), (87, 8), (105, 16), (117, 16), (133, 10), (146, 12),
           (155, 12), (160, 9))
SWAY = .89               # metres the middle line drifts to each side
STAGE_STARTS = {'landing': 0, 'wreckage': 45, 'cliff': 87}  # metres; the pinch (69 to 87) ends stage 2
RAVINE_END = 160*ALONG


def bank(m, side):
    """y of the canyon wall at m metres along; side 1 is north, -1 south."""
    for (a, wide_a), (b, wide_b) in zip(PROFILE, PROFILE[1:]):
        if a <= m <= b:
            half = (wide_a+(wide_b-wide_a)*(m-a)/(b-a))/2
            return round((side*half-SWAY*sin(m/12))*ACROSS)
    raise ValueError(m)


_STATIONS = sorted({m for m, _ in PROFILE} | set(STAGE_STARTS.values()) | {29, 61, 78, 96, 125})


def ravine_cells():
    for a, b in zip(_STATIONS, _STATIONS[1:]):
        area = [name for name, start in STAGE_STARTS.items() if start <= a][-1]
        yield Cell(area, ((a*ALONG, bank(a, -1)), (b*ALONG, bank(b, -1)), (b*ALONG, bank(b, 1)), (a*ALONG, bank(a, 1))),
                   0, RAVINE_TOP)


def on_wall(name, colour, m, side, size, z=0):
    """A block with its back against the canyon wall."""
    a, b = max(s for s in _STATIONS if s <= m), min(s for s in _STATIONS if s > m)
    run, rise = (b-a)*ALONG, bank(b, side)-bank(a, side)
    y = bank(a, side)+rise*(m-a)/(b-a)
    length = hypot(run, rise)
    back = side*(size[1]/2-2)
    return Block(name, colour, (m*ALONG+back*rise/length, y-back*run/length, z), size, degrees(atan2(rise, run)))


def middle(m):
    return (bank(m, 1)+bank(m, -1))/2


# --- 4, the pit -----------------------------------------------------------------------------------------------------
# 900 across with cut corners, so four of its walls are flat and 600 long.
PIT_HALF, PIT_SIDE = 450, 300
PIT_X, PIT_Y = RAVINE_END+64+PIT_HALF, 0
PIT = tuple((PIT_X+x, PIT_Y+y) for x, y in (
    (-PIT_SIDE, -PIT_HALF), (PIT_SIDE, -PIT_HALF), (PIT_HALF, -PIT_SIDE), (PIT_HALF, PIT_SIDE),
    (PIT_SIDE, PIT_HALF), (-PIT_SIDE, PIT_HALF), (-PIT_HALF, PIT_SIDE), (-PIT_HALF, -PIT_SIDE)))
PIT_LIP = rect(RAVINE_END, PIT_Y-PIT_SIDE, PIT_X-PIT_HALF, PIT_Y+PIT_SIDE)  # the cliff edge itself
RAMP_WIDTH = 160
RAMP_RUNS = 7      # sloped stretches, one per long wall; the way in at the top is a flat ledge

# --- 5 to 7 ---------------------------------------------------------------------------------------------------------
# The same straight line goes on east: MID is its y, and each room starts where the last one ends.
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
    *ravine_cells(),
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
    """A ledge along the west wall, then seven runs clockwise, starting with the north wall and ending on the south one."""
    w, h, s = RAMP_WIDTH, PIT_HALF, PIT_SIDE
    inner = s-w*(2**.5-1)  # half the length of a long side, measured on the inner rim
    drop = -DEEP/RAMP_RUNS
    slopes, path = [], []

    def turned(quarter, points):  # quarter turns clockwise from the west wall; points are given for the south wall
        for _ in range((quarter+1) % 4):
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
    *(part for name, m in (('Barrier A', 45), ('Barrier B', 87))
      for part in posts(name, m*ALONG, middle(m), bank(m, 1)-bank(m, -1), 90)),
    *posts('Pit gate', RAVINE_END+32, PIT_Y, 2*PIT_SIDE, 90),  # spans the whole cliff edge
    *posts('Hall door', HALL_X-50, MID, 160, 90, DEEP),
    *posts('Boss door', HALL_X+1850, MID, 160, 90, DEEP),
    on_wall('Wall gun 1', 'shop', 14, 1, WALL_GUN, 40), on_wall('Wall gun 2', 'shop', 25, -1, WALL_GUN, 40),
    on_wall('Quick Revive', 'perk', 33, 1, PERK),
    on_wall('Juggernog', 'perk', 57, 1, PERK), on_wall('Magic box, stage 2', 'shop', 64, -1, BOX),
    on_wall('Speed Cola', 'perk', 111, -1, PERK), on_wall('Magic box, stage 3', 'shop', 129, 1, BOX),
    Block('Teleporter, landing zone', 'teleporter', (120, 0, 0), (128, 128, 4)),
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

START = [(300+90*j, -150+100*i, 0) for j in range(2) for i in range(4)]  # up to 8 places, facing east
START_ANGLE = 0

# Where the developer jump puts a player: x, y, z and the way they look.
JUMPS = {'landing': (300, 0, 0, 0), 'wreckage': (45*ALONG+120, middle(47), 0, 0), 'cliff': (87*ALONG+120, middle(89), 0, 0),
         'pit': (PIT_X-370, PIT_Y, 0, 0), 'arena': (ARENA_X+80, MID, DEEP, 0), 'hall': (HALL_X+70, MID, DEEP, 0),
         'boss': (BOSS_X-1090, MID, DEEP, 0)}

# The filmed walk, landing zone to boss room.
WALK = [*((m*ALONG, round(middle(m)), 0) for m in range(12, 160, 8)), (RAVINE_END-60, PIT_Y, 0), (RAVINE_END+20, PIT_Y, 0),
        *RAMP_PATH, (PIT_X, MID, DEEP), (FLIP_X+30, MID, DEEP), (ARENA_X+400, MID, DEEP),
        (ARENA_X+1000, MID+550, DEEP), (ARENA_X+1700, MID, DEEP), (HALL_X+80, MID, DEEP), (HALL_X+900, MID, DEEP),
        (HALL_X+1730, MID, DEEP), (BOSS_X-1070, MID, DEEP), (BOSS_X-370, MID, DEEP), (BOSS_X+430, MID, DEEP)]

VIEWS = [
    View('landing', (90, 0, 90), (45*ALONG, 0, 260)),
    View('wreckage', (45*ALONG+60, middle(46), 90), (87*ALONG, middle(87), 260)),
    View('cliff', (87*ALONG+60, middle(88), 90), (RAVINE_END, 0, 260)),
    View('pit', (PIT_X-420, PIT_Y, 330), (PIT_X+150, PIT_Y, -500)),
    View('pit-bottom', (PIT_X-250, MID+320, DEEP+100), (PIT_X+400, MID-60, DEEP+150)),
    View('arena', (ARENA_X+90, MID-900, DEEP+240), (ARENA_X+1830, MID+350, DEEP+60)),
    View('hall', (HALL_X+30, MID, DEEP+90), (HALL_X+1800, MID, DEEP+170)),
    View('boss', (BOSS_X-1150, MID, DEEP+160), (BOSS_X+830, MID, DEEP+420)),
]
# Looking straight down on everything.
TOP_VIEW = ((BOSS_X+BOSS_RADIUS)/2, MID, 15500)
