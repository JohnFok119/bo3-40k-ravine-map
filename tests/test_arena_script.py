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


def next_step(start, open_boxes):
    """next_step() in arena.gsc, from the clearing nearest to the zombie."""
    to_go = walk_distances(open_boxes or ['gate'])
    if to_go[start] == 0:
        return start
    return min(WAYS[start], key=lambda way: apart(start, way)+to_go[way])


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


class ArenaRoute(unittest.TestCase):
    def follow(self, start, open_boxes):
        targets = open_boxes or ['gate']
        nearest = min(shortest(start, t) for t in targets)
        here, walked, seen = start, 0, {start}
        while here not in targets:
            step = next_step(here, open_boxes)
            self.assertIn(step, WAYS[here], (start, open_boxes))
            self.assertNotIn(step, seen, (start, open_boxes))
            seen.add(step)
            walked += apart(here, step)
            here = step
        self.assertEqual(next_step(here, open_boxes), here)
        self.assertAlmostEqual(walked, nearest, msg=(start, open_boxes))

    def test_every_choice_of_boxes_leads_to_the_nearest_open_one(self):
        choices = list(itertools.combinations(MAY_HOLD_A_BOX, 4))
        self.assertEqual(len(choices), 70)
        for choice in choices:
            for count in range(1, 5):  # boxes fill one after another, so fewer stay open
                for still_open in itertools.combinations(choice, count):
                    for start in L.CLEARINGS:
                        self.follow(start, list(still_open))

    def test_all_full_leads_to_the_gate(self):
        for start in L.CLEARINGS:
            self.follow(start, [])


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
