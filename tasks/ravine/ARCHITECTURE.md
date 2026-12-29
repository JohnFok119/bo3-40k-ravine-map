# Ravine map: design

A Black Ops 3 zombies map. Players fight up a foggy ravine for 10 rounds, wall-run down a folded crack, find four soul boxes in pitch-black ruins under the ravine, shop in a library hall, then kill a boss. Codename `zm_ravine`.
Chunks: [PLAN.md](PLAN.md). Johnny's decisions: `private\projects\bo3-40k-ravine-map\decisions.md`. Film stills: `refs/` (git-ignored).

Labels used below: **checked** = read in the installed Mod Tools on 2026-12-28. **test** = not proven, the named chunk proves it.

## Player flow

| # | Area | Opens when | Closes / leads on | Start size (1 unit = 1 inch) |
|---|---|---|---|---|
| 1 | Landing zone | game start | barrier A (buy) | 1800 long, 400 to 560 wide |
| 2 | Wreckage | barrier A bought | barrier B (buy) | 1680 long, 320 to 400 wide, narrowest at its end |
| 3 | Cliff edge | barrier B bought | pit gate, opens when round 10 ends | 2920 long, 320 to 640 wide, 360 at the edge |
| 4 | The drop | pit gate | arena entrance, opens when every living player is on the bottom ledge | mouth 360 wide, crack 240 wide inside, 1800 deep, 4 runs of 1150 long and 450 down |
| 5 | Dark arena (ruins) | arena entrance | all 4 soul boxes full, then library gate and teleporter open | 4000 x 4000, under the ravine |
| 6 | Library hall | dark arena cleared | boss door: every living player in the circle for 5 s | 1800 x 320, 1200 high |
| 7 | Boss room | boss door, locks behind | boss dead: victory ending, match over (Johnny) | radius 1200 |

One map (Johnny, 2026-12-28). The ravine is Ricky's (`map/ravine/`) at his own width, which Johnny approved from the video; taking his length too (6400, walls about 9600 high) is Claude's reading. Ricky brings it in with a pull request and stops at the cliff edge: x 6400, 360 wide, floor height 0. Everything past that line is ours. Fog hides the far end of the ravine. Players may stay in the ravine past round 10.

The arena started as a cave (Johnny, 2026-12-28). The lower areas now get the film's architecture, built from a close look at the footage (Johnny, 2026-12-29). Stairs lead from the hall down to the boss room, because at the hall's depth it would stick up through the ravine.

### The drop
- A narrow crack. Players wall-run along one side, jump to the other side lower down, and so on. No fake gravity and no screen roll (Johnny).
- It folds: at each ledge players turn round, so the runs lie above each other and take little ground (Johnny). An even number of runs, so the last one heads back west and the arena lies under the ravine.
- Measured in the game: a wall-run stays level, so all height is lost in the jump across, 180 to 405 for a 240 wide crack. A crack 300 wide could not be crossed. Every run is: jump to the north wall, run, jump across, land lower on the south wall, step off onto the next ledge.
- Every run must start on the north wall. The south strip lets go of a player who has not been there since the last ledge, or a whole run could be done without crossing.
- The crack goes on 300 below the last ledge, so falling is never the way out.
- Ledges count in order. Landing on a ledge or the bottom without touching the one before is a fall, or falling would be the fastest way down.

