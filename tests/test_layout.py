"""Checks the layout and the generated map without the game. Run: python -m unittest discover tests"""
import math
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]/'mapgen'))
import build_map as B
import layout as L

HALF = 15        # a player is 30 wide
STEP = 18        # tallest step a player walks up without jumping
SOLIDS = B.solids()
RAVINE = L.ravine.CELLS


def spread(brush, x, y):
    """Bottom and top of a solid at one spot, or None beside it."""
    if not B.inside((x, y), brush.outline):
        return None
    (ax, ay), (bx, by), (cx, cy) = brush.outline[:3]
    det = (bx-ax)*(cy-ay)-(cx-ax)*(by-ay)

    def at(z):
        gx = ((z[1]-z[0])*(cy-ay)-(z[2]-z[0])*(by-ay))/det
        gy = ((bx-ax)*(z[2]-z[0])-(cx-ax)*(z[1]-z[0]))/det
        return z[0]+gx*(x-ax)+gy*(y-ay)
    return at(brush.low), at(brush.high)


def tiles(brushes, size=200):
    """The solids near each spot, so a check at one spot need not look at all of them."""
    near = {}
    for b in brushes:
        xs, ys = zip(*b.outline)
        for i in range(math.floor((min(xs)-1)/size), math.floor((max(xs)+1)/size)+1):
            for j in range(math.floor((min(ys)-1)/size), math.floor((max(ys)+1)/size)+1):
                near.setdefault((i, j), []).append(b)
    return lambda x, y: near.get((math.floor(x/size), math.floor(y/size)), ())


NEAR = tiles(SOLIDS)


def columns(x, y):
    return [s for s in (spread(b, x, y) for b in NEAR(x, y)) if s]


class Rooms(unittest.TestCase):
    def test_outlines_bulge_outward_and_run_counter_clockwise(self):
        for cell in L.CELLS:
            self.assertTrue(B.is_convex(list(cell.outline)), cell)
        for slope in L.SLOPES:
            self.assertTrue(B.is_convex([c[:2] for c in slope.corners]), slope)
        for rock in L.ROCKS:
            self.assertTrue(B.is_convex(list(rock.outline)), rock)

    def test_rooms_do_not_overlap(self):
        for i, a in enumerate(L.CELLS):
            for b in L.CELLS[i+1:]:
                if a.floor < b.top and b.floor < a.top:
                    self.assertLess(B.overlap(list(a.outline), list(b.outline)), .5, (a, b))

    def test_sizes_agreed_with_johnny(self):
        def box(area):
            xs, ys = zip(*(p for c in L.CELLS if c.area == area for p in c.outline))
            return max(xs)-min(xs), max(ys)-min(ys)
        self.assertEqual(box('pit')[1], 360)     # the mouth, as wide as the ravine
        self.assertEqual(L.CRACK_Y[1]-L.CRACK_Y[0], 240)
        self.assertEqual(box('arena'), (4000, 4000))
        self.assertEqual({c.floor for c in L.CELLS if c.area in ('arena', 'hall')}, {L.DEEP})
        self.assertEqual(L.LEDGES[-1][2], L.DEEP)
        self.assertEqual(L.HALL_X[1]-L.HALL_X[0], 1800)
        self.assertAlmostEqual(max(x for x, _ in L.lower.BOSS)-min(x for x, _ in L.lower.BOSS), 2400, delta=2)

    def test_the_lower_level_stays_under_the_ravine_floor(self):
        """Ricky's floor and sky reach 128 down."""
        for c in L.CELLS:
            if c.area in ('arena', 'hall', 'boss'):
                self.assertLessEqual(c.top+L.WALL, -128, c)
                self.assertTrue(c.roof, c)


class Ravine(unittest.TestCase):
    def test_same_floor_plan_as_rickys(self):
        """Johnny, 2026-12-28: Ricky's width is okay. Read from his file, because importing it needs SciPy."""
        text = (Path(__file__).parents[1]/'map/ravine/terrain.py').read_text(encoding='utf-8')
        table = re.search(r'WIDTHS = \[(.*?)\n\]', text, re.S)[1]
        self.assertEqual(L.ravine.PROFILE, tuple((int(a), int(b)) for a, b in re.findall(r'\((\d+), (\d+)\)', table)))
        self.assertEqual(L.ravine.UNITS, int(re.search(r'^UNITS = (\d+)', text, re.M)[1]))


