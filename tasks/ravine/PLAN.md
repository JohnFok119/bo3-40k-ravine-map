# Ravine map: build plan

Design: [ARCHITECTURE.md](ARCHITECTURE.md). **Status 2026-12-28: C1 and C2 built, next is Gate 1.** The order below is agreed; zombie spawns and the boss get a talk with Johnny before they are built.
One chunk is one session. Tick it only when its **Done when** passes in the real game, commit on a branch, clear, next.

## Phase 1: the skeleton
- [x] **ravine-C1 One-command build.** Project folders, generator, `tools/build.py`, `tools/play.py`, one grey box room.
  - Done when: one command goes from the layout file to a running game, the player can walk around, no script errors in the log, tests pass.
- [x] **ravine-C2 Skeleton of the whole map.** All seven areas at the sizes in ARCHITECTURE.md, joined up, in plain grey. Needs C1.
  - In: floors, walls, bends, the cliff and pit hole, the arena, hall and boss room. Plain blocks mark barriers, perks, Pack-a-Punch, teleporter, crystals, the giant statue and the floor carving. One flat colour per area.
  - Out: zombies, rounds, prices, wall-running, darkness, fog, sound, boss.
  - For now the pit has a simple ramp down, the flip is an open doorway and all barriers stand open. A developer jump goes to each area.
  - Done when: a filmed walk from the landing zone to the boss room with no gaps or stuck spots, plus one picture per area and a top-down picture for Johnny.
- [ ] **Gate 1: Johnny walks the skeleton.** Sizes, distances and order get fixed here, in the layout file. Changed at his word so far: ravine wider, then one long straight canyon after Ricky's `feat/the-cut-ravine`.

## Phase 2: make it work, still grey
- [ ] **ravine-C3 The pit.** Marked walls, wall-run, low gravity, fall rules, crawl over the edge, flip. Needs Gate 1.
  - Done when: filmed run top to bottom; a solo fall gives 1 health; a two-player fall downs (second player is a bot); a downed player can crawl in, land unhurt and be revived in time; wall-run is off outside the pit.
  - If wall-running feels bad: low-gravity jumps between ledges.
- [ ] **ravine-C4 The dark arena.** Eyes, blood pools, flashlight, light cap. Needs Gate 1.
  - Done when: filmed with 24 zombies; the first zombie is visible before any kill; frame rate meets the limit; the chosen cap is in the layout file.
- [ ] **Talk with Johnny: zombie spawns.** Where they come from, how many, how fast, in each ravine stage and in the dark arena.
- [ ] **ravine-C5 Ravine rounds.** Zones, spawn points, two barriers, first perks and guns, pit gate after round 10. Needs the talk.
  - Done when: rounds 1 to 10 run with no stuck zombies; the gate opens when round 10 ends and not before; frame rate meets the limit.
- [ ] **ravine-C6 Join the rules up.** Spawn pauses, two-round clear, teleporter, respawns. Needs C3, C4, C5.
  - Done when: a filmed game from landing zone to boss door; a dead player comes back in the right area; nobody can get stranded.
- [ ] **ravine-C7 Library shop.** Perks, Pack-a-Punch, ammo, boss door with the ready circle. Needs C6.
  - Done when: everything can be bought; no zombie enters; the door opens only with all living players in the circle, then locks.
- [ ] **Gate 2: Johnny plays it to the boss door**, once solo and once with a friend. Fix numbers here, not later.

## Phase 3: make it look like the film
- [ ] **ravine-C8 Ravine look.** Proposed: start from Ricky's rock, fog and night light (`origin/feat/the-cut-ravine`, `map/ravine/`), which already run in the game. Rock walls, yellow-green fog, bright far end, wrecks, tank headlights in stage 3. Needs Gate 2.
- [ ] **ravine-C9 Lower areas look.** Pit wall, black arena floor, bookshelves and teal crystals, statues and round floor carving. Needs Gate 2.
- [ ] **ravine-C10 Sound.** Wind, whispers, distant thuds, boss music. Stock or own sounds only. Needs C8, C9.
  - Done when (C8 to C10): stills side by side with `refs/`, Johnny says yes, frame rate still meets the limit.

## Phase 4: finish
- [ ] **ravine-C11 Full test and package.** Solo, two players, four players (bots where needed), 60-minute run, loading picture, developer jumps off.
  - Done when: no crash or script error in any run, and Johnny has the installed build.
- [ ] **Gate 3: Johnny decides on sharing.** No Workshop upload without his go.

## To do later, each after a talk with Johnny
- **The boss: the real demon**, no stand-in. Model, moves, the eye in the statue's sword, visions, and the victory ending. The map has no ending to play until this is in.
- Horned cultist zombies, Space Marine players, 40K guns.

## Working rules
- Seats: First Mate plans and checks in game; crew (Sonnet) builds one chunk from a brief.
- Only one session can use the game and the Mod Tools at a time, the foam mod included.
- Findings and decisions go to `private\projects\bo3-40k-ravine-map\`, not here.
- No push to `main` without Johnny's go.
