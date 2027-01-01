import { Game, makeLevel, W, H, N, ROOT, GOLD, SP, GOLD_BASE, LAST_GOLD } from "./engine.js";
import { codeBlocks, codeLine } from "./codegen.js";
import { GLYPHS, COLOURS, NAMES } from "./tiles.js";
import { Tube, curve, CURVE } from "./crt.js";
import { SFX, unlock, setSound, setStrain } from "./sfx.js";
import { writeCode, readCode, mergeSave } from "./savecode.js";
import { ngx, watchNgx, checkNgx, PORTRAIT } from "./ngx.js";

// ---------- Saved progress. Its own slot: the original game's save is never read or written. ----------
const KEY = "codered_terminal_v1";
// A run is 100 levels. Prestige starts again at 1 with the next 100, so level numbers underneath just keep counting:
// 1 to 100 is the first run, 101 to 200 is prestige 1, and so on. Old saves carry straight over.
const RUN_LENGTH = 100, LAST_LEVEL = 65500, RUNGS = 10;
const save = { v: 1, top: 1, stars: {}, score: 0, sound: true, motion: true, ngx: true, gold: 0, goldStars: {} };
try {
  const s = JSON.parse(localStorage.getItem(KEY));
  if (s?.v === 1) {
    if (Number.isInteger(s.top)) save.top = Math.max(1, Math.min(LAST_LEVEL, s.top));
    if (Number.isInteger(s.gold)) save.gold = Math.max(0, Math.min(LAST_GOLD + 1, s.gold));
    for (const slot of ["stars", "goldStars"]) if (s[slot] && typeof s[slot] === "object") for (const [k, v] of Object.entries(s[slot])) if (v >= 1 && v <= 3) save[slot][k] = v | 0;
    save.ngx = s.ngx !== false;
    if (s.score >= 0) save.score = s.score; save.sound = s.sound !== false; save.motion = s.motion !== false;
  }
} catch { /* first run, or storage is off */ }
const keep = () => { try { localStorage.setItem(KEY, JSON.stringify(save)); } catch { /* storage is off */ } };
setSound(save.sound);
// The level in progress, written after every move. Closing the game never gives a move back, and never loses a win.
const RUN = "codered_terminal_run_v1";
let parked = null;
const park = () => { parked = { v: 1, cheated, ...game.pack() }; try { localStorage.setItem(RUN, JSON.stringify(parked)); } catch { /* storage is off */ } };
const unpark = () => { parked = null; try { localStorage.removeItem(RUN); } catch { /* storage is off */ } };
try {
  const d = JSON.parse(localStorage.getItem(RUN));
  const real = d?.v === 1 && Number.isInteger(d.n) && d.n >= 1 && (d.n <= save.top || (d.n >= GOLD_BASE && d.n - GOLD_BASE <= Math.min(Math.ceil(save.top / RUN_LENGTH) * RUNGS - 1, LAST_GOLD)));
  if (real && Game.unpack(makeLevel(d.n), d, 1)) parked = d; else if (d) unpark();
} catch { unpark(); }
const calmQuery = matchMedia("(prefers-reduced-motion: reduce)");
const calm = () => !save.motion || calmQuery.matches;

// ---------- The gold ladder (NGX) ----------
const goldOn = () => ngx.owned && save.ngx;
const isGold = n => n >= GOLD_BASE;
const runOf = n => Math.floor((n - 1) / RUN_LENGTH), place = n => ((n - 1) % RUN_LENGTH) + 1; // level 127 is place 27 of run 1
const prestige = () => runOf(save.top), first = () => prestige() * RUN_LENGTH; // how many times round, and the number just before this run's level 1
const runDone = () => place(save.top) === RUN_LENGTH && Boolean(save.stars[save.top]);
// Ten gold rungs beside every run, one for each ten levels. Rung k is number k % 10 in run k / 10.
const gate = k => (k + 1) * RUNGS; // the main level beside rung k
const reach = k => k % RUNGS === 0 || Boolean(save.stars[gate(k)]); // the first rung of a run is always open to an owner
const goldOpen = k => goldOn() && k <= LAST_GOLD && Math.floor(k / RUNGS) <= prestige() && Boolean(save.goldStars[k] || ((k % RUNGS === 0 || save.goldStars[k - 1]) && reach(k)));
const nextRung = () => { for (let k = prestige() * RUNGS; k < (prestige() + 1) * RUNGS; k++) if (!save.goldStars[k]) return k; return null; };
const rungsLeft = () => Array.from({ length: RUNGS }, (_, i) => prestige() * RUNGS + i).filter(k => !save.goldStars[k]).length;
// Rungs skipped in earlier runs stay open to owners: the next one to climb in each of those runs, and how many in all.
const leftBehind = () => { const next = []; let count = 0; if (goldOn()) for (let k = 0; k < prestige() * RUNGS; k++) if (!save.goldStars[k]) { count++; if (goldOpen(k) && Math.floor(next.at(-1) / RUNGS) !== Math.floor(k / RUNGS)) next.push(k); } return { next, count }; };
const rungs = c => c + " gold rung" + (c === 1 ? "" : "s");
const name = n => (isGold(n) ? "GOLD " + ((n - GOLD_BASE) % RUNGS + 1) : "LEVEL " + place(n));
const canResume = () => Boolean(parked && (isGold(parked.n) ? goldOpen(parked.n - GOLD_BASE) : runOf(parked.n) === prestige()));
const firstRung = () => !Object.keys(save.goldStars).length && goldOpen(prestige() * RUNGS);

