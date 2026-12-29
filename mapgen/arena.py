"""Area 5, the dark arena under the ravine: a grey cave of clearings joined by wide paths, with solid rock between them.

CLEARINGS and PATHS are also the map the scripts use to turn blood towards a soul box, so every path must be walkable in a
straight line from the middle of one clearing to the middle of the next.

The rock is carved from those two with a fixed seed, so a moved clearing reshapes the cave and every build is the same:
a field says how far each spot is into the rock, its edge is traced, and the outline is cut into convex solids."""
import math
from random import Random

from parts import ARENA_TOP, ARENA_X, ARENA_Y, CRACK_Y, DEEP, GATE_Y, Block, Cell, Light, Rock, View, rect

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
GRID = 32           # how finely the edge of the rock is traced
ROUGH = 22          # how far a straightened wall may stray from the traced one


# --- where the rock is ----------------------------------------------------------------------------------------------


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


def cave():
    """A field over the floor: above zero is rock, below zero is open."""
    rooms = [(CLEARINGS[name], chamber(name)) for name in CLEARINGS]
    ways = [passage(a, b) for a, b in PATHS]
    lumps, grain, rim = noise('lumps', 260), noise('grain', 95), noise('rim', 340)
    (ex, _), (gx, _) = CLEARINGS['entrance'], CLEARINGS['gate']

    def field(x, y):
        room = min(math.hypot(x-cx, y-cy)-radius(math.atan2(y-cy, x-cx)) for (cx, cy), radius in rooms)
        shape = min(room, min(way((x, y)) for way in ways))+34*lumps(x, y)+16*grain(x, y)
        # A skin of rock stays in front of the square outer walls, so they are never seen.
        wall = min(x-ARENA_X[0], ARENA_X[1]-x, y-ARENA_Y[0], ARENA_Y[1]-y)
        shape = max(shape, 100+60*rim(x, y)-wall)
        # The two doorways cut through that skin, and nothing may close up the promised space.
        doors = min(max(ex-x, y-CRACK_Y[1]-20, CRACK_Y[0]-20-y), max(x-gx, y-GATE_Y[1]-50, GATE_Y[0]-50-y))
        core = min(min(math.hypot(x-cx, y-cy) for cx, cy in CLEARINGS.values())-CLEAR,
                   min(along((x, y), CLEARINGS[a], CLEARINGS[b])[2] for a, b in PATHS)-LANE)
        return min(shape, doors, core)
    return field


# --- from the field to convex solids --------------------------------------------------------------------------------


def trace(field):
    """Outlines of the rock, counter-clockwise, found square by square on a grid (marching squares)."""
    nx, ny = (ARENA_X[1]-ARENA_X[0])//GRID, (ARENA_Y[1]-ARENA_Y[0])//GRID
    value = {(i, j): field(ARENA_X[0]+i*GRID, ARENA_Y[0]+j*GRID) for i in range(nx+1) for j in range(ny+1)}
    for i in range(-1, nx+2):       # a ring outside the walls mirrors the edge, so every outline closes on the wall
        for j in range(-1, ny+2):
            if (i, j) not in value:
                value[i, j] = -abs(value[min(max(i, 0), nx), min(max(j, 0), ny)])
    link, spot = {}, {}
    for i in range(-1, nx+1):
        for j in range(-1, ny+1):
            corners = ((i, j), (i+1, j), (i+1, j+1), (i, j+1))
            crossings = []
            for p, q in zip(corners, corners[1:]+corners[:1]):
                if (value[p] > 0) == (value[q] > 0):
                    continue
                t = value[p]/(value[p]-value[q])
                key = (min(p, q), max(p, q))
                spot[key] = (min(max(ARENA_X[0]+(p[0]+(q[0]-p[0])*t)*GRID, ARENA_X[0]), ARENA_X[1]),
                             min(max(ARENA_Y[0]+(p[1]+(q[1]-p[1])*t)*GRID, ARENA_Y[0]), ARENA_Y[1]))
                crossings.append((key, value[p] > 0))
            joined = sum(value[c] for c in corners) > 0     # only matters when two rock corners face each other
            for k, (key, leaving) in enumerate(crossings):
                if leaving:
                    link[key] = crossings[(k+1 if joined else k-1) % len(crossings)][0]
    loops = []
    while link:
        key = next(iter(link))
        loop = []
        while key in link:
            loop.append(spot[key])
            key = link.pop(key)
        loops.append(loop)
    return loops


def cross(o, a, b):
    """Above zero when o, a, b turn left."""
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def width(points):
    """The narrowest a convex outline gets."""
    return min(max(cross(a, b, p) for p in points)/math.dist(a, b) for a, b in zip(points, points[1:]+points[:1]))


