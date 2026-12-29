"""Checks the dark arena scripts without the game. The walking rule is copied here and tried on the real layout."""
import heapq
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT/'mapgen'))
import layout as L

SCRIPTS = ROOT/'usermap'/'scripts'/'zm'
FILES = ['arena.gsc', 'arena.csc', 'flashlight.gsc', 'flashlight.csc']
TEXT = {name: (SCRIPTS/'ravine'/name).read_text(encoding='utf-8') for name in FILES}
SCRIPT = TEXT['arena.gsc']
ZONE = (ROOT/'usermap'/'zone_source'/'zm_ravine.zone').read_text(encoding='utf-8').split()
FX = ROOT/'usermap'/'fx'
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


CHOICES = [(name,) for name in MAY_HOLD_A_BOX]  # one box is awake at a time


class ArenaRoute(unittest.TestCase):
    def test_walking_distances_are_the_shortest(self):
        for open_boxes in [('gate',), *CHOICES]:
            to_go = walk_distances(open_boxes)
            for start in L.CLEARINGS:
                self.assertAlmostEqual(to_go[start], min(shortest(start, t) for t in open_boxes), msg=(start, open_boxes))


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

    def test_the_client_knows_it_too(self):
        for name in ('WEST', 'EAST', 'SOUTH', 'NORTH', 'FLOOR', 'ROOF', 'MARGIN'):
            line = re.search(rf'^#define ARENA_{name}\s+(-?\d+)', TEXT['arena.csc'], re.M)
            self.assertEqual(float(line[1]), self.define(f'ARENA_{name}'), name)

    def test_zone_lists_the_scripts_and_everything_they_precache(self):
        for file, text in TEXT.items():
            self.assertIn(f'scriptparsetree,scripts/zm/ravine/{file}', ZONE)
            defines = dict(re.findall(r'^#define (\w+)\s+"([^"]*)"', text, re.M))
            for kind, name in re.findall(r'^#precache\( "(\w+)", (\w+) \);', text, re.M):
                kind = {'model': 'xmodel', 'client_fx': 'fx'}.get(kind, kind)
                self.assertIn(f'{kind},{defines[name]}', ZONE)

    def test_the_zone_has_exactly_our_effects_and_they_exist(self):
        listed = {line.split(',')[1] for line in ZONE if line.startswith('fx,ravine/')}
        self.assertEqual(listed, {f'ravine/{f.stem}' for f in (FX/'ravine').glob('*.efx')})

    def test_the_map_scripts_start_it(self):
        server = (SCRIPTS/'zm_ravine.gsc').read_text(encoding='utf-8')
        self.assertIn('#using scripts\\zm\\ravine\\arena;', server)
        self.assertIn('level thread ravine_arena::main();', server)
        client = (SCRIPTS/'zm_ravine.csc').read_text(encoding='utf-8')
        self.assertIn('#using scripts\\zm\\ravine\\arena;', client)
        self.assertLess(client.index('ravine_arena::main();'), client.index('util::waitforclient'))

    def test_server_and_client_register_the_same_flashlight_field(self):
        fields = [re.search(r'clientfield::register\( (.*?), VERSION_SHIP, (\d+), "int"', TEXT[f]).groups()
                  for f in ('flashlight.gsc', 'flashlight.csc')]
        self.assertEqual(fields[0], fields[1])


class ArenaEffects(unittest.TestCase):
    def effect(self, name):
        return (FX/'ravine'/f'{name}.efx').read_text(encoding='latin-1')

    def test_a_pool_lasts_as_long_as_the_script_keeps_it(self):
        life = float(re.search(r'^#define POOL_LIFE\s+(\d+)', SCRIPT, re.M)[1])
        self.assertEqual(set(re.findall(r'lifeSpanMsec (\d+)', self.effect('blood_pool'))), {str(int(life*1000))})

    def test_lights_cast_no_shadows(self):
        for name in ('blood_pool', 'box_full', 'box_awake'):
            self.assertIn('PRIMARY_NOSHADOWMAP 1', self.effect(name))
            self.assertNotIn('PRIMARY_NOSHADOWMAP 0', self.effect(name))

    def test_nothing_is_drawn_as_a_line(self):
        # A line is drawn along the way it moves. Ours stand still, so as lines the zombies' eyes could not be seen at all.
        for path in (FX/'ravine').glob('*.efx'):
            self.assertIsNone(re.search(r'(?m)^\tline\s*$', path.read_text(encoding='latin-1')), path.name)

    def test_brackets_close(self):
        for path in (FX/'ravine').glob('*.efx'):
            text = path.read_text(encoding='latin-1')
            self.assertEqual(text.count('{'), text.count('}'), path.name)


if __name__ == '__main__':
    unittest.main()
