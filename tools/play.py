"""Starts the installed map through Steam.

    python tools/play.py                          play it: your own settings, full sound
                                                  (hold Use and tap Melee in the game to jump to the next area)
    uv run tools/play.py --test views             a picture of every area and one from above, into out/play
    uv run tools/play.py --test walk --film F.mp4 the player walks the whole map by itself, filmed
    uv run tools/play.py --test jumps             presses the next-area key until every area has shown its name

A test runs in a small muted window, stops at the end or at the time limit, reports every script error, closes the game and
puts the player's settings back. It reads nothing from the game's memory and changes nothing in it; it only presses keys in
the game's own window. Started from bo3-zerk-foam-mod/tools/game.py."""
import argparse
import ctypes as C
import ctypes.wintypes as W
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.coinit_flags = 0  # record.py needs the multithreaded COM apartment
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'mapgen'))
import layout  # noqa: E402

GAME = Path(os.getenv('BO3_GAME', 'D:/SteamLibrary/steamapps/common/Call of Duty Black Ops III'))
STEAM = os.getenv('STEAM_EXE', r'C:\Program Files (x86)\Steam\steam.exe')
EXE, APP = 'BlackOps3.exe', '311210'
WORK = ROOT/'out/play'
LOG, INI, BACKUP, VOLUME = GAME/'console_mp.log', GAME/'players/config.ini', WORK/'players-backup', WORK/'volume.txt'
KEY_W, SCAN_UP = 0x57, 0xC0000000
START_KEYS = {'walk': (0x46, 0x52, 0x20), 'views': (0x46, 0x52, 0x45), 'jumps': (0x46, 0x56)}
# F, R and space; F, R and E; F and V: see dev.gsc

u, g = C.windll.user32, C.windll.gdi32
for f, r, a in ((u.GetDC, W.HDC, [W.HWND]), (u.PrintWindow, W.BOOL, [W.HWND, W.HDC, W.UINT]), (u.ReleaseDC, C.c_int, [W.HWND, W.HDC]),
                (g.CreateCompatibleDC, W.HDC, [W.HDC]), (g.CreateCompatibleBitmap, W.HBITMAP, [W.HDC, C.c_int, C.c_int]),
                (g.SelectObject, W.HGDIOBJ, [W.HDC, W.HGDIOBJ]), (g.DeleteObject, W.BOOL, [W.HGDIOBJ]), (g.DeleteDC, W.BOOL, [W.HDC]),
                (g.GetDIBits, C.c_int, [W.HDC, W.HBITMAP, W.UINT, W.UINT, C.c_void_p, C.c_void_p, W.UINT]),
                (u.PostMessageW, W.BOOL, [W.HWND, W.UINT, W.WPARAM, W.LPARAM])):
    f.restype, f.argtypes = r, a


def pids():
    out = subprocess.run(['tasklist', '/FI', f'IMAGENAME eq {EXE}', '/FO', 'CSV', '/NH'], capture_output=True, text=True).stdout
    return [int(m) for m in re.findall(r'"BlackOps3\.exe","(\d+)"', out, re.I)]


def window():
    """The game's biggest visible window, or None."""
    want, found = set(pids()), []

    @C.WINFUNCTYPE(W.BOOL, W.HWND, W.LPARAM)
    def look(h, _):
        p, r = W.DWORD(), W.RECT()
        u.GetWindowThreadProcessId(h, C.byref(p))
        if p.value in want and u.IsWindowVisible(h):
            u.GetWindowRect(h, C.byref(r))
            found.append(((r.right-r.left)*(r.bottom-r.top), h, r.right-r.left, r.bottom-r.top))
        return True
    u.EnumWindows(look, 0)
    return max(found)[1:] if found else None


def picture(path):
    from PIL import Image
    if not (found := window()):
        return False
    h, w, ht = found
    dc = u.GetDC(None); mem = g.CreateCompatibleDC(dc); bmp = g.CreateCompatibleBitmap(dc, w, ht); g.SelectObject(mem, bmp)
    u.PrintWindow(h, mem, 2)
    head = (C.c_uint32*10)(40, w, (-ht) & 0xffffffff, 1 | (32 << 16)); buf = C.create_string_buffer(w*ht*4)
    g.GetDIBits(mem, bmp, 0, ht, buf, head, 0); g.DeleteObject(bmp); g.DeleteDC(mem); u.ReleaseDC(None, dc)
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.frombuffer('RGB', (w, ht), buf, 'raw', 'BGRX', 0, 1).save(path)
    return True


