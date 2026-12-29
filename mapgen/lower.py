"""Areas 6 and 7: the library hall, the stairs down, and the boss room. Players walk west.
Shapes come from the film, see "What the film shows" in tasks/ravine/ARCHITECTURE.md; H1 to B8 below are its lines."""
from math import cos, hypot, pi, sin

from parts import (ARENA_X, BOSS_FLOOR, DEEP, GATE_Y, HALL_X, Block, Cell, Light, Probe, Rock, Shape, Slope, Thing, View, crystal, limb, lump,
                   posts, rect, ring)

WEST, EAST = HALL_X
SOUTH, NORTH = GATE_Y

# --- the library hall -----------------------------------------------------------------------------------------------
HALF = 320                  # H1: from the middle of the hall to its walls
HALL_TOP = DEEP+1400
BAYS = 10                   # H2: bookcase and pillar, repeated along both walls
BAY = (EAST-WEST)/BAYS
CASE = 36                   # H3: how far the bookcases stand out from the wall
PILLAR = 44, 62             # H2: width, and how far it stands out
TABLE = 116, 50, 34         # H4: along the hall, across, high
TABLE_Y = HALF-PILLAR[1]-TABLE[1]/2-4
DOOR_Y = 200                # H6: half the width of the boss door
DOOR_TOP = DEEP+1200
MACHINE_BAYS = (1, 3, 5, 7)  # ours: here a perk machine stands where the table would be, on both sides

# --- the boss room --------------------------------------------------------------------------------------------------
BOSS_RADIUS = 1200
BOSS_X = -BOSS_RADIUS       # its middle
STATUE_X = BOSS_X-560       # B3: the middle of the step it sits on
PLATE = 325                 # B2: radius of the round carving at the door
PILLARS = [(BOSS_X+r*cos(a*pi/180), r*sin(a*pi/180), a) for r, a in  # B4: round the middle, open towards the door
           ((860, 48), (860, -48), (800, 88), (800, -88), (900, 126), (900, -126))]
PILLAR_SIZE, PILLAR_HIGH = 130, 560

BOSS = ring(BOSS_X, 0, BOSS_RADIUS, 16)
CELLS = [
    Cell('hall', rect(EAST, SOUTH, ARENA_X[0], NORTH), DEEP, DEEP+240, roof=True),
    Cell('hall', rect(WEST, -HALF, EAST, HALF), DEEP, HALL_TOP, roof=True),
    Cell('boss', rect(0, -DOOR_Y, WEST, DOOR_Y), BOSS_FLOOR, DOOR_TOP, roof=True),  # the stairs, a plain ramp for now
    Cell('boss', BOSS, BOSS_FLOOR, BOSS_FLOOR+1600, roof=True),
]
SLOPES = [Slope('polished', ((0, -DOOR_Y, BOSS_FLOOR), (WEST, -DOOR_Y, DEEP), (WEST, DOOR_Y, DEEP), (0, DOOR_Y, BOSS_FLOOR)))]


def box(paint, x0, x1, y0, y1, low, high):
    return Rock(paint, rect(min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)), low, high)


def bay_middle(i):
    return EAST-BAY*(i+.5)


def bookcase(x, side):
    """H3: a dark back full of spines, upright boards and shelves, closer together where players can see them well."""
    wall, face = side*HALF, side*(HALF-CASE)
    half = (BAY-PILLAR[0])/2
    yield box('books', x-half, x+half, wall, face, DEEP, HALL_TOP)
    for dx in (-half+4, 0, half-4):
        yield box('shelf', x+dx-4, x+dx+4, face, face-side*8, DEEP, HALL_TOP)
    for z in (*range(8, 600, 66), *range(700, 1400, 140)):
        yield box('shelf', x-half, x+half, face, face-side*6, DEEP+z, DEEP+z+6)


def pillar(x, side, z=DEEP, top=HALL_TOP):
    """H2: a rough block as its foot, a narrow shaft, a long hanging carving and an oval boss like an eye."""
    wall, half = side*HALF, PILLAR[0]/2
    out = side*(HALF-PILLAR[1])
    yield box('pillar', x-half-12, x+half+12, wall, out-side*10, z, z+104)
    yield box('pillar', x-half, x+half, wall, out, z+104, top)
    for dx in (-half+4, half-4):  # raised edges the full height
        yield box('pillar', x+dx-4, x+dx+4, out, out-side*6, z+104, top)
    yield Shape('stone', tuple((x+dx, out-side*dy, z+h) for dx, h in ((0, 250), (-15, 300), (15, 300), (-13, 430), (13, 430))
                               for dy in (0, 9)))
    yield limb('stone', (x, out-side*1, z+480), (x, out-side*16, z+480), 24, 10, corners=8)


