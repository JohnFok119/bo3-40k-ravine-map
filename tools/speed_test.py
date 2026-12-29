"""Shows the frame rate with 24 zombies at the busiest places, and that of The Giant to compare it with.

    uv run tools/speed_test.py build    install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/speed_test.py run      pictures of the game's own frame counter, side by side in out/play/speed.png
    uv run tools/speed_test.py giant    the same for The Giant at the start of round 1, which has fewer zombies and so runs faster
The frame cap is off in both. The window must be the same size, since the graphics card sets the pace.
"""
import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import play  # noqa: E402
import testmap  # noqa: E402

EVERY, COUNTER = .8, (1180, 45, 1291, 105)   # seconds between pictures; where the counter is in one


def shots(place, seconds, out):
    from PIL import Image
    path, end = play.WORK/'speed-one.png', time.time()+seconds
    while time.time() < end:
        if play.picture(path):
            out.append((place, Image.open(path).convert('RGB')))
        time.sleep(EVERY)


def sheet(taken, path):
    """The counters of each place in a row, and its last picture whole."""
    from PIL import Image
    places = list(dict.fromkeys(p for p, _ in taken))
    out = Image.new('RGB', (12*111+480, 270*len(places)))
    for y, place in enumerate(places):
        mine = [im for p, im in taken if p == place]
        for x, im in enumerate(mine[:24]):
            out.paste(im.crop(COUNTER), (111*(x % 12), 270*y+70*(x//12)))
        out.paste(mine[-1].resize((480, 270)), (12*111, 270*y))
    out.save(path)
    print(path, places)


def run(giant, seconds):
    play.u.SetProcessDpiAwarenessContext(play.C.c_void_p(-4))
    if play.pids():
        sys.exit('The game is already running, leaving it alone.')
    began, taken, done = time.time(), [], set()
    play.small_window('1280x720', '-1600,120', 1000)
    if giant:
        subprocess.Popen([play.STEAM, '-applaunch', play.APP, '+set', 'developer', '1', '+set', 'logfile', '2', '+devmap', 'zm_factory'])
    else:
        play.launch(1)
    log = ''
    try:
        while time.time()-began < seconds:
            time.sleep(.3)
            if play.LOG.exists() and play.LOG.stat().st_mtime >= began:
                log = play.LOG.read_text(encoding='latin-1')
            play.volume(True)
            if 'Com_ERROR' in log or (not giant and play.script_errors(log)):
                print('STOPPED AT AN ERROR', (play.script_errors(log) or [''])[0])
                break
            if 'Common Initialization Complete' in log and 'TEST ready' not in log and not taken:
                play.click()
            if giant and 'ModLoad done' in log or giant and 'zm_factory' in log and 'ZOMBIE_PERK' in log:
                time.sleep(25)  # the black screen and the first zombies
                shots('giant', 20, taken)
                break
            for place in re.findall(r'TEST place (\S+)', log):
                if place not in done:
                    done.add(place)
                    shots(place, 7, taken)
            if 'TEST done' in log:
                break
    finally:
        play.stop()
    print('\n'.join(dict.fromkeys(re.findall(r'TEST [^\r\n]*', log))))
    if taken:
        sheet(taken, play.WORK/('speed-giant.png' if giant else 'speed.png'))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'run', 'giant'])
    p.add_argument('--steps', default='stage,link,install', help='enough while only scripts changed')
    p.add_argument('--seconds', type=int, default=280)
    a = p.parse_args()
    if a.do != 'build':
        return run(a.do == 'giant', a.seconds)
    script, files = (ROOT/'tools/speed_test.gsc').read_text(encoding='utf-8'), build.files
    build.files = lambda: testmap.files(files(), 'speed_test', script, build.NAME)
    sys.argv = ['build.py', '--steps', a.steps]
    build.main()


if __name__ == '__main__':
    sys.exit(main())
