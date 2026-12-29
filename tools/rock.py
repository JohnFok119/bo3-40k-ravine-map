"""Ricky's canyon inside our map: runs his generator (map/ravine, which stays as he wrote it) with our numbers.

Different from his own map zm_cut: zombie shelves where ours are, no rubble in front of our shops, no rock pile at the cliff edge.
Instead his cliffs go on over the drop, narrowing to its width, and one section further back at the start.
The result is kept in .build/ravine and made again only when his files, his scans or our numbers change.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HIS, WORK = ROOT/'map/ravine', ROOT/'.build/ravine'
sys.path[:0] = [str(ROOT/'mapgen')]
import drop  # noqa: E402
import ravine  # noqa: E402
import rounds  # noqa: E402

SECTION = 16                            # metres in one piece of his canyon
BEFORE, BEYOND = (-16,), (160, 176, 192)  # sections he does not have: behind the start, and over the drop
PILE_BACK = -3.5                        # metres his rock pile at the start moves back, clear of the teleporter


def numbers():
    """What we change in his generator."""
    shops = [(m, side) for _, m, side in (*rounds.WALL_GUNS, *rounds.PERKS, *rounds.BOXES)]
    return {'DROPS': sorted(s for spots in rounds.SHELVES.values() for s in spots),
            'ENTRIES': shops+[(159, 1), (159, -1)],     # no rubble there; he uses it for his cracks in the wall
            'mouth': (drop.WEST/ravine.UNITS, (drop.NORTH-drop.SOUTH)/ravine.UNITS)}


def digest():
    h = hashlib.sha256(json.dumps(numbers()).encode()+Path(__file__).read_bytes())
    for path in (HIS/'terrain.py', HIS/'assets.py', *sorted((HIS/'scans').iterdir())):
        h.update(path.read_bytes())
    return h.hexdigest()


def generate():
    sys.path[:0] = [str(HIS)]
    sys.dont_write_bytecode = True
    import numpy as np
    import terrain
    ours = numbers()
    terrain.WORK, terrain.DROPS, terrain.ENTRIES = WORK, ours['DROPS'], ours['ENTRIES']
    import assets       # reads WORK when it is imported
    end, (mouth, wide) = 160, ours['mouth']
    his_bank = terrain.bank

    def bank(x, side):
        """His canyon wall up to the cliff edge, then our drop's: straight, and as wide as the drop."""
        half = his_bank(end, 1)+his_bank(end, -1)
        middle = (his_bank(end, 1)-his_bank(end, -1))/2
        over = np.interp(x, (end, mouth), (half/2, wide/2))+side*middle
        return np.where(np.asarray(x) <= end, his_bank(x, side), over)
    terrain.bank = bank
    terrain.generate()
    scene = json.loads((WORK/'scene.json').read_text())

    def add(name, material, mesh):
        pos, faces, uv = mesh
        np.savez(WORK/f'{name}.npz', pos=pos, faces=faces, uv=uv)
        scene['models'][name] = material
        scene['instances'].append((name, (0, 0, 0), 0, 1))
    stone, sand = terrain.relief('shale'), terrain.relief('dust')
    for start in BEFORE+BEYOND:
        for side, label in ((1, 'left'), (-1, 'right')):
            add(f'wall_{label}_{start}'.replace('-', 'm'), 'shale', terrain.wall(start, side, stone))
    for start in BEFORE:
        add(f'floor_{start}'.replace('-', 'm'), 'dust', terrain.floor(start, sand))
    del scene['models']['fall_160']
    scene['instances'] = [(name, (PILE_BACK, 0, 0) if name == 'fall_0' else at, yaw, scale)
                          for name, at, yaw, scale in scene['instances'] if name != 'fall_160']
    (WORK/'scene.json').write_text(json.dumps(scene))
    assets.convert()


def ready():
    """Makes it if needed. Returns his scene: the models and where they stand."""
    mark, now = WORK/'made-from.txt', digest()
    if not mark.is_file() or mark.read_text() != now:
        mark.unlink(missing_ok=True)
        generate()
        mark.write_text(now)
    return json.loads((WORK/'scene.json').read_text()), json.loads((WORK/'origins.json').read_text())


def models():
    """Every rock of his in the map: (model, place in units, yaw, size)."""
    scene, origins = ready()
    for name, at, yaw, size in scene['instances']:
        yield f'cut_{name}', tuple(round(v*ravine.UNITS)+o for v, o in zip(at, origins[name])), yaw, size


def files():
    """What goes into the Mod Tools folder, by its path there. His own map zm_cut uses the same names, so a Mod Tools folder
    that already holds it is refused by build.put, not mixed up."""
    scene, _ = ready()
    stage = WORK/'stage'
    names = [f'model_export/cut/cut_{n}.xmodel_bin' for n in [*scene['models'], *(f'{n}_hit' for n in scene['collision'])]]
    names += [f'texture_assets/cut/cut_{m}_{c}.tif' for m in sorted(set(scene['models'].values())) for c in 'cng']
    return {rel: (stage/rel).read_bytes() for rel in (*names, 'source_data/zm_cut.gdt')}


if __name__ == '__main__':
    print(len(list(models())), 'rocks,', sum(map(len, files().values()))//2**20, 'MB')