class Drop(unittest.TestCase):
    def test_every_run_loses_the_same_and_ends_next_to_the_arena(self):
        heights = [z for *_, z in L.LEDGES]
        self.assertEqual({a-b for a, b in zip(heights, heights[1:])}, {450})
        self.assertEqual(L.LEDGES[-1][0]-L.ARENA_X[1], 2*L.WALL)

    def test_ledges_can_be_stood_on(self):
        for i, (a, b, z) in enumerate(L.LEDGES):
            for x in (a+20, (a+b)/2, b-20):
                here = columns(x, sum(L.CRACK_Y)/2)
                self.assertTrue(any(abs(hi-z) < .1 for _, hi in here), i)
                self.assertFalse([s for s in here if s[0] < z+3*L.PLAYER and s[1] > z+1], i)

    def test_only_the_marked_strips_can_be_run_on(self):
        self.assertEqual(L.SURFACES, {'grip': 'rock'})
        grip = [b for b in SOLIDS if b.paint == 'grip']
        self.assertEqual(sorted((min(p[0] for p in b.outline), b.low[0]) for b in grip), sorted((s.x[0], s.z[0]) for s in L.STRIPS))

    def test_it_gets_darker_all_the_way_down(self):
        """Johnny, 2026-12-29: less and less light. Lamps, haze and the fixed brightness (higher is darker) all go one way."""
        lamps = [light.stops-ev for light, ev in zip(L.drop.LIGHTS, L.DROP_EV)]    # as bright as it looks, in steps of twice
        self.assertGreaterEqual(min(a-b for a, b in zip(lamps, lamps[1:])), .7)
        self.assertEqual(list(L.DROP_HAZE), sorted(L.DROP_HAZE, reverse=True))
        dark = [*L.DROP_EV, L.DEEP_LIGHT['ev']]
        self.assertEqual(dark, sorted(dark))
        self.assertEqual(len(lamps), len(L.DROP_EV))
        self.assertEqual(len(lamps), len(L.DROP_HAZE))

    def test_the_drops_script_knows_where_it_is(self):
        text = (Path(__file__).parents[1]/'usermap/scripts/zm/ravine/drop.gsc').read_text(encoding='utf-8')
        self.assertEqual(int(re.search(r'#define DROP_WEST\s+(\d+)', text)[1]), L.EDGE_X)