def key(code, down, again=False):
    """Sent to the game's window only, so it works while the PC is used for something else."""
    if found := window():
        flags = 1 | u.MapVirtualKeyW(code, 0) << 16 | (0x40000000 if again else 0) | (0 if down else SCAN_UP)
        u.PostMessageW(found[0], 0x100 if down else 0x101, code, flags)


def mouse(down):
    """The left mouse button, sent to the game's window only."""
    if found := window():
        u.PostMessageW(found[0], 0x201 if down else 0x202, 1 if down else 0, 360 << 16 | 640)


def start_test(test):
    for code in START_KEYS[test]:
        key(code, True)
    time.sleep(.4)
    for code in START_KEYS[test]:
        key(code, False)
    time.sleep(.4)


def click():
    """Skips the intro movie."""
    if found := window():
        u.PostMessageW(found[0], 0x201, 1, 400 << 16 | 640); time.sleep(.1); u.PostMessageW(found[0], 0x202, 0, 400 << 16 | 640)


def volume(mute, level=None):
    """Windows remembers both per program, so stop() always puts them back. Returns the levels before the change."""
    from pycaw.pycaw import AudioUtilities
    found = [d for d in AudioUtilities.GetAllSessions() if d.Process and d.Process.name().lower() == EXE.lower()]
    before = [d.SimpleAudioVolume.GetMasterVolume() for d in found]
    for d in found:
        if level is not None:
            d.SimpleAudioVolume.SetMasterVolume(level, None)
        d.SimpleAudioVolume.SetMute(int(mute), None)
    return before


def script_errors(text):
    """Every script error in the game's log: while running (a block with the call stack) and while loading (one line)."""
    blocks = [b.split('*'*36)[0][:1500].strip(' *\r\n') for b in text.split('* script error *')[1:]]
    return blocks+re.findall(r'(?m)^\[[^\]]*\]\[SCRIPTERROR\]  Error: (\*{4} .*)$', text)


def walking(text):
    return text.rfind('TEST walk') >= 0 and 'TEST walk done' not in text


def launch(developer):
    # fs_game is this map, so no other mod can be loaded with it.
    args = ['+set', 'fs_game', layout.NAME, '+set', 'developer', str(developer), '+set', 'logfile', '2',
            '+devmap', layout.NAME]
    subprocess.Popen([STEAM, '-applaunch', APP, *args])


def small_window(size, place, fps):
    if BACKUP.exists():
        sys.exit(f'Settings of an earlier test were not put back: {BACKUP}. Run: uv run tools/play.py --stop')
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.copytree(GAME/'players', BACKUP)
    text, (x, y) = INI.read_text(encoding='utf-8'), place.split(',')
    for key, value in {'FullScreenMode': '0', 'WindowX': x, 'WindowY': y, 'WindowSize': size, 'MaxFPS': str(fps)}.items():
        text, n = re.subn(rf'(?m)^{key} = "[^"]*"', f'{key} = "{value}"', text)
        if n != 1:
            sys.exit(f'{key} not found in {INI}')
    INI.write_text(text, encoding='utf-8')


def stop():
    """Close the game and put sound and settings back."""
    try:
        level = float(VOLUME.read_text()) if VOLUME.exists() else None
        if volume(False, level):
            VOLUME.unlink(missing_ok=True)
        elif level is not None:
            print(f'SOUND NOT RESTORED: set BlackOps3 back to {level} in the Windows volume mixer.')
    except ImportError:
        print('Sound not touched: pycaw is missing.')
    if found := window():
        u.PostMessageW(found[0], 0x10, 0, 0)
    for wait, force in ((60, True), (30, False)):
        end = time.time()+wait
        while pids() and time.time() < end:
            time.sleep(.5)
        if pids() and force:
            subprocess.run(['taskkill', '/F', '/IM', EXE], capture_output=True); print('had to force the game to close')
    if pids():
        sys.exit('The game is still running; settings not put back.')
    marker = GAME/'blackops3.start'  # empty file left by a crash; it makes the next start stop at a Safe Mode question
    if marker.exists() and not marker.stat().st_size:
        marker.unlink()
    if BACKUP.exists():
        for f in BACKUP.rglob('*'):
            here = GAME/'players'/f.relative_to(BACKUP)
            if f.is_file() and (not here.exists() or here.read_bytes() != f.read_bytes()):
                shutil.copy2(f, here)
        shutil.rmtree(BACKUP)
    print('game closed, settings put back')


