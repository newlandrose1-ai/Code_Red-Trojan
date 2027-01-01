# Handover

## Phase 1: repairs (branch `repairs-phase-1`)

No rules, balance, rewards or save format changed.

**Built and browser-tested**
- Skills: header sits below BACK and the help text. Cards no longer overlap at 390x844, 360x740 or 320x568.
- Duels: decay shows its maximum and has a bar. The help tip says DECAY, and the tile guide says stealth lowers it.
- Trace and decay bars stay red at high danger. They used to turn the accent colour.
- Screen readers hear the real trace limit instead of "undefined".
- Vault: four duplicate snippets (s13, s17, s18, s34) replaced. Ids are unchanged, so unlocks carry over.

Run `npm run build`, then `python3 tests/repairs_smoke.py`. It is not in the GitHub checks yet.

**Not tested:** a real phone, real audio, a real screen reader.

## Phase 2: bite (branch `bite-phase-2`, built on phase 1)

**Built and browser-tested** (`python3 tests/bite_smoke.py`)
- Layer 01 devices each have a dossier, and most have their own rule. The status line above the board announces it.
  Printer locks a row every third turn. Camera adds 10 trace if you lead with the same type twice.
  Intercom lies when NEXT shows `?`. Radio Desk raises shields. Radar adds 8 trace for matching through the lit column.
  Blast Door hits 25% harder every third turn. Bunker PC and Old Terminal are plain on purpose.
- Every node has a `pressure` number in `CONFIG.LAYERS`. It multiplies trace and decay. Some firewalls have more HP.
- Skills work in duels: Quiet Boot, Cold Trail, Phantom and Thick Shell now affect decay and firewall swaps.
  From Layer 02, firewall Data matches in duels build shield. Armour Piercer halves that and Citadel stops it.
- Citadel turns Harden into a half-strength Scan (was a full Scan).
- One firewall turn can add at most 40 decay (`DUEL.maxDecayPerTurn`). Without it, lucky cascades killed from zero.
- The hint avoids matches the device would punish when a safe one exists.
- Save format unchanged. A fight saved mid-breach before this update still resumes.

**Loss targets, decided by Hamish:** almost never on nodes 1-2, about 25% at the Blast Door, about 50% on a first boss attempt.

**Bot results** (casual bot: sees three random legal matches, takes the best): nodes 1-2 0%, Blast Door about 21% (66 runs),
Sentinel about 41% (183), Guardian about 39% (89). A bot that always takes its best match lost about 15% of boss runs.
Bots are a guide, not players. Bosses may need another nudge after human play.

`tests/ux_smoke.py` used a random board and failed about 1 run in 20, because a lucky first match can win Bunker PC outright. It now uses a fixed board. The one-turn win itself is still in the game, same odds as before.

**Not tested:** real people, a real phone, NGX on (gold tiles make matches easier).

## Phase 3: SITE 7's voice (branch `voice-phase-3`, built on phase 2)

Base game, no NGX. No rules, balance, rewards or save format changed.

**Built and browser-tested** (`python3 tests/voice_smoke.py`)
- The line under the board is a three-line shell log: your match as a command with its result, then the firewall's reply.
- SITE 7 speaks at most once a turn, in amber, in the log and in the help line beside BACK. It talks more as danger rises.
  The normal help stays up for turn one and returns when you leave the fight.
- Every line is in `CONFIG.SITE7` in `index.html`. Keep each under 46 characters so it fits a 320px phone; the test checks.
  Claude drafted them. Hamish to rewrite any that are off.
- Results show real Unix exit codes: 0 won, 137 killed, 130 quit. Losing a duel now says SIGNAL LOST, not TRACE DETECTED.
- Terminal hum: two tones drift out of tune as trace or decay climbs, with a whine and a modem shriek at 75%.
  Generated in code, no audio files. Switch in Settings (`hum` in `codered_ux_v1`, on by default). Mute stops it too.

`tests/layer04_smoke.py` failed about 1 run in 13 because of the Mirror behaviour below. It now retries a skipped fight.

**Not tested:** anyone listening to it. The hum's level and tuning were measured, not heard. Also no real phone or screen reader.

