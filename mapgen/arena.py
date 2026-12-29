"""Area 5, the dark arena under the ravine: ruins of clearings joined by wide paths, with broken masonry between them.

The film shows only this place's floor (line A1 of "What the film shows" in ARCHITECTURE.md); the ruins are ours and borrow the
masonry, pillars and carved figures of the rooms next door.

CLEARINGS and PATHS are also the map the scripts use to find the way to a soul box, so every path must be walkable in a
straight line from the middle of one clearing to the middle of the next.

The walls are made from those two with a fixed seed, so a moved clearing reshapes the ruins and every build is the same: a field
says how far each spot is into the mass between the open places, and square blocks of masonry fill it. """
import math
from random import Random

from parts import ARENA_TOP, ARENA_X, ARENA_Y, CRACK_Y, DEEP, GATE_Y, Block, Cell, Probe, Rock, Shape, View, limb, lump, rect

CELLS = [Cell('arena', rect(ARENA_X[0], ARENA_Y[0], ARENA_X[1], ARENA_Y[1]), DEEP, ARENA_TOP, roof=True)]
SLOPES = []
# Name: middle of the clearing. 'entrance' is just inside the drop, 'gate' just before the library, the others may hold a box.
CLEARINGS = {'entrance': (5980, -25), 'c1': (5500, 1180), 'c2': (5320, -1280), 'c3': (4720, 40), 'c4': (4300, 1520),
             'c5': (4250, -1330), 'c6': (3780, 620), 'c7': (2980, 1380), 'c8': (3150, -1180), 'gate': (2820, 0)}
PATHS = [('entrance', 'c1'), ('entrance', 'c2'), ('entrance', 'c3'), ('c1', 'c4'), ('c1', 'c3'), ('c2', 'c5'), ('c2', 'c3'),
         ('c3', 'c6'), ('c4', 'c7'), ('c5', 'c3'), ('c5', 'c8'), ('c6', 'c7'), ('c6', 'c8'), ('c7', 'gate'), ('c8', 'gate')]

SEED = 40
# Usual distance from the middle of a clearing to its rock. Different sizes so no two feel alike.
ROOM = {'entrance': 420, 'gate': 425, 'c1': 450, 'c2': 470, 'c3': 510, 'c4': 400, 'c5': 420, 'c6': 405, 'c7': 440, 'c8': 485}
# Never rock this close: a little more than the 350 and the 200 wide that are promised, to leave room for simplifying.
CLEAR, LANE = 376, 126
STONE = 125         # the ruins are laid out in squares of this size
BROKEN = 190, 560   # how high the broken walls stand; the lowest is still too high to climb
LARGEST = 4         # squares in the longest straight piece of one height
# --- where the mass is ----------------------------------------------------------------------------------------------


def noise(salt, scale):
    """Smooth random bumps between -1 and 1, about scale units apart."""
    rng = Random(f'{SEED}/{salt}')
    table = [rng.uniform(-1, 1) for _ in range(4096)]

    def at(x, y):
        i, j = math.floor(x/scale), math.floor(y/scale)
        u, v = (t*t*(3-2*t) for t in (x/scale-i, y/scale-j))
        a, b, c, d = (table[((i+di)*73+(j+dj)*179) % len(table)] for dj in (0, 1) for di in (0, 1))
        return (a+(b-a)*u)*(1-v)+(c+(d-c)*u)*v
    return at


def chamber(name):
    """The usual distance to the rock in each direction: a lopsided round with a few lobes."""
    rng = Random(f'{SEED}/{name}')
    waves = [(n, rng.uniform(size/2, size), rng.uniform(0, math.tau)) for n, size in ((2, .15), (3, .12), (5, .07))]

    def radius(angle):
        r = ROOM.get(name, 450)*(1+sum(size*math.cos(n*angle+turn) for n, size, turn in waves))
        return min(max(r, 390), 550)
    return radius


def along(point, a, b):
    """How far along the line from a to b the point is, how far to its side, and how far from the line's nearest spot."""
    size = math.dist(a, b)
    dx, dy = (b[0]-a[0])/size, (b[1]-a[1])/size
    s = (point[0]-a[0])*dx+(point[1]-a[1])*dy
    side = (point[1]-a[1])*dx-(point[0]-a[0])*dy
    near = min(max(s, 0), size)
    return s, side, math.hypot(s-near, side)


