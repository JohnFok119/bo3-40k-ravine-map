"""The rounds: barriers, zombie spawn points and shops of the ravine, kept apart from its shape so Ricky's ravine can slide in
underneath. The arena's own spawn points are in arena.py. Every number Johnny may want to change after playing is up here; the
numbers the game's scripts use are at the top of usermap/scripts/zm/ravine/rounds.gsc."""
from math import atan2, cos, degrees, radians, sin

import lower
import ravine
from parts import EDGE_X, Rock, Thing, rect

# --- barriers: x, price in points. The flag is what the zones and the rest of the map wait for. ---
BARRIERS = {'barrier_a': (1800, 750), 'barrier_b': (3480, 1250)}
BARRIER_HIGH = 100          # what players see
BARRIER_CLIP = 400          # unseen, above it, so nobody gets over
BARRIER_THICK = 16
TRIGGER_REACH = 60          # the buy hint shows this far in front of and behind the barrier
PIT_GATE_X = (6340, EDGE_X)
PIT_GATE_HIGH = 200
PIT_GATE_CLIP = 1200
BOX_COST = 950

# --- zombie spawn points ---
ZONES = {'landing': (0, 1800), 'wreckage': (1800, 3480), 'cliff': (3480, EDGE_X)}  # west and east end of each ravine zone
FLOOR_SPOTS = 14            # per zone
FROM_WALL = 60              # no floor spot closer to a canyon wall
LANE = 80                   # the two outer rows of floor spots are this far from the walls
# Shelves zombies climb down from, against a wall: metres along the ravine, side (1 north, -1 south). Ricky's way.
SHELVES = {'landing': ((18, 1), (41, -1)), 'wreckage': ((49, -1), (73, 1)), 'cliff': ((100, 1), (140, -1))}
SHELF_LONG, SHELF_DEEP, SHELF_HIGH = 160, 128, 160  # 160 high is what the stock jump-down is made for
SHELF_RISE = 56             # where a zombie rises on a shelf, from the wall

# --- shops: metres along the ravine, side ---
WALL_GUNS = (('ar_marksman', 14, 1), ('shotgun_pump', 25, -1))
PERKS = (('Quick Revive', 33, 1), ('Juggernog', 57, 1), ('Speed Cola', 111, -1))
BOXES = (('start_chest', 64, -1), ('chest_2', 129, 1))  # the game starts the box at the one with "start_chest" in its name
# How far the middle of each thing is from the wall behind it.
GUN_OFF, PERK_OFF, BOX_OFF, PAP_OFF = 1.5, 20, 20, 24

# --- stock prefabs ---
CORE = '_prefabs/zm/zm_core/'
MACHINES = {'Juggernog': 'vending_juggernaut_struct', 'Speed Cola': 'vending_sleight_struct',
            'Double Tap': 'vending_doubletap_struct', 'Quick Revive': 'vending_revive_struct',
            'Stamin-Up': 'vending_marathon_struct', 'Mule Kick': 'vending_additionalprimaryweapon_struct',
            'Deadshot': 'vending_deadshot_struct', 'Pack-a-Punch': 'vending_weapon_upgrade_spawnable'}
JUMP_DOWN = '_prefabs/library/traverse/t7_zm_jump_down_160_one_way.map'
# Which way each kind of prefab looks when placed unturned, worked out from the Mod Tools' template map and the prefabs:
# wall guns and the box look north, perk machines south, Pack-a-Punch west. The jump-down goes off its ledge to the north.
NORTH_FACING, SOUTH_FACING, WEST_FACING = 90, 270, 180
# The box as The Giant has it (zm_giant_magicboxes.map); it stands on the planks of the stock prefab, 15 above the floor.
BOX_LIFT = 15
BOX_MODEL = {'classname': 'zbarrier_zmcore_MagicBox', 'type': 'zmcore_MagicBox', 'barrieranimtime': 0, 'showalternatemodel': 0,
             'showupgradedmodel': 0, 'zbarriernumboards': 5,
             **{f'zbarrierboardanim{i}': f'o_zombie_magic_box_{name}' for i, name in enumerate(
                 ('fake_idle_twitch_a', 'leave', 'close', 'teddy_rise', 'teddy_rise'), 1)},
             **{f'zbarriertearanim{i}': f'o_zombie_magic_box_{name}' for i, name in enumerate(
                 ('fake_idle_twitch_b', 'arrive', 'open', 'weapon_rise', 'weapon_dual_rise'), 1)},
             **{f'zbarrierboardmodel{i}': name for i, name in enumerate(
                 ('p6_anim_zm_magic_box_fake', 'p6_anim_zm_magic_box', 'p6_anim_zm_magic_box', 'tag_origin', 'tag_origin'), 1)}}

