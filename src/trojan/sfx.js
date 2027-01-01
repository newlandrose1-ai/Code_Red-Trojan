// Every sound is made on the spot. No audio files.
// The idea: a tired old machine with one throat. Relays, disk heads and mains hum do the work, and a voice made from a
// buzzing oscillator pushed through mouth shapes sounds hurt by it. Nothing here follows a musical scale on purpose.
let ctx = null, out = null, noiseBuf = null, bed = null, mouth = null, on = true, lastTick = 0, strain = 0;
const LEVEL = 0.62;
export function unlock() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
    // Everything goes through worn tape: a pitch wobble, soft overload, no sparkle on top.
    out = gain(on ? LEVEL : 0); const wow = ctx.createDelay(0.05), tape = ctx.createWaveShaper(), squash = ctx.createDynamicsCompressor();
    wow.delayTime.value = 0.006; lfo(0.7, 0.0011, wow.delayTime); lfo(6.3, 0.00012, wow.delayTime);
    tape.curve = bend(1.6); squash.threshold.value = -14; squash.ratio.value = 6; squash.attack.value = 0.002; squash.release.value = 0.14;
    chain(out, filter("highpass", 45), wow, tape, filter("lowpass", 5600), squash, gain(0.8), ctx.destination);
    breathe();
  }
  if (ctx.state === "suspended") ctx.resume()?.catch?.(() => {});
}
export function setSound(v) { on = v; if (out) out.gain.value = v ? LEVEL : 0; }
// Never groan in someone's pocket.
document.addEventListener("visibilitychange", () => { if (ctx) (document.hidden ? ctx.suspend() : ctx.resume())?.catch?.(() => {}); });
const buzz = ms => { try { if (on) navigator.vibrate?.(ms); } catch { /* not allowed */ } };
const gain = v => { const g = ctx.createGain(); g.gain.value = v; return g; };
const filter = (type, f, q = 0.7) => { const b = ctx.createBiquadFilter(); b.type = type; b.frequency.value = f; b.Q.value = q; return b; };
const chain = (...nodes) => { nodes.reduce((a, b) => (a.connect(b), b)); return nodes[0]; };
const bend = k => Float32Array.from({ length: 1025 }, (_, i) => Math.tanh((i / 512 - 1) * k) / Math.tanh(k));
const near = (v, by = 0.08) => v * (1 + (Math.random() * 2 - 1) * by);
function lfo(f, depth, target, type = "sine", from = 0, until = 0) { const o = ctx.createOscillator(); o.type = type; o.frequency.value = f; const g = gain(depth); o.connect(g); g.connect(target); o.start(from); if (until) o.stop(until); return { o, g }; }
function tone(f, ms, vol = 0.2, { to, type = "square", at = 0, cut } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = gain(0);
  o.type = type; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + ms / 1000);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
  if (cut) chain(o, g, filter("lowpass", cut), out); else chain(o, g, out);
  o.start(t); o.stop(t + ms / 1000 + 0.02);
}
function hiss(ms, vol = 0.2, { from = 2000, to, at = 0, q = 0.8, type = "bandpass", slow = 0.001 } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = filter(type, from, q), g = gain(0);
  s.buffer = noiseBuf; s.loop = true; f.frequency.setValueAtTime(from, t); if (to) f.frequency.exponentialRampToValueAtTime(to, t + ms / 1000);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + slow); g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
  chain(s, f, g, out); s.start(t, Math.random()); s.stop(t + ms / 1000 + 0.02);
}
// Mouth shapes: where a throat rings for each vowel.
const SHAPE = { uh: [600, 1150, 2400], ah: [780, 1250, 2600], oh: [450, 820, 2500], oo: [320, 700, 2300], ae: [690, 1750, 2500], ee: [310, 2200, 2950] };
// One throat, so a new cry cuts off the last. f to peak to end is the pitch; rough adds the crack in the voice.
function cry(f, ms, vol, { peak = f * 1.25, end = f * 0.7, from = "uh", to = "ah", rough = 0.4, at = 0, air = 0.15 } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, T = ms / 1000, stop = t + T + 0.05, env = gain(0), gag = gain(1), grit = ctx.createWaveShaper(); f = near(f); peak = near(peak); vol = 0.1 + vol * 1.35; // loud enough to read on a phone speaker
  mouth?.gain.setTargetAtTime(0, t, 0.014); mouth = gag; grit.curve = bend(1.5 + rough * 3);
  const src = gain(1);
  for (const [mul, v] of [[1, 0.5], [0.5, rough * 0.45], [1.012, 0.25]]) {
    const o = ctx.createOscillator(); o.type = "sawtooth"; const p = o.frequency;
    p.setValueAtTime(f * mul, t); p.exponentialRampToValueAtTime(peak * mul, t + T * 0.28); p.exponentialRampToValueAtTime(end * mul, t + T);
    lfo(near(6.5, 0.2), peak * mul * 0.022, p, "triangle", t, stop); lfo(near(27, 0.25), peak * mul * 0.05 * rough, p, "square", t, stop);
    chain(o, gain(v), src); o.start(t); o.stop(stop);
  }
  const n = ctx.createBufferSource(); n.buffer = noiseBuf; n.loop = true; chain(n, gain(air), src); n.start(t, Math.random()); n.stop(stop);
  SHAPE[from].forEach((hz, i) => {
    const b = filter("bandpass", hz, [5, 8, 9][i]); b.frequency.setValueAtTime(hz, t); b.frequency.exponentialRampToValueAtTime(SHAPE[to][i], t + T * 0.6); chain(src, b, gain([1, 0.8, 0.4][i]), grit);
  });
  env.gain.setValueAtTime(0.0001, t); env.gain.linearRampToValueAtTime(vol, t + Math.min(0.03, T * 0.15)); env.gain.setValueAtTime(vol, t + T * 0.45); env.gain.exponentialRampToValueAtTime(0.0001, t + T);
  chain(grit, env, gag, out);
}
const gasp = (at = 0, vol = 0.16, ms = 190) => { hiss(ms, vol, { from: 700, to: 1900, q: 2.2, at, slow: ms / 1400 }); hiss(ms, vol * 0.5, { from: 2000, to: 3100, q: 3, at, slow: ms / 1400 }); };
const thud = (vol = 0.4, f = 92, ms = 120, at = 0) => tone(f, ms, vol, { to: f * 0.42, type: "sine", at });
const relay = (at = 0, vol = 0.22) => { hiss(9, vol, { from: near(2600), q: 1.5, at }); tone(near(190), 16, vol * 0.7, { to: 90, at }); hiss(7, vol * 0.5, { from: 3900, q: 2, at: at + 0.019 }); };
// A disk head stepping across the platter.
const seek = (steps, gap, vol = 0.1, at = 0, f = 210) => { for (let i = 0; i < steps; i++) tone(near(f + i * 9, 0.03), 15, vol, { to: 95, at: at + i * gap, cut: 1900 }); };

