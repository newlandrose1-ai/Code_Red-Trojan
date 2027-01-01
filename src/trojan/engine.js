// The match engine and the level maker. No screen code in here, so it can be tested on its own.
export const W = 7, H = 9, N = W * H, ROOT = 5, GOLD = 6, LAST_LEVEL = 0xffff;
// Gold levels (NGX) sit beside the main path, one for every eight levels. Their numbers start after the last normal level.
export const GOLD_BASE = 0x10000, GOLD_EVERY = 8, LAST_GOLD = (LAST_LEVEL + 1) / GOLD_EVERY - 1;
export const SP = { NONE: 0, ROW: 1, COL: 2, BOMB: 3 };

// Small seeded random numbers: the same seed always gives the same run.
export function rng(seed) {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
const row = i => (i / W) | 0, col = i => i % W;
export const near = (a, b) => Math.abs(row(a) - row(b)) + Math.abs(col(a) - col(b)) === 1;

// ---------- One board ----------
export class Game {
  // level: {mask, enc, locks, colours, goals, moves}. mask is 1 where a tile can sit.
  constructor(level, seed) {
    this.level = level;
    this.rand = rng(seed);
    this.nextId = 1;
    this.mask = level.mask;
    this.enc = level.enc.slice();
    this.moves = level.moves;
    this.score = 0;
    this.goals = level.goals.map(g => ({ ...g, left: g.n }));
    this.cells = new Array(N).fill(null);
    this.deal();
    for (const i of level.locks) if (this.cells[i]) this.cells[i].lock = 1;
    if (!this.anyMove()) this.shuffle(); // the locks can take away the only move the deal left
  }
  tile(c, sp = 0) { return { id: this.nextId++, c, sp, lock: 0 }; }
  // Gold tiles only turn up in gold levels: a 5% chance per new tile, two on the board at most, as in the original game.
  newColour() {
    if (this.level.gold && this.rand() < 0.05 && this.cells.filter(t => t && t.c === GOLD).length < 2) return GOLD;
    return this.randomColour();
  }
  randomColour() { return (this.rand() * this.level.colours) | 0; }
  get won() { return this.goals.every(g => g.left <= 0); }

  // Fill an empty board with no ready-made matches and at least one move.
  deal() {
    for (let tries = 0; tries < 200; tries++) {
      for (let i = 0; i < N; i++) {
        if (!this.mask[i]) continue;
        let c, guard = 0;
        do { c = this.randomColour(); } while (guard++ < 20 && this.wouldMatch(i, c));
        this.cells[i] = this.tile(c);
      }
      if (this.level.gold) { let i; do { i = (this.rand() * N) | 0; } while (!this.mask[i] || this.level.locks.includes(i)); this.cells[i] = this.tile(GOLD); }
      if (!this.groups().length && this.anyMove()) return;
    }
  }
  wouldMatch(i, c) {
    const same = (j, ok) => ok && this.cells[j] && this.cells[j].c === c;
    return (same(i - 1, col(i) > 0) && same(i - 2, col(i) > 1)) || (same(i - W, row(i) > 0) && same(i - 2 * W, row(i) > 1));
  }

  // Every run of three or more, joined up where runs cross.
  // moved: the two cells just swapped. A gold tile is wild only there, and needs two real tiles of the colour with it.
  groups(moved = []) {
    const runs = [], cells = this.cells;
    const wild = moved.filter(i => cells[i]?.c === GOLD);
    const scan = (start, step, len, dir) => {
      let from = 0;
      for (let k = 1; k <= len; k++) {
        const a = cells[start + from * step], b = k < len ? cells[start + k * step] : null;
        if (a && b && a.c === b.c && a.c < ROOT) continue;
        if (a && a.c < ROOT && k - from >= 3) runs.push({ dir, c: a.c, at: Array.from({ length: k - from }, (_, q) => start + (from + q) * step) });
        from = k;
      }
    };
    for (let r = 0; r < H; r++) scan(r * W, 1, W, "h");
    for (let c = 0; c < W; c++) scan(c, W, H, "v");
    for (const i of wild) for (let c = 0; c < ROOT; c++) for (const dir of ["h", "v"]) {
      const at = this.span(i, c, dir, wild);
      if (!this.counts(at, c)) continue;
      for (let k = runs.length - 1; k >= 0; k--) if (runs[k].dir === dir && runs[k].at.every(q => at.includes(q))) runs.splice(k, 1);
      if (!runs.some(q => q.dir === dir && q.c === c && at.every(x => q.at.includes(x)))) runs.push({ dir, c, at });
    }
    const out = [];
    for (const run of runs) {
      const hits = out.filter(g => g.c === run.c && run.at.some(i => g.at.has(i)));
      const g = { c: run.c, at: new Set(run.at), runs: [run] };
      for (const h of hits) { h.at.forEach(i => g.at.add(i)); g.runs.push(...h.runs); out.splice(out.indexOf(h), 1); }
      out.push(g);
    }
    return out;
  }

  // The unbroken line of colour c through cell i. Cells listed in wild count as any colour.
  span(i, c, dir, wild) {
    const step = dir === "h" ? 1 : W, back = dir === "h" ? col(i) : row(i), on = (dir === "h" ? W : H) - 1 - back, at = [i];
    const fits = j => this.cells[j] && (this.cells[j].c === c || wild.includes(j));
    for (let k = 1; k <= back && fits(i - k * step); k++) at.unshift(i - k * step);
    for (let k = 1; k <= on && fits(i + k * step); k++) at.push(i + k * step);
    return at;
  }
  counts(at, c) { return at.length >= 3 && at.filter(j => this.cells[j].c === c).length >= 2; }
  // The matches a swap involving gold would make, as [cells, colour].
  goldLines(a, b) {
    const wild = [a, b].filter(i => this.cells[i].c === GOLD), out = [];
    for (const i of wild) for (let c = 0; c < ROOT; c++) for (const dir of ["h", "v"]) { const at = this.span(i, c, dir, wild); if (this.counts(at, c)) out.push([at, c]); }
    return out;
  }

  // Does either end of this swap line up three? Only looks at the lines through the two cells.
  lineAt(i) {
    const t = this.cells[i];
    if (!t || t.c >= ROOT) return 0;
    const count = (step, ok) => { let n = 0; for (let j = i + step, k = 1; ok(k) && this.cells[j] && this.cells[j].c === t.c; j += step, k++) n++; return n; };
    const h = 1 + count(-1, k => col(i) - k >= 0) + count(1, k => col(i) + k < W);
    const v = 1 + count(-W, k => row(i) - k >= 0) + count(W, k => row(i) + k < H);
    return (h >= 3 ? h : 0) + (v >= 3 ? v : 0);
  }
  canSwap(a, b) {
    const A = this.cells[a], B = this.cells[b];
    return Boolean(A && B && near(a, b) && !A.lock && !B.lock);
  }
  isCombo(A, B) { return A.c === ROOT || B.c === ROOT || (A.sp && B.sp); }
  flip(a, b) { [this.cells[a], this.cells[b]] = [this.cells[b], this.cells[a]]; }
  legal(a, b) {
    if (!this.canSwap(a, b)) return false;
    if (this.isCombo(this.cells[a], this.cells[b])) return true;
    this.flip(a, b);
    const gold = this.cells[a].c === GOLD || this.cells[b].c === GOLD;
    const ok = this.lineAt(a) || this.lineAt(b) || (gold && this.goldLines(a, b).length);
    this.flip(a, b);
    return Boolean(ok);
  }
  *swaps() {
    for (let i = 0; i < N; i++) {
      if (!this.cells[i]) continue;
      if (col(i) < W - 1 && this.cells[i + 1]) yield [i, i + 1];
      if (row(i) < H - 1 && this.cells[i + W]) yield [i, i + W];
    }
  }
  anyMove() { for (const [a, b] of this.swaps()) if (this.legal(a, b)) return true; return false; }

  // How good a swap looks at a glance. Used by the hint and by the bot that sets the move count.
  value(a, b) {
    if (!this.canSwap(a, b)) return 0;
    const A = this.cells[a], B = this.cells[b];
    if (this.isCombo(A, B)) return 60 + (A.c === ROOT ? 20 : 0) + (B.c === ROOT ? 20 : 0);
    const wants = c => this.goals.some(g => g.type === "collect" && g.c === c && g.left > 0);
    const needs = type => this.goals.some(g => g.type === type && g.left > 0);
    this.flip(a, b);
    let v = 0;
    for (const i of [a, b]) {
      const n = this.lineAt(i);
      if (!n) continue;
      const c = this.cells[i].c;
      v += n * 3 + (n >= 5 ? 20 : n === 4 ? 9 : 0) + (wants(c) ? n * 3 : 0) + row(i) * 0.15;
      for (const [step, lim] of [[1, () => col(i)], [W, () => row(i)]]) {
        const cells = [i];
        for (let j = i - step, k = lim(); k > 0 && this.cells[j]?.c === c; j -= step, k--) cells.push(j);
        for (let j = i + step, k = (step === 1 ? W : H) - 1 - lim(); k > 0 && this.cells[j]?.c === c; j += step, k--) cells.push(j);
        if (cells.length < 3) continue;
        for (const j of cells) {
          if (this.cells[j].sp) v += 10;
          if (this.enc[j] && needs("decrypt")) v += 6;
          if (this.cells[j].lock && needs("unlock")) v += 7;
        }
      }
    }
    if (A.c === GOLD || B.c === GOLD) for (const [at, c] of this.goldLines(a, b)) {
      v += at.length * 3 + 4 + (wants(c) ? at.length * 3 : 0);
      for (const j of at) { if (this.cells[j].sp) v += 10; if (this.enc[j] && needs("decrypt")) v += 6; if (this.cells[j].lock && needs("unlock")) v += 7; }
    }
    this.flip(a, b);
    return v;
  }
  best(jitter = 0) {
    let top = null, score = 0;
    for (const [a, b] of this.swaps()) {
      let v = this.value(a, b);
      if (v) v += this.rand() * jitter;
      if (v > score) { score = v; top = [a, b]; }
    }
    return top;
  }

  // Make a move. Returns null if it is not legal, or the list of steps for the screen to act out.
  play(a, b) {
    if (this.moves <= 0 || !this.legal(a, b)) return null;
    this.moves--;
    const A = this.cells[a], B = this.cells[b];
    this.flip(a, b);
    const first = this.isCombo(A, B) ? this.combo(a, b, A, B) : null;
    return this.settle(first, [a, b]);
  }

  // Two special tiles swapped together, or anything swapped with ROOT.
  combo(a, b, A, B) {
    const hit = new Set([a, b]), blasts = [];
    const all = f => { for (let i = 0; i < N; i++) if (this.cells[i] && f(this.cells[i], i)) hit.add(i); };
    if (A.c === ROOT && B.c === ROOT) { all(() => true); blasts.push({ kind: "wipe", i: b }); }
    else if (A.c === ROOT || B.c === ROOT) {
      const other = A.c === ROOT ? B : A, at = A.c === ROOT ? b : a; let colour = other.c;
      if (other.sp) all((t, i) => { if (t.c !== other.c) return false; if (!t.sp) t.sp = other.sp === SP.BOMB ? SP.BOMB : (i % 2 ? SP.ROW : SP.COL); return true; });
      else {
        if (other.c === GOLD) { const n = [0, 0, 0, 0, 0]; for (const t of this.cells) if (t && t.c < ROOT) n[t.c]++; colour = n.indexOf(Math.max(...n)); }
        all(t => t.c === colour);
      }
      blasts.push({ kind: "root", i: at, c: colour });
      A.spent = A.c === ROOT; B.spent = B.c === ROOT;
    } else {
      const bombs = (A.sp === SP.BOMB) + (B.sp === SP.BOMB), r = row(b), c = col(b);
      if (bombs === 2) { all((t, i) => Math.abs(row(i) - r) <= 2 && Math.abs(col(i) - c) <= 2); blasts.push({ kind: "bomb", i: b, size: 2 }); }
      else {
        const wide = bombs ? 1 : 0;
        all((t, i) => Math.abs(row(i) - r) <= wide || Math.abs(col(i) - c) <= wide);
        for (let d = -wide; d <= wide; d++) {
          if (r + d >= 0 && r + d < H) blasts.push({ kind: "row", i: (r + d) * W + c });
          if (c + d >= 0 && c + d < W) blasts.push({ kind: "col", i: r * W + c + d });
        }
      }
      A.spent = B.spent = true;
    }
    return { hit, blasts };
  }

  settle(first, swapped = []) {
    const steps = [];
    let chain = 0;
    for (;;) {
      const groups = first ? [] : this.groups(swapped);
      if (!first && !groups.length) break;
      chain++;
      const hit = first ? first.hit : new Set(), blasts = first ? first.blasts : [], made = [], gold = [], as = new Map();
      for (const g of groups) {
        g.at.forEach(i => hit.add(i));
        const wild = [...g.at].filter(i => this.cells[i].c === GOLD);
        if (wild.length) { gold.push(...g.at); wild.forEach(i => as.set(i, g.c)); } // gold counts as the colour it matched
        const longest = Math.max(...g.runs.map(r => r.at.length)), long = g.runs.find(r => r.at.length === longest);
        const crossed = g.runs.some(r => r.dir === "h") && g.runs.some(r => r.dir === "v");
        if (longest < 4 && !crossed) continue;
        const spots = [...g.at].filter(i => !this.cells[i].lock && !this.cells[i].sp);
        const at = swapped.find(i => spots.includes(i)) ?? spots[spots.length >> 1];
        if (at === undefined) continue;
        made.push({ i: at, tile: longest >= 5 ? this.tile(ROOT) : this.tile(g.c, crossed ? SP.BOMB : long.dir === "h" ? SP.ROW : SP.COL) });
      }
      steps.push(this.clear(hit, blasts, made, chain, as, gold));
      first = null; swapped = [];
    }
    if (!this.won && !this.anyMove()) steps.push(this.shuffle());
    return steps;
  }

  // Remove tiles, setting off any specials they hold, then drop and refill.
  clear(hit, blasts, made, chain, as, gold) {
    const queue = [...hit], seen = new Set(hit), cleared = [], unlocked = [], decrypted = [], counted = [0, 0, 0, 0, 0];
    const add = i => { if (this.cells[i] && !seen.has(i)) { seen.add(i); queue.push(i); } };
    for (let q = 0; q < queue.length; q++) {
      const i = queue[q], t = this.cells[i], r = row(i), c = col(i);
      if (!t) continue;
      if (this.enc[i]) { this.enc[i]--; decrypted.push(i); this.count("decrypt", 1); }
      if (t.lock) { t.lock = 0; unlocked.push(i); this.count("unlock", 1); continue; }
      cleared.push({ i, tile: t }); const is = as.get(i) ?? t.c; if (is < ROOT) counted[is]++;
      this.count("collect", 1, as.get(i) ?? t.c);
      if (t.spent) continue;
      if (t.sp === SP.ROW) { blasts.push({ kind: "row", i }); for (let k = 0; k < W; k++) add(r * W + k); }
      else if (t.sp === SP.COL) { blasts.push({ kind: "col", i }); for (let k = 0; k < H; k++) add(k * W + c); }
      else if (t.sp === SP.BOMB) { blasts.push({ kind: "bomb", i, size: 1 }); for (let y = Math.max(0, r - 1); y <= Math.min(H - 1, r + 1); y++) for (let x = Math.max(0, c - 1); x <= Math.min(W - 1, c + 1); x++) add(y * W + x); }
      else if (t.c === ROOT && !blasts.some(b => b.kind === "wipe")) {
        const n = new Array(5).fill(0);
        this.cells.forEach((x, j) => { if (x && x.c < ROOT && !seen.has(j)) n[x.c]++; });
        const pick = n.indexOf(Math.max(...n));
        blasts.push({ kind: "root", i, c: pick });
        this.cells.forEach((x, j) => { if (x && x.c === pick) add(j); });
      }
    }
    for (const { i } of cleared) this.cells[i] = null;
    for (const m of made) if (!this.cells[m.i]) this.cells[m.i] = m.tile; else m.failed = true;
    const points = cleared.length * 16 * chain + blasts.length * 64 + made.length * 32;
    this.score += points;
    for (const g of this.goals) if (g.type === "score") g.left = Math.max(0, g.n - this.score);
    return { gold: [...new Set(gold)], counted, chain, cleared, unlocked, decrypted, blasts, made: made.filter(m => !m.failed), points, ...this.fall() };
  }
  count(type, n, c) { for (const g of this.goals) if (g.type === type && (type !== "collect" || g.c === c)) g.left = Math.max(0, g.left - n); }
  fall() {
    const falls = [], spawns = [];
    for (let c = 0; c < W; c++) {
      const open = [];
      for (let r = H - 1; r >= 0; r--) if (this.mask[r * W + c]) open.push(r * W + c);
      let put = 0;
      for (const i of open) { const t = this.cells[i]; if (!t) continue; if (open[put] !== i) { this.cells[open[put]] = t; this.cells[i] = null; falls.push({ id: t.id, to: open[put] }); } put++; }
      for (let up = 1; put < open.length; put++, up++) { const t = this.tile(this.newColour()); this.cells[open[put]] = t; spawns.push({ tile: t, to: open[put], up }); }
    }
    return { falls, spawns };
  }
  // The board as plain data, so a level can be put down and picked up again.
  pack() {
    return { n: this.level.n, is: levelMark(this.level), moves: this.moves, score: this.score, enc: this.enc.slice(), left: this.goals.map(g => g.left), cells: this.cells.map(t => (t ? [t.c, t.sp, t.lock] : 0)) };
  }
  // Gives back the game, or null if the data is damaged or the level has changed since.
  static unpack(level, d, seed) {
    const whole = (v, most) => Number.isInteger(v) && v >= 0 && v <= most;
    if (!d || d.is !== levelMark(level) || !whole(d.moves, level.moves) || !whole(d.score, 1e12)) return null;
    if (![d.enc, d.cells, d.left].every(Array.isArray) || d.cells.length !== N || d.enc.length !== N || d.left.length !== level.goals.length) return null;
    if (!d.enc.every((v, i) => whole(v, level.enc[i])) || !d.left.every((v, i) => whole(v, level.goals[i].n))) return null;
    if (!d.cells.every((t, i) => (level.mask[i] ? Array.isArray(t) && whole(t[0], GOLD) && (t[0] < level.colours || t[0] === ROOT || (t[0] === GOLD && level.gold)) && whole(t[1], 3) && whole(t[2], 1) : t === 0))) return null;
    const g = new Game(level, seed);
    g.moves = d.moves; g.score = d.score; g.enc = d.enc.slice(); g.goals.forEach((q, i) => { q.left = d.left[i]; });
    g.cells = d.cells.map(t => { if (!t) return null; const x = g.tile(t[0], t[1]); x.lock = t[2]; return x; });
    return g.groups().length || (!g.won && g.moves && !g.anyMove()) ? null : g;
  }
  // No moves left on the board: stir the plain tiles until there are.
  shuffle() {
    const at = []; this.cells.forEach((t, i) => { if (t && !t.lock && !t.sp && t.c !== ROOT) at.push(i); });
    for (let tries = 0; tries < 300; tries++) {
      for (let k = at.length - 1; k > 0; k--) this.flip(at[k], at[(this.rand() * (k + 1)) | 0]);
      if (!this.groups().length && this.anyMove()) break;
      if (tries > 150) for (const i of at) if (this.cells[i].c !== GOLD) this.cells[i].c = this.randomColour();
    }
    return { shuffle: true, cells: this.cells.slice() };
  }
  // The level is won: every spare move becomes a line blaster, then they all go off.
  flush() {
    const armed = [], ids = [], plain = [];
    this.cells.forEach((t, i) => { if (t && !t.lock && !t.sp && t.c < ROOT) plain.push(i); });
    while (this.moves > 0 && plain.length && armed.length < 18) {
      const i = plain.splice((this.rand() * plain.length) | 0, 1)[0];
      this.cells[i].sp = this.rand() < 0.2 ? SP.BOMB : this.rand() < 0.5 ? SP.ROW : SP.COL;
      armed.push(i); ids.push(this.cells[i].id); this.moves--; this.score += 128;
    }
    this.moves = 0;
    const live = []; this.cells.forEach((t, i) => { if (t && (t.sp || t.c === ROOT)) live.push(i); });
    if (!live.length) return { armed, ids, steps: [] };
    return { armed, ids, steps: this.settle({ hit: new Set(live), blasts: [] }).filter(s => !s.shuffle) };
  }
}

const levelMark = L => [L.moves, L.colours, ...L.goals.map(g => g.type + (g.c ?? "") + g.n)].join("/");

// ---------- Levels ----------
// Board shapes. Each returns true where there is a hole.
const SHAPES = [
  () => false, () => false,
  (r, c) => (r === 0 || r === H - 1) && (c === 0 || c === W - 1),
  (r, c) => Math.min(r, H - 1 - r) + Math.min(c, W - 1 - c) < 2,
  (r, c) => r === 4 && (c === 3),
  (r, c) => r >= 3 && r <= 5 && c === 3,
  (r, c) => r === 4 && (c === 0 || c === W - 1 || c === 3),
  (r, c) => (r === 2 || r === 6) && (c === 1 || c === 5),
  (r, c) => r >= 3 && r <= 5 && (c === 0 || c === W - 1),
  (r, c) => r < 2 && c === 3,
  (r, c) => r > 6 && (c < 1 || c > 5),
  (r, c) => c === 3 && (r === 1 || r === 4 || r === 7),
];
const PATTERNS = [
  (r, c) => r >= 6, (r, c) => c === 0 || c === W - 1, (r, c) => (r + c) % 2 === 0, (r, c) => r >= 3 && r <= 5 && c >= 2 && c <= 4,
  (r, c) => r === c + 1 || r === W - c, (r, c) => r % 3 === 1, (r, c) => Math.abs(r - 4) + Math.abs(c - 3) === 3, (r, c) => r >= 2 && r <= 6 && c >= 1 && c <= 5 && (r === 2 || r === 6 || c === 1 || c === 5),
];
// The bot lost these more than nine times in ten across 100 games, so they get a quarter more moves.
const TOO_HARD = new Set([40, 2330, 22536, 32590, 34410, 37178, 42240, 53048, 56220, 58704, 59865, 62900, 64719]);
const made = new Map();

// Level n is always the same level, for everyone. Nothing is stored: it is worked out from the number.
export function makeLevel(n) {
  if (made.has(n)) return made.get(n);
  // Keep levels short. If the bot needs too long, ask for less and try again.
  // If it would be over in a blink, ask for more.
  const least = n < 3 ? 6 : 9;
  let level = n >= GOLD_BASE ? goldLevel(n) : draft(n, 1);
  if (level.gold) { made.set(n, level); if (made.size > 40) made.delete(made.keys().next().value); return level; }
  for (let ask = 1.35; level.par < least && ask < 6; ask *= 1.35) level = draft(n, ask);
  for (let ask = 0.75; level.par > 30 && ask > 0.2; ask *= 0.75) level = draft(n, ask);
  if (TOO_HARD.has(n)) level.moves = Math.ceil(level.moves * 1.25);
  made.set(n, level);
  if (made.size > 40) made.delete(made.keys().next().value);
  return level;
}
// A gold level: reach a score in few moves, often with a second job as well.
// The bot plays it, and the score it usually gets in that many moves becomes the target.
function goldLevel(n) {
  const k = n - GOLD_BASE, r = rng(Math.imul(n + 1, 0x85ebca6b) ^ 0x601d), pick = q => (r() * q) | 0;
  const kind = k === 0 ? 0 : pick(4), shape = k < 2 ? SHAPES[0] : SHAPES[pick(SHAPES.length)], colours = 5, a = pick(colours), pat = PATTERNS[pick(PATTERNS.length)], order = r() * 1e9;
  const mask = Array.from({ length: N }, (_, i) => shape(row(i), col(i)) ? 0 : 1), want = 10 + pick(5);
  for (let ask = 1; ; ask *= 0.8) {
    const q = rng(order), enc = new Array(N).fill(0), locks = [], goals = [];
    if (kind === 1) goals.push({ type: "collect", c: a, n: Math.round(24 * ask) });
    if (kind === 2) { for (let i = 0; i < N; i++) if (mask[i] && pat(row(i), col(i)) && q() < ask) enc[i] = 1; if (enc.some(Boolean)) goals.push({ type: "decrypt", n: enc.filter(Boolean).length }); }
    if (kind === 3) { const spots = []; for (let i = W * 2; i < N; i++) if (mask[i]) spots.push(i); while (locks.length < Math.round(9 * ask)) locks.push(spots.splice((q() * spots.length) | 0, 1)[0]); goals.push({ type: "unlock", n: locks.length }); }
    const level = { n, gold: true, hard: true, colours, mask, enc, locks, goals: [{ type: "score", n: Infinity }, ...goals], moves: 99 }, runs = [];
    for (let t = 0; t < 21; t++) {
      const g = new Game(level, Math.imul(n + 7, 7919) + t * 104729), scores = [0]; let met = 99;
      for (let used = 1; used <= 16; used++) { const m = g.best(6); if (!m) break; g.play(...m); scores[used] = g.score; if (met === 99 && g.goals.slice(1).every(x => !x.left)) met = used; }
      runs.push({ scores, met: goals.length ? met : 0 });
    }
    const mid = f => runs.map(f).sort((x, y) => x - y), jobs = mid(x => x.met)[12];
    if (jobs > 16 && ask > 0.25) continue;
    level.moves = Math.min(16, Math.max(want, jobs)); level.par = level.moves;
    level.goals[0].n = Math.max(1024, Math.round(mid(x => x.scores[level.moves] ?? 0)[goals.length ? 8 : 10] / 256) * 256);
    // You cannot skip a rung, so none may be a wall: ease the score until the bot has won at least eight of its 21.
    while (level.goals[0].n > 1024 && runs.filter(x => x.met <= level.moves && (x.scores[level.moves] ?? 0) >= level.goals[0].n).length < 8) level.goals[0].n -= 256;
    return level;
  }
}
function draft(n, ask) {
  const r = rng(Math.imul(n + 1, 0x9e3779b1) ^ 0x5c0de), pick = k => (r() * k) | 0;
  const hard = n > 0 && n % 10 === 0, rest = n > 10 && n % 10 === 1, depth = Math.min(1, n / 200);
  const colours = n < 5 || rest ? 4 : 5;
  const shape = n < 7 ? SHAPES[0] : SHAPES[pick(SHAPES.length)];
  const mask = Array.from({ length: N }, (_, i) => shape(row(i), col(i)) ? 0 : 1);
  const kinds = n < 3 ? ["collect"] : n < 6 ? ["decrypt"] : n < 9 ? ["unlock"] : [["collect"], ["decrypt"], ["unlock"], ["collect", "decrypt"], ["collect", "unlock"], ["decrypt", "unlock"]][hard ? 3 + pick(3) : pick(6)];
  const enc = new Array(N).fill(0), locks = [], goals = [], size = 0.7 + 0.5 * depth + (hard ? 0.25 : 0) + (colours === 4 ? 0.8 : 0), fewer = 1 - ask;
  if (kinds.includes("collect")) {
    const two = n > 1 && r() < 0.6, a = pick(colours), b = (a + 1 + pick(colours - 1)) % colours, each = Math.round((two ? 15 : 24) * size * (kinds.length > 1 ? 0.75 : 1) * ask);
    goals.push({ type: "collect", c: a, n: each }); if (two) goals.push({ type: "collect", c: b, n: each });
  }
  if (kinds.includes("decrypt")) {
    const pat = PATTERNS[pick(PATTERNS.length)], deep = n > 25 && r() < depth * 0.5;
    for (let i = 0; i < N; i++) if (mask[i] && pat(row(i), col(i))) if (r() >= fewer) enc[i] = deep || ask > 1 ? 2 : 1;
    goals.push({ type: "decrypt", n: enc.reduce((a, b) => a + b, 0) });
  }
  if (kinds.includes("unlock")) {
    const want = Math.round((7 + pick(5)) * size * ask), spots = []; for (let i = W * 2; i < N; i++) if (mask[i]) spots.push(i);
    while (locks.length < want && spots.length) { const i = spots.splice(pick(spots.length), 1)[0]; if (!locks.some(j => near(i, j)) || r() < 0.3) locks.push(i); }
    goals.push({ type: "unlock", n: locks.length });
  }
  const level = { n, hard, colours, mask, enc, locks, goals, moves: 99 };
  // A bot plays the level a few times. Its middle result sets how many moves you get.
  const runs = [];
  for (let k = 0; k < 7; k++) {
    const g = new Game(level, Math.imul(n + 7, 7919) + k * 104729);
    let used = 0;
    while (!g.won && used < 70) { const m = g.best(6); if (!m) break; g.play(...m); used++; }
    runs.push(g.won ? used : 70);
  }
  runs.sort((a, b) => a - b);
  level.par = runs[3];
  const slack = n < 3 ? 2 : n < 9 ? 1.6 : hard ? 1.05 : rest ? 1.5 : 1.35 - 0.17 * depth;
  level.moves = Math.max(n < 3 ? 14 : 8, Math.min(60, Math.ceil(level.par * slack)));
  return level;
}
