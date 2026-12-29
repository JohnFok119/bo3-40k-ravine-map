"""Create a new Radiant map using the installed Zombies template for entity defaults."""

import json
import re
import uuid
from pathlib import Path

from assets import SKYBOX, STAGE
from terrain import DROPS, ENTRIES, RIM_HEIGHT, RIM_VARIATION, UNITS, WORK, bank

SKY_HEIGHT = round(RIM_HEIGHT * (1 + RIM_VARIATION) * UNITS) + 256
NAME = 'zm_cut'
USERMAP = Path('usermaps') / NAME
MAP = Path('map_source/zm') / (NAME + '.map')


def guid(label):
    return '{' + str(uuid.uuid5(uuid.NAMESPACE_URL, NAME + '/' + label)).upper() + '}'


def vector(values):
    return ' '.join(f'{v:g}' for v in values)


def box(lo, hi, mat):
    x, y, z = lo
    X, Y, Z = hi
    assert x < X and y < Y and z < Z
    corners = [(x, y, z), (X, y, z), (X, Y, z), (x, Y, z), (x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)]
    planes = [(0, 1, 2), (7, 6, 5), (0, 4, 5), (2, 1, 5), (2, 6, 7), (7, 4, 0)]
    lines = ['{', ' guid "' + guid(str((lo, hi, mat))) + '"']
    for plane in planes:
        coords = ' '.join('( ' + vector(corners[i]) + ' )' for i in plane)
        lines.append(f' {coords} {mat} 160 160 0 0 0 0 lightmap_gray 16384 16384 0 0 0 0')
    return '\n'.join(lines + ['}'])


def geometry():
    yield box((-320, -1024, -128), (6720, 1024, -64), 'sky')
    yield box((-256, -960, -64), (6656, 960, 0), 'cut_dust')
    yield box((-256, -960, SKY_HEIGHT), (6656, 960, SKY_HEIGHT + 64), 'sky')
    for a, b in [(-320, -256), (6656, 6720)]:
        yield box((a, -960, -64), (b, 960, SKY_HEIGHT + 64), 'sky')
    for a, b in [(-1024, -960), (960, 1024)]:
        yield box((-320, a, -64), (6720, b, SKY_HEIGHT + 64), 'sky')
    for a, b in [(-256, 128), (6272, 6656)]:
        yield box((a, -920, 0), (b, 920, 512), 'clip')
    for s in (1, -1):
        lips = [m for m, side in DROPS if s == side]
        cuts = sorted(set(range(0, 161, 2)) | {m + d for m in lips for d in (-2, 2)})
        for x, end in zip(cuts, cuts[1:]):
            edge = round((min(bank(x, s), bank(end, s)) - 0.5) * UNITS)
            if any(m - 2 <= x < m + 2 for m in lips):
                continue
            y, Y = sorted((s * edge, s * 880))
            yield box((x * UNITS, y, 0), (end * UNITS, Y, 480), 'clip')
    for m, s in DROPS:
        x, y = m * UNITS, round(bank(m, s) * UNITS)
        a, b = sorted((s * y, s * (y + 144)))
        yield box((x - 80, a, 0), (x + 80, b, 160), 'caulk')
        a, b = sorted((s * (y + 144), s * 880))
        yield box((x - 80, a, 0), (x + 80, b, 480), 'clip')


