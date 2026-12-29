"""For tools that put a test version of the map in place of the installed one: swaps our developer script for a test script."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def swap(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f'expected once: {old}')
    return text.replace(old, new)


def files(data, name, script, map_name):
    """data: what build.files() returned. name: the test script, tools/<name>.gsc. script: its text."""
    base = f'usermaps/{map_name}/'
    data[f'{base}scripts/zm/ravine/{name}.gsc'] = script.encode()
    for path, old, new in (
            ('scripts/zm/zm_ravine.gsc', '#using scripts\\zm\\ravine\\dev;', f'#using scripts\\zm\\ravine\\{name};'),
            ('scripts/zm/zm_ravine.gsc', 'level thread ravine_dev::main();', f'level thread {name}::main();'),
            (f'zone_source/{map_name}.zone', 'scripts/zm/ravine/dev.gsc', f'scripts/zm/ravine/{name}.gsc')):
        data[base+path] = swap(data[base+path].decode(), old, new).encode()
    return data
