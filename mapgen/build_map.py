"""Turns layout.py into a Radiant .map file (plain text, "iwmap 4"). Run: python mapgen/build_map.py out/zm_ravine.map"""
import functools
import itertools
import math
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import layout as L

EDGE = 1.0      # cell edges closer than this count as touching
SKY_GAP = 512   # empty space between the outermost wall and the sky box
SKY = 32
NIGHT, MOON, HAZE, GLOW = 'skybox_default_night', 'cut_moon', 'cut_haze', 'cut_scatter'   # Ricky's, see map/ravine/README.md

# --- plain geometry -------------------------------------------------------------------------------------------------


def area2(points):
    return sum(a[0]*b[1]-b[0]*a[1] for a, b in zip(points, points[1:]+points[:1]))


def is_convex(points):
    n = len(points)
    return all((points[(i+1) % n][0]-points[i][0])*(points[(i+2) % n][1]-points[(i+1) % n][1])
               - (points[(i+1) % n][1]-points[i][1])*(points[(i+2) % n][0]-points[(i+1) % n][0]) > 0 for i in range(n))


def overlap(a, b):
    """How deep two convex outlines reach into each other; 0 or less when they only touch or are apart."""
    depth = math.inf
    for poly in (a, b):
        for p, q in zip(poly, poly[1:]+poly[:1]):
            size = math.dist(p, q)
            n = ((q[1]-p[1])/size, (p[0]-q[0])/size)
            one, two = [x*n[0]+y*n[1] for x, y in a], [x*n[0]+y*n[1] for x, y in b]
            depth = min(depth, max(one)-min(two), max(two)-min(one))
    return depth


def inside(point, outline, margin=0.0):
    return all((q[0]-p[0])*(point[1]-p[1])-(q[1]-p[1])*(point[0]-p[0]) >= margin*math.dist(p, q)
               for p, q in zip(outline, outline[1:]+outline[:1]))


class Brush:
    """A convex solid standing upright: an outline, with a height above and below each corner."""

    def __init__(self, outline, low, high, paint, note=''):
        self.outline = [tuple(p[:2]) for p in outline]
        n = len(self.outline)
        self.low = list(low) if hasattr(low, '__len__') else [low]*n
        self.high = list(high) if hasattr(high, '__len__') else [high]*n
        self.paint, self.note = paint, note

    def planes(self):
        """Three points per face, in the order Radiant wants: the right-hand rule points into the solid."""
        flat = self.outline
        point = lambda i, z: (*flat[i % len(flat)], z[i % len(flat)])
        yield point(0, self.low), point(1, self.low), point(2, self.low)
        yield point(2, self.high), point(1, self.high), point(0, self.high)
        for i in range(len(flat)):
            a = (*flat[i], 0)
            yield a, (a[0], a[1], 64), (*flat[(i+1) % len(flat)], 0)


class Hull(Brush):
    """Any convex solid, from its corners. outline, low and high are the upright box around it, for checks that need no more."""

    def __init__(self, points, paint, note=''):
        self.points = [tuple(map(float, p)) for p in points]
        flat = []
        ordered = sorted({p[:2] for p in self.points})  # its outline seen from above (monotone chain)
        turn = lambda o, a, b: (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])
        for half in (ordered, ordered[::-1]):
            chain = []
            for p in half:
                while len(chain) > 1 and turn(chain[-2], chain[-1], p) <= 1e-6:
                    chain.pop()
                chain.append(p)
            flat += chain[:-1]
        super().__init__(flat, min(p[2] for p in self.points), max(p[2] for p in self.points), paint, note)

    def planes(self):
        return faces(tuple(self.points))


@functools.lru_cache(maxsize=None)
def faces(points):
    """Three corners of every face of a convex solid, turned so that they point into it."""
    mx, my, mz = (sum(v)/len(points) for v in zip(*points))
    found = []
    for a, b, c in itertools.combinations(points, 3):
        ax, ay, az = a
        ux, uy, uz, vx, vy, vz = b[0]-ax, b[1]-ay, b[2]-az, c[0]-ax, c[1]-ay, c[2]-az
        x, y, z = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
        size = math.sqrt(x*x+y*y+z*z)
        if size < 1:
            continue
        x, y, z = x/size, y/size, z/size
        where = x*ax+y*ay+z*az
        if x*mx+y*my+z*mz < where:
            x, y, z, where, b, c = -x, -y, -z, -where, c, b
        if any(x*p+y*q+z*r < where-.01 for p, q, r in points):
            continue        # a corner lies outside, so this is no face
        for i, (p, q, r, w, big, _) in enumerate(found):
            if p*x+q*y+r*z > .99999 and abs(w-where) < .05:
                if big < size:  # the widest three corners give the steadiest plane
                    found[i] = (x, y, z, where, size, (a, b, c))
                break
        else:
            found.append((x, y, z, where, size, (a, b, c)))
    return [f[-1] for f in found]


