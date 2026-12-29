"""Tries respawns, teleporter, all shops and the boss door in the game with a second player, a bot. See tools/journey_test.gsc.

    uv run tools/journey_test.py build    install the map with the test script (python tools/build.py puts the real one back)
    uv run tools/journey_test.py run      play it; the results go to out/play/journey.txt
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
    p.add_argument('--seconds', type=int, default=420)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        # The Use key buys what the script puts the player in front of. The player cannot walk or jump.
        return testmap.play_keys('TEST ready', 'TEST done', 'journey', a.seconds, a.film, taps=False, use=True)
    script = (ROOT/'tools/journey_test.gsc').read_text(encoding='utf-8')
    files = build.files
    helper = (ROOT/'tools/fall_test.gsc').read_bytes()    # for its bot

    def both():
        data = testmap.files(files(), 'journey_test', script, build.NAME)
        data[f'usermaps/{build.NAME}/scripts/zm/ravine/fall_test.gsc'] = helper
        data[f'usermaps/{build.NAME}/zone_source/{build.NAME}.zone'] += b'\nscriptparsetree,scripts/zm/ravine/fall_test.gsc\n'
        return data
    build.files = both
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
