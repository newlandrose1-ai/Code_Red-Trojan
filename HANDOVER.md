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

## Known problems, not fixed yet
- Data cannot be spent on anything.
- All eight Layer 01 nodes share the same HP and firewall queue.
- Most Stealth and Fortress skills do nothing in duels, and both bosses are duels.
- Citadel turns Harden into Scan, which adds trace, so it may be a downgrade.
- Random legal moves win nearly every Layer 01 fight.

## Planned order
1. Bite: distinct Layer 01 nodes, difficulty, duel skills
2. Voice: shell log, exit codes, CRT hum
3. Data commands
4. Infection after a loss, then ROOT mode (NGX candidate)

## Open questions for Hamish
- How often should a decent first-time player lose?
- The boot screen says 1987 and CODE_RED is set in 1998. Deliberate?
