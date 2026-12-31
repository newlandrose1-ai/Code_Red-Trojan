# Mutation system — progression expansion

The original four-node skill trees and existing master benefits remain intact.
On reaching Layer 03, owning a branch's master unlocks its two mutation cards.
Each costs 3 SP; purchase and equip are separate. Equipping a mutation equips
its associated master (clearly labelled if switching paths). Only one mutation
is active at a time, and respec refunds all base-skill and mutation investment.

| Master | Mutation | Effect | Trigger |
|---|---|---|---|
| Phantom | Ghost Buffer | Reduce pressure by up to 18 (requires ≥10 trace/decay) | Manual |
| Phantom | Null Signal | Cancel next uncancelled, undelayed enemy move or duel swap | Manual |
| Swarm | Chain Relay | +3 payload charge on first player cascade; normal auto-fire | Automatic |
| Swarm | Overclock | +3 charge, capped at one short of auto-fire | Manual |
| Citadel | Phase Anchor | Remove one quarantine marker, then matrix, or up to 12 shield | Manual |
| Citadel | Last Stand | Survive one lethal trace/decay check at 80% of capacity | Automatic |

One activation per breach. Manual actions cannot be used during an animation,
when there is no relevant effect, or when already spent. They cost no turn
and are saved in the stable-turn checkpoint immediately; invalid attempts do not
consume them. Phase Anchor does not count toward match-cleared marker mastery.
Automatic effects occur only in player cascade / lethal-check code respectively.

The slot is disclosed on the selected branch, pre-breach dossier, battle HUD,
and hero silhouette. Signatures use simple raster-compatible geometric marks;
cosmetic selection and NGX remain independent. Older v1 saves are migrated
additively. Older checkpoints lacking mutation data resume unchanged if no
mutation is equipped. Loadout changes invalidate stale checkpoints; ownership,
active master and equipped mutation are validated on load. Respec refunds
the exact paid cost, including unequipped owned mutations.

Verification: run `npm run build`, `npm run lint`, and
`tests/mutations_smoke.py` with the same Playwright setup used by existing
UX, Layer 03 and mastery smoke tests. The new suite uses fixture profiles,
controlled pressure, actual player match resolution and opponent duel turns.
No real player saves or production data are used. Full game balance and
real-phone performance still require human playtesting.
