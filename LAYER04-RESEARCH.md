# Layer 04 — Research Facility

The Research Facility follows the Corporate Mainframe and unlocks from the
existing Sentinel capture, including old saves that already cleared Sentinel.
Eight devices, two branching paths to the Guardian, eight fictional archive
fragments and eight one-time +16 Data mastery objectives. Prior captures and
records are preserved. The same CRT typography, square controls, 6×6 tile
identities, palettes and navigation remain.

## Rules

- **Volatile memory:** U marks are normal, swappable cells on odd turns.
  On even turns U× marks refuse direct swaps from either side. A player match
  on or orthogonally beside either state permanently stabilises the cell.
  A failsafe opens the volatile cells for that turn if the seal removes all
  legal moves. It never grants stabilisation or mastery credit.
- **Mirror:** after a completed player turn the primary match of its first
  wave determines the next telegraphed standard firewall response:
  Exploit → Harden, Payload → Trace Spike, otherwise Scan. Existing master
  modifiers, delays, move cancellations and queue-advance powerups retain
  priority. The HUD announces the response before the following player move.
- **Experimental Guardian:** HP 306, phase gates 204 and 102.
  Specimen (volatile), Containment (matrix + volatile), Experiment (matrix,
  quarantine and volatile). Each phase replaces the markings; pressure is
  unchanged by phase transitions. Normal opponent match rules and existing
  mutation abilities apply.
- Phase Anchor may release one currently sealed volatile marker if no fixed
  quarantine remains, but never grants match-cleared mastery credit.
- **Lattice** is an optional new geometric virus skin on first Guardian clear,
  independent of NGX and mutation equipment. Replays do not repeat first-clear
  SP, mastery bonuses, lore rewards or cosmetic unlocks.

The archive and mastery totals are derived from all configured layers, so
adding content no longer assumes there are only eight objectives or archive
fragments. Eight additional benign educational snippets extend the pool.
Older v1 campaign state and pre-L04 in-progress checkpoints migrate without
reset when no Research device has been captured.

## Verification

Build/lint, four prior regression suites, Research browser suite. The Research
suite uses prior-capture fixtures, actual player matches, actual opponent
turns, checkpoint reload, controlled boss damage to each gate, reward replay
and responsive layout checks. A separate seeded boss bot uses real game swaps
with animation timers shortened. These fixtures do not establish population
win rates or real-device performance.
