// Every sound is made on the spot. No audio files.
let ctx = null, out = null, noiseBuf = null, on = true, lastTick = 0;
export function unlock() {
  if (!ctx) {
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    const squash = ctx.createDynamicsCompressor();
    squash.threshold.value = -16; squash.ratio.value = 5; squash.attack.value = 0.002; squash.release.value = 0.12;
    out = ctx.createGain(); out.gain.value = on ? 0.5 : 0; out.connect(squash); squash.connect(ctx.destination);
    noiseBuf = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const d = noiseBuf.getChannelData(0); for (let i = 0; i < d.length; i++) d[i] = Math.random() * 2 - 1;
  }
  if (ctx.state === "suspended") ctx.resume();
}
export function setSound(v) { on = v; if (out) out.gain.value = v ? 0.5 : 0; }
const buzz = ms => { try { if (on) navigator.vibrate?.(ms); } catch { /* not allowed */ } };
function tone(f, ms, vol = 0.2, { to, type = "square", at = 0, cut } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = type; o.frequency.setValueAtTime(f, t); if (to) o.frequency.exponentialRampToValueAtTime(to, t + ms / 1000);
  g.gain.setValueAtTime(0.0001, t); g.gain.linearRampToValueAtTime(vol, t + 0.003); g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
  let end = g; if (cut) { const f2 = ctx.createBiquadFilter(); f2.type = "lowpass"; f2.frequency.value = cut; g.connect(f2); end = f2; }
  o.connect(g); end.connect(out); o.start(t); o.stop(t + ms / 1000 + 0.02);
}
function hiss(ms, vol = 0.2, { from = 2000, to, at = 0, q = 0.8, type = "bandpass" } = {}) {
  if (!ctx || !on) return;
  const t = ctx.currentTime + at, s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
  s.buffer = noiseBuf; f.type = type; f.Q.value = q; f.frequency.setValueAtTime(from, t); if (to) f.frequency.exponentialRampToValueAtTime(to, t + ms / 1000);
  g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
  s.connect(f); f.connect(g); g.connect(out); s.start(t, Math.random() * 0.5); s.stop(t + ms / 1000 + 0.02);
}
// A five-note scale, so a long chain climbs and never sounds wrong.
const SCALE = [0, 3, 5, 7, 10], note = k => 196 * 2 ** ((SCALE[k % 5] + 12 * ((k / 5) | 0)) / 12);
export const SFX = {
  key() { const t = performance.now(); if (t - lastTick < 26) return; lastTick = t; hiss(9, 0.05, { from: 3200 + Math.random() * 2600, q: 2 }); },
  pick() { tone(620, 28, 0.1); hiss(10, 0.1, { from: 5000 }); },
  swap() { tone(240, 60, 0.13, { to: 420, type: "triangle" }); hiss(40, 0.08, { from: 1200, to: 3800 }); },
  nope() { tone(120, 90, 0.2, { to: 70 }); tone(113, 90, 0.16, { to: 66 }); buzz(18); },
  // Chain 1 is a crunch. Each link after is higher, fatter and brighter.
  match(chain, size) {
    const k = Math.min(14, chain - 1 + (size > 3 ? 1 : 0));
    hiss(70 + chain * 10, 0.2, { from: 900 + chain * 350, to: 300 });
    tone(note(k), 90, 0.16, { cut: 3800 }); tone(note(k + 2), 120, 0.13, { at: 0.035, cut: 4200 }); if (chain > 1) tone(note(k + 5), 150, 0.11, { at: 0.07 });
    tone(95, 90, 0.24, { to: 45, type: "sine" }); buzz(Math.min(30, 6 + chain * 5));
  },
  land(k) { tone(150 - k * 4, 34, 0.07, { to: 80, type: "triangle" }); },
  made() { [0, 2, 4].forEach((k, i) => tone(note(k + 5), 60, 0.12, { at: 0.05 + i * 0.035 })); },
  line() { tone(1500, 190, 0.14, { to: 130, type: "sawtooth", cut: 5000 }); hiss(200, 0.28, { from: 6000, to: 500 }); tone(70, 180, 0.35, { to: 38, type: "sine" }); buzz(25); },
  bomb() { hiss(320, 0.45, { from: 900, to: 90, type: "lowpass" }); tone(88, 340, 0.55, { to: 30, type: "sine" }); tone(180, 110, 0.18, { to: 50 }); buzz(45); },
  root() { for (let i = 0; i < 9; i++) tone(note(i), 90, 0.1, { at: i * 0.03, type: "sawtooth", cut: 3000 }); tone(55, 480, 0.45, { to: 32, type: "sine", at: 0.1 }); hiss(420, 0.25, { from: 400, to: 7000 }); buzz([20, 20, 60]); },
  // A match turning to gold: coins up the scale, then a shimmer.
  gold(n) { for (let i = 0; i < Math.min(8, n + 3); i++) { tone(note(7 + i), 110, 0.1, { at: i * 0.05, type: "triangle" }); tone(note(7 + i) * 3, 60, 0.03, { at: i * 0.05, type: "sine" }); } hiss(520, 0.09, { from: 5000, to: 11000, q: 3, at: 0.1 }); tone(98, 500, 0.22, { to: 196, type: "sine" }); buzz([12, 30, 12, 30, 30]); },
  goldBreak() { hiss(260, 0.3, { from: 9000, to: 1800, type: "highpass" }); [12, 14, 16, 13].forEach((k, i) => tone(note(k), 160, 0.07, { at: i * 0.025, type: "triangle" })); tone(80, 200, 0.4, { to: 36, type: "sine" }); },
  decrypt() { tone(1800 + Math.random() * 900, 26, 0.05, { at: 0.05 }); },
  unlock() { hiss(36, 0.22, { from: 3800, q: 4 }); tone(900, 40, 0.1, { to: 300, at: 0.02 }); },
  arm(k) { tone(note(k % 15), 50, 0.12); },
  low() { tone(440, 70, 0.14); tone(440, 70, 0.14, { at: 0.13 }); },
  // Tap a code block: a relay clunk and a modem chirp.
  run() { tone(75, 110, 0.4, { to: 42, type: "sine" }); hiss(28, 0.3, { from: 2400 }); tone(1270, 55, 0.07, { at: 0.03 }); tone(2225, 75, 0.07, { at: 0.085 }); buzz(20); },
  // The tube switching on and shaking itself straight.
  degauss() { tone(52, 620, 0.5, { to: 46, type: "sawtooth", cut: 240 }); tone(104, 420, 0.16, { to: 92, cut: 500 }); hiss(260, 0.1, { from: 7000, to: 2000 }); },
  win() { [0, 2, 4, 5, 7, 9, 10].forEach((k, i) => tone(note(k), 130, 0.15, { at: i * 0.06 })); tone(note(0) / 2, 620, 0.25, { at: 0.3, type: "triangle" }); tone(note(12), 380, 0.1, { at: 0.42 }); buzz([20, 40, 20, 40, 60]); },
  lose() { [9, 7, 4, 2, 0].forEach((k, i) => tone(note(k) / 2, 150, 0.17, { at: i * 0.1, to: note(k) / 2.15 })); hiss(700, 0.1, { from: 3000, to: 200, at: 0.35 }); },
};
