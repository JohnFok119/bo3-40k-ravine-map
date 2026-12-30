"""Game objects of the drop, kept apart from its shape in drop.py. scripts/zm/ravine/drop.gsc moves them."""
from parts import CRACK_Y, DEEP, EDGE_X, WALL, Rock, Thing, rect

GATE_HIGH = 300     # the whole doorway between the last ledge and the arena; drop.gsc slides it this far down (GATE_SINK)
ENTRANCE = Thing({'classname': 'script_brushmodel', 'targetname': 'arena_entrance', 'DYNAMICPATH': 1, 'spawnflags': 1},
                 (Rock('barrier', rect(EDGE_X, CRACK_Y[0], EDGE_X+WALL, CRACK_Y[1]), DEEP, DEEP+GATE_HIGH),))
THINGS = [ENTRANCE]
