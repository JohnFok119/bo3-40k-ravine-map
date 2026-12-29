"""Offline lighting study of the mesh data passed to the XMODEL exporter."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

HERE = Path(__file__).resolve().parent
WORK = HERE.parents[1] / '.build/cut'
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.render.threads_mode = 'FIXED'
scene.render.threads = 8
scene.render.resolution_x = 1440
scene.render.resolution_y = 810
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - High Contrast'
scene.view_settings.exposure = -1.05
world = bpy.data.worlds.new('Moonlight')
scene.world = world
world.use_nodes = True
nodes = world.node_tree.nodes
nodes['Background'].inputs[0].default_value = (0.19, 0.34, 0.65, 1)
nodes['Background'].inputs[1].default_value = 0.12


def material(key):
    mat = bpy.data.materials.new(key)
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = tree.nodes['Principled BSDF']
    for suffix, slot in [('c', 'Base Color'), ('n', 'Normal'), ('g', 'Roughness')]:
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = bpy.data.images.load(str(WORK / f'stage/texture_assets/cut/cut_{key}_{suffix}.tif'))
        if suffix != 'c':
            tex.image.colorspace_settings.name = 'Non-Color'
        src = tex.outputs[0]
        if suffix == 'n':
            flip = tree.nodes.new('ShaderNodeVectorMath')
            flip.operation = 'MULTIPLY_ADD'
            flip.inputs[1].default_value = (1, -1, 1)
            flip.inputs[2].default_value = (0, 1, 0)
            tree.links.new(src, flip.inputs[0])
            normal = tree.nodes.new('ShaderNodeNormalMap')
            tree.links.new(flip.outputs[0], normal.inputs['Color'])
            src = normal.outputs[0]
        if suffix == 'g':
            inv = tree.nodes.new('ShaderNodeInvert')
            tree.links.new(src, inv.inputs[1])
            src = inv.outputs[0]
        tree.links.new(src, bsdf.inputs[slot])
    return mat


data = json.loads((WORK / 'scene.json').read_text())
materials = {key: material(key) for key in set(data['models'].values())}
meshes = {}
for name, key in data['models'].items():
    with np.load(WORK / (name + '.npz')) as src:
        p, f, uv = (src[k] for k in ('pos', 'faces', 'uv'))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(p.tolist(), [], f.tolist())
    mesh.materials.append(materials[key])
    mesh.polygons.foreach_set('use_smooth', np.ones(len(f), dtype=bool))
    uv[:, 1] = 1 - uv[:, 1]
    mesh.uv_layers.new().data.foreach_set('uv', uv[f].astype('f').ravel())
    mesh.update()
    meshes[name] = mesh
for name, origin, yaw, scale in data['instances']:
    obj = bpy.data.objects.new(name, meshes[name])
    scene.collection.objects.link(obj)
    obj.location = origin
    obj.rotation_euler.z = math.radians(yaw)
    obj.scale = (scale,) * 3

bpy.ops.mesh.primitive_cube_add(location=(80, 0, 12), scale=(95, 22, 16))
volume = bpy.context.object
volume.name = 'Suspended dust'
mist = bpy.data.materials.new('Olive haze')
mist.use_nodes = True
tree = mist.node_tree
tree.nodes.remove(tree.nodes['Principled BSDF'])
scatter = tree.nodes.new('ShaderNodeVolumeScatter')
scatter.inputs['Color'].default_value = (0.91, 0.98, 0.43, 1)
scatter.inputs['Density'].default_value = 0.125
scatter.inputs['Anisotropy'].default_value = 0.28
tree.links.new(scatter.outputs[0], tree.nodes['Material Output'].inputs['Volume'])
volume.data.materials.append(mist)
volume.display_type = 'WIRE'
for x in [12, 29, 46, 63, 84, 110, 135, 154]:
    bpy.ops.object.light_add(type='AREA', location=(x, -0.8, 12))
    lamp = bpy.context.object.data
    lamp.shape = 'DISK'
    lamp.size = 3
    lamp.color = (0.76, 0.81, 0.64)
    lamp.energy = 420 if x in (46, 84) else 105

bpy.ops.object.camera_add()
cam = scene.camera = bpy.context.object
cam.data.lens = 21
cam.data.clip_end = 400
for name, x, y, pitch in [('shelf', 34, 0.15, 0.14), ('pinch', 68, 0.6, 0.09), ('approach', 21, -0.5, 0.03)]:
    cam.location = (x, y, 1.62)
    cam.rotation_euler = Vector((1, 0, pitch)).to_track_quat('-Z', 'Y').to_euler()
    if name == 'shelf':
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(WORK / 'ravine.blend'))
    if len(sys.argv) > 1 and name not in sys.argv:
        continue
    scene.render.filepath = str(WORK / (name + '.png'))
    bpy.ops.render.render(write_still=True)
