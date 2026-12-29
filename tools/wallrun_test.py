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
# The lanes: width, and what the walls are made of (surface type in the material; clip: an unseen player wall in front).
# Found on 2026-12-28: '<none>' cannot be wall-run, 'rock' and 'concrete' can; an unseen clip_player wall stops it too.
LANES = {'240': (240, 'rock'), '300': (300, 'rock'), '360': (360, 'rock'), '440': (440, 'rock')}
DVARS = '''wallrun_enabled wallRun_maxTimeMs wallRun_maxHeight wallRun_minTriggerSpeed wallRun_minMaintainSpeed wallRun_minForwardMove
wallRun_minHeightOffGround wallRun_minZVel wallRun_peakTest wallRun_speedScale wallRun_jumpHeight wallRun_jumpVelocity wallRun_moveMode
wallRun_frictionScale wallRun_fallStageTimeMs wallRun_sameSurfaceWallrun wallRun_sameSurfaceDelayPeriodMs wallRun_traceDistance
wallRun_combatEnable wallRun_maxTimeMs_zm playerEnergy_maxReserve_zm playerEnergy_enabled playerEnergy_wallRunEnergyEnabled bg_gravity g_speed jump_height'''.split()
STOCK = 'traverse_mode 2 playerEnergy_enabled 0 doublejump_enabled 0 wallRun_peakTest_zm 1 wallRun_maxTimeMs_zm 2500'
THREE = STOCK.replace('enabled 0', 'enabled 1')
TREYARCH = THREE.replace('peakTest_zm 1', 'peakTest_zm 0').replace('2500', '10000')
# lane, milliseconds on a wall before jumping off (0: never), degrees towards the wall, settings
TRIALS = [('360', 0, 25, STOCK), ('360', 0, 25, STOCK), ('360', 0, 25, STOCK.replace('2500', '10000')),
          *((lane, hold, 25, STOCK) for hold in (300, 900) for lane in LANES)]


def test_layout():
    L = types.ModuleType('layout')
    L.__dict__.update({k: v for k, v in vars(real).items() if not k.startswith('__')})
    others = [a for a in real.TITLES if a not in ('landing', 'pit')]
    rooms = {a: L.rect(-3000+400*i, -3000, -2800+400*i, -2800) for i, a in enumerate(others)}
    L.LANES = {lane: 800*i for i, lane in enumerate(LANES)}
    L.COLOURS = L.COLOURS | {f'wall_{lane}': (.3, .4, .3) for lane in LANES}
    L.CELLS = [L.Cell('landing', L.rect(-3000, -2000, -2400, -1400), 0, 400), *(L.Cell(a, r, 0, 200) for a, r in rooms.items())]
    for lane, y in L.LANES.items():
        w = LANES[lane][0]
        L.CELLS += [L.Cell('pit', L.rect(-700, y-w/2, 0, y+w/2), TOP, TOP+900), L.Cell('pit', L.rect(0, y-w/2, LONG, y+w/2), 0, TOP+900)]
    L.SLOPES, L.BLOCKS, L.CARVING, L.VIEWS, L.TOP_VIEW = [], [], None, [], None
    L.START = [(-2900+90*j, -1900+100*i, 0) for j in range(2) for i in range(4)]
    L.JUMPS = {a: (*r[0], 0, 0) for a, r in rooms.items()} | {'landing': (-2900, -1900, 0, 0), 'pit': (-600, 0, TOP, 0)}
    L.JUMPS = {a: L.JUMPS[a] for a in real.TITLES}
    L.WALKS, L.ROCKS, L.LIGHTS, L.CLEARINGS, L.PATHS = [[(-2900, -1900, 0)]], [], [], {}, []
    return L


L = sys.modules['layout'] = test_layout()
import build  # noqa: E402
import build_map as B  # noqa: E402
import testmap  # noqa: E402


def add_trials(text):
    out, blocks = B.Writer(), []
    out.lines, out.count = [], text.count('// entity ')
    for i, (lane, hold, turn, settings) in enumerate(TRIALS):
        width = LANES[lane][0]
        keys = {'classname': 'script_struct', 'targetname': 'wallrun_trial', 'script_int': i, 'radius': width, 'height': hold,
                'script_string': settings, 'angles': f'0 {turn} 0',
                'origin': B.place((-600, L.LANES[lane]+width/2-START_GAP, TOP), 4)}
        out.entity(keys)
    return text+out.text()


def solids(original):
    out = original()
    for lane, y in L.LANES.items():
        w = LANES[lane][0]
        for b in out:
            if b.note == 'pit wall' and abs(sum(p[1] for p in b.outline)/len(b.outline)-y) < 400:
                b.paint = f'wall_{lane}'
        if lane == 'clip':
            for y0 in (y-w/2, y+w/2-8):
                out.append(B.Brush(L.rect(0, y0, LONG, y0+8), 0, TOP+900, 'clip_player', 'clip'))
    return out


def paints(original, source):
    text = original(source)
    for lane, (_, surface) in LANES.items():
        head = text.index(f'"{L.NAME}_wall_{lane}" (')
        end = text.index('}', head)
        text = text[:head]+testmap.swap(text[head:end], '"surfaceType" "<none>"', f'"surfaceType" "{surface}"')+text[end:]
    return text


def files(original):
    script = (ROOT/'tools/wallrun_test.gsc').read_text(encoding='utf-8')
    script = testmap.swap(script, '__DVARS__', ', '.join(f'"{d}"' for d in DVARS))
    data = testmap.files(original(), 'wallrun_test', script, L.NAME)
    client = f'usermaps/{L.NAME}/scripts/zm/{L.NAME}.csc'  # Treyarch's maps switch it on for the player's side as well
    data[client] = testmap.swap(data[client].decode(), 'zm_usermap::main();', '''zm_usermap::main();
	SetDvar( "wallrun_enabled", 1 );''').encode()
    return data


def run(seconds, film, taps):
    import play
    play.u.SetProcessDpiAwarenessContext(play.C.c_void_p(-4))
    if play.pids():
        sys.exit('The game is already running, leaving it alone.')
    began, seen, log, held, shift, looked, result, rec = time.time(), False, '', 0, 0, 0, 'TIME LIMIT', None
    play.small_window('1280x720', '-1600,120', 60)
    play.launch(1)
    try:
        while time.time()-began < seconds:
            if held:  # tap jump about nine times a second; the slow checks below run once a second
                if taps:
                    play.key(0x20, True)
                    time.sleep(.06)
                    play.key(0x20, False)
                time.sleep(.05)
                if time.time()-held > .4:
                    play.key(play.KEY_W, True, True)
                    held = time.time()
                if time.time()-shift > 1.5:  # pressed again and again, since each trial starts a new run
                    play.key(0x10, False)
                    time.sleep(.05)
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
                found = play.window()
                play.window = lambda: found  # looking it up takes longer than a key press may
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
    p.add_argument('--taps', action='store_true', help='tap jump all the time, to jump off the walls')
    a = p.parse_args()
    if a.do == 'run':
        return run(a.seconds, a.film, a.taps)
    map_text, all_files, all_solids, all_paints = B.build, build.files, B.solids, build.paints
    B.build = lambda: add_trials(map_text())
    B.solids = lambda: solids(all_solids)
    build.paints = lambda source: paints(all_paints, source)
    build.files = lambda: files(all_files)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