## Phase 4: Data commands (branch `data-phase-4`, built on phase 3)

Base game, no NGX. Save format, node difficulty and rewards are unchanged.

**Built and browser-tested** (`python3 tests/data_smoke.py`)
- Three commands in the button row above the board. They cost no turn and spend Data matched in this fight.
  Banked Data is never touched. Unspent Data is banked as before, so spending lowers the payout and the Data record.
- PING (10): shows the next three firewall moves. Beats the Intercom's lie. No use in duels, where the swap is already lit, so it refuses and does not charge.
- KILL (40, then +20 each use in that fight): cancels the next firewall move or swap.
- FLUSH (20): tap a row to reroll it. Never a free match, always leaves a legal match there. Zero-days, gold and sealed cells stay.
- Prices are in `CONFIG.COMMANDS`. SITE 7 has lines for each. The turn counter moved up beside the node name to make room.
- A reload keeps what was bought and spent. Fights saved before this update still resume.

**Bot results** (casual bot, phase 2 skill builds; the second bot also uses KILL above half danger):

| | Runs each | No commands | With KILL |
|---|---|---|---|
| Blast Door | 144 | 22% lost | 16% lost |
| Sentinel | about 80 | 52% lost | 32% lost |
| Guardian | 74 | 45% lost | 32% lost |

The bots never used PING or FLUSH, so their worth is untested. With fewer skills (s3m2, s4m3) bosses beat the bot 60-70% of the time. That was also true in phase 2.

**Not tested:** real people, a real phone, NGX on.

## Phase 5: the bribe (branch `bribe-phase-5`, built on phase 4)

Base game, no NGX. This is the first thing that spends banked Data.

**Built and browser-tested** (`python3 tests/bribe_smoke.py`)
- Device screen: BRIBE FIREWALL arms it, then the breach button reads PAY n DATA + BREACH. Nothing is charged until that press.
- A bribed firewall adds a third less trace and decay all fight (`CONFIG.BRIBE.gain`). The NEXT box shows the lower number.
  The flat +10 and +8 penalties from Camera and Radar are not reduced.
- Price by layer: 100, 120, 150, 180. Exit gates and bosses double. Every earlier bribe on that device adds the full price again.
- No refunds. A bribed win still captures the device and pays out, but sets no personal record and earns no mastery bonus.
- Receipts are saved for good in a new optional `bribes` field. Saves without it load unchanged. Older builds drop the field.
- SITE 7 raises the receipts in every second idle remark and every second result, and on the device screen.
- Tall device and result cards now cut off below the header instead of scrolling behind its text.

**Bot results** (casual bot, 36-66 runs each, so give or take about 8 points):

| | No bribe | Bribe | Bribe and KILL |
|---|---|---|---|
| Blast Door | 21% lost | 11% | 12% |
| Sentinel | 53% lost | 19% | 33% |
| Guardian | 65% lost | 39% | 28% |

**Not tested:** real people, a real phone, NGX on, a signed-in Portrait account.

## Phase 6: Infection (branch `infection-phase-6`, built on phase 5)

Base game, no NGX. Cosmetic only. No rules, balance, rewards or save format changed.

**Built and browser-tested** (`python3 tests/infection_smoke.py`)
- Each trace or decay loss adds a level, up to 3. Any win clears it all, including replays and bribed wins. Quitting does nothing.
- Every level: pixel rot up the screen edges, a red status line on the home screen, and SITE 7 takes every second help line in the menus.
  Level 2 swaps one letter for a digit in the map and device titles. Level 3 swaps three and adds a slow tear down the screen.
- Hidden during fights. Button labels, numbers, the board and the CODE_RED: TROJAN wordmark never change. Screen readers get clean titles.
- Stored in its own slot, `codered_infection_v1`, never in the save. Settings are in `CONFIG.INFECTION`.
- CRT OFF and LOW EFFECTS hide the pixels. Reduced motion stops the tear.

**Not tested:** real people, a real phone, a real screen reader.

## Phase 7: the Bunker map (branch `map-phase-7`, built on phase 6)

