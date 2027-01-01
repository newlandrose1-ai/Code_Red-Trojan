# CODE_RED: TROJAN

Mobile-first portrait match-3 with a CRT terminal look. **The whole game is in `index.html`** (about 500 KB). `src/App.tsx` is an empty shell, so do not build there. Search `index.html` for the function you need; do not read it whole.

## Before any deploy
As of 1 January 2027, `resolveNgxOwnership()` here is a development stub and is not connected to Portrait. The live build at coderedtrojan.thefineline.io has the real check and records sync. Bring that code back into this repo before deploying from it.

## Commands
```
npm install
npm run lint         # typecheck
npm run build        # into dist/
python3 tests/ux_smoke.py   # browser test of dist/, needs Python Playwright
```
In a Claude cloud session, `pip install playwright` in a venv, then run the test with `CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium`.

## Rules
- Read UX-OVERHAUL.md before changing screens or navigation.
- The save key is `codered_save_v1`. Do not break existing saves.
- The base game stays free and complete. With NGX off, it must be unchanged.
- Keep the portrait CRT look, tile symbols and colours.

## Working with Hamish
- Plain language, Australian English. Explain what changed, why, and how to test it.
- Work in small phases that each end in something testable. Say what was built, what was tested and what is only planned.
- Ask before deleting or rewriting working code or art, adding a dependency or cost, deploying, or touching payments, player data or keys.
- The art is Hamish's own. Do not replace or regenerate it.
- Work on a branch and let Hamish merge.