def passage(a, b):
    """Distance into the rock beside one path. Each side swells and narrows on its own, 250 to 380 wide together."""
    rng = Random(f'{SEED}/{a}-{b}')
    sides = [(rng.uniform(380, 700), rng.uniform(0, math.tau)) for _ in range(2)]

    def beyond(point):
        s, side, away = along(point, CLEARINGS[a], CLEARINGS[b])
        length, turn = sides[side > 0]
        return away-(158+32*math.sin(math.tau*s/length+turn))
    return beyond


def promised(x, y):
    """Below zero where nothing may stand: the clearings, the paths and the two doorways."""
    (ex, _), (gx, _) = CLEARINGS['entrance'], CLEARINGS['gate']
    doors = min(max(ex-x, y-CRACK_Y[1]-20, CRACK_Y[0]-20-y), max(x-gx, y-GATE_Y[1]-50, GATE_Y[0]-50-y))
    return min(doors, min(math.hypot(x-cx, y-cy) for cx, cy in CLEARINGS.values())-CLEAR,
               min(along((x, y), CLEARINGS[a], CLEARINGS[b])[2] for a, b in PATHS)-LANE)


def cave():
    """A field over the floor: above zero is mass, below zero is open."""
    rooms = [(CLEARINGS[name], chamber(name)) for name in CLEARINGS]
    ways = [passage(a, b) for a, b in PATHS]
    lumps, grain, rim = noise('lumps', 260), noise('grain', 95), noise('rim', 340)

    def field(x, y):
        room = min(math.hypot(x-cx, y-cy)-radius(math.atan2(y-cy, x-cx)) for (cx, cy), radius in rooms)
        shape = min(room, min(way((x, y)) for way in ways))+34*lumps(x, y)+16*grain(x, y)
        # A skin of rock stays in front of the square outer walls, so they are never seen.
        wall = min(x-ARENA_X[0], ARENA_X[1]-x, y-ARENA_Y[0], ARENA_Y[1]-y)
        shape = max(shape, 100+60*rim(x, y)-wall)
        return min(shape, promised(x, y))
    return field


# --- from the field to masonry --------------------------------------------------------------------------------------


def cross(o, a, b):
    """Above zero when o, a, b turn left."""
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def width(points):
    """The narrowest a convex outline gets."""
    return min(max(cross(a, b, p) for p in points)/math.dist(a, b) for a, b in zip(points, points[1:]+points[:1]))


ACROSS, UP = (ARENA_X[1]-ARENA_X[0])//STONE, (ARENA_Y[1]-ARENA_Y[0])//STONE


def corner(i, j):
    return ARENA_X[0]+i*STONE, ARENA_Y[0]+j*STONE


def free(x0, y0, x1, y1, step=25):
    """Whether a block here keeps out of every clearing, path and doorway."""
    nx, ny = max(1, math.ceil((x1-x0)/step)), max(1, math.ceil((y1-y0)/step))
    return all(promised(x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny) >= 0 for i in range(nx+1) for j in range(ny+1))


def squares(field):
    """The squares that hold masonry."""
    out = set()
    for i in range(ACROSS):
        for j in range(UP):
            x, y = corner(i, j)
            edge = i in (0, ACROSS-1) or j in (0, UP-1)
            if (edge or field(x+STONE/2, y+STONE/2) > 0) and free(x, y, x+STONE, y+STONE):
                out.add((i, j))
    return out


