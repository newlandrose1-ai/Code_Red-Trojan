# CODE_RED: TROJAN — Player Experience Overhaul

Review branch: `player-experience-overhaul`. Retains the existing portrait CRT visual identity, match-3 rules, original tile symbols and colours, node rewards, skill effects, and NGX entitlement logic.

| Screen | Changes |
| --- | --- |
| Boot | Recognisable title and optional intro replay; configurable first-run intro, motion and fullscreen. |
| Hero | Explicit Meshnet, Skills, Vault and Customise commands alongside the original gestures; progress, virus level, local-save feedback and recoverable-breach entry. |
| Meshnet | Fit, zoom, next-node focus, recommended-node outline, status glyphs, layer navigation, independent layer pan/zoom during the session, lock explanations and captured-node replay. |
| Node | Individual device schematics for all 16 nodes, first-clear/replay labels, readable threat and reward information, clearer initiation. |
| Breach | Readable 6×6 board, tap/swipe/keyboard controls, move telegraphs, hint outlines, tile guide, human-readable combat log and optional diagnostics. CRT effects react to pressure without obscuring the board. |
| Results | Distinct win/trace/disconnect language, rewards, new routes, unlocked archive access, retry and clear return action. |
| Skills | Named branches, costs, prerequisites/status, mastery information, virus evolution preview and refund confirmation. |
| Vault | Category counts, search, unlocked filter, next-unlock context and truthful clipboard success/failure feedback. |
| Customise | Live virus and terminal accents, named selections and tile preview that makes clear the game palette is unchanged. |
| Settings | Persistent audio, CRT, intro, fullscreen, hints, reduced motion and low-effects preferences; responsive layout and more explicit navigation. |

## Save and performance
- Existing profile format remains compatible. Stable in-progress turns are checkpointed separately in **sessionStorage**; a reload in the same tab can recover the last completed turn. Closing the tab may lose that checkpoint. Disconnect confirmation explicitly warns that unbanked breach rewards are abandoned.
- Checkpoint is cleared before reward settlement and validated against current profile progress to prevent duplicate first-clear payouts from stale checkpoints.
- Skip unnecessary off-screen map/skill/archive redraws during profile saves. Low-effects mode suppresses decorative animations and CRT layers. This reduces unnecessary effects; device-specific frame-rate gains are not claimed without profiling real devices.

## Verify locally
```sh
npm install
npm run build
npm run lint
python -m pip install playwright
python -m playwright install chromium
python tests/ux_smoke.py
```
Optional `CHROMIUM_EXECUTABLE` for an existing Chromium, `CODE_RED_ROOT` to select a static build, and `CODE_RED_SCREENSHOTS` to persist screenshots. The test uses a temporary loopback server, a fresh browser profile and blocks non-local requests. It exercises a real match, checkpoint restoration, graceful exit, then controlled progression fixtures for first-clear/replay rewards and archive/skills/layer navigation. Fixtures are not evidence of playing all levels to completion. Real-device, browser-specific clipboard/fullscreen and full-campaign balance playtesting remain release-check tasks.
