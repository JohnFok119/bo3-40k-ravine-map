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
| 6 | Library hall | dark arena cleared | boss door: every living player in the circle for 5 s | 1800 long, 640 between the bookcases, 1400 high |
| 7 | Boss room | boss door, locks behind | boss dead: victory ending, match over (Johnny) | radius 1200 |

One map (Johnny, 2026-12-28). The ravine is Ricky's (`map/ravine/`) at his own width, which Johnny approved from the video; taking his length too (6400, walls about 9600 high) is Claude's reading. `tools/rock.py` runs his generator for our map, without his end pile; it stops at the cliff edge: x 6400, 360 wide, floor height 0. Everything past that line is ours. Fog hides the far end of the ravine. Players may stay in the ravine past round 10.

The arena started as a cave (Johnny, 2026-12-28). The lower areas now get the film's architecture, built from a close look at the footage (Johnny, 2026-12-29). Stairs lead from the hall down to the boss room, because at the hall's depth it would stick up through the ravine.

### The drop
- A narrow crack. Players wall-run along one side, jump to the other side lower down, and so on. No fake gravity and no screen roll (Johnny).
- It folds: at each ledge players turn round, so the runs lie above each other and take little ground (Johnny). An even number of runs, so the last one heads back west and the arena lies under the ravine.
- Measured in the game: a wall-run stays level, so all height is lost in the jump across, 180 to 405 for a 240 wide crack. A crack 300 wide could not be crossed. Every run is: jump to the north wall, run, jump across, land lower on the south wall, step off onto the next ledge.
- Every run must start on the north wall. The south strip lets go of a player who has not been there since the last ledge, or a whole run could be done without crossing.
- The crack goes on 300 below the last ledge, so falling is never the way out.
- Ledges count in order. Landing on a ledge or the bottom without touching the one before is a fall, or falling would be the fastest way down.