### The dark arena
- Ruins, neither a maze nor an empty floor (Johnny): about 8 clearings joined by wide paths, broken walls and statues between them. Every clearing has room to run circles round zombies and at least two ways out. No dead ends.
- Pitch black. The flashlight goes out at the entrance and comes back in the hall. Everything else is close to pitch black (Johnny). Light comes from zombie eyes, kills, finished boxes and gunfire.
- Soul boxes: each game picks 4 of the 8 clearings at random, and a random order. One box is awake at a time; the next one appears when it is full (Johnny). Zombies killed near a box fill it: 10 kills solo, 13, 17 and 20 with two, three and four players. For scale, round 11 has 34 zombies solo and 89 with four players (`_zm.gsc:3844`).
- Boxes stand in slightly difficult spots (Johnny), not in the middle of a clearing: for example a tight side pocket or behind a broken wall. Always with room to get out again (Claude).
- The blood of every kill glows teal where the zombie fell, then fades. It is only a light source to find the way by: no streak, arrow or marker (Johnny, 2026-12-29, replaces the streak).
- To let that light still lead the right way, more zombies rise on the side of the box that is awake, or of the library gate once all 4 are full (Claude's idea, to be judged by playing).
- A full box stays lit, so the arena gets brighter as players get on.
- The break between rounds is very short here, because no zombies means no light.
- The arena needs a solid roof: Ricky's ravine floor and sky are right above it. Its ceiling hangs about 600 high over the paths and up to 1250 over the clearings (Johnny asked for higher).
- The numbers here are first guesses by Claude, tuned in ravine-C4.

## Rules

**Level flags, in order:** `barrier_a`, `barrier_b`, `pit_open`, `descent_done`, `dark_cleared`, `boss_started`, `boss_dead`. One script owns each flag. Nothing goes back to an earlier state.

**Falling in the drop**
- Solo, or only one player connected: back to the top, health set to 1, not downed.
- Two or more connected: back to the top and downed.
- Why solo differs: without Quick Revive, `_zm.gsc` ends a solo match on a down (checked, `solo_death`).
- A downed player can crawl over the edge and drop to the bottom ledge, where the others revive them (Johnny). `player_damage_override` in `_zm.gsc` returns 0 damage in last stand, falls included (checked). So the fall trigger sends a standing player back up and sets a downed player on the bottom ledge.
- The downed spot at the top is close to the edge, with no lip to crawl over, so the crawl fits inside the bleed-out time (test, ravine-C3).
- The arena entrance waits for every living player, downed ones included.

**Zombie spawning** (first version agreed with Johnny on 2026-12-29, he judges it by playing)
- Ravine: mostly from the front, a few climb down the walls. Arena: they rise from the ground around the players, never right next to one.
- Stock rounds, counts and health. Cap of 24 regular zombies alive (checked, `level.zombie_ai_limit`).
- One zone per area through `_zm_zonemgr`; spawn points sit a short run ahead of the players.
- Paused while all living players are in the drop, and during the boss fight, by clearing the level flag `spawn_zombies` (checked, the round spawner waits on it).
- No spawners in the drop or the hall. The boss script spawns its own helpers, at most 12.

**Shop**
- Ravine: starter wall guns and Quick Revive in stage 1; Juggernog, Speed Cola and the magic box in stages 2 and 3.
- Hall: all stock perks, Pack-a-Punch (only here), ammo refill.
- No power switch: perks are on from the start.
- Teleporter: two way between dark arena exit and landing zone once `dark_cleared`.

**Respawn:** players who died come back at round start in the furthest area the living group has reached, never behind a one-way step.

## How each special part works

| Part | Approach | State |
|---|---|---|
| Wall-run | `player AllowWallRun(true)` inside the pit volume, false outside | function checked; feel in zombies: test, C2b |
| Jump gravity | normal first; `player SetPlayerGravity(n)` only if wall-running feels bad | functions checked; test, C2b |
| Falls | script remembers the last ledge each player touched | test, C3 |
| Soul boxes | death event callback, distance to the box, a counter per box | test, C4 |
| Zombies rising towards the box | clearings and paths are a small route map in the layout file; script finds the next clearing on the way and prefers risers there | test, C4 |
| Glowing eyes | `self._eyeglow_fx_override` in `_zm.csc` | checked; look: test, C4 |
| Glowing blood | death event callback plays a pool effect with a light, fades in 10 s, oldest removed past the cap | callback checked; cap starts at 8 on top of the 4 box lights: test, C4 |
| Flashlight | spot-light effect on each player's gun | no stock one found; Ricky built one that follows the player's aim (`map/ravine/flashlight.*`): use it in the ravine and hall, forced off in the arena, C4 |
| Boss | the real demon, no stand-in; to discuss with Johnny when the map stands | open |

- Shadows: the tools' `FX_Lights.pdf` warns that effect lights have shadows always live or off, and live ones use up the shadow budget fast. So blood pools never cast shadows; only the flashlight may.
- Wall-run surface (measured): the game only allows it on a material with a surface type. The paint `grip` has "rock", all others "<none>"; `mapgen/drop.py` lists the strips. Real wall textures have a surface type of their own, so the look chunk must keep every other wall of the drop without one, or cover it with an unseen `clip_player` wall.
- Boss facts for that talk: the Mod Tools ship only two zombie types and a dog as `aitype` (checked). The Margwa and Panzersoldat scripts are there without models.

## How the map is made

The `.map` file is plain text (checked, `iwmap 4`), so a Python generator writes the rough shape from one layout file. Hand work in Radiant goes in separate prefab files that the generated map includes, so a rebuild never overwrites it.

```
mapgen/parts.py       building blocks, and the numbers two areas share
mapgen/<area>.py      ravine, drop, arena, lower (hall and boss): sizes and positions, one file per area
mapgen/layout.py      puts the area files together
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