// ---------- Screen ----------
const $ = id => document.getElementById(id);
const glass = $("glass"), taps = $("taps"), say = t => { $("say").textContent = t; };
const flat = document.createElement("canvas"), g = flat.getContext("2d", { alpha: false });
const tube = new Tube(glass, flat);
flat.id = "plain";
// No graphics, or the phone just took them away: show the flat picture until they come back.
tube.changed = () => { $("tube").classList.toggle("flat", !tube.live); if (tube.live) flat.remove(); else glass.after(flat); };
tube.changed();
const face = () => $("tube");
const CODE = "ui-monospace, Menlo, Consolas, monospace", BIG = '"Trojan Raster", ' + CODE;
// Old screen types: green phosphor, plasma, paper white, radar, olive. The screen changes each time you prestige, then goes round again. Chevrons keep the real count. No gold (NGX) and no red (locks).
const PAINTS = [["#3dff9a", "#1f8a55", "#06301c"], ["#ff7d45", "#8f4526", "#2e140a"], ["#dfe6dd", "#7d857c", "#252a26"], ["#6fb7ad", "#3c6b66", "#0f2422"], ["#a8bf4a", "#606e2c", "#1f240e"]];
let GREEN, MID, DARK;
function repaint() {
  [GREEN, MID, DARK] = PAINTS[prestige() % PAINTS.length]; const c = $("case"); c.style.setProperty("--hot", GREEN); c.style.setProperty("--mid", MID); c.classList.toggle("ranked", prestige() > 0);
}
const BONE = "#c2dccf", DIM = "#7b9488", FAINT = "#4b5d54", AMBER = "#ffb257", GILT = "#ffd24a", WIRE = "#ff2b3d", GILT2 = "#a87a1e", GILT3 = "#5c4210";
// How hard to push the phone. Each step is lighter than the last. 2 and 3 swap the glass for a still one drawn by the page.
const SPEEDS = [{ dpr: 2 }, { dpr: 1.5, lite: true }, { dpr: 1.5, off: true }, { dpr: 1, off: true }];
const SPEED = "codered_terminal_speed_v1", WEEK = 6048e5;
const pace = { watch: true, q: 0, done: false, gaps: [], first: 0 };
try { const d = JSON.parse(localStorage.getItem(SPEED)); if (d && SPEEDS[d.q] && Date.now() - d.at < WEEK) { pace.q = d.q; pace.done = d.done === true; } } catch { /* start at full */ }
let vw = 390, vh = 844, dpr = 1, now = 0, sprites = [];
const fx = { time: 0, split: 0.0012, wobble: 0, glow: 0, power: calm() ? 1 : 0, lines: 1, calm: 0, bend: CURVE };
// calm: 0 is the full glass the menus use, 1 is the light glass over the board, so the tiles stay crisp.
const art = GLYPHS.map(svg => { const i = new Image(); i.src = "data:image/svg+xml;utf8," + encodeURIComponent(svg.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" width="192" height="192" ')); return i; });

// Canvas sizes for the current speed.
function sharpen() {
  dpr = Math.min(SPEEDS[pace.q].dpr, devicePixelRatio || 1);
  for (const c of [flat, glass]) { c.width = vw * dpr; c.height = vh * dpr; }
}
function setSpeed(q) {
  pace.q = q; tube.set(Boolean(SPEEDS[q].off), Boolean(SPEEDS[q].lite)); sharpen(); cut(); rain.stale = true;
}
// Watches real frame times while things are moving. Too slow: take a step down. If the bottom step is no faster,
// the phone is holding itself back (battery saver does that), so go back to the best picture and leave it alone.
function watchPace(gap) {
  if (pace.done || gap > 250) return; pace.gaps.push(gap); if (pace.gaps.length < 50) return;
  const mid = pace.gaps.sort((a, b) => a - b)[25]; pace.gaps = []; pace.first ||= mid;
  if (mid <= 24) { if (pace.q) settle(pace.q, false); return; }
  if (pace.q < SPEEDS.length - 1) { setSpeed(pace.q + 1); return; }
  settle(mid > pace.first * 0.85 ? 0 : pace.q, true);
}
function settle(q, done) {
  if (q !== pace.q) setSpeed(q); pace.done = done;
  try { localStorage.setItem(SPEED, JSON.stringify({ q, done, at: Date.now() })); } catch { /* storage is off */ }
}
const bd = { x: 0, y: 0, s: 50, z: 1 }; // board position and tile size
function fit() {
  if (document.activeElement === $("code")) return; // the phone keyboard is up: leave the screen alone
  const box = $("tube").getBoundingClientRect();
  vw = Math.round(box.width); vh = Math.round(box.height); sharpen();
  bd.s = Math.floor(Math.min((vw - 26) / W, (vh - 214) / H));
  bd.z = Math.max(1, Math.min(1.35, (vh - bd.s * H - 8) / 214)); // the readout grows if the phone is tall
  const top = 136 * bd.z, foot = 78 * bd.z;
  bd.x = Math.round((vw - bd.s * W) / 2); bd.y = Math.round(top + Math.max(0, (vh - top - foot - bd.s * H) / 2));
  cut(); if (ui.blocks) placeBlocks(); if (scene === "map") map(ui.scroll); rain.stale = true;
}
// A resting tile is drawn from a copy already at the right size, which is both sharper and much cheaper.
const sized = new Map();
function tileAt(c, w) {
  const px = Math.round(w * dpr), key = c * 1000 + px; let k = sized.get(key);
  if (!k) { k = document.createElement("canvas"); k.width = k.height = px; const q = k.getContext("2d"); q.imageSmoothingQuality = "high"; q.drawImage(sprites[c], 0, 0, px, px); sized.set(key, k); }
  return k;
}
// Tiles are drawn once per size: the original art, flat, with nothing laid over it.
function cut() {
  sized.clear();
  const px = Math.max(8, Math.round(bd.s * dpr));
  const order = [0, 1, 2, 3, 4, "root", 5]; // the gold art belongs to gold tiles, so ROOT is a terminal # instead
  sprites = order.map((pic, c) => {
    const k = document.createElement("canvas"); k.width = k.height = px; const q = k.getContext("2d");
    if (pic === "root") {
      q.fillStyle = "#04120b"; q.fillRect(0, 0, px, px); q.strokeStyle = "#eafff4"; q.lineWidth = px * 0.06; q.strokeRect(px * 0.06, px * 0.06, px * 0.88, px * 0.88);
      q.fillStyle = "#eafff4"; q.textAlign = "center"; q.font = px * 0.74 + "px " + BIG; q.fillText("#", px * 0.53, px * 0.76); return k;
    }
    const img = art[pic];
    if (!img.complete || !img.naturalWidth) { q.fillStyle = COLOURS[c]; q.fillRect(0, 0, px, px); return k; }
    q.drawImage(img, 0, 0, px, px);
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
// One chevron for each prestige up to five, then five and the number.
function chevrons(x, y, p, size = 20) {
  if (!p) return; size *= [1, 1, 1, 0.9, 0.78, 0.68][Math.min(5, p)]; g.strokeStyle = GREEN; g.lineWidth = size * 0.17; g.lineJoin = "miter";
  for (let i = 0; i < Math.min(5, p); i++) { const q = y - i * size * 0.34; g.beginPath(); g.moveTo(x - size / 2, q); g.lineTo(x, q - size * 0.4); g.lineTo(x + size / 2, q); g.stroke(); }
  if (p > 5) text(String(p), x + size * 0.72, y, size * 0.8, GREEN, BIG);
}

// ---------- Menus: three blocks of code, one word in each ----------
const ui = { blocks: null, head: [], born: 0, chosen: -1, page: 0 };
let scene = "menu", busy = false, run = 0;
function button(label, x, y, w, h, act) {
  const b = document.createElement("button"); b.type = "button"; b.setAttribute("aria-label", label);
  Object.assign(b.style, { left: x + "px", top: y + "px", width: w + "px", height: h + "px" });
  b.addEventListener("click", () => { unlock(); act(); }); taps.append(b); return b;
}
function menu(head, items, tint = GREEN, tag = "") {
  dress(tint === GILT);   scene = "menu"; taps.textContent = ""; run++; $("code").hidden = tag !== "code";
  const weights = [...items.keys()].map(i => (items.length > 3 || tag === "code" ? 1 : i === 0 ? 1.35 : 0.8 + Math.random() * 0.45));
  Object.assign(ui, { tint, about: tag === "about", sys: tag === "sys", code: tag === "code", rank: tag === "rank", home: tag === "home", head, items, weights, chosen: -1, born: now, blocks: null, lean: items.map(() => Math.random()), side: Math.random() < 0.5 });
  const room = vh - 46 - head.length * 20 - 40, total = weights.reduce((a, b) => a + b, 0);
  ui.blocks = codeBlocks(items.map(i => i.word), weights.map(w => Math.max(items.length > 4 ? 3 : items.length > 3 || tag === "code" ? 4 : 5, Math.floor((room * w / total - 42) / 15))), items.map(i => i.note));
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
  ui.items[i].first?.(); // things a phone only allows straight from the tap
  ui.chosen = i; ui.cutAt = now; SFX.run(); grow(1); shake(4);
  const act = ui.items[i].act; wait(calm() ? 60 : 230).then(act);
}
function drawMenu() {
  if (ui.home || ui.rank) chevrons(vw - 42, 42, prestige(), 24);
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
          g.fillStyle = hot ? "#ffffff" : ui.items[i].gold ? GILT : ui.tint; g.fillRect(x - 4, y - size * 0.82, w + 8, size + 3);
          text(part, x, y, size, "#001a0c", BIG); x += w + 10;
        } else x += text(part, x, y, kind === "i" ? Math.min(12, (vw - x - 14) / (s.length * 0.61)) : 12, { c: FAINT, n: "#a8c0b4", i: AMBER }[kind] || DIM);
      }
    });
    if (ui.chosen === i) { const y = b.y + ((now - ui.cutAt) / 230) * b.h; g.fillStyle = GREEN + "38"; g.fillRect(b.x - 8, b.y - 4, vw, Math.max(0, y - b.y)); }
    g.restore();
  });
  if (typing && ui.chosen < 0) SFX.key();
  if ((now / 420 | 0) % 2) text("_", 18, vh - 22, 14, GREEN);
}

