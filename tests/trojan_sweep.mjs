// The long check: makes and bot-plays every level. Takes many minutes, so it is run by hand, not on GitHub.
// Run a slice:  node tests/trojan_sweep.mjs <part> <parts> <out.json>
import { writeFileSync } from "node:fs";
import { createHash } from "node:crypto";
import { Game, makeLevel, GOLD_BASE, LAST_GOLD, LAST_LEVEL } from "../src/trojan/engine.js";
const [part = 0, parts = 1, out = "sweep.json"] = process.argv.slice(2), total = LAST_LEVEL + 1 + LAST_GOLD + 1;
const rate = (L, games, salt) => { let w = 0; for (let k = 0; k < games; k++) { const g = new Game(L, Math.imul(L.n + salt, 31) + k * 977); while (!g.won && g.moves) { const m = g.best(6); if (!m) return -1; g.play(...m); } if (g.won) w++; } return w; };
const low = [], bad = [], sums = { main: [0, 0], gold: [0, 0] }, hashes = {}; let slowest = 0;
for (let n = +part; n < total; n += +parts) {
  const t = performance.now(), L = makeLevel(n); slowest = Math.max(slowest, performance.now() - t);
  hashes[n] = createHash("sha1").update(JSON.stringify(L)).digest("hex").slice(0, 8);
  if (!L.goals.length || !L.goals.every(q => q.n > 0 && Number.isFinite(q.n)) || !(L.moves >= 8 && L.moves <= 60)) bad.push(n);
  const w = rate(L, 10, 5), s = sums[n >= GOLD_BASE ? "gold" : "main"]; s[0] += w; s[1] += 10;
  if (w < 0) bad.push(n); else if (w <= 1) low.push([n, rate(L, 100, 999), L.moves, L.par]); // looks hard: play it 100 more times
}
writeFileSync(out, JSON.stringify({ low, bad, sums, slowest, hashes }));
console.log("done", part, "low", low.length, "bad", bad.length);
