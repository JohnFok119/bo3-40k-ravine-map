"""Ravine in metres. +X runs down the lane, +Y is the left bank."""

import json
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
SCANS = HERE / 'scans'
WORK = HERE.parents[1] / '.build' / 'cut'
UNITS = 40
RIM_HEIGHT = 240
RIM_VARIATION = 0.10
WIDTHS = [
    (0, 10),
    (6, 14),
    (21, 14),
    (37, 10),
    (52, 10),
    (69, 8),
    (87, 8),
    (105, 16),
    (117, 16),
    (133, 10),
    (146, 12),
    (155, 12),
    (160, 9),
]
DROPS = [(44, 1), (56, -1), (104, 1), (139, -1)]
ENTRIES = [(27, -1), (62, 1), (95, -1), (128, 1), (156, -1)]
MATERIALS = {'shale': 'rock_face_03', 'dust': 'dry_ground_rocks', 'outcrop': 'rock_face_01'}


def bank(x, side):
    return np.interp(x, *zip(*WIDTHS)) / 2 - side * 0.89 * np.sin(x / 12)


def relief(material):
    with Image.open(SCANS / (MATERIALS[material] + '_disp_1k.jpg')) as im:
        return np.array(im.convert('L')) / 255 - 0.5


def sample(img, u, v):
    return img[np.floor(v * len(img)).astype(int) % len(img), np.floor(u * len(img)).astype(int) % len(img)]


def noise(x, y, seed):
    """Continuous value noise shared by adjacent sections."""
    a, b = np.floor(x), np.floor(y)
    u, v = x - a, y - b

    def row(t):
        def value(s):
            return 2 * ((np.sin(s * 12.9898 + t * 78.233 + seed * 3.179) * 43758.5453) % 1) - 1

        return value(a) * (1 - u) + value(a + 1) * u

    return row(b) * (1 - v) + row(b + 1) * v


def grid(x, y, z, u, v, reverse=False):
    rows, cols = x.shape
    corner = np.arange(rows * cols).reshape(x.shape)[:-1, :-1].flatten()
    faces = (corner[:, None] + [0, 1, cols + 1, 0, cols + 1, cols]).reshape(-1, 3)
    return (
        np.stack([x, y, z], -1).reshape(-1, 3),
        faces[:, ::-1] if reverse else faces,
        np.stack([u, v], -1).reshape(-1, 2),
    )


def wall(start, side, image):
    heights = np.r_[np.linspace(-1, 8, 49), np.linspace(8.5, 22, 28), np.linspace(23, RIM_HEIGHT, 125)]
    x, h = np.meshgrid(np.linspace(start, start + 16, 65), heights)
    rim = np.clip((h - 60) / (RIM_HEIGHT - 60), 0, 1)
    z = h * (1 + RIM_VARIATION * noise(x / 5, 0, side) * rim)
    strike = x + side * 0.024 * z + 0.24 * noise(x / 3, z / 5, side)
    u, v = strike / 5, -z / 5 + 0.08 * noise(x / 4, z / 5, side + 8)
    blocks = noise(strike / 4.8, z / 18, side + 5)
    joints = noise(strike / 1.6, z / 11, side + 7)
    split = np.exp(-11 * abs(joints + 0.15 * blocks))
    face = 0.88 * blocks + 0.42 * joints + 0.68 * split
    face += 0.34 * sample(image, u, v) + 0.11 * noise(x / 0.56, z / 0.8, side)
    toe = np.maximum(0.08, 0.56 + face)
    # Deep vertical clefts separate the buttresses above the playable shelves.
    seam = noise(strike / 6.5, z / 68, side + 9)
    buttress = np.clip((abs(seam) - 0.06) * 5, 0, 1)
    crown = 5.1 - 2.4 * buttress + 1.45 * face + 1.1 * noise(x / 12, z / 50, side + 3)
    crown += np.maximum(z - 12, 0) * (0.053 + 0.013 * noise(x / 18, z / 95, side))
    rise = np.clip((z - 5) / 11, 0, 1)
    depth = toe * (1 - rise) + (crown - bank(x, side)) * rise
    if side == 1:
        depth -= 3.7 * np.exp(-((x - 73) / 6) ** 4 - ((z - 11) / 3.5) ** 4)
    depth = np.maximum(depth, np.where(z < 6, 0.08, -bank(x, side) + 1.35))
    for m, s in DROPS:
        if side == s:
            recess = np.clip(3.4 - abs(x - m), 0, 1) * np.clip((9 - z) / 2, 0, 1)
            depth += recess * (3.6 - depth.clip(max=3.6))
    return grid(x, side * (bank(x, side) + depth), z, u, v, side < 0)