def make_map(template):
    header, *blocks = re.split(r'// entity \d+\s*\n', template)
    defaults = [dict(re.findall(r'^"([^"]+)" "([^"]*)"', b, re.M)) for b in blocks]
    result = [header.rstrip()]

    def add(kind, origin=None, brushes=(), base=None, **fields):
        n = len(result) - 1
        attrs = {'classname': kind} if base is None else base.copy()
        if origin is not None:
            attrs['origin'] = vector(origin)
        attrs.update(fields)
        lines = [f'// entity {n}', '{', 'guid "' + guid(f'entity {n}') + '"']
        lines += [f'"{k}" "{v}"' for k, v in attrs.items()]
        lines.extend(f'// brush {i}\n{brush}' for i, brush in enumerate(brushes))
        result.append('\n'.join(lines + ['}']))

    def stock(kind, **props):
        return next(d for d in defaults if d.get('classname') == kind and d.items() >= props.items())

    add(
        'worldspawn', base=stock('worldspawn'), brushes=geometry(),
        skyboxmodel=SKYBOX, ssi='cut_moon', wsi='default_night', fsi='cut_haze',
        sky_intensity_factor0=1, sky_intensity_factor1=1,
    )
    for kind, mat, lo, hi in [
        ('volume_sun', 'sun_volume', (-192, -896, -32), (6592, 896, SKY_HEIGHT - 64)),
        ('umbra_volume', 'umbra_volume', (76, -400, -8), (6300, 400, 320)),
        ('volume_fpstool', 'volume_fpstool', (76, -400, -8), (6300, 400, 320)),
        ('info_volume', 'volume', (64, -544, -16), (6336, 544, 400)),
    ]:
        fields = dict(ssi='cut_moon', ssi1='cut_moon') if kind == 'volume_sun' else {}
        add(kind, base=stock(kind), brushes=[box(lo, hi, mat)], **fields)

    add(
        'volume_worldfog',
        brushes=[box((-192, -896, -32), (6592, 896, SKY_HEIGHT - 64), 'fog')],
        fsi='cut_haze',
        fsi_1='cut_haze',
        fsi_2='cut_haze',
        fsi_3='cut_haze',
        fsi_4='cut_haze',
        fogtime=0.25,
        AUTO_PRIORITY=1,
        DISABLE_FOG=0,
        ENABLE_SUN_FOG=0,
        LIGHTSTATE_1=1,
        LIGHTSTATE_2=1,
        BANK_1=1,
        BANK_2=1,
        spawnflags=14851,
    )
    add('info_player_start', (320, 0, 40), angles='0 0 0')
    add(
        'script_struct',
        (320, 0, 28),
        base=stock('script_struct', script_noteworthy='start_room'),
        angles='0 0 0',
    )
    points = [d for d in defaults if d.get('script_noteworthy') == 'initial_spawn']
    if len(points) != 8:
        raise ValueError('Unexpected Zombies spawn template')
    for i, point in enumerate(points):
        add('script_struct', (320 + 64 * (i % 2), -96 + 64 * (i // 2), 28), base=point, angles='0 0 0')
    actor = 'actor_spawner_zm_factory_zombie'
    add(actor, (640, 64, 40), base=stock(actor))
    add('script_struct', (1200, 0, 0), base=stock('script_struct', script_noteworthy='dog_location'))
    add('script_struct', (1430, 0, 65), base=stock('script_struct', targetname='intermission'), angles='0 0 0')
    add(
        'script_struct', (1600, 0, 75), base=stock('script_struct', targetname='intermission_b'), angles='0 0 0'
    )
    riser = stock('script_struct', script_noteworthy='riser_location', script_string='find_flesh')
    for m, s in ENTRIES:
        add(
            'script_struct',
            (m * UNITS, s * round((bank(m, s) - 1.8) * UNITS), 0),
            base=riser,
            angles=f'0 {-s*90} 0',
        )
    for m, s in DROPS:
        x, y = m * UNITS, s * round(bank(m, s) * UNITS)
        add(
            'misc_prefab',
            (x, y, 0),
            angles='0 180 0' if s == 1 else '0 0 0',
            model='_prefabs/library/traverse/t7_zm_jump_down_160_one_way.map',
        )
        add('script_struct', (x, y + s * 88, 160), base=riser, angles=f'0 {-s*90} 0')

    for m in (12, 29, 46, 63, 84, 110, 135, 154):
        add('reflection_probe', (m * UNITS, 0, 96), base=stock('reflection_probe'), radius=760)
        add(
            'light',
            (m * UNITS, -32, 480),
            PRIMARY_TYPE='PRIMARY_SPOT',
            angles='90 0 0',
            _color='0.76 0.81 0.64',
            radius=880,
            stops=5 if m in (46, 84) else 1.5,
            fov_outer=72,
            bulbRadius=5,
            lightingstate1=1,
            ENABLE_FALLOFF=1,
            falloffdistance=12,
            client_server='ClientSide',
            spawnflags=68,
            **{'def': 'white_light'},
        )
    scene = json.loads((WORK / 'scene.json').read_text())
    offsets = json.loads((WORK / 'origins.json').read_text())
    for name, p, yaw, scale in scene['instances']:
        origin = [round(v * UNITS) + offset for v, offset in zip(p, offsets[name])]
        add('misc_model', origin, angles=f'0 {yaw} 0', model='cut_' + name, modelscale=scale, lightingstate1=1)
    return '\n'.join(result) + '\n'


def assemble(tools, review=None):
    template = tools / 'rex/templates/ZM Mod Level'
    dest = STAGE / MAP
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_text(make_map((template / 'map_source/zm/template.map').read_text()))
    for rel in (
        'zone_source/template.zone',
        'scripts/zm/template.gsc',
        'scripts/zm/template.csc',
        'sound/zoneconfig/template.szc',
    ):
        text = (template / 'usermaps/template' / rel).read_text().replace('template', NAME)
        if rel.endswith('.zone'):
            text = text.replace('xmodel,skybox_default_day', f'xmodel,{SKYBOX}')
        if review and rel.endswith('.gsc'):
            anchor = 'zm_usermap::main();'
            if text.count(anchor) != 1:
                raise ValueError('Unknown Zombies main function')
            text = text.replace(anchor, 'level.zombie_ai_limit = 0;\n\t' + anchor)
            if review == 'tour':
                text = text.replace(anchor, anchor + '\n\tlevel thread cut_review_spawn();')
                text += '\n' + Path(__file__).with_name('review.gsc').read_text()
        out = STAGE / USERMAP / rel.replace('template', NAME)
        out.parent.mkdir(exist_ok=True, parents=True)
        out.write_text(text)
