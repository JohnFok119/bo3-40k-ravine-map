import json
import re
import unittest
import zipfile

import numpy as np

from assets import MODELS, STAGE, xm
from level import MAP, SKY_HEIGHT, USERMAP, geometry
from terrain import DROPS, ENTRIES, UNITS, WORK


class RavineTests(unittest.TestCase):
    def test_exported_meshes(self):
        scene = json.loads((WORK / 'scene.json').read_text())
        origins = json.loads((WORK / 'origins.json').read_text())
        for name, material in scene['models'].items():
            for suffix in ['', '_hit'] if name in scene['collision'] else ['']:
                stem = name + suffix
                with self.subTest(model=stem), np.load(WORK / (stem + '.npz')) as src:
                    model = xm.Model.FromFile_Bin(str(MODELS / f'cut_{stem}.xmodel_bin'), split_meshes=False)
                    self.assertEqual(model.materials[0].name, 'cut_' + material)
                    (mesh,) = model.meshes
                    points = np.array([v.offset for v in mesh.verts]) + origins[name]
                    np.testing.assert_allclose(points, src['pos'] * UNITS, atol=0.0002)
                    indices = [[v.vertex for v in f.indices] for f in mesh.faces]
                    np.testing.assert_array_equal(indices, src['faces'][:, ::-1])
                    a, b, c = points[np.array(indices)].transpose(1, 0, 2)
                    self.assertTrue((np.linalg.norm(np.cross(b - a, c - a), axis=1) > 0).all())

    def test_shared_edges(self):
        for name, cols in [('wall_left', 65), ('wall_right', 65), ('floor', 81)]:
            for m in range(16, 160, 16):
                with np.load(WORK / f'{name}_{m-16}.npz') as left, np.load(WORK / f'{name}_{m}.npz') as right:
                    for attr in ('pos', 'uv'):
                        np.testing.assert_allclose(left[attr][cols - 1 :: cols], right[attr][::cols])

    def test_collision_envelope(self):
        spans = {1: [], -1: []}
        for brush in geometry():
            if ') clip ' not in brush:
                continue
            pts = np.array([p.split() for p in re.findall(r'\( (.*?) \)', brush)], dtype=float)
            x, y, z = pts.min(0)
            X, Y, Z = pts.max(0)
            if y * Y > 0:
                spans[np.sign(y)].append((x, X))
        for intervals in spans.values():
            intervals.sort()
            self.assertEqual(intervals[0][0], 0)
            self.assertEqual(intervals[-1][1], 160 * UNITS)
            for a, b in zip(intervals, intervals[1:]):
                self.assertEqual(a[1], b[0])
        for m in range(0, 160, 16):
            with np.load(WORK / f'floor_{m}.npz') as floor:
                self.assertGreaterEqual(floor['pos'][:, 2].min() * UNITS, 0.5)

    def test_radiant(self):
        source = (STAGE / MAP).read_text()
        self.assertNotIn('cut_hoist', source)
        self.assertIn('"fsi" "cut_haze"', source)
        self.assertIn('"classname" "volume_worldfog"', source)
        self.assertIn('"fsi_1" "cut_haze"', source)
        self.assertIn('"ssi" "cut_moon"', source)
        self.assertIn('"ssi1" "cut_moon"', source)
        self.assertIn('"skyboxmodel" "skybox_default_night"', source)
        zone = (STAGE / USERMAP / 'zone_source/zm_cut.zone').read_text()
        self.assertIn('xmodel,skybox_default_night', zone)
        self.assertNotIn('default_day', source + zone)
        ids = re.findall(r'guid "([^"]+)"', source)
        self.assertEqual(len(set(ids)), len(ids))
        self.assertEqual(source.count('"script_noteworthy" "initial_spawn"'), 8)
        self.assertEqual(source.count('"script_noteworthy" "riser_location"'), len(DROPS) + len(ENTRIES))
        self.assertEqual(source.count('t7_zm_jump_down_160_one_way.map'), len(DROPS))
        for m, s in DROPS:
            with np.load(WORK / f'ledge_{m}.npz') as ledge:
                self.assertAlmostEqual(ledge['pos'][:, 2].max(), 4.01)
                self.assertTrue((s * ledge['pos'][:, 1] > 2).all())
        for m in range(0, 160, 16):
            for s, label in [(1, 'left'), (-1, 'right')]:
                with np.load(WORK / f'wall_{label}_{m}.npz') as wall:
                    p = wall['pos']
                    self.assertTrue((p[p[:, 2] < 2.5, 1] * s > 3).all())
                    rim = p[-65:, 2]
                    self.assertGreaterEqual(rim.min(), 216)
                    self.assertLess(rim.max() * UNITS, SKY_HEIGHT - 64)
                    crown = p[p[:, 2] > 20, 1] * s
                    self.assertGreaterEqual(crown.min(), 1.35 - 1e-6)
                    self.assertGreater((p[-65:, 1] * s).min(), 8)
                    self.assertLess(np.abs(p[:, 1]).max() * UNITS, 960)

    def test_open_sky_backlight(self):
        source = (STAGE / MAP).read_text()
        self.assertNotIn('"classname" "light"', source)
        self.assertIn('"ENABLE_SUN_FOG" "0"', source)
        self.assertNotIn('"ENABLE_SUN_FOG" "1"', source)
        gdt = (STAGE / 'source_data/zm_cut.gdt').read_text()
        self.assertIn('"skyboxmodel" "skybox_default_night"', gdt)
        self.assertIn('"enablesun" "1"', gdt)

    def test_native_scattering(self):
        source = (STAGE / MAP).read_text()
        entities = re.split(r'// entity \d+', source)
        for kind, preset, material in [('worldfog', 'cut_haze', 'fog'), ('litfog', 'cut_scatter', 'litfog_volume')]:
            (volume,) = [entity for entity in entities if f'"classname" "volume_{kind}"' in entity]
            fields = dict(re.findall(r'"(\w+)" "([^"]+)"', volume))
            for suffix in ('', '_1', '_2', '_3', '_4'):
                self.assertEqual(fields['fsi' + suffix], preset)
            self.assertEqual(volume.count(f') {material} '), 6)
            flags = int(fields['spawnflags'])
            self.assertEqual(flags & (256 | 512), 0)
            if kind == 'litfog':
                self.assertEqual(flags & (32 | 64 | 128), 32 | 128)
                self.assertEqual(fields['ENABLE_PROBE_LOOKUP'], '1')
                self.assertEqual(fields['ENABLE_SUN'], '1')
                self.assertEqual(fields['ENABLE_LIGHTS'], '0')
        gdt = (STAGE / 'source_data/zm_cut.gdt').read_text()
        scatter = gdt.split('"cut_scatter" ( "fog.gdf" )', 1)[1].split('}', 1)[0]
        self.assertIn('"litfog" "1"', scatter)
        self.assertIn('"sunfog" "0"', scatter)
        self.assertIn('"basedist" "0"', scatter)
        params = dict(re.findall(r'"(\w+)" "([^"]+)"', scatter))
        self.assertGreater(float(params['probecontributionscaler']), 0)
        self.assertLess(float(params['sunintensityscale']), 5.45)
        coverage = 0
        for entity in entities:
            if '"classname" "reflection_probe"' not in entity:
                continue
            probe = dict(re.findall(r'"(\w+)" "([^"]+)"', entity))
            self.assertEqual(probe['volumetric'], '1')
            x = float(probe['origin'].split()[0])
            self.assertLess(x - float(probe['size_min'].split()[0]), coverage)
            coverage = x + float(probe['size_max'].split()[0])
        self.assertGreater(coverage, 160 * UNITS)
        base = STAGE / USERMAP
        client = (base / 'scripts/zm/zm_cut.csc').read_text()
        zone = (base / 'zone_source/zm_cut.zone').read_text()
        for item in ('cut/canopy', 'cut/wisp', 'cut_airborne'):
            self.assertNotIn(item, zone + client + gdt)

    def test_surrounding_haze(self):
        gdt = (STAGE / 'source_data/zm_cut.gdt').read_text()
        haze = gdt.split('"cut_haze" ( "fog.gdf" )', 1)[1].split('}', 1)[0]
        fog = dict(re.findall(r'"(\w+)"\s+"([^"]+)"', haze))
        self.assertEqual(fog['worldfog'], '1')
        self.assertEqual(float(fog['basedist']), 0)
        half_distance = float(fog['halfdist']) / UNITS
        intensity = float(fog['fogintensity'])
        self.assertGreater(half_distance, 26)
        self.assertGreater(float(fog['halfheight']) / UNITS, 20)
        self.assertGreater(intensity, 0)
        # Estimate eye-level haze at the nearest figure using exponential attenuation.
        self.assertLess(intensity * (1 - 2 ** (-6 / half_distance)), 0.035)
        self.assertEqual(fog['sunfog'], '0')

    def test_tour_figures(self):
        base = STAGE / USERMAP
        script = (base / 'scripts/zm/zm_cut.gsc').read_text()
        zone = (base / 'zone_source/zm_cut.zone').read_text().splitlines()
        models = json.loads((WORK / 'scene.json').read_text())['models']
        tour = 'function cut_tour()' in script
        self.assertEqual('xmodel,cut_figure' in zone, tour)
        self.assertEqual('figure' in models, tour)
        self.assertEqual('cut_figure' in script, tour)
        if tour:
            self.assertEqual(models['figure'], 'matte')
            figures = re.findall(r'(\w+) = cut_figure\( \( (\d+),', script)
            self.assertEqual([int(x) / UNITS - 32 for _, x in figures], [6, 14, 26])
            for name, _ in figures:
                self.assertLess(script.index(name + ' Delete();'), script.index('rig MoveTo( ( 2100'))
            with np.load(WORK / 'figure.npz') as obj:
                self.assertAlmostEqual(np.ptp(obj['pos'][:, 2]), 1.8)

    def test_player_flashlight(self):
        base = STAGE / USERMAP
        server = (base / 'scripts/zm/zm_cut.gsc').read_text()
        client = (base / 'scripts/zm/zm_cut.csc').read_text()
        for script in (server, client):
            self.assertEqual(script.count('clientfield::register( "toplayer", "cut_beam"'), 1)
            self.assertLess(script.index('cut_light_init();'), script.index('zm_usermap::main();'))
        self.assertIn('callback::on_spawned( &cut_light_spawn )', server)
        self.assertIn('PlayFXOnCamera( client, "cut/flashlight"', client)
        self.assertIn('DeleteFX( client, self.cut_beam_fx )', client)
        self.assertIn('fx,cut/flashlight', (base / 'zone_source/zm_cut.zone').read_text().splitlines())
        self.assertIn('PRIMARY_TYPE PRIMARY_SPOT', (base / 'fx/cut/flashlight.efx').read_text())

    def test_package(self):
        if not (WORK / 'zm_cut.zip').exists():
            self.skipTest('Requires linked usermap')
        with zipfile.ZipFile(WORK / 'zm_cut.zip') as archive:
            self.assertIsNone(archive.testzip())
            self.assertEqual(len(archive.namelist()), 11)
            for path in archive.namelist():
                self.assertTrue(path.startswith('usermaps/zm_cut/zone/'))


if __name__ == '__main__':
    unittest.main()
