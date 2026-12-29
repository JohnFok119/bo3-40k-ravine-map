"""Measures wall-running in the real game, on a small test map that takes the place of the installed one.

    uv run tools/wallrun_test.py build    build and install the test map (python tools/build.py puts the real one back)
    uv run tools/wallrun_test.py run      play every trial by itself; the numbers go to out/play/wallrun.txt
"""
import argparse
import re
import sys
import time
import types
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import layout as real  # noqa: E402

TOP, LONG, START_GAP = 1500, 6000, 60
WIDTHS = (240, 300, 360, 440)
DVARS = '''wallrun_enabled wallRun_maxTimeMs wallRun_maxHeight wallRun_minTriggerSpeed wallRun_minMaintainSpeed wallRun_minForwardMove
wallRun_minHeightOffGround wallRun_minZVel wallRun_peakTest wallRun_speedScale wallRun_jumpHeight wallRun_jumpVelocity wallRun_moveMode
wallRun_frictionScale wallRun_fallStageTimeMs wallRun_sameSurfaceWallrun wallRun_sameSurfaceDelayPeriodMs wallRun_traceDistance
wallRun_combatEnable wallRun_maxTimeMs_zm wallRun_jumpHeight_zm wallRun_speedScale_zm playerEnergy_maxReserve_zm playerEnergy_enabled playerEnergy_wallRunEnergyEnabled bg_gravity g_speed jump_height'''.split()
# width, milliseconds on a wall before jumping off (0: never), setting to change first, its value
TRIALS = [(360, 0), (360, 0), *((w, 500) for w in WIDTHS), *((w, 900) for w in WIDTHS)]


def test_layout():
    L = types.ModuleType('layout')
    L.__dict__.update({k: v for k, v in vars(real).items() if not k.startswith('__')})
    others = [a for a in real.TITLES if a not in ('landing', 'pit')]
    rooms = {a: L.rect(-3000+400*i, -3000, -2800+400*i, -2800) for i, a in enumerate(others)}
    L.LANES = {w: 800*i for i, w in enumerate(WIDTHS)}
    L.CELLS = [L.Cell('landing', L.rect(-3000, -2000, -2400, -1400), 0, 400), *(L.Cell(a, r, 0, 200) for a, r in rooms.items())]
    for w, y in L.LANES.items():
        L.CELLS += [L.Cell('pit', L.rect(-700, y-w/2, 0, y+w/2), TOP, TOP+900), L.Cell('pit', L.rect(0, y-w/2, LONG, y+w/2), 0, TOP+900)]
    L.SLOPES, L.BLOCKS, L.CARVING, L.VIEWS, L.TOP_VIEW = [], [], None, [], None
    L.START = [(-2900+90*j, -1900+100*i, 0) for j in range(2) for i in range(4)]
    L.JUMPS = {a: (*r[0], 0, 0) for a, r in rooms.items()} | {'landing': (-2900, -1900, 0, 0), 'pit': (-600, 0, TOP, 0)}
    L.JUMPS = {a: L.JUMPS[a] for a in real.TITLES}
    L.WALKS, L.ROCKS, L.LIGHTS, L.CLEARINGS, L.PATHS = [[(-2900, -1900, 0)]], [], [], {}, []
    return L


L = sys.modules['layout'] = test_layout()
import build  # noqa: E402
import build_map  # noqa: E402


def add_trials(text):
    out, blocks = build_map.Writer(), []
    out.lines, out.count = [], text.count('// entity ')
    for i, (width, hold, *change) in enumerate(TRIALS):
        keys = {'classname': 'script_struct', 'targetname': 'wallrun_trial', 'script_int': i, 'radius': width, 'height': hold,
                'origin': build_map.place((-600, L.LANES[width]+width/2-START_GAP, TOP), 4)}
        if change:
            keys |= {'script_string': change[0], 'script_noteworthy': change[1]}
        out.entity(keys)
    return text+out.text()


def swap(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)


