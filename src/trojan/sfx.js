// Every sound is made on the spot. No audio files.
// The idea: an overheated film projector. Fan, motor, film clattering through the gate, a slipping belt, hot metal ticking.
// No voices and no musical scales, on purpose.
let ctx = null, out = null, noiseBuf = null, bed = null, on = true, lastTick = 0, strain = 0;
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
    idle();
  }
  if (ctx.state === "suspended") ctx.resume()?.catch?.(() => {});
}
export function setSound(v) { on = v; if (out) out.gain.value = v ? LEVEL : 0; }
// Never rattle in someone's pocket.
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
// The motor. It bogs down when it takes a load (dip), then picks up again. end is where it settles.
function motor(f, ms, vol, { dip = 0.8, end = f, at = 0, cut = 1500, rough = 0.3 } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, T = ms / 1000, stop = t + T + 0.03, env = gain(0), body = filter("lowpass", cut, 1.2), brush = gain(1); f = near(f, 0.03);
  for (const [mul, v, type] of [[1, 0.5, "sawtooth"], [2.02, 0.22, "square"], [5.97, 0.1, "sawtooth"]]) {
    const o = ctx.createOscillator(), q = o.frequency; o.type = type; q.setValueAtTime(f * mul, t); q.exponentialRampToValueAtTime(f * dip * mul, t + T * 0.3); q.exponentialRampToValueAtTime(end * mul, t + T);
    chain(o, gain(v), body); o.start(t); o.stop(stop);
  }
  lfo(24, rough, brush.gain, "square", t, stop); // the shutter chopping the sound, 24 times a second
  env.gain.setValueAtTime(0.0001, t); env.gain.linearRampToValueAtTime(vol, t + 0.012); env.gain.setValueAtTime(vol, t + T * 0.5); env.gain.exponentialRampToValueAtTime(0.0001, t + T);
  chain(body, brush, env, out);
}
// Film claws in the gate: dry plastic clacks. slow above 1 makes each gap longer, like a reel running down.
const clatter = (n, gap, vol = 0.2, { at = 0, slow = 1, f = 1700 } = {}) => { for (let i = 0, t = at; i < n; i++, t += gap, gap *= slow) { hiss(18, near(vol * 2.3, 0.25), { from: near(f, 0.15), q: 1.1, at: t }); tone(near(165), 14, vol * 0.5, { to: 80, at: t, cut: 1400 }); } };
// A dry belt slipping on its wheel.
const squeal = (f, ms, vol, { to = f * 0.9, at = 0 } = {}) => { hiss(ms, vol * 2.2, { from: f, to, q: 22, at, slow: 0.02 }); tone(f, ms, vol * 0.3, { to, type: "triangle", at }); };
const ping = (at = 0, vol = 0.07, f = 2300) => tone(near(f, 0.25), 70, vol, { type: "sine", at }); // metal cooling
const thud = (vol = 0.4, f = 92, ms = 120, at = 0) => tone(f, ms, vol, { to: f * 0.42, type: "sine", at });
const relay = (at = 0, vol = 0.22) => { hiss(9, vol, { from: near(2600), q: 1.5, at }); tone(near(190), 16, vol * 0.7, { to: 90, at }); hiss(7, vol * 0.5, { from: 3900, q: 2, at: at + 0.019 }); };

