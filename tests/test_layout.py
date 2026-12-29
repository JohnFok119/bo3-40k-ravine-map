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
STAGES = [L.LANDING, L.WRECKAGE, L.CLIFF]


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


def columns(x, y):
    return [s for s in (spread(b, x, y) for b in SOLIDS) if s]


def inside_part(a, b, outline, slack=1.0):
    """The stretch of the line a-b inside an outline, as two fractions, or None."""
    start, end = 0.0, 1.0
    for p, q in zip(outline, outline[1:]+outline[:1]):
        size = math.dist(p, q)
        n = ((p[1]-q[1])/size, (q[0]-p[0])/size)  # points into the room
        da, db = ((v[0]-p[0])*n[0]+(v[1]-p[1])*n[1]+slack for v in (a, b))
        if da < 0 and db < 0:
            return None
        if da < 0:
            start = max(start, da/(da-db))
        elif db < 0:
            end = min(end, da/(da-db))
    return (start, end) if start <= end else None


def sees(eye, point, rooms):
    """True when the straight line from eye to point stays inside the given floor outlines."""
    reach = 0.0
    for start, end in sorted(filter(None, (inside_part(eye, point, r) for r in rooms))):
        if start > reach+1e-9:
            return False
        reach = max(reach, end)
    return reach >= 1-1e-9


def spots(outline, step):
    xs, ys = zip(*outline)
    return [(x, y) for x in range(int(min(xs))+step//2, int(max(xs)), step) for y in range(int(min(ys))+step//2, int(max(ys)), step)
            if B.inside((x, y), outline, 5)]


class Rooms(unittest.TestCase):
    def test_outlines_bulge_outward_and_run_counter_clockwise(self):
        for cell in L.CELLS:
            self.assertTrue(B.is_convex(list(cell.outline)), cell)
        for slope in L.SLOPES:
            self.assertTrue(B.is_convex([c[:2] for c in slope.corners]), slope)

    def test_rooms_do_not_overlap(self):
        for i, a in enumerate(L.CELLS):
            for b in L.CELLS[i+1:]:
                if a.floor < b.top and b.floor < a.top:
                    self.assertLess(B.overlap(list(a.outline), list(b.outline)), .5, (a, b))

    def test_sizes_agreed_with_johnny(self):
        def sides(outline):
            return sorted({round(math.dist(a, b)) for a, b in zip(outline, outline[1:]+outline[:1])})
        for stage in STAGES:
            for side in sides(stage):
                self.assertAlmostEqual(side, 1200, delta=2)
        self.assertEqual({c.top-c.floor for c in L.CELLS if c.area in ('landing', 'wreckage', 'cliff')}, {1800})
        xs, ys = zip(*L.PIT)
        self.assertEqual((max(xs)-min(xs), max(ys)-min(ys), L.DEEP), (900, 900, -1500))
        self.assertEqual(sides(L.ARENA), [2000])
        self.assertEqual(sides(L.HALL), [320, 1800])
        self.assertEqual([c.top-c.floor for c in L.CELLS if c.outline == L.HALL], [1200])
        self.assertAlmostEqual(max(x for x, _ in L.BOSS)-min(x for x, _ in L.BOSS), 2400, delta=2)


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

    def test_no_spot_sees_two_full_stages(self):
        ravine = [c.outline for c in L.CELLS if c.area in ('landing', 'wreckage', 'cliff')]
        targets = [spots(s, 200) for s in STAGES]
        worst = 0
        for room in ravine:
            for eye in spots(room, 80):
                seen = sorted(sum(sees(eye, p, ravine) for p in t)/len(t) for t in targets)
                worst = max(worst, seen[-2])
        print(f'\nmost of a second stage visible from any spot: {worst:.0%}')
        self.assertLess(worst, .75)


class Walking(unittest.TestCase):
    def test_the_walk_has_ground_and_headroom_all_the_way(self):
        z = L.WALK[0][2]
        for a, b in zip(L.WALK, L.WALK[1:]):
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
        self.assertAlmostEqual(z, L.DEEP, delta=8)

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
        for x, y, z, *_ in [*L.START, *L.JUMPS.values()]:
            for dx in (-HALF, 0, HALF):
                for dy in (-HALF, 0, HALF):
                    here = columns(x+dx, y+dy)
                    self.assertTrue(any(abs(hi-z) < STEP for _, hi in here), (x, y))
                    self.assertFalse([s for s in here if s[0] < z+L.PLAYER and s[1] > z+STEP], (x, y))


class File(unittest.TestCase):
    text = B.build()

    def test_same_layout_same_file(self):
        self.assertEqual(self.text, B.build())

    def test_every_face_points_into_its_solid(self):
        for brush in SOLIDS:
            n = len(brush.outline)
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

    def test_every_paint_has_a_colour(self):
        used = set(re.findall(rf' {L.NAME}_(\w+) 128', self.text))
        self.assertEqual(used, set(L.COLOURS))


if __name__ == '__main__':
    unittest.main()
