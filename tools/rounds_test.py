"""Plays rounds 1 to 10 in the real ravine, with zombies killed by script, and checks the barriers and the pit gate.

    uv run tools/rounds_test.py build                   install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/rounds_test.py run [--film out.mp4]    play it; the numbers go to out/play/rounds.txt
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import rounds  # noqa: E402
import testmap  # noqa: E402

STAND = (900, 2400, 4600)   # x of the player in the landing zone, the wreckage and at the cliff edge


def script():
    spots = (f'( {x}, {round((rounds.face(x, 1)+rounds.face(x, -1))/2)}, 8 )' for x in STAND)
    return (ROOT/'tools/rounds_test.gsc').read_text(encoding='utf-8').replace('__PLACES__', ', '.join(spots))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'run'])
    p.add_argument('--steps', default='')
    p.add_argument('--seconds', type=int, default=480)  # loading, then at most 6 minutes of game
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        return testmap.play_keys('TEST ready', 'TEST done', 'rounds', a.seconds, a.film, taps=False)
    text, files = script(), build.files
    build.files = lambda: testmap.files(files(), 'rounds_test', text, build.NAME)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
