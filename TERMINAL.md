# The terminal version: handover

A fresh start on CODE_RED: TROJAN, at `/terminal.html`. Match-3 inside a CRT, 100 levels a run, then prestige, with menus made of generated code.
Live since 1 January 2027 at https://coderedtrojan.thefineline.io/terminal, linked from thefineline.io/games. The original game stays at the root address.
Fortify is live. Slow phone work and prestige went live the same day.

## Built and tested
- **Menus.** Three blocks of made-up code in three languages, new every time. The word in green is the button, and the whole block is tappable.
- **Board.** 7 by 9, full width, with the original flat tile art, gaps and thin bowed frame. Locked tiles wear a red wireframe cage. Swipe, tap two tiles, or use the arrow keys.
- **Special tiles.** Four in a row makes a line blaster, a cross or L makes a bomb, five in a row makes ROOT. Swap two together for bigger blasts.
- **Levels.** 100 in a run (see prestige below), cut from a strip of 65,536. Each is worked out from its number, so it is the same for everyone. Goals: purge a colour, decrypt cells, unlock chains.
  A bot plays each level seven times when it loads, and its middle result sets the move count. Every tenth level is hard, the one after it is easy.
- **Losing** costs nothing. No lives, no timers, nothing to buy. After two losses on a level, one free +5 moves.
- **The glass.** Curve, scanlines, glow and colour split. The menus get the full effect. The board gets a much lighter one so the tiles stay crisp (`fx.calm` in `main.js`). Phones without WebGL get the flat picture. Touches are corrected for the curve.
- **Sound.** All generated in the browser. See "Analogue" below.
- SHAKE: OFF, or the phone's reduced motion setting, turns off shake, wobble and most particles.

Run `node tests/trojan_engine.mjs` (rules, and 262 levels from across the range) and `python3 tests/trojan_smoke.py` (plays in a browser after `npm run build`).

## The map and the gold ladder (NGX), built and tested
- **Map.** LEVELS is one long path you drag or fling. It climbs from level 1 to the PRESTIGE block above level 100.
- **Ladder.** A gold ladder runs up the right side with ten rungs a run, one every ten main levels. The first rung is open as soon as you own NGX, and sits on the main menu until you climb it. Every other rung opens when you beat the main level beside it and the rung below. Main levels you have already beaten count.
- **Gold levels.** A score to reach in 10 to 16 moves, and about three in four have a second job too. Gold monitor case, gold screen edge, gold code running behind the board.
- **Gold tiles.** Same rules as the original: wild only in the swap that moves it, beside two real tiles of one colour, two on the board at most, 5% of new tiles. Each level also starts with one. The matched tiles turn gold, hold for most of a second, then shatter.
- **Who gets in.** Portrait decides, as in the original. No other way in. Without NGX the ladder shows dimmed and locked, and tapping it explains NGX. Owners can switch it off in SYSTEM, which hides it.
- **The free game** is level for level the same as before. Gold tiles never appear in it.
- Five in a row still makes ROOT, but ROOT is now a white `#` tile, because it had been borrowing the gold tile's art.

Run `python3 tests/trojan_gold.py` for this part. It uses a fake Portrait.

## Fortify (branch `terminal-4-fortify`), built and tested
- **Resume.** The level in progress is saved after every move, in its own slot (`codered_terminal_run_v1`). The menu offers RESUME. A spent move stays spent, and a win counts even if the game is closed mid-explosion.
- **Save codes.** SYSTEM, then SAVE CODE. Progress as text to copy or load. Loading only ever adds. It never unlocks NGX: Portrait alone decides that.
- **Graphics recovery.** If the phone takes the graphics away, the flat picture takes over until they come back.
- **Every level played.** A bot played all 73,728 levels (`tests/trojan_sweep.mjs`, about 25 minutes). It found 50 that could open with no move to make, because locks went on after the check. Fixed.
- **13 levels eased** with a quarter more moves, including 40. The bot had been losing them more than nine times in ten.
- **Levels locked.** `tests/trojan_lock.mjs` fails if any level changes. Only remake the lock if Hamish agrees to change levels.
- Decision (Hamish, 1 January 2027): feature freeze. Fix, test, tune and ship.

Run `python3 tests/trojan_save.py` and `node tests/trojan_lock.mjs` for this part.

