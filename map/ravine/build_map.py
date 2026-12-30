import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from assets import SKYBOX, STAGE, convert
from level import MAP, NAME, USERMAP, assemble
from terrain import HERE, WORK, generate

sys.path.insert(0, str(HERE.parents[1]))
from build import DEFAULT, verify_and_write


def install_sources(tools):
    manifest = tools / USERMAP / 'cut-sources.json'
    if not manifest.exists() and ((tools / USERMAP).exists() or (tools / MAP).exists()):
        raise FileExistsError('Preserving existing zm_cut project')
    old = json.loads(manifest.read_text()) if manifest.exists() else {}
    scene = json.loads((WORK / 'scene.json').read_text())
    stems = list(scene['models']) + [name + '_hit' for name in scene['collision']]
    paths = [MAP, Path('source_data/zm_cut.gdt')]
    paths.extend(USERMAP / rel for rel in (
        'fx/cut/flashlight.efx', 'zone_source/zm_cut.zone', 'sound/zoneconfig/zm_cut.szc',
        'scripts/zm/zm_cut.csc', 'scripts/zm/zm_cut.gsc',
    ))
    paths.extend(Path(f'model_export/cut/cut_{stem}.xmodel_bin') for stem in stems)
    for material in set(scene['models'].values()):
        paths.extend(Path(f'texture_assets/cut/cut_{material}_{channel}.tif') for channel in 'cng')
    files = {p: (STAGE / p).read_bytes() for p in paths}
    verify_and_write(tools, files, old)
    manifest.write_text(
        json.dumps({p.as_posix(): hashlib.sha256(b).hexdigest() for p, b in files.items()}, indent=2)
    )


def run(tools, phase, *command):
    env = dict(
        os.environ,
        TA_GAME_PATH=str(tools) + os.sep,
        TA_TOOLS_PATH=str(tools) + os.sep,
        TA_LOCAL_ASSET_CACHE=str(tools / 'share/assetconvert') + os.sep,
    )
    log = WORK / (phase + '.log')
    with log.open('wb') as stream:
        cwd = tools / 'bin' if phase in ('compile', 'lighting') else tools
        with subprocess.Popen(
            command,
            cwd=cwd,
            env=env,
            stdout=stream,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NO_WINDOW,
        ) as proc:
            stopped = False
            exported = None
            while proc.poll() is None:
                if phase == 'lighting' and 'LED Exported for' in log.read_text(errors='replace'):
                    exported = exported or time.monotonic()
                    if time.monotonic() - exported > 30:
                        print('Radiant is still open 30 s after LED export. Closing this worker.')
                        proc.terminate()
                        stopped = True
                        break
                time.sleep(1)
    text = log.read_text(errors='replace')
    print(text[-1100:], flush=True)
    if (proc.returncode and not stopped) or re.search(
        r'(?im)^\s*(?:\^1|error:|error\[|fatal error|unrecoverable error)', text
    ):
        raise RuntimeError(f'{phase} failed ({proc.returncode}). See {log}')