// ---------- Which menu ----------
const goalText = L => L.goals.map(q => (q.type === "score" ? "score 0x" + q.n.toString(16).toUpperCase() : q.type === "collect" ? q.n + " " + NAMES[q.c] : q.type === "decrypt" ? q.n + " CELLS" : q.n + " LOCKS")).join(" + ");
function home() {
  ui.was = firstRung() + "/" + canResume(); ui.offer = firstRung(); // a new owner gets a way straight in, until they have climbed it
  const old = save.top > 1 || save.stars[1], n = save.top, p = prestige();
  const go = canResume() ? { word: "RESUME", gold: isGold(parked.n), note: name(parked.n) + ": " + parked.moves + " moves left", act: () => level(parked.n, parked) }
    : runDone() ? again() : { word: old ? "CONTINUE" : "NEW GAME", note: old ? name(n) + ": " + goalText(makeLevel(n)) : "", act: () => level(n) };
  menu([["CODE_RED: TROJAN", GREEN, 20], [old ? (p ? "prestige " + p + "  " : "") + "level " + place(n) + " of 100  score " + save.score : "100 levels. then it starts again."]], [
    go,
    ...(ui.offer ? [{ word: "GOLD LEVEL", gold: true, note: "NGX is yours. first rung is open.", act: () => level(GOLD_BASE + prestige() * RUNGS) }] : []),
    { word: "LEVELS", act: () => map() },
    { word: "SYSTEM", act: system },
  ], GREEN, "home");
}
// The block offered once level 100 is beaten.
const again = () => (save.top >= LAST_LEVEL ? { word: "THE END", act: () => map() } : { word: "PRESTIGE", note: "back to level 1. new boards.", act: goPrestige });
// Gold rungs skipped in earlier runs, one run at a time so a hard one never blocks the rest.
function oldRungs(at = 0) {
  const { next, count } = leftBehind(); if (!next.length) { map(); return; }
  const k = next[at % next.length], r = Math.floor(k / RUNGS), n = GOLD_BASE + k;
  menu([["LEFT BEHIND", GILT, 20], [rungs(count) + " from earlier runs.", BONE], [r ? "this one is from prestige " + r + "." : "this one is from your first run.", DIM]], [
    { word: "GOLD LEVEL", note: name(n) + ": " + goalText(makeLevel(n)), act: () => level(n) },
    ...(next.length > 1 ? [{ word: "OTHER RUN", note: "rungs from a different run", act: () => oldRungs((at % next.length) + 1) }] : []), { word: "MAP", act: () => map() },
  ], GILT);
}
function goPrestige() {
  if (!runDone() || save.top >= LAST_LEVEL) { home(); return; }
  save.top++; keep(); if (parked && !isGold(parked.n)) unpark(); repaint(); SFX.win(); SFX.degauss(); grow(2.4); if (!calm()) { fx.power = 0; fx.wobble = 1; fx.split = 0.009; } // the whole screen reboots in the new colour
  const { count } = leftBehind();
  menu([["PRESTIGE " + prestige(), GREEN, 24], ["back to level 1. new boards. same you.", BONE], ...(count ? [[rungs(count) + " still waiting. see the map.", GILT]] : [])], [
    { word: "LEVEL 1", note: goalText(makeLevel(save.top)), act: () => level(save.top) }, { word: "MAP", act: () => map() }, { word: "EXIT", act: home },
  ], GREEN, "rank");
}
function system() {
  menu([["SYSTEM", GREEN, 20]], [
    { word: save.sound ? "SOUND: ON" : "SOUND: OFF", act: () => { save.sound = !save.sound; setSound(save.sound); keep(); SFX.pick(); system(); } },
    { word: save.motion ? "SHAKE: ON" : "SHAKE: OFF", act: () => { save.motion = !save.motion; keep(); system(); } },
    ...(ngx.owned ? [{ word: save.ngx ? "NGX: ON" : "NGX: OFF", gold: true, act: () => { save.ngx = !save.ngx; keep(); system(); } }] : []),
    { word: "SAVE CODE", act: () => codes() },
    { word: "BACK", act: home },
  ], GREEN, "sys");
}
// Progress as text: copy it out, or paste one in. The box holds your own code until you paste over it.
function codes(said = "your progress, as text. keep a copy.", colour = BONE, kept) {
  const box = $("code"); box.value = kept ?? writeCode(save);
  const copied = { ok: null };
  menu([["SAVE CODE", GREEN, 20], [said, colour], ...Array(7).fill(["", DIM])], [
    { word: "COPY CODE", first: () => {
      box.value = writeCode(save); copied.ok = new Promise(done => {
        const old = () => { box.focus(); box.select(); let ok = false; try { ok = document.execCommand("copy"); } catch { /* not allowed */ } box.blur(); done(ok); };
        if (navigator.clipboard?.writeText) navigator.clipboard.writeText(box.value).then(() => done(true), old); else old();
      });
    }, act: async () => { const ok = await copied.ok; if (scene !== "menu" || !ui.code) return; ok ? codes("copied. paste it somewhere safe.", GREEN) : codes("hold the box to copy it yourself.", AMBER); } },
    { word: "LOAD CODE", act: () => {
      const text = box.value, got = readCode(text); if (!got) { SFX.nope(); codes("bad code. nothing was changed.", "#ff6262", text); return; }
      const before = writeCode(save); mergeSave(save, got); save.top = Math.max(1, Math.min(LAST_LEVEL, save.top)); repaint(); keep(); const more = writeCode(save) !== before; if (more) SFX.win();
      codes(more ? "loaded. " + (prestige() ? "prestige " + prestige() + ", " : "") + "level " + place(save.top) + "." : "nothing new in that code.", more ? GREEN : AMBER);
    } },
    { word: "BACK", act: system },
  ], GREEN, "code");
}
$("code").addEventListener("focus", e => { if (ui.chosen < 0) e.target.select(); });
// Wait for a tap on a button to land before tidying up, or the button would move out from under the finger.
$("code").addEventListener("blur", () => setTimeout(() => { const r = $("tube").getBoundingClientRect(); if (Math.round(r.width) !== vw || Math.round(r.height) !== vh) fit(); }, 400));
// What a player without NGX sees when they tap the ladder. Nothing here is in the way of the free game.
function aboutNgx() {
  const go = { word: ngx.status === "signed-out" ? "SIGN IN" : "GET NGX", note: ngx.status === "signed-out" ? "already own it? sign in to Portrait" : "$5 once, on your Portrait account", act: () => location.assign(PORTRAIT) };
  const again = { word: "CHECK AGAIN", act: () => { ngx.status = "checking"; checkNgx(); aboutNgx(); } }, back = { word: "BACK", act: () => map() };
  const state = { checking: "asking Portrait who you are ..", error: "could not reach Portrait.", "signed-out": "you are not signed in.", "not-owned": "not on this account." }[ngx.status];
  if (ngx.owned) { map(); return; }
  menu([["NGX // GOLD LADDER", GILT, 19], ["harder levels. fewer moves. gold tiles.", BONE], [state]], ngx.status === "checking" ? [back] : ngx.status === "error" ? [again, back] : [go, again, back], GILT, "about");
}
// The map: this run's 100 levels climbing to the prestige block, with the gold ladder bolted to its right side.
const STEP = 56, TOP = 78, FOOT = 74, BEND = [1, 0.85, 0.6, 0.35, 0.1, 0, 0.1, 0.35, 0.6, 0.85]; // the path swings right to meet the ladder
const pathX = n => 46 + BEND[n % RUNGS] * (vw - 218), railX = () => vw - 46, mapY = n => vh * 0.62 - n * STEP + ui.scroll;
function map(scroll = place(save.top) * STEP) {
  $("code").hidden = true;   dress(false); scene = "map"; run++; taps.textContent = ""; Object.assign(ui, { blocks: null, scroll, fling: 0, dragged: false, note: "", born: now, nodes: new Map() });
  const key = (label, x, act) => button(label, x, vh - 66, 90, 54, () => { SFX.pick(); act(); });
  key("EXIT", 12, home); key("JUMP TO CURRENT", vw - 102, () => { ui.fling = 0; ui.goal = place(save.top) * STEP; });
  ui.goal = null; say("Level map. Prestige " + prestige() + ". You are at level " + place(save.top) + " of 100" + (goldOn() ? ". Gold rungs left: " + rungsLeft() : ""));
}
const tell = t => { ui.note = t; ui.noteAt = now; say(t); SFX.nope(); };
function tapRung(k) {
  if (!goldOn()) { SFX.run(); aboutNgx(); }
  else if (goldOpen(k)) { SFX.run(); level(GOLD_BASE + k); }
  else if (!reach(k)) tell("beat level " + place(gate(k)) + " to reach this rung");
  else tell("climb gold " + (nextRung() % RUNGS + 1) + " first");
}
const ladderShown = () => !ngx.owned || save.ngx; // an owner who switches NGX off does not want to look at it
// Real buttons follow the nodes that are on screen, so taps, keys and screen readers all work.
function placeNodes() {
  const low = Math.max(1, Math.floor((ui.scroll - vh * 0.38) / STEP)), high = Math.min(RUN_LENGTH + 1, Math.ceil((ui.scroll + vh * 0.62) / STEP)), want = new Map();
  const shown = y => y > TOP + 8 && y < vh - FOOT - 14;
  for (let d = low; d <= high; d++) {
    const n = first() + d; if (!shown(mapY(d))) continue;
    if (d > RUN_LENGTH) { if (runDone()) want.set("up", [46, mapY(d) - 27, vw - 150, 54, "Prestige", () => { SFX.run(); again().act(); }]); continue; }
    if (n <= save.top) want.set("m" + d, [pathX(d) - 6, mapY(d) - 25, 84, 50, "Level " + d + (save.stars[n] ? ", " + save.stars[n] + " of 3" : ""), () => { SFX.run(); level(n); }]);
    if (d % RUNGS === 0 && ladderShown()) { const k = n / RUNGS - 1; want.set("g" + k, [railX() - 30, mapY(d) - 27, 62, 54, "Gold rung " + d / RUNGS + (goldOpen(k) ? (save.goldStars[k] ? ", " + save.goldStars[k] + " of 3" : "") : ", locked"), () => tapRung(k)]); }
  }
  const { count } = leftBehind(); if (count) want.set("old", [106, vh - 66, vw - 212, 54, rungs(count) + " left behind", () => { SFX.run(); oldRungs(); }]);
  for (const [id, b] of ui.nodes) if (!want.has(id)) { b.remove(); ui.nodes.delete(id); }
  for (const [id, [x, y, w, h, label, act]] of want) {
    let b = ui.nodes.get(id); if (!b) { b = button(label, x, 0, w, h, () => { if (!ui.dragged) act(); }); ui.nodes.set(id, b); }
    b.style.top = y + "px";
  }
}
function drawMap(dt) {
  if (ui.goal !== null) { const d = ui.goal - ui.scroll; ui.scroll += calm() ? d : d * Math.min(1, dt / 90); if (Math.abs(d) < 1) { ui.scroll = ui.goal; ui.goal = null; } }
  else if (!ui.hold) { ui.scroll += ui.fling * dt; ui.fling *= Math.exp(-dt / 420); if (Math.abs(ui.fling) < 0.01) ui.fling = 0; }
  const most = (RUN_LENGTH + 1) * STEP; if (ui.scroll < STEP || ui.scroll > most) { ui.scroll = Math.max(STEP, Math.min(most, ui.scroll)); ui.fling = 0; }
  placeNodes();
  const low = Math.max(1, Math.floor((ui.scroll - vh * 0.4) / STEP)), high = Math.min(RUN_LENGTH, Math.ceil((ui.scroll + vh * 0.66) / STEP)), rx = railX(), own = goldOn(), here = place(save.top), next = nextRung();
  const climbedTo = next === null ? RUN_LENGTH : (next % RUNGS) * RUNGS; // the ladder is lit up to the last rung climbed
  const line = (pts, colour, wide) => { g.strokeStyle = colour; g.lineWidth = wide; g.beginPath(); pts.forEach(([x, y], i) => (i ? g.lineTo(x, y) : g.moveTo(x, y))); g.stroke(); };
  g.save(); g.beginPath(); g.rect(0, TOP, vw, vh - TOP - FOOT); g.clip();
  for (let d = low; d <= high; d++) { // path first, nodes over the top
    const x = pathX(d) + 36, y = mapY(d), nx = d === RUN_LENGTH ? 46 + (vw - 150) / 2 : pathX(d + 1) + 36, done = d < here || runDone();
    line([[x, y], [x, y - STEP / 2], [nx, y - STEP / 2], [nx, y - STEP]], done ? MID : "#26362e", done ? 4 : 2);
  }
  if (ladderShown()) for (let d = Math.max(RUNGS, low - 1); d < Math.min(RUN_LENGTH, high + 1); d++) {
    const y = mapY(d), colour = own && d < climbedTo ? GILT : own ? GILT3 : "#3b2c0e";
    line([[rx - 17, y], [rx - 17, y - STEP]], colour, 3); line([[rx + 17, y], [rx + 17, y - STEP]], colour, 3);
    for (const q of [0.25, 0.5, 0.75]) line([[rx - 17, y - STEP * q], [rx + 17, y - STEP * q]], colour, 2);
  }
  for (let d = low; d <= high; d++) {
    const n = first() + d, x = pathX(d), y = mapY(d), at = n === save.top && !runDone(), open = n <= save.top, stars = save.stars[n] || 0;
    if (at && !calm()) { const k = (now / 900) % 1; g.globalAlpha = 1 - k; g.strokeStyle = GREEN; g.lineWidth = 2; g.strokeRect(x - k * 12, y - 17 - k * 12, 72 + k * 24, 34 + k * 24); g.globalAlpha = 1; }
    g.fillStyle = at ? GREEN : open ? DARK : "#070c09"; g.fillRect(x, y - 17, 72, 34); g.strokeStyle = at ? "#ffffff" : open ? MID : "#26362e"; g.lineWidth = 1.5; g.strokeRect(x, y - 17, 72, 34);
    text(String(d), x + 36, y + (stars ? 2 : 6), 18, at ? "#001a0c" : open ? GREEN : FAINT, BIG, "center"); if (stars) text("+".repeat(stars).padEnd(3, "."), x + 36, y + 13, 11, at ? "#001a0c" : stars === 3 ? AMBER : BONE, CODE, "center");
    if (d % RUNGS || !ladderShown()) continue;
    const k = n / RUNGS - 1, ready = goldOpen(k), got = own && save.goldStars[k], reached = own && reach(k);
    g.setLineDash(reached ? [] : [4, 5]); line([[x + 73, y], [rx - 27, y]], reached ? GILT : GILT3, reached ? 3 : 2); g.setLineDash([]);
    g.save(); g.translate(rx, y); g.rotate(Math.PI / 4); if (ready && !got && !calm()) { const q = 1 + 0.12 * Math.sin(now / 160); g.scale(q, q); }
    g.fillStyle = ready && !got ? GILT : got ? "#4a3408" : "#0d0902"; g.fillRect(-19, -19, 38, 38); g.strokeStyle = ready ? "#fff0b8" : own ? GILT2 : GILT3; g.lineWidth = 2; g.strokeRect(-19, -19, 38, 38); g.restore();
    text(String(d / RUNGS), rx, y + (got ? 2 : 6), 18, ready && !got ? "#241800" : ready ? GILT : own ? GILT2 : "#7a5a1c", BIG, "center"); if (got) text("+".repeat(got).padEnd(3, "."), rx, y + 13, 10, GILT, CODE, "center");
  }
  { // the block at the top of the run
    const y = mapY(RUN_LENGTH + 1), w = vw - 150, ready = runDone(); if (y > TOP - 40) {
      g.fillStyle = ready ? GREEN : "#070c09"; g.fillRect(46, y - 22, w, 44); g.strokeStyle = ready ? "#ffffff" : "#26362e"; g.lineWidth = 2; g.strokeRect(46, y - 22, w, 44);
      text(save.top >= LAST_LEVEL ? "THE END" : "PRESTIGE " + (prestige() + 1), 46 + w / 2, y + 7, 20, ready ? "#001a0c" : FAINT, BIG, "center");
    }
  }
  g.restore();
  text("$ cat /dev/levels", 20, 36, 13, BONE); text("level " + here + " of 100", 20, 56, 12, DIM); chevrons(vw / 2 + 12, 52, prestige(), 22);
  if (ladderShown()) { text("NGX", vw - 20, 40, 18, own ? GILT : GILT2, BIG, "right"); text(own ? (next === null ? "all climbed" : "rung " + (next % RUNGS + 1) + "/10") : "locked", vw - 20, 56, 11, own ? GILT2 : GILT3, CODE, "right"); }
  text("EXIT", 57, vh - 32, 18, GREEN, BIG, "center"); if (Math.abs(ui.scroll - place(save.top) * STEP) > vh * 0.45) text("JUMP", vw - 57, vh - 32, 18, GREEN, BIG, "center");
  const { count } = leftBehind(); if (count) { text(count + (count === 1 ? " RUNG" : " RUNGS"), vw / 2, vh - 38, 18, GILT, BIG, "center"); text("left behind", vw / 2, vh - 22, 11, GILT2, CODE, "center"); }
  if (ui.note && now - ui.noteAt < 2600) { g.font = "12px " + CODE; const w = Math.min(vw - 30, g.measureText(ui.note).width + 24); g.fillStyle = GILT; g.fillRect((vw - w) / 2, vh - FOOT - 36, w, 28); text(ui.note, vw / 2, vh - FOOT - 18, 12, "#241800", CODE, "center"); }
}
// Gold levels dress the whole monitor: the case, the glass edge, and code running behind the board.
const dress = gold => $("case").classList.toggle("gold", gold);
// The code scrolls a whole line at a time, like a real terminal. Each new line is added to a picture once, then reused.
const GAP = 15, rain = { at: 0, heat: 0, stale: true, lines: [], text: document.createElement("canvas"), pic: document.createElement("canvas") };
const rainLine = () => ({ a: codeLine(), b: codeLine(), lit: Math.random() < 0.16, x: 8 + Math.random() * vw * 0.3 });
function rainText(q, l, y) {
  q.font = "12px " + CODE; q.fillStyle = l.lit ? GILT : GILT2; q.globalAlpha = l.lit ? 0.75 : 0.55; q.fillText(l.a, l.x, y); const x = l.x + l.a.length * 7.3 + 24; if (x < vw) q.fillText(l.b, x, y); q.globalAlpha = 1;
}
function paintRain(added) {
  const { text: t, pic } = rain, rows = Math.ceil(vh / GAP) + 1, step = Math.round(GAP * dpr), q = t.getContext("2d");
  while (rain.lines.length < rows) rain.lines.push(rainLine());
  if (rain.stale) { rain.stale = false; t.width = vw * dpr; t.height = rows * step; q.scale(dpr, step / GAP); rain.lines.length = rows; rain.lines.forEach((l, i) => rainText(q, l, (i + 1) * GAP - 3)); }
  else for (; added > 0; added--) {
    rain.lines.shift(); rain.lines.push(rainLine()); q.save(); q.setTransform(1, 0, 0, 1, 0, 0); q.globalCompositeOperation = "copy"; q.drawImage(t, 0, -step); q.restore(); rainText(q, rain.lines.at(-1), rows * GAP - 3);
  }
  // Everything behind the tiles that only changes with the text: shading, the dark squares and the gold edge.
  pic.width = vw * dpr; pic.height = vh * dpr; const p = pic.getContext("2d", { alpha: false }); p.fillStyle = "#010403"; p.fillRect(0, 0, pic.width, pic.height); p.drawImage(t, 0, 0); p.scale(dpr, dpr);
  const shade = (y, h, up) => { const f = p.createLinearGradient(0, y, 0, y + h); f.addColorStop(up ? 1 : 0, "rgba(6,4,0,.93)"); f.addColorStop(up ? 0.2 : 0.8, "rgba(6,4,0,.86)"); f.addColorStop(up ? 0 : 1, "rgba(6,4,0,0)"); p.fillStyle = f; p.fillRect(0, y, vw, h); };
  shade(0, 128 * bd.z, false); shade(bd.y + bd.s * H, vh - bd.y - bd.s * H, true); p.strokeStyle = GILT; p.lineWidth = 3; p.strokeRect(5, 4, vw - 10, vh - 8);
}
function drawRain(dt) {
  rain.heat *= Math.exp(-dt / 420); if (!calm()) rain.at += dt / (rain.heat > 0.15 ? 60 : 150);
  const added = Math.floor(rain.at); rain.at -= added; if (rain.stale || added) paintRain(added);
  g.drawImage(rain.pic, 0, 0, vw, vh);
  if (rain.heat > 0.03) { g.globalCompositeOperation = "lighter"; g.globalAlpha = rain.heat * 0.5; g.drawImage(rain.text, 0, 0, vw, rain.text.height / dpr); g.globalAlpha = 1; g.globalCompositeOperation = "source-over"; g.strokeStyle = GILT; g.lineWidth = 3 + rain.heat * 5; g.strokeRect(5, 4, vw - 10, vh - 8); }
}