class Arena(unittest.TestCase):
    def test_eight_clearings_with_two_ways_out(self):
        self.assertEqual(sorted(L.CLEARINGS), sorted(['entrance', 'gate', *(f'c{i}' for i in range(1, 9))]))
        for name in L.CLEARINGS:
            self.assertGreaterEqual(sum(name in path for path in L.PATHS), 2, name)

    def test_paths_are_open_and_wide(self):
        """Johnny, 2026-12-28: no maze. Every path fits several players side by side, all the way, and has headroom."""
        solid = [B.solid(r) for r in (*L.ROCKS, *L.SHAPES)]
        solid += [B.Brush(B.block_outline(b), b.at[2], b.at[2]+b.size[2], '') for b in L.BLOCKS]
        near = tiles(solid)
        for a, b in L.PATHS:
            (ax, ay), (bx, by) = L.CLEARINGS[a], L.CLEARINGS[b]
            size = math.dist((ax, ay), (bx, by))
            nx, ny = (by-ay)/size, (ax-bx)/size
            for i in range(int(size//40)+1):
                for side in (-100, -50, 0, 50, 100):
                    x, y = ax+(bx-ax)*i*40/size+nx*side, ay+(by-ay)*i*40/size+ny*side
                    for s in near(x, y):
                        if (z := spread(s, x, y)) and z[1] > L.DEEP+STEP:
                            self.assertGreater(z[0], L.DEEP+2*L.PLAYER, (a, b, round(x), round(y)))

    def test_clearings_have_room_to_circle_zombies(self):
        near = tiles([B.solid(s) for s in (*L.ROCKS, *L.SHAPES)])
        for name in (f'c{i}' for i in range(1, 9)):
            cx, cy = L.CLEARINGS[name]
            for turn in range(0, 360, 10):
                for r in range(0, 351, 50):
                    x, y = cx+r*math.cos(math.radians(turn)), cy+r*math.sin(math.radians(turn))
                    for rock in near(x, y):
                        if z := spread(rock, x, y):
                            self.assertTrue(z[0] > L.DEEP+2*L.PLAYER or z[1] <= L.DEEP+STEP, (name, round(x), round(y)))


class Walls(unittest.TestCase):
    def test_no_wall_sticks_into_a_room(self):
        for brush in SOLIDS:
            if brush.note.endswith('wall'):
                self.assertFalse(B.hits_a_room(brush.outline, brush.low[0], brush.high[0], L.CELLS), brush.outline)

    def test_no_holes(self):
        """Just outside every room edge there is a solid or another room, from the floor to the top of the wall."""
        for cell in L.CELLS:
            outline = list(cell.outline)
            for a, b in zip(outline, outline[1:]+outline[:1]):
                size = math.dist(a, b)
                n = ((b[1]-a[1])/size, (a[0]-b[0])/size)
                for i in range(int(size//8)+1):
                    t = min(max(i*8, 1), size-1)/size
                    x, y = a[0]+(b[0]-a[0])*t+n[0]*2, a[1]+(b[1]-a[1])*t+n[1]*2
                    solid = columns(x, y)
                    rooms = [(c.floor, c.top) for c in L.CELLS if B.inside((x, y), list(c.outline), -.1)]
                    for z in range(int(cell.floor)+1, int(cell.top), 20):
                        self.assertTrue(any(lo-.1 <= z <= hi+.1 for lo, hi in solid+rooms), (cell.area, round(x), round(y), z))


class Walking(unittest.TestCase):
    def test_the_walk_has_ground_and_headroom_all_the_way(self):
        for walk in L.WALKS:
            z = walk[0][2]
            for a, b in zip(walk, walk[1:]):
                steps = max(1, int(math.dist(a[:2], b[:2])/8))
                for i in range(steps+1):
                    x, y = a[0]+(b[0]-a[0])*i/steps, a[1]+(b[1]-a[1])*i/steps
                    under = [s for dx in (-HALF, HALF) for dy in (-HALF, HALF) for s in columns(x+dx, y+dy)]
                    ground = max((hi for _, hi in under if hi <= z+STEP), default=None)
                    self.assertIsNotNone(ground, (x, y, z))
                    self.assertLessEqual(z-ground, STEP, ('drop', x, y, z, ground))
                    z = ground
                    blocked = [s for s in under if s[0] < z+L.PLAYER and s[1] > z+STEP]
                    self.assertFalse(blocked, ('blocked', x, y, z, blocked))
            self.assertAlmostEqual(z, walk[-1][2], delta=8)

    def test_ramps_can_be_walked(self):
        for slope in L.SLOPES:
            brush = B.Brush(slope.corners, 0, [c[2] for c in slope.corners], '')
            x, y = (sum(v)/len(v) for v in zip(*brush.outline))
            here = spread(brush, x, y)[1]
            steep = math.hypot(spread(brush, x+1, y)[1]-here, spread(brush, x, y+1)[1]-here)
            self.assertLess(math.degrees(math.atan(steep)), 35)

    def test_each_jump_lands_in_its_own_area(self):
        for area, (x, y, z, _) in L.JUMPS.items():
            here = {c.area for c in L.CELLS if B.inside((x, y), list(c.outline)) and c.floor-1 <= z < c.top}
            self.assertEqual(here, {area})

    def test_players_start_and_land_in_the_open(self):
        # Players sent to one place stand in the corners round its middle, see apart.gsc.
        script = (Path(B.__file__).parents[1]/'usermap/scripts/zm/ravine/apart.gsc').read_text(encoding='utf-8')
        off = int(re.search(r'#define APART\s+(\d+)', script)[1])
        self.assertGreater(2*off, 2*HALF)
        x0, x1, z = L.LEDGES[-1]
        pads = [b.at for b in L.BLOCKS if b.name.startswith('Teleporter')]
        self.assertEqual(len(pads), 2)
        spots = [*L.JUMPS.values(), *pads, ((x0+x1)/2, L.drop.MIDDLE, z)]
        for x, y, z, *_ in [*L.START, *((x+i*off, y+j*off, z) for x, y, z, *_ in spots for i in (-1, 1) for j in (-1, 1))]:
            for dx in (-HALF, 0, HALF):
                for dy in (-HALF, 0, HALF):
                    here = columns(x+dx, y+dy)
                    self.assertTrue(any(abs(hi-z) < STEP for _, hi in here), (x, y))
                    self.assertFalse([s for s in here if s[0] < z+L.PLAYER and s[1] > z+STEP], (x, y))


class File(unittest.TestCase):
    text = B.build()

    def test_same_layout_same_file(self):
        self.assertEqual(self.text, B.build())

    def test_rickys_rocks_night_and_haze_are_in_the_map(self):
        text = B.build([('cut_wall_left_0', (1, 2, 3), 180, 1.5)])
        self.assertIn('"model" "cut_wall_left_0"\n"modelscale" "1.5"', text)
        self.assertIn('"ssi" "cut_moon"', text)
        self.assertEqual(text.count('"classname" "volume_litfog"'), 1)
        self.assertEqual(text.count('"classname" "volume_worldfog"'), 1+len(L.DROP_HAZE))
        self.assertNotIn('default_day"', text)

    def test_every_face_points_into_its_solid(self):
        for brush in SOLIDS:
            n = len(brush.outline)
            if isinstance(brush, B.Hull):
                middle = [sum(v)/len(brush.points) for v in zip(*brush.points)]
            else:
                middle = [sum(p[0] for p in brush.outline)/n, sum(p[1] for p in brush.outline)/n, (sum(brush.low)+sum(brush.high))/(2*n)]
            for a, b, c in brush.planes():
                u, v = [q-p for p, q in zip(a, b)], [q-p for p, q in zip(a, c)]
                normal = (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0])
                self.assertGreater(sum(k*(m-p) for k, m, p in zip(normal, middle, a)), 0, brush.note)

    def test_every_area_has_a_zone_a_jump_and_a_picture(self):
        for area in L.TITLES:
            self.assertIn(f'"targetname" "{area}_zone"', self.text)
            self.assertIn(area, L.JUMPS)
            self.assertIn(area, [v.name for v in L.VIEWS])

    def test_every_area_keeps_its_walkable_floor(self):
        self.assertEqual(self.text.count('"classname" "node_pathnode"'), len({c.area for c in L.CELLS}))

    def test_every_paint_has_a_colour(self):
        used = set(re.findall(rf' {L.NAME}_(\w+) \d', self.text))
        self.assertLessEqual(used, set(L.COLOURS) | set(L.STONES))
        self.assertLessEqual(set(L.STONES), used)


if __name__ == '__main__':
    unittest.main()
