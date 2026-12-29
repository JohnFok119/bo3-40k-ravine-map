"""Area 5, the dark arena under the ravine: a cave of clearings joined by wide paths. For now an empty room.

CLEARINGS and PATHS are also the map the scripts use to turn blood towards a soul box, so every path must be walkable in a
straight line from the middle of one clearing to the middle of the next."""
from parts import ARENA_TOP, ARENA_X, ARENA_Y, DEEP, Block, Cell, Light, View, rect

CELLS = [Cell('arena', rect(ARENA_X[0], ARENA_Y[0], ARENA_X[1], ARENA_Y[1]), DEEP, ARENA_TOP, roof=True)]
ROCKS, SLOPES = [], []
# Name: middle of the clearing. 'entrance' is just inside the drop, 'gate' just before the library, the others may hold a box.
CLEARINGS = {'entrance': (6150, -25), 'c1': (5500, 1250), 'c2': (5400, -1200), 'c3': (4650, 150), 'c4': (4250, 1450),
             'c5': (4150, -1450), 'c6': (3450, 450), 'c7': (3000, 1480), 'c8': (3050, -1100), 'gate': (2600, 0)}
PATHS = [('entrance', 'c1'), ('entrance', 'c2'), ('entrance', 'c3'), ('c1', 'c4'), ('c1', 'c3'), ('c2', 'c5'), ('c2', 'c3'),
         ('c3', 'c6'), ('c4', 'c7'), ('c5', 'c3'), ('c5', 'c8'), ('c6', 'c7'), ('c6', 'c8'), ('c7', 'gate'), ('c8', 'gate')]
BLOCKS = [Block('Teleporter, dark arena', 'teleporter', (ARENA_X[0]+200, 330, DEEP), (128, 128, 4))]
LIGHTS = [Light((x, y, ARENA_TOP-60)) for x, y in CLEARINGS.values()]
JUMPS = {'arena': (*CLEARINGS['entrance'], DEEP, 180)}
WALK = [(*CLEARINGS[c], DEEP) for c in ('entrance', 'c1', 'c4', 'c7', 'c6', 'c3', 'c2', 'c5', 'c8', 'gate')]
VIEWS = [View('arena', (ARENA_X[1]-90, -900, DEEP+240), (ARENA_X[0]+200, 350, DEEP+60))]