def solid(item, note=''):
    if isinstance(item, L.Shape):
        return Hull(item.points, item.area, note)
    return Brush(item.outline, item.low, item.high, item.area, note)


# --- walls and floors -----------------------------------------------------------------------------------------------


def openings(cell, cells):
    """For every edge of a cell: (start, end, neighbour) along the edge, in units, for each cell that touches it."""
    outline = list(cell.outline)
    for a, b in zip(outline, outline[1:]+outline[:1]):
        size = math.dist(a, b)
        d = ((b[0]-a[0])/size, (b[1]-a[1])/size)
        found = []
        for other in cells:
            if other is cell or other.floor >= cell.top or other.top <= cell.floor:
                continue
            corners = list(other.outline)
            for p, q in zip(corners, corners[1:]+corners[:1]):
                away = [abs((x-a[0])*d[1]-(y-a[1])*d[0]) for x, y in (p, q)]
                s, e = sorted((x-a[0])*d[0]+(y-a[1])*d[1] for x, y in (q, p))
                s, e = max(s, 0), min(e, size)
                if max(away) < EDGE and e-s > EDGE:
                    found.append((s, e, other))
        yield a, b, d, size, sorted(found, key=lambda f: f[0])


def hits_a_room(outline, low, high, cells):
    return any(overlap(outline, list(c.outline)) > .75 and low < c.top-.5 and high > c.floor+.5 for c in cells)


def walls(cell, cells):
    out = []

    def add(a, d, start, end, low, high, corner_start, corner_end):
        if high-low < 1:
            return

        def strip(s, e):
            p, q = (a[0]+d[0]*s, a[1]+d[1]*s), (a[0]+d[0]*e, a[1]+d[1]*e)
            n = (d[1]*L.WALL, -d[0]*L.WALL)
            return [q, p, (p[0]+n[0], p[1]+n[1]), (q[0]+n[0], q[1]+n[1])]
        # Reach past the corner so two walls close it from outside, unless that would stick into another room.
        for grow_start, grow_end in ((L.WALL, L.WALL), (L.WALL, 0), (0, L.WALL), (0, 0)):
            s, e = start-grow_start*corner_start, end+grow_end*corner_end
            if not hits_a_room(strip(s, e), low, high, cells):
                break
        out.append(Brush(strip(s, e), low, high, L.WALL_OF.get(cell.area, cell.area), f'{cell.area} wall'))

    for a, b, d, size, found in openings(cell, cells):
        ends = sorted({0, size, *(v for s, e, _ in found for v in (s, e))})
        ends = [v for i, v in enumerate(ends) if i == 0 or v-ends[i-1] > EDGE]
        for s, e in zip(ends, ends[1:]):
            beside = [o for start, end, o in found if start < (s+e)/2 < end]
            z = cell.floor-L.WALL  # wall from here up, except where a neighbour's room or its floor or roof is
            for other in sorted(beside, key=lambda o: o.floor):
                add(a, d, s, e, z, other.floor-L.WALL, False, False)
                z = max(z, other.top+L.WALL*other.roof)
            add(a, d, s, e, z, cell.top, s == 0 and not beside, e == ends[-1] and not beside)
    return out


def cut_strips(brushes, strips):
    """Gives a patch of a wall its own paint: the wall is cut into the patch and the pieces around it."""
    for strip in strips:
        for wall in brushes:
            xs, ys = zip(*wall.outline)
            x0, x1, y0, y1, low, high = min(xs), max(xs), min(ys), max(ys), wall.low[0], wall.high[0]
            if (wall.note.endswith('wall') and strip.y in (y0, y1) and x0 <= strip.x[0] and strip.x[1] <= x1
                    and low <= strip.z[0] and strip.z[1] <= high):
                break
        else:
            raise ValueError(f'No wall holds all of {strip}')
        piece = lambda a, b, c, d, paint: Brush(L.rect(a, y0, b, y1), c, d, paint, wall.note)
        pieces = [(x0, x1, low, strip.z[0], wall.paint), (x0, x1, strip.z[1], high, wall.paint),
                  (x0, strip.x[0], *strip.z, wall.paint), (strip.x[1], x1, *strip.z, wall.paint), (*strip.x, *strip.z, 'grip')]
        brushes.remove(wall)
        brushes += [piece(*p) for p in pieces if p[1]-p[0] >= 1 and p[3]-p[2] >= 1]


