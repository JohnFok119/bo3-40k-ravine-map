"""World-space dust banks and falling wisps for the cut."""

from dataclasses import dataclass
from random import Random

import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates

from terrain import UNITS, bank


@dataclass(frozen=True)
class Layer:
    name: str
    width: float
    height: float
    fall_speed: float
    lifetime: int
    interval: int
    opacity: float


CANOPY = Layer('canopy', 21, 18, 0.32, 11500, 3400, 0.36)
WISP = Layer('wisp', 5.5, 8, 0.72, 8500, 3150, 0.16)
LAYERS = (CANOPY, WISP)


def dust_mask():
    rng = np.random.default_rng(712)
    y, x = np.mgrid[-1:1:512j, -1:1:512j]

    def noise(u, v, freq):
        field = rng.standard_normal((32, 32))
        return map_coordinates(field, [v * freq, u * freq], order=3, mode='grid-wrap')

    u = x + 0.17 * noise(x, y, 2)
    v = y + 0.12 * noise(x, y, 2.8)
    density = sum(0.56**i * noise(u, v, 3 * 2**i) for i in range(6))
    edge = np.clip((1 - x*x) * (1 - y*y), 0, 1) ** 2
    alpha = edge * np.clip(0.66 + 0.23 * density, 0, 1)
    return Image.fromarray(np.uint8(255 * alpha))


def emitters():
    rng = Random(321)
    for x in range(4, 160, 8):
        yield CANOPY, x + rng.uniform(-1.5, 1.5), rng.uniform(-1, 1), rng.uniform(13.5, 17)
    for i, x in enumerate(range(3, 160, 6)):
        side = 1 if i % 2 else -1
        x += rng.uniform(-2, 2)
        y = side * min(3.4, bank(x, side) - 1.2)
        yield WISP, x, y, rng.uniform(10.5, 13)
    for x in range(7, 160, 11):
        yield CANOPY, x + rng.uniform(-1, 1), rng.uniform(-1.5, 1.5), rng.uniform(26, 33)


def client_script():
    lines = [f'#precache( "client_fx", "cut/{layer.name}" );' for layer in LAYERS]
    lines.extend(['', 'function cut_dust( client )', '{', '\tutil::waitforclient( client );'])
    for layer, x, y, z in emitters():
        origin = ', '.join(str(round(n * UNITS)) for n in (x, y, z))
        lines.append(f'\tPlayFX( client, "cut/{layer.name}", ( {origin} ) );')
    return '\n'.join(lines + ['}', ''])


def graph(name, scale, curve='0 1;1 1', alternate=None):
    def keys(points):
        return '\t\t{\n' + ''.join(f'\t\t\t{p}\n' for p in points.split(';')) + '\t\t}\n'

    return f'\t{name} {scale:g}\n\t{{\n' + keys(curve) + keys(alternate or curve) + '\t};\n'


