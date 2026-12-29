# The Cut · BO3 Zombies environment build

**zm_cut** is a local environment prototype. The 160 m route includes four elevated risers with one-way drops and five ground risers. The generated map uses the default Zombies game mode and stock orange eye effect. The Relay mod is independent. Progression, perks, warning cues and a custom eye shader are outside this pass.

[Layout](plan.html) · [Fog settings](#fog-settings) · [Clip study](#prime-video-clip-study) · [BO3 comparison](#fog-and-silhouette-study) · [Scan credits](#scan-credits)

For a solo environment review, add `--review walk` to the build command to pause zombie spawns. Use `--review tour` for one camera pass before free movement. Omit the option for normal rounds. Once installed, launch through Steam with `+set fs_game usermaps +devmap zm_cut`.

Double-tap **Use** within 400 ms to toggle the flashlight. It starts off at spawn and follows the local player's aim. A single press or hold still works for interactions. The tour stops at the 32 m mark and makes two full turns, first with the light off and then with it on. Each turn pauses facing the entrance. The camera then looks up with the light off, advances to 52.5 m and returns control at the entrance.

## Fog settings

The [march at 1:36](https://www.youtube.com/watch?v=ncauRK9f75Q&t=96s) is the main lighting reference. Keep the near overhang dark and let the air behind the figures catch the light. Enable **Volumetric Lighting** in BO3 and use `--review tour` to compare the result with the [recorded pass](../../review/The-Cut-Depth.mp4). The tour uses matte figures without glowing eyes so you can judge their outlines against the fog.

[assets.py](assets.py) defines the presets. [level.py](level.py) places the volumes and probes. Distances use 40 editor units per metre.

| Layer | Settings in the recorded build | Purpose |
| --- | --- | --- |
| World fog · `cut_haze` | `basedist=0`, `halfdist=2400` (60 m), `baseheight=64`, `halfheight=2200`, `fogintensity=0.46`, RGB `0.83 0.74 0.37` | Dim olive haze in every direction, starting at the camera. |
| Lit fog · `cut_scatter` | `halfdist=1400` (35 m), `halfheight=900`, `densityscaler=0.7`, `distribution=0`, `probecontributionscaler=10`, `sunintensityscale=2.6` stops | Diffuse light from ten overlapping volumetric probes every 16 m, plus directional scattering. Local lights are excluded. |
| Moon · `cut_moon` | Night skybox, pitch 143°, yaw 4.35°, `stops=-3.5` | Backlight through the gap above the ravine. The player flashlight is independent. |

### Troubleshooting

- **Clear ring or missing haze.** Keep both start distances at zero. Cover the lane with a `volume_worldfog` brush and assign `cut_haze` to all five lighting states. Setting only worldspawn `fsi` left the map clear.
- **Yellow disk or glowing column.** Keep `sunfog` and `ENABLE_SUN_FOG` off, including bit 512 on the world fog volume. The disk came from angular sun fog. Stacked camera-facing smoke particles produced the column.
- **Lit fog disappears.** Enable probe lookup and mark each probe `volumetric`. Keep `ENABLE_SUN` on for the lit volume. With local lights off, disabling the sun made the tools discard the volume. For a diffuse check, reduce `sunintensityscale` to −14 stops. Restore +2.6 for the reviewed look.
- **Cliffs wash out.** Check the forward and reverse views before increasing brightness. The earlier +5.45-stop setting made strong shafts. Check the opening in [terrain.py](terrain.py) near 51 m as well. The staggered upper walls change which figures have a bright background.

## Build and check

Use Windows with Python 3.12, NumPy, SciPy, Pillow, lz4 and the installed Treyarch Mod Tools. From the project root run

```powershell
python -s -B map/ravine/build_map.py --action link
python -s -B map/ravine/test_ravine.py -v
```

The default without an action writes only to `.build/cut`. The local map is `stage/map_source/zm/zm_cut.map` beneath that directory. The `stage` action installs sources under the tools root and updates the asset database. Use `--tools` for a different location. The source manifest protects manual Radiant edits. The `compile` action adds BSP and ground navigation. The `link` action also runs a silent medium lighting bake, links the map, checks asset names, textures, collision reports and audio, then creates `.build/cut/zm_cut.zip`. The archive contains the local `usermaps/zm_cut` tree. No action installs into the running game or publishes to Steam.

For a preview, run `python map/ravine/render.py shelf pinch` in a separate Python environment with bpy 4.3 and NumPy after generation. The packed scene, rendered views and build logs are under `.build/cut`. Render outputs there are regenerated on each run. Save manual Blender work separately.

### Scan credits

Poly Haven publishes the source assets under [CC0](https://polyhaven.com/license). The scans are included locally, so no download or API access is required to build.

- [Rock Face 01](https://polyhaven.com/a/rock_face_01) by Dario Barresi supplies eight embedded outcrops. The local glTF uses adjacent image paths and a standalone roughness map. The generator adjusts the profile and sinks its edges.
- [Rock Face 03](https://polyhaven.com/a/rock_face_03) photographed by Dario Barresi and processed by Rico Cilliers provides rock colour, relief, normals and roughness.
- [Dry Ground Rocks](https://polyhaven.com/a/dry_ground_rocks) by Rob Tuytel supplies the floor material and displacement. The wall profiles, shelf geometry and rubble are generated in [terrain.py](terrain.py).

## Concept and layout

[Interactive floor plan, fog study and section](plan.html) · [Pinch](pinch.png)

One straight desert ravine. You can tell which way it runs, but you can’t see the end. The first pair of eyes appears straight ahead. While you’re counting the others, a few stones come down on your left.

## Layout and encounter plan

Use 40 editor units per metre for this sketch. The floor runs 6,400 units along +X. Left is +Y. Hold the sand at Z 0 for the first test. The rim averages 240 m (Z 9,600), with up to 10% variation. At the 10 m shelves the walls are roughly 24 times as high as the lane is wide. The lower 160 units carry the wall attacks. Everything above them sells height through overlapping rock faces, pale backlight and a narrow strip of sky.

| Station | Floor width | Encounter |
| --- | --- | --- |
| Mouth · 0–32 m | 14 m at spawn | Start at 8 m. A floor-level fissure on the right at 27 m introduces the eyes. Leave the first retreat clear. |
| Shelves · 32–64 m | 10 m between the shelves | The left drop at 44 m gives way to a right drop at 56 m. A low left opening at 62 m feeds the lane. |
| Pinch · 64–92 m | 8 m at the throat | Sheer, close walls. No new entries inside the pinch. Let the player hear the next group before seeing it. |
| Basin · 92–124 m | 16 m at the belly | A pale fan of scree opens room to turn past a group. Right floor entry at 95 m and left drop at 104 m. |
| Fall · 124–160 m | 12 m before the rubble | Left floor entry at 128 m, right drop at 139 m and low right opening at 156 m. Block the far end with a rockfall for the test. |

The names and dimensions are provisional. Leave the choice between round survival and a push toward an objective open until the return run feels good.

## Pinch · looking toward the basin

![Dark shale overhangs frame a narrow shaft of dusty olive light. Several pairs of eyes and faint shoulders emerge from the haze.](pinch.png)

At the pinch, let a high shelf on the left hide the sky. A shaft of dusty yellow-green light catches the group ahead while the player stands in shadow. Keep the floor level and the landing lanes unchanged.

In the first blockout, stand at 68 m and look toward the basin. Walk a group from the 95 m floor entrance toward the player. At first, only a few eyes should show. Around 84 m, the front rank should cross the light and briefly separate from the haze. Keep the feet and rear rank hard to count. Repeat with the eye effect off to check that posture alone gives warning at close range.

## Prime Video clip study

The visual starting point was the Warhammer 40,000 episode of *Secret Level*. The [linked moment at 0:37](https://www.youtube.com/watch?v=ncauRK9f75Q&t=37s) falls between deep shadow and a brief cool light. The wider shots give us three useful views of the same space. See also the [environment artists’ breakdowns and other clips](#reference-shots).

- [0:06–0:14](https://www.youtube.com/watch?v=ncauRK9f75Q&t=6s) — a thin vertical opening tapers into haze. Let the wall silhouettes carry the height. Keep the upper rim out of view at the pinch.
- [0:48–0:54](https://www.youtube.com/watch?v=ncauRK9f75Q&t=48s) — the nearest figure has a solid outline while the one ahead almost disappears. Test with two ranks moving together.
- [1:34–1:36](https://www.youtube.com/watch?v=ncauRK9f75Q&t=94s) — a group resolves against a pale opening under a dark overhang. Put the brightest fog behind the approach and leave the foreground dark.

The lower centre of the 1:36 thumbnail reads about `#191306`, compared with `#1B1609` in the pinch study. These are median screen colours sampled across the middle half of the frame, 80–93% down. Use them to compare the shadows. Set final exposure in game with the player moving and the weapon in view.

## Fog and silhouette study

The [march at 0:08](https://www.youtube.com/watch?v=ncauRK9f75Q&t=8s) shows a high opening. By [1:36](https://www.youtube.com/watch?v=ncauRK9f75Q&t=96s), pale air extends down behind the figures. The nearest ledge stays dark, the group reads in silhouette and the cliff behind them loses contrast. The [earlier directional BO3 pass](../../review/The-Cut-Volumetric.mp4) at 0:07 has a dark strip in the middle of the approach with brighter shafts on either side. Facing the entrance at 0:16, the shafts almost disappear.

| View | Brightest upper strip | Foreground |
| --- | ---: | ---: |
| March, 1:36 | 110 | 20 |
| Directional BO3, 32 m forward | 54 | 27 |
| Directional BO3, 32 m looking back | 39 | 26 |
| Three-distance tour, 32 m forward | 61 | 29 |
| Three-distance tour, 32 m looking back | 76 | 29 |
| Earlier bright BO3 trial, forward | 125 | 50 |

These are approximate screen values from storyboard thumbnails and gameplay stills, on a 0–255 scale. Compare the relative pattern within each image. Cameras, grading and compression differ. Take the median Rec. 709 luma of each of 40 equal-width strips across the band 18–28% down the picture. Report the highest median. Sample foreground luma at 26–47% across and 73–84% down to avoid the weapon and HUD.

[Math Roodhuizen’s lighting breakdown](https://www.exp-points.com/math-roodhuizen-the-stylized-wilderness) shows how shadowed foreground shapes frame progressively lighter layers. [Frostbite’s scattering notes](https://media.contentapi.ea.com/content/dam/eacom/frostbite/files/s2016_pbs_frostbite_sky_clouds.pdf#page=10) explain the two controls that matter here. Extinction reduces the contrast of distant surfaces. Scattered light adds brightness along the sightline. BO3’s [volumetric lighting](https://www.nvidia.com/en-us/geforce/news/call-of-duty-black-ops-3-graphics-and-performance-guide/) makes shafts visible. The installed Mod Tools define the directional scatter boost in stops in `deffiles/fog.awi`. The earlier +5.45 setting scaled that contribution by about 44 before exposure, with no probe lighting.

### Three-distance test

In the [recorded tour](../../review/The-Cut-Depth.mp4), the camera stops 32 m into the lane. Three identical 1.8 m matte figures stand 6, 14 and 26 m farther along the lane. Their lateral offsets keep the silhouettes separate. They appear only in the tour and are removed during the upward pan. Use the same horizontal FOV for comparisons.

In the [diffuse study](../../review/The-Cut-Diffuse.mp4), the upper walls recede near 51 m and the rock faces are staggered above 6 m, preserving the floor and landing lanes. The two nearer figures became readable, but the far one blended into the left wall.

The current pass moves the far figure toward the opening, lengthens the world fog half-distance from 32 to 60 m and restores directional scattering at +2.6 stops. Compare the whole composition across passes. The changes to figure placement and haze mean the comparison cannot isolate the effect of the directional light.

At 0:07 the nearest figure is distinct on the left. The 14 m figure on the right fades into the wall more than the 26 m figure just left of the crosshair. The opening still has a sharper, narrower outline than the march reference. At 0:16 the sky over the entrance is brighter than the forward opening. At 0:26 the flashlight reveals the nearest figure and the floor. The far figure stays in silhouette.

## Remaining combat checks

Start with **32–72 m** (X 1280–2880). Stand at 36 m looking forward. The left shelf is 8 m ahead, the right shelf is 20 m ahead and the low entrance is 26 m ahead. This puts all three visibility tests in one view. Test one route at a time before combining them.

1. **Fog.** The [concept slider](plan.html) illustrates a readable pose, a silhouette, a pair of eyes and finally nothing at 6, 14, 22 and 30 m. It exaggerates eye size for legibility. Check those distances with live zombies. The recorded tour uses three static figures without eye effects.
2. **Eyes.** Check stock Zombies eyes in motion at the intended FOV. Walk a target behind a rock fin. Its eyes must disappear too. If the fog swallows the glow, try a depth-tested eye effect or a slightly clearer head-height band. Keep distant eyes faint enough that overlapping groups are hard to count.
3. **Drops.** Hide each spawner behind a return in the wall. Have it approach a lip at Z 160. Cue loose shale and a scrape on that side about a second before landing. Keep landings near the edge. Hold the next drop if anyone occupies its landing or the opposite drop is in progress. Never spawn a visible zombie in midair.
4. **Return run.** Cross the pinch in both directions, including a reload and a two-player pass. Watch for blocked retreats, stuck zombies, silent landings and glowing eyes visible through stone. Widen the landing area before adding another route.

### Local tool checks

The Treyarch Mod Tools prefab `map_source/_prefabs/library/traverse/t7_zm_jump_down_160_one_way.map` has surfaces at 160 and 0. Its end node is 48 units out from the lip. Verify actual touchdown and eye visibility during normal rounds.

The linked build includes ground navigation and a medium lighting bake. The solo tour checks the camera route, surrounding haze and flashlight. Zombie movement and drops still need a normal round.

## Reference shots

Times are approximate, from YouTube storyboard thumbnails sampled every two seconds for the Prime Video march clip. The paintings and drawings are original studies. Reference media stays outside the mod.

- [Gamerstrix edit · 0:38](https://www.youtube.com/watch?v=ciV4UIfnHHM&t=38s) — the brief vertical opening between dark walls. Use the sliver of light to convey height even when the rim is lost.
- [Prime Video · 0:10](https://www.youtube.com/watch?v=JcZ2O4MDkn0&t=10s) and [0:37](https://www.youtube.com/watch?v=JcZ2O4MDkn0&t=37s) — nearby silhouettes hold together while the background vanishes. [0:57](https://www.youtube.com/watch?v=JcZ2O4MDkn0&t=57s) shows paired lights cutting through haze. Scale that cue down to ember pinpoints.
- [Jama Jurabaev’s canyon fight keyframes](https://jama.artstation.com/projects/RKaN3r) and [Beat Reichenbach’s environment breakdown](https://beatreichenbach.artstation.com/projects/8BPyRx) — the latter identifies paper cliffs, rock formations and canyon erosion. Translate the layered edges into brittle shale and windblown flakes. The desert and stronger yellow-green cast are choices for this map.