Base game, no NGX. Layer 01 only. Layers 02-04 still use the old map.

**Built and browser-tested** (`python3 tests/map_smoke.py`)
- Layer 01 is a wireframe floor plan. Cables run round walls, under a tank and desks, and over the inner bunker on a raised tray.
- It opens zoomed in. FIT MAP shows the whole floor.
- Picking a device runs the upload along the cable with the camera on it, up to 1.7 seconds. A tap skips it.
  NEXT NODE on the result screen takes the same trip. Reduced motion and LOW EFFECTS skip it.
- The puzzle: a bulkhead shuts off Radar and Blast Door. An amber cable leads from it to the Radio Desk, which opens it.
  West route is Printer, Old Terminal. East route is Camera, Intercom. Either one reaches the Radio Desk.
- The shortest way to Layer 02 is now 6 devices. It was 5.
- NEXT NODE picks the open device nearest the exit, so the unused route stays optional.
- Old saves keep every captured and open device. Checked against all 68 positions the old map allowed.
- All 25 positions the new map allows were checked. None gets stuck.

**How to add a layer:** everything is in `CONFIG.LAYERS["01"]`, under `edges`, `gates` and `map`. Another layer needs its own data
there and nothing else. The line work is a code-drawn placeholder. Hamish's drawings can replace it.

**Speed:** a full redraw took 11 ms and the upload run held about 60 frames a second with the CPU slowed 4 times. That is a desktop browser, not a phone.

**Not tested:** real people, a real phone, NGX on, bot loss rates on the new route (no fight numbers changed).

## Phase 8: the Suburb (branch `suburb-phase-8`, built on phase 7)

Base game, no NGX. Layers 03 and 04 still use the old map and plain cards.

**Built and browser-tested** (`python3 tests/map_smoke.py`, which now covers both layers)
- Layer 02 is a wireframe block: house, garage, granny flat, shed, clothesline, back lane.
- The puzzle: the roller door is next to the Payphone and shut. The motor is the Garage Door device, reached through the house
  (Smart Fridge or Game Console, then Family PC). Taking it opens the way under the car to the back yard.
  After that Doorbell or Router, either one, leads to the Cable Box.
- Shortest way to Layer 03 is now 6 devices. It was 5.
- The roller door is two links behind one gate, so `gates` now takes `edges` (a list). Each gate names its own SITE 7 lines in `voice`.
- Device and result cards on mapped layers have a window onto that device's room, drawn from the map.
  The Bunker's is a hatch, the Suburb's a house roofline (`frame` in the map data). Results hide it on screens under 720px tall.
- Old saves keep every captured and open device (68 old positions checked). All 29 new positions checked, none gets stuck.

**Tried and cut:** the same scene faintly behind fights and results. Too faint to see on the fight, messy behind the header.
The fight screen looks the same on every layer for now. The board already uses all the room.

**Not tested:** real people, a real phone, NGX on, bot loss rates on the new route (no fight numbers changed).

## Decisions
- Banked Data buys bribes (Hamish, 1 January 2027).
- Mirror (Layer 04, r2): a stealth or zero-day five-match dodging its copying is a deliberate reward, and SITE 7 reacts (Hamish, 1 January 2027).
- 1987 on the boot screen is deliberate (Hamish, 1 January 2027). SITE 7 refers to it and never explains it.

## Known problems, not fixed yet
- Portrait sync sends the current banked Data. It could only go up until now. The code comment says the server keeps the
  highest number, but the card sent alongside holds the current one. Check on a signed-in account before merging.
- At 320px wide, a long progress line on the home screen wraps into the rail below it. Not caused by phase 6.
- A lucky first match can win a fight outright. Measured at the Blast Door: 5 of 80 first turns, all 150 HP gone.

## Planned order
1. Layer 03: wireframe map, its own window frame, lift puzzle
2. Layer 04: wireframe map, its own window frame, containment doors puzzle
3. ROOT mode (NGX candidate)

## Open questions for Hamish
- Should a bribed win really skip records and mastery? Built that way, easy to change.
- Do the Bunker and Suburb maps feel right on a phone?
- Should the fight screen change per layer, and how, without shrinking the board?
