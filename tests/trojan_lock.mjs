// The level lock. Every level is worked out from its number, so a careless change could reshuffle them all.
//   node tests/trojan_lock.mjs            checks the first 2,048 levels, 256 gold ones and a spread. Runs on GitHub.
//   node tests/trojan_lock.mjs all 0 3    checks every third block of 256 (use 0, 1 and 2 for the lot)
//   node tests/trojan_lock.mjs write      makes the lock again. ONLY when Hamish has agreed to change the levels.
import { readFileSync, writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { Game, makeLevel, LAST_LEVEL, LAST_GOLD } from "../src/trojan/engine.js";
const file = new URL("./trojan_levels.lock.json", import.meta.url), SIZE = 256, blocks = (LAST_LEVEL + LAST_GOLD + 2) / SIZE;
const [mode = "quick", part = 0, parts = 1] = process.argv.slice(2);
const mark = b => { const h = createHash("sha1"); for (let n = b * SIZE; n < (b + 1) * SIZE; n++) { const L = makeLevel(n); h.update(JSON.stringify(L)); for (let k = 0; k < 20; k++) if (!new Game(L, n * 131 + k * 7907).anyMove()) throw Error("stuck at the start: level " + n); } return h.digest("hex").slice(0, 10); };
if (mode === "write") { const out = {}; for (let b = +part; b < blocks; b += +parts) out[b] = mark(b); writeFileSync(parts > 1 ? process.argv[5] : file, JSON.stringify(out, null, 1)); console.log("wrote", Object.keys(out).length); }
else {
  const want = JSON.parse(readFileSync(file)), list = mode === "all" ? Array.from({ length: blocks }, (_, i) => i).filter(i => i % +parts === +part) : [0, 1, 2, 3, 4, 5, 6, 7, 100, 200, 255, 256];
  if (Object.keys(want).length !== blocks) throw Error("the lock is incomplete");
  const moved = list.filter(b => mark(b) !== want[b]); if (moved.length) throw Error("levels have changed in blocks of 256: " + moved.join(", "));
  console.log("trojan_lock PASS,", list.length * SIZE, "levels unchanged");
}
