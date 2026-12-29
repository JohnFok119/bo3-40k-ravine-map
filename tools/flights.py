"""Films camera flights through the lower level: inside the arena, the arena from above without its roof, and the drop cut open.

    uv run tools/flights.py build            build and install the film map (python tools/build.py puts the real one back)
    uv run tools/flights.py film [name ...]  film the flights into out/films

The film map is the real one plus a copy of arena and drop beside it, without roof and south wall and with bright markers.
"""
import argparse
import math
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'mapgen'), str(ROOT/'tools')]
import build  # noqa: E402
import build_map as B  # noqa: E402
import layout as L  # noqa: E402
import testmap  # noqa: E402

STEP = .25          # seconds between two camera points
ASIDE = 7000        # how far north the open copy stands
CUT = L.DEEP+330    # rock in the copy is cut off here


def markers():
    """Bright discs on the copy's floor: teal where a soul box may stand, green the entrance, orange the gate."""
    paint = {'entrance': 'shop', 'gate': 'barrier'}
    for name, (x, y) in L.CLEARINGS.items():
        yield B.Brush(L.ring(x, y+ASIDE, 130, 16), L.DEEP, L.DEEP+6, paint.get(name, 'crystal'), 'marker')


def planned_drop(x0, x1, y0, y1):
    """The plan until ravine-C3 builds it: white ledges, and strips where players run, pink on the far wall, green on the near one."""
    down = -L.DEEP/4
    for i in range(4):
        start, end = (x0+160, x1-160) if i % 2 == 0 else (x1-160, x0+160)
        for j in range(3):
            a, b = ((start+(end-start)*(j+f)/3, -down*(i+(j+f)/3)+60) for f in (.12, .88))
            (xa, za), (xb, zb) = sorted((a, b))
            y = y1-12 if j % 2 == 0 else y0
            yield B.Brush(L.rect(xa, y, xb, y+12), [za-22, zb-22, zb-22, za-22], [za+22, zb+22, zb+22, za+22],
                          'perk' if j % 2 == 0 else 'shop', 'planned run')
        z = -down*(i+1)
        if i < 3:
            yield B.Brush(L.rect(x1-150, y0, x1, y1) if i % 2 == 0 else L.rect(x0, y0, x0+150, y1), z-20, z, 'carving', 'planned ledge')


def open_copy():
    x0, x1, y0, y1 = L.EDGE_X, max(x for c in L.drop.CELLS for x, _ in c.outline), *L.EDGE_Y
    for b in B.solids():
        xs, ys = zip(*b.outline)
        arena = b.paint == 'arena' and min(b.low) >= L.DEEP-L.WALL and max(xs) <= L.ARENA_X[1]+L.WALL
        drop = min(xs) >= x0-1 and max(xs) <= x1+L.WALL+1 and min(ys) >= y0-1
        if not (arena or drop) or (arena and min(b.low) > L.DEEP+100):
            continue
        cut = CUT if arena else 200
        yield B.Brush([(x, y+ASIDE) for x, y in b.outline], [min(z, cut-20) for z in b.low], [min(z, cut) for z in b.high],
                      'landing' if b.note == 'rock' else b.paint, 'copy')
    yield from markers()
    yield from planned_drop(x0, x1, y0+ASIDE, y1+ASIDE)


def smooth(points, speed):
    """A curve through all points (Catmull-Rom), cut into steps of equal length."""
    ends = [points[0], *points, points[-1]]
    line = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for i in range(60):
            t = i/60
            line.append(tuple(.5*(2*q+(r-p)*t+(2*p-5*q+4*r-s)*t*t+(3*q-p-3*r+s)*t**3) for p, q, r, s in zip(a, b, c, d)))
    line.append(points[-1])
    out, want, gone = [line[0]], speed*STEP, 0
    for a, b in zip(line, line[1:]):
        size = math.dist(a, b)
        while size and gone+size >= want:
            f = (want-gone)/size
            a = tuple(p+(q-p)*f for p, q in zip(a, b))
            out.append(a)
            size, gone = math.dist(a, b), 0
        gone += size
    return out


def inside():
    path = smooth([(x, y, z+85) for x, y, z in L.arena.WALK], 420)
    ahead = int(500/(420*STEP))
    return [(p, path[min(i+ahead, len(path)-1)] if i+1 < len(path) else None) for i, p in enumerate(path)]


def whole():
    x, y = sum(L.ARENA_X)/2, sum(L.ARENA_Y)/2+ASIDE
    out, n = [], int(26/STEP)
    for i in range(n+1):
        t = i/n
        turn = math.radians(-90+360*t)
        far, up = 3300-900*math.sin(math.pi*t), 3300-1300*math.sin(math.pi*t)
        out.append(((x+far*math.cos(turn), y+far*math.sin(turn), L.DEEP+up), (x, y, L.DEEP)))
    return out


