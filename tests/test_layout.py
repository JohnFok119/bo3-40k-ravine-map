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
RAVINE = [c for c in L.CELLS if c.area in ('landing', 'wreckage', 'cliff') and c.outline != L.PIT_LIP]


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
        self.assertEqual({c.top-c.floor for c in RAVINE}, {4800})
        xs, ys = zip(*L.PIT)
        self.assertEqual((max(xs)-min(xs), max(ys)-min(ys), L.DEEP), (900, 900, -1500))
        self.assertEqual(sides(L.ARENA), [2000])
        self.assertEqual(sides(L.HALL), [320, 1800])
        self.assertEqual([c.top-c.floor for c in L.CELLS if c.outline == L.HALL], [1200])
        self.assertAlmostEqual(max(x for x, _ in L.BOSS)-min(x for x, _ in L.BOSS), 2400, delta=2)


class Ravine(unittest.TestCase):
    def test_one_long_straight_canyon(self):
        xs = [x for c in RAVINE for x, _ in c.outline]
        self.assertEqual((min(xs), max(xs)), (0, 9600))
        for c in RAVINE:  # the middle line never leaves a narrow strip, so the way ahead is always straight on
            for x in {x for x, _ in c.outline}:
                ys = [y for px, y in c.outline if px == x]
                self.assertLess(abs(sum(ys)/2), 100)

    def test_wide_enough(self):
        """Johnny, 2026-12-28: 600 was far too narrow."""
        area = sum(B.area2(list(c.outline))/2 for c in RAVINE)
        self.assertGreater(area/9600, 1100)
        for c in RAVINE:
            for x in {x for x, _ in c.outline}:
                ys = [y for px, y in c.outline if px == x]
                self.assertGreaterEqual(max(ys)-min(ys), 799)

    def test_every_later_room_is_on_the_same_line(self):
        for room in (L.PIT, L.ARENA, L.HALL, L.BOSS):
            ys = [y for _, y in room]
            self.assertAlmostEqual((min(ys)+max(ys))/2, 0, delta=1)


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
