"""Plays the whole map by itself, from the landing zone into the boss room, and films it. See tools/playthrough.gsc.

    uv run tools/playthrough.py build [--part 4]         install the map with the player script, starting at that part:
                                                         0 landing, 1 wreckage, 2 cliff, 3 drop, 4 arena, 5 hall
    uv run tools/playthrough.py run [--film out.mp4]     play it; what happened goes to out/play/playthrough.txt
python tools/build.py --steps stage,link,install puts the real map back.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import testmap  # noqa: E402

def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'run'])
    p.add_argument('--part', type=int, default=0)
    p.add_argument('--steps', default='stage,link,install', help='enough while only scripts changed')
    p.add_argument('--seconds', type=int, default=1000)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        return testmap.play_keys('TEST ready', 'TEST done', 'playthrough', a.seconds, a.film, fire=True)
    script = (ROOT/'tools/playthrough.gsc').read_text(encoding='utf-8').replace('__PART__', str(a.part))
    helper = (ROOT/'tools/drop_test.gsc').read_text(encoding='utf-8').replace('__AWAY__', '45')
    files = build.files

    def both():
        data = testmap.files(files(), 'playthrough', script, build.NAME)
        base = f'usermaps/{build.NAME}/'
        data[f'{base}scripts/zm/ravine/drop_test.gsc'] = helper.encode()    # for its wall-running
        data[f'{base}zone_source/{build.NAME}.zone'] += b'\nscriptparsetree,scripts/zm/ravine/drop_test.gsc\n'
        return data
    build.files = both
    sys.argv = ['build.py', '--steps', a.steps]
    build.main()


if __name__ == '__main__':
    sys.exit(main())