// ---------- Playing ----------
let ahead = [], game = null, view = new Map(), enc = [], hud = null, pick = -1, cursor = -1, queued = null, idle = 0, hint = null, losses = { n: -1, count: 0 }, cheated = false, log = [];
const parts = [], pops = [], beams = [];
const X = i => i % W, Y = i => (i / W) | 0;
// What a projector with no vents has to say for itself.
const GRUMBLES = ["// do not cover the vents", "// fan at 100%. it has always been at 100%", "// lamp over temp. ignoring", "// that smell is normal", "// belt slipped. carrying on", "// let it cool down. or don't"];
const grumble = () => put(GRUMBLES[(Math.random() * GRUMBLES.length) | 0]);
const put = s => { log.push(s); if (log.length > 3) log.shift(); };
const fresh = (t, i, y = Y(i)) => { const v = { t, c: t.c, sp: t.sp, lock: t.lock, x: X(i), y, tx: X(i), ty: Y(i), v: 0, squash: 0, pop: 0, size: 1 }; view.set(t.id, v); return v; };

function level(n, from = null) {
  $("code").hidden = true;
  const L = makeLevel(n), back = from && Game.unpack(L, from, (Math.random() * 2 ** 32) >>> 0); run++; dress(Boolean(L.gold));
  game = back || new Game(L, (Math.random() * 2 ** 32) >>> 0); scene = "play"; taps.textContent = "";
  view.clear(); parts.length = pops.length = beams.length = 0; enc = game.enc.slice(); pick = cursor = -1; queued = null; hint = null; cheated = Boolean(back && from.cheated);
  hud = { n, moves: game.moves, score: game.score, shown: game.score, bump: 0, goals: game.goals.map(q => ({ ...q, bump: 0 })) };
  log = []; put("> connect " + name(n).toLowerCase() + (L.gold ? " // GOLD" : L.hard ? " // HARD" : "") + " .. OK"); put(back ? "> picked up where you left off." : n === 1 ? "> swipe a tile. line up three." : n === 3 ? "> match on the lit cells to decrypt them." : n === 6 ? "> chained tiles will not move. match them." : L.gold ? "> gold is wild. swipe it into a pair." : "> par " + L.par + ". you get " + L.moves + ".");
  button("Quit to menu", vw - 76, 4, 72, 56, () => { SFX.pick(); home(); });
  game.cells.forEach((t, i) => { if (t) { const v = fresh(t, i, Y(i) - H - 1 - X(i) * 0.35 - Math.random() * 0.5); v.ty = Y(i); } });
  // Work out what comes next while the player is thinking, so winning never stutters.
  const soon = nextRung(); ahead = [L.gold ? save.top : Math.min(LAST_LEVEL, n + 1)]; if (goldOn() && soon !== null) ahead.push(GOLD_BASE + soon); if (L.gold && (n - GOLD_BASE) % RUNGS < RUNGS - 1) ahead.push(n + 1);
  say(name(n) + ". " + goalText(L) + " in " + game.moves + " moves");
  SFX.degauss(); if (!calm()) { fx.wobble = 1; fx.split = 0.008; }
  busy = true; const mine = run; settled().then(() => { if (mine !== run) return; if (back && game.won) win(mine); else if (back && game.moves <= 0) lose(mine); else { busy = false; idle = now; } });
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
  const steps = game.play(a, b); hud.moves = game.moves; park();
  if (game.moves === 5 && !game.won) { SFX.low(); put("> warning: 5 moves left"); }
  else if (game.moves === 1 && !game.won) { SFX.low(); put("> warning: last move"); }
  await act(steps, mine); if (mine !== run) return;
  if (game.won) return win(mine);
  if (game.moves <= 0) return lose(mine);
  busy = false; idle = now;
  if (queued) { const q = queued; queued = null; if (game.legal(...q)) swap(...q); }
}

