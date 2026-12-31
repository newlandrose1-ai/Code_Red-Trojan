# Original console identity restoration

A visual-only revision of the existing campaign expansion, based on the original pre-overhaul source and reference assets in `public/assets/aistudio/`.

- Restore the black phosphor terminal, horizontal rails and centered H-field, stepped corner contacts, glowing double-line console chrome, stronger scanlines and original colored pixel tiles.
- Introduce **Trojan Raster**, an original narrow fixed-grid display face, used for title bars, commands, counters and key terminal headers. Critical dense labels and prose retain the original platform monospace for readability. The font is embedded; no external font or asset request.
- Apply consistent rectangular chrome to hero commands, Meshnet, breach meters, node and result cards, skill tree, Vault/records, customisation and settings. Match the original curved CRT board frame.
- CRT low/off, reduced motion, low effects, touch targets, all panels and campaign flows remain intact. No game logic, balancing, HTML structure or saves changed.

The font can be regenerated with `python design/build_console_raster.py /tmp/trojan-raster.woff` using fontTools; its base64 WOFF is embedded in the style block.

## Verification

Verified identical non-CSS HTML (including both inline JavaScript blocks) against the prior review commit. Production build and TypeScript lint pass. Rendered and compared original, previous and revised game at 390×844; verified compact and desktop layouts in the existing UX, Layer 03 and mastery browser smoke suites, including checkpoint restore and reward/replay behavior. Real hardware tuning remains a playtest task.

No mutation, Layer 04 or other feature expansion is included in this visual-only pass.