def table(x, side, seed):
    """H4 and H5: a low stone table with books and a crystal on it."""
    y = side*TABLE_Y
    w, d, high = TABLE
    yield box('pillar', x-w/2, x+w/2, y-d/2, y+d/2, DEEP+high-8, DEEP+high)
    yield box('pillar', x-w/2+8, x+w/2-8, y-d/2+6, y+d/2-6, DEEP, DEEP+high-8)
    yield crystal(x, y, DEEP+high, 96, 13, seed)
    for i, (dx, dy, size) in enumerate(((18, 9, 30), (-19, -8, 24), (24, -14, 16))):
        yield crystal(x+dx, y+dy, DEEP+high, size, 5, seed+i)
    for i in range(4):  # stacks of books
        dx, dy = (-46, -30, 36, 47)[i], (8, -12, 10, -9)[(i+seed) % 4]
        yield box('books' if (i+seed) % 3 else 'carving', x+dx-7, x+dx+7, y+dy-9, y+dy+9, DEEP+high, DEEP+high+6+5*((i*7+seed) % 4))


def fallen_books():
    """A4: a slope of fallen books to the right of whoever comes in. North is on the right."""
    for i in range(16):
        x, y = EAST-14-(i*37 % 92), 92+(i*53 % 170)
        high = 10+(y-92)*.36*(1-(EAST-x)/130)+(i*5 % 9)
        yield lump(('books', 'shelf', 'carving')[i % 3], (x, y, DEEP+high/2), (22, 19, high/2+4), f'heap {i}', 8)


def door_leaf(side, slid=0.0):
    """H6: one leaf of the boss door, slid open by this many units. Teeth along the seam, curved bands with points."""
    shift = side*slid
    y0, y1 = side*2+shift, side*DOOR_Y+shift
    x0, x1 = WEST-44, WEST-14           # east face is x1; the hall is east of it
    out = [box('pillar', x0, x1, y0, y1, DEEP, DOOR_TOP)]
    for k in range(12):                 # the toothed seam
        z = DEEP+20+k*98+(49 if side > 0 else 0)
        if z+44 < DOOR_TOP:
            out.append(Shape('pillar', tuple((x, y, h) for x in (x0+4, x1-4) for y, h in
                                             ((y0, z), (y0, z+44), (y0-side*14, z+22)))))
    for k in range(4):                  # curved bands: low in the middle, rising to a point past the edge
        z = DEEP+170+k*290
        bends = [(0, 0), (.45, 10), (.8, 34), (1.0, 62)]
        for (a, za), (b, zb) in zip(bends, bends[1:]):
            ya, yb = y0+(y1-y0)*a, y0+(y1-y0)*b
            out.append(Shape('stone', tuple((x, y, h+dz) for x in (x1, x1+7) for y, h in ((ya, z+za), (yb, z+zb))
                                            for dz in (0, 30))))
        out.append(Shape('stone', tuple((x, y, h) for x in (x1, x1+9) for y, h in
                                        ((y1-side*34, z+30), (y1-side*34, z+96), (y1+side*18, z+70)))))
    return tuple(out)


def hall():
    for side in (1, -1):
        for i in range(BAYS):
            yield from bookcase(bay_middle(i), side)
            if i not in MACHINE_BAYS:
                yield from table(bay_middle(i), side, i+(20 if side < 0 else 0))
        for i in range(1, BAYS):
            yield from pillar(EAST-BAY*i, side)
    yield from fallen_books()
    (x, y), r = READY
    for i, (share, paint) in enumerate(((1, 'carving'), (.9, 'polished'), (.5, 'carving'), (.42, 'polished'))):
        yield Rock(paint, ring(x, y, r*share, 24), DEEP, DEEP+1+i)


READY = (WEST+150, 0), 110                               # the circle before the boss door: middle, radius
AMMO = bay_middle(8), -TABLE_Y+TABLE[1]/2+16