// The first time each special is built in a session, the log says what it does. Nothing is saved.
const taught = new Set();
function teach(t) {
  const kind = t.c === ROOT ? "root" : t.sp === SP.BOMB ? "bomb" : t.sp ? "line" : null;
  if (!kind || taught.has(kind)) return; taught.add(kind);
  put({ line: "> line_blaster compiled. swap it to fire.", bomb: "> bomb.o linked. clears 3x3.", root: "> root: swap it with any colour." }[kind]);
}
const at = i => { for (const v of view.values()) if (v.tx === X(i) && v.ty === Y(i) && !v.dieAt) return v; return null; };
// Act out what the engine did, one link of the chain at a time.
async function act(steps, mine) {
  for (const s of steps) {
    if (mine !== run) return;
    if (s.shuffle) {
      put("> no moves. shuffle()"); SFX.root();
      s.cells.forEach((t, i) => { if (!t) return; const v = view.get(t.id) || fresh(t, i); v.c = t.c; v.tx = X(i); v.ty = Y(i); v.slide = true; });
      await wait(260); continue;
    }
    if (s.gold?.length) { // the whole match turns to gold, holds, then shatters
      const from = s.gold.find(i => at(i)?.c === GOLD) ?? s.gold[0]; SFX.gold(s.gold.length); put("> gold(" + s.gold.length + ") // wild"); rain.heat = 1;
      for (const i of s.gold) { const v = at(i); if (v) v.gildAt = now + (Math.abs(X(i) - X(from)) + Math.abs(Y(i) - Y(from))) * 55; }
      await wait(780); if (mine !== run) return; SFX.goldBreak(); grow(0.9); shake(4);
    }
    let longest = 0; const centre = s.cleared[0]?.i ?? 24;
    for (const b of s.blasts) { beams.push({ ...b, at: now, colour: b.kind === "root" ? COLOURS[b.c] : GREEN }); SFX[b.kind === "row" || b.kind === "col" ? "line" : b.kind === "bomb" ? "bomb" : "root"](); }
    const big = s.blasts.length, from = big ? s.blasts[0].i : centre;
    for (const { i, tile } of s.cleared) {
      const v = view.get(tile.id); if (!v) continue;
      const late = big ? Math.min(220, (Math.abs(X(i) - X(from)) + Math.abs(Y(i) - Y(from))) * 20) : 0;
      v.dieAt = now + late; longest = Math.max(longest, late);
    }
    for (const i of s.unlocked) { const v = view.get(game.cells[i]?.id) || [...view.values()].find(q => q.lock && q.tx === X(i) && q.ty === Y(i)); if (v) v.lock = 0; burst(i, WIRE, 10); SFX.unlock(); }
    for (const i of s.decrypted) { enc[i]--; burst(i, "#bfffe0", 5); SFX.decrypt(); }
    SFX.match(s.chain, s.cleared.length);
    for (const q of hud.goals) {
      const n = q.type === "score" ? s.points : q.type === "collect" ? s.counted[q.c] : q.type === "decrypt" ? s.decrypted.length : s.unlocked.length;
      if (n && q.left > 0) { q.left = Math.max(0, q.left - n); q.bump = 1; if (!q.left) { put("> goal met: " + (q.type === "collect" ? NAMES[q.c] : q.type)); SFX.made(); } }
    }
    hud.score += s.points; hud.bump = 1;
    pops.push({ x: X(centre) + 0.5, y: Y(centre) + 0.5, at: now, s: "+0x" + s.points.toString(16).toUpperCase(), size: 15 + Math.min(16, s.chain * 3) });
    if (s.chain > 1) pops.push({ x: W / 2, y: H / 2 - 0.4, at: now, s: ["", "", "CHAIN 2", "CHAIN 3", "OVERFLOW", "STACK SMASH", "CORE DUMP", "KERNEL PANIC"][Math.min(7, s.chain)], size: 24 + s.chain * 3, word: true });
    put("> free(0x" + (s.cleared.length * 64).toString(16) + ") x" + s.cleared.length + (s.chain > 1 ? " chain " + s.chain : "") + (big ? " // " + s.blasts.map(b => b.kind).slice(0, 3).join("+") : ""));
    if (s.chain === 4 || s.chain === 7) grumble();
    if ((s.chain > 3 || big > 1) && !calm()) fx.wobble = Math.max(fx.wobble, Math.min(0.32, 0.05 * s.chain + 0.04 * big)); // the picture flinches
    shake(1 + s.chain * 1.1 + big * 3); grow(0.12 * s.chain + big * 0.45); if (big && !calm()) freeze = Math.max(freeze, 38 + Math.min(40, big * 12));
    else if (s.chain >= 4 && !calm()) freeze = Math.max(freeze, 20 + Math.min(32, s.chain * 4)); // a long chain makes the projector skip a frame
    for (const m of s.made) { const v = fresh(m.tile, m.i); v.pop = 1; v.wait = now + 90; SFX.made(); teach(m.tile); }
    await wait(Math.max(110 - s.chain * 6, 70) + longest); if (mine !== run) return;
    for (const f of s.falls) { const v = view.get(f.id); if (v) { v.tx = X(f.to); v.ty = Y(f.to); } }
    for (const f of s.spawns) { const v = fresh(f.tile, f.to, Y(f.to)); let top = 0; while (top < H - 1 && !game.mask[top * W + X(f.to)]) top++; v.y = top - f.up - 0.2; }
    await settled();
  }
}
function burst(i, colour, n) {
  if (calm()) n = Math.ceil(n / 3); else if (pace.q > 1) n = Math.ceil(n / 2);
  for (let k = 0; k < n && parts.length < 300; k++) {
    const side = Math.random() < 0.5 ? -1 : 1, v = 1 + Math.random() * 9, bit = k % 4 === 0; // torn scan lines, and a few dead bits that drop
    parts.push({ x: X(i) + 0.5, y: Y(i) + 0.5, vx: bit ? side * v * 0.15 : side * v, vy: 0, born: now, life: bit ? 420 + Math.random() * 300 : 120 + Math.random() * 200, colour, s: bit ? (Math.random() < 0.5 ? "0" : "1") : "", size: 5 + Math.random() * 16 });
    if (!bit) parts.at(-1).y += Math.random() * 0.8 - 0.4;
  }
}
async function win(mine) {
  const L = game.level, spare = game.moves, n = hud.n;
  await wait(120); if (mine !== run) return;
  put("> root access. flushing " + spare + " moves"); const f = game.flush();
  for (let k = 0; k < f.armed.length; k++) { const v = view.get(f.ids[k]); if (v) { v.sp = v.t.sp; v.pop = 0.6; } SFX.arm(k); hud.moves = Math.max(0, hud.moves - 1); hud.score += 128; await wait(38); if (mine !== run) return; }
  hud.moves = 0; await act(f.steps, mine); if (mine !== run) return;
  const stars = spare >= L.moves * 0.3 ? 3 : spare >= L.moves * 0.12 ? 2 : 1, last = place(n) === RUN_LENGTH;
  const k = n - GOLD_BASE, had = nextRung(), was = had !== null && goldOpen(had), before = (L.gold ? save.goldStars[k] : save.stars[n]) || 0;
  if (L.gold) { save.goldStars[k] = Math.max(save.goldStars[k] || 0, stars); save.gold = Math.max(save.gold, k + 1); }
  else { save.stars[n] = Math.max(save.stars[n] || 0, stars); if (place(n) < RUN_LENGTH) save.top = Math.max(save.top, n + 1); } // after level 100 you choose when to prestige
  save.score += game.score; keep(); unpark();
  const up = nextRung(), rung = up !== null && goldOpen(up) ? { word: "GOLD LEVEL", gold: true, note: name(GOLD_BASE + up) + ": " + goalText(makeLevel(GOLD_BASE + up)), act: () => level(GOLD_BASE + up) } : null;
  losses = { n: -1, count: 0 }; SFX.win(); grow(1.2); shake(6); await wait(260); if (mine !== run) return;
  const rating = ["rating " + "+".repeat(stars).padEnd(3, ".") + "   score " + game.score + "   spare moves " + spare, BONE];
  const better = before && stars > before ? ["// rating up: " + "+".repeat(before).padEnd(3, ".") + " -> " + "+".repeat(stars).padEnd(3, "."), BONE] : null;
  if (L.gold) {
    const main = runDone() ? again() : { word: "NEXT LEVEL", note: name(save.top) + ": " + goalText(makeLevel(save.top)), act: () => level(save.top) };
    if (k < prestige() * RUNGS) { // a rung from an earlier run: offer the next one left behind, this run's first
      const { next, count } = leftBehind(), same = next.findIndex(q => Math.floor(q / RUNGS) === Math.floor(k / RUNGS)), more = next[Math.max(0, same)];
      menu([[name(n) + " OWNED", GILT, 20], rating, [count ? rungs(count) + " still behind you." : "nothing left behind.", GILT]], [
        ...(next.length ? [{ word: "GOLD LEVEL", gold: true, note: name(GOLD_BASE + more) + ": " + goalText(makeLevel(GOLD_BASE + more)), act: () => level(GOLD_BASE + more) }] : []), main, { word: "MAP", act: () => map() },
      ], GILT);
      return;
    }
    menu([[name(n) + " OWNED", GILT, 20], rating, rung ? ["", DIM] : up === null ? ["ladder climbed. all ten.", GILT] : ["next rung: beat level " + place(gate(up)), GILT]], [rung || main, { word: "MAP", act: () => map() }, rung ? main : { word: "REPLAY", act: () => level(n) }], GILT);
    return;
  }
  menu([[name(n) + " OWNED", GREEN, 22], rating, ...(better ? [better] : [])], [
    last ? again() : { word: "NEXT LEVEL", note: name(n + 1) + ": " + goalText(makeLevel(n + 1)), act: () => level(n + 1) },
    rung && !was ? rung : { word: "REPLAY", act: () => level(n) }, { word: "EXIT", act: home },
  ]);
}
async function lose(mine) {
  const n = hud.n, short = game.goals.filter(q => q.left > 0).map(q => q.left + " " + (q.type === "collect" ? NAMES[q.c] : q.type === "score" ? "POINTS" : q.type === "decrypt" ? "CELLS" : "LOCKS")).join(" + ");
  losses = { n, count: losses.n === n ? losses.count + 1 : 1 }; SFX.lose(); put("> segfault"); grumble(); fx.split = calm() ? fx.split : 0.009; await wait(620); if (mine !== run) return; unpark();
  const help = losses.count >= 2 && !cheated;
  menu([["SEGFAULT", "#ff6262", 22], ["short by " + short, BONE]], [
    { word: "RETRY", note: name(n) + ": " + goalText(game.level), act: () => level(n) },
    help ? { word: "INJECT +5", note: "same board. once.", act: inject } : { word: "LEVELS", act: () => map() },
    { word: "EXIT", act: home },
  ], game.level.gold ? GILT : GREEN);
}
function inject() {
  dress(Boolean(game.level.gold));   cheated = true; run++; scene = "play"; taps.textContent = ""; game.moves = hud.moves = 5; park(); put("> moves += 5"); busy = false; idle = now; SFX.degauss();
  button("Quit to menu", vw - 76, 4, 72, 56, () => { SFX.pick(); home(); });
}