def block_outline(block):
    a, (w, d, _), (x, y, _) = math.radians(block.turn), block.size, block.at
    return [(x+u*math.cos(a)-v*math.sin(a), y+u*math.sin(a)+v*math.cos(a))
            for u, v in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]


def solids():
    """Everything a player can stand on or bump into."""
    out = []
    for cell in L.CELLS:
        outline = list(cell.outline)
        out.append(Brush(outline, cell.floor-L.WALL, cell.floor, L.FLOOR_OF.get(cell.area, cell.area), f'{cell.area} floor'))
        if cell.roof:
            out.append(Brush(outline, cell.top, cell.top+L.WALL, L.WALL_OF.get(cell.area, cell.area), f'{cell.area} roof'))
        out += walls(cell, L.CELLS)
    cut_strips(out, L.STRIPS)
    for rock in L.ROCKS:
        out.append(solid(rock, 'rock'))
    for shape in L.SHAPES:
        out.append(solid(shape, 'shape'))
    for slope in L.SLOPES:
        high = [z for *_, z in slope.corners]
        out.append(Brush(slope.corners, [z-slope.thick for z in high], high, slope.area, 'ramp'))
    for block in L.BLOCKS:
        out.append(Brush(block_outline(block), block.at[2], block.at[2]+block.size[2], block.colour, block.name))
    if L.CARVING:
        (x, y, z), rings = L.CARVING
        for i, (radius, height) in enumerate(rings):
            out.append(Brush(L.ring(x, y, radius, 16), z, z+height, 'carving' if i % 2 == 0 else 'boss', 'floor carving'))
    return out


def bounds(brushes):
    xs, ys = zip(*(p for b in brushes for p in b.outline))
    return ((min(xs), min(ys), min(z for b in brushes for z in b.low)),
            (max(xs), max(ys), max(z for b in brushes for z in b.high)))


# --- the file -------------------------------------------------------------------------------------------------------


def number(v):
    text = f'{v:.5f}'.rstrip('0').rstrip('.')
    return '0' if text == '-0' else text


class Writer:
    def __init__(self):
        self.lines, self.count = ['iwmap 4', '"script_startingnumber" 0', '"000_Global" flags expanded  active', '"The Map" flags expanded '], 0

    def guid(self, what):  # the same layout always gives the same file
        return '{'+str(uuid.uuid5(uuid.NAMESPACE_URL, f'{L.NAME}/{what}')).upper()+'}'

    def entity(self, keys, brushes=(), material=None):
        self.lines += [f'// entity {self.count}', '{', f'guid "{self.guid(self.count)}"']
        self.lines += [f'"{k}" "{v}"' for k, v in keys.items()]
        for i, brush in enumerate(brushes):
            ours = brush.paint in L.COLOURS or brush.paint in L.STONES
            name = material or (f'{L.NAME}_{brush.paint}' if ours else brush.paint)
            tile = L.STONES[brush.paint][3] if brush.paint in L.STONES else 128
            self.lines += [f'// brush {i}', '{', f' guid "{self.guid((self.count, i))}"']
            for face in brush.planes():
                points = ' '.join('( '+' '.join(map(number, p))+' )' for p in face)
                self.lines.append(f' {points} {name} {tile} {tile} 0 0 0 0 lightmap_gray 16384 16384 0 0 0 0')
            self.lines.append('}')
        self.lines.append('}')
        self.count += 1

    def text(self):
        return '\n'.join(self.lines)+'\n'


def box(low, high, note=''):
    return Brush(L.rect(low[0], low[1], high[0], high[1]), low[2], high[2], '', note)


def grid(low, high, step):
    """Whole multiples of step, at least step away from the map on every side."""
    return ([math.floor(v/step)*step-step for v in low], [math.ceil(v/step)*step+step for v in high])


def look(eye, target):
    dx, dy, dz = (t-e for t, e in zip(target, eye))
    return f'{number(-math.degrees(math.atan2(dz, math.hypot(dx, dy))))} {number(math.degrees(math.atan2(dy, dx)))} 0'


def place(point, lift=0):
    return f'{number(point[0])} {number(point[1])} {number(point[2]+lift)}'