def package(tools):
    base = tools / USERMAP
    reports = base / 'zone_source/all'
    zone = base / 'zone'
    scene = json.loads((WORK / 'scene.json').read_text())
    linked = set((reports / 'assetlist/zm_cut.csv').read_text().splitlines())
    required = {
        f'xmodel,{SKYBOX}',
        f'material,mc/mtl_{SKYBOX}',
        f'image,{SKYBOX}_ft',
        'col_map,maps/zm/zm_cut.d3dbsp',
        'gfx_map,maps/zm/zm_cut.d3dbsp',
        'navmesh,maps/zm/zm_cut_navmesh',
        'sound,zm_cut',
        'fx,cut/flashlight',
        'material,wc/cut_dust',
        'scriptparsetree,scripts/zm/zm_cut.gsc',
        'scriptparsetree,scripts/zm/zm_cut.csc',
    }
    required.update('xmodel,cut_' + name for name in scene['models'])
    for key in set(scene['models'].values()):
        required.add('material,mc/cut_' + key)
        required.update(f'image,cut_{key}_{channel}' for channel in 'cng')
    if required - linked:
        raise RuntimeError(f'Missing linked assets: {sorted(required-linked)}')
    issues = (reports / 'assetinfo/zm_cut_bulletreport.csv').read_text().splitlines()
    if any(line.startswith('cut_') for line in issues):
        raise RuntimeError('Check zm_cut_bulletreport.csv for inefficient collision')
    bank = (zone / 'snd/all/zm_cut.all.sabl').read_bytes()
    entries = int.from_bytes(bank[20:24], 'little')
    if bank[:4] != b'2UX#' or not entries:
        raise RuntimeError('Invalid sound bank')
    files = [f'{stem}.{ext}' for stem in (NAME, 'en_' + NAME) for ext in ('ff', 'xpak')]
    files += [f'snd/{lang}/{NAME}.{lang}.{ext}' for lang in ('en', 'all') for ext in ('sabl', 'sabs')]
    for name in files:
        if not (zone / name).stat().st_size:
            raise RuntimeError(f'Empty {name}')
    out = WORK / 'zm_cut.zip'
    prefix = (USERMAP / 'zone').as_posix() + '/'
    with zipfile.ZipFile(out.with_suffix('.tmp'), 'w') as archive:
        for name in files:
            archive.write(zone / name, prefix + name)
        archive.writestr(
            prefix + 'workshop.json',
            json.dumps(
                dict(
                    Title='The Cut',
                    Description='Desert ravine environment test',
                    FolderName=NAME,
                    Type='map',
                    Tags='Zombies',
                )
            ),
        )
        archive.write(HERE / 'pinch.png', prefix + 'loadingimage.png')
        archive.write(HERE / 'pinch.png', prefix + 'previewimage.png')
    out.with_suffix('.tmp').replace(out)
    print(f'{len(required)} linked assets verified, {entries} bank entries. {out}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--tools', type=Path, default=DEFAULT.with_name(DEFAULT.name + ' 455130'))
    parser.add_argument('--action', choices=['generate', 'stage', 'compile', 'link'], default='generate')
    parser.add_argument('--review', choices=['walk', 'tour'])
    parser.add_argument('--reuse-meshes', action='store_true')
    args = parser.parse_args()
    tools = args.tools.resolve()
    tour = args.review == 'tour'
    scene = WORK / 'scene.json'
    if not args.reuse_meshes or not scene.exists() or tour != ('figure' in json.loads(scene.read_text())['models']):
        generate(tour)
        convert()
    assemble(tools, args.review)
    print('Radiant sources:', STAGE / MAP, flush=True)
    if args.action == 'generate':
        return
    install_sources(tools)
    run(tools, 'database', tools / 'gdtdb/gdtdb.exe', '/update')
    if args.action == 'stage':
        return
    run(
        tools,
        'compile',
        tools / 'bin/cod2map64.exe',
        '-platform',
        'pc',
        '-navmesh',
        '-leakTest',
        '-spawnTest',
        '-umbraNumThreads',
        '4',
        '-loadFrom',
        tools / MAP,
        tools / 'share/raw/maps/zm' / NAME,
    )
    for suffix in ('.d3dbsp', '_navmesh.hkt'):
        path = tools / 'share/raw/maps/zm' / (NAME + suffix)
        if not path.stat().st_size:
            raise RuntimeError(f'Empty {path}')
    if args.action == 'link':
        led = tools / 'share/raw/maps/zm' / f'{NAME}.led'
        before = led.stat().st_mtime_ns if led.exists() else None
        run(
            tools,
            'lighting',
            tools / 'bin/Radiant_modtools.exe',
            '-ledSilent',
            '+medium',
            '+localprobes',
            '+forceclean',
            '+recompute',
            tools / MAP,
        )
        if not led.is_file() or not led.stat().st_size or led.stat().st_mtime_ns == before:
            raise RuntimeError('Lighting did not produce a new LED')
        run(tools, 'link', tools / 'bin/linker_modtools.exe', '-language', 'english', '-modsource', NAME)
        package(tools)


if __name__ == '__main__':
    main()