// ---------- Drawing the level ----------
function drawHud() {
  const z = bd.z, wide = vw / z; g.save(); g.scale(z, z); chevrons(wide - 84, 38, prestige(), 22);
  const LIT = game.level.gold ? GILT : GREEN; let x = 16 + text("level(", 16, 32, 13, DIM); x += text(isGold(hud.n) ? "GOLD " + ((hud.n - GOLD_BASE) % RUNGS + 1) : String(place(hud.n)), x, 32, 16, game.level.hard && !game.level.gold ? AMBER : LIT, BIG); text(") {", x + 2, 32, 13, DIM);
  text("^C", wide - 20, 34, 17, BONE, BIG, "right");
  x = 32 + text("while (moves > ", 32, 58, 13, DIM); const low = hud.moves <= 5;
  text(String(hud.moves), x, 61, low ? 27 : 24, low ? (Math.sin(now / 130) > 0 || calm() ? "#ff6262" : "#8f3434") : LIT, BIG);
  hud.goals.forEach((q, i) => {
    const y = 82 + i * 18, done = q.left <= 0; q.bump = Math.max(0, q.bump - 0.07); let px = 48;
    if (q.type === "score") {
      px += text("score(", px, y, 12, done ? FAINT : DIM); px += text("0x" + q.n.toString(16).toUpperCase(), px, y + 1, 15 + q.bump * 5, done ? FAINT : "#ffffff", BIG); px += text(");", px + 1, y, 12, done ? FAINT : DIM) + 8;
      if (done) text("// done", px, y, 12, GREEN); else text("// " + Math.floor((1 - q.left / q.n) * 100) + "%", px, y, 12, GILT); return;
    }
    if (q.type === "collect") { px += text("purge(", px, y, 12, done ? FAINT : DIM); g.globalAlpha = done ? 0.35 : 1; g.drawImage(sprites[q.c], px, y - 12, 15, 15); g.globalAlpha = 1; px += 20; px += text(NAMES[q.c] + ", ", px, y, 12, done ? FAINT : COLOURS[q.c]); }
    else px += text(q.type + "(" + (q.type === "decrypt" ? "cells" : "chains") + ", ", px, y, 12, done ? FAINT : q.type === "unlock" ? "#ff6262" : "#bfffe0");
    px += text(done ? "0" : String(q.left), px, y + 1, 15 + q.bump * 7, done ? FAINT : "#ffffff", BIG); px += text(");", px + 1, y, 12, done ? FAINT : DIM); if (done) text("// done", px + 8, y, 12, GREEN);
  });
  hud.shown += (hud.score - hud.shown) * 0.16; hud.bump = Math.max(0, hud.bump - 0.06); const by = (bd.y + bd.s * H) / z;
  text("0x" + Math.round(hud.shown).toString(16).toUpperCase().padStart(6, "0"), wide - 16, by + 26, 16 + hud.bump * 5, LIT, BIG, "right");
  log.forEach((s, i) => text(s.slice(0, Math.floor((wide - (i ? 24 : 120)) / 6.7)), 16, by + 24 + i * 15, 11, i === log.length - 1 ? BONE : DIM));
  g.restore();
}
function drawBoard(dt) {
  const s = bd.s; g.save(); g.translate(bd.x + (Math.random() - 0.5) * kick, bd.y + (Math.random() - 0.5) * kick);
  for (let i = 0; i < N; i++) {
    if (!game.mask[i]) continue; const x = X(i) * s, y = Y(i) * s;
    g.fillStyle = game.level.gold ? ((X(i) + Y(i)) % 2 ? "rgba(18,12,2,.8)" : "rgba(28,19,4,.8)") : "#000"; g.fillRect(x, y, s, s);
    if (enc[i]) { g.fillStyle = enc[i] > 1 ? "#9dffd6" : "#35b982"; g.fillRect(x + 1, y + 1, s - 2, s - 2); g.fillStyle = "#03110a"; for (let k = 2; k < s; k += 4) g.fillRect(x + 1, y + k, s - 2, 1); }
  }
  // The board's own little screen: the thin bowed frame from the original.
  const fw = s * W, fh = s * H, p = 5, bow = 9; g.beginPath(); g.moveTo(-p, -p + 2); g.quadraticCurveTo(fw / 2, -p - bow, fw + p, -p + 2); g.quadraticCurveTo(fw + p + bow, fh / 2, fw + p, fh + p - 2); g.quadraticCurveTo(fw / 2, fh + p + bow, -p, fh + p - 2); g.quadraticCurveTo(-p - bow, fh / 2, -p, -p + 2); g.closePath();
  g.strokeStyle = game.level.gold ? "rgba(255,210,74,.18)" : GREEN + "29"; g.lineWidth = 6; g.stroke(); g.strokeStyle = game.level.gold ? GILT2 : MID; g.lineWidth = 1.5; g.stroke();
  g.beginPath(); g.rect(-3, 0, s * W + 6, s * H + 3); g.save(); g.clip();
  for (const [id, v] of view) {
    if (v.dieAt && now >= v.dieAt) { burst(Math.round(v.ty) * W + Math.round(v.tx), v.gildAt ? GILT : COLOURS[v.c], v.gildAt ? 20 : v.sp ? 12 : 7); parts.push({ x: v.x + 0.5, y: v.y + 0.5, vx: 0, vy: 0, born: now, life: 150, colour: v.gildAt ? GILT : COLOURS[v.c], off: true }); view.delete(id); continue; }
    if (v.slide) { const k = Math.min(1, dt / 34); v.x += (v.tx - v.x) * k; v.y += (v.ty - v.y) * k; if (Math.abs(v.x - v.tx) + Math.abs(v.y - v.ty) < 0.02) { v.x = v.tx; v.y = v.ty; v.slide = false; } }
    else if (v.y < v.ty) { v.v += dt * 0.00013; v.y += v.v * dt; if (v.y >= v.ty) { v.y = v.ty; v.squash = Math.min(1, v.v * 32); v.tear = Math.random() - 0.5; if (v.v > 0.008) SFX.land(v.ty); v.v = 0; } }
    else { v.y = v.ty; v.v = 0; }
    v.squash *= Math.exp(-dt / 34); v.pop *= Math.exp(-dt / 60);
    if (v.wait && now < v.wait && v.pop > 0.97) continue;
    const i = v.ty * W + v.tx, dying = v.dieAt ? 1 : 0, picked = pick === i, inset = enc[i] && !v.v ? 0.78 : 0.89; // the original leaves a clear gap between tiles
    // Nothing bounces. Tiles land hard and slip sideways for a frame like a bad sync. New ones open from a line, like a tube warming up.
    let w = s * inset * (1 + v.pop * 0.12 + (picked ? 0.05 : 0)), h = s * inset * (1 - v.pop * 0.85 + (picked ? 0.05 : 0)), x = (v.x + 0.5) * s + (calm() ? 0 : v.squash * (v.tear || 0) * s * 0.3), y = (v.y + 0.5) * s;
    if (v.nudgeAt) { const k = (now - v.nudgeAt) / 130; if (k >= 1) v.nudgeAt = 0; else { x += v.nudge[0] * s * Math.sin(k * 3.14); y += v.nudge[1] * s * Math.sin(k * 3.14); } }
    if (hint && hint.includes(i)) { const k = Math.sin(now / 110) * 0.07; x += (hint[0] === i ? X(hint[1]) - X(i) : X(hint[0]) - X(i)) * s * k; y += (hint[0] === i ? Y(hint[1]) - Y(i) : Y(hint[0]) - Y(i)) * s * k; }
    const gilt = v.gildAt && now >= v.gildAt ? Math.min(1, (now - v.gildAt) / 140) : 0;
    if (gilt) { if (!calm()) x += (Math.random() - 0.5) * 2.4 * gilt; /* it strains rather than swells */ }
    x -= w / 2; y -= h / 2; const tuck = v.lock ? 0.13 : 0, pic = gilt >= 0.5 ? GOLD : v.c, tx = x + w * tuck, ty = y + h * tuck, tw = w * (1 - 2 * tuck);
    if (!gilt && v.squash < 0.01 && v.pop < 0.01 && !picked) { const k = tileAt(pic, s * inset * (1 - 2 * tuck)); g.drawImage(k, Math.round(tx * dpr) / dpr, Math.round(ty * dpr) / dpr, k.width / dpr, k.height / dpr); }
    else g.drawImage(sprites[pic], tx, ty, tw, h * (1 - 2 * tuck));
    if (gilt) { g.globalAlpha = gilt < 1 ? 0.9 * Math.sin(gilt * Math.PI) : 0.12 + 0.1 * Math.sin(now / 60 + i); g.fillStyle = "#fff6d0"; g.fillRect(x, y, w, h); g.globalAlpha = 1; }
    if (v.c === GOLD && !calm()) { const k = ((now + i * 90) % 2400) / 420; if (k < 1) { g.globalAlpha = 0.55; g.fillStyle = "#fffbe6"; g.fillRect(x, y + h * k, w, 2); g.globalAlpha = 1; } } // one slow scan line, no twinkle
    if (v.sp) special(v.sp, x, y, w, h);
    if (v.c === ROOT) { g.strokeStyle = "#ffffff"; g.lineWidth = 1 + 1.5 * (0.5 + 0.5 * Math.sin(now / 120)); g.strokeRect(x + 2, y + 2, w - 4, h - 4); }
    if (v.lock) { // a red wireframe cage round a smaller tile, so its colour still reads
      g.strokeStyle = "#000"; g.lineWidth = 4; cage(x, y, w, h); g.strokeStyle = WIRE; g.lineWidth = 1.8; g.setLineDash([6, 3]); cage(x, y, w, h); g.setLineDash([]); g.strokeRect(x, y, w, h);
    }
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
    if (p.off) { const q = 1 - a; g.globalAlpha = q; g.fillStyle = "#fff"; g.fillRect((p.x - 0.45 * q) * s, p.y * s - 1.5, 0.9 * q * s, 3); g.fillStyle = p.colour; g.fillRect((p.x - 0.45) * s, p.y * s - s * 0.4 * q * q, 0.9 * s, s * 0.8 * q * q * 0.35); continue; } // switched off: it folds into a bright line
    if (p.s) p.vy += dt * 0.03; p.x += p.vx * dt / 1000; p.y += p.vy * dt / 1000; g.globalAlpha = 1 - a * a; g.fillStyle = p.colour;
    if (p.s) text(p.s, p.x * s, p.y * s, 13, p.colour, BIG, "center"); else g.fillRect(p.x * s - p.size / 2, Math.round(p.y * s), p.size, 2);
  }
  for (let k = pops.length - 1; k >= 0; k--) {
    const p = pops[k], a = (now - p.at) / (p.word ? 720 : 620); if (a >= 1) { pops.splice(k, 1); continue; }
    if (!calm() && a < 0.16 && Math.random() < 0.35) continue; // stutters on, no bounce
    const size = p.size; g.font = size + "px " + BIG; const half = Math.min(s * W / 2, g.measureText(p.s).width / 2), x = Math.max(half, Math.min(s * W - half, p.x * s)), y = p.y * s - a * 34;
    g.globalAlpha = Math.min(1, (1 - a) * 2.6); g.textAlign = "center"; g.lineWidth = 6; g.strokeStyle = "#000"; g.strokeText(p.s, x, y); text(p.s, x, y, size, p.word ? "#fff" : GREEN, BIG, "center");
  }
  g.globalAlpha = 1; g.restore();
}
const cage = (x, y, w, h) => { g.beginPath(); g.moveTo(x, y); g.lineTo(x + w, y + h); g.moveTo(x + w, y); g.lineTo(x, y + h); g.stroke(); };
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
  const r = face().getBoundingClientRect(), [u, v] = tube.live ? curve((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height, fx.bend) : [(e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height];
  const x = Math.floor((u * vw - bd.x) / bd.s), y = Math.floor((v * vh - bd.y) / bd.s), i = y * W + x; return x >= 0 && x < W && y >= 0 && y < H && game?.mask[i] ? i : -1;
};
let down = null, drag = null;
$("tube").addEventListener("pointerdown", e => { if (scene !== "map") return; unlock(); drag = { y: e.clientY, from: ui.scroll, last: e.clientY, at: performance.now() }; ui.hold = true; ui.dragged = false; ui.fling = 0; ui.goal = null; });
addEventListener("pointermove", e => {
  if (!drag || scene !== "map") return; const d = e.clientY - drag.y, t = performance.now(); if (!ui.dragged && Math.abs(d) < 9) return;
  ui.dragged = true; ui.scroll = drag.from + d; const v = (e.clientY - drag.last) / Math.max(8, t - drag.at); ui.fling = ui.fling * 0.5 + v * 0.5; drag.last = e.clientY; drag.at = t;
});
const letGo = () => { if (!drag) return; if (performance.now() - drag.at > 90 || calm()) ui.fling = 0; drag = null; ui.hold = false; }; addEventListener("pointerup", letGo); addEventListener("pointercancel", letGo);
addEventListener("wheel", e => { if (scene === "map") { ui.goal = null; ui.scroll -= e.deltaY; } }, { passive: true });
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
  unlock();
  if (scene === "map") { const d = { ArrowUp: 1, ArrowDown: -1, PageUp: 7, PageDown: -7 }[e.key]; if (e.key === "Escape") home(); else if (d) { e.preventDefault(); ui.goal = Math.max(STEP, Math.min((RUN_LENGTH + 1) * STEP, (ui.goal ?? ui.scroll) + d * STEP)); } return; }
  ui.dragged = false; if (scene !== "play") return; if (e.key === "Escape" || (e.ctrlKey && e.key === "c")) { home(); return; }
  const d = { ArrowLeft: -1, ArrowRight: 1, ArrowUp: -W, ArrowDown: W }[e.key]; if (!d && e.key !== "Enter" && e.key !== " ") return; if (e.target.closest?.("button") && !d) return; e.preventDefault();
  if (cursor < 0) { cursor = 24; while (!game.mask[cursor]) cursor++; return; } if (!d) { pick = pick === cursor ? -1 : cursor; SFX.pick(); return; }
  const to = cursor + d; if (to < 0 || to >= N || (Math.abs(d) === 1 && Y(to) !== Y(cursor)) || !game.mask[to]) return; if (pick >= 0) swap(pick, to); cursor = to;
  const t = game.cells[to]; if (t) say(NAMES[t.c] + (t.lock ? " chained" : ""));
});

