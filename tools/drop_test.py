"""Runs the real drop from top to bottom in the game, steered by a script, and tries the soul boxes with pretended kills.

    uv run tools/drop_test.py build                   install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/drop_test.py run [--film out.mp4]    play it; the numbers go to out/play/drop.txt
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import testmap  # noqa: E402

AWAY = (45, 60)     # how far players look away from the wall when they jump across: one descent each


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'run'])
    p.add_argument('--steps', default='')
    p.add_argument('--seconds', type=int, default=240)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        return testmap.play_keys('TEST ready', 'TEST done', 'drop', a.seconds, a.film)
    script = (ROOT/'tools/drop_test.gsc').read_text(encoding='utf-8').replace('__AWAY__', ', '.join(map(str, AWAY)))
    files = build.files
    build.files = lambda: testmap.files(files(), 'drop_test', script, build.NAME)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
