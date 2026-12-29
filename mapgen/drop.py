"""Area 4, the drop: a narrow crack that players wall-run down, back and forth, always turning round at a ledge.

Measured in the game (tools/wallrun_test.py): on the wall a player stays level, 38 above where they jumped, at 285 a second.
A jump across 240 loses 180 (looking straight across) to 405 (looking 45 degrees along) and carries 300 to 570 further.
So every run is: jump to the north wall, run, jump across, land on the south wall lower down, run, step off onto the next ledge.
"""
from parts import CRACK_Y, DEEP, EDGE_X, EDGE_Y, RAVINE_TOP, WALL, Block, Cell, Light, Strip, View, rect

RUNS = 4
DOWN = -DEEP//RUNS                      # height lost in one run
WEST, EAST = EDGE_X+350, EDGE_X+1500    # the open part of the crack, between the ledges at both ends
FAR = EAST+250
UNDER = EDGE_X+2*WALL                   # the west ledges start here; the two walls between them and the arena fit in front
PIT = DEEP-300                          # the crack goes on below the last ledge, so nobody can simply fall to the exit
SOUTH, NORTH = CRACK_Y
MIDDLE = (SOUTH+NORTH)/2

CELLS = [
    Cell('pit', ((EDGE_X, EDGE_Y[0]), (WEST, SOUTH), (WEST, NORTH), (EDGE_X, EDGE_Y[1])), 0, RAVINE_TOP),
    Cell('pit', rect(WEST, SOUTH, FAR, NORTH), PIT, RAVINE_TOP),
    Cell('pit', rect(UNDER, SOUTH, WEST, NORTH), DEEP, -WALL),
    Cell('pit', rect(EDGE_X, SOUTH, UNDER, NORTH), DEEP, DEEP+300, roof=True),   # the way into the arena
]
# From the ravine floor down to the last one: west end, east end, height. Players must touch them in this order.
LEDGES = [(EDGE_X, WEST, 0)]+[(EAST, FAR, -DOWN*i) if i % 2 else (UNDER, WEST, -DOWN*i) for i in range(1, RUNS+1)]
BLOCKS = [Block(f'Ledge {i}', 'carving', ((a+b)/2, MIDDLE, z-24), (b-a, NORTH-SOUTH, 24))
          for i, (a, b, z) in enumerate(LEDGES) if 0 < i < RUNS]


def _strips():
    for i in range(RUNS):
        z = LEDGES[i][2]
        for y, start, end, low, high in ((NORTH, 20, 480, z-40, z+190), (SOUTH, 420, 1090, z-DOWN+10, z-60)):
            x = (WEST+start, WEST+end) if i % 2 == 0 else (EAST-end, EAST-start)
            yield Strip(y, x, (low, high))


STRIPS = list(_strips())
SLOPES, ROCKS = [], []
LIGHTS = [Light(((WEST+EAST)/2, MIDDLE, -DOWN*i-225), 1300, 17) for i in range(RUNS)]
JUMPS = {'pit': (EDGE_X+60, MIDDLE, 0, 0)}
WALK = [(WEST-60, MIDDLE, DEEP), (EDGE_X+40, MIDDLE, DEEP)]
VIEWS = [View('pit', (UNDER+20, MIDDLE, DEEP+60), (EAST, MIDDLE, -DOWN)), View('pit-2', (EDGE_X+200, MIDDLE, 90), (EAST, MIDDLE, -DOWN))]
