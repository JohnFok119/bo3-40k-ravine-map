"""Checks the dark arena script without the game. Its route rule is copied here and tried on the real layout."""
import heapq
import itertools
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT/'mapgen'))
import layout as L

SCRIPT = (ROOT/'usermap'/'scripts'/'zm'/'ravine'/'arena.gsc').read_text(encoding='utf-8')
MAY_HOLD_A_BOX = [f'c{i}' for i in range(1, 9)]
# The same list the generator writes into each clearing's script_string.
WAYS = {name: [b if a == name else a for a, b in L.PATHS if name in (a, b)] for name in L.CLEARINGS}


def apart(a, b):
    return math.dist(L.CLEARINGS[a], L.CLEARINGS[b])


def walk_distances(targets):
    """walk_distances() in arena.gsc: repeat until no clearing finds a shorter way."""
    to_go = dict.fromkeys(targets, 0)
    shorter = True
    while shorter:
        shorter = False
        for name in L.CLEARINGS:
            for way in WAYS[name]:
                if way in to_go and apart(name, way)+to_go[way] < to_go.get(name, math.inf):
                    to_go[name] = apart(name, way)+to_go[way]
                    shorter = True
    return to_go


def corners(value, n):
    return value if isinstance(value, tuple) else (value,)*n


EYE = L.DEEP+120
WALLS = [list(r.outline) for r in L.ROCKS
         if min(corners(r.low, len(r.outline))) <= EYE <= max(corners(r.high, len(r.outline)))]


def open_line(a, b):
    """BulletTracePassed: no rock between two spots at eye height."""
    for outline in WALLS:
        start, end = 0.0, 1.0
        for p, q in zip(outline, outline[1:]+outline[:1]):
            at_a, at_b = ((q[0]-p[0])*(v[1]-p[1])-(q[1]-p[1])*(v[0]-p[0]) for v in (a, b))
            if at_a < 0 and at_b < 0:
                break
            if at_a < 0:
                start = max(start, at_a/(at_a-at_b))
            elif at_b < 0:
                end = min(end, at_a/(at_a-at_b))
        else:
            if start < end:
                return False
    return True


def shortest(start, end):
    """A second way of finding the distance, to check the first against."""
    queue, seen = [(0, start)], set()
    while queue:
        length, here = heapq.heappop(queue)
        if here == end:
            return length
        if here not in seen:
            seen.add(here)
            for way in WAYS[here]:
                heapq.heappush(queue, (length+apart(here, way), way))
    raise AssertionError(f'no way from {start} to {end}')


CHOICES = [c for n in range(1, 5) for c in itertools.combinations(MAY_HOLD_A_BOX, n)]  # boxes that are still open


class ArenaRoute(unittest.TestCase):
    def test_walking_distances_are_the_shortest(self):
        self.assertEqual(sum(len(c) == 4 for c in CHOICES), 70)
        for open_boxes in [('gate',), *CHOICES]:
            to_go = walk_distances(open_boxes)
            for start in L.CLEARINGS:
                self.assertAlmostEqual(to_go[start], min(shortest(start, t) for t in open_boxes), msg=(start, open_boxes))


class ArenaBlood(unittest.TestCase):
    def test_following_the_blood_reaches_an_open_box(self):
        """From spots all over the paths and clearings: every step is an open line and leads closer, so nobody walks in circles."""
        spots = [tuple(p+(q-p)*i/6+side for p, q, side in zip(L.CLEARINGS[a], L.CLEARINGS[b], (dx, dy)))
                 for a, b in L.PATHS for i in range(7) for dx, dy in ((0, 0), (85, 0), (0, -85))]
        lines = {(s, n): open_line(s, m) for s in {*spots, *L.CLEARINGS.values()} for n, m in L.CLEARINGS.items()}
        for open_boxes in [('gate',), *CHOICES]:
            to_go = walk_distances(open_boxes)

            def step(spot):
                return min((math.dist(spot, m)+to_go[n], n) for n, m in L.CLEARINGS.items()
                           if (to_go[n] == 0 or math.dist(spot, m) >= 200) and lines[spot, n])[1]
            for spot in spots:
                here, left = step(spot), math.inf
                while to_go[here] > 0:
                    self.assertLess(to_go[here], left, (spot, open_boxes))
                    left = to_go[here]
                    here = step(L.CLEARINGS[here])


class ArenaWiring(unittest.TestCase):
    def define(self, name):
        return float(re.search(rf'^#define {name}\s+(-?\d+)', SCRIPT, re.M)[1])

    def test_the_script_knows_where_the_arena_is(self):
        self.assertEqual((self.define('ARENA_WEST'), self.define('ARENA_EAST')), L.ARENA_X)
        self.assertEqual((self.define('ARENA_SOUTH'), self.define('ARENA_NORTH')), L.ARENA_Y)
        self.assertEqual((self.define('ARENA_FLOOR'), self.define('ARENA_ROOF')), (L.DEEP, L.ARENA_TOP))

    def test_boxes_may_only_stand_in_c1_to_c8(self):
        listed = re.search(r'array::randomize\( Array\((.*?)\) \)', SCRIPT)[1]
        self.assertEqual(re.findall(r'"(\w+)"', listed), MAY_HOLD_A_BOX)
        self.assertEqual(set(L.CLEARINGS), {'entrance', 'gate', *MAY_HOLD_A_BOX})

    def test_zone_lists_the_script_and_everything_it_precaches(self):
        zone = (ROOT/'usermap'/'zone_source'/'zm_ravine.zone').read_text(encoding='utf-8').split()
        self.assertIn('scriptparsetree,scripts/zm/ravine/arena.gsc', zone)
        defines = dict(re.findall(r'^#define (\w+)\s+"([^"]*)"', SCRIPT, re.M))
        for kind, name in re.findall(r'^#precache\( "(\w+)", (\w+) \);', SCRIPT, re.M):
            self.assertIn(f'{"xmodel" if kind == "model" else kind},{defines[name]}', zone)

    def test_the_map_script_starts_it(self):
        start = (ROOT/'usermap'/'scripts'/'zm'/'zm_ravine.gsc').read_text(encoding='utf-8')
        self.assertIn('#using scripts\\zm\\ravine\\arena;', start)
        self.assertIn('level thread ravine_arena::main();', start)
