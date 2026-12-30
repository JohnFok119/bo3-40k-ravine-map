"""Tries the dark arena in the game with real zombies and an unhurtable player: rising, soul boxes, blood pools, the gate.

    uv run tools/arena_test.py build                  install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/arena_test.py run [--film out.mp4]   play it; the numbers go to out/play/arena.txt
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
    p.add_argument('--seconds', type=int, default=360)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        # play_keys holds forward and sprint; the test script freezes the player, so they change nothing.
        return testmap.play_keys('TEST ready', 'TEST done', 'arena', a.seconds, a.film, taps=False)
    script = (ROOT/'tools/arena_test.gsc').read_text(encoding='utf-8')
    files = build.files
    build.files = lambda: testmap.files(files(), 'arena_test', script, build.NAME)
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
