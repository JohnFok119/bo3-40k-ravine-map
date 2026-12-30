"""Checks the ravine's barriers, spawn points, shops and round script without the game."""
import math
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build_map as B  # noqa: E402
import layout as L  # noqa: E402
import rounds as R  # noqa: E402
import rounds_test  # noqa: E402
import testmap  # noqa: E402

SCRIPTS = ROOT/'usermap'/'scripts'/'zm'
SCRIPT = (SCRIPTS/'ravine'/'rounds.gsc').read_text(encoding='utf-8')
START = (SCRIPTS/'zm_ravine.gsc').read_text(encoding='utf-8')
ZONE = (ROOT/'usermap'/'zone_source'/'zm_ravine.zone').read_text(encoding='utf-8')


def define(name):
    return float(re.search(rf'^#define {name}\s+(-?\d+)', SCRIPT, re.M)[1])


def things(classname, **keys):
    return [t for t in R.THINGS if t.keys['classname'] == classname and t.keys.items() >= keys.items()]


def spawns(area):
    return things('script_struct', targetname=f'{area}_zone_spawners')


def wall_distance(x, y):
    """How far a spot inside the ravine is from the nearest of its two long walls."""
    best = math.inf
    for cell in L.ravine.CELLS:
        south_west, south_east, north_east, north_west = cell.outline
        for a, b in ((south_west, south_east), (north_west, north_east)):
            t = max(0, min(1, ((x-a[0])*(b[0]-a[0])+(y-a[1])*(b[1]-a[1]))/math.dist(a, b)**2))
            best = min(best, math.dist((x, y), (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)))
    return best


class Barriers(unittest.TestCase):
    def solid(self, name):
        thing, = things('script_brushmodel', targetname=name)
        return thing

    def test_both_close_the_whole_width_and_can_be_bought(self):
        for flag, x, cost in (('barrier_a', 1800, 750), ('barrier_b', 3480, 1250)):
            solid = self.solid(f'ravine_{flag}')
            self.assertEqual((solid.keys['script_noteworthy'], solid.keys['DYNAMICPATH']), ('clip', 1))
            paint, clip = solid.solids
            self.assertEqual((paint.area, paint.low, paint.high, clip.area, clip.low), ('barrier', 0, 100, 'clip', 100))
            self.assertGreaterEqual(clip.high, 300)
            for side in (1, -1):
                for edge in (x-8, x+8):
                    self.assertTrue(B.inside((edge, R.face(edge, side)-side), list(paint.outline)), (flag, side, edge))
            trigger, = things('trigger_use', script_flag=flag)
            self.assertEqual((trigger.keys['targetname'], trigger.keys['target'], trigger.keys['zombie_cost']),
                             ('zombie_debris', f'ravine_{flag}', cost))
            self.assertEqual(trigger.solids[0].area, 'trigger')

    def test_the_pit_gate_covers_the_mouth_and_is_not_for_sale(self):
        gate, = self.solid('ravine_pit_gate'),
        paint, clip = gate.solids
        self.assertEqual((paint.high, clip.area, clip.high), (200, 'clip_player', 1200))
        for y in L.EDGE_Y:
            for x in (6341, 6399):
                self.assertTrue(B.inside((x, y*.999), list(paint.outline)), (x, y))
        self.assertFalse([t for t in things('trigger_use') if t.keys['target'] == 'ravine_pit_gate'])


