# CODE_RED: TROJAN

Mobile-first portrait match-3 with a CRT terminal look. **The whole game is in `index.html`** (about 500 KB). `src/App.tsx` is an empty shell, so do not build there. Search `index.html` for the function you need; do not read it whole.

## Before any deploy
NGX ownership comes from Portrait (`https://thefineline.io/api/entitlement`). There is no developer unlock, so do not add one back; `tests/ngx_entitlement.py` checks this with a fake server.

**Decided by Hamish, 1 January 2027:** this version, with campaign layers 03 and 04, is the one that carries on. The older live interface is saved on the `live-build-2027-01-01` branch.

**Pushing to `main` updates the live game** at coderedtrojan.thefineline.io (Cloudflare Worker `codered-game-3`). Ask Hamish before merging to `main`, and never upload to Cloudflare by hand.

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

## Automatic checks
GitHub runs `.github/workflows/checks.yml` on every push to any branch: type check, test build, NGX access, old saves and main screens. Cloudflare does not wait for it, so push to a branch and see it pass before merging to `main`.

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

## The terminal version (branch `terminal-1`)
- A fresh start on the game at `/terminal.html`. Its code is in `src/trojan/`. Read TERMINAL.md first.
- The original game in `index.html` stays untouched until Hamish decides to swap.
- It saves to `codered_terminal_v1` and never touches `codered_save_v1`.
- NGX there is the gold ladder. Ownership comes from Portrait in `src/trojan/ngx.js`, with no other way in; `tests/trojan_gold.py` checks it.
