# Ravine map: build plan

Design: [ARCHITECTURE.md](ARCHITECTURE.md). **Status 2026-12-29: the map can be played from the landing zone to the boss room (night run done: F1, C3 to C7, C9a), with Ricky's canyon in it (R1). Johnny played it (Gate 1). Next: Phase 2b, once he has answered its questions.** The boss gets a talk with Johnny before it is built.
One chunk is one session. Tick it only when its **Done when** passes in the real game, commit on a branch, clear, next.

## Autonomy (the night run of 2026-12-29, finished; a new run needs a new contract)
- scope: this repo, branch `feat/drop-and-arena`; never `main`. Leave Ricky's work alone: nothing in `map/ravine/`, and no change to the shape or look of the ravine in `mapgen/ravine.py`
- standing go: commit and push this branch, install the map in the game, open a pull request to `main` at the end. No merge, no Workshop upload, no new spending
- order: F1, C4 and C9a side by side, C3, C5, C6, C7, then Finish. Script work goes to helpers in their own worktrees while the game tests something else
- models: First Mate Opus 5.6, crew Sonnet; Fable never
- stop when: F1, C4, C9a, C3, C5, C6 and C7 are ticked or parked, `python tests/run.py` says `failed: none`, and Finish is done
- caps: three failed tries at the same problem, then write it in `tasks/ravine/BLOCKED.md` and go to the next chunk. Commit after every step that works in the game, so stopping early leaves a working map
- one game: take the `gpu` and `cpu` leases (`fleet\lease.mjs`, with `--local "the game needs this screen"`) before a build or game test and give them back after. Check that the foam mod is not using the game
- screen: Windows turns it off after 15 minutes. Keep it awake with a small background script that asks Windows for it (`SetThreadExecutionState`) and stop that at the end. Do not change the power settings
- films (Johnny, 2026-12-29): every feature gets a gameplay film and a walkthrough film once it is done, in `out/films/<chunk>-*.mp4`. A chunk is not ticked without them
- ping me for: being blocked with nothing else left to do, and done
- milestones: none
- cloud: not for this run
- **Finish:** merge `origin/main` into the branch (tried on 2026-12-29, no conflicts), all tests, full build, one filmed run from landing zone to boss door, that build left installed, pull request, one Gemini review, whiteboard and day log. Morning report in chat: what works, what was not tested, films, every choice Claude made alone

## Phase 1: the skeleton
- [x] **ravine-C1 One-command build.** Project folders, generator, `tools/build.py`, `tools/play.py`, one grey box room.
  - Done when: one command goes from the layout file to a running game, the player can walk around, no script errors in the log, tests pass.
- [x] **ravine-C2 Skeleton of the whole map.** All seven areas at the sizes in ARCHITECTURE.md, joined up, in plain grey. Needs C1.
  - In: floors, walls, bends, the cliff and pit hole, the arena, hall and boss room. Plain blocks mark barriers, perks, Pack-a-Punch, teleporter, crystals, the giant statue and the floor carving. One flat colour per area.
  - Out: zombies, rounds, prices, wall-running, darkness, fog, sound, boss.
  - For now the pit has a simple ramp down, the flip is an open doorway and all barriers stand open. A developer jump goes to each area.
  - Done when: a filmed walk from the landing zone to the boss room with no gaps or stuck spots, plus one picture per area and a top-down picture for Johnny.
- [x] **ravine-C2b Redraw the lower half in grey.** Needs C2. Design: "The drop" and "The dark arena" in ARCHITECTURE.md.
  - First: turn on wall-running in a test strip and measure how far a run carries, how much height it loses, and how wide a jump between walls can be. These numbers set the length and number of runs.
  - Then: ravine at Ricky's sizes, folded crack with ledges, ruins arena under the ravine with 8 clearings and a roof, hall and boss room after it.
  - Out: fall rules, soul boxes, darkness, zombies.
  - Done when: a filmed wall-run from the cliff edge to the bottom, a filmed walk from there to the boss room with no stuck spots, and a picture from above and from the side.
- [x] **Gate 1: Johnny walks the new skeleton.** Played on 2026-12-29: "looks pretty good so far"; his changes are Phase 2b. Sizes, distances and order get fixed here, in the layout file. Moved to the morning after the night run (Johnny: go ahead anyway), so every size and number must stay easy to change there.
- [x] **ravine-F1 Study the film first.** Watch the drop, the dark arena, the library and the demon room in the reference clips (ids in the private `decisions.md`, stills in `refs/`), frame by frame where a building shows.
  - Out: a section "What the film shows" in ARCHITECTURE.md: for each of our areas the shapes, proportions, materials, colours and light, what the film does not show, and what we build from it. In words only, no pictures.
  - Done when: every shape C9a builds points to a line there with its clip and time, and anything invented is marked as ours.