class Spawns(unittest.TestCase):
    def floor(self, area):
        return [t.keys['origin'] for t in spawns(area) if 'script_parameters' not in t.keys]

    def test_each_zone_has_floor_spots_spread_along_it(self):
        for area, (west, east) in R.ZONES.items():
            spots = self.floor(area)
            self.assertEqual(len(spots), 14, area)
            xs = sorted(x for x, _, _ in spots)
            self.assertTrue(west < xs[0] and xs[-1] < east, area)
            self.assertLess(max(b-a for a, b in zip(xs, xs[1:])), 2*(east-west)/14+80, area)

    def test_floor_spots_are_in_the_open(self):
        solid = [B.Brush(r.outline, r.low, r.high, '') for r in L.ROCKS]
        solid += [B.Brush(B.block_outline(b), b.at[2], b.at[2]+b.size[2], '') for b in L.BLOCKS]
        solid += [B.Brush(s.outline, s.low, s.high, '') for t in things('script_brushmodel') for s in t.solids]
        for area in R.ZONES:
            for x, y, z in self.floor(area):
                self.assertEqual(z, 0)
                self.assertGreaterEqual(wall_distance(x, y), 59.9, (area, x, y))
                self.assertFalse([s for s in solid if s.low[0] < 72 and s.high[0] > 0 and B.inside((x, y), s.outline, -20)], (area, x, y))

    def test_two_shelves_a_zone_with_the_stock_jump_down(self):
        for area in R.ZONES:
            walls = things('script_struct', targetname=f'{area}_zone_spawners', script_parameters='wall')
            self.assertEqual(len(walls), 2, area)
            for riser in walls:
                x, y, z = riser.keys['origin']
                shelf, = [c for c in R.CELLS if B.inside((x, y), list(c.outline), 20)]
                self.assertEqual((z, shelf.floor), (160, 160))
                jump = min(things('misc_prefab', model=R.JUMP_DOWN), key=lambda t: math.dist(t.keys['origin'][:2], (x, y)))
                self.assertAlmostEqual(math.dist(jump.keys['origin'][:2], (x, y)), R.SHELF_RISE, delta=1)
                # The prefab goes off its ledge northward when unturned: that must lead away from the wall.
                way = math.radians(float(jump.keys['angles'].split()[1])+90)
                lip = jump.keys['origin']
                self.assertLess(wall_distance(*lip[:2]), 1)
                self.assertAlmostEqual(math.dist((lip[0]+48*math.cos(way), lip[1]+48*math.sin(way)), (x, y)), 48+R.SHELF_RISE, delta=1)

    def test_the_game_reads_them_as_risers(self):
        for area in R.ZONES:
            for thing in spawns(area):
                self.assertEqual((thing.keys['script_noteworthy'], thing.keys['script_string']), ('riser_location', 'find_flesh'))

    def test_wherever_a_player_stands_a_fair_spot_is_near(self):
        """With only the zones opened so far, some spot is far enough to use and near enough to matter."""
        ends = [east for _, east in R.ZONES.values()]
        for x in range(60, L.EDGE_X-40, 40):
            opened = next(i for i, east in enumerate(ends) if x <= east)
            spots = [s for area in list(R.ZONES)[:opened+1] for s in self.floor(area)]
            here = (x, (R.face(x, 1)+R.face(x, -1))/2, 0)
            self.assertTrue([s for s in spots if define('SPAWN_NEVER_WITHIN') <= math.dist(s, here) <= 1700], x)


class Shops(unittest.TestCase):
    def test_every_shop_is_on_its_wall_and_looks_into_the_ravine(self):
        wanted = {f'{R.CORE}spawnable_weapon_{w}.map': (m, side, R.NORTH_FACING) for w, m, side in R.WALL_GUNS}
        wanted |= {f'{R.CORE}{R.MACHINES[p]}.map': (m, side, R.SOUTH_FACING) for p, m, side in R.PERKS}
        self.assertEqual(len(wanted), 5)
        boxes = [(f'{R.CORE}buyable_magic_box_start.map', m, side, R.NORTH_FACING) for _, m, side in R.BOXES]
        for model, m, side, facing in [(k, *v) for k, v in wanted.items()]+boxes:
            here = [t for t in things('misc_prefab', model=model) if abs(t.keys['origin'][0]-m*L.ravine.UNITS) < 40
                    and side*t.keys['origin'][1] > side*R.face(m*L.ravine.UNITS, side)-40]
            self.assertEqual(len(here), 1, (model, m))
            x, y, z = here[0].keys['origin']
            self.assertEqual(z, 0)
            self.assertLess(wall_distance(x, y), 30)
            way = math.radians(float(here[0].keys['angles'].split()[1])+facing)
            self.assertGreater(wall_distance(x+40*math.cos(way), y+40*math.sin(way)), 35, model)

    def test_the_box_starts_in_the_wreckage_and_has_one_other_place(self):
        structs = things('script_struct', targetname='treasure_chest_use')
        self.assertEqual([t.keys['script_noteworthy'] for t in structs], ['start_chest', 'chest_2'])
        self.assertTrue(1800 < structs[0].keys['origin'][0] < 3480 < structs[1].keys['origin'][0])
        for struct in structs:
            box, = things('zbarrier_zmcore_MagicBox', script_noteworthy=struct.keys['script_noteworthy']+'_zbarrier')
            self.assertEqual((box.keys['origin'], box.keys['angles']), (struct.keys['origin'], struct.keys['angles']))

    def test_the_grey_stand_ins_are_gone(self):
        names = [b.name for b in L.ravine.BLOCKS]
        self.assertFalse([n for n in names if any(word in n for word in ('gun', 'Revive', 'Juggernog', 'Cola', 'box'))], names)

    def test_hall_machines_stand_where_they_are_told(self):
        perk, pap = R.hall_machines({'Deadshot': (100, 200, -1800, 270), 'Pack-a-Punch': (300, 0, -1800, 180)})
        self.assertEqual((perk.keys['origin'], perk.keys['angles']), ((100, 200, -1800), '0 0 0'))
        self.assertEqual(pap.keys['angles'], '0 0 0')
        self.assertIn('weapon_upgrade', pap.keys['model'])


