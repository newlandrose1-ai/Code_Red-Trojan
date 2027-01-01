// Progress as a piece of text a player can keep. No screen code in here, so it can be tested on its own.
// It holds levels reached, ratings and score. No names, no account, and no NGX ownership: Portrait alone decides that.
import { LAST_LEVEL, LAST_GOLD } from "./engine.js";
const MARK = "CR1.", ABC = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";
const check = bytes => { let h = 0x811c9dc5; for (const b of bytes) h = Math.imul(h ^ b, 0x01000193) >>> 0; return h; };
const split = (v, n) => Array.from({ length: n }, (_, i) => Math.floor(v / 256 ** (n - 1 - i)) % 256);
const join = bytes => bytes.reduce((a, b) => a * 256 + b, 0);
const pack = (stars, n) => { const out = new Array(Math.ceil(n / 4)).fill(0); for (let i = 0; i < n; i++) out[i >> 2] |= (stars[i] || 0) << ((i & 3) * 2); return out; };
const unpack = (bytes, n) => { const o = {}; for (let i = 0; i < n; i++) { const v = (bytes[i >> 2] >> ((i & 3) * 2)) & 3; if (v) o[i] = v; } return o; };

export function writeCode(save) {
  const body = [...split(save.top, 2), ...split(save.gold, 2), ...split(Math.min(save.score, 2 ** 48 - 1), 6), ...pack(save.stars, save.top + 1), ...pack(save.goldStars, save.gold)];
  const all = [...body, ...split(check(body), 4)];
  let s = ""; for (let i = 0; i < all.length; i += 3) { const v = (all[i] << 16) | ((all[i + 1] || 0) << 8) | (all[i + 2] || 0), n = Math.min(3, all.length - i); for (let k = 0; k <= n; k++) s += ABC[(v >> (18 - 6 * k)) & 63]; }
  return MARK + s;
}
// Gives back the progress in a code, or null if it is damaged or not one of ours.
export function readCode(text) {
  const s = String(text).replace(/\s+/g, ""); if (!s.startsWith(MARK)) return null;
  const all = []; let bits = 0, held = 0;
  for (const ch of s.slice(MARK.length)) { const v = ABC.indexOf(ch); if (v < 0) return null; held = ((held << 6) | v) & 0xffff; bits += 6; if (bits >= 8) { bits -= 8; all.push((held >> bits) & 255); } }
  if (all.length < 15) return null;
  const body = all.slice(0, -4); if (join(all.slice(-4)) !== check(body)) return null;
  const top = join(body.slice(0, 2)), gold = join(body.slice(2, 4)), score = join(body.slice(4, 10)), a = Math.ceil((top + 1) / 4);
  if (top > LAST_LEVEL || gold > LAST_GOLD + 1 || body.length !== 10 + a + Math.ceil(gold / 4)) return null;
  return { top, gold, score, stars: unpack(body.slice(10, 10 + a), top + 1), goldStars: unpack(body.slice(10 + a), gold) };
}
// Loading only ever adds. Whatever is further along wins.
export function mergeSave(save, got) {
  for (const k of ["top", "gold", "score"]) save[k] = Math.max(save[k], got[k]);
  for (const slot of ["stars", "goldStars"]) for (const [k, v] of Object.entries(got[slot])) save[slot][k] = Math.max(save[slot][k] || 0, v);
}
