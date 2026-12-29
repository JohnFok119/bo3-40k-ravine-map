"""Tries the fall rules of the drop in the game with a second player, a bot, steered by a script. See tools/fall_test.gsc.

    uv run tools/fall_test.py build    install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/fall_test.py run      play it; the results go to out/play/fall.txt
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
    p.add_argument('--steps', default='')
    p.add_argument('--seconds', type=int, default=300)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        # Forward is held from "TEST ready" on, which the script prints when the downed player is to crawl. No jumping.
        return testmap.play_keys('TEST ready', 'TEST done', 'fall', a.seconds, a.film, taps=False)
    script = (ROOT/'tools/fall_test.gsc').read_text(encoding='utf-8')
    files = build.files
    build.files = lambda: testmap.files(files(), 'fall_test', script, build.NAME)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
