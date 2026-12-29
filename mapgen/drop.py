"""Area 4, the drop: a narrow crack that players wall-run down, back and forth, always turning round at a ledge.

Measured in the game (tools/wallrun_test.py): on the wall a player stays level, 38 above where they jumped, at 285 a second.
A jump across 240 loses 180 (looking straight across) to 405 (looking 45 degrees along) and carries 300 to 570 further.
So every run is: jump to the north wall, run, jump across, land on the south wall lower down, run, step off onto the next ledge.
"""
from random import Random

from parts import CRACK_Y, DEEP, EDGE_X, EDGE_Y, RAVINE_TOP, ROCK_TOP, WALL, Block, Cell, Light, Probe, Rock, Strip, View, lump, rect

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
BLOCKS = [Block(f'Ledge {i}', 'pillar', ((a+b)/2, MIDDLE, z-24), (b-a, NORTH-SOUTH, 24))
          for i, (a, b, z) in enumerate(LEDGES) if 0 < i < RUNS]


def _strips():
    for i in range(RUNS):
        z = LEDGES[i][2]
        for y, start, end, low, high in ((NORTH, 20, 480, z-40, z+190), (SOUTH, 420, 1090, z-DOWN+10, z-60)):
            x = (WEST+start, WEST+end) if i % 2 == 0 else (EAST-end, EAST-start)
            yield Strip(y, x, (low, high))


STRIPS = list(_strips())
SLOPES = []


# --- the look, from "What the film shows" (D1 to D4) in tasks/ravine/ARCHITECTURE.md -------------------------------------
def lip():
    """D1: stacked, uneven plates of rock along both sides of the mouth. The way to the edge stays 240 wide."""
    rng = Random('lip')
    for side, bank in ((1, EDGE_Y[1]), (-1, EDGE_Y[0])):
        for i in range(7):
            x = EDGE_X+34+i*40
            wall = bank+(((NORTH if side > 0 else SOUTH)-bank)*(x-EDGE_X)/(WEST-EDGE_X))
            room = max(abs(wall-(NORTH if side > 0 else SOUTH)), 14)
            for k in range(3):
                deep = room*(1-.22*k)
                yield lump('earth', (x+rng.uniform(-9, 9), wall-side*deep*.35, 7+k*13), (36-k*5, deep*.65, 11), f'{side} {i} {k}', 10)


def ribs():
    """D3: shallow upright ribs, only above the first run, where nobody touches the walls."""
    rng = Random('ribs')
    for side, wall in ((1, NORTH), (-1, SOUTH)):
        x = WEST+30
        while x < FAR-60:
            wide, out = rng.uniform(22, 70), rng.uniform(5, 16)
            y = sorted((wall, wall-side*out))
            yield Rock('earth', rect(round(x), y[0], round(x+wide), y[1]), 260+round(rng.uniform(0, 160)), RAVINE_TOP-round(rng.uniform(20, 120)))
            x += wide+rng.uniform(40, 130)


# Ricky's cliffs go on over the drop (tools/rock.py); this closes them off at the far end, deep in the haze.
END = Rock('cut_shale', rect(FAR+WALL, -1100, FAR+2*WALL, 1100), RAVINE_TOP, ROCK_TOP)
ROCKS, SHAPES = [*ribs(), END], list(lip())
# D4: dull yellow at the top, browner and darker with every run, nearly black at the bottom (Johnny, 2026-12-29: less and less
# light on the way down). One more in the first number is twice the light, one more in DROP_EV
# (parts.py) is half of it on screen. Together every run has a little over half the light of the one above.
LIGHTS = [Light(((WEST+EAST)/2, MIDDLE, -DOWN*i-225), 1300, stops, colour) for i, (stops, colour) in enumerate(
    ((12.9, (1, .86, .50)), (12.1, (1, .74, .40)), (11.3, (.95, .62, .32)), (10.6, (.85, .50, .28))))]
# The last ledge lies in the light area of the arena, where the lamps above do not count. Just enough to see each other.
LIGHTS.append(Light(((UNDER+WEST)/2, MIDDLE, DEEP+190), 420, 8, (.85, .50, .28)))
PROBES = [Probe(((WEST+EAST)/2, MIDDLE, -DOWN*i-200), 900) for i in range(RUNS)]+[Probe((UNDER+110, MIDDLE, DEEP+110), 400)]
JUMPS = {'pit': (EDGE_X+60, MIDDLE, 0, 0)}
WALK = [(WEST-60, MIDDLE, DEEP), (EDGE_X+40, MIDDLE, DEEP)]
VIEWS = [View('pit', (UNDER+20, MIDDLE, DEEP+60), (EAST, MIDDLE, -DOWN)), View('pit-2', (EDGE_X+200, MIDDLE, 90), (EAST, MIDDLE, -DOWN)),
         *(View(f'run-{i+1}', ((a+b)/2, MIDDLE, z+60), (WEST if i % 2 else EAST, NORTH, z-60)) for i, (a, b, z) in enumerate(LEDGES[:-1]))]