// Always there, barely: the fan, the motor and the film ticking over. It runs faster, rattles and ticks with heat as the moves run out.
function idle() {
  const t = ctx.currentTime, R = ctx.sampleRate, hum = gain(0.01), air = gain(0), film = gain(0), heat = gain(0), fan = ctx.createBufferSource(), blade = ctx.createOscillator(), reel = ctx.createBufferSource(), metal = ctx.createBufferSource();
  for (const [f, v] of [[50, 0.8], [100, 1], [200, 0.4], [300, 0.25]]) { const h = ctx.createOscillator(); h.frequency.value = f; chain(h, gain(v), hum); h.start(t); } hum.connect(out);
  fan.buffer = noiseBuf; fan.loop = true; chain(fan, filter("bandpass", 480, 0.5), air); blade.type = "sawtooth"; blade.frequency.value = 118; lfo(0.9, 1.6, blade.frequency); chain(blade, filter("lowpass", 520), gain(0.22), air); air.connect(out);
  const loop = (secs, hits) => { const b = ctx.createBuffer(1, secs * R, R), d = b.getChannelData(0); for (const [at, f, fade, v] of hits) for (let i = 0, k = (at * R) | 0; i < fade * 6 * R && k + i < d.length; i++) d[k + i] += v * Math.exp(-i / R / fade) * (f ? Math.sin((6.283 * f * i) / R) : Math.random() * 2 - 1); return b; };
  reel.buffer = loop(1, Array.from({ length: 12 }, (_, i) => [i / 12 + (i % 2) * 0.006, 0, 0.004, i % 4 ? 0.6 : 1])); reel.loop = true; chain(reel, filter("bandpass", 1500, 1.2), film, out);
  metal.buffer = loop(5, Array.from({ length: 11 }, () => [Math.random() * 4.8, 1700 + Math.random() * 1900, 0.012, 0.4 + Math.random() * 0.6])); metal.loop = true; chain(metal, heat, out);
  for (const n of [fan, blade, reel, metal]) n.start(t); bed = { hum, air, film, heat, blade, reel }; setStrain(strain);
}
// 0 is idling, 1 is out of moves.
export function setStrain(v) {
  strain = Math.max(0, Math.min(1, v)); if (!bed) return; const t = ctx.currentTime, go = (p, x) => p.setTargetAtTime(x, t, 0.8);
  go(bed.air.gain, 0.03 + strain * 0.06); go(bed.blade.frequency, 118 + strain * 64); go(bed.film.gain, 0.06 + strain * 0.12); go(bed.reel.playbackRate, 1 + strain * 0.8); go(bed.heat.gain, strain * 0.09); go(bed.hum.gain, 0.01 + strain * 0.012);
}
const hot = () => 1 + strain * 0.25; // the hotter it runs, the faster it spins
export const SFX = {
  key() { const t = performance.now(); if (t - lastTick < 26) return; lastTick = t; hiss(8, 0.045, { from: 1500 + Math.random() * 1400, q: 2 }); },
  pick() { relay(0, 0.17); },
  swap() { clatter(3, 0.024, 0.2); },
  nope() { tone(61, 130, 0.26, { to: 55, type: "sawtooth", cut: 900 }); clatter(2, 0.05, 0.2, { f: 900 }); buzz(18); }, // jammed
  // Chain 1 is one frame clunking through. Each link after loads the motor more: faster film, higher spin, then the belt slips.
  match(chain, size) {
    const k = Math.min(8, chain - 1 + (size > 3 ? 1 : 0)), f = (88 + k * 15) * hot();
    hiss(50 + k * 10, 0.28, { from: 640 + k * 110, to: 230, q: 0.6 }); relay(0.004, 0.24); thud(0.4, 96, 110); clatter(2 + k, 0.042 - k * 0.0022, 0.2 + k * 0.012, { at: 0.03 });
    motor(f, 130 + k * 48, 0.15 + k * 0.02, { dip: 0.78, end: f * 1.15, cut: 900 + k * 220 }); if (k > 3) squeal(1250 + k * 90, 90 + k * 30, 0.06 + k * 0.012, { at: 0.06 }); buzz(Math.min(34, 6 + chain * 5));
  },
  land(k) { tone(near(112 - k * 4), 26, 0.085, { to: 58, type: "triangle" }); hiss(6, 0.035, { from: 1300 }); },
  made() { relay(0.05, 0.26); motor(120, 190, 0.13, { dip: 1.1, end: 210, at: 0.06 }); },
  line() { clatter(9, 0.02, 0.3, { f: 2100 }); hiss(230, 0.3, { from: 3200, to: 260, q: 1.1 }); thud(0.45, 78, 190); motor(190 * hot(), 300, 0.24, { dip: 0.9, end: 80, cut: 2200 }); buzz(25); }, // film yanked through
  bomb() { hiss(12, 0.5, { from: 3600, q: 0.6 }); hiss(400, 0.5, { from: 760, to: 70, type: "lowpass" }); thud(0.65, 84, 380); tone(50, 460, 0.28, { to: 41, type: "sawtooth", cut: 480 }); ping(0.22, 0.09, 2700); ping(0.37, 0.06, 1900); buzz(45); }, // the lamp blows
  // The big one: the motor runs away, the belt screams, the film piles up.
  root() { motor(90, 780, 0.34, { dip: 1.7, end: 330, cut: 2600, rough: 0.45 }); clatter(20, 0.055, 0.26, { slow: 0.94 }); squeal(1500, 520, 0.13, { to: 2300, at: 0.2 }); thud(0.55, 60, 420, 0.72); hiss(300, 0.3, { from: 2600, to: 200, at: 0.72 }); buzz([20, 20, 60]); },
  // A match turning to gold: the lamp pushed past its rating.
  gold(n) { tone(100, 780, 0.2, { to: 148, type: "sawtooth", cut: 900 }); tone(200, 780, 0.1, { to: 301, cut: 1300 }); hiss(780, 0.14 + Math.min(4, n) * 0.01, { from: 800, to: 3600, q: 1.6, slow: 0.6 }); for (let i = 0; i < 6; i++) ping(0.1 + i * 0.11, 0.06, 2500); buzz([12, 30, 12, 30, 30]); },
  goldBreak() { hiss(14, 0.5, { from: 4000, q: 0.6 }); hiss(300, 0.38, { from: 4200, to: 500, type: "highpass" }); for (const [f, at] of [[1130, 0], [1490, 0.012], [870, 0.03]]) tone(near(f), 190, 0.05, { at, type: "triangle", to: f * 0.96 }); thud(0.5, 84, 230); clatter(4, 0.045, 0.18, { at: 0.08, slow: 1.3 }); },
  decrypt() { const at = 0.05 + Math.random() * 0.03; for (let i = 0; i < 3; i++) tone(Math.random() < 0.5 ? 1070 : 1270, 13, 0.085, { at: at + i * 0.012 }); },
  unlock() { hiss(42, 0.34, { from: 2700, q: 3 }); tone(430, 60, 0.16, { to: 120, at: 0.012 }); ping(0.05, 0.08, 1900); },
  arm(k) { clatter(2, 0.016, 0.18, { f: 1300 + (k % 15) * 90 }); },
  low() { tone(50, 420, 0.3, { to: 48, type: "sawtooth", cut: 1100 }); for (const at of [0, 0.16, 0.24]) ping(at, 0.12, 2300); squeal(1350, 200, 0.09, { at: 0.2 }); }, // running hot
  run() { relay(0, 0.3); thud(0.4, 75, 110); motor(64, 220, 0.16, { dip: 1.3, end: 112, at: 0.03 }); buzz(20); },
  // Switched on: the lamp strikes, the motor winds up to speed, the film catches.
  degauss() { relay(0, 0.28); tone(50, 560, 0.34, { to: 50, type: "sawtooth", cut: 320 }); motor(34, 640, 0.2, { dip: 2, end: 104 }); clatter(7, 0.12, 0.16, { at: 0.12, slow: 0.8 }); },
  // Winning: the last frame goes through, it all winds down and starts to cool.
  win() { relay(0, 0.32); thud(0.5, 88, 260); clatter(9, 0.05, 0.22, { slow: 1.22 }); motor(170, 1250, 0.24, { dip: 0.85, end: 36, at: 0.04, cut: 1900 }); hiss(1300, 0.15, { from: 1300, to: 240, q: 0.8, at: 0.1, slow: 0.1 }); [0.85, 1.05, 1.16, 1.48].forEach(at => ping(at, 0.11)); relay(1.3, 0.2); buzz([20, 40, 20, 40, 60]); },
  // Losing: the film snaps, the loose end slaps round the reel, and the motor gives up.
  lose() { hiss(20, 0.5, { from: 3000, q: 0.6 }); squeal(1700, 260, 0.12, { to: 900 }); for (let i = 0, t = 0.14, d = 0.085; i < 9; i++, t += d, d *= 1.17) { hiss(42, 0.85 - i * 0.06, { from: near(1100), to: 420, q: 0.9, at: t }); tone(near(120), 24, 0.16, { to: 62, at: t }); } motor(150, 1350, 0.19, { dip: 0.72, end: 24, cut: 1500 }); thud(0.45, 70, 260, 1.32); relay(1.36, 0.3); },
};