def effect(layer):
    upper = layer == CANOPY
    flags = '' if upper else ' useWorldUp'
    spin = '0 360' if upper else '-12 24'
    radius = round(UNITS * layer.width / 2)
    header = f"""iwfx 3
	editorFlags;
	efFlags;
	efPriority 40;
	efBoundingBoxMin -{radius} -{radius} -{radius + 320};
	efBoundingBoxMax {radius} {radius} {radius};
	occlusionQueryDepthBias 0;
	occlusionQueryFadeIn 0;
	occlusionQueryFadeOut 0;
	occlusionQueryScaleRange 1 0;
	normalsShape 0;
	normalsShapeOffset 0 0 0;
	normalsShapeRadius 0;
	normalsShapeLength 0;
	normalsShapeAngles 0 0 0;
	normalsShapeVisualizationColor 0 0 0 0;
	efCompletion 0;
	lodDefault0 0 0;
	lodDefault1 0 0;
	lodDefault2 0 0;
	lodDefault3 0 0;
{{
	name "{layer.name}";
	editorFlags looping useRandVel0 useRandSize0 useRandSize1 useRandRotDelta absVel0;
	flags spawnOffsetNone runRelToWorld nonUniformScale drawPastFog{flags};
	extraFlags;
	spawnRange 0 0;
	fadeInRange 0 0;
	fadeOutRange 0 0;
	spawnFrustumCullRadius 0;
	spawnLooping {layer.interval} 0;
	spawnLoopingSpawnCount 1 0;
	spawnOneShot 1 0;
	spawnDelayMsec 0 {layer.interval};
	lifeSpanMsec {layer.lifetime} 900;
	spawnOrgX -56 112;
	spawnOrgY -18 36;
	spawnOrgZ -20 40;
	spawnOffsetRadius 0 0;
	spawnOffsetHeight 0 0;
	spawnOffsetCylindricalAxis 0;
	spawnAnglePitch 0 0;
	spawnAngleYaw 0 0;
	spawnAngleRoll 0 0;
	angleVelPitch 0 0;
	angleVelYaw 0 0;
	angleVelRoll 0 0;
	initialRot {spin};
	rotationAxis 0 0 0 1;
	gravity 0 0;
	elasticity 0 0;
	windinfluence 0;
	atlasBehavior startFixed;
	atlasIndex 0;
	atlasFps 0;
	atlasLoopCount 0;
	atlasColIndexBits 0;
	atlasRowIndexBits 0;
	atlasEntryCount 0;
	atlasIndexRange 0;
"""
    curves = [
        graph('velGraph0X', 14, '0 0.45;1 0.9', '0 -0.7;1 0.3'),
        graph('velGraph0Y', 5, '0 0.7;1 -0.5', '0 -0.6;1 0.65'),
        graph('velGraph0Z', UNITS * layer.fall_speed, '0 -0.85;0.45 -1;1 -0.52', '0 -0.55;1 -0.91'),
        *(graph('velGraph1' + axis, 0, '0 0;1 0') for axis in 'XYZ'),
        graph('rotGraph', 4, '0 0.85;1 0.3', '0 -0.7;1 -0.2'),
        graph('sizeGraph0', UNITS * layer.width, '0 0.77;1 1', '0 0.56;1 0.89'),
        graph('sizeGraph1', UNITS * layer.height, '0 0.74;1 1', '0 0.86;1 0.91'),
        graph('scaleGraph', 1),
        graph('childSizeScaleGraph', 1),
        graph('colorGraph', 1, '0 1 0.8 0.18;1 0.64 0.5 0.09'),
        graph('alphaGraph', 1, f'0 0;0.22 {layer.opacity};0.52 {layer.opacity * 0.8:g};1 0'),
        graph('lightIntensityGraph', 0),
        graph('lightRadiusGraph', 100),
        graph('lightFovGraph', 90),
        graph('inheritParentMovementGraph', 1),
        graph('attractorGraph', 1),
    ]
    return header + ''.join(curves) + """	attractorLocalPosition 0 0 0;
	lightingFrac 0;
	collOffset 0 0 0;
	collRadius 0;
	fxOnImpact "";
	fxOnDeath "";
	displacement 0;
	emission "";
	emitDist 1 0;
	emitDistVariance 0 0;
	emitDensity 1 0;
	emitSizeForDensity 1;
	attachment "";
	attachmentDensity 1 0;
	attachmentSizeForDensity 1;
	trailSplitDist 0;
	trailScrollTime 0;
	trailRepeatDist 0;
	trailFadeInDist 0;
	trailFadeOutDist 0;
	alphafadetimemsec 0;
	maxwind_mag 0;
	maxwind_life 0;
	maxwind_interval 1;
	elemSpawnSound
	{
	};
	elemFollowSound
	{
	};
	cloudDensity 1024 0;
	spotLightFovInnerFraction 0.5;
	spotLightStartRadius 36;
	spotLightEndRadius 196;
	alphaDissolve 1;
	zFeather 60;
	falloffBeginAngle 65;
	falloffEndAngle 85;
	lfSourceDir 1 0 0;
	lfSourceSize 15;
	billboardPivot 0 0;
	levelOfDetail 0;
	billboardSprite
	{
		"cut_airborne"
	};
}
"""