def run_test(a):
    began, film, seen, held, taken, shot, clock, asked = time.time(), None, False, 0, [], 0, float('inf'), 0
    text = lambda: LOG.read_text(encoding='latin-1') if LOG.exists() and LOG.stat().st_mtime >= began else ''
    small_window(a.size, a.place, 30)  # filming needs the cap, or the game starves the recorder
    launch(1)
    done = f'TEST {a.test} done'
    result = 'TIME LIMIT'
    try:
        while time.time()-began < a.seconds:
            time.sleep(.1 if seen else .5)
            log = text()
            if pids():
                seen = True
            elif seen:
                result = 'GAME CLOSED OR CRASHED'
                break
            if 'Com_ERROR' in log or script_errors(log):
                result = 'STOPPED AT AN ERROR'
                time.sleep(1)
                break
            if not film:
                volume(True)
            if 'TEST ready' not in log:
                if 'Common Initialization Complete' in log:
                    click()
                continue
            if "Loading fastfile 'core_frontend'" in log.split('TEST ready')[-1]:
                result = 'MATCH ENDED, BACK IN THE MENU'
                break
            if a.test == 'jumps':
                if all(title in log.split('TEST ready')[1] for title in list(layout.TITLES.values())[1:]):
                    result = 'DONE'
                    break
                start_test('jumps')
                time.sleep(1.5)
                continue
            if f'TEST {a.test}' not in log:
                if time.time()-asked > 8:  # not again while the answer is still on its way: the keys would make the player jump
                    start_test(a.test)
                    asked = time.time()
                continue
            if a.film and not film:
                import record
                old = volume(False, record.QUIET)
                if old:
                    VOLUME.write_text(str(old[0]))
                    a.film.parent.mkdir(parents=True, exist_ok=True)
                    film = record.Film(window()[0], pids()[0], a.film)
            if a.test == 'views' and time.time()-shot > 1:
                shot = time.time()
                if picture(WORK/f'shot-{len(taken)}.png'):
                    taken.append(shot)
                # The log comes seconds late, each line with the game's own time. The quickest line tells how the clocks differ.
                stamps = re.findall(r'(?m)^\[ *(\d+)\]', log[-2000:])
                if stamps:
                    clock = min(clock, time.time()-int(stamps[-1])/1000)
            if walking(log) and time.time()-held > .4:
                key(KEY_W, True, bool(held))
                held = time.time()
            if done in log:
                result = 'DONE'
                time.sleep(1.5)
                break
    finally:
        if held:
            key(KEY_W, False)
        if film:
            try:
                film.stop(gain=1/record.QUIET)
            except Exception as error:
                print('FILM FAILED', repr(error)); film = None
        if seen and result == 'TIME LIMIT':
            picture(WORK/'at-time-limit.png')
        log = text()
        if log:
            (WORK/'console.log').write_text(log, encoding='latin-1')
        stop()
        if film:
            print('film', a.film, film.save())
    for line in dict.fromkeys(re.findall(r'TEST [^\r\n]*', log)):
        print(line)
    if a.test == 'views' and taken:
        for stamp, name in re.findall(r'(?m)^\[ *(\d+)\].*TEST view (\S+)', log):
            when = int(stamp)/1000+clock+4  # each spot is held for 8 s; clock is up to 3 s late
            best = min(range(len(taken)), key=lambda i: abs(taken[i]-when))
            shutil.copy2(WORK/f'shot-{best}.png', WORK/f'{name}.png')
        for old in WORK.glob('shot-*.png'):
            old.unlink()
        print('pictures in', WORK)
    errors = script_errors(log)
    print(f'{result} after {time.time()-began:.0f} s, script errors: {len(errors)}')
    for error in errors[:3] or re.findall(r'(?s)Com_ERROR.{0,400}', log)[:1]:
        print(error)
    return result != 'DONE' or bool(errors)


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('--test', choices=['walk', 'views', 'jumps'])
    p.add_argument('--film', type=Path, help='with --test: film it, with the game\'s sound')
    p.add_argument('--seconds', type=int, default=300, help='time limit of a test')
    p.add_argument('--size', default='1280x720'); p.add_argument('--place', default='-1600,120', help='where the test window goes')
    p.add_argument('--stop', action='store_true', help='close the game and put the settings back')
    a = p.parse_args()
    u.SetProcessDpiAwarenessContext(C.c_void_p(-4))
    if a.stop:
        return stop()
    if pids():
        sys.exit('The game is already running, leaving it alone.')
    if not (GAME/f'usermaps/{layout.NAME}/zone/{layout.NAME}.ff').is_file():
        sys.exit('The map is not installed. Run: python tools/build.py')
    if a.test:
        return run_test(a)
    launch(0)
    print('Starting. The map loads by itself.')


if __name__ == '__main__':
    sys.exit(main())