def build(models=()):
    """models: Ricky's rocks, from tools/rock.py: (model, place, yaw, size)."""
    out, world = Writer(), solids()
    low, high = grid(*bounds(world), SKY_GAP)
    top = getattr(L, 'TOP_VIEW', None)
    if top:
        high[2] = max(high[2], math.ceil(top[2]/SKY_GAP)*SKY_GAP+SKY_GAP)
    sky = []
    for axis in range(3):
        for side in (low, high):
            a, b = [v-SKY for v in low], [v+SKY for v in high]
            a[axis], b[axis] = (low[axis]-SKY, low[axis]) if side is low else (high[axis], high[axis]+SKY)
            sky.append(Brush(L.rect(a[0], a[1], b[0], b[1]), a[2], b[2], 'sky', 'sky'))

    out.entity({'classname': 'worldspawn', 'lightingquality': 1024, 'samplescale': 1, 'skyboxmodel': NIGHT,
                'ssi': MOON, 'wsi': 'default_night', 'fsi': 'default', 'gravity': 800, 'lutmaterial': 'luts_t7_default',
                'numOmniShadowSlices': 24, 'numSpotShadowSlices': 64, 'sky_intensity_factor0': 2.8, 'sky_intensity_factor1': 2.8,
                'state_alias_1': 'State 1', 'state_alias_2': 'State 2', 'state_alias_3': 'State 3', 'state_alias_4': 'State 4'},
               world+sky)
    first = L.START[0]
    out.entity({'classname': 'info_player_start', 'angles': f'0 {L.START_ANGLE} 0', 'origin': place(first, 40)})
    out.entity({'classname': 'script_struct', 'angles': f'0 {L.START_ANGLE} 0', 'origin': place(first, 28), 'radius': 2000,
                'script_int': 2000, 'script_noteworthy': 'start_room',
                'script_string': 'zclassic_start_room zcleansed_start_room zgrief_start_room',
                'target': 'initial_spawn_points', 'targetname': 'player_respawn_point'})
    for i, spot in enumerate(L.START):
        out.entity({'classname': 'script_struct', 'angles': f'0 {L.START_ANGLE} 0', 'origin': place(spot, 28), 'radius': 32,
                    'script_int': 1+i % 2, 'script_noteworthy': 'initial_spawn', 'script_string': 'zcleansed_start_room',
                    'targetname': 'initial_spawn_points'})
    out.entity({'classname': 'script_struct', 'angles': f'0 {L.START_ANGLE} 0', 'origin': place(first, 104),
                'targetname': 'intermission'})

    # One zone per area. The stock script kills a player who is in none of them.
    for area in dict.fromkeys(c.area for c in L.CELLS):
        cells = [c for c in L.CELLS if c.area == area]
        volumes = [Brush(list(c.outline), c.floor-L.WALL, c.top, '', 'zone') for c in cells]
        out.entity({'classname': 'info_volume', 'script_noteworthy': 'player_volume', 'target': f'{area}_zone_spawners',
                    'targetname': f'{area}_zone'}, volumes, 'volume')
        out.entity({'classname': 'script_struct', 'origin': place((*L.JUMPS[area][:2], L.JUMPS[area][2]), 8),
                    'script_noteworthy': 'dog_location', 'targetname': f'{area}_zone_spawners'})

        # The compiler only keeps walkable floor that has a node or a player start on it (found out by trying, 2026-12-29).
        # Without this the zombies of every area that cannot be walked to from the start stand still.
        out.entity({'classname': 'node_pathnode', 'origin': place((*L.JUMPS[area][:2], L.JUMPS[area][2]), 4)})

    # Read by scripts/zm/ravine/dev.gsc.
    for i, (area, (x, y, z, yaw)) in enumerate(L.JUMPS.items()):
        out.entity({'classname': 'script_struct', 'targetname': 'ravine_jump', 'script_int': i, 'script_noteworthy': area,
                    'script_string': L.TITLES[area], 'origin': place((x, y, z), 8), 'angles': f'0 {yaw} 0'})
    walk = [(point, j == 0 and k > 0) for k, part in enumerate(L.WALKS) for j, point in enumerate(part)]
    for i, (point, jump) in enumerate(walk):
        out.entity({'classname': 'script_struct', 'targetname': 'ravine_walk', 'script_int': i, 'origin': place(point),
                    **({'script_noteworthy': 'jump_here'} if jump else {})})
    # Read by scripts/zm/ravine/arena.gsc: each clearing knows the clearings it has a path to.
    for name, (x, y) in L.CLEARINGS.items():
        ways = [b if a == name else a for a, b in L.PATHS if name in (a, b)]
        out.entity({'classname': 'script_struct', 'targetname': 'arena_clearing', 'script_noteworthy': name,
                    'script_string': ' '.join(ways), 'origin': place((x, y, L.DEEP))})
    # Read by scripts/zm/ravine/drop.gsc. radius: half the ledge's length.
    for i, (a, b, z) in enumerate(L.LEDGES):
        out.entity({'classname': 'script_struct', 'targetname': 'drop_ledge', 'script_int': i, 'radius': (b-a)/2,
                    'origin': place(((a+b)/2, sum(L.CRACK_Y)/2, z))})
    for light in L.LIGHTS:
        out.entity({'classname': 'light', 'PRIMARY_TYPE': 'PRIMARY_OMNI', 'PRIMARY_NOSHADOWMAP': 0, 'def': 'white_light',
                    '_color': ' '.join(map(number, light.colour)), 'origin': place(light.at), 'radius': light.radius,
                    'stops': light.stops, 'bulbRadius': 1, 'dirSpan': '100 100 100', 'falloffdistance': 12, 'far_edge': .9,
                    'fov_outer': 90, 'penumbraRadius': 3, 'roundness': .5, 'superellipse': '0.75 1 0.75 1', 'ENABLE_FALLOFF': 1,
                    'client_server': 'ClientSide', 'def_tile': '1 1', 'excludeDedicated': 'Off', 'shadowUpdate': 'Never',
                    'shadowmapScale': 1, 'volumetricSampleCount': 8, 'animmode': 'loop', 'animscale': 1, 'spawnflags': 66,
                    **{f'lightingstate{i}': 1 for i in range(1, 5)}})
    for thing in L.THINGS:
        keys = {k: place(v) if k == 'origin' else v for k, v in thing.keys.items()}
        out.entity(keys, [solid(s) for s in thing.solids])
    views = [(v.name, v.eye, look(v.eye, v.target)) for v in L.VIEWS]+([('top', top, '89.9 90 0')] if top else [])
    for i, (name, eye, angles) in enumerate(views):
        out.entity({'classname': 'script_struct', 'targetname': 'ravine_view', 'script_int': i, 'script_noteworthy': name,
                    'origin': place(eye), 'angles': angles})

    # Light and visibility volumes, as in the Mod Tools' template.
    # The sky's light reaches the ravine and down the drop. The dark arena and the rooms behind it have their own.
    ground, door = -L.WALL-8, L.ARENA_X[1]
    # Whoever looks from one into the other sees both in the light of where they stand. So the dark one starts at the last ledge of
    # the drop: from there the sun was seen on the arena's floor.
    foot, lintel = L.drop.WEST+30, L.DEEP+300
    for light, a, b in ((MOON, (*low[:2], ground), high), (MOON, (door, low[1], lintel), (*high[:2], ground)),
                        (MOON, (foot, *low[1:]), (*high[:2], lintel)), (f'{L.NAME}_deep', low, (door, high[1], ground)),
                        (f'{L.NAME}_deep', (door, *low[1:]), (foot, high[1], lintel))):
        out.entity({'classname': 'volume_sun', 'ssi': light, 'grid_density': 32, 'shadowBiasScale': 1, 'shadowSplitDistance': 2000,
                    'ssi1': light, 'streamLighting': 1}, [box(a, b)], 'sun_volume')
    # The eye must not get used to the dark rooms, or black turns grey. The light areas above cannot promise that (seen in the
    # game: it depended on where the player came from), these can.
    # The drop has one for each run: the light, the haze and the eye all go down together with the player.
    split = L.HALL_X[1]
    floors = [ground, *(z-60 for *_, z in L.LEDGES[1:-1]), low[2]]
    for ev, a, b in ((L.DEEP_LIGHT['ev'], (split, *low[1:]), (door, high[1], ground)), (L.HALL_EV, low, (split, high[1], ground)),
                     *((ev, (door, low[1], bottom), (*high[:2], top)) for ev, bottom, top in zip(L.DROP_EV, floors[1:], floors))):
        out.entity({'classname': 'volume_exposure', 'ev': ev, 'evmin': ev, 'evmax': ev, 'evcmp': 0, 'secondsLerpToDarker': 1,
                    'secondsLerpToLighter': 1, 'AUTO_PRIORITY': 1, 'BANK_1': 1, 'priority': 1, 'spawnflags': 2049},
                   [box(a, b)], 'exposure_volume')
    # Ricky's haze, with his settings (map/ravine/level.py): a glow all round and light scattered from the moon. In the drop only a
    # thinner copy of the first, and none in the closed rooms, or they would never be black.
    haze = {'fogtime': 1, 'AUTO_PRIORITY': 1, 'LIGHTSTATE_1': 1, 'LIGHTSTATE_2': 1, 'BANK_1': 1, 'BANK_2': 1}
    flags = 1 | 2 | 2048 | 4096 | 8192
    everywhere = lambda name: {k: name for k in ('fsi', 'fsi_1', 'fsi_2', 'fsi_3', 'fsi_4')}
    out.entity({'classname': 'volume_litfog', **everywhere(GLOW), **haze, 'ENABLE_SUN': 1, 'ENABLE_LIGHTS': 0,
                'ENABLE_PROBE_LOOKUP': 1, 'spawnflags': flags | 32 | 128}, [box((*low[:2], ground), high)], 'litfog_volume')
    for name, a, b in ((HAZE, (*low[:2], ground), high),
                       *((f'{L.NAME}_haze_{i}', (door, low[1], bottom), (*high[:2], top))
                         for i, (bottom, top) in enumerate(zip(floors[1:], floors)))):
        out.entity({'classname': 'volume_worldfog', **everywhere(name), **haze, 'DISABLE_FOG': 0, 'ENABLE_SUN_FOG': 0,
                    'spawnflags': flags}, [box(a, b)], 'fog')
    for name, at, yaw, size in models:
        out.entity({'classname': 'misc_model', 'origin': place(at), 'angles': f'0 {yaw} 0', 'model': name, 'modelscale': size,
                    'lightingstate1': 1})
    # His probes, one every 16 m: the haze takes its light from them.
    for i in range(8, 160, 16):
        out.entity({'classname': 'reflection_probe', 'origin': f'{i*L.ravine.UNITS} 0 160', 'radius': 2048, 'ao_power': 2,
                    'ao_range': 16, 'ao_strength': 1, 'blend_mins': '144 96 32', 'blend_maxs': '144 96 240', 'box': 1,
                    'client_server': 'ClientSide', 'debugColor': '1 1 1', 'debug_render_index_x': 64, 'exploderFade': 1,
                    'grid_density': 32, 'high_detail': 1, 'in_play_space': 1, 'name': f'ravine_probe_{i}', 'placement_offset': 72,
                    'size_min': '400 352 192', 'size_max': '400 352 640', 'volumetric': 1})
    for i, probe in enumerate(L.PROBES):    # the keys of the Mod Tools' template
        out.entity({'classname': 'reflection_probe', 'origin': place(probe.at), 'radius': probe.radius, 'ao_power': 2, 'ao_range': 16,
                    'ao_strength': 1, 'blend_maxs': '3 3 3', 'blend_mins': '3 3 3', 'box': 1, 'client_server': 'ClientSide',
                    'debugColor': '1 1 1', 'debug_render_index_x': 64, 'exploderFade': 1, 'grid_density': 16, 'high_detail': 1,
                    'in_play_space': 1, 'name': f'probe_{i}', 'placement_offset': 72, 'size_max': '72 72 72', 'size_min': '72 72 72'})
    # What can be seen from where is worked out for the places players can be, not for the whole sky.
    seen = []
    for areas in (('landing', 'wreckage', 'cliff'), ('pit',), ('arena',), ('hall', 'boss')):
        cells = [c for c in L.CELLS if c.area in areas]
        xs, ys = zip(*(p for c in cells for p in c.outline))
        floor = min(c.floor for c in cells)
        seen.append(box((min(xs), min(ys), floor-8), (max(xs), max(ys), min(max(c.top for c in cells), max(c.floor for c in cells)+1600))))
    out.entity({'classname': 'umbra_volume'}, seen, 'umbra_volume')
    a, b = bounds(world)
    out.entity({'classname': 'volume_fpstool'}, [box(a, b)], 'volume_fpstool')
    return out.text()


def main():
    target = Path(sys.argv[1] if len(sys.argv) > 1 else 'out/zm_ravine.map')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(build(), encoding='ascii', newline='\r\n')
    print(f'{target}: {len(solids())} solids, {target.stat().st_size//1024} kB')


if __name__ == '__main__':
    main()