// Always there, barely: mains hum and slow breathing. It breathes faster and wheezes as the moves run out.
function breathe() {
  const t = ctx.currentTime, hum = gain(0.011), air = gain(0), lungs = gain(0), wheeze = gain(0), s = ctx.createBufferSource(), o = ctx.createOscillator();
  for (const [f, v] of [[50, 0.9], [100, 1], [150, 0.35], [300, 0.22]]) { const h = ctx.createOscillator(); h.frequency.value = f; chain(h, gain(v), hum); h.start(t); } hum.connect(out);
  s.buffer = noiseBuf; s.loop = true; o.type = "sawtooth"; o.frequency.value = 138;
  const rate = lfo(0.2, 0.5, lungs.gain); lungs.gain.value = 0.5; lfo(0.2 * 0.37, 5, o.frequency); lfo(5.1, 3, o.frequency);
  for (const [f, v] of [[520, 1], [1150, 0.5]]) chain(s, filter("bandpass", f, 2.4), gain(v), air); for (const f of [430, 1000]) chain(o, filter("bandpass", f, 7), wheeze);
  air.connect(lungs); wheeze.connect(lungs); lungs.connect(out); s.start(t); o.start(t); bed = { hum, air, wheeze, rate: rate.o.frequency }; setStrain(strain);
}
// 0 is asleep, 1 is out of moves.
export function setStrain(v) {
  strain = Math.max(0, Math.min(1, v)); if (!bed) return; const t = ctx.currentTime, go = (p, x) => p.setTargetAtTime(x, t, 0.6);
  go(bed.air.gain, 0.02 + strain * 0.055); go(bed.wheeze.gain, strain * strain * 0.05); go(bed.rate, 0.2 + strain * 0.62); go(bed.hum.gain, 0.011 + strain * 0.012);
}
const sore = () => 1 + strain * 0.22; // the closer to the end, the higher it cries
export const SFX = {
  key() { const t = performance.now(); if (t - lastTick < 26) return; lastTick = t; hiss(8, 0.045, { from: 1500 + Math.random() * 1400, q: 2 }); },
  pick() { relay(0, 0.17); },
  swap() { seek(3, 0.021, 0.13); hiss(55, 0.07, { from: 700, to: 1700 }); },
  nope() { tone(61, 120, 0.24, { to: 55, type: "sawtooth", cut: 900 }); cry(118, 130, 0.17, { peak: 126, end: 92, from: "uh", to: "oh", rough: 0.7 }); buzz(18); },
  // Chain 1 is a crunch and a grunt. Each link after hurts more: higher, longer, more open, more broken.
  match(chain, size) {
    const k = Math.min(8, chain - 1 + (size > 3 ? 1 : 0)), [from, to] = [["uh", "oh"], ["uh", "ah"], ["oh", "ah"], ["ah", "ae"], ["ah", "ae"], ["ae", "ah"], ["ae", "ee"], ["ae", "ee"], ["ee", "ae"]][k], f = 92 * 1.19 ** k * sore();
    hiss(60 + chain * 12, 0.26, { from: 620 + chain * 130, to: 210, q: 0.6 }); relay(0.004, 0.18); thud(0.36, 96, 110);
    cry(f, 120 + k * 62, 0.2 + k * 0.022, { peak: f * (1.2 + k * 0.05), end: f * 0.66, from, to, rough: 0.25 + k * 0.08, at: 0.018 }); buzz(Math.min(34, 6 + chain * 5));
  },
  land(k) { tone(near(112 - k * 4), 26, 0.085, { to: 58, type: "triangle" }); hiss(6, 0.035, { from: 1300 }); },
  made() { gasp(0.05, 0.34); relay(0.2, 0.22); },
  line() { hiss(230, 0.32, { from: 3400, to: 240, q: 1.1 }); tone(310, 210, 0.16, { to: 52, type: "sawtooth", cut: 1800 }); thud(0.4, 78, 190); cry(330 * sore(), 330, 0.24, { peak: 390, end: 120, from: "ae", to: "oh", rough: 0.6, at: 0.03 }); buzz(25); },
  bomb() { hiss(380, 0.5, { from: 760, to: 70, type: "lowpass" }); thud(0.6, 84, 380); tone(50, 420, 0.24, { to: 41, type: "sawtooth", cut: 420 }); cry(150 * sore(), 480, 0.27, { peak: 175, end: 62, from: "ah", to: "oh", rough: 0.9, at: 0.05 }); buzz(45); },
  // The big one: the heads slam about, then it screams.
  root() { seek(11, 0.026, 0.15, 0, 160); thud(0.5, 60, 520, 0.08); hiss(560, 0.2, { from: 300, to: 3600, at: 0.05 }); cry(240, 820, 0.32, { peak: 520, end: 130, from: "ah", to: "ee", rough: 1, at: 0.1, air: 0.3 }); buzz([20, 20, 60]); },
  // A match turning to gold: metal heating up, and a long strained moan under it.
  gold(n) { tone(98, 780, 0.13, { to: 147, type: "sawtooth", cut: 700 }); for (let i = 0; i < 7; i++) hiss(near(26, 0.4), 0.11, { from: near(3300, 0.3), q: 3, at: i * 0.1 + Math.random() * 0.05 }); hiss(760, 0.12, { from: 900, to: 4300, q: 2, slow: 0.55 }); cry(128, 760, 0.2 + Math.min(4, n) * 0.01, { peak: 150, end: 205, from: "oo", to: "ah", rough: 0.3 }); buzz([12, 30, 12, 30, 30]); },
  goldBreak() { hiss(300, 0.4, { from: 4400, to: 500, type: "highpass" }); for (const [f, at] of [[1130, 0], [1490, 0.012], [870, 0.03]]) tone(near(f), 210, 0.05, { at, type: "triangle", to: f * 0.96 }); thud(0.5, 84, 230); cry(260, 380, 0.24, { peak: 340, end: 110, from: "ae", to: "uh", rough: 0.7, at: 0.03 }); },
  decrypt() { const at = 0.05 + Math.random() * 0.03; for (let i = 0; i < 3; i++) tone(Math.random() < 0.5 ? 1070 : 1270, 13, 0.085, { at: at + i * 0.012 }); },
  unlock() { hiss(42, 0.3, { from: 2700, q: 3 }); tone(430, 60, 0.13, { to: 120, at: 0.012 }); gasp(0.06, 0.2, 130); },
  arm(k) { seek(2, 0.014, 0.12, 0, 170 + (k % 15) * 16); if (k % 5 === 0) cry(150 + (k % 15) * 9, 210, 0.11, { from: "oo", to: "uh", rough: 0.3 }); },
  low() { cry(255, 210, 0.17, { peak: 290, end: 200, from: "uh", to: "ae", rough: 0.35, air: 0.35 }); cry(235, 330, 0.15, { peak: 262, end: 150, from: "ae", to: "uh", rough: 0.5, at: 0.27, air: 0.4 }); },
  // Tap a code block: a relay clunk, a modem chirp, and it winces.
  run() { relay(0, 0.3); thud(0.4, 75, 110); tone(1270, 50, 0.05, { at: 0.03 }); tone(2225, 60, 0.04, { at: 0.08 }); gasp(0.11, 0.07, 130); buzz(20); },
  // The tube switching on, shaking itself straight, and waking up sore.
  degauss() { tone(50, 640, 0.42, { to: 47, type: "sawtooth", cut: 260 }); hiss(260, 0.09, { from: 4200, to: 1200 }); cry(74, 620, 0.15, { peak: 88, end: 62, from: "oo", to: "oh", rough: 0.9, at: 0.16 }); },
  // Winning lets it go: everything unclenches in one long breath out.
  win() { relay(0, 0.3); thud(0.5, 88, 260); seek(6, 0.045, 0.1, 0.05, 250); cry(230, 1050, 0.24, { peak: 250, end: 84, from: "ah", to: "oo", rough: 0.2, at: 0.12, air: 0.5 }); hiss(1100, 0.15, { from: 1700, to: 380, q: 1, at: 0.45, slow: 0.25 }); tone(100, 900, 0.16, { to: 50, type: "triangle", at: 0.3 }); buzz([20, 40, 20, 40, 60]); },
  // Losing: the power drops out from under it and the platter spins down.
  lose() { cry(210, 1250, 0.3, { peak: 330, end: 44, from: "ae", to: "oo", rough: 0.9, air: 0.3 }); tone(300, 1300, 0.12, { to: 28, type: "sawtooth", cut: 800 }); seek(7, 0.13, 0.1, 0.25, 140); hiss(900, 0.12, { from: 2200, to: 120, at: 0.3 }); relay(1.3, 0.3); },
};