- [x] **ravine-R1 Ricky's ravine joins our map.** By his pull request. Can run beside our chunks.
  - In: his rock, ground, fog, night light and flashlight inside `zm_ravine`, his end rock pile gone, stopping at the agreed cliff edge.
  - Done when: a filmed walk from the landing zone over the cliff edge with no gap, and our areas still work.
  - Done 2026-12-29 through `tools/rock.py`, so his files stay as he wrote them. Films in `out/films/`: `r1-walkthrough`, `whole-gameplay`. All game tests run again on it.

## Phase 2: make it work, still grey
- [x] **ravine-C3 The drop.** Marked walls, wall-run on and off, ledges in order, fall rules, crawl over the edge, arena entrance.
  - Done when: filmed run top to bottom; skipping a ledge counts as a fall; a solo fall gives 1 health; a two-player fall downs (second player is a bot); a downed player can crawl in, land unhurt and be revived in time; the entrance opens only with all living players on the bottom ledge; wall-run is off outside the drop.
  - If wall-running feels bad: lower gravity in the drop.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `c3-gameplay`, `c3-coop-gameplay`, `c3-walkthrough`. `tools/fall_test.py`, `tools/drop_test.py`.
- [x] **ravine-C4 The dark arena.** Nearly pitch black, eyes, blood that glows where a zombie dies, 4 random soul boxes in the middle of open clearings, 3 to 5 ways in (Johnny, 2026-12-29, after seeing the first version in corners), zombies rising from the ground, library gate, flashlight off, short round breaks, light cap. Take out the blood streak and the work lamps.
  - Done when: filmed with 24 real zombies; the first zombie is visible before any kill; away from eyes, blood, full boxes and gunfire the picture is black or nearly so; nothing in the arena is an arrow or marker; no zombie rises right next to a player or gets stuck; every box spot can be reached and left again with zombies around; two games give different boxes and a different order; the gate opens at the fourth box and not before; frame rate meets the limit; the chosen numbers are in the layout file.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `c4-gameplay`, `c4-blood-walkthrough`, `c4-walkthrough-bright`. `tools/arena_test.py`. Frame rate: The Giant is not installed, see Limits in ARCHITECTURE.md.
- [x] **Talk with Johnny: zombie spawns.** Agreed as a first version, see "Zombie spawning" in ARCHITECTURE.md. He judges them by playing.
- [x] **ravine-C5 Ravine rounds.** Zones, spawn points, two barriers, first perks and guns, pit gate after round 10. Gameplay only, in our grey stand-in ravine: spawn points and rules go in files of their own, so Ricky's ravine can slide in underneath.
  - Done when: rounds 1 to 10 run with no stuck zombies; the gate opens when round 10 ends and not before; frame rate meets the limit.
  - Dog rounds every 5 rounds (Johnny, 2026-12-29): `dogs.gsc`, `tools/dogs_test.py`, film `dogs-gameplay`.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `c5-gameplay`, `c5-walkthrough`. `tools/rounds_test.py`.
- [x] **ravine-C6 Join the rules up.** Spawn pauses, arena cleared by the soul boxes, teleporter, respawns. Needs C3, C4, C5.
  - Done when: a filmed game from landing zone to boss door; a dead player comes back in the right area; nobody can get stranded.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `whole-gameplay` (landing zone to boss room), `c6-gameplay`, `c6-walkthrough`. `tools/playthrough.py`, `tools/journey_test.py`.
- [x] **ravine-C7 Library shop.** Perks, Pack-a-Punch, ammo, boss door with the ready circle. Needs C6.
  - Done when: everything can be bought; no zombie enters; the door opens only with all living players in the circle, then locks.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `c7-gameplay`, `c7-walkthrough`. `tools/journey_test.py`.
## Phase 2b: a longer ravine, a blacker arena (planned 2026-12-29, waits for Johnny's yes)
Design: "Next version of the ravine and the arena" in ARCHITECTURE.md. New branch from `main`. Build in this order.

