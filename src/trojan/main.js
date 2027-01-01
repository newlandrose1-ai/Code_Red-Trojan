import { Game, makeLevel, W, H, N, ROOT, SP, LAST_LEVEL } from "./engine.js";
import { codeBlocks, hexLevel } from "./codegen.js";
import { GLYPHS, COLOURS, NAMES } from "./tiles.js";
import { Tube, curve } from "./crt.js";
import { SFX, unlock, setSound } from "./sfx.js";

// ---------- Saved progress. Its own slot: the original game's save is never read or written. ----------
const KEY = "codered_terminal_v1";
const save = { v: 1, top: 0, stars: {}, score: 0, sound: true, motion: true };
try {
  const s = JSON.parse(localStorage.getItem(KEY));
  if (s?.v === 1) {
    if (Number.isInteger(s.top)) save.top = Math.max(0, Math.min(LAST_LEVEL, s.top));
    if (s.stars && typeof s.stars === "object") for (const [k, v] of Object.entries(s.stars)) if (v >= 1 && v <= 3) save.stars[k] = v | 0;
    if (s.score >= 0) save.score = s.score; save.sound = s.sound !== false; save.motion = s.motion !== false;
  }
} catch { /* first run, or storage is off */ }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { /* storage is off */ } };
setSound(save.sound);
const calmQuery = matchMedia("(prefers-reduced-motion: reduce)");
const calm = () => !save.motion || calmQuery.matches;

