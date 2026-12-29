"""Layout file to installed map in one command: python tools/build.py

Steps: generate, copy into the Mod Tools, colours, compile, light, link, install into the game. --steps picks some of them.
Nothing that Treyarch or another project made is overwritten; only files this script wrote before are."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build_map  # noqa: E402
import layout  # noqa: E402
import rock  # noqa: E402

NAME = layout.NAME
GAME = Path(os.getenv('BO3_GAME', 'D:/SteamLibrary/steamapps/common/Call of Duty Black Ops III'))
TOOLS = Path(os.getenv('BO3_TOOLS', str(GAME)+' 455130'))
LOGS = ROOT/'out/logs'
STEPS = ('stage', 'gdt', 'compile', 'light', 'link', 'install')
# Lines that mean failure even when the program ends normally. ^1 is the tools' red text.
BAD = re.compile(r'(?im)^\s*(?:\^1.*|error[:\[ ].*|.*fatal error.*|.*unrecoverable error.*|.*script compile error.*)$')


def paints(source):
    """Our flat colours: the stock white test material once per colour, with only its tint changed."""
    entry = re.search(r'"testmap_white_240" \( "material\.gdf" \)\s*\{([^{}]*)\}', source)
    if not entry or entry[1].count('"colorTint" ') != 1:
        raise ValueError('The stock material testmap_white_240 is not what it was')
    if entry[1].count('"surfaceType" "<none>"') != 1:
        raise ValueError('The stock material testmap_white_240 has a surface type now')

    def body(paint, rgb):
        text = re.sub(r'"colorTint" "[^"]*"', f'"colorTint" "{" ".join(map(str, rgb))} 1"', entry[1])
        return text.replace('"surfaceType" "<none>"', f'"surfaceType" "{layout.SURFACES.get(paint, "<none>")}"')
    return '{\n'+''.join(f'\t"{NAME}_{paint}" ( "material.gdf" )\n\t{{{body(paint, rgb)}}}\n' for paint, rgb in layout.COLOURS.items())+'}\n'


def stones():
    """Our copies of stock materials: only the tint and the surface type differ."""
    out = ''
    for name, (file, material, tint, _) in layout.STONES.items():
        source = (TOOLS/'texture_assets'/file).read_text(encoding='latin-1')
        entry = re.search(rf'"{material}" \( "material\.gdf" \)\s*\{{([^{{}}]*)\}}', source)
        if not entry:
            raise ValueError(f'No material {material} in {file}')
        body = entry[1]
        for key, value in (('colorTint', ' '.join(map(str, tint))+' 1'), ('surfaceType', layout.SURFACES.get(name, '<none>'))):
            body, n = re.subn(rf'"{key}" "[^"]*"', f'"{key}" "{value}"', body)
            if n != 1:
                raise ValueError(f'{material} has {n} times {key}')
        out += f'\t"{NAME}_{name}" ( "material.gdf" )\n\t{{{body}}}\n'
    return out


def deep_light():
    """The stock night light with DEEP_LIGHT's changes, for the closed rooms."""
    source = (TOOLS/'source_data/ssi.gdt').read_text(encoding='latin-1')
    body = re.search(r'"default_night" \( "ssi\.gdf" \)\s*\{([^{}]*)\}', source)[1]
    for key, value in layout.DEEP_LIGHT.items():
        body, n = re.subn(rf'"{key}" "[^"]*"', f'"{key}" "{value}"', body)
        if n != 1:
            raise ValueError(f'default_night has {n} times {key}')
    return f'\t"{NAME}_deep" ( "ssi.gdf" )\n\t{{{body}}}\n'


def thin_haze(source):
    """Ricky's haze with less glow and less thick, for each run of the drop."""
    body = re.search(r'"cut_haze" \( "fog\.gdf" \)\s*\{([^{}]*)\}', source)[1]
    out = ''
    for i, share in enumerate(layout.DROP_HAZE):
        text = body
        for key in ('fogintensity', 'fogopacity'):
            text, n = re.subn(rf'("{key}") "([\d.]+)"', lambda m: f'{m[1]} "{float(m[2])*share:.4f}"', text)
            if n != 1:
                raise ValueError(f'cut_haze has {n} times {key}')
        out += f'\t"{NAME}_haze_{i}" ( "fog.gdf" )\n\t{{{text}}}\n'
    return out


def files():
    """Everything that goes into the Mod Tools folder, by its path there."""
    data = rock.files()
    haze = thin_haze(data['source_data/zm_cut.gdt'].decode())
    data |= {f'map_source/zm/{NAME}.map': build_map.build(list(rock.models())).replace('\n', '\r\n').encode('ascii'),
            f'source_data/{NAME}.gdt': (paints((TOOLS/'texture_assets/code.gdt').read_text(encoding='latin-1'))[:-2]+stones()+deep_light()+haze+'}\n').encode('latin-1')}
    for path in (ROOT/'usermap').rglob('*'):
        if path.is_file():
            data[f'usermaps/{NAME}/{path.relative_to(ROOT/"usermap").as_posix()}'] = path.read_bytes()
    for path in (ROOT/'prefabs').rglob('*.map'):
        data[f'map_source/_prefabs/{NAME}/{path.relative_to(ROOT/"prefabs").as_posix()}'] = path.read_bytes()
    return data