def drop():
    x = sum(p[0] for p in L.drop.CELLS[0].outline)/4
    y = sum(L.EDGE_Y)/2+ASIDE
    path = smooth([(x-1500, y-1500, 500), (x-500, y-1700, 200), (x, y-1500, -300), (x+100, y-1200, -900),
                   (x-100, y-1300, -1250), (x, y-2300, -700)], 260)
    return [(p, (x, y, max(min(p[2]-150, 0), -1350) if i < len(path)*.8 else -750)) for i, p in enumerate(path)]


# blood: the way through the arena again, with a pretended kill every second and a half
FLIGHTS = {'inside': inside, 'whole': whole, 'drop': drop, 'blood': inside}


def add_flights(text):
    out = B.Writer()
    out.lines, out.count = [], text.count('// entity ')
    for name, make in FLIGHTS.items():
        yaw, angles = None, (0, 0)
        out.entity({'classname': 'script_struct', 'targetname': 'flight_start', 'script_noteworthy': name, 'origin': '0 0 100'})
        for i, (eye, target) in enumerate(make()):
            if target and math.dist(eye, target) > 1:
                pitch, new, _ = map(float, B.look(eye, target).split())
                yaw = new if yaw is None else yaw+(new-yaw+180) % 360-180  # never the long way round
                angles = (pitch, yaw)
            out.entity({'classname': 'script_struct', 'targetname': name, 'script_int': i, 'origin': B.place(eye),
                        'angles': f'{B.number(angles[0])} {B.number(angles[1])} 0'})
    return text+out.text()


def install(steps):
    solids, text, files = B.solids, B.build, build.files
    copy = list(open_copy())
    B.solids = lambda: solids()+copy
    B.build = lambda: add_flights(text())
    script = (ROOT/'tools/flights.gsc').read_text(encoding='utf-8').replace('__STEP__', str(STEP))
    build.files = lambda: testmap.files(files(), 'flights', script, L.NAME)
    sys.argv = ['build.py']+(['--steps', steps] if steps else [])
    build.main()


def film(wanted, seconds, size):
    import play
    import record
    play.u.SetProcessDpiAwarenessContext(play.C.c_void_p(-4))
    if play.pids():
        sys.exit('The game is already running, leaving it alone.')
    began, seen, log, rec, now, result, done = time.time(), False, '', None, None, 'TIME LIMIT', []
    play.small_window(size, '-1600,120', 30)
    play.launch(1)
    try:
        while time.time()-began < seconds:
            time.sleep(.3)
            if play.LOG.exists() and play.LOG.stat().st_mtime >= began:
                log = play.LOG.read_text(encoding='latin-1')
            if play.pids():
                seen = True
            elif seen:
                result = 'GAME CLOSED OR CRASHED'
                break
            if 'Com_ERROR' in log or play.script_errors(log):
                result = 'STOPPED AT AN ERROR'
                break
            waits = [n for n in re.findall(r'TEST flight waits (\w+)', log) if n not in done]
            if rec and f'TEST flight over {now}' in log:
                rec.stop(gain=1/record.QUIET)
                print('film', rec.save(), flush=True)
                rec = None
                done.append(now)
            elif not rec and waits:
                now = waits[-1]
                if now in wanted:
                    if (old := play.volume(False, record.QUIET)) and not play.VOLUME.exists():
                        play.VOLUME.write_text(str(old[0]))
                    target = ROOT/f'out/films/{now}.mp4'
                    target.parent.mkdir(parents=True, exist_ok=True)
                    rec = record.Film(play.window()[0], play.pids()[0], target, *map(int, size.split('x')))
                else:
                    done.append(now)
                play.key(0x46, True)
                time.sleep(.3)
                play.key(0x46, False)
            elif not rec:
                play.volume(True)
                if 'TEST' not in log and 'Common Initialization Complete' in log:
                    play.click()
            if set(wanted) <= set(done) and ('blood' not in wanted or 'TEST flights done' in log):
                result = 'DONE'
                break
    finally:
        if rec:
            rec.stop(gain=1/record.QUIET)
        if seen and result != 'DONE':
            play.picture(play.WORK/'flights-end.png')
        play.stop()
    (play.WORK/'console.log').write_text(log, encoding='latin-1')
    print(f'{result} after {time.time()-began:.0f} s')
    print('\n'.join(play.script_errors(log)[:3]))
    return result != 'DONE'


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument('do', choices=['build', 'film'])
    p.add_argument('names', nargs='*')
    p.add_argument('--steps', default='')
    p.add_argument('--seconds', type=int, default=360)
    p.add_argument('--size', default='1920x1080')
    a = p.parse_args()
    return install(a.steps) if a.do == 'build' else film(a.names or list(FLIGHTS), a.seconds, a.size)


if __name__ == '__main__':
    sys.exit(main())
