# The terminal version: handover

A fresh start on CODE_RED: TROJAN, at `/terminal.html`. Endless match-3 inside a CRT, with menus made of generated code.
Branch `terminal-1`, built from `main`. Nothing is merged and the live game is unchanged.

## Built and tested
- **Menus.** Three blocks of made-up code in three languages, new every time. The word in green is the button, and the whole block is tappable.
- **Board.** 7 by 9, full width, with the original tile art and a shine laid over it. Swipe, tap two tiles, or use the arrow keys.
- **Special tiles.** Four in a row makes a line blaster, a cross or L makes a bomb, five in a row makes ROOT. Swap two together for bigger blasts.
- **65,536 levels**, 0x0000 to 0xFFFF. Each is worked out from its number, so it is the same for everyone. Goals: purge a colour, decrypt cells, unlock chains.
  A bot plays each level seven times when it loads, and its middle result sets the move count. Every tenth level is hard, the one after it is easy.
- **Losing** costs nothing. No lives, no timers, nothing to buy. After two losses on a level, one free +5 moves.
- **The glass.** Curve, scanlines, glow and colour split. Phones without WebGL get the flat picture. Touches are corrected for the curve.
- **Sound.** All generated in the browser. Chains climb a scale.
- SHAKE: OFF, or the phone's reduced motion setting, turns off shake, wobble and most particles.

Run `node tests/trojan_engine.mjs` (rules, and 262 levels from across the range) and `python3 tests/trojan_smoke.py` (plays in a browser after `npm run build`).

## Not tested
A real phone: speed, touch feel, heat, vibration. The sounds by ear. How hard it feels to a person. Only 262 levels were played by the bot, not all 65,536.

## The files, in `src/trojan/`
`engine.js` rules and levels. `codegen.js` menu code. `main.js` screens, touch and animation. `crt.js` the glass. `sfx.js` sounds. `tiles.js` tile art copied from `index.html`.

## Decisions
- No skills and no code library (Hamish, 1 January 2027).
- The tilt maze is a later idea, not now (Hamish, 1 January 2027).

## Open questions for Hamish
- NGX: people may have bought it for the original game. What do they get here? Decide before this replaces anything.
- Does old progress count for anything in the new version?
- Should the original stay playable somewhere after a swap?
- The seven older branches and the parked `mainframe-phase-9` are not part of this. Keep or drop?