def floor(start, image):
    x, y = np.meshgrid(np.linspace(start, start + 16, 81), np.linspace(-11, 11, 89))
    u = x / 3.8 + 0.12 * np.sin(y * 0.8) + 0.1 * np.sin(x * 0.7)
    v = -y / 3.8 + 0.13 * np.cos(x * 0.47)
    z = np.maximum(0.0125, 0.025 + 0.042 * sample(image, u, v) + 0.013 * noise(x, y, 5))
    return grid(x, y, z, u, v)


def facet(points, faces, scale=3):
    tri = points[faces]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    axes = np.array([[1, 2], [0, 2], [0, 1]])[np.argmax(abs(n), axis=1)]
    uv = np.take_along_axis(tri, axes[:, None, :], axis=2) / scale
    uv[:, :, 1] *= -1
    return tri.reshape(-1, 3), np.arange(tri.size // 3).reshape(-1, 3), uv.reshape(-1, 2)


def rock(rng, center, size):
    p = rng.uniform(-1, 1, (14, 3))
    p /= np.linalg.norm(p, axis=1, keepdims=True) ** 0.7
    p[:, 2] += 0.2 * p[:, 0]
    p = p * size + center
    hull = ConvexHull(p)
    f = hull.simplices.copy()
    a, b, c = p[f].transpose(1, 0, 2)
    flip = (np.cross(b - a, c - a) * hull.equations[:, :3]).sum(1) < 0
    f[flip] = f[flip, ::-1]
    return facet(p, f)


def join(parts):
    positions, faces, uv = zip(*parts)
    offsets = np.cumsum([0] + [len(p) for p in positions[:-1]])
    return np.vstack(positions), np.vstack([f + i for f, i in zip(faces, offsets)]), np.vstack(uv)


def debris(start, side):
    rng = np.random.default_rng(710 + start + side)
    parts, collision = [], []
    for i in range(106):
        m = rng.uniform(start, start + 16)
        if any(s == side and abs(m - x) < 2.4 for x, s in DROPS + ENTRIES):
            continue
        big = i < 11
        r = rng.uniform(0.32, 1.25) if big else rng.uniform(0.035, 0.32)
        inset = -0.4 if big else rng.exponential(0.65) + 0.2
        y = side * (bank(m, side) - min(inset, 2.6))
        parts.append(rock(rng, (m, y, 0.015), (r * 1.4, r, r * rng.uniform(0.24, 0.83))))
        if big:
            collision.append(parts[-1])
    return join(parts), join(collision)


def outcrop():
    data = json.loads((SCANS / 'rock_face_01_2k.gltf').read_text())
    raw = (SCANS / 'rock_face_01.bin').read_bytes()

    def array(i, cols, dtype='<f4'):
        view = data['bufferViews'][i]
        return np.frombuffer(
            raw, dtype, offset=view['byteOffset'], count=view['byteLength'] // np.dtype(dtype).itemsize
        ).reshape(-1, cols)

    xyz = array(0, 3).astype(float)
    x, y, z = xyz.T
    pos = np.column_stack([x, -0.7 * z - 0.46 * y, y])
    pos[:, 1] -= pos[:, 1].min()
    faces = array(3, 3, '<u2').astype(int)
    # Sink the open boundary of the scanned patch into the continuous wall.
    extent = np.maximum(abs((x - 0.34) / 2.45), abs((y - 1.75) / 1.77))
    pos[:, 1] += 2.8 * np.clip((extent - 0.69) / 0.24, 0, 1) ** 2
    return pos, faces, array(2, 2)


def outcrop_collision(geometry):
    points, faces, _ = geometry
    cells, index = np.unique(np.round(points / 0.34), axis=0, return_inverse=True)
    index = index.ravel()
    p = np.zeros_like(cells)
    np.add.at(p, index, points)
    p /= np.bincount(index)[:, None]
    triangles = index[faces]
    a, b, c = p[triangles].transpose(1, 0, 2)
    keep = np.linalg.norm(np.cross(b - a, c - a), axis=1) > 1e-5
    triangles = triangles[keep]
    _, first = np.unique(np.sort(triangles, axis=1), axis=0, return_index=True)
    return facet(p, triangles[first])


def generate():
    WORK.mkdir(parents=True, exist_ok=True)
    models, instances = {}, []
    collision = []

    def save(name, material, geometry, proxy=None):
        pos, faces, uv = geometry
        if not np.isfinite(pos).all() or len(faces) > 32000 or len(pos) > 65000:
            raise ValueError(name)
        np.savez(WORK / (name + '.npz'), pos=pos, faces=faces, uv=uv)
        models[name] = material
        if proxy is not None:
            p, f, t = proxy
            np.savez(WORK / (name + '_hit.npz'), pos=p, faces=f, uv=t)
            collision.append(name)

    def place(name, origin, yaw=0, scale=1):
        instances.append((name, origin, yaw, scale))

    stone, sand = relief('shale'), relief('dust')
    scan = outcrop()
    save('outcrop', 'outcrop', scan, outcrop_collision(scan))
    for start in range(0, 160, 16):
        for side, label in [(1, 'left'), (-1, 'right')]:
            rubble, large = debris(start, side)
            for tag, mesh, proxy in [('wall', wall(start, side, stone), None), ('scree', rubble, large)]:
                name = f'{tag}_{label}_{start}'
                save(name, 'shale', mesh, proxy)
                place(name, (0, 0, 0))
        name = f'floor_{start}'
        save(name, 'dust', floor(start, sand))
        place(name, (0, 0, 0))
    for x, s, scale in [
        (12, 1, 1.7),
        (33, -1, 1.1),
        (49, 1, 1.4),
        (72, -1, 1.65),
        (85, 1, 1.2),
        (114, -1, 2),
        (133, 1, 1.25),
        (149, -1, 1.5),
    ]:
        place('outcrop', (x, s * (bank(x, s) - 0.23), -0.28), 0 if s == 1 else 180, scale)
    rng = np.random.default_rng(17)
    for x in (0, 160):
        pile = [
            rock(
                rng,
                (x, rng.uniform(-7, 7), rng.uniform(0, 6)),
                (rng.uniform(1, 3), rng.uniform(1, 4), rng.uniform(1, 3)),
            )
            for _ in range(43)
        ]
        save(f'fall_{x}', 'shale', join(pile))
        place(f'fall_{x}', (0, 0, 0))
    for m, s in DROPS:
        lip = round(bank(m, s) * UNITS) / UNITS
        shelf = [rock(rng, (m + dx, s * (lip + 1.6), 1.45), (2.05, 1.82, 2.38)) for dx in [-1, 0, 1]]
        for z in (0.15, 1.1, 2.15, 3.08, 3.62):
            for dx in (-1.6, -0.4, 1.2):
                shelf.append(
                    rock(
                        rng,
                        (m + dx, s * (lip + 0.38), z),
                        (rng.uniform(1, 1.65), rng.uniform(0.57, 0.94), min(0.87, 4 - z)),
                    )
                )
        dx, dy = np.meshgrid(np.linspace(-2.6, 2.6, 22), np.linspace(0, 4.6, 12))
        rim = -0.18 + 0.13 * np.sin(dx * 4 + m)
        shelf.append(grid(m + dx, s * (lip + dy + rim), np.full_like(dx, 4.01), dx / 4, -dy / 4, s < 0))
        dx, dz = np.meshgrid(dx[0], np.linspace(0, 4.01, 22))
        y = rim[0] + 0.2 * np.sin(dz * 9 + dx) * np.clip(4.01 - dz, 0, 1)
        shelf.append(grid(m + dx, s * (lip + y), dz, dx / 4, -dz / 4, s < 0))
        save(f'ledge_{m}', 'shale', join(shelf))
        place(f'ledge_{m}', (0, 0, 0))
    (WORK / 'scene.json').write_text(json.dumps(dict(models=models, instances=instances, collision=collision)))


if __name__ == '__main__':
    generate()
