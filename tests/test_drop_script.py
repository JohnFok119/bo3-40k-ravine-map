"""Checks the rules of the drop without the game: the script's numbers against the layout, the entrance and the wiring."""
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build_map as B
import layout as L
import testmap

SCRIPT = (ROOT/'usermap'/'scripts'/'zm'/'ravine'/'drop.gsc').read_text(encoding='utf-8')
START = (ROOT/'usermap'/'scripts'/'zm'/'zm_ravine.gsc').read_text(encoding='utf-8')
ZONE = (ROOT/'usermap'/'zone_source'/'zm_ravine.zone').read_text(encoding='utf-8')
TEST_SCRIPT = (ROOT/'tools'/'fall_test.gsc').read_text(encoding='utf-8')


def define(name):
    return float(re.search(rf'^#define {name}\s+(-?[\d.]+)', SCRIPT, re.M)[1])


def entrance():
    things = [t for t in L.THINGS if t.keys.get('targetname') == 'arena_entrance']
    assert len(things) == 1
    return things[0]


class DropNumbers(unittest.TestCase):
    def test_the_drop_starts_where_the_map_says(self):
        self.assertEqual(define('DROP_WEST'), L.EDGE_X)

    def test_downed_players_lie_on_the_top_floor_close_to_the_edge(self):
        back = define('EDGE_BACK')
        self.assertTrue(60 <= back <= 90)
        west, east, height = L.LEDGES[0]
        self.assertEqual(height, 0)
        mouth = next(c for c in L.drop.CELLS if c.floor == 0)
        self.assertEqual(max(x for x, _ in mouth.outline), east)     # the edge they crawl over
        middle = sum(L.CRACK_Y)/2
        for number in range(4):                                      # the script's spread by entity number
            self.assertTrue(B.inside((east-back, middle+(number-1.5)*40), list(mouth.outline), 15), number)


class ArenaEntrance(unittest.TestCase):
    def test_it_fills_the_doorway_to_the_arena(self):
        solid = entrance().solids[0]
        xs, ys = zip(*solid.outline)
        self.assertEqual((min(xs), max(xs)), (L.EDGE_X, L.EDGE_X+L.WALL))
        self.assertEqual((min(ys), max(ys)), L.CRACK_Y)
        self.assertEqual((solid.low, solid.high), (L.DEEP, L.DEEP+define('GATE_SINK')))

    def test_it_is_in_the_map_as_its_own_object(self):
        self.assertIn('"arena_entrance"', B.build())
        self.assertEqual(entrance().keys['classname'], 'script_brushmodel')

    def test_the_last_ledge_is_in_front_of_it_and_not_in_it(self):
        self.assertGreater(L.LEDGES[-1][0], max(x for x, _ in entrance().solids[0].outline))


class DropWiring(unittest.TestCase):
    def test_the_cleanup_of_left_behind_zombies_is_built_in(self):
        self.assertIn('#using scripts\\zm\\zm_giant_cleanup_mgr;', START)
        self.assertIn('scriptparsetree,scripts/zm/zm_giant_cleanup_mgr.gsc', ZONE.split())

    def test_the_fall_test_takes_the_place_of_the_developer_script(self):
        data = {'usermaps/m/scripts/zm/zm_ravine.gsc': START.encode(), 'usermaps/m/zone_source/m.zone': ZONE.encode()}
        data = testmap.files(data, 'fall_test', TEST_SCRIPT, 'm')
        self.assertIn(b'level thread fall_test::main();', data['usermaps/m/scripts/zm/zm_ravine.gsc'])
        self.assertIn('#namespace fall_test;', data['usermaps/m/scripts/zm/ravine/fall_test.gsc'].decode())

    def test_the_fall_test_names_every_case_once_and_ends(self):
        names = re.findall(r'result\( "(\w+)"', TEST_SCRIPT)
        for name in set(names):
            self.assertLessEqual(names.count(name), 1 if name != 'bot_joins' else 2, name)
        self.assertIn('TEST ready', TEST_SCRIPT)
        self.assertIn('TEST done', TEST_SCRIPT)


if __name__ == '__main__':
    unittest.main()