# Where the shops stand: x, y, z and the way the machine is turned; 0 stands against the north wall, 180 against the south one.
_BACK = HALF-CASE-26
_NAMES = ('Juggernog', 'Speed Cola', 'Double Tap', 'Quick Revive', 'Stamin-Up', 'Mule Kick', 'Deadshot', 'Pack-a-Punch')
PERK_SPOTS = {name: (bay_middle(MACHINE_BAYS[i//2]), (1-2*(i % 2))*_BACK, DEEP, 180*(i % 2)) for i, name in enumerate(_NAMES)}


# --- the statue and its room ------------------------------------------------------------------------------------------


def plates(x, y, radius, z=BOSS_FLOOR, teeth=0):
    """B2: flat rings lying in each other, low enough to walk over."""
    for i, (share, paint) in enumerate(((1, 'pillar'), (.9, 'polished'), (.72, 'pillar'), (.66, 'polished'), (.36, 'pillar'),
                                        (.28, 'polished'))):
        yield Rock(paint, ring(x, y, radius*share, 24), z, z+1+i)
    for i in range(teeth):
        a = 2*pi*i/teeth
        yield limb('pillar', (x+radius*.94*cos(a), y+radius*.94*sin(a), z+1), (x+radius*1.1*cos(a), y+radius*1.1*sin(a), z+1),
                   9, 5, .25, 4)


def figure(x, y, angle, z):
    """B5: a horned demon that clings to a pillar and reaches towards the middle of the room."""
    cx, cy = -cos(angle*pi/180), -sin(angle*pi/180)     # towards the middle
    at = lambda out, aside, up: (x+cx*out-cy*aside, y+cy*out+cx*aside, z+up)
    edge = PILLAR_SIZE/2
    yield lump('stone', at(edge+12, 0, 40), (44, 44, 62), f'body {angle}')
    yield lump('stone', at(edge+50, 0, 104), (32, 32, 30), f'head {angle}')
    yield limb('stone', at(edge+62, 0, 92), at(edge+104, 0, 72), 18, 9)             # jaw
    for s in (-1, 1):
        yield limb('stone', at(edge+46, s*20, 122), at(edge+34, s*56, 150), 10, 7)  # horn, up and round
        yield limb('stone', at(edge+34, s*56, 150), at(edge+66, s*70, 176), 7, 1.5)
        yield limb('stone', at(edge+4, s*38, 6), at(edge+16, s*52, -58), 17, 9)     # legs on the stone
    yield limb('stone', at(edge+20, 34, 70), at(edge+84, 58, 40), 15, 10)           # one arm reaching out
    yield limb('stone', at(edge+84, 58, 40), at(edge+150, 48, 58), 10, 7)
    for k in (-1, 0, 1):
        yield limb('stone', at(edge+148, 48+k*6, 58), at(edge+182, 48+k*17, 46), 4, 1)
    yield limb('stone', at(edge+10, -36, 70), at(edge-4, -62, 112), 15, 9)          # the other holds the pillar


def free_pillar(x, y, angle):
    """B4: square, flat on top, carries nothing."""
    s = PILLAR_SIZE/2
    a = angle*pi/180
    outline = lambda r: tuple((round(x+u*cos(a)-v*sin(a), 3), round(y+u*sin(a)+v*cos(a), 3))
                              for u, v in ((-r, -r), (r, -r), (r, r), (-r, r)))
    yield Rock('pillar', outline(s), BOSS_FLOOR, BOSS_FLOOR+PILLAR_HIGH)
    yield Rock('ruin', outline(s+14), BOSS_FLOOR, BOSS_FLOOR+26)


def statue():
    """B3: a crouching winged figure with a bird's skull for a head, on a heap with a giant skull, a long sword over its head."""
    at = lambda out, aside, up: (STATUE_X+out, aside, BOSS_FLOOR+up)    # out: towards the door; aside: north, the viewer's right
    part = lambda a, b, ra, rb, flat=1.0, n=6: limb('stone', at(*a), at(*b), ra, rb, flat, n)
    heap = lambda p, size, seed: lump('stone', at(*p), size, seed)
    for i, r in enumerate((430, 390)):                                  # the low round step
        yield Rock('pillar', ring(STATUE_X, 0, r, 24), BOSS_FLOOR, BOSS_FLOOR+10*(i+1))
    for i, (p, size) in enumerate((((-60, 0, 110), (190, 210, 130)), ((40, 170, 70), (120, 120, 80)), ((30, -180, 70), (130, 110, 78)),
                                   ((-120, 150, 90), (120, 110, 100)), ((-130, -140, 90), (120, 120, 100)))):
        yield heap(p, size, f'heap {i}')
    # the giant skull in front of the heap
    yield heap((170, 0, 124), (92, 88, 82), 'skull')
    yield part((214, 0, 96), (272, 0, 66), 58, 34)
    yield part((196, 0, 44), (268, 0, 30), 46, 26, .5)
    for s in (-1, 1):
        yield part((226, s*36, 146), (262, s*46, 134), 17, 8)           # brow
        yield part((160, s*70, 166), (150, s*150, 226), 22, 12)         # horns, bent
        yield part((150, s*150, 226), (196, s*182, 280), 12, 2)
        for k in range(3):
            yield part((240+k*13, s*(26-k*6), 62), (242+k*14, s*(27-k*6), 34), 6, 1.5, 1, 4)
    # crouching legs, body, neck and head
    for s in (-1, 1):
        yield part((-30, s*70, 320), (110, s*168, 372), 66, 44)
        yield part((110, s*168, 372), (40, s*176, 210), 42, 26)
        yield part((40, s*176, 210), (116, s*184, 186), 24, 12, .6)
        for k in (-1, 0, 1):
            yield part((108, s*(184+k*12), 188), (152, s*(186+k*26), 168), 9, 2, 1, 4)
    yield part((-50, 0, 300), (-6, 0, 440), 92, 82)
    yield part((-6, 0, 440), (30, 0, 600), 88, 128, .85)
    yield part((30, 0, 600), (104, 0, 706), 66, 46)
    yield heap((124, 0, 742), (74, 54, 54), 'head')
    yield part((160, 0, 742), (264, 0, 700), 44, 16)                    # the beak, hooked at its end
    yield part((258, 0, 706), (276, 0, 642), 17, 2)
    yield part((150, 0, 706), (224, 0, 652), 26, 8, .5)
    for k in range(5):                                                  # crest
        yield part((104-k*22, 0, 782-k*16), (62-k*34, 0, 868-k*30), 13, 2, .5, 4)
    # north arm up with the sword, south arm reaching down
    yield part((26, 118, 634), (70, 236, 700), 50, 34)
    yield part((70, 236, 700), (92, 196, 828), 32, 22)
    yield heap((94, 190, 846), (28, 30, 28), 'fist')
    yield part((26, -118, 630), (88, -226, 500), 50, 34)
    yield part((88, -226, 500), (196, -206, 392), 32, 20)
    for k in (-1, 0, 1):
        yield part((192, -206+k*13, 394), (246, -204+k*30, 344), 10, 2, 1, 4)
    # the sword: hilt up on the left, blade down to the right, the guard with its eye in between
    line = lambda t: (100, -430+t*1040, 1100-t*425)
    yield part(line(0), line(.42), 15, 13)
    yield part(line(.42), line(.86), 11, 9, 4.2, 6)     # its broad side to the door
    yield part(line(.86), line(1), 9, .5, 4.2, 6)
    gy, gz = line(.42)[1:]
    size = hypot(1040, 425)
    dy, dz = 425/size, 1040/size                                        # across the sword
    for s in (-1, 1):
        yield part((100, gy, gz), (100, gy+s*dy*128, gz+s*dz*128), 24, 3, .6, 6)
        yield part((100, gy+26, gz-10), (100, gy+26+s*dy*92, gz-10+s*dz*92), 15, 2, .6, 6)
    yield limb('crystal', at(116, gy, gz), at(130, gy, gz), 17, 9, corners=8)
    # wings: an arm of stone and long feathers hanging from it
    for s in (-1, 1):
        edge = [(-70, s*96, 610), (-120, s*330, 900), (-140, s*560, 960), (-150, s*800, 850)]
        for (a, b), (ra, rb) in zip(zip(edge, edge[1:]), ((40, 30), (30, 22), (22, 8))):
            yield part(a, b, ra, rb)
        for k in range(9):
            t = k/8*2.999
            i = int(t)
            a, b = edge[i], edge[i+1]
            here = [p+(q-p)*(t-i) for p, q in zip(a, b)]
            long = 360+110*sin(pi*k/8)
            yield part(here, (here[0]-20, here[1]+s*(18+k*7), here[2]-long), 9, 1.5, 6.4, 6)


def boss_room():
    yield from plates(-PLATE-16, 0, PLATE)
    for x, y, angle in PILLARS:
        yield from free_pillar(x, y, angle)
        yield from figure(x, y, angle, BOSS_FLOOR+170)
    x, y, angle = PILLARS[2]
    yield from plates(x-110*cos(angle*pi/180)-120, y-190, 150, teeth=20)
    for i, (dx, dy) in enumerate(((330, 330), (330, -330), (120, 520), (120, -520))):   # B6
        cx, cy = STATUE_X+dx, dy
        yield crystal(cx, cy, BOSS_FLOOR, 104, 14, i)
        yield crystal(cx+20, cy+8, BOSS_FLOOR, 34, 7, i+1)
        yield crystal(cx-16, cy+15, BOSS_FLOOR, 26, 6, i+2)


ALL = [*hall(), *boss_room(), *statue()]
ROCKS = [s for s in ALL if isinstance(s, Rock)]
SHAPES = [s for s in ALL if isinstance(s, Shape)]
# Read by scripts/zm/ravine/hall.gsc. script_int: how far a leaf slides to open.
THINGS = [
    *(Thing({'classname': 'script_brushmodel', 'targetname': 'boss_door', 'script_int': side*DOOR_Y, 'DYNAMICPATH': 1,
             'spawnflags': 1}, door_leaf(side)) for side in (1, -1)),
    Thing({'classname': 'script_struct', 'targetname': 'ready_circle', 'origin': (*READY[0], DEEP), 'radius': READY[1]}),
    Thing({'classname': 'trigger_use', 'targetname': 'ravine_ammo'},
          (box('trigger', AMMO[0]-44, AMMO[0]+44, AMMO[1]-30, AMMO[1]+44, DEEP, DEEP+80),)),
    # Zombies stay out of the hall: a wall only they feel, in the library gate.
    Thing({'classname': 'script_brushmodel', 'targetname': 'hall_ai_clip', 'spawnflags': 1},
          (box('clip_ai', EAST+22, EAST+38, SOUTH, NORTH, DEEP, DEEP+240),)),
]
BLOCKS = [
    *posts('Library gate', EAST+50, 0, 160, 90, DEEP),
    Block('Ammo refill', 'shop', (*AMMO, DEEP), (60, 24, 30)),
]
CARVING = None
VIOLET, TEAL = (.56, .50, .95), (.40, .95, .92)
LIGHTS = [
    *(Light((bay_middle(i), side*(TABLE_Y-34), DEEP+92), 420, 14.5, TEAL) for side in (1, -1) for i in range(BAYS)
      if i not in MACHINE_BAYS),
    *(Light((x, 150, DEEP+1050), 1300, 17, VIOLET) for x in (EAST-200, EAST-900, WEST+260)),   # H7: from high up on one side
    Light((WEST/2, 0, DEEP+500), 1000, 15.5, VIOLET),
    Light((STATUE_X-200, 0, BOSS_FLOOR+1250), 1700, 17.5, VIOLET),                                # B8: behind the statue
    Light((-60, 0, BOSS_FLOOR+420), 900, 16, VIOLET),
    *(Light((STATUE_X+dx+30, dy*.94, BOSS_FLOOR+80), 460, 14.5, TEAL) for dx, dy in ((330, 330), (330, -330), (120, 520), (120, -520))),
]
PROBES = [*(Probe((x, 0, DEEP+130), 700) for x in (EAST-250, EAST-900, WEST+250)), Probe((WEST/2, 0, DEEP+60), 500),
          Probe((BOSS_X+500, 0, BOSS_FLOOR+180), 1300), Probe((BOSS_X-100, 760, BOSS_FLOOR+180), 1000)]
JUMPS = {'hall': (EAST-130, 0, DEEP, 180), 'boss': (-110, 0, BOSS_FLOOR, 180)}
WALK = [(EAST+50, 0, DEEP), (EAST-900, 0, DEEP), (WEST+20, 0, DEEP), (-20, 0, BOSS_FLOOR), (-PLATE-16, 0, BOSS_FLOOR+6),
        (BOSS_X-60, 0, BOSS_FLOOR)]
VIEWS = [
    View('hall', (EAST-30, 0, DEEP+110), (WEST, 0, DEEP+330)),
    View('hall-bay', (EAST-560, -150, DEEP+70), (EAST-900, HALF, DEEP+190)),
    View('boss-door', (WEST+330, 0, DEEP+80), (STATUE_X, 0, BOSS_FLOOR+560)),
    View('boss', (-30, 0, BOSS_FLOOR+130), (STATUE_X, 0, BOSS_FLOOR+470)),
    View('boss-side', (BOSS_X+250, -760, BOSS_FLOOR+120), (BOSS_X-100, 700, BOSS_FLOOR+260)),
]