// ---------- Screen ----------
const $ = id => document.getElementById(id);
const glass = $("glass"), taps = $("taps"), say = t => { $("say").textContent = t; };
const flat = document.createElement("canvas"), g = flat.getContext("2d", { alpha: false });
const tube = new Tube(glass, flat);
if (!tube.ok) { flat.id = "plain"; glass.replaceWith(flat); }
const face = () => (tube.gl ? glass : flat);
const CODE = "ui-monospace, Menlo, Consolas, monospace", BIG = '"Trojan Raster", ' + CODE;
const GREEN = "#3dff9a", BONE = "#c2dccf", DIM = "#7b9488", FAINT = "#4b5d54", AMBER = "#ffb257";
let vw = 390, vh = 844, dpr = 1, now = 0, sprites = [];
const fx = { time: 0, split: 0.0012, wobble: 0, glow: 0, power: calm() ? 1 : 0, lines: 1 };
const art = GLYPHS.map(svg => { const i = new Image(); i.src = "data:image/svg+xml;utf8," + encodeURIComponent(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" ')); return i; });

const bd = { x: 0, y: 0, s: 50, z: 1 }; // board position and tile size
function fit() {
  const box = $("tube").getBoundingClientRect();
  vw = Math.round(box.width); vh = Math.round(box.height); dpr = Math.min(2, devicePixelRatio || 1);
  for (const c of [flat, glass]) { c.width = vw * dpr; c.height = vh * dpr; }
  bd.s = Math.floor(Math.min((vw - 14) / W, (vh - 214) / H));
  bd.z = Math.max(1, Math.min(1.35, (vh - bd.s * H - 8) / 214)); // the readout grows if the phone is tall
  const top = 136 * bd.z, foot = 78 * bd.z;
  bd.x = Math.round((vw - bd.s * W) / 2); bd.y = Math.round(top + Math.max(0, (vh - top - foot - bd.s * H) / 2));
  cut(); if (ui.blocks) placeBlocks(); if (scene === "dump") dump(ui.page);
}
// Tiles are drawn once per size. The art is the original; the shine is laid over the top.
function cut() {
  const px = Math.max(8, Math.round(bd.s * dpr));
  sprites = art.map((img, c) => {
    const k = document.createElement("canvas"); k.width = k.height = px; const q = k.getContext("2d");
    if (!img.complete || !img.naturalWidth) { q.fillStyle = COLOURS[c]; q.fillRect(0, 0, px, px); return k; }
    q.drawImage(img, 0, 0, px, px);
    const shine = q.createLinearGradient(0, 0, px * 0.35, px); shine.addColorStop(0, "rgba(255,255,255,.34)"); shine.addColorStop(0.42, "rgba(255,255,255,.07)"); shine.addColorStop(0.43, "rgba(255,255,255,0)"); shine.addColorStop(1, "rgba(0,0,0,.28)");
    q.fillStyle = shine; q.fillRect(0, 0, px, px);
    return k;
  });
}
Promise.all(art.map(i => i.decode().catch(() => {}))).then(cut);

// ---------- Small helpers ----------
const jobs = [];
const wait = ms => new Promise(done => jobs.push({ at: now + ms, done }));
const text = (s, x, y, size, colour, font = CODE, align = "left") => { g.font = size + "px " + font; g.fillStyle = colour; g.textAlign = align; g.fillText(s, x, y); return g.measureText(s).width; };
const grow = v => (fx.glow = Math.min(3, fx.glow + v));
function shake(v) { if (!calm()) { kick = Math.min(14, kick + v); fx.split = Math.min(0.009, fx.split + v * 0.0006); } }
let kick = 0, freeze = 0;

// ---------- Menus: three blocks of code, one word in each ----------
const ui = { blocks: null, head: [], born: 0, chosen: -1, page: 0 };
let scene = "menu", busy = false, run = 0;
function button(label, x, y, w, h, act) {
  const b = document.createElement("button"); b.type = "button"; b.setAttribute("aria-label", label);
  Object.assign(b.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  b.addEventListener("click", () => { unlock(); act(); }); taps.append(b); return b;
}
function menu(head, items) {
  scene = "menu"; taps.textContent = ""; run++;
  const weights = [...items.keys()].map(i => (i === 0 ? 1.35 : 0.8 + Math.random() * 0.45));
  Object.assign(ui, { head, items, weights, chosen: -1, born: now, blocks: null, lean: items.map(() => Math.random()), side: Math.random() < 0.5 });
  const room = vh - 46 - head.length * 20 - 40, total = weights.reduce((a, b) => a + b, 0);
  ui.blocks = codeBlocks(items.map(i => i.word), weights.map(w => Math.max(5, Math.floor((room * w / total - 42) / 15))), items.map(i => i.note));
  placeBlocks(); say(head.map(h => h[0]).join(". "));
}
function placeBlocks() {
  taps.textContent = "";
  let y = 46 + ui.head.length * 20;
  const room = vh - y - 40, total = ui.weights.reduce((a, b) => a + b, 0);
  ui.blocks.forEach((b, i) => {
    b.h = b.lines.length * 15 + 26; b.y = y + Math.max(0, (room * ui.weights[i] / total - b.h) / 2);
    const right = (i % 2 === 0) === ui.side;
    b.x = 16 + (right ? 18 + ui.lean[i] * 44 : ui.lean[i] * 10);
    b.w = vw - b.x - (right ? 8 : 24 + ui.lean[i] * 40);
    b.size = b.lines.reduce((n, l) => n + l.reduce((m, p) => m + p[0].length, 0), 0);
    b.btn = button(b.word, b.x - 8, b.y - 6, b.w + 8, b.h + 8, () => choose(i));
    y += room * ui.weights[i] / total;
  });
}
function choose(i) {
  if (ui.chosen >= 0) return;
  ui.chosen = i; ui.cutAt = now; SFX.run(); grow(1); shake(4);
  const act = ui.items[i].act; wait(calm() ? 60 : 230).then(act);
}
function drawMenu() {
  ui.head.forEach(([s, colour, size], i) => text(s.slice(0, Math.floor((now - ui.born) / 9)), 18, 38 + i * 20, size || 12, colour || DIM, size ? BIG : CODE));
  let typing = false;
  ui.blocks.forEach((b, i) => {
    let left = Math.floor((now - ui.born - i * 70) * 1.5); // letters a millisecond: fast enough to blur
    if (calm()) left = 1e6;
    const gone = ui.chosen >= 0 && ui.chosen !== i ? (now - ui.cutAt) / 170 : 0;
    if (gone > 0) left = Math.min(left, b.size * (1 - gone));
    if (left <= 0) return;
    if (left < b.size) typing = true;
    g.save(); g.beginPath(); g.rect(0, b.y - 14, vw - 4, b.h + 24); g.clip();
    b.lines.forEach((line, n) => {
      const y = b.y + 14 + n * 15 + (n > b.at ? 17 : n === b.at ? 11 : 0);
      if (left <= 0) return;
      text(String(n + 1 + i * 16).padStart(3, "0"), b.x - 4, y, 9, FAINT);
      let x = b.x + 22;
      for (const [s, kind] of line) {
        const part = s.slice(0, Math.max(0, left)); left -= s.length;
        if (!part) break;
        if (kind === "k") {
          x += 5;
          let size = i === 0 ? 25 : 21; g.font = size + "px " + BIG;
          const over = g.measureText(s).width + x + 30 - vw; if (over > 0) { size *= 1 - over / g.measureText(s).width; g.font = size + "px " + BIG; }
          const w = g.measureText(part).width, hot = ui.chosen === i || (!calm() && Math.sin(now / 260 + i * 2) > 0.94);
          g.fillStyle = hot ? "#d8ffea" : GREEN; g.fillRect(x - 4, y - size * 0.82, w + 8, size + 3);
          text(part, x, y, size, "#001a0c", BIG); x += w + 10;
        } else x += text(part, x, y, kind === "i" ? Math.min(12, (vw - x - 14) / (s.length * 0.61)) : 12, { c: FAINT, n: "#a8c0b4", i: AMBER }[kind] || DIM);
      }
    });
    if (ui.chosen === i) { const y = b.y + ((now - ui.cutAt) / 230) * b.h; g.fillStyle = "rgba(61,255,154,.22)"; g.fillRect(b.x - 8, b.y - 4, vw, Math.max(0, y - b.y)); }
    g.restore();
  });
  if (typing && ui.chosen < 0) SFX.key();
  if ((now / 420 | 0) % 2) text("_", 18, vh - 22, 14, GREEN);
}

// ---------- Which menu ----------
const goalText = L => L.goals.map(q => (q.type === "collect" ? q.n + " " + NAMES[q.c] : q.type === "decrypt" ? q.n + " CELLS" : q.n + " LOCKS")).join(" + ");
function home() {
  const old = save.top > 0 || save.stars[0];
  menu([["CODE_RED: TROJAN", GREEN, 20], [old ? hexLevel(save.top) + " of 0xFFFF  score " + save.score : "65536 levels. one of you."]], [
    { word: old ? "CONTINUE" : "NEW GAME", note: old ? hexLevel(save.top) + ": " + goalText(makeLevel(save.top)) : "", act: () => level(save.top) },
    { word: "LEVELS", act: () => dump(save.top >> 5) },
    { word: "SYSTEM", act: system },
  ]);
}
function system() {
  menu([["SYSTEM", GREEN, 20]], [
    { word: save.sound ? "SOUND: ON" : "SOUND: OFF", act: () => { save.sound = !save.sound; setSound(save.sound); keep(); SFX.pick(); system(); } },
    { word: save.motion ? "SHAKE: ON" : "SHAKE: OFF", act: () => { save.motion = !save.motion; keep(); system(); } },
    { word: "BACK", act: home },
  ]);
}
// Level list, as a memory dump. 32 to a page.
function dump(page) {
  page = Math.max(0, Math.min(save.top >> 5, page)); scene = "dump"; run++; taps.textContent = ""; Object.assign(ui, { blocks: null, page, born: scene === "dump" && ui.page === page ? ui.born : now });
  const rowH = Math.min(58, (vh - 190) / 8), cw = (vw - 76) / 4;
  ui.cells = [];
  for (let k = 0; k < 32; k++) {
    const n = page * 32 + k, c = { n, x: 64 + (k % 4) * cw, y: 92 + (k >> 2) * rowH, w: cw, h: rowH, open: n <= save.top && n <= LAST_LEVEL };
    ui.cells.push(c); if (c.open) button("Level " + n + (save.stars[n] ? ", " + save.stars[n] + " of 3" : ""), c.x, c.y, cw - 2, rowH - 2, () => { SFX.run(); level(n); });
  }
  ui.keys = [["<< PREV", 12, () => dump(page - 1), page > 0], ["EXIT", vw / 2 - 45, home, true], ["NEXT >>", vw - 102, () => dump(page + 1), page < save.top >> 5]];
  for (const [label, x, act, ok] of ui.keys) if (ok) button(label.replace(/[<> ]/g, ""), x, vh - 78, 90, 48, () => { SFX.pick(); act(); });
  say("Level list");
}
function drawDump() {
  text("$ hexdump -C progress.bin", 18, 40, 13, BONE); text("page " + ui.page + " of " + (LAST_LEVEL >> 5), 18, 60, 11, DIM);
  const shown = (now - ui.born) / 9;
  ui.cells.forEach((c, k) => {
    if (k > shown && !calm()) return;
    const mid = c.y + c.h / 2 + 4; if (k % 4 === 0) text(hexLevel(c.n), 12, mid, 11, DIM);
    const at = c.n === save.top, stars = save.stars[c.n] || 0;
    if (at) { g.fillStyle = GREEN; g.fillRect(c.x - 2, c.y + 4, c.w - 8, c.h - 12); }
    text((c.n & 255).toString(16).toUpperCase().padStart(2, "0"), c.x + 6, mid, 19, at ? "#001a0c" : c.open ? GREEN : FAINT, BIG);
    text(c.open ? (at && !stars ? "<<<" : "+".repeat(stars).padEnd(3, ".")) : "??", c.x + 34, mid, 12, at ? "#001a0c" : stars === 3 ? AMBER : DIM);
  });
  for (const [label, x, , ok] of ui.keys) text(label, x + 45, vh - 48, 17, ok ? GREEN : FAINT, BIG, "center");
}

// ---------- Playing ----------
let game = null, view = new Map(), enc = [], hud = null, pick = -1, cursor = -1, queued = null, idle = 0, hint = null, losses = { n: -1, count: 0 }, cheated = false, log = [];
const parts = [], pops = [], beams = [];
const X = i => i % W, Y = i => (i / W) | 0;
const put = s => { log.push(s); if (log.length > 3) log.shift(); };
const fresh = (t, i, y = Y(i)) => { const v = { t, c: t.c, sp: t.sp, lock: t.lock, x: X(i), y, tx: X(i), ty: Y(i), v: 0, squash: 0, pop: 0, size: 1 }; view.set(t.id, v); return v; };

function level(n) {
  const L = makeLevel(n); run++;
  game = new Game(L, (Math.random() * 2 ** 32) >>> 0); scene = "play"; taps.textContent = "";
  view.clear(); parts.length = pops.length = beams.length = 0; enc = game.enc.slice(); pick = cursor = -1; queued = null; hint = null; cheated = false;
  hud = { n, moves: game.moves, score: 0, shown: 0, bump: 0, goals: game.goals.map(q => ({ ...q, bump: 0 })) };
  log = []; put("> connect " + hexLevel(n) + (L.hard ? " // HARD" : "") + " .. OK"); put(n === 0 ? "> swipe a tile. line up three." : n === 3 ? "> match on the lit cells to decrypt them." : n === 6 ? "> chained tiles will not move. match them." : "> par " + L.par + ". you get " + L.moves + ".");
  button("Quit to menu", vw - 76, 4, 72, 56, () => { SFX.pick(); home(); });
  game.cells.forEach((t, i) => { if (t) { const v = fresh(t, i, Y(i) - H - 1 - X(i) * 0.35 - Math.random() * 0.5); v.ty = Y(i); } });
  say("Level " + n + ". " + goalText(L) + " in " + game.moves + " moves");
  SFX.degauss(); if (!calm()) { fx.wobble = 1; fx.split = 0.008; }
  busy = true; const mine = run; settled().then(() => { if (mine === run) { busy = false; idle = now; } });
}
const settled = async () => { const mine = run; do await wait(16); while (mine === run && [...view.values()].some(v => v.v || v.y !== v.ty || v.x !== v.tx)); };

async function swap(a, b) {
  if (scene !== "play" || !game.cells[a]) return;
  if (busy) { queued = [a, b]; return; }
  const mine = run, A = view.get(game.cells[a]?.id), B = view.get(game.cells[b]?.id);
  pick = -1; hint = null;
  if (!A || !B || !game.canSwap(a, b) || !game.legal(a, b)) {
    SFX.nope(); busy = true;
    for (const [v, o] of [[A, B], [B, A]]) if (v && o && !v.lock) { v.nudge = [(o.tx - v.tx) * 0.28, (o.ty - v.ty) * 0.28]; v.nudgeAt = now; }
    if (A?.lock || B?.lock) { put("> EPERM: chained"); shake(2); }
    await wait(130); if (mine === run) { busy = false; idle = now; } return;
  }
  busy = true; SFX.swap();
  A.tx = X(b); A.ty = Y(b); B.tx = X(a); B.ty = Y(a); A.slide = B.slide = true;
  await wait(95); if (mine !== run) return;
  const steps = game.play(a, b); hud.moves = game.moves;
  if (game.moves === 5 && !game.won) { SFX.low(); put("> warning: 5 moves left"); }
  await act(steps, mine); if (mine !== run) return;
  if (game.won) return win(mine);
  if (game.moves <= 0) return lose(mine);
  busy = false; idle = now;
  if (queued) { const q = queued; queued = null; if (game.legal(...q)) swap(...q); }
}

// Act out what the engine did, one link of the chain at a time.
async function act(steps, mine) {
  for (const s of steps) {
    if (mine !== run) return;
    if (s.shuffle) {
      put("> no moves. shuffle()"); SFX.root();
      s.cells.forEach((t, i) => { if (!t) return; const v = view.get(t.id) || fresh(t, i); v.c = t.c; v.tx = X(i); v.ty = Y(i); v.slide = true; });
      await wait(260); continue;
    }
    let longest = 0; const centre = s.cleared[0]?.i ?? 24;
    for (const b of s.blasts) { beams.push({ ...b, at: now, colour: b.kind === "root" ? COLOURS[b.c] : GREEN }); SFX[b.kind === "row" || b.kind === "col" ? "line" : b.kind === "bomb" ? "bomb" : "root"](); }
    const big = s.blasts.length, from = big ? s.blasts[0].i : centre;
    for (const { i, tile } of s.cleared) {
      const v = view.get(tile.id); if (!v) continue;
      const late = big ? Math.min(220, (Math.abs(X(i) - X(from)) + Math.abs(Y(i) - Y(from))) * 20) : 0;
      v.dieAt = now + late; longest = Math.max(longest, late);
    }
    for (const i of s.unlocked) { const v = view.get(game.cells[i]?.id) || [...view.values()].find(q => q.lock && q.tx === X(i) && q.ty === Y(i)); if (v) v.lock = 0; burst(i, AMBER, 8); SFX.unlock(); }
    for (const i of s.decrypted) { enc[i]--; burst(i, "#bfffe0", 5); SFX.decrypt(); }
    SFX.match(s.chain, s.cleared.length);
    for (const q of hud.goals) {
      const n = q.type === "collect" ? s.cleared.filter(c => c.tile.c === q.c).length : q.type === "decrypt" ? s.decrypted.length : s.unlocked.length;
      if (n && q.left > 0) { q.left = Math.max(0, q.left - n); q.bump = 1; if (!q.left) { put("> goal met: " + (q.type === "collect" ? NAMES[q.c] : q.type)); SFX.made(); } }
    }
    hud.score += s.points; hud.bump = 1;
    pops.push({ x: X(centre) + 0.5, y: Y(centre) + 0.5, at: now, s: "+0x" + s.points.toString(16).toUpperCase(), size: 15 + Math.min(16, s.chain * 3) });
    if (s.chain > 1) pops.push({ x: W / 2, y: H / 2 - 0.4, at: now, s: ["", "", "CHAIN 2", "CHAIN 3", "OVERFLOW", "STACK SMASH", "SEGFAULT", "KERNEL PANIC"][Math.min(7, s.chain)], size: 24 + s.chain * 3, word: true });
    put("> free(0x" + (s.cleared.length * 64).toString(16) + ") x" + s.cleared.length + (s.chain > 1 ? " chain " + s.chain : "") + (big ? " // " + s.blasts.map(b => b.kind).slice(0, 3).join("+") : ""));
    shake(1 + s.chain * 1.1 + big * 3); grow(0.12 * s.chain + big * 0.45); if (big && !calm()) freeze = Math.max(freeze, 38 + Math.min(40, big * 12));
    for (const m of s.made) { const v = fresh(m.tile, m.i); v.pop = 1; v.wait = now + 90; SFX.made(); }
    await wait(Math.max(110 - s.chain * 6, 70) + longest); if (mine !== run) return;
    for (const f of s.falls) { const v = view.get(f.id); if (v) { v.tx = X(f.to); v.ty = Y(f.to); } }
    for (const f of s.spawns) { const v = fresh(f.tile, f.to, Y(f.to)); let top = 0; while (top < H - 1 && !game.mask[top * W + X(f.to)]) top++; v.y = top - f.up - 0.2; }
    await settled();
  }
}
function burst(i, colour, n) {
  if (calm()) n = Math.ceil(n / 3);
  for (let k = 0; k < n && parts.length < 300; k++) {
    const a = Math.random() * 6.28, v = 2 + Math.random() * 7;
    parts.push({ x: X(i) + 0.5, y: Y(i) + 0.5, vx: Math.cos(a) * v, vy: Math.sin(a) * v - 3, born: now, life: 320 + Math.random() * 380, colour, s: k % 3 ? "" : Math.random() < 0.5 ? "0" : "1", size: 2 + Math.random() * 4 });
  }
}
async function win(mine) {
  const L = game.level, spare = game.moves, n = hud.n;
  await wait(120); if (mine !== run) return;
  put("> root access. flushing " + spare + " moves"); const f = game.flush();
  for (let k = 0; k < f.armed.length; k++) { const v = view.get(f.ids[k]); if (v) { v.sp = v.t.sp; v.pop = 0.6; } SFX.arm(k); hud.moves = Math.max(0, hud.moves - 1); hud.score += 128; await wait(38); if (mine !== run) return; }
  hud.moves = 0; await act(f.steps, mine); if (mine !== run) return;
  const stars = spare >= L.moves * 0.3 ? 3 : spare >= L.moves * 0.12 ? 2 : 1, last = n >= LAST_LEVEL;
  save.stars[n] = Math.max(save.stars[n] || 0, stars); save.top = Math.max(save.top, Math.min(LAST_LEVEL, n + 1)); save.score += game.score; keep();
  losses = { n: -1, count: 0 }; SFX.win(); grow(1.2); shake(6); await wait(260); if (mine !== run) return;
  menu([[hexLevel(n) + " OWNED", GREEN, 22], ["rating " + "+".repeat(stars).padEnd(3, ".") + "   score " + game.score + "   spare moves " + spare, BONE]], [
    last ? { word: "THE END", act: home } : { word: "NEXT LEVEL", note: hexLevel(n + 1) + ": " + goalText(makeLevel(n + 1)), act: () => level(n + 1) },
    { word: "REPLAY", act: () => level(n) }, { word: "EXIT", act: home },
  ]);
}
async function lose(mine) {
  const n = hud.n, short = game.goals.filter(q => q.left > 0).map(q => q.left + " " + (q.type === "collect" ? NAMES[q.c] : q.type === "decrypt" ? "CELLS" : "LOCKS")).join(" + ");
  losses = { n, count: losses.n === n ? losses.count + 1 : 1 }; SFX.lose(); put("> segfault"); fx.split = calm() ? fx.split : 0.009; await wait(620); if (mine !== run) return;
  const help = losses.count >= 2 && !cheated;
  menu([["SEGFAULT", "#ff6262", 22], ["short by " + short, BONE]], [
    { word: "RETRY", note: hexLevel(n) + ": " + goalText(game.level), act: () => level(n) },
    help ? { word: "INJECT +5", note: "same board. once.", act: inject } : { word: "LEVELS", act: () => dump(save.top >> 5) },
    { word: "EXIT", act: home },
  ]);
}
function inject() {
  cheated = true; run++; scene = "play"; taps.textContent = ""; game.moves = hud.moves = 5; put("> moves += 5"); busy = false; idle = now; SFX.degauss();
  button("Quit to menu", vw - 76, 4, 72, 56, () => { SFX.pick(); home(); });
}

// ---------- Drawing the level ----------
function drawHud() {
  const z = bd.z, wide = vw / z; g.save(); g.scale(z, z);
  let x = 16 + text("level(", 16, 32, 13, DIM); x += text(hexLevel(hud.n), x, 32, 16, game.level.hard ? AMBER : GREEN, BIG); text(") {", x + 2, 32, 13, DIM);
  text("^C", wide - 20, 34, 17, BONE, BIG, "right");
  x = 32 + text("while (moves > ", 32, 58, 13, DIM); const low = hud.moves <= 5;
  text(String(hud.moves), x, 61, low ? 27 : 24, low ? (Math.sin(now / 130) > 0 || calm() ? "#ff6262" : "#8f3434") : GREEN, BIG);
  hud.goals.forEach((q, i) => {
    const y = 82 + i * 18, done = q.left <= 0; q.bump = Math.max(0, q.bump - 0.07); let px = 48;
    if (q.type === "collect") { px += text("purge(", px, y, 12, done ? FAINT : DIM); g.globalAlpha = done ? 0.35 : 1; g.drawImage(sprites[q.c], px, y - 12, 15, 15); g.globalAlpha = 1; px += 20; px += text(NAMES[q.c] + ", ", px, y, 12, done ? FAINT : COLOURS[q.c]); }
    else px += text(q.type + "(" + (q.type === "decrypt" ? "cells" : "chains") + ", ", px, y, 12, done ? FAINT : q.type === "unlock" ? AMBER : "#bfffe0");
    px += text(done ? "0" : String(q.left), px, y + 1, 15 + q.bump * 7, done ? FAINT : "#ffffff", BIG); px += text(");", px + 1, y, 12, done ? FAINT : DIM); if (done) text("// done", px + 8, y, 12, GREEN);
  });
  hud.shown += (hud.score - hud.shown) * 0.16; hud.bump = Math.max(0, hud.bump - 0.06); const by = (bd.y + bd.s * H) / z;
  text("0x" + Math.round(hud.shown).toString(16).toUpperCase().padStart(6, "0"), wide - 16, by + 26, 16 + hud.bump * 5, GREEN, BIG, "right");
  log.forEach((s, i) => text(s.slice(0, Math.floor((wide - 120) / 6.7)), 16, by + 24 + i * 15, 11, i === log.length - 1 ? BONE : DIM));
  g.restore();
}
function drawBoard(dt) {
  const s = bd.s; g.save(); g.translate(bd.x + (Math.random() - 0.5) * kick, bd.y + (Math.random() - 0.5) * kick);
  for (let i = 0; i < N; i++) {
    if (!game.mask[i]) continue; const x = X(i) * s, y = Y(i) * s;
    g.fillStyle = (X(i) + Y(i)) % 2 ? "#050d09" : "#08130d"; g.fillRect(x, y, s, s);
    if (enc[i]) { g.fillStyle = enc[i] > 1 ? "#9dffd6" : "#35b982"; g.fillRect(x + 1, y + 1, s - 2, s - 2); g.fillStyle = "#03110a"; for (let k = 2; k < s; k += 4) g.fillRect(x + 1, y + k, s - 2, 1); }
  }
  g.beginPath(); g.rect(-3, 0, s * W + 6, s * H + 3); g.save(); g.clip();
  const sheen = (now / 14) % (s * 34);
  for (const [id, v] of view) {
    if (v.dieAt && now >= v.dieAt) { burst(Math.round(v.ty) * W + Math.round(v.tx), COLOURS[v.c], v.sp ? 12 : 7); view.delete(id); continue; }
    if (v.slide) { const k = Math.min(1, dt / 34); v.x += (v.tx - v.x) * k; v.y += (v.ty - v.y) * k; if (Math.abs(v.x - v.tx) + Math.abs(v.y - v.ty) < 0.02) { v.x = v.tx; v.y = v.ty; v.slide = false; } }
    else if (v.y < v.ty) { v.v += dt * 0.00013; v.y += v.v * dt; if (v.y >= v.ty) { v.y = v.ty; v.squash = Math.min(1, v.v * 32); if (v.v > 0.008) SFX.land(v.ty); v.v = 0; } }
    else { v.y = v.ty; v.v = 0; }
    v.squash *= Math.exp(-dt / 70); v.pop *= Math.exp(-dt / 90);
    if (v.wait && now < v.wait && v.pop > 0.97) continue;
    const i = v.ty * W + v.tx, dying = v.dieAt ? 1 : 0, picked = pick === i, inset = enc[i] && !v.v ? 0.8 : 0.95;
    let w = s * inset * (1 + v.squash * 0.16 + v.pop * 0.4 + (picked ? 0.08 : 0)), h = s * inset * (1 - v.squash * 0.2 + v.pop * 0.4 + (picked ? 0.08 : 0)), x = (v.x + 0.5) * s, y = (v.y + 0.5) * s + v.squash * s * 0.08;
    if (v.nudgeAt) { const k = (now - v.nudgeAt) / 130; if (k >= 1) v.nudgeAt = 0; else { x += v.nudge[0] * s * Math.sin(k * 3.14); y += v.nudge[1] * s * Math.sin(k * 3.14); } }
    if (hint && hint.includes(i)) { const k = Math.sin(now / 110) * 0.07; x += (hint[0] === i ? X(hint[1]) - X(i) : X(hint[0]) - X(i)) * s * k; y += (hint[0] === i ? Y(hint[1]) - Y(i) : Y(hint[0]) - Y(i)) * s * k; }
    x -= w / 2; y -= h / 2; g.drawImage(sprites[v.c], x, y, w, h);
    const band = sheen - (v.x + v.y) * s * 1.1; // one sweep of light across the whole board now and then
    if (!calm() && band > 0 && band < s * 1.6) { g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.globalAlpha = 0.3; g.fillStyle = "#fff"; g.beginPath(); const q = x + band - s * 0.5; g.moveTo(q, y); g.lineTo(q + s * 0.22, y); g.lineTo(q - s * 0.18, y + h); g.lineTo(q - s * 0.4, y + h); g.fill(); g.restore(); }
    if (v.sp) special(v.sp, x, y, w, h);
    if (v.c === ROOT) { g.strokeStyle = "#fff6d0"; g.lineWidth = 1 + 1.5 * (0.5 + 0.5 * Math.sin(now / 120)); g.strokeRect(x + 2, y + 2, w - 4, h - 4); }
    if (v.lock) { g.strokeStyle = "#160c02"; g.lineWidth = 6; chain(x, y, w, h); g.strokeStyle = AMBER; g.lineWidth = 3; g.setLineDash([6, 3]); chain(x, y, w, h); g.setLineDash([]); }
    if (dying) { g.globalAlpha = 0.75; g.fillStyle = "#fff"; g.fillRect(x, y, w, h); g.globalAlpha = 1; }
    if (picked) { g.strokeStyle = "#fff"; g.lineWidth = 2.5; g.strokeRect(x, y, w, h); }
  }
  if (cursor >= 0) { g.strokeStyle = AMBER; g.lineWidth = 2; g.strokeRect(X(cursor) * s + 1, Y(cursor) * s + 1, s - 2, s - 2); }
  g.restore();
  for (let k = beams.length - 1; k >= 0; k--) {
    const b = beams[k], a = (now - b.at) / 300; if (a >= 1) { beams.splice(k, 1); continue; }
    const x = (X(b.i) + 0.5) * s, y = (Y(b.i) + 0.5) * s, fat = s * 0.55 * (1 - a) ** 2; g.globalAlpha = 1 - a; g.fillStyle = "#eafff4"; g.strokeStyle = b.colour;
    if (b.kind === "row") { const r = s * W * Math.min(1, a * 3.5); g.fillRect(Math.max(0, x - r), y - fat / 2, Math.min(s * W, x + r) - Math.max(0, x - r), fat); }
    else if (b.kind === "col") { const r = s * H * Math.min(1, a * 3.5); g.fillRect(x - fat / 2, Math.max(0, y - r), fat, Math.min(s * H, y + r) - Math.max(0, y - r)); }
    else { const r = s * (b.kind === "bomb" ? b.size + 1 : 5) * Math.sqrt(a); g.lineWidth = 9 * (1 - a) + 1; g.strokeRect(x - r, y - r, r * 2, r * 2); g.globalAlpha *= 0.5; g.strokeRect(x - r * 0.65, y - r * 0.65, r * 1.3, r * 1.3); }
    g.globalAlpha = 1;
  }
  for (let k = parts.length - 1; k >= 0; k--) {
    const p = parts[k], a = (now - p.born) / p.life; if (a >= 1) { parts.splice(k, 1); continue; }
    p.vy += dt * 0.022; p.x += p.vx * dt / 1000; p.y += p.vy * dt / 1000; g.globalAlpha = 1 - a * a; g.fillStyle = p.colour;
    if (p.s) text(p.s, p.x * s, p.y * s, 13, p.colour, BIG, "center"); else g.fillRect(p.x * s, p.y * s, p.size, p.size);
  }
  for (let k = pops.length - 1; k >= 0; k--) {
    const p = pops[k], a = (now - p.at) / (p.word ? 720 : 620); if (a >= 1) { pops.splice(k, 1); continue; }
    const size = p.size * (1 + 0.5 * Math.max(0, 1 - a * 7)); g.font = size + "px " + BIG; const half = Math.min(s * W / 2, g.measureText(p.s).width / 2), x = Math.max(half, Math.min(s * W - half, p.x * s)), y = p.y * s - a * 34;
    g.globalAlpha = Math.min(1, (1 - a) * 2.6); g.textAlign = "center"; g.lineWidth = 6; g.strokeStyle = "#000"; g.strokeText(p.s, x, y); text(p.s, x, y, size, p.word ? "#fff" : GREEN, BIG, "center");
  }
  g.globalAlpha = 1; g.restore();
}
const chain = (x, y, w, h) => { g.beginPath(); g.moveTo(x + 3, y + 3); g.lineTo(x + w - 3, y + h - 3); g.moveTo(x + w - 3, y + 3); g.lineTo(x + 3, y + h - 3); g.stroke(); };
function special(sp, x, y, w, h) {
  const p = calm() ? 0.5 : 0.5 + 0.5 * Math.sin(now / 100), cx = x + w / 2, cy = y + h / 2; g.fillStyle = "#fff";
  if (sp === SP.BOMB) { g.strokeStyle = "#fff"; g.lineWidth = 3; const k = 3 + p * 4; g.strokeRect(x + k, y + k, w - 2 * k, h - 2 * k); g.fillRect(cx - 5, cy - 5, 10, 10); return; }
  const a = w * 0.5, d = 2.5 + p * 2;
  g.save(); g.translate(cx, cy); if (sp === SP.COL) g.rotate(Math.PI / 2);
  g.fillStyle = "#000"; g.fillRect(-a, -6, a * 2, 12); g.fillStyle = "#fff"; g.fillRect(-a + 6, -2, a * 2 - 12, 4);
  for (const q of [-1, 1]) { g.beginPath(); g.moveTo(q * (a - 1 + d * 0.3), 0); g.lineTo(q * (a - 11), -8); g.lineTo(q * (a - 11), 8); g.fill(); }
  g.restore();
}

// ---------- Touch, mouse, keys ----------
const cellAt = e => {
  const r = face().getBoundingClientRect(), [u, v] = tube.ok ? curve((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height) : [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
  const x = Math.floor((u * vw - bd.x) / bd.s), y = Math.floor((v * vh - bd.y) / bd.s), i = y * W + x; return x >= 0 && x < W && y >= 0 && y < H && game?.mask[i] ? i : -1;
};
let down = null;
$("tube").addEventListener("pointerdown", e => {
  unlock(); if (scene !== "play" || e.target.closest("button")) return; const i = cellAt(e); cursor = -1; if (i < 0) { pick = -1; return; }
  if (pick >= 0 && pick !== i && (Math.abs(X(pick) - X(i)) + Math.abs(Y(pick) - Y(i)) === 1)) { swap(pick, i); return; }
  down = { i, x: e.clientX, y: e.clientY, was: pick === i }; pick = i; hint = null; SFX.pick();
});
addEventListener("pointermove", e => {
  if (!down) return; const dx = e.clientX - down.x, dy = e.clientY - down.y; if (Math.max(Math.abs(dx), Math.abs(dy)) < bd.s * 0.34) return;
  const i = down.i, side = Math.abs(dx) > Math.abs(dy), to = side ? i + Math.sign(dx) : i + Math.sign(dy) * W; down = null; pick = -1;
  if (to >= 0 && to < N && (side ? Y(to) === Y(i) : true) && game.mask[to]) swap(i, to);
});
const up = () => { if (down?.was) pick = -1; down = null; }; addEventListener("pointerup", up); addEventListener("pointercancel", up);
addEventListener("keydown", e => {
  unlock(); if (scene !== "play") return; if (e.key === "Escape" || (e.ctrlKey && e.key === "c")) { home(); return; }
  const d = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -W, ArrowDown: W }[e.key]; if (!d && e.key !== "Enter" && e.key !== " ") return; if (e.target.closest?.("button") && !d) return; e.preventDefault();
  if (cursor < 0) { cursor = 24; while (!game.mask[cursor]) cursor++; return; } if (!d) { pick = pick === cursor ? -1 : cursor; SFX.pick(); return; }
  const to = cursor + d; if (to < 0 || to >= N || (Math.abs(d) === 1 && Y(to) !== Y(cursor)) || !game.mask[to]) return; if (pick >= 0) swap(pick, to); cursor = to;
  const t = game.cells[to]; if (t) say(NAMES[t.c] + (t.lock ? " chained" : ""));
});

// ---------- The loop ----------
let before = 0;
function frame(t) {
  requestAnimationFrame(frame); let dt = Math.min(40, t - before || 16); before = t; fx.time = (t / 1000) % 1000;
  if (freeze > 0) { freeze -= dt; dt = 0; }
  now += dt; for (let k = 0; k < jobs.length; k++) if (now >= jobs[k].at) { jobs.splice(k--, 1)[0].done(); }
  kick *= Math.exp(-dt / 75); if (kick < 0.2) kick = 0; fx.split += (0.0012 - fx.split) * Math.min(1, dt / 130); fx.glow *= Math.exp(-dt / 190); fx.wobble *= Math.exp(-dt / 130); fx.power = Math.min(1, fx.power + dt / 260);
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = "#010403"; g.fillRect(0, 0, vw, vh); g.textBaseline = "alphabetic";
  if (scene === "play") { if (!busy && !hint && now - idle > (hud.n === 0 ? 2200 : 6500)) hint = game.best(); drawHud(); drawBoard(dt); } else if (scene === "dump") drawDump(); else if (ui.blocks) drawMenu();
  tube.show(fx, vh);
}
addEventListener("resize", fit);
document.fonts.load('20px "Trojan Raster"').catch(() => {}).then(() => { fit(); home(); requestAnimationFrame(frame); });
// For tests and tinkering from the browser console.
window.TROJAN = { save, home, level, swap, get scene() { return scene; }, get game() { return game; }, get busy() { return busy; }, get hud() { return hud; }, get view() { return view; }, get board() { return bd; }, get blocks() { return ui.blocks; }, makeLevel };