def files(original):
    data, base = original(), f'usermaps/{L.NAME}/'
    script = (ROOT/'tools/wallrun_test.gsc').read_text(encoding='utf-8')
    data[base+'scripts/zm/ravine/wallrun_test.gsc'] = swap(script, '__DVARS__', ', '.join(f'"{d}"' for d in DVARS)).encode()
    for name, old, new in (
            ('scripts/zm/zm_ravine.gsc', '#using scripts\\zm\\ravine\\dev;', '#using scripts\\zm\\ravine\\wallrun_test;'),
            ('scripts/zm/zm_ravine.gsc', 'level thread ravine_dev::main();', 'level thread wallrun_test::main();'),
            ('zone_source/zm_ravine.zone', 'scripts/zm/ravine/dev.gsc', 'scripts/zm/ravine/wallrun_test.gsc')):
        data[base+name] = swap(data[base+name].decode(), old, new).encode()
    return data


def run(seconds, film):
    import play
    play.u.SetProcessDpiAwarenessContext(play.C.c_void_p(-4))
    if play.pids():
        sys.exit('The game is already running, leaving it alone.')
    began, seen, log, held, shift, looked, result, rec = time.time(), False, '', 0, 0, 0, 'TIME LIMIT', None
    play.small_window('1280x720', '-1600,120', 60)
    play.launch(1)
    try:
        while time.time()-began < seconds:
            if held:  # tap jump about ten times a second; the slow checks below run once a second
                play.key(0x20, True)
                time.sleep(.04)
                play.key(0x20, False)
                time.sleep(.04)
                if time.time()-held > .4:
                    play.key(play.KEY_W, True, True)
                    held = time.time()
                if time.time()-shift > 1.5:  # pressed again and again, since each trial starts a new run
                    play.key(0x10, False)
                    play.key(0x10, True)
                    shift = time.time()
                if time.time()-looked < 1:
                    continue
                looked = time.time()
            else:
                time.sleep(.5)
            if play.LOG.exists() and play.LOG.stat().st_mtime >= began:
                log = play.LOG.read_text(encoding='latin-1')
            if play.pids():
                seen = True
            elif seen:
                result = 'GAME CLOSED OR CRASHED'
                break
            if 'Com_ERROR' in log or play.script_errors(log):
                result = 'STOPPED AT AN ERROR'
                break
            if not rec and not held:
                play.volume(True)
            if 'TEST dvar' not in log:
                if 'Common Initialization Complete' in log:
                    play.click()
                continue
            if film and not rec:
                import record
                if old := play.volume(False, record.QUIET):
                    play.VOLUME.write_text(str(old[0]))
                    rec = record.Film(play.window()[0], play.pids()[0], film)
            if not held:
                play.key(play.KEY_W, True)
                held = time.time()
            if 'TEST wallrun done' in log:
                result = 'DONE'
                break
    finally:
        for code in (play.KEY_W, 0x10, 0x20):
            play.key(code, False)
        if rec:
            rec.stop(gain=1/record.QUIET)
        if seen and result != 'DONE':
            play.picture(play.WORK/'wallrun-end.png')
        play.stop()
        if rec:
            print('film', film, rec.save())
    (play.WORK/'console.log').write_text(log, encoding='latin-1')
    lines = list(dict.fromkeys(re.findall(r'TEST ([^\r\n]*)', log)))
    (play.WORK/'wallrun.txt').write_text('\n'.join(lines))
    print(f'{result} after {time.time()-began:.0f} s')
    print('\n'.join(play.script_errors(log)[:3]))
    print('\n'.join(line for line in lines if not re.match(r'\d+ s ', line)))
    return result != 'DONE'


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'run'])
    p.add_argument('--steps', default='')
    p.add_argument('--seconds', type=int, default=240)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        return run(a.seconds, a.film)
    map_text, all_files = build_map.build, build.files
    build_map.build = lambda: add_trials(map_text())
    build.files = lambda: files(all_files)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
