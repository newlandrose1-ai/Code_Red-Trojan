// Checks the match rules and a spread of levels. Run: node tests/trojan_engine.mjs
import assert from "node:assert/strict";
import { Game, makeLevel, N, W, ROOT, GOLD, GOLD_BASE, LAST_GOLD, LAST_LEVEL, rng } from "../src/trojan/engine.js";
import { writeCode, readCode, mergeSave } from "../src/trojan/savecode.js";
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

// Gold: wild only in the swap that moves it, and only beside two real tiles of one colour.
g = put(board(quiet), [[0, 3], [1, 3], [2, GOLD], [9, 0]]); assert.equal(g.groups().length, 0, "gold must not match by sitting still");
g = put(board(quiet), [[0, 3], [1, 3], [2, 1], [9, GOLD]]); assert.ok(g.legal(9, 2)); g.goals = [{ type: "collect", c: 3, n: 9, left: 9 }]; s = g.play(9, 2);
assert.deepEqual([...new Set(s[0].gold)].sort(), [0, 1, 2]); assert.equal(s[0].cleared.length, 3); assert.ok(g.goals[0].left <= 6, "gold counts as the colour it matched"); sane(g, "gold");
g = put(board(quiet), [[0, 3], [1, 3], [2, 1], [3, 3], [9, GOLD]]); s = g.play(9, 2); assert.equal(s[0].made[0].tile.sp, 1); assert.equal(s[0].made[0].tile.c, 3);
g = put(board(quiet), [[0, 3], [1, GOLD], [2, 1], [9, GOLD]]); assert.ok(!g.legal(9, 2), "two gold and one colour is not a match");
g = put(board(quiet), [[24, ROOT], [25, GOLD]]); s = g.play(24, 25); assert.ok(s[0].cleared.length > 10); sane(g, "root and gold");

// Put a level down at any point and it comes back the same.
for (const n of [0, 7, 40, 333, GOLD_BASE + 2, GOLD_BASE + 30]) {
  const L = makeLevel(n), a = new Game(L, n + 1);
  while (!a.won && a.moves) { a.play(...a.best(6)); const d = JSON.parse(JSON.stringify(a.pack())), b = Game.unpack(L, d, 9); assert.ok(b, "would not resume " + n); assert.deepEqual(b.pack(), d); assert.equal(b.won, a.won); }
  const d = a.pack(); assert.equal(Game.unpack(L, { ...d, is: "old" }, 1), null); assert.equal(Game.unpack(L, { ...d, moves: 999 }, 1), null); assert.equal(Game.unpack(L, { ...d, cells: d.cells.slice(1) }, 1), null);
}
// Locks must never leave an opening board with nothing to do. These levels did, before it was fixed.
for (const n of [125, 2572, 8718, 19240, 34746, 47790, 58541]) for (let k = 0; k < 400; k++) assert.ok(new Game(makeLevel(n), Math.imul(n + (k % 2 ? 999 : 5), 31) + k * 977).anyMove(), "stuck at the start " + n);
// Save codes come back the same at every size, and any single wrong letter is refused.
for (const [top, gold] of [[0, 0], [1, 0], [7, 1], [300, 20], [LAST_LEVEL, LAST_GOLD + 1]]) {
  const sv = { top, gold, score: top * 1234567, stars: {}, goldStars: {} }; for (let i = 0; i <= top; i++) if (i % 5) sv.stars[i] = 1 + i % 3; for (let i = 0; i < gold; i++) sv.goldStars[i] = 1 + i % 3;
  const code = writeCode(sv); assert.deepEqual(readCode(code), sv);
  if (code.length < 500) for (let i = 0; i < code.length - 1; i++) { const c = code[i] === "A" ? "B" : "A", x = readCode(code.slice(0, i) + c + code.slice(i + 1)); assert.equal(x, null, "accepted a damaged code"); }
  const mine = { top: 50, gold: 2, score: 1, stars: { 3: 3 }, goldStars: {} }; mergeSave(mine, readCode(code)); assert.ok(mine.top >= 50 && mine.gold >= 2 && mine.stars[3] === 3);
}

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
// Gold levels: harder than the normal hard ones, never impossible, and never more than two gold tiles.
const goldLose = [], goldMoves = []; let goldUsed = 0, goldGames = 0; wins.gold = [];
for (const k of [...Array(60).keys(), LAST_GOLD, ...Array.from({ length: 40 }, () => Math.floor(r() * LAST_GOLD))]) {
  const t0 = performance.now(), L = makeLevel(GOLD_BASE + k); times.push(performance.now() - t0); goldMoves.push(L.moves); let w = 0;
  assert.ok(L.gold && L.goals[0].type === "score" && L.goals.every(x => x.n > 0 && Number.isFinite(x.n)), "gold goals " + k);
  for (let t = 0; t < 20; t++) {
    const game = new Game(L, k * 31 + t * 977 + 5); sane(game, "gold deal " + k); goldGames++;
    while (!game.won && game.moves) {
      for (const st of game.play(...game.best(6))) if (st.gold?.length) goldUsed++;
      sane(game, "gold " + k); assert.ok(game.cells.filter(t => t?.c === GOLD).length <= 2, "too much gold");
    }
    if (game.won) { w++; game.flush(); sane(game, "gold flush " + k); }
  }
  wins.gold.push(w / 20); if (!w) goldLose.push(k);
}
assert.ok(list.every(n => !makeLevel(n).gold), "gold leaked into normal levels");
const avg = a => a.reduce((x, y) => x + y, 0) / a.length;
console.log("levels", list.length, "bot win rate", Object.fromEntries(Object.entries(wins).map(([k, v]) => [k, +avg(v).toFixed(2)])));
console.log("moves", Math.min(...movesSeen), "to", Math.max(...movesSeen), "| never won by bot in 10 tries:", fail.join() || "none");
times.sort((a, b) => a - b); console.log("make ms median", times[times.length >> 1].toFixed(0), "worst", times.at(-1).toFixed(0));
console.log("gold: moves", Math.min(...goldMoves), "to", Math.max(...goldMoves), "| gold matches a game", (goldUsed / goldGames).toFixed(1), "| never won in 20:", goldLose.join() || "none", "| lowest", Math.min(...wins.gold));
assert.ok(Math.min(...wins.gold) >= 0.1, "a gold level is a wall, and rungs cannot be skipped");
assert.ok(fail.length <= list.length * 0.01, "too many levels the bot never wins");
console.log("trojan_engine PASS");
