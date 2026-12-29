# The Cut

A 160-metre desert ravine at night for Black Ops III Zombies. Fractured shale walls rise roughly 240 metres above the floor, leaving a narrow opening for moonlight. Four elevated shelves and five ground entrances feed a single lane that disappears into yellow-green haze.

[Watch the in-game silhouette test](review/The-Cut-Depth.mp4) · [Fog settings and troubleshooting](map/ravine/README.md#fog-settings) · [Visual references](map/ravine/README.md#prime-video-clip-study) · [Interactive plan](map/ravine/plan.html)

![Looking toward the test figures from 32 metres into the ravine with the flashlight off](review/Depth.jpg)

The tour places three identical matte figures 6, 14 and 26 metres ahead of the first stop. Compare their outlines with the flashlight off and on. The figures disappear during the upward pan. The tour returns control at the entrance with zombie spawns paused. Double-tap **Use** to toggle the flashlight. Enemy landing positions and eye visibility still need a combat pass.

## Fog comparisons

Start at **0:07** in each of these BO3 recordings. Check the shadow under the left ledge, then the light behind the approach. At **0:16** the camera faces the entrance. At **0:26** it faces forward again with the flashlight on.

| Recording | What to look for |
| --- | --- |
| [Current build](review/The-Cut-Depth.mp4) | The nearest silhouette reads clearly. The distant figure against the opening stands out more than the middle figure against the wall. |
| [Diffuse lighting study](review/The-Cut-Diffuse.mp4) | With directional scattering reduced to −14 stops, the far figure blends into the left wall. Figure placement and world fog also changed between takes. |
| [Earlier directional lighting](review/The-Cut-Volumetric.mp4) | Two brighter shafts flank a dark centre. This pass predates the test figures. |

The [comparison notes](map/ravine/README.md#fog-and-silhouette-study) link to the reference shots and compare foreground and sky brightness with the [earlier directional pass](review/Volumetric.jpg).

## Earlier passes

[Open ravine walkthrough](review/The-Cut-Backlight.mp4) · [First night pass](review/The-Cut-Night.mp4) · [Earlier daylight pass](review/The-Cut.mp4) · [Clear cliff study](review/Cliff-study.mp4)

[World fog only](review/The-Cut-World-Fog.mp4) · [Earlier directional haze](review/The-Cut-Haze.mp4) · [Previous 360° fog check](review/The-Cut-360.mp4) · [First flashlight pass](review/The-Cut-Flashlight.mp4) · [Previous backlight study](review/Backlight.jpg)

Compare the [world fog still](review/World-Fog.jpg) with the [directional haze still](review/Haze.jpg) to see the effect of disabling sun fog.

## Two maps in this repository

- **The Cut** (`zm_cut`, in `map/ravine/`): the ravine with its rock, fog, night light and flashlight. This page describes it.
- **The full map** (`zm_ravine`, in `mapgen/`, `usermap/` and `tools/`): ravine, pit, dark arena, library hall and boss room, still in flat colours. See the [design](tasks/ravine/ARCHITECTURE.md) and [build plan](tasks/ravine/PLAN.md). The plan is to bring the look of The Cut into it.

## Run locally

Use Windows, Python 3.12, Black Ops III, and the Treyarch Mod Tools installed through Steam. From the repository root in PowerShell run

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B map/ravine/build_map.py --action link --review walk
.\.venv\Scripts\python.exe -B map/ravine/test_ravine.py -v
~~~

The build reads the Zombies template and traversal prefabs from your local tools. If Steam uses a different library, pass the tools directory with `--tools`. The [build guide](map/ravine/README.md#build-and-check) covers the individual stages.

Close BO3 before installing. Extract `.build/cut/zm_cut.zip` into the BO3 game directory, preserving the `usermaps/zm_cut/zone` structure. Back up any existing local map of that name before replacing it. Start the game through Steam with these launch options for the session.

~~~text
+set fs_game usermaps +devmap zm_cut
~~~

Use `--review tour` instead of `--review walk` to start with the recorded camera path and return to the entrance. Omit `--review` to build for regular zombie rounds. Remove the launch options after testing.

## References and studies

- [Clip notes and timestamps](map/ravine/README.md#prime-video-clip-study) cover the wall silhouettes, visibility and backlighting in the supplied [march clip](https://www.youtube.com/watch?v=ncauRK9f75Q&t=37s). [Further references](map/ravine/README.md#reference-shots) include the artists' environment breakdowns. The film and third-party artwork stay at their sources.
- [Pinch concept](map/ravine/pinch.png) and [early lighting study](studies/pinch-render.png) show the intended view from the narrowest section. Open the interactive plan locally in a browser to adjust the visibility study.
- [Retired hoist concept](studies/hoist.png) and [early mesh render](studies/hoist-render.png) document the first pass. The current build omits the pulley, cable and collision.
- [Poly Haven scans](map/ravine/README.md#scan-credits) are CC0. The included PyCoD exporter retains its [MIT license](.build/PyCoD/LICENSE). The build uses local game assets and does not include compiled game archives.
