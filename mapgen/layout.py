"""The whole map: every area file put together. Sizes and positions live in the area files, what they share in parts.py."""
import arena
import arena_things
import drop
import drop_things
import journey
import lower
import ravine
import rounds
from parts import *  # noqa: F401,F403

AREAS = (ravine, drop, drop_things, arena, arena_things, lower, rounds, journey)


def _all(name):
    return [item for area in AREAS for item in getattr(area, name, ())]


CELLS, BLOCKS, SLOPES, ROCKS, SHAPES, LIGHTS, VIEWS, THINGS, PROBES = map(
    _all, ('CELLS', 'BLOCKS', 'SLOPES', 'ROCKS', 'SHAPES', 'LIGHTS', 'VIEWS', 'THINGS', 'PROBES'))
STRIPS, LEDGES = drop.STRIPS, drop.LEDGES
CARVING, TOP_VIEW, START, START_ANGLE = lower.CARVING, ravine.TOP_VIEW, ravine.START, ravine.START_ANGLE
JUMPS = {name: spot for area in AREAS for name, spot in getattr(area, 'JUMPS', {}).items()}
WALKS = [ravine.WALK, [*drop.WALK, *arena.WALK, *lower.WALK]]  # the drop itself cannot be walked, so the filmed walk skips it
CLEARINGS, PATHS = arena.CLEARINGS, arena.PATHS
TITLES = {'landing': '1 Landing zone', 'wreckage': '2 Wreckage', 'cliff': '3 Cliff edge', 'pit': '4 The drop',
          'arena': '5 Dark arena', 'hall': '6 Library hall', 'boss': '7 Boss room'}