### The dark arena
- Ruins, neither a maze nor an empty floor (Johnny): about 8 clearings joined by wide paths, broken walls and statues between them. Every clearing has room to run circles round zombies and at least two ways out, those with a box 3 to 5. No dead ends.
- Pitch black. The flashlight goes out at the entrance and comes back in the hall. Everything else is close to pitch black (Johnny). Light comes from zombie eyes, kills, finished boxes and gunfire.
- Soul boxes: each game picks 4 of the 8 clearings at random, and a random order. One box is awake at a time; the next one appears when it is full (Johnny). Zombies killed near a box fill it: 10 kills solo, 13, 17 and 20 with two, three and four players. For scale, round 11 has 34 zombies solo and 89 with four players (`_zm.gsc:3844`).
- Each box stands in the middle of its clearing, with open floor on every side and 3 to 5 ways in (Johnny, 2026-12-29, after playing; it replaces the side pockets, which felt cornered).
- The blood of every kill glows teal where the zombie fell, then fades. It is only a light source to find the way by: no streak, arrow or marker (Johnny, 2026-12-29, replaces the streak).
- To let that light still lead the right way, more zombies rise on the side of the box that is awake, or of the library gate once all 4 are full (Claude's idea, to be judged by playing).
- A full box stays lit, so the arena gets brighter as players get on.
- The break between rounds is very short here, because no zombies means no light.
- The arena needs a solid roof: Ricky's ravine floor and sky are right above it. Its ceiling hangs about 600 high over the paths and up to 1250 over the clearings (Johnny asked for higher).
- The numbers here are first guesses by Claude, tuned in ravine-C4.

## Next version of the ravine and the arena (plan of 2026-12-29, not built yet)

Johnny after playing: 3 doors are too few, the way through the ravine is too short and not overwhelming, perks and difficulty do not build up. Wanted: more doors, something new behind each, only Quick Revive at the start, down the hole at about round 5 to 10, the arena close to pitch black with zombies as the only light, maybe the meatballs of Shadows of Evil. Everything else here is Claude's proposal; the open questions are in PLAN.md, Phase 2b.

### What the official maps do
Research of 2026-12-29 with its sources: `private\projects\bo3-40k-ravine-map\logs\12-29-2026-map-pacing-research.md`. Mostly wikis and player forums, no word from Treyarch itself.
- 3 to 4 doors from the start to the power switch, each dearer than the last: 750, 1000, 1250 (The Giant, Ascension), then 1500 (Der Eisendrache).
- Start area: Quick Revive and 500-point guns. Never the box, never Juggernog. Both come after some doors, Juggernog needs power.
- First special round at 5 or 6, second kind of enemy at 8 to 10.
- Too few or cheap doors let players open everything by round 4 to 6, and then it gets boring. Linear maps are blamed for being a hallway: give at least two ways round things, and something to do between doors.
- They leave zombie numbers and health alone. Pressure comes from less waiting between zombies, earlier runners, narrow places, and short fights the players start themselves.
- Zombies per round, solo: 6, 8, 13, 18, 24, 27, 28, 28, 29, 33. Same as counted in our game (`tools/rounds_test.py`). A careful player has earned about 2300 points by the end of round 2, 4000 by round 3, 6500 by round 4, about 15000 by round 7 with a dog round at 5 (estimate).

### Six areas, five bought doors, one gate
Metres along Ricky's canyon, 40 units each. His rock keeps its shape; only where the doors stand changes. Prices are first guesses.

| # | Area | Metres | Opens with | About round | New here | How zombies come |
|---|---|---|---|---|---|---|
| 1 | Landing zone | 0 to 29 | start | 1 | Quick Revive (500 solo), Sheiva and RK5 (500 each) | from the front, walking |
| 2 | Wreck field | 29 to 52 | door 1: 750 | 2 | KRM-262 and L-CAR 9 (750 each) | also climbing down both walls |
| 3 | The narrows, 8 to 10 m wide | 52 to 87 | door 2: 1000 | 3 | first mystery box (950), Kuda (1250) | from both ends at once, first runners |
| 4 | The basin, 16 m wide | 87 to 117 | door 3: 1250 | 4 to 5 | power switch, Juggernog (2500), KN-44 (1400) | from the ground all round; a short fight when power goes on |
| 5 | Tank graveyard | 117 to 140 | door 4: 1500 | 6 | Speed Cola (3000), M8A7 (1500), Bowie Knife (3000) | a few dogs among the zombies, more runners |
| 6 | Cliff edge | 140 to 159 | door 5: 2000 | 7 to 8 | HVK-30 (1600), trip mines (1000), second box place | all of it together |
| | The hole | 159 | the gate lever, see below | 8 to 10 | | |

- Doors cost 6500 in all. With Quick Revive, two guns, Juggernog and two spins that is about 14000, what a careful solo player has by round 7. So the price sets the pace, not a round number.
- The gate (proposal): a lever at the cliff edge. Pulled, the gate takes 75 seconds to rise while zombies come from everywhere without a break. It replaces "opens when round 10 ends".
- Power (proposal): one switch, in area 4. Quick Revive works from the start in every game, also with several players, where the stock game would want power.
- Pack-a-Punch and the other perks stay in the library hall, so the hall is still the big reward.
- Side caves (proposal, later): one in the narrows that is a second way into the basin, one in the tank graveyard with a reward. They break the hallway feeling and add length. Ricky's rock already gets hollows for our zombie shelves the same way (`tools/rock.py`).

### More pressure, the same zombies
- Stock numbers and health stay. Each opened door sets a pressure level: less waiting between zombies (`level.func_get_zombie_spawn_delay`, checked in `_zm.gsc`), some of them faster (`zombie_utility::set_zombie_run_cycle_override_value`, checked), and that area's way of coming.
- Never more than 24 alive (stock limit).
- The level follows the furthest area reached, so waiting at the start does not keep it easy for good. To be judged by playing.

### The arena close to pitch black
- Only zombies give light: their eyes, their glowing blood, and the meatballs. Muzzle flashes stay, as in the film.
- Gone: the light of waking and full boxes, and what still shows of ruins and roof. `DEEP_LIGHT` in `mapgen/parts.py` goes up from 8 until a place without zombies is black.
- A box shows itself by a low sound, and lights up for a moment for each soul it takes. A full box goes dark again. This replaces "a full box stays lit".
- Risk: lost players. The way is still led by where zombies rise. If it is no fun, the first thing to come back is a very faint box light.

### Meatballs
- Their real name in the game files is "raps". The Mod Tools have the script (`_zm_ai_raps.gsc`: 10 in a solo round, 18, 28 and 34 with more players, at most 4 per player at once, health 50 times the round, 70 points), but neither the model nor the vehicle it needs (checked). Other mappers take them from a 50 GB pack of files copied out of the game (`T7 Asset Pack`, devraw.net).
- Proposal: our own. The stock dog does the running, unseen; on it sits a ball of our own that spins and glows and blows up when it reaches a player or is shot. No download, and no copied files in a public repo.
- In the dark arena only, among the zombies, 1 or 2 at a time solo and never more than 4 per player. The ball lights the ruins while it rolls: the warning and the light are the same thing.
- **test:** whether a dog can be made unseen and carry the ball (the stock script hides it for a moment while it appears), and whether it may explode without the dog's bite.

## What the film shows

Studied on 2026-12-29 (ravine-F1). Clips: **P** = `FoCW8lxTPBU` (pit and dark area), **D** = `1VbPEaqQ3Yo` (library and demon room). Times are minutes:seconds in the clip. Sizes are estimates, measured against a Space Marine taken as 2.4 m; "ours" is the same size scaled down by a quarter, because our players are normal people. **Ours** marks everything the film does not show.

### The drop (P 3:54 to 4:32)
- D1 **Edge** (P 3:56, 4:06): a rough lip of flat, stacked rock plates, uneven, about knee to chest high on one side. No building, no railing.
- D2 **From above** (P 4:01): the edge is one nearly straight line across the full width. Dark outcrops stick into the ravine just before it. Beyond it only darkness.
- D3 **Wall** (P 4:17, 4:24, 4:28): bare earth and stone, grainy, small pebbles, shallow grooves running down. Flat on the whole, no ledges, no masonry.
- D4 **Colour and light** (P 3:59 to 4:32): dull yellow at the edge, turning brown on the way down, then black at 4:32. Light only from above.
- **Ours:** the second wall, the folds, all ledges and the marked wall-run strips. The film has one wall and people walk straight down it.
- **We build:** D1 as stacked plates at the sides of the mouth, never in the way of the jump or the crawl. D3 as shallow upright ribs and grooves on wall parts that are not run on. D4 as brown walls that get darker with every run.

### The dark arena (P 4:32 to 5:20)
- A1 **Floor** (P 4:36, 4:47): the only thing the film shows. Large flat slabs of dark stone, uneven shapes, several paces across, wide cracks between them, damp shine. Dead level to the horizon.
- A2 **Walls, ceiling, ruins:** none are visible in any frame. The place looks endless.
- A3 **Light** (P 4:35 to 5:12): fully black until the first shot. Orange for a moment from fire, teal from blood. The blood lies in wide, ragged splashes round each body and lights people from below up to the waist; it does not light the distance.
- A4 **Way out** (P 5:22 to 5:29): a tall black space, one thin shaft of pale violet light far ahead, two crystals at its foot, a slope of fallen books on the right, a wet floor.
- **Ours:** clearings, paths, broken walls, roof, soul boxes.
- **We build:** A1 as dark slabs with cracks. The ruins borrow the shapes of the rooms next door, so the lower level is one place: H2 pillars broken off at different heights, B4 square pillars, B5 figures on pillars. A4 at the library gate, on the hall side so the arena stays black.

### The library hall (D 0:00 to 0:05, P 5:32 to 5:40)
- H1 **Size** (D 0:00, 0:10): about 14 to 15 m of free floor between the tables; ours 420 units. The ceiling is never seen; at least eight times a man's height. The hall runs on for at least ten bays.
- H2 **Bays** (D 0:03, 0:04): both long walls repeat the same bay: a slim carved stone pillar the full height, then a bookcase the full height. The pillar has a plain rough block as its foot, a narrow shaft with a long hanging carving, and an oval boss like an eye high up.
- H3 **Bookcases** (D 0:04): dark, narrow upright divisions, many shelves, full of books out of sight upwards.
- H4 **Tables** (D 0:00, 0:10): a low stone table in front of every bay, long side along the hall, gaps of about half a table between them, covered in piles of books and papers. Seen from above they are two dotted lines.
- H5 **Crystals** (D 0:03): one per table, upright, long and pointed at both ends, about as tall as a man, white-teal. The strongest light in the hall. Smaller broken bits lie round them.
- H6 **Door** (D 0:03 to 0:05): fills about two thirds of the end wall and goes up out of sight, at least four times as high as wide. Two leaves, a toothed seam down the middle, wide curved bands across it every few metres, each ending in a sharp point past the door's edge. Hammered grey stone or metal. The leaves slide apart.
- H7 **Colour and light:** black-violet, pale violet shafts slanting down from high up on one side, wet dark floor that mirrors the crystals.
- **Ours:** perk machines, Pack-a-Punch, ammo and the ready circle. The length (1800), because the boss room has to fit behind it.
- **We build:** H1 to H7. The hall grows from 320 to 640 wide between the bookcases, and from 1200 to 1400 high.

### The boss room (D 0:05 to 0:16, 0:56 to 1:02, 4:14)
- B1 **Doorway** (D 0:08, 0:10): the door stands in a thick, very high slab of wall. Behind it the room opens to both sides at once.
- B2 **Floor carving** (D 0:06, 0:10): a round plate of rings, flat, starting right at the doorway and wider than it, about 22 m across; ours 650 units. A second plate with a swirl and a toothed rim lies at the foot of a pillar (D 0:12).
- B3 **Statue** (D 0:06, 0:58, 1:00): a crouching winged figure with a bird's skull for a head, on a heap with a giant skull in front, on a low round step. Bird-like wings spread to both sides, each wider than the body, tops level with the head or higher. One arm holds a long sword slanting over the head from upper left to lower right; an eye sits in its cross-guard. The other hand reaches down.
- B4 **Pillars** (D 0:06, 0:14, 4:14): free-standing square pillars with flat tops that carry nothing, round the statue and the middle, about half the statue's height. Rough stone, sharp edges.
- B5 **Figures on pillars** (D 0:12, 0:14, 4:14): horned stone demons cling to the inner side of the pillars, leaning out, one arm reaching.
- B6 **Crystals** (D 0:06): two on each side of the statue, on the floor, further apart than the wings are deep.
- B7 **Edge of the room:** never seen. Violet-grey haze, black behind it. At 4:14 the middle stands on a round platform with a low edge.
- B8 **Light** (D 0:06, 0:12): pale violet from high above and behind the statue, so it is a dark shape; a bright path of light falls in through the door.
- **Ours:** the round outer wall (radius 1200), needed to keep players in; kept dark. The stairs down from the hall.
- **We build:** B1 to B8 from plain solids. The statue is a rough stand-in of blocks and slopes with the film's outline. No symbols from the film or the game.

### Ours next to the film (2026-12-29, ravine-C9a)

| Area | Close to the film | Still different |
|---|---|---|
| Drop | stacked plates at the edge, brown earth walls that get darker, light only from above, Ricky's yellow haze in the mouth | marked strips and ledges are ours |
| Arena | cracked dark slabs, nearly black, orange for a moment from fire, teal from blood | our ruins and roof can just be made out, the film shows nothing at all; the floor has less wet shine; the blood is a round glow, not ragged splashes |
| Hall | pillar and bookcase bays, a table with a crystal in each, tall toothed door, violet from above | about twice as bright; crystals are flat teal, the film's are nearly white with a soft glow; no slanting shafts of light and no haze; tables hold blocks, not books; pillars have no carving |
| Boss room | rings on the floor, winged statue with the slanted sword, square pillars with figures, two crystals on each side | walls can be seen, in the film they are lost in haze; statue and figures are blocks and slopes; the lower swirl plate is plain rings |

## Rules

**Level flags, in order:** `barrier_a`, `barrier_b`, `pit_open`, `descent_done`, `dark_cleared`, `boss_started`, `boss_dead`. One script owns each flag. Nothing goes back to an earlier state.

**Falling in the drop**
- Solo, or only one player connected: back to the top, health set to 1, not downed.
- Two or more connected: back to the top and downed.
- Why solo differs: without Quick Revive, `_zm.gsc` ends a solo match on a down (checked, `solo_death`).
- A downed player can crawl over the edge and drop to the bottom ledge, where the others revive them (Johnny). `player_damage_override` in `_zm.gsc` returns 0 damage in last stand, falls included (checked). So the fall trigger sends a standing player back up and sets a downed player on the bottom ledge.
- The downed spot at the top is close to the edge, with no lip to crawl over, so the crawl fits inside the bleed-out time (tested: 4 to 6 seconds of 45).
- The game itself stops a crawling player before an edge, so `drop.gsc` rolls a downed player over it who keeps pushing forward within 45 units for half a second.
- The arena entrance waits for every living player, downed ones included.

**Zombie spawning** (first version agreed with Johnny on 2026-12-29, he judges it by playing)
- Ravine: mostly from the front, a few climb down the walls. Arena: they rise from the ground around the players, never right next to one.
- Stock rounds, counts and health. Cap of 24 regular zombies alive (checked, `level.zombie_ai_limit`).
- Dog rounds: 5, 10, 15 and so on (Johnny, 2026-12-29), with the stock dogs, counts, health and max ammo at the end. Round 10 is one, so the pit gate opens after dogs. Dogs appear by the same rules as zombies, and in the arena they fill the boxes and leave glowing blood too (Claude).
- One zone per area through `_zm_zonemgr`; spawn points sit a short run ahead of the players.
- Paused while all living players are in the drop, and during the boss fight, by clearing the level flag `spawn_zombies` (checked, the round spawner waits on it).
- No spawners in the drop or the hall. The boss script spawns its own helpers, at most 12.

**Shop**
- Ravine: starter wall guns and Quick Revive in stage 1; Juggernog, Speed Cola and the magic box in stages 2 and 3.
- Hall: all stock perks, Pack-a-Punch (only here), ammo refill.
- No power switch: perks are on from the start.
- Teleporter: two way between dark arena exit and landing zone once `dark_cleared`.

**Setting players down:** the stock game downs two standing players whose middles are within 18 units. Every script that moves players uses `apart.gsc`, which gives each a corner of their own.

**Respawn:** players who died come back at round start in the furthest area the living group has reached, never behind a one-way step.

## How each special part works

| Part | Approach | State |
|---|---|---|
| Wall-run | `player AllowWallRun(true)` inside the pit volume, false outside | works (filmed run, C3) |
| Jump gravity | normal first; `player SetPlayerGravity(n)` only if wall-running feels bad | not needed so far; Johnny judges the feel |
| Falls | script remembers the last ledge each player touched | works (`tools/fall_test.py`) |
| Soul boxes | death event callback, distance to the box, a counter per box | works (`tools/arena_test.py`) |
| Zombies rising towards the box | clearings and paths are a small route map in the layout file; script finds the next clearing on the way and prefers risers there | works |
| Glowing eyes | `self._eyeglow_fx_override` in `_zm.csc` | works; the stock orange eyes are off in the arena |
| Glowing blood | death event callback plays a pool effect with a light, fades in 10 s, oldest removed past the cap | works; cap 8 on top of the 4 box lights |
| Flashlight | spot-light effect on each player's gun | no stock one found; Ricky built one that follows the player's aim (`map/ravine/flashlight.*`): used in the ravine and hall, forced off in the arena |
| Boss | the real demon, no stand-in; to discuss with Johnny when the map stands | open |

- Shadows: the tools' `FX_Lights.pdf` warns that effect lights have shadows always live or off, and live ones use up the shadow budget fast. So blood pools never cast shadows; only the flashlight may.
- Wall-run surface (measured): the game only allows it on a material with a surface type. The paint `grip` has "rock", all others "<none>"; `mapgen/drop.py` lists the strips. Real wall textures have a surface type of their own, so the look chunk must keep every other wall of the drop without one, or cover it with an unseen `clip_player` wall.
- Boss facts for that talk: the Mod Tools ship only two zombie types and a dog as `aitype` (checked). The Margwa and Panzersoldat scripts are there without models.

## How the map is made

The `.map` file is plain text (checked, `iwmap 4`), so a Python generator writes the rough shape from one layout file. Hand work in Radiant goes in separate prefab files that the generated map includes, so a rebuild never overwrites it.

```
mapgen/parts.py       building blocks, and the numbers two areas share
mapgen/<area>.py      ravine, drop, arena, lower (hall and boss): sizes and shapes, one file per area
                      drop_things, arena_things: what the scripts use there; rounds: zones, spawn points, barriers, shops;
                      journey: teleporter pads
mapgen/layout.py      puts the area files together
mapgen/build_map.py   layout -> map_source/zm/zm_ravine.map
prefabs/              hand-made parts from Radiant
usermap/              scripts/zm/zm_ravine.gsc + .csc, zone file, sound list
  scripts/zm/ravine/  rounds, spawns, drop, arena, flashlight, hall, journey (respawn, teleporter), apart (sets players down): one file per job; dogs: when dog rounds come
tools/build.py        generate, copy into the Mod Tools, compile, light, link
tools/rock.py         runs Ricky's generator in map/ravine/ for our map: his cliffs, floor, rubble, haze and moonlight
tools/play.py         launch, walk the map, take pictures, film, read the error log
tools/playthrough.py  plays the whole map by itself, zombies and shopping included, and films it
tools/*_test.py       one feature each, on a test build of the map
tests/                layout and generator tests, no game needed
```

Build commands. Program names and most flags checked in `modlauncher.exe`; full lines come from [launcher logs on Modme](https://forum.modme.co/wiki/threads/1833.html), so C1 confirms them:
1. `cod2map64.exe -platform pc -navmesh -navvolume -loadFrom <map> <d3dbsp>`
2. `radiant_modtools.exe -ledSilent +medium +localprobes +forceclean +recompute <map>`
3. `linker_modtools.exe -language english -modsource zm_ravine`

- Zombies can only walk where the walkable floor grows from a seed: a `node_pathnode` or player start within 14 units of the floor. An area without one gets no walkable floor at all, so `build_map.py` puts nodes in every area.
- Darkness: each closed room has a `volume_exposure` with a fixed brightness, so the eye does not adapt and turn black into grey. The numbers are `DEEP_LIGHT` and `HALL_EV` in `mapgen/parts.py`, higher is darker. The drop has four, one per run, together with weaker lamps (`mapgen/drop.py`) and less haze (`DROP_HAZE`): less and less light on the way down (Johnny, 2026-12-29).
- Client fields are registered in a script's `REGISTER_SYSTEM` start function; later is an error when the map loads.
- Start from the Mod Tools' own template `rex\templates\ZM Mod Level`.
- `tools/play.py` starts from `bo3-zerk-foam-mod\tools\game.py`, which already launches, films and closes the game.
- Developer jump: hold Use and tap Melee to go to the next area. The game ignores made-up settings on its command line (checked), so tests are started with key presses too. It is off in the build other people play.
- Mod Tools: `D:\SteamLibrary\steamapps\common\Call of Duty Black Ops III 455130`. Game: same path without the number.

## Limits
- Speed: at the worst spot, at least 90% of the frame rate The Giant gets on this laptop with 24 zombies.
  - Measured on 2026-12-29 with 24 zombies, 1280x720, no frame cap (`tools/speed_test.py`): landing 115 to 142, cliff 113 to 149, arena with blood lights 166 to 174. Before Ricky's canyon the landing had 146 to 190 and the cliff 167 to 208. The Giant is not installed here; Shadows of Evil showed 64 to 76 during its opening, so only a rough comparison.
- One game and one Mod Tools folder on this PC, shared with bo3-zerk-foam-mod. One project uses them at a time, and builds take a fleet lease.
- The foam mod must be off when this map is tested.
- No film footage, film audio or Games Workshop logos in the repo or the map.