def reached(full):
    """Every open square that can be walked to from the entrance."""
    seen, todo = set(), [(ACROSS-3, UP//2-1)]
    while todo:
        i, j = todo.pop()
        if (i, j) in seen or (i, j) in full or not (0 <= i < ACROSS and 0 <= j < UP):
            continue
        seen.add((i, j))
        todo += [(i+1, j), (i-1, j), (i, j+1), (i, j-1)]
    return seen


def pockets(full):
    """A side pocket for the soul box of each clearing: two by two squares taken out of the masonry, with a broken piece of wall
    in the middle of its mouth, so there is a way round it on both sides. Returns the box spots and those pieces."""
    spots, walls = {}, []
    sides = {(1, 0): ((2, 0), (2, 1)), (-1, 0): ((-1, 0), (-1, 1)), (0, 1): ((0, 2), (1, 2)), (0, -1): ((0, -1), (1, -1))}
    open_ground = reached(full)
    for name, middle in CLEARINGS.items():
        if name in ('entrance', 'gate'):
            continue
        best = None
        for i in range(1, ACROSS-2):
            for j in range(1, UP-2):
                x, y = corner(i+1, j+1)
                away = math.dist((x, y), middle)
                mine = {(i, j), (i+1, j), (i, j+1), (i+1, j+1)}
                if away > 760 or not mine <= full or min(CLEARINGS, key=lambda c: math.dist((x, y), CLEARINGS[c])) != name:
                    continue
                for way, mouth in sides.items():
                    if not all((i+a, j+b) in open_ground for a, b in mouth):
                        continue
                    shut = sum((i+a, j+b) in full for other, cells in sides.items() if other != way for a, b in cells)
                    score = shut*200-away
                    if best is None or score > best[0]:
                        best = score, (i, j), way, mine
        if best is None:
            raise ValueError(f'No room for a pocket beside {name}')
        _, (i, j), (wx, wy), mine = best
        full -= mine
        open_ground |= mine
        x, y = corner(i+1, j+1)
        spots[name] = (x-wx*(STONE-34), y-wy*(STONE-34), round(math.degrees(math.atan2(wy, wx))))
        cx, cy = x+wx*(STONE-22), y+wy*(STONE-22)
        half = (20, 48) if wx else (48, 20)
        walls.append(Rock('ruin', rect(cx-half[0], cy-half[1], cx+half[0], cy+half[1]), DEEP, DEEP+130))
    return spots, walls


def masonry(full):
    """Joins the squares into long straight pieces, each with a height of its own. Those at the outer wall reach the roof."""
    rng, left, out = Random(f'{SEED}/masonry'), set(full), []
    for i, j in sorted(full):
        if (i, j) not in left:
            continue
        a = b = 1
        grow = [0, 1] if rng.random() < .5 else [1, 0]
        for way in grow:
            while max(a, b) < LARGEST:
                more = {(i+a, j+k) for k in range(b)} if way == 0 else {(i+k, j+b) for k in range(a)}
                if not more <= left:
                    break
                a, b = (a+1, b) if way == 0 else (a, b+1)
        piece = {(i+k, j+m) for k in range(a) for m in range(b)}
        left -= piece
        outer = any(k in (0, ACROSS-1) or m in (0, UP-1) for k, m in piece)
        high = ARENA_TOP if outer else DEEP+round(rng.triangular(*BROKEN, BROKEN[0]+110))
        (x0, y0), (x1, y1) = corner(i, j), corner(i+a, j+b)
        out.append((Rock('ruin', rect(x0, y0, x1, y1), DEEP, high), outer))
    return out


def pilasters(pieces, full, open_ground):
    """H2 and B4: pillars half sunk into the walls, all broken off at different heights, about one every other square."""
    rng, out = Random(f'{SEED}/pillars'), []
    for i, j in sorted(full):
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (i+di, j+dj) not in open_ground or (i+j) % 2 or rng.random() < .25:
                continue
            x, y = corner(i, j)
            x, y = x+STONE/2+di*STONE/2, y+STONE/2+dj*STONE/2
            size = (22, 26) if dj else (26, 22)
            if not free(x-size[0]-9, y-size[1]-9, x+size[0]+9, y+size[1]+9):
                continue
            high = DEEP+rng.uniform(240, 700)
            corners = [(x+a*size[0], y+b*size[1]) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            slope = rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4)
            out.append(Shape('pillar', tuple((u, v, DEEP) for u, v in corners)
                             + tuple((u, v, high+slope[0]*(u-x)+slope[1]*(v-y)) for u, v in corners)))
            out.append(Shape('pillar', tuple((x+a*(size[0]+8), y+b*(size[1]+8), z) for a in (-1, 1) for b in (-1, 1)
                                             for z in (DEEP, DEEP+70))))
    return out


# --- the roof and what has fallen from it ---------------------------------------------------------------------------


def ceiling():
    """A mesh of hanging rock: about 600 high over the paths, up to 1250 over the clearings. Returns its corners and triangles."""
    rng, bumps = Random(f'{SEED}/roof'), noise('roof', 300)
    rooms = [(CLEARINGS[name], chamber(name)) for name in CLEARINGS]
    across, up = 11, 12
    dx, dy = (ARENA_X[1]-ARENA_X[0])/across, (ARENA_Y[1]-ARENA_Y[0])/up

    def height(x, y):
        into = max(1-math.hypot(x-cx, y-cy)/(radius(math.atan2(y-cy, x-cx))+120) for (cx, cy), radius in rooms)
        high = 620+560*min(max(into*1.8, 0), 1)+90*bumps(x, y)+rng.uniform(-50, 50)
        return DEEP+round(min(max(high, 500), 1270))

    rows = []
    for j in range(up+1):
        steps = [0, *(i+.5 for i in range(across)), across] if j % 2 else range(across+1)
        row = []
        for i in steps:
            x, y = ARENA_X[0]+i*dx, ARENA_Y[0]+j*dy
            if 0 < i < across:
                x += rng.uniform(-70, 70)
            if 0 < j < up:
                y += rng.uniform(-70, 70)
            row.append((round(x), round(y), height(x, y)))
        rows.append(row)
    mesh = []
    for low, high in zip(rows, rows[1:]):
        i = j = 0
        while i < len(low)-1 or j < len(high)-1:
            if j == len(high)-1 or (i < len(low)-1 and low[i+1][0] < high[j+1][0]):
                mesh.append((low[i], low[i+1], high[j]))
                i += 1
            else:
                mesh.append((low[i], high[j+1], high[j]))
                j += 1
    return mesh


def rubble(full, open_ground, count=34):
    """Broken blocks, and pieces of pillar lying down, at the foot of the walls; none in a path or a clearing."""
    rng = Random(f'{SEED}/rubble')
    spots = [(i, j, di, dj) for i, j in sorted(open_ground) for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)) if (i+di, j+dj) in full]
    rng.shuffle(spots)
    out, used = [], []
    for i, j, di, dj in spots:
        x, y = corner(i, j)
        x += STONE/2+di*rng.uniform(20, 45)+dj*rng.uniform(-40, 40)
        y += STONE/2+dj*rng.uniform(20, 45)+di*rng.uniform(-40, 40)
        long = rng.uniform(24, 46)
        if (any(math.dist((x, y), other) < 260 for other in used) or any(math.dist((x, y), s[:2]) < 300 for s in BOX_SPOTS.values())
                or not free(x-long, y-long, x+long, y+long)):
            continue
        used.append((x, y))
        if len(used) % 3:
            out.append(lump('ruin', (x, y, DEEP+8), (long, long*.8, rng.uniform(22, 48)), f'{SEED}/{len(used)}', 9))
        else:
            turn = rng.uniform(0, math.tau)
            u, v = long*math.cos(turn), long*math.sin(turn)
            out.append(limb('pillar', (x-u, y-v, DEEP+14), (x+u, y+v, DEEP+16), 20, 20, corners=8))
        if len(used) == count:
            break
    return out


