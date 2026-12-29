"""Plays the whole map by itself, from the landing zone into the boss room, and films it. See tools/playthrough.gsc.

    uv run tools/playthrough.py build [--part 4]         install the map with the player script, starting at that part:
                                                         0 landing, 1 wreckage, 2 cliff, 3 drop, 4 arena, 5 hall
    uv run tools/playthrough.py run [--film out.mp4]     play it; what happened goes to out/play/playthrough.txt
python tools/build.py --steps stage,link,install puts the real map back.
"""
import argparse
import heapq
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import arena  # noqa: E402
import arena_things as AT  # noqa: E402
import testmap  # noqa: E402

GRID, BODY = 20, 24     # the player is 15 wide to each side; the rest is for not scraping along walls
BESIDE_BOX = 90, 160    # where to stand to fill a box


def route(name, near):
    """Corner points of the shortest way from the middle of a clearing to a place beside its box, round every wall."""
    box, start = AT.box_spots()[name][:2], arena.CLEARINGS[name]
    free = lambda p: all(AT.from_outline(p, o) >= BODY for o in near.get((int(p[0]//100), int(p[1]//100)), ()))
    spots = lambda a, b: ((a[0]+(b[0]-a[0])*i/n, a[1]+(b[1]-a[1])*i/n) for n in [max(1, int(math.dist(a, b)/10))] for i in range(n+1))
    queue, came, cost, ok = [(0, start)], {start: None}, {start: 0}, {}
    while queue:
        far, here = heapq.heappop(queue)
        if far > cost[here]:
            continue
        if BESIDE_BOX[0] <= math.dist(here, box) <= BESIDE_BOX[1]:
            break
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            there = here[0]+dx*GRID, here[1]+dy*GRID
            if there not in ok:
                ok[there] = math.dist(there, start) < 1100 and free(there)
            step = far+math.hypot(dx, dy)*GRID
            if ok[there] and step < cost.get(there, math.inf):
                cost[there], came[there] = step, here
                heapq.heappush(queue, (step, there))
    else:
        raise SystemExit(f'No way to the box in {name}')
    way = [here]
    while came[way[-1]]:
        way.append(came[way[-1]])
    way.reverse()
    out = [way[0]]
    while out[-1] != way[-1]:  # straight on to the furthest point that can be walked to in a line
        i = way.index(out[-1])
        out.append(next(p for p in reversed(way[i+1:]) if p == way[i+1] or all(map(free, spots(out[-1], p)))))
    return out[1:] or [way[0]]


def routes():
    near = AT.by_square(AT.obstacles()+[AT.turned(x, y, *AT.BOX_SIZE[:2], yaw) for x, y, yaw in AT.box_spots().values()], BODY)
    return '\n'.join(f'\tlevel.routes[ "{name}" ] = Array( {", ".join(f"( {x:.0f}, {y:.0f}, {AT.DEEP} )" for x, y in route(name, near))} );'
                     for name in AT.BOX_NAMES)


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
    script = (ROOT/'tools/playthrough.gsc').read_text(encoding='utf-8').replace('__PART__', str(a.part)).replace('//__ROUTES__', routes())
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
