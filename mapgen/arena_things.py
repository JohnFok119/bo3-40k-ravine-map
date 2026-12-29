"""The dark arena's game objects, read by scripts/zm/ravine/arena.gsc: where zombies rise, where the soul boxes stand with the
solid each one has, and the library gate. All of it follows arena.py, so a changed shape moves these with it."""
import math

import arena
from parts import ARENA_X, ARENA_Y, DEEP, GATE_Y, Rock, Thing, rect

RISERS = 60                     # about this many places where a zombie can rise
RISER_CLEAR = 60                # none closer than this to anything solid at body height
RISER_FROM_BOX = 150            # nor to a box spot
CLEARING_REACH = 360            # risers lie this far from the middle of a clearing
PATH_REACH = 100                # or this far to the side of a path
STEP = 40                       # how finely the floor is searched for them
BODY = (18, 144)                # what a standing zombie would bump into, above the floor
BOX_SIZE = (32, 32, 40)         # the solid of a soul box; the crate is 30 x 30 x 31
BOX_NAMES = [f'c{i}' for i in range(1, 9)]
GATE_X = (ARENA_X[0]-100, ARENA_X[0])
GATE_HIGH = 240
DYNAMIC_PATH = 1                # spawnflags: the script may cut and join the zombies' paths around it


def box_spots():
    """Name: (x, y, yaw). A clearing's middle where arena.py names no spot."""
    given = getattr(arena, 'BOX_SPOTS', {})
    return {name: given.get(name, (*arena.CLEARINGS[name], 0)) for name in BOX_NAMES}


def at_body_height(low, high):
    return low < DEEP+BODY[1] and high > DEEP+BODY[0]


def turned(x, y, width, depth, degrees):
    a = math.radians(degrees)
    return tuple((round(x+u*math.cos(a)-v*math.sin(a)), round(y+u*math.sin(a)+v*math.cos(a)))
                 for u, v in ((-width/2, -depth/2), (width/2, -depth/2), (width/2, depth/2), (-width/2, depth/2)))


def obstacles():
    """Outlines of everything a zombie would rise into."""
    out = []
    for rock in arena.ROCKS:
        low, high = (v if isinstance(v, tuple) else (v,) for v in (rock.low, rock.high))
        if at_body_height(min(low), max(high)):
            out.append(rock.outline)
    for block in arena.BLOCKS:
        if at_body_height(block.at[2], block.at[2]+block.size[2]):
            out.append(turned(block.at[0], block.at[1], block.size[0], block.size[1], block.turn))
    for shape in getattr(arena, 'SHAPES', ()):
        xs, ys, zs = zip(*shape.points)
        if at_body_height(min(zs), max(zs)):
            out.append(rect(min(xs), min(ys), max(xs), max(ys)))
    return out


def from_line(point, a, b):
    dx, dy = b[0]-a[0], b[1]-a[1]
    t = max(0, min(1, ((point[0]-a[0])*dx+(point[1]-a[1])*dy)/(dx*dx+dy*dy)))
    return math.dist(point, (a[0]+t*dx, a[1]+t*dy))


def from_outline(point, outline):
    """How far a point is from a convex, counter-clockwise outline; 0 inside."""
    edges = list(zip(outline, outline[1:]+outline[:1]))
    if all((q[0]-p[0])*(point[1]-p[1])-(q[1]-p[1])*(point[0]-p[0]) >= 0 for p, q in edges):
        return 0
    return min(from_line(point, p, q) for p, q in edges)


def by_square(outlines, reach):
    """The outlines within reach of each 100 unit square, so a spot is only compared with the few walls beside it."""
    near = {}
    for o in outlines:
        (x0, x1), (y0, y1) = ((int((min(v)-reach)//100), int((max(v)+reach)//100)) for v in zip(*o))
        for key in ((x, y) for x in range(x0, x1+1) for y in range(y0, y1+1)):
            near.setdefault(key, []).append(o)
    return near


def risers(clearings, paths, solids, boxes, count=RISERS):
    """Places spread evenly over the clearings and paths: each next one is the free spot furthest from those already taken."""
    free, near = [], by_square(solids, RISER_CLEAR)
    for x in range(ARENA_X[0]+RISER_CLEAR, ARENA_X[1]-RISER_CLEAR+1, STEP):
        for y in range(ARENA_Y[0]+RISER_CLEAR, ARENA_Y[1]-RISER_CLEAR+1, STEP):
            if ((any(math.dist((x, y), c) <= CLEARING_REACH for c in clearings.values())
                    or any(from_line((x, y), clearings[a], clearings[b]) <= PATH_REACH for a, b in paths))
                    and all(math.dist((x, y), box[:2]) >= RISER_FROM_BOX for box in boxes)
                    and all(from_outline((x, y), o) >= RISER_CLEAR for o in near.get((x//100, y//100), ()))):
                free.append((x, y))
    out, gap = [], {spot: math.inf for spot in free}
    while free and len(out) < count:
        spot = max(free, key=gap.__getitem__) if out else free[0]
        out.append(spot)
        free.remove(spot)
        for other in free:
            gap[other] = min(gap[other], math.dist(spot, other))
    return out


def struct(targetname, at, yaw, **keys):
    return Thing({'classname': 'script_struct', 'targetname': targetname, **keys, 'origin': (*at, DEEP), 'angles': f'0 {yaw} 0'})


def brush(targetname, outline, paint, high, **keys):
    return Thing({'classname': 'script_brushmodel', 'targetname': targetname, **keys, 'spawnflags': DYNAMIC_PATH},
                 (Rock(paint, outline, DEEP, DEEP+high),))


def things():
    spots = box_spots()
    out = []
    for x, y in risers(arena.CLEARINGS, arena.PATHS, obstacles(), list(spots.values())):
        middle = min(arena.CLEARINGS.values(), key=lambda c: math.dist((x, y), c))
        yaw = round(math.degrees(math.atan2(middle[1]-y, middle[0]-x)))
        out.append(struct('arena_zone_spawners', (x, y), yaw, script_noteworthy='riser_location', script_string='find_flesh'))
    for name, (x, y, yaw) in spots.items():
        out.append(struct('arena_box', (x, y), yaw, script_noteworthy=name))
        out.append(brush('arena_box_clip', turned(x, y, BOX_SIZE[0], BOX_SIZE[1], yaw), 'clip', BOX_SIZE[2], script_noteworthy=name))
    out.append(brush('library_gate', rect(GATE_X[0], GATE_Y[0], GATE_X[1], GATE_Y[1]), 'barrier', GATE_HIGH))
    return out


THINGS = things()