class Script(unittest.TestCase):
    def test_the_map_starts_it_and_the_zone_lists_it(self):
        self.assertIn('scriptparsetree,scripts/zm/ravine/rounds.gsc', ZONE.split())
        self.assertIn('#using scripts\\zm\\ravine\\rounds;', START)
        self.assertIn('ravine_rounds::main();', START)
        self.assertLess(START.index('level thread ravine_arena::main();'), START.index('ravine_rounds::main();'))

    def test_dog_rounds_every_five(self):
        """Johnny, 2026-12-29. The stock script starts them, so ours has to speak first."""
        dogs = (SCRIPTS/'ravine'/'dogs.gsc').read_text(encoding='utf-8')
        self.assertRegex(dogs, r'#define DOG_ROUND_EVERY\s+5\b')
        self.assertIn('level.dog_rounds_allowed = 1;', dogs)
        self.assertLess(START.index('ravine_dogs::main();'), START.index('zm_usermap::main();\n\n'))
        self.assertIn('scriptparsetree,scripts/zm/ravine/dogs.gsc', ZONE.split())
        dog, = things('actor_spawner_zm_factory_zombie_dog')
        self.assertEqual(dog.keys['script_noteworthy'], 'zombie_dog_spawner')

    def test_the_zones_open_in_the_order_of_the_flags(self):
        chain = re.findall(r'add_adjacent_zone\( "(\w+)_zone", "(\w+)_zone", "(\w+)" \)', SCRIPT)
        areas = list(L.TITLES)
        self.assertEqual([(a, b) for a, b, _ in chain], list(zip(areas, areas[1:])))
        self.assertEqual([f for *_, f in chain], ['barrier_a', 'barrier_b', 'pit_open', 'descent_done', 'dark_cleared', 'boss_started'])
        self.assertIn('manage_zones( Array( "landing_zone" ) )', SCRIPT)
        listed = re.search(r'areas = Array\((.*?)\);', SCRIPT)[1]
        self.assertEqual(re.findall(r'"(\w+)"', listed), areas)
        self.assertEqual(define('PIT_ROUND'), 10)

    def test_the_developer_jump_opens_the_way_first(self):
        dev = (SCRIPTS/'ravine'/'dev.gsc').read_text(encoding='utf-8')
        self.assertIn('ravine_rounds::open_up_to( spot.script_noteworthy );', dev)


class InGameTest(unittest.TestCase):
    def test_the_test_script_takes_the_developer_scripts_place(self):
        usermap = ROOT/'usermap'
        data = {f'usermaps/zm_ravine/{p.relative_to(usermap).as_posix()}': p.read_bytes() for p in usermap.rglob('*') if p.is_file()}
        out = testmap.files(data, 'rounds_test', rounds_test.script(), 'zm_ravine')
        self.assertIn(b'level thread rounds_test::main();', out['usermaps/zm_ravine/scripts/zm/zm_ravine.gsc'])
        self.assertNotIn(b'__PLACES__', out['usermaps/zm_ravine/scripts/zm/ravine/rounds_test.gsc'])


if __name__ == '__main__':
    unittest.main()