def put(root, data, record):
    """Write files, but never over one that somebody else changed. The record remembers what we wrote."""
    old = json.loads(record.read_text()) if record.is_file() else {}
    digest = lambda b: hashlib.sha256(b).hexdigest()
    for rel, content in data.items():
        target = root/rel
        if target.is_file() and target.read_bytes() != content and digest(target.read_bytes()) != old.get(rel):
            raise FileExistsError(f'{target} was changed by hand. Move the change into this project, or delete the file.')
    for rel, content in data.items():
        target = root/rel
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or target.read_bytes() != content:
            target.write_bytes(content)
    for rel in old.keys()-data.keys():  # files we wrote before and no longer need
        target = root/rel
        if target.is_file() and digest(target.read_bytes()) == old[rel]:
            target.unlink()
    record.parent.mkdir(parents=True, exist_ok=True)
    record.write_text(json.dumps({rel: digest(content) for rel, content in data.items()}, indent=1))


def run(step, command, timeout, cores='', done=''):
    """Runs one of the Mod Tools programs. done: text in its output that means it has finished but will not close."""
    # cod2map64 only finds its navmesh settings when it starts in bin.
    command = subprocess.list2cmdline(map(str, command))
    if cores:
        command = f'cmd /d /c start "" /b /wait /affinity {cores} {command}'
    env = dict(os.environ, TA_GAME_PATH=f'{TOOLS}{os.sep}', TA_TOOLS_PATH=f'{TOOLS}{os.sep}',
               TA_LOCAL_ASSET_CACHE=str(TOOLS/'share/assetconvert')+os.sep)
    LOGS.mkdir(parents=True, exist_ok=True)
    log = LOGS/f'{step}.log'
    read = lambda: log.read_text(encoding='latin-1')
    with log.open('wb') as out:
        process = subprocess.Popen(command, cwd=TOOLS/'bin', env=env, stdout=out, stderr=subprocess.STDOUT)
        end = time.time()+timeout
        while (code := process.poll()) is None:
            if done and done in read():
                time.sleep(2)
                process.kill()
                process.wait()
                code = 0
                break
            if time.time() > end:
                subprocess.run(['taskkill', '/F', '/T', '/PID', str(process.pid)], capture_output=True)
                raise RuntimeError(f'{step} still ran after {timeout} s and was stopped. {log}')
            time.sleep(.2)
    text = read()
    bad = [line.strip() for line in BAD.findall(text)]
    if code or bad:
        raise RuntimeError(f'{step} failed (exit {code}). {log}\n'+'\n'.join(bad[:15] or text.splitlines()[-15:]))
    return text


def fresh(path, began):
    if not path.is_file() or not path.stat().st_size or path.stat().st_mtime < began-2:
        raise RuntimeError(f'No new {path}. See {LOGS}')


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--steps', type=lambda s: s.split(','), default=STEPS, help='comma list of '+', '.join(STEPS))
    args = parser.parse_args()
    if set(args.steps)-set(STEPS):
        parser.error('steps are '+', '.join(STEPS))
    if not (TOOLS/'bin/linker_modtools.exe').is_file() or not (GAME/'BlackOps3.exe').is_file():
        sys.exit('Black Ops 3 or its Mod Tools not found. Set BO3_GAME and BO3_TOOLS.')
    source, bsp = TOOLS/f'map_source/zm/{NAME}.map', TOOLS/f'share/raw/maps/zm/{NAME}.d3dbsp'
    zone = TOOLS/f'usermaps/{NAME}/zone'
    bsp.parent.mkdir(parents=True, exist_ok=True)

    def stage():
        put(TOOLS, files(), ROOT/'out/staged.json')

    def gdt():
        run('gdt', [TOOLS/'gdtdb/gdtdb.exe', '/update'], 600)

    def compile_():
        run('compile', [TOOLS/'bin/cod2map64.exe', '-platform', 'pc', '-navmesh', '-navvolume', '-loadFrom', source, bsp], 900)
        fresh(bsp, began)

    def light():
        run('light', [TOOLS/'bin/radiant_modtools.exe', '-ledSilent', '+medium', '+localprobes', '+forceclean', '+recompute', source], 300,
            done='LED Exported for')  # then Radiant asks whether to save the map; the map is ours, so never
        fresh(bsp.with_suffix('.led'), began)

    def link():
        # Half the cores (ff), so the PC stays usable. Once the map has its own sounds (ravine-C10) this may have to be 1:
        # the foam mod found that snd_convert.exe fails at random when it converts files in parallel.
        run('link', [TOOLS/'bin/linker_modtools.exe', '-language', 'english', '-modsource', NAME], 600, cores='ff')
        fresh(zone/f'{NAME}.ff', began)

    def install():
        built = {p.relative_to(TOOLS).as_posix(): p.read_bytes() for p in zone.rglob('*') if p.is_file()}
        put(GAME, built, ROOT/'out/installed.json')

    todo = dict(zip(STEPS, (stage, gdt, compile_, light, link, install)))
    for step in STEPS:
        if step in args.steps:
            began = time.time()
            todo[step]()
            print(f'{step}: {time.time()-began:.0f} s', flush=True)
    print(f'Installed in {GAME/"usermaps"/NAME}. Start it with: python tools/play.py')


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError, ValueError, subprocess.TimeoutExpired) as error:
        sys.exit(str(error))
