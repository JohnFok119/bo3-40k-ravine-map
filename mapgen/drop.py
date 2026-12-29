"""Area 4, the drop: a narrow crack that players wall-run down, back and forth. The runs and ledges come from the wall-run test."""
from parts import DEEP, EDGE_X, EDGE_Y, RAVINE_TOP, Cell, View, rect

LONG = 1200
MIDDLE = sum(EDGE_Y)/2
CELLS = [Cell('pit', rect(EDGE_X, EDGE_Y[0], EDGE_X+LONG, EDGE_Y[1]), DEEP, RAVINE_TOP)]
BLOCKS, SLOPES, ROCKS = [], [], []
JUMPS = {'pit': (EDGE_X+LONG-100, MIDDLE, DEEP, 180)}
WALK = [(EDGE_X+LONG-100, MIDDLE, DEEP), (EDGE_X+60, MIDDLE, DEEP)]
VIEWS = [View('pit', (EDGE_X+LONG-40, MIDDLE, DEEP+120), (EDGE_X, MIDDLE, DEEP+700))]
