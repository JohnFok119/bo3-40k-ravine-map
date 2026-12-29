"""Checks the dark arena's game objects without the game: rise spots, soul box spots and the gate."""
import collections
import math
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

sys.path.insert(0, str(Path(__file__).parents[1]/'mapgen'))
import arena as A  # noqa: E402
import arena_things as T  # noqa: E402
import build_map as B  # noqa: E402
import layout as L  # noqa: E402
import parts as P  # noqa: E402


def named(targetname):
    return [t for t in T.THINGS if t.keys['targetname'] == targetname]


def at(thing):
    return thing.keys['origin'][:2]


class Risers(unittest.TestCase):
    def test_about_sixty_in_every_clearing(self):
        spots = [at(t) for t in named('arena_zone_spawners')]
        self.assertTrue(50 <= len(spots) <= 70, len(spots))
        for name, middle in A.CLEARINGS.items():
            self.assertTrue(any(math.dist(middle, s) <= T.CLEARING_REACH for s in spots), name)

    def test_clear_of_solids_and_boxes(self):
        solids, boxes = T.obstacles(), [spot[:2] for spot in T.box_spots().values()]
        for thing in named('arena_zone_spawners'):
            spot = at(thing)
            self.assertGreaterEqual(min((T.from_outline(spot, o) for o in solids), default=math.inf), T.RISER_CLEAR, spot)
            self.assertGreaterEqual(min(math.dist(spot, b) for b in boxes), T.RISER_FROM_BOX, spot)

    def test_keys_the_game_reads(self):
        for thing in named('arena_zone_spawners'):
            self.assertEqual((thing.keys['script_noteworthy'], thing.keys['script_string'], thing.keys['origin'][2]),
                             ('riser_location', 'find_flesh', P.DEEP))

    def test_shapes_and_blocks_are_solids_too(self):
        shape = SimpleNamespace(points=((3000, 0, P.DEEP), (3200, 100, P.DEEP+200)))
        high = SimpleNamespace(points=((4000, 0, P.DEEP+500), (4100, 100, P.DEEP+600)))
        with mock.patch.object(A, 'SHAPES', (shape, high), create=True), mock.patch.object(A, 'ROCKS', []), \
                mock.patch.object(A, 'BLOCKS', [P.Block('wall', 'ruin', (5000, 0, P.DEEP), (200, 20, 100), 90)]):
            outlines = T.obstacles()
        self.assertEqual(len(outlines), 2)
        self.assertEqual(T.from_outline((3100, 50), outlines[1]), 0)
        self.assertAlmostEqual(T.from_outline((5070, 0), outlines[0]), 60, delta=1)


class Boxes(unittest.TestCase):
    def test_every_spot_has_a_struct_and_a_solid(self):
        spots = T.box_spots()
        self.assertEqual(sorted(spots), T.BOX_NAMES)
        for targetname in ('arena_box', 'arena_box_clip'):
            self.assertEqual(sorted(t.keys['script_noteworthy'] for t in named(targetname)), T.BOX_NAMES)
        for thing in named('arena_box'):
            self.assertEqual(at(thing), spots[thing.keys['script_noteworthy']][:2])

    def test_in_the_middle_of_a_room_with_three_to_five_ways_in(self):
        """Johnny, 2026-12-29: a box is not tucked into a wall; there is open floor on every side of it."""
        for name, spot in T.box_spots().items():
            middle = A.CLEARINGS[name]
            self.assertEqual(spot[:2], middle)
            self.assertTrue(3 <= sum(name in path for path in A.PATHS) <= 5, name)
            self.assertGreaterEqual(min(T.from_outline(middle, o) for o in T.obstacles()), 350, name)

    def test_solids_can_cut_paths(self):
        for thing in (*named('arena_box_clip'), *named('library_gate')):
            self.assertEqual((thing.keys['classname'], thing.keys['spawnflags']), ('script_brushmodel', 1))


class Gate(unittest.TestCase):
    def test_fills_the_doorway(self):
        (gate,) = named('library_gate')
        (solid,) = gate.solids
        xs, ys = zip(*solid.outline)
        self.assertEqual(((min(xs), max(xs)), (min(ys), max(ys)), solid.low, solid.high),
                         ((2300, 2400), P.GATE_Y, P.DEEP, P.DEEP+240))
        self.assertEqual(solid.area, 'barrier')


class Map(unittest.TestCase):
    def test_the_things_are_in_the_map(self):
        text = B.build()
        counts = collections.Counter(t.keys['targetname'] for t in T.THINGS)
        for targetname, count in counts.items():
            extra = 1 if targetname == 'arena_zone_spawners' else 0  # build_map puts one dog spot in every zone
            self.assertEqual(text.count(f'"targetname" "{targetname}"'), count+extra, targetname)
        self.assertIn(' clip 128 128', text)
        self.assertTrue(all(t in L.THINGS for t in T.THINGS))


if __name__ == '__main__':
    unittest.main()
