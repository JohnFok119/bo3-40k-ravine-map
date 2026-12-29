"""The rounds: barriers, zombie spawn points and shops of the ravine, kept apart from its shape so Ricky's ravine can slide in
underneath. The arena's own spawn points are in arena.py."""
from parts import Thing

# The one stock zombie the whole map copies; the values are those of the Mod Tools' template.
ZOMBIE = Thing({'classname': 'actor_spawner_zm_factory_zombie', 'origin': (600, 0, 40), 'angles': '0 0 0', 'count': 9999,
                'export': 1, 'model': 'c_zom_test_body1', 'script_noteworthy': 'zombie_spawner', 'script_forcespawn': 1,
                'script_disable_bleeder': 1, 'SPAWNER': 1, 'SCRIPT_FORCESPAWN': 1, 'MAKEROOM': 1, 'ALERTONSPAWN': 0,
                'engageMaxDist': 700, 'engageMinDist': 250, 'script_dropammo': 1, 'sm_active_count_max': 3,
                'sm_active_count_min': 3, 'spawnflags': 19})
THINGS = [ZOMBIE]
