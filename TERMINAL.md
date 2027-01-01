# The terminal version: handover

A fresh start on CODE_RED: TROJAN, at `/terminal.html`. Endless match-3 inside a CRT, with menus made of generated code.
Branch `terminal-3-clean-board`, built on `terminal-2-gold`. Nothing is merged and the live game is unchanged.

## Built and tested
- **Menus.** Three blocks of made-up code in three languages, new every time. The word in green is the button, and the whole block is tappable.
- **Board.** 7 by 9, full width, with the original flat tile art, gaps and thin bowed frame. Locked tiles wear a red wireframe cage. Swipe, tap two tiles, or use the arrow keys.
- **Special tiles.** Four in a row makes a line blaster, a cross or L makes a bomb, five in a row makes ROOT. Swap two together for bigger blasts.
- **65,536 levels**, 0x0000 to 0xFFFF. Each is worked out from its number, so it is the same for everyone. Goals: purge a colour, decrypt cells, unlock chains.
  A bot plays each level seven times when it loads, and its middle result sets the move count. Every tenth level is hard, the one after it is easy.
- **Losing** costs nothing. No lives, no timers, nothing to buy. After two losses on a level, one free +5 moves.
- **The glass.** Curve, scanlines, glow and colour split. The menus get the full effect. The board gets a much lighter one so the tiles stay crisp (`fx.calm` in `main.js`). Phones without WebGL get the flat picture. Touches are corrected for the curve.
- **Sound.** All generated in the browser. Chains climb a scale.
- SHAKE: OFF, or the phone's reduced motion setting, turns off shake, wobble and most particles.

Run `node tests/trojan_engine.mjs` (rules, and 262 levels from across the range) and `python3 tests/trojan_smoke.py` (plays in a browser after `npm run build`).

## The map and the gold ladder (NGX), built and tested
- **Map.** LEVELS is one long path you drag or fling. It climbs from 0x0000 at the bottom.
- **Ladder.** A gold ladder runs up the right side with a level every eight main levels, 8,192 in all. The first rung is open as soon as you own NGX, and sits on the main menu until you climb it. Every other rung opens when you beat the main level beside it and the rung below. Main levels you have already beaten count.
- **Gold levels.** A score to reach in 10 to 16 moves, and about three in four have a second job too. Gold monitor case, gold screen edge, gold code running behind the board.
- **Gold tiles.** Same rules as the original: wild only in the swap that moves it, beside two real tiles of one colour, two on the board at most, 5% of new tiles. Each level also starts with one. The matched tiles turn gold, hold for most of a second, then shatter.
- **Who gets in.** Portrait decides, as in the original. No other way in. Without NGX the ladder shows dimmed and locked, and tapping it explains NGX. Owners can switch it off in SYSTEM, which hides it.
- **The free game** is level for level the same as before. Gold tiles never appear in it.
- Five in a row still makes ROOT, but ROOT is now a white `#` tile, because it had been borrowing the gold tile's art.

Run `python3 tests/trojan_gold.py` for this part. It uses a fake Portrait.

## Not tested
The real Portrait answering this page. That needs the page on thefineline.io or one of its subdomains.
A real phone: speed, touch feel, heat, vibration. The sounds by ear. How hard it feels to a person. Only 262 levels were played by the bot, not all 65,536.

## The files, in `src/trojan/`
`engine.js` rules and levels. `codegen.js` menu code. `main.js` screens, touch and animation. `crt.js` the glass. `sfx.js` sounds. `tiles.js` tile art copied from `index.html`.

## Decisions
- No skills and no code library (Hamish, 1 January 2027).
- The tilt maze is a later idea, not now (Hamish, 1 January 2027).

- The board looks like the original, with only a light screen effect over it. Locks are red wireframe (Hamish, 1 January 2027).
- NGX owners get the gold ladder, the first rung opens at purchase, and the rest wait on main levels (Hamish, 1 January 2027). This is an exception to "everything in NGX unlocks at purchase".

## Open questions for Hamish
- NGX wording on thefineline.io may need to mention that rungs after the first open as you play.
- Does old progress count for anything in the new version?
- Should the original stay playable somewhere after a swap?
- The seven older branches and the parked `mainframe-phase-9` are not part of this. Keep or drop?