## 100 levels and prestige (branch `terminal-6-prestige`), built and tested
- **A run is 100 levels.** Beat 100 and PRESTIGE appears on the win screen, the menu and the top of the map. It is the player's choice when to take it.
- **Prestige** goes back to level 1 with the next 100 boards. Score and ratings are kept. Earlier runs cannot be replayed.
- **How it shows.** Chevrons on the menu, map and in play: one each up to five, then five and the number. The screen also changes colour: green, plasma orange, paper white, radar, olive, then round again. Gold stays NGX only and red stays locks only.
- **Gold ladder.** Ten fresh rungs every run, the first one open. Rungs skipped in earlier runs stay open to owners: a gold button at the bottom of the map leads to them (Hamish, 1 January 2027).
- **Underneath**, level numbers keep counting (prestige 1, level 27 is number 127), so old saves and save codes carry over. Number 0, the old first level, is no longer used.
- **Difficulty**, bot win rate for levels 1 to 50 / 51 to 100: first run 74% / 70%, prestige 1 68% / 68%, prestige 2 66% / 62%, then flat.

Run `python3 tests/trojan_prestige.py` for this part.

## Slow phones (branch `terminal-5-speed`), built and tested on a simulated phone only
- Tiles and the gold background are drawn once and reused. The next level is worked out while the player is thinking. Still screens draw half as often.
- The game times its own frames. Too slow, and it steps down: softer picture, lighter glass, flat picture with painted scanlines, lowest detail. It remembers for a week (`codered_terminal_speed_v1`).
- If stepping down does not help (battery saver), it goes back to the full picture.

Run `python3 tests/trojan_speed.py` for this part.

## Analogue: an overheated projector (branch `terminal-8-projector`), live
Hamish, 1 January 2027: less sherbet and candy, more software and analogue. A first go with a pained voice went live the same day and was wrong: it should be a machine, an overheated projector. No voices.
- **Sound.** Fan, motor, film clattering through the gate, belt squeal, lamp pops, hot metal ticking, all through worn tape. No tunes or scales.
- A small match is one frame clunking through. Each chain link loads the motor harder until the belt slips. Winning winds down and cools. Losing snaps the film and the loose end slaps round the reel.
- It idles quietly all the time. As moves run out the fan speeds up, the film rattles and the metal ticks. Sound stops when the app is hidden.
- After big chains and losses the log grumbles: "// do not cover the vents".
- **Picture.** No bounces, confetti or twinkles. Tiles land hard, slip for a frame, and switch off into a bright line. New ones open from a line. Big chains make the picture flinch.
- In play the glass fades all colour by 20% (`calm*.2` in `crt.js`). The tile art itself is untouched.
- SHAKE: OFF also turns off the lamp drift, tearing and flinching.

Run `python3 tests/trojan_sound.py` for the sounds.

## Search
Open to search engines since 1 January 2027, at Hamish's word. Title, description and canonical address are in the head of `terminal.html`.
The picture shown when the link is shared is `public/trojan-share.png`, a real screenshot of level 8 beside the title. Replace it with another 1200 by 630 picture under a new file name, because socials remember the old one.

## Checked by hand
A real NGX account works on the live page (Hamish, 1 January 2027).

## Not tested
Speed on a real slow phone.
A real phone: speed, touch feel, heat, vibration. The sounds by ear. How hard it feels to a person.

## The files, in `src/trojan/`
`engine.js` rules and levels. `codegen.js` menu code. `main.js` screens, touch and animation. `crt.js` the glass. `sfx.js` sounds. `tiles.js` tile art copied from `index.html`.

## Decisions
- No skills and no code library (Hamish, 1 January 2027).
- The tilt maze is a later idea, not now (Hamish, 1 January 2027).

- The board looks like the original, with only a light screen effect over it. Locks are red wireframe (Hamish, 1 January 2027).
- NGX owners get the gold ladder, the first rung opens at purchase, and the rest wait on main levels (Hamish, 1 January 2027). This is an exception to "everything in NGX unlocks at purchase".

- 100 levels, then prestige back to level 1 with something visible to show it (Hamish, 1 January 2027). This replaces the endless path.

## Open questions for Hamish
- NGX wording on thefineline.io may need to mention that rungs after the first open as you play.
- Does old progress count for anything in the new version?
- Should the original stay playable somewhere after a swap?
- The seven older branches and the parked `mainframe-phase-9` are not part of this. Keep or drop?

## Fun audit tune-ups (2 January 2027, inside the freeze)
- Chain 6 reads CORE DUMP; SEGFAULT now only means a loss.
- First time each special is built in a session, one log line says what it does (`teach` in main.js). Nothing saved.
- Chains of 4+ without a blast freeze 36-52 ms (the projector skips). Off with SHAKE off.
- Win screen adds "// rating up" when a replay beats the old rating.
- "> warning: last move" at one move left.
- Not changed: level data (lock test), haptics still follow SOUND (open for Hamish), tile effects.