def carve():
    """All the straight solids of the ruins, the free-form ones, and the mesh its roof was made from."""
    field, mesh = cave(), ceiling()
    full = squares(field)
    spots, walls = pockets(full)
    open_ground = reached(full)
    full |= {(i, j) for i in range(ACROSS) for j in range(UP)}-open_ground     # nobody can get there, so no hollow places
    BOX_SPOTS.update(spots)
    pieces = masonry(full)
    hanging = [Rock('ruin', tuple(p[:2] for p in trio), tuple(p[2] for p in trio), ARENA_TOP) for trio in mesh
               if width([p[:2] for p in trio]) >= 16]
    return ([rock for rock, _ in pieces]+walls+hanging,
            pilasters(pieces, full, open_ground)+rubble(full, open_ground), mesh)


BOX_SPOTS = {}      # where the soul box of each clearing stands: x, y and the way it faces
ROCKS, SHAPES, MESH = carve()


def spot(name, towards=None, step=0, up=0):
    """A point in a clearing, step units from its middle towards another one."""
    (x, y), (tx, ty) = CLEARINGS[name], CLEARINGS[towards or name]
    size = math.dist((x, y), (tx, ty)) or 1
    return round(x+(tx-x)*step/size), round(y+(ty-y)*step/size), DEEP+up


BLOCKS = [Block('Teleporter, dark arena', 'teleporter', (ARENA_X[0]+260, 270, DEEP), (128, 128, 4))]
PROBES = [Probe((x, y, DEEP+110), 900) for x, y in CLEARINGS.values()]
LIGHTS = []         # none: light comes from eyes, blood, full boxes and gunfire only
JUMPS = {'arena': (*CLEARINGS['entrance'], DEEP, 180)}
WALK = [(*CLEARINGS[c], DEEP) for c in ('entrance', 'c1', 'c4', 'c7', 'c6', 'c3', 'c2', 'c5', 'c8', 'gate')]
VIEWS = [View('arena', spot('c3', 'c6', -330, 150), spot('c6', up=90)),
         View('arena-2', spot('entrance', 'c3', -260, 130), spot('c1', 'entrance', 500, 110)),
         View('arena-3', spot('c8', 'c5', -300, 140), spot('gate', 'c8', 300, 100))]