def straighten(loop):
    """Fewer corners, none further than ROUGH from the traced wall (Douglas-Peucker), on whole units."""
    def keep(chain):
        a, b = chain[0], chain[-1]
        far, at = max(((along(p, a, b)[2], i) for i, p in enumerate(chain[1:-1], 1)), default=(0, 0))
        return keep(chain[:at+1])[:-1]+keep(chain[at:]) if far > ROUGH else [a, b]
    half = max(range(len(loop)), key=lambda i: math.dist(loop[0], loop[i]))
    points = keep(loop[:half+1])[:-1]+keep(loop[half:]+loop[:1])[:-1]
    points = [(round(x), round(y)) for x, y in points]
    while True:     # corners that do not turn would leave flat slivers
        for i, p in enumerate(points):
            if cross(points[i-1], p, points[(i+1) % len(points)]) == 0:
                del points[i]
                break
        else:
            return points


def triangles(points):
    """Cuts a simple outline into triangles, always taking the fattest corner that can be cut off."""
    left, out = list(range(len(points))), []
    while len(left) > 3:
        ears = []
        for k, i in enumerate(left):
            trio = left[k-1], i, left[(k+1) % len(left)]
            a, b, c = (points[n] for n in trio)
            if cross(a, b, c) <= 0:
                continue
            if any(cross(a, b, points[n]) >= 0 and cross(b, c, points[n]) >= 0 and cross(c, a, points[n]) >= 0
                   for n in left if n not in trio):
                continue
            ears.append((cross(a, b, c)/max(math.dist(a, b), math.dist(b, c), math.dist(c, a))**2, k, trio))
        _, k, trio = max(ears)
        out.append(list(trio))
        del left[k]
    out.append(left)
    return out


def sides(piece):
    return zip(piece, piece[1:]+piece[:1])


def flip(points, pieces):
    """Swaps shared diagonals until the triangles are as fat as they can be (Delaunay)."""
    def in_circle(a, b, c, d):
        (ax, ay), (bx, by), (cx, cy) = ((p[0]-d[0], p[1]-d[1]) for p in (a, b, c))
        return ((ax*ax+ay*ay)*(bx*cy-cx*by)-(bx*bx+by*by)*(ax*cy-cx*ay)+(cx*cx+cy*cy)*(ax*by-bx*ay)) > 0

    def once():
        owner = {edge: n for n, piece in enumerate(pieces) for edge in sides(piece)}
        for (i, j), n in owner.items():
            if (j, i) not in owner:
                continue
            m = owner[j, i]
            k, l = (next(v for v in pieces[t] if v not in (i, j)) for t in (n, m))
            a, b, c, d = (points[v] for v in (i, j, k, l))
            if in_circle(a, b, c, d) and cross(c, a, d) > 0 and cross(d, b, c) > 0:
                pieces[n], pieces[m] = [k, i, l], [l, j, k]
                return True
        return False
    while once():
        pass


def merge(points, pieces):
    """Joins neighbours while the result still bulges outward (Hertel-Mehlhorn), thin ones first."""
    pieces = dict(enumerate(pieces))
    owner = {edge: n for n, piece in pieces.items() for edge in sides(piece)}
    shared = sorted((i, j) for i, j in owner if i < j and (j, i) in owner)
    thin = {n for n, piece in pieces.items() if width([points[v] for v in piece]) < 48}
    shared.sort(key=lambda e: (owner[e] not in thin and owner[e[::-1]] not in thin, -math.dist(points[e[0]], points[e[1]])))
    for i, j in shared:
        n, m = owner[i, j], owner[j, i]
        one, two = pieces[n], pieces[m]
        a, b = one.index(j), two.index(i)
        joined = one[a:]+one[:a]+(two[b:]+two[:b])[1:-1]
        corners = [points[v] for v in joined]
        if all(cross(corners[k-1], p, corners[(k+1) % len(corners)]) >= 0 for k, p in enumerate(corners)):
            pieces[n] = joined
            del pieces[m]
            owner.update({edge: n for edge in sides(joined)})
    out = []
    for piece in pieces.values():
        corners = [points[v] for v in piece]
        out.append(tuple(p for k, p in enumerate(corners) if cross(corners[k-1], p, corners[(k+1) % len(corners)])))
    return out


def walls_of_rock(loops):
    out = []
    for points in loops:
        pieces = triangles(points)
        flip(points, pieces)
        out += [Rock('arena', outline, DEEP, ARENA_TOP) for outline in merge(points, pieces)]
    return out


# --- the roof and the loose rocks -----------------------------------------------------------------------------------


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


