# CODE_RED: TROJAN — Layer 03 / Corporate Mainframe

## Scope

The first campaign expansion adds a third eight-device network, two board modifiers, a dedicated three-phase Sentinel duel, eight recoverable story records and the unlockable Prism cosmetic evolution. The original Bunker/Suburb maps and balance, tile types, NGX behavior, skills, banked profile and settings remain intact. The review branch is intentionally separate from main.

## Campaign

| Index | Node | Encounter |
|---|---|---|
| 1 | Reception Terminal | Introduction / standard |
| 2 | Access Controller | Shield matrix |
| 3 | Mail Archive | Quarantine |
| 4 | Accounting Server | Shield matrix |
| 5 | Records Vault | Quarantine |
| 6 | Security Console | Matrix duel |
| 7 | Backup Array | Combined defenses |
| 8 | Mainframe Sentinel | Three-phase duel / Prism reward |

Both branches are viable, optional nodes remain optional. Capturing the Layer 02 exit opens Layer 03. A completed legacy Layer 02 save opens the new entry when loaded. Generalised layer state and gate navigation allow later layers to be defined in configuration instead of hardcoded logic.

### Mechanics
- **Matrix (M):** while at least one marker remains, incoming damage is multiplied by 0.65 (rounded; minimum 1). A player match on or orthogonally adjacent to a marker releases it before damage resolves.
- **Quarantine (Q):** marked positions cannot be selected for a swap by player or firewall; tile gravity and naturally formed matches still work. Player matches on or adjacent to marks release them. Hints respect the same restrictions; if quarantine leaves no legal match, it is released with a visible message. Invalid swaps do not consume turns.
- **Sentinel:** 275 HP with clearly previewed health gates at 184 and 92. Damage stops at the gate until turn resolution; phase 1 matrix gives way to phase 2 quarantine, then both defenses in phase 3. All three phases use the existing duel turn system, not real-world cyber operations.
- **Records and Prism:** archive text is derived from captured nodes, so replay does not grant it twice. Capturing the Sentinel unlocks Prism as a selectable cosmetic shape independently of NGX. Existing snippet currency is preserved; eight additional safe UI/logic examples extend the pool. Unconvertible shards remain banked once the pool is full.

## Verification

Run the built game through local isolated Chromium:
```sh
npm install
npm run build
npm run lint
python -m pip install playwright
python -m playwright install chromium
python tests/ux_smoke.py
python tests/layer03_smoke.py
python tests/layer03_balance.py
```
Set `CHROMIUM_EXECUTABLE` for an existing Chromium and `CODE_RED_SCREENSHOTS` to save snapshots.

- Original 24-step UX regression passes.
- Layer 03 smoke validates actual shield and quarantine swaps, checkpoint recovery, legacy profile migration, routing, controlled phase-gate transitions, archive/evolution, replay rewards and four viewport dimensions.
- A seeded isolated balance run using actual swaps cleared the Sentinel with Stealth (11 turns), Mesh (9 turns) and Fortress (12 turns). These are illustrative runs, not a statistical win-rate or full campaign playthrough. Timers were shortened only in the balance harness.
- Review remaining: real-device performance, all-node difficulty and human playtesting. No production deployment or merge is implied by this branch.

Subsequent milestone: optional mastery challenges, branch-specific mutation traits and the Research Facility expansion after review.
