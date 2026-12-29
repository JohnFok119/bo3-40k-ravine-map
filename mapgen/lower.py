"""Areas 6 and 7: the library hall, the stairs down, and the boss room. Players walk west."""
from parts import ARENA_X, BOSS_FLOOR, DEEP, GATE_Y, HALL_X, PERK, Block, Cell, Light, Slope, View, posts, rect, ring

WEST, EAST = HALL_X
BOSS_RADIUS = 1200
BOSS_X = -BOSS_RADIUS
SOUTH, NORTH = GATE_Y
HALL = rect(WEST, -160, EAST, 160)
BOSS = ring(BOSS_X, 0, BOSS_RADIUS, 16)
CELLS = [
    Cell('hall', rect(EAST, SOUTH, ARENA_X[0], NORTH), DEEP, DEEP+240, roof=True),
    Cell('hall', HALL, DEEP, DEEP+1200, roof=True),
    Cell('boss', rect(0, SOUTH, WEST, NORTH), BOSS_FLOOR, DEEP+240, roof=True),  # the stairs, a plain ramp for now
    Cell('boss', BOSS, BOSS_FLOOR, BOSS_FLOOR+1600, roof=True),
]
SLOPES = [Slope('boss', ((0, SOUTH, BOSS_FLOOR), (WEST, SOUTH, DEEP), (WEST, NORTH, DEEP), (0, NORTH, BOSS_FLOOR)))]
ROCKS = []
HALL_PERKS = ('Juggernog', 'Speed Cola', 'Double Tap', 'Quick Revive', 'Stamin-Up', 'Mule Kick', 'Deadshot')
BLOCKS = [
    *posts('Library gate', EAST+50, 0, 160, 90, DEEP),
    *posts('Boss door', WEST+14, 0, 160, 90, DEEP),
    *(Block(f'{perk}, hall', 'perk', (EAST-160-i*200, 140, DEEP), PERK) for i, perk in enumerate(HALL_PERKS)),
    Block('Pack-a-Punch', 'pap', (EAST-1590, 136, DEEP), (96, 48, 80)),
    Block('Ammo refill', 'shop', (EAST-1590, -136, DEEP), (72, 48, 40)),
    *(Block(f'Crystal {side} {i+1}', 'crystal', (EAST-60-i*200, y, DEEP), (24, 24, 88), 45)
      for i in range(9) for side, y in (('north', 142), ('south', -142))),
    # The giant winged statue faces the door from the far side of the boss room.
    Block('Statue, foot', 'statue', (BOSS_X-850, 0, BOSS_FLOOR), (320, 480, 120)),
    Block('Statue, body', 'statue', (BOSS_X-870, 0, BOSS_FLOOR+120), (200, 260, 620)),
    Block('Statue, head', 'statue', (BOSS_X-840, 0, BOSS_FLOOR+740), (150, 130, 150)),
    Block('Statue, left wing', 'statue', (BOSS_X-960, -290, BOSS_FLOOR+420), (60, 420, 520)),
    Block('Statue, right wing', 'statue', (BOSS_X-960, 290, BOSS_FLOOR+420), (60, 420, 520)),
    Block('Statue, sword', 'statue', (BOSS_X-730, 0, BOSS_FLOOR+620), (40, 760, 50)),
    Block('Ready circle, boss door', 'carving', (WEST+110, 0, DEEP), (120, 120, 2)),
]
# The round floor carving: rings of (radius, height). Low enough to walk over.
CARVING = (BOSS_X+370, 0, BOSS_FLOOR), ((400, 2), (260, 4), (120, 6))
LIGHTS = [*(Light((x, 0, DEEP+500), 900) for x in (EAST-300, EAST-900, EAST-1500)), Light((WEST/2, 0, DEEP+150), 500, 16),
          *(Light((BOSS_X+x, y, BOSS_FLOOR+900), 1800, 19) for x, y in ((500, 0), (-300, 700), (-300, -700)))]
JUMPS = {'hall': (EAST-70, 0, DEEP, 180), 'boss': (BOSS_X+1090, 0, BOSS_FLOOR, 180)}
WALK = [(EAST+50, 0, DEEP), (EAST-900, 0, DEEP), (WEST+20, 0, DEEP), (-20, 0, BOSS_FLOOR), (BOSS_X+370, 0, BOSS_FLOOR),
        (BOSS_X-430, 0, BOSS_FLOOR)]
VIEWS = [
    View('hall', (EAST-30, 0, DEEP+90), (WEST, 0, DEEP+170)),
    View('boss', (BOSS_X+1150, 0, BOSS_FLOOR+160), (BOSS_X-830, 0, BOSS_FLOOR+420)),
]