# The one stock zombie the whole map copies; the values are those of the Mod Tools' template.
ZOMBIE = Thing({'classname': 'actor_spawner_zm_factory_zombie', 'origin': (600, 0, 40), 'angles': '0 0 0', 'count': 9999,
                'export': 1, 'model': 'c_zom_test_body1', 'script_noteworthy': 'zombie_spawner', 'script_forcespawn': 1,
                'script_disable_bleeder': 1, 'SPAWNER': 1, 'SCRIPT_FORCESPAWN': 1, 'MAKEROOM': 1, 'ALERTONSPAWN': 0,
                'engageMaxDist': 700, 'engageMinDist': 250, 'script_dropammo': 1, 'sm_active_count_max': 3,
                'sm_active_count_min': 3, 'spawnflags': 19})


# The dog it copies in dog rounds (ravine/dogs.gsc); the values are The Giant's (zm_giant_nodes.map).
DOG = Thing({'classname': 'actor_spawner_zm_factory_zombie_dog', 'origin': (700, 0, 40), 'angles': '0 0 0', 'count': 9999,
             'export': 2, 'model': 'zombie_wolf', 'script_noteworthy': 'zombie_dog_spawner', 'targetname': 'special_dog_spawner',
             'script_forcespawn': 1, 'SPAWNER': 1, 'MAKEROOM': 1, 'ALERTONSPAWN': 0, 'engageMaxDist': 768, 'engageMinDist': 256,
             'script_dropammo': 1, 'sm_active_count_max': 3, 'sm_active_count_min': 3, 'spawnflags': 3})


def face(x, side):
    """y of the canyon wall at x; side 1 is north, -1 south. Read from the rooms, so it is exactly the wall in the map."""
    for cell in ravine.CELLS:
        south_west, south_east, north_east, north_west = cell.outline
        west, east = (north_west, north_east) if side > 0 else (south_west, south_east)
        if west[0] <= x <= east[0]:
            return west[1]+(east[1]-west[1])*(x-west[0])/(east[0]-west[0])
    raise ValueError(x)


def slant(x, side):
    """How far the wall at x is turned from east, in degrees."""
    a, b = max(x-1, 0), min(x+1, EDGE_X)
    return degrees(atan2(face(b, side)-face(a, side), b-a))


def by_wall(m, side, off):
    """The spot off units out from the wall at m metres, and the direction that looks from there into the ravine."""
    x = m*ravine.UNITS
    looks = slant(x, side)-90*side
    return (round(x+off*cos(radians(looks)), 2), round(face(x, side)+off*sin(radians(looks)), 2)), looks


def prefab(model, spot, z, looks, facing):
    """facing: the way the prefab looks when placed unturned."""
    return Thing({'classname': 'misc_prefab', 'model': model, 'origin': (*spot, z), 'angles': f'0 {round((looks-facing) % 360, 3)} 0'})


def across(x0, x1, into=8):
    """A patch of floor from wall to wall between x0 and x1, reaching into the rock so nothing slips past."""
    return ((x0, face(x0, -1)-into), (x1, face(x1, -1)-into), (x1, face(x1, 1)+into), (x0, face(x0, 1)+into))


def brushmodel(name, outline, high, clip, clip_paint, **keys):
    """Something solid the scripts can take away. DYNAMICPATH and spawnflags let them cut the zombies' paths round it."""
    return Thing({'classname': 'script_brushmodel', 'targetname': name, 'DYNAMICPATH': 1, 'spawnflags': 1, **keys},
                 (Rock('barrier', outline, 0, high), Rock(clip_paint, outline, high, clip)))


def _barriers():
    for flag, (x, cost) in BARRIERS.items():
        name = f'ravine_{flag}'
        # The stock script deletes what the trigger targets once bought, and only paths round a "clip" are cut at the start.
        yield brushmodel(name, across(x-BARRIER_THICK/2, x+BARRIER_THICK/2), BARRIER_HIGH, BARRIER_CLIP, 'clip',
                         script_noteworthy='clip')
        yield Thing({'classname': 'trigger_use', 'targetname': 'zombie_debris', 'target': name, 'zombie_cost': cost,
                     'script_flag': flag, 'cursorhint': 'HINT_ACTIVATE'},
                    (Rock('trigger', across(x-TRIGGER_REACH, x+TRIGGER_REACH), 0, 80),))
    # Never bought: rounds.gsc takes it away.
    yield brushmodel('ravine_pit_gate', across(*PIT_GATE_X), PIT_GATE_HIGH, PIT_GATE_CLIP, 'clip_player')


def _shelf(area, m, side):
    """A solid block against the wall with its back a little in the rock."""
    (cx, cy), looks = by_wall(m, side, 0)
    out = cos(radians(looks)), sin(radians(looks))
    along = -out[1], out[0]
    # Counter-clockwise seen from above: "along" is a quarter turn left of "out".
    outline = tuple((round(cx+a*along[0]+d*out[0], 2), round(cy+a*along[1]+d*out[1], 2))
                    for a, d in ((SHELF_LONG/2, -8), (-SHELF_LONG/2, -8), (-SHELF_LONG/2, SHELF_DEEP), (SHELF_LONG/2, SHELF_DEEP)))
    if _area(outline) < 0:
        outline = outline[::-1]
    return Rock(area, outline, 0, SHELF_HIGH)


