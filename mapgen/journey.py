"""The two teleporter pads, read by scripts/zm/ravine/journey.gsc. Their plates are blocks in ravine.py and arena.py."""
import arena
import ravine
from parts import Thing

PADS = [(block.at, yaw) for area, yaw in ((ravine, 0), (arena, 0)) for block in area.BLOCKS if block.colour == 'teleporter']
THINGS = [Thing({'classname': 'script_struct', 'targetname': 'ravine_pad', 'origin': (at[0], at[1], at[2]+4), 'angles': f'0 {yaw} 0'})
          for at, yaw in PADS]
