// Checks the match rules and a spread of levels. Run: node tests/trojan_engine.mjs
import assert from "node:assert/strict";
import { Game, makeLevel, N, W, ROOT, LAST_LEVEL, rng } from "../src/trojan/engine.js";
const sane = (g, tag) => {
  for (let i = 0; i < N; i++) assert.equal(Boolean(g.cells[i]), Boolean(g.mask[i]), tag + " hole or gap at " + i);
  assert.equal(new Set(g.cells.filter(Boolean).map(t => t.id)).size, g.cells.filter(Boolean).length, tag + " duplicate tile");
  assert.equal(g.groups().length, 0, tag + " match left behind");
};
const plain = { mask: Array(N).fill(1), enc: Array(N).fill(0), locks: [], colours: 4, goals: [{ type: "collect", c: 0, n: 999 }], moves: 50 };
const board = rows => { const g = new Game(plain, 1); rows.join("").split("").forEach((ch, i) => { g.cells[i] = g.tile(ch === "R" ? ROOT : +ch); }); return g; };
const quiet = ["0101010", "2323232", "0101010", "2323232", "0101010", "2323232", "0101010", "2323232", "0101010"];
const put = (g, map) => { for (const [i, c, sp] of map) g.cells[i] = g.tile(c, sp || 0); return g; };
// 3, 4, 5 and crossed matches make the right thing
let g = put(board(quiet), [[0, 3], [1, 3], [2, 0], [9, 3]]); let s = g.play(9, 2); assert.equal(s[0].cleared.length, 3); assert.equal(s[0].made.length, 0); sane(g, "three");
g = put(board(quiet), [[0, 3], [1, 3], [2, 0], [3, 3], [9, 3]]); s = g.play(9, 2); assert.equal(s[0].made[0].tile.sp, 1); assert.equal(s[0].made[0].i, 2);
g = put(board(quiet), [[0, 3], [1, 3], [2, 0], [3, 3], [4, 3], [9, 3]]); s = g.play(9, 2); assert.equal(s[0].made[0].tile.c, ROOT);
g = put(board(quiet), [[0, 3], [1, 3], [2, 0], [9, 3], [16, 3], [3, 3], [10, 2]]); g.cells[9] = g.tile(3); g.cells[2] = g.tile(0); g.cells[16] = g.tile(3); g.cells[23] = g.tile(3);
g = put(board(quiet), [[0, 3], [1, 3], [2, 1], [3, 3], [9, 3], [16, 3], [10, 0]]); s = g.play(3, 2); assert.equal(s[0].made[0].tile.sp, 3);
// bad swaps do nothing
g = board(quiet); const before = g.cells.map(t => t.id).join(); assert.equal(g.play(0, 1), null); assert.equal(g.play(0, 8), null); assert.equal(g.cells.map(t => t.id).join(), before); assert.equal(g.moves, 50);
// specials
g = put(board(quiet), [[21, 0, 1], [22, 2, 2]]); s = g.play(21, 22); assert.equal(s[0].cleared.length, 7 + 8);
g = put(board(quiet), [[24, 0, 3], [25, 2, 3]]); s = g.play(24, 25); assert.ok(s[0].cleared.length >= 20);
g = put(board(quiet), [[24, ROOT]]); const ones = g.cells.filter(t => t.c === g.cells[25].c).length; s = g.play(24, 25); assert.equal(s[0].cleared.length, ones + 1);
g = put(board(quiet), [[24, ROOT], [25, ROOT]]); s = g.play(24, 25); assert.equal(s[0].cleared.length, N); sane(g, "wipe");
// locks hold once
g = put(board(quiet), [[0, 3], [1, 3], [2, 0], [9, 3]]); g.cells[0].lock = 1; assert.equal(g.canSwap(0, 7), false); s = g.play(9, 2); assert.deepEqual(s[0].unlocked, [0]); assert.equal(s[0].cleared.length, 2);

// Levels: same number, same level. Sample the whole range, plus the first 120 in full.
const list = [...Array(+process.env.FIRST || 120).keys()].map(i => i + 1), r = rng(42);
while (list.length < (+process.env.LEVELS || 260)) list.push(1 + Math.floor(r() * (LAST_LEVEL - 1)));
list.push(0, LAST_LEVEL);
const wins = {}, times = [], fail = [], movesSeen = [];
for (const n of list) {
  const t0 = performance.now(), L = makeLevel(n); times.push(performance.now() - t0);
  assert.ok(L.mask.reduce((a, b) => a + b, 0) >= 45, n); assert.ok(L.goals.length && L.goals.every(x => x.n > 0), "empty goal " + n); movesSeen.push(L.moves);
  let w = 0; const tries = 10;
  for (let k = 0; k < tries; k++) {
    const game = new Game(L, n * 31 + k * 977 + 5); sane(game, "deal " + n);
    while (!game.won && game.moves) { const m = game.best(6); assert.ok(m, "stuck " + n); assert.ok(game.play(...m)); sane(game, "level " + n); }
    if (game.won) { w++; game.flush(); sane(game, "flush " + n); assert.equal(game.moves, 0); }
  }
  const band = n < 9 ? "0-8" : L.hard ? "hard" : n % 10 === 1 ? "breather" : n < 100 ? "9-99" : "100+";
  (wins[band] ||= []).push(w / tries); if (!w) fail.push(n);
}
const avg = a => a.reduce((x, y) => x + y, 0) / a.length;
console.log("levels", list.length, "bot win rate", Object.fromEntries(Object.entries(wins).map(([k, v]) => [k, +avg(v).toFixed(2)])));
console.log("moves", Math.min(...movesSeen), "to", Math.max(...movesSeen), "| never won by bot in 10 tries:", fail.join() || "none");
times.sort((a, b) => a - b); console.log("make ms median", times[times.length >> 1].toFixed(0), "worst", times.at(-1).toFixed(0));
assert.ok(fail.length <= list.length * 0.01, "too many levels the bot never wins");
console.log("trojan_engine PASS");