def _area(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1]))


ROCKS = [_shelf(area, m, side) for area, shelves in SHELVES.items() for m, side in shelves]


def riser(area, spot, angle, **keys):
    """A place a zombie comes out of the ground. The stock zone takes it by its name."""
    return Thing({'classname': 'script_struct', 'targetname': f'{area}_zone_spawners', 'script_noteworthy': 'riser_location',
                  'script_string': 'find_flesh', 'origin': spot, 'angles': f'0 {round(angle % 360, 3)} 0', **keys})


def _shop_spots():
    for _, m, side in WALL_GUNS:
        yield by_wall(m, side, GUN_OFF)[0]
    for _, m, side in (*PERKS, *BOXES):
        yield by_wall(m, side, BOX_OFF)[0]


def clear(x, y):
    """Is this a fair place for a zombie to come out of the floor?"""
    for side in (1, -1):
        if side*(face(x, side)-y)*cos(radians(slant(x, side))) < FROM_WALL:
            return False
    if not FROM_WALL <= x < PIT_GATE_X[0]-40:
        return False
    if any(abs(x-bx) < TRIGGER_REACH+40 for bx, _ in BARRIERS.values()):
        return False
    if any((x-sx)**2+(y-sy)**2 < 110**2 for sx, sy in _shop_spots()):
        return False
    # Nor in or beside anything the ravine itself puts on the floor, such as the teleporter pad.
    if any(max(abs(x-b.at[0])-b.size[0]/2, abs(y-b.at[1])-b.size[1]/2) < 30 for b in ravine.BLOCKS if b.at[2] < 72):
        return False
    for shelves in SHELVES.values():
        for m, side in shelves:
            if abs(x-m*ravine.UNITS) < SHELF_LONG/2+40 and side*(face(x, side)-y) < SHELF_DEEP+40:
                return False
    return True


def floor_spots(area):
    """FLOOR_SPOTS places spread along the zone, taking turns between the south side, the middle and the north side."""
    west, east = ZONES[area]
    step = (east-west)/FLOOR_SPOTS
    for i in range(FLOOR_SPOTS):
        lanes = [(i % 3)-1, ((i+1) % 3)-1, ((i+2) % 3)-1]
        for shift in (0, 40, -40, 80, -80):
            x = west+step*(i+.5)+shift
            if not west < x < east:
                continue
            middle, half = (face(x, 1)+face(x, -1))/2, (face(x, 1)-face(x, -1))/2
            found = next(((x, round(middle+lane*(half-LANE), 2)) for lane in lanes if clear(x, middle+lane*(half-LANE))), None)
            if found:
                yield (round(found[0], 2), found[1], 0)
                break
        else:
            raise ValueError(f'No room for spawn point {i} of {area}')


def _spawns():
    for area in ZONES:
        for spot in floor_spots(area):
            yield riser(area, spot, 180)
        for m, side in SHELVES[area]:
            lip, looks = by_wall(m, side, SHELF_DEEP)
            yield prefab(JUMP_DOWN, lip, 0, looks, NORTH_FACING)
            # rounds.gsc knows a shelf spot by script_parameters.
            yield riser(area, (*by_wall(m, side, SHELF_RISE)[0], SHELF_HIGH), looks, script_parameters='wall')


def _shops():
    for weapon, m, side in WALL_GUNS:
        spot, looks = by_wall(m, side, GUN_OFF)
        yield prefab(f'{CORE}spawnable_weapon_{weapon}.map', spot, 0, looks, NORTH_FACING)
    for perk, m, side in PERKS:
        spot, looks = by_wall(m, side, PERK_OFF)
        yield prefab(f'{CORE}{MACHINES[perk]}.map', spot, 0, looks, SOUTH_FACING)
    for name, m, side in BOXES:
        spot, looks = by_wall(m, side, BOX_OFF)
        turn = f'0 {round((looks-NORTH_FACING) % 360, 3)} 0'
        yield prefab(f'{CORE}buyable_magic_box_start.map', spot, 0, looks, NORTH_FACING)  # planks, blocks and clip only
        yield Thing({**BOX_MODEL, 'origin': (*spot, BOX_LIFT), 'angles': turn, 'script_noteworthy': f'{name}_zbarrier'})
        yield Thing({'classname': 'script_struct', 'targetname': 'treasure_chest_use', 'script_noteworthy': name,
                     'zombie_cost': BOX_COST, 'origin': (*spot, BOX_LIFT), 'angles': turn})


def hall_machines(spots):
    """spots: name to (x, y, z, the way the machine looks in degrees), decided in lower.py."""
    for name, (x, y, z, looks) in spots.items():
        facing = WEST_FACING if name == 'Pack-a-Punch' else SOUTH_FACING
        yield prefab(f'{CORE}{MACHINES[name]}.map', (x, y), z, looks, facing)


THINGS = [ZOMBIE, DOG, *_barriers(), *_spawns(), *_shops(), *hall_machines(getattr(lower, 'PERK_SPOTS', {}))]
