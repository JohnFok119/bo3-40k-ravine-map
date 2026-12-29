"""Plays three dog rounds in the real game: one that starts in the ravine and ends in the dark arena, one wholly in the arena,
and one with a second player where no dog can go.

    uv run tools/dogs_test.py build [--steps stage,link,install]   install the map with the test script (python tools/build.py
                                                                   puts the real one back)
    uv run tools/dogs_test.py run [--film out.mp4]                 play it; what happened goes to out/play/dogs.txt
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
    p.add_argument('--seconds', type=int, default=520)
    p.add_argument('--film', type=Path)
    a = p.parse_args()
    if a.do == 'run':
        return testmap.play_keys('TEST ready', 'TEST done', 'dogs', a.seconds, a.film, taps=False)
    script, files = (ROOT/'tools/dogs_test.gsc').read_text(encoding='utf-8'), build.files
    helper = (ROOT/'tools/fall_test.gsc').read_bytes()    # for its bot

    def both():
        data = testmap.files(files(), 'dogs_test', script, build.NAME)
        data[f'usermaps/{build.NAME}/scripts/zm/ravine/fall_test.gsc'] = helper
        data[f'usermaps/{build.NAME}/zone_source/{build.NAME}.zone'] += b'\nscriptparsetree,scripts/zm/ravine/fall_test.gsc\n'
        return data
    build.files = both
    sys.argv = ['build.py']+(['--steps', a.steps] if a.steps else [])
    build.main()


if __name__ == '__main__':
    sys.exit(main())