def over_open_ground(trio, field, parts=6):
    return any(field(*((trio[0][k]*a+trio[1][k]*b+trio[2][k]*(parts-a-b))/parts for k in (0, 1))) < 0
               for a in range(parts+1) for b in range(parts+1-a))


def height_under(mesh, x, y):
    """How high the hanging rock is above one spot."""
    for a, b, c in mesh:
        area = cross(a, b, c)
        u, v = cross((x, y), b, c)/area, cross(a, (x, y), c)/area
        if u >= 0 and v >= 0 and u+v <= 1:
            return u*a[2]+v*b[2]+(1-u-v)*c[2]
    return ARENA_TOP


def rubble(loops, count=28):
    """Low rocks leaning on the foot of the walls, kept out of the paths and the clearings."""
    rng = Random(f'{SEED}/rubble')
    spots = [p for loop in loops for p in loop
             if min(p[0]-ARENA_X[0], ARENA_X[1]-p[0], p[1]-ARENA_Y[0], ARENA_Y[1]-p[1]) > 70]
    rng.shuffle(spots)
    out, used = [], []
    for x, y in spots:
        size, turn, long = rng.uniform(34, 68), rng.uniform(0, math.tau), rng.uniform(1.1, 1.7)
        reach = size*long
        if (min(math.dist((x, y), c) for c in CLEARINGS.values()) < CLEAR+reach
                or min(along((x, y), CLEARINGS[a], CLEARINGS[b])[2] for a, b in PATHS) < LANE+reach
                or any(math.dist((x, y), other) < 280 for other in used)):
            continue
        corners = []
        for i in range(rng.choice((5, 6, 7))):
            angle = math.tau*(i+rng.uniform(-.2, .2))/(6 if i > 5 else 5)
            u, v = size*long*math.cos(angle), size*math.sin(angle)
            corners.append((math.atan2(v, u) % math.tau, u, v))
        outline = tuple((round(x+u*math.cos(turn)-v*math.sin(turn)), round(y+u*math.sin(turn)+v*math.cos(turn)))
                        for _, u, v in sorted(corners))
        if all(cross(outline[k-1], p, outline[(k+1) % len(outline)]) > 0 for k, p in enumerate(outline)):
            used.append((x, y))
            out.append(Rock('arena', outline, DEEP, DEEP+round(rng.uniform(26, 75))))
        if len(out) == count:
            break
    return out


def carve():
    """All the rock of the cave, and the mesh its roof was made from."""
    field, mesh = cave(), ceiling()
    loops = [straighten(loop) for loop in trace(field)]
    loops = [p for p in loops if len(p) > 2 and sum(cross((0, 0), a, b) for a, b in sides(p)) > 8000]  # no crumbs
    hanging = [Rock('arena', tuple(p[:2] for p in trio), tuple(p[2] for p in trio), ARENA_TOP)
               for trio in mesh if over_open_ground(trio, field)]
    return walls_of_rock(loops)+rubble(loops)+hanging, mesh


ROCKS, MESH = carve()


def lamp(x, y, *more):
    """Not right under the roof: up there it would hardly reach the floor."""
    return Light((x, y, min(round(height_under(MESH, x, y))-110, DEEP+520)), *more)


def spot(name, towards=None, step=0, up=0):
    """A point in a clearing, step units from its middle towards another one."""
    (x, y), (tx, ty) = CLEARINGS[name], CLEARINGS[towards or name]
    size = math.dist((x, y), (tx, ty)) or 1
    return round(x+(tx-x)*step/size), round(y+(ty-y)*step/size), DEEP+up


BLOCKS = [Block('Teleporter, dark arena', 'teleporter', (ARENA_X[0]+260, 270, DEEP), (128, 128, 4))]
LIGHTS = [*(lamp(x, y) for x, y in CLEARINGS.values()),
          *(lamp((CLEARINGS[a][0]+CLEARINGS[b][0])//2, (CLEARINGS[a][1]+CLEARINGS[b][1])//2, 900, 17) for a, b in PATHS)]
JUMPS = {'arena': (*CLEARINGS['entrance'], DEEP, 180)}
WALK = [(*CLEARINGS[c], DEEP) for c in ('entrance', 'c1', 'c4', 'c7', 'c6', 'c3', 'c2', 'c5', 'c8', 'gate')]
VIEWS = [View('arena', spot('c3', 'c6', -330, 150), spot('c6', up=90)),
         View('arena-2', spot('entrance', 'c3', -260, 130), spot('c1', 'entrance', 500, 110)),
         View('arena-3', spot('c8', 'c5', -300, 140), spot('gate', 'c8', 300, 100))]
