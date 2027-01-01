# CODE_RED: TROJAN

Mobile-first portrait match-3 with a CRT terminal look. **The whole game is in `index.html`** (about 500 KB). `src/App.tsx` is an empty shell, so do not build there. Search `index.html` for the function you need; do not read it whole.

## Before any deploy
NGX ownership comes from Portrait (`https://thefineline.io/api/entitlement`). There is no developer unlock, so do not add one back; `tests/ngx_entitlement.py` checks this with a fake server.

**Decided by Hamish, 1 January 2027:** this repo's version, with campaign layers 03 and 04, is the one that carries on. Live still runs the older interface (saved on the `live-build-2027-01-01` branch). Its help line and next-node button have been brought over.

Live is the Cloudflare Worker `codered-game-3`. Until this repo is connected to it in Cloudflare, pushing to `main` does not deploy. Once it is connected, every push to `main` goes live, so ask Hamish before merging.

Saves from the live build load here intact (`tests/live_save_and_flow.py`). Going back is not safe: the older live build ignores layers 03 and 04, so a rollback can lose progress made there.

## Commands
```
npm install
npm run lint         # typecheck
npm run build        # into dist/
python3 tests/ux_smoke.py          # browser test of dist/, needs Python Playwright
python3 tests/ngx_entitlement.py   # NGX access test, same needs
python3 tests/live_save_and_flow.py  # real live save, help line, next node
# other tests/*.py cover the layers, mutations and records
```
In a Claude cloud session, `pip install playwright` in a venv, then run the tests with `CHROMIUM_EXECUTABLE=/opt/pw-browsers/chromium`.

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
