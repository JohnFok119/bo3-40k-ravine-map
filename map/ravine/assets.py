import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from dust import dust_mask
from terrain import HERE, MATERIALS, SCANS, UNITS, WORK

sys.path.insert(0, str(HERE.parents[1] / '.build'))
from PyCoD import xmodel as xm

STAGE = WORK / 'stage'
MODELS = STAGE / 'model_export/cut'
IMAGES = STAGE / 'texture_assets/cut'
SKYBOX = 'skybox_default_night'


def export(name, material, origin=None):
    with np.load(WORK / (name + '.npz')) as data:
        pos, faces, uv = (data[k] for k in ('pos', 'faces', 'uv'))
    if origin is None:
        origin = (
            np.zeros(3) if name == 'outcrop' else np.round((pos.max(0) + pos.min(0)) * UNITS / 2)
        )
    pos = pos * UNITS - origin
    a, b, c = pos[faces].transpose(1, 0, 2)
    cross = np.cross(b - a, c - a)
    normals = np.zeros_like(pos)
    for i in range(3):
        np.add.at(normals, faces[:, i], cross)
    normals /= np.linalg.norm(normals, axis=1, keepdims=True)
    if not np.isfinite(normals).all() or not np.isfinite(uv).all():
        raise ValueError(name)

    model = xm.Model()
    bone = xm.Bone('tag_origin')
    bone.offset = (0, 0, 0)
    bone.matrix = np.eye(3).tolist()
    model.bones = [bone]
    model.materials = [xm.Material('cut_' + material, 'Phong', {'color': f'cut_{material}_c.tif'})]
    mesh = xm.Mesh('cut_' + name)
    model.meshes = [mesh]
    mesh.verts = [xm.Vertex(p, [(0, 1.0)]) for p in pos.tolist()]
    verts = [xm.FaceVertex(i, n, (1.0,) * 4, t) for i, (n, t) in enumerate(zip(normals.tolist(), uv.tolist()))]
    for indices in faces.tolist():
        face = xm.Face(0, 0)
        face.indices = [verts[i] for i in reversed(indices)]
        mesh.faces.append(face)
    model.WriteFile_Bin(str(MODELS / f'cut_{name}.xmodel_bin'), version=6)
    return origin.tolist()


def asset(name, kind, **fields):
    lines = ''.join(f'\t\t"{k}" "{v}"\n' for k, v in fields.items())
    return f'\t"cut_{name}" ( "{kind}.gdf" )\n\t{{\n{lines}\t}}\n'


def surfaces():
    for key, scan in MATERIALS.items():
        for suffix, channel, semantic, core in [
            ('c', 'diff', 'diffuseMap', 'sRGB3chAlpha'),
            ('n', 'nor_gl', 'normalMap', 'Normal'),
            ('g', 'rough', 'glossMap', 'Linear1ch'),
        ]:
            im = Image.open(SCANS / f'{scan}_{channel}_2k.jpg').convert('RGB')
            if suffix == 'n':
                r, g, b = im.split()
                im = Image.merge('RGB', (r, ImageOps.invert(g), b))
            elif suffix == 'g':
                im = ImageOps.invert(im.convert('L')).convert('RGB')
            else:
                scale = 0.45 if key == 'dust' else 0.58
                im = im.point(lambda value: scale * value)
            name = key + '_' + suffix
            im.save(IMAGES / f'cut_{name}.tif')
            yield asset(
                name,
                'image',
                baseImage=f'texture_assets\\\\cut\\\\cut_{name}.tif',
                semantic=semantic,
                imageType='Texture',
                type='image',
                coreSemantic=core,
                compressionMethod='compressed high color' if suffix == 'c' else 'compressed',
                colorSRGB=0,
                streamable=0,
                clampU=0,
                clampV=0,
            )
        yield asset(
            key,
            'material',
            template='material.template',
            materialCategory='Geometry Plus',
            materialType='lit_plus',
            surfaceType='sand' if key == 'dust' else 'rock',
            colorMap=f'cut_{key}_c',
            normalMap=f'cut_{key}_n',
            cosinePowerMap=f'cut_{key}_g',
            fixedGloss=0,
            glossSurfaceType='<custom>',
            glossRangeMin=0,
            glossRangeMax=13,
            colorTint='1 1 1 1',
        )


def airborne_texture():
    alpha = dust_mask()
    emission = alpha.point(lambda value: 255 * (value / 255) ** (1 / 2.2))
    Image.merge('RGBA', (emission, emission, emission, alpha)).save(IMAGES / 'cut_airborne_c.tif')


def convert():
    for folder in (MODELS, IMAGES, STAGE / 'source_data'):
        folder.mkdir(parents=True, exist_ok=True)
    scene = json.loads((WORK / 'scene.json').read_text())
    gdt = list(surfaces())
    airborne_texture()
    gdt.append(asset(
        'airborne_c', 'image', baseImage=r'texture_assets\cut\cut_airborne_c.tif',
        semantic='effectMap', imageType='Texture', type='image', coreSemantic='sRGB3chAlpha',
        compressionMethod='compressed high color', colorSRGB=0, streamable=0, clampU=1, clampV=1,
    ))
    gdt.append(asset(
        'airborne', 'material', template='material.template', materialCategory='Effect',
        materialType='effect_lit_emissive_blend', surfaceType='<none>', scaleRGB=0.5,
        colorMap='cut_airborne_c', alphaRevealMap='$white_reveal',
    ))
    gdt.append(asset(
        'haze', 'fog', type='fog', worldfog=1, basedist=0, halfdist=680,
        baseheight=64, halfheight=185, skyhalfheightoffset=145, worldfogskysize=65000,
        fogcolor='0.81 0.73 0.32 1', fogintensity=0.052, fogopacity=0.995,
        sunfog=0, litfog=0, atmospherefog=0, probebakeworldfogdensityscaler=0.1,
    ))
    gdt.append(asset(
        'moon', 'ssi', type='ssi', skyboxmodel=SKYBOX, bounceCount=4,
        colorSRGB='0.87 0.84 0.73 1', dynamicShadow=1, enablesun=1, ev=6, evcmp=-0.35,
        evmax=6.5, evmin=5.5, penumbra_inches=12, pitch=164, yaw=0, stops=-4.2,
    ))
    origins = {}
    for name, material in scene['models'].items():
        origins[name] = export(name, material)
        fields = dict(BulletCollisionLOD='High' if material != 'dust' else 'None')
        if name in scene['collision']:
            export(name + '_hit', material, np.array(origins[name]))
            fields = dict(
                BulletCollisionLOD='Custom',
                BulletCollisionFile=f'cut\\\\cut_{name}_hit.xmodel_bin',
                BulletCollisionRigid=1,
            )
        gdt.append(
            asset(
                name,
                'xmodel',
                type='rigid',
                filename=f'cut\\\\cut_{name}.xmodel_bin',
                highLodDist=16000,
                **fields,
            )
        )
    (STAGE / 'source_data/zm_cut.gdt').write_text('{\n' + ''.join(gdt) + '}\n')
    (WORK / 'origins.json').write_text(json.dumps(origins))


if __name__ == '__main__':
    convert()
