# Personal records and optional mastery

This additive milestone is part of the Layer 03 expansion review branch.

- All 24 devices now track clears, fastest turn count, lowest finishing pressure (trace or duel decay as a percentage), largest player combo chain, largest player match and best pre-bonus Data. Independent best values can come from different runs.
- Node dossiers show the selected node's goal and record. The Vault's Records shortcut opens the personal log with layer selection, search and recorded-only filtering. Results announce new records and mastered nodes receive a diamond marker on the Meshnet map.
- Eight Mainframe mastery goals give a fixed one-time 12 Data award; replaying a previously captured node can earn its unclaimed mastery reward, but never repeats SP/snippet first-clear rewards or the mastery bonus. Trace-outs and disconnects do not create personal records or award mastery. Neither records nor mastery block campaign progression.
- Existing v1 saves acquire an empty optional record map. Existing Layer 03 checkpoints from the first preview remain eligible if the underlying profile is unchanged. New checkpoints preserve live match/chain metrics. Banked progress and existing skills/NGX stay intact.

| Node | Optional goal |
|---|---|
| Reception Terminal | Win in 12 turns or fewer |
| Access Controller | Personally clear both matrix markers and win |
| Mail Archive | Personally release both quarantine markers and win |
| Accounting Server | Win with 30% trace or less |
| Records Vault | Earn two shards in a winning breach |
| Security Console | Win with 40% decay or less |
| Backup Array | Personally release all three defense markers and win |
| Mainframe Sentinel | Defeat all three phases in 16 turns or fewer |

The fail-safe release of a deadlocked quarantine is not credited as a personally cleared marker. Data bonuses are awarded once and are not multiplied by Packet Boost. The best-Data record excludes the bonus.

## Verification

Run `npm run build`, `npm run lint`, `python tests/ux_smoke.py`, `python tests/layer03_smoke.py` and `python tests/mastery_smoke.py` with installed Playwright Chromium. The new fixture smoke validates first-clear and replay mastery awards, no duplicate rewards, failed-run behavior, persisted personal bests, Vault search, layer filters and compact mobile rendering. Layer 03's real swap test verifies match/chain metrics and checkpoint restoration.

Real-player difficulty and performance remain review gates before wider release.