// ---------- The loop ----------
let before = 0, wasStill = false, felt = -1, lamp = 0;
function frame(t) {
  requestAnimationFrame(frame);
  // Fast screens: 60 a second is plenty. Nothing moving: 30 is, and the phone stays cooler.
  const gap = t - before, still = scene === "menu" ? ui.chosen < 0 && now - ui.born > 1600 : scene === "map" && !ui.hold && !ui.fling && ui.goal === null;
  if (before && gap < (still ? 27 : 9.5)) return;
  if (pace.watch && !still && !wasStill && before) watchPace(gap); wasStill = still;
  let dt = Math.min(40, gap || 16); before = t; fx.time = (t / 1000) % 1000;
  if (freeze > 0) { freeze -= dt; dt = 0; }
  now += dt; for (let k = 0; k < jobs.length; k++) if (now >= jobs[k].at) { jobs.splice(k--, 1)[0].done(); }
  kick *= Math.exp(-dt / 75); if (kick < 0.2) kick = 0; const light = scene === "play" ? 1 : 0; fx.calm += (light - fx.calm) * Math.min(1, dt / 120); fx.bend = CURVE * (1 - fx.calm * 0.5);
  fx.split += (0.0012 * (1 - fx.calm * 0.85) - fx.split) * Math.min(1, dt / 130); fx.glow *= Math.exp(-dt / 190); fx.wobble *= Math.exp(-dt / 130); fx.power = Math.min(1, fx.power + dt / 260);
  g.setTransform(dpr, 0, 0, dpr, 0, 0); g.fillStyle = "#010403"; g.fillRect(0, 0, vw, vh); g.textBaseline = "alphabetic";
  if (scene === "play") { if (!busy && !down && ahead.length && now - idle > 700) { const n = ahead.shift(); makeLevel(n); before = performance.now(); pace.gaps.length = 0; }
    if (!busy && !hint && now - idle > (hud.n === 1 ? 2200 : 6500)) hint = game.best(); if (game.level.gold) drawRain(dt); drawHud(); drawBoard(dt); } else if (scene === "map") drawMap(dt); else if (ui.blocks) drawMenu();
  // How hot it runs, and the lamp drifting with it: 0 with plenty of moves, 1 on the last one.
  const hurt = scene === "play" && game ? Math.max(0, Math.min(1, (0.55 - hud.moves / game.level.moves) / 0.55)) : 0; if (hurt !== felt) { felt = hurt; setStrain(hurt); }
  const held = fx.glow; if (!calm()) { lamp += dt / 1000 * (1 + hurt); fx.glow += 0.15 + (0.1 + hurt * 0.45) * (0.5 + 0.3 * Math.sin(lamp * 5.1) + 0.2 * Math.sin(lamp * 12.7)); }
  tube.show(fx, vh); fx.glow = held;
}
addEventListener("resize", fit);
document.fonts.load('20px "Trojan Raster"').catch(() => {}).then(() => {
  repaint(); tube.set(Boolean(SPEEDS[pace.q].off), Boolean(SPEEDS[pace.q].lite));  fit(); home(); requestAnimationFrame(frame);
  watchNgx(() => { if (scene === "map") map(ui.scroll); else if (scene === "menu" && ui.about && ui.chosen < 0) aboutNgx(); else if (scene === "menu" && ui.sys && ui.chosen < 0) system(); else if (scene === "menu" && ui.home && ui.chosen < 0 && ui.was !== firstRung() + "/" + canResume()) home(); });
});
// For tests and tinkering from the browser console.
window.TROJAN = { save, home, level, map, prestige, runDone, ui, fx, pace, tube, setSpeed, watchPace, GOLD_BASE, goldOpen, swap, get scene() { return scene; }, get game() { return game; }, get busy() { return busy; }, get hud() { return hud; }, get view() { return view; }, get board() { return bd; }, get blocks() { return ui.blocks; }, makeLevel };
