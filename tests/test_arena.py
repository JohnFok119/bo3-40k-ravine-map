"""Checks the dark arena's cave. Run: python -m unittest discover tests"""
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[1]/'mapgen'))
import arena as A  # noqa: E402
import build_map as B  # noqa: E402
import parts as P  # noqa: E402

EYE = P.DEEP+60


def corners(value, n):
    return value if isinstance(value, tuple) else (value,)*n


def in_the_way(x, y):
    """Rock that a standing player would bump into at this spot."""
    for rock in A.ROCKS:
        n = len(rock.outline)
        low, high = corners(rock.low, n), corners(rock.high, n)
        if min(low) < P.DEEP+2*P.PLAYER and max(high) > P.DEEP+18 and B.inside((x, y), list(rock.outline)):
            return rock


def crosses(a, b, outline):
    """Whether the straight line from a to b passes through a convex outline."""
    start, end = 0.0, 1.0
    for p, q in zip(outline, outline[1:]+outline[:1]):
        at_a, at_b = ((q[0]-p[0])*(v[1]-p[1])-(q[1]-p[1])*(v[0]-p[0]) for v in (a, b))
        if at_a < 0 and at_b < 0:
            return False
        if at_a < 0:
            start = max(start, at_a/(at_a-at_b))
        elif at_b < 0:
            end = min(end, at_a/(at_a-at_b))
    return start < end


class CaveSolids(unittest.TestCase):
    def test_not_too_many(self):
        self.assertLessEqual(len(A.ROCKS), 400)

    def test_no_slivers(self):
        """At least 16 thick, sideways and up and down."""
        for rock in A.ROCKS:
            n = len(rock.outline)
            self.assertGreaterEqual(A.width(list(rock.outline)), 16, rock)
            self.assertGreaterEqual(min(h-l for l, h in zip(corners(rock.low, n), corners(rock.high, n))), 16, rock)

    def test_tilted_faces_are_triangles(self):
        """A face is made from its first three corners, so more corners need one height."""
        for rock in A.ROCKS:
            for side in (rock.low, rock.high):
                if isinstance(side, tuple) and len(rock.outline) > 3:
                    self.assertEqual(len(set(side)), 1, rock)

    def test_stays_inside_the_arena_and_clear_of_heads(self):
        for rock in A.ROCKS:
            for x, y in rock.outline:
                self.assertTrue(P.ARENA_X[0] <= x <= P.ARENA_X[1] and P.ARENA_Y[0] <= y <= P.ARENA_Y[1], rock)
            low = corners(rock.low, len(rock.outline))
            self.assertTrue(set(low) == {P.DEEP} or min(low) >= P.DEEP+500, rock)  # Johnny, 2026-12-28: a higher ceiling


class CaveDoors(unittest.TestCase):
    def test_entrance_and_gate_are_open(self):
        """The whole width of each doorway, from the wall to the middle of its clearing."""
        for name, wall, (south, north) in (('entrance', P.ARENA_X[1]-1, P.CRACK_Y), ('gate', P.ARENA_X[0]+1, P.GATE_Y)):
            middle = A.CLEARINGS[name][0]
            for i in range(21):
                x = wall+(middle-wall)*i/20
                for j in range(21):
                    y = south+1+(north-south-2)*j/20
                    self.assertIsNone(in_the_way(x, y), (name, round(x), round(y)))


class CaveRepeat(unittest.TestCase):
    def test_same_rock_every_time(self):
        self.assertEqual(A.carve()[0], A.ROCKS)


class CaveSight(unittest.TestCase):
    def test_most_other_clearings_are_out_of_sight(self):
        walls = [list(r.outline) for r in A.ROCKS
                 if min(corners(r.low, len(r.outline))) <= EYE <= max(corners(r.high, len(r.outline)))]
        names = list(A.CLEARINGS)
        apart = [(a, b) for i, a in enumerate(names) for b in names[i+1:] if (a, b) not in A.PATHS and (b, a) not in A.PATHS]
        hidden = [(a, b) for a, b in apart if any(crosses(A.CLEARINGS[a], A.CLEARINGS[b], w) for w in walls)]
        self.assertGreaterEqual(len(hidden), math.ceil(.7*len(apart)), sorted(set(apart)-set(hidden)))


if __name__ == '__main__':
    unittest.main()
