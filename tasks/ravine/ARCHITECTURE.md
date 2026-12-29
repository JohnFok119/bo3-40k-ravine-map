# Ravine map: design

A Black Ops 3 zombies map. Players fight up a foggy ravine for 10 rounds, wall-run down a pit, fight in a pitch-black arena, shop in a library hall, then kill a boss. Codename `zm_ravine`.
Chunks: [PLAN.md](PLAN.md). Johnny's decisions: `private\projects\bo3-40k-ravine-map\decisions.md`. Film stills: `refs/` (git-ignored).

Labels used below: **checked** = read in the installed Mod Tools on 2026-12-28. **test** = not proven, the named chunk proves it.

## Player flow

| # | Area | Opens when | Closes / leads on | Start size (1 unit = 1 inch) |
|---|---|---|---|---|
| 1 | Landing zone | game start | barrier A (buy) | 2700 long, 1000 to 1400 wide, walls 4800 high |
| 2 | Wreckage | barrier A bought | barrier B (buy) | 2520 long, 800 to 1000 wide, narrowest at its end |
| 3 | Cliff edge | barrier B bought | pit gate, opens when round 10 ends | 4380 long, 800 to 1600 wide |
| 4 | Pit | pit gate | flip, when every living player is on the bottom ledge | start 900 across, 1500 deep; tuned in ravine-C3 |
| 5 | Dark arena | the flip | two full rounds survived, then hall door and teleporter open | 2000 x 2000 |
| 6 | Library hall | dark arena cleared | boss door: every living player in the circle for 5 s | 1800 x 320, 1200 high |
| 7 | Boss room | boss door, locks behind | boss dead: victory ending, match over (Johnny) | radius 1200 |

The whole map is one straight line running east (Johnny, 2026-12-28: longer and more linear, as in Ricky's branch `feat/the-cut-ravine`). The ravine is 9600 long and 1150 wide on average. Its outline is Ricky's width table, 1.5 times as long and 2.5 times as wide as his map, because Johnny found 600 way too narrow. Nothing blocks the view down the ravine any more: fog has to hide the far end and keep the frame rate up (test, ravine-C8). Players may stay in the ravine past round 10.

## Rules

**Level flags, in order:** `barrier_a`, `barrier_b`, `pit_open`, `descent_done`, `dark_cleared`, `boss_started`, `boss_dead`. One script owns each flag. Nothing goes back to an earlier state.

**Falling in the pit**
- Solo, or only one player connected: back to the top, health set to 1, not downed.
- Two or more connected: back to the top and downed.
- Why solo differs: without Quick Revive, `_zm.gsc` ends a solo match on a down (checked, `solo_death`).
- A downed player can crawl over the edge and drop to the bottom ledge, where the others revive them (Johnny). `player_damage_override` in `_zm.gsc` returns 0 damage in last stand, falls included (checked). So the fall trigger sends a standing player back up and sets a downed player on the bottom ledge.
- The downed spot at the top is close to the edge, with no lip to crawl over, so the crawl fits inside the bleed-out time (test, ravine-C3).
- The flip waits for every living player, downed ones included.

**Zombie spawning** (first draft, to discuss with Johnny before ravine-C5)
- Stock rounds, counts and health. Cap of 24 regular zombies alive (checked, `level.zombie_ai_limit`).
- One zone per area through `_zm_zonemgr`; spawn points sit a short run ahead of the players.
- Paused while all living players are in the pit, and during the boss fight, by clearing the level flag `spawn_zombies` (checked, the round spawner waits on it).
- No spawners in the pit or the hall. The boss script spawns its own helpers, at most 12.

**Shop**
- Ravine: starter wall guns and Quick Revive in stage 1; Juggernog, Speed Cola and the magic box in stages 2 and 3.
- Hall: all stock perks, Pack-a-Punch (only here), ammo refill.
- No power switch: perks are on from the start.
- Teleporter: two way between dark arena exit and landing zone once `dark_cleared`.

**Respawn:** players who died come back at round start in the furthest area the living group has reached, never behind a one-way step.

## How each special part works

| Part | Approach | State |
|---|---|---|
| Wall-run | `player AllowWallRun(true)` inside the pit volume, false outside | function checked; feel in zombies: test, C3 |
| Low gravity | `player SetPlayerGravity(n)`, `ClearPlayerGravity()` on exit | functions checked; value: test, C3 |
| The flip | roll the view, fade to black, move players to the dark arena | view roll: test, C3; fallback is shake plus fade |
| Glowing eyes | `self._eyeglow_fx_override` in `_zm.csc` | checked; look: test, C4 |
| Glowing blood | death event callback plays a pool effect with a light, fades in 10 s, oldest removed past the cap | callback checked; cap starts at 8: test, C4 |
| Flashlight | spot-light effect on each player's gun | no stock one found; Ricky built one that follows the player's aim (`origin/feat/the-cut-ravine`, `map/ravine/flashlight.*`): try it first, C4 |
| Boss | the real demon, no stand-in; to discuss with Johnny when the map stands | open |

- Shadows: the tools' `FX_Lights.pdf` warns that effect lights have shadows always live or off, and live ones use up the shadow budget fast. So blood pools never cast shadows; only the flashlight may.
- Wall-run surface: material `clip_ai_wallrun` exists (checked) but its name says AI. C3 finds how players are limited to the marked walls.
- Boss facts for that talk: the Mod Tools ship only two zombie types and a dog as `aitype` (checked). The Margwa and Panzersoldat scripts are there without models.

## How the map is made

The `.map` file is plain text (checked, `iwmap 4`), so a Python generator writes the rough shape from one layout file. Hand work in Radiant goes in separate prefab files that the generated map includes, so a rebuild never overwrites it.

```
mapgen/layout.py      sizes and positions, the only place numbers live
mapgen/build_map.py   layout -> map_source/zm/zm_ravine.map
prefabs/              hand-made parts from Radiant
usermap/              scripts/zm/zm_ravine.gsc + .csc, zone file, sound list
  scripts/zm/ravine/  stages, pit, dark, hall, boss: one file per area
tools/build.py        generate, copy into the Mod Tools, compile, light, link
tools/play.py         launch, walk the map, take pictures, film, read the error log
tests/                layout and generator tests, no game needed
```

Build commands. Program names and most flags checked in `modlauncher.exe`; full lines come from [launcher logs on Modme](https://forum.modme.co/wiki/threads/1833.html), so C1 confirms them:
1. `cod2map64.exe -platform pc -navmesh -navvolume -loadFrom <map> <d3dbsp>`
2. `radiant_modtools.exe -ledSilent +medium +localprobes +forceclean +recompute <map>`
3. `linker_modtools.exe -language english -modsource zm_ravine`

- Start from the Mod Tools' own template `rex\templates\ZM Mod Level`.
- `tools/play.py` starts from `bo3-zerk-foam-mod\tools\game.py`, which already launches, films and closes the game.
- Developer jump: hold Use and tap Melee to go to the next area. The game ignores made-up settings on its command line (checked), so tests are started with key presses too. It is off in the build other people play.
- Mod Tools: `D:\SteamLibrary\steamapps\common\Call of Duty Black Ops III 455130`. Game: same path without the number.

## Limits
- Speed: at the worst spot, at least 90% of the frame rate The Giant gets on this laptop with 24 zombies.
- One game and one Mod Tools folder on this PC, shared with bo3-zerk-foam-mod. One project uses them at a time, and builds take a fleet lease.
- The foam mod must be off when this map is tested.
- No film footage, film audio or Games Workshop logos in the repo or the map.