**Johnny answers first** (Claude's suggestion in brackets):
1. The gate to the hole: a lever and a 75 second fight, or still "when round 10 ends"? (lever)
2. Side caves: now, or after he has played the new doors? (after)
3. The arena: do the soul boxes lose their light too, so only zombies glow? (yes, with a sound and a flash per soul)
4. Meatballs: our own ball, or the 50 GB pack of copied game files? (our own)

The same questions, with a drawing, are on the page `.lavish/next-version.html` (only on Johnny's laptop, made on 2026-12-29).

- [ ] **ravine-C12 The arena close to pitch black.** Needs answer 3. Quick, so it comes first.
  - In: darker fixed brightness, no box light, box sound and flash per soul, nothing else that shines.
  - Done when: a picture without a zombie near is black (brightest spot under 5 of 255, leaving out the gun and the text on the screen; today's value measured first); eyes, blood and gunfire still show; the arena test fills all four boxes; a filmed round with 24 zombies.
- [ ] **ravine-C13 Six areas, five doors.** Zones, doors, prices, gate place, spawn points, respawn places, developer jumps. Same guns and perks as now, only moved where needed.
  - Done when: each door opens its area and only that; rounds 1 to 10 with 0 stuck zombies; the scripted player gets from the start to the boss room; a dead player comes back in the right area; frame rate not below today's (landing 115, cliff 113).
- [ ] **ravine-C14 Something new behind every door.** Guns, box, power switch, Juggernog and Speed Cola as in the table. Only Quick Revive at the start. Needs C13.
  - Done when: every item can be bought in its area; perks that need power refuse before the switch; Quick Revive works before it, solo and with two players; the box starts in area 3.
- [ ] **ravine-C15 Pressure per area.** Each area's own way of coming, shorter waits, runners, dogs among zombies in area 5, the short fight at the power switch. Needs C13.
  - Done when: measured per area with the time between zombies, how many are alive at once and how many run, and each is higher than in the area before; never more than 24; 0 stuck; no zombie appears within 350 of a player; dog rounds still end.
- [ ] **ravine-C16 The gate fight.** Needs answer 1 and C15.
  - Done when: the lever works once, only from area 6; zombies keep coming for the whole time; the gate then stays open; it also ends well when a player goes down, and with two players.
- [ ] **ravine-C17 Meatballs in the arena.** Needs answer 4 and C12. First a small trial: can the stock dog be hidden and carry a ball?
  - Done when: it rolls to a player it can reach, glows, blows up on contact or when shot, counts for the box, never ends or blocks a round, and stays under its limit; filmed.
  - If the trial fails three times: stop and ask Johnny about the pack.
- [ ] **Gate 1b: Johnny plays from the start to the library**, and says at which round he got to the hole and which door felt cheap or dear.
- [ ] **ravine-C18 Side caves.** Needs answer 2 and Gate 1b.
  - Done when: a second way from the narrows to the basin, a reward cave in the tank graveyard, no gaps in Ricky's rock, 0 stuck zombies.
- After each chunk: its film in `out/films/`, `tests/run.py`, and the game tests it touches. After C16 and C17 one Gemini review.

- [ ] **Gate 2: Johnny plays it to the boss door**, once solo and once with a friend. Fix numbers here, not later.

## Phase 3: make it look like the film
- [ ] **ravine-C8 Ravine look, finishing.** Rock, fog and night light come with R1. Left: bright far end, wrecks, tank headlights in stage 3. Needs Gate 2 and R1.
- [x] **ravine-C9a Lower areas get the film's architecture.** Shapes of the drop walls, the arena ruins, the library hall and the boss room, built from F1. Needs F1.
  - In: shape and proportion, plain stock materials and colours that fit. The arena keeps its size, clearings and paths, which Johnny called fine. The boss room gets its building, not its boss.
  - Out: Games Workshop logos and symbols, film pictures or sound, the final look.
  - Done when: a filmed walk with no stuck spots, the drop test still passes, and each area's picture was compared with its stills in `refs/` with the differences written down for Johnny.
  - Done 2026-12-29, played by scripts and one bot. Films in `out/films/`: `c9a-gameplay`, `c9a-walkthrough` (0 stuck spots). Differences: "Ours next to the film" in ARCHITECTURE.md.
- [ ] **ravine-C9 Lower areas look, finishing.** Final materials after Johnny has seen C9a. Walls of the drop, ruins and black arena floor, soul boxes, bookshelves and teal crystals, statues and round floor carving. Needs Gate 2.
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
