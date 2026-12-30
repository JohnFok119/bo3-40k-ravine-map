"""For tools that put a test version of the map in place of the installed one: swaps our developer script for a test script."""
import re
import sys
import time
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


def play_keys(ready, done, name, seconds, film=None, taps=True, fire=False, use=False):
    """Starts the game and holds forward and, without use, sprint, tapping jump and the fire button and holding Use again and again if asked, from the text ready until the text done.
    Everything the test script printed goes to out/play/<name>.txt."""
    import play
    play.u.SetProcessDpiAwarenessContext(play.C.c_void_p(-4))
    if play.pids():
        sys.exit('The game is already running, leaving it alone.')
    began, seen, log, held, shift, looked, result, rec = time.time(), False, '', 0, 0, 0, 'TIME LIMIT', None
    play.small_window('1280x720', '-1600,120', 60)
    play.launch(1)
    try:
        while time.time()-began < seconds:
            if held and use:  # held .7 s, as the game asks for, then let go for a moment
                # The slow checks below may only come after the key is up, or the game never sees a new press.
                pressed = time.time()
                while time.time()-pressed < .8:
                    play.key(0x46, True, time.time()-pressed > .1)
                    time.sleep(.05)
                play.key(0x46, False)
                time.sleep(.15)
            if held:  # tap jump about nine times a second; the slow checks below run once a second
                if taps:
                    play.key(0x20, True)
                    time.sleep(.06)
                    play.key(0x20, False)
                if fire:
                    play.mouse(True)
                time.sleep(.05)
                if fire:
                    play.mouse(False)
                if time.time()-held > .4:
                    play.key(play.KEY_W, True, True)
                    held = time.time()
                # Pressed again and again, since each trial starts a new run. Not in the shops: sprinting lowers the gun and Use breaks off.
                if not use and time.time()-shift > 1.5:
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
            if ready not in log:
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
            if held and "Loading fastfile 'core_frontend'" in log.split(ready)[-1]:
                result = 'MATCH ENDED, BACK IN THE MENU'
                break
            if done in log:
                result = 'DONE'
                break
    finally:
        for code in (play.KEY_W, 0x10, 0x20, 0x46):
            play.key(code, False)
        if rec:
            rec.stop(gain=1/record.QUIET)
        if seen and result != 'DONE':
            play.picture(play.WORK/f'{name}-end.png')
        play.stop()
        if rec:
            print('film', film, rec.save())
    (play.WORK/'console.log').write_text(log, encoding='latin-1')
    lines = list(dict.fromkeys(re.findall(r'TEST ([^\r\n]*)', log)))
    (play.WORK/f'{name}.txt').write_text('\n'.join(lines))
    print(f'{result} after {time.time()-began:.0f} s')
    print('\n'.join(play.script_errors(log)[:3] or re.findall(r'(?s)Com_ERROR.{0,400}', log)[:1]))
    print('\n'.join(line for line in lines if not re.match(r'\d+ s ', line)))
    return result != 'DONE'
