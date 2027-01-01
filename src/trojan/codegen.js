// Writes throwaway code around a menu word. Every call gives something new.
// Output: lines of [text, kind] pieces. Kinds: "" plain, "c" comment, "n" number, "k" THE WORD YOU TAP.
const A = ["sys", "ptr", "buf", "heap", "node", "pkt", "sock", "proc", "bit", "stack", "cron", "root", "page", "vec", "irq", "tty", "fd", "blob", "hash", "port"];
const B = ["_init", "_len", "_tbl", "Map", "_ctx", "Ref", "_max", "_t", "Lock", "_seq", "_ptr", "Ring", "_mask", "Addr"];
const C = ["nobody reads this far", "do not remove. nobody knows why", "works on my machine", "temporary fix, 1987", "sorry", "trust me", "it was like this when i got here", "load bearing comment", "TODO: find out what this does", "if this breaks, you were never here", "legal made us add this", "third time lucky", "here be site 7"];
const one = a => a[(Math.random() * a.length) | 0];
const num = n => (Math.random() * n) | 0;
const hex = (n = 4) => "0x" + Array.from({ length: n }, () => "0123456789ABCDEF"[num(16)]).join("");
const id = () => one(A) + one(B);
const n = () => [Math.random() < 0.6 ? hex(2 + num(3)) : String(num(4096)), "n"];
const note = (open = "// ", close = "") => [open + one(C) + close, "c"];

// Each language: head lines, the line that carries the word, then filler and a tail.
const LANGS = [
  () => ({ // C
    head: [["#include <" + one(A) + ".h>"], ["static uint32_t " + id() + "[", n(), "];"], ["void *" + id() + "(int " + one(A) + ") {"]],
    word: w => ["  if (tap == ", w, ") {"],
    fill: () => one([["    " + id() + "[i] ^= ", n(), ";"], ["    memcpy(" + id() + ", " + one(A) + ", ", n(), ");"], ["    while (" + id() + "--) " + one(A) + "++;"], ["    ", note("/* ", " */")]]),
    tail: [["  }"], ["  return (void *)", n(), ";"], ["}"]] }),
  () => ({ // assembler
    head: [["section .text"], [id() + ":"], ["  push  ebp"], ["  mov   eax, ", n()]],
    word: w => ["  call  ", w],
    fill: () => one([["  xor   " + one(["eax", "ebx", "ecx", "edx"]) + ", ", n()], ["  jnz   ." + one(A)], ["  lea   edi, [esi+", n(), "]"], ["  int   ", [hex(2), "n"], "   ", note("; ")]]),
    tail: [["  pop   ebp"], ["  ret   ", note("; ")]] }),
  () => ({ // Python
    head: [["#!/usr/bin/env python"], ["from " + one(A) + " import " + one(A) + " as " + one(A).slice(0, 2)], ["def " + id() + "(" + one(A) + "=", n(), "):"]],
    word: w => ["    yield ", w],
    fill: () => one([["    " + id() + " = [x ^ ", n(), " for x in " + one(A) + "]"], ["    assert " + id() + " is not None"], ["    ", note("# ")], ["    del " + one(A) + "[", n(), ":]"]]),
    tail: [["    return " + id()]] }),
  () => ({ // shell
    head: [["$ sudo " + one(["nc -lvp", "dd if=/dev/zero", "chmod 777", "tail -f"]) + " ", n()], ["for " + one(A) + " in /dev/" + one(A) + "*; do"]],
    word: w => ["  exec ./", w, " --force"],
    fill: () => one([["  echo $" + one(A).toUpperCase() + " >> /tmp/" + one(A)], ["  kill -9 $(pgrep " + one(A) + ")"], ["  ", note("# ")], ["  sleep 0.", [String(num(999)), "n"]]]),
    tail: [["done &"], ["[1] ", [String(1000 + num(8999)), "n"]]] }),
  () => ({ // JavaScript
    head: [["const " + id() + " = new Map();"], ["export async function " + id() + "(" + one(A) + ") {"]],
    word: w => ["  await run(", w, ");"],
    fill: () => one([["  " + id() + ".push(", n(), ");"], ["  if (!" + one(A) + "?." + one(A) + ") throw ", n(), ";"], ["  ", note()], ["  for (let i = ", n(), "; i--;) " + id() + "(i);"]]),
    tail: [["  return " + id() + ";"], ["}"]] }),
  () => ({ // SQL
    head: [["-- " + one(C), "c"], ["SELECT " + id() + ", " + one(A) + ".*"], ["  FROM " + one(A) + "_" + one(A)]].map((l, i) => i ? l : [[l[0], "c"]]),
    word: w => [" WHERE intent = '", w, "'"],
    fill: () => one([["   AND " + id() + " < ", n()], ["   AND " + one(A) + " IS NOT NULL"], ["  JOIN " + id() + " USING (" + one(A) + ")"]]),
    tail: [[" LIMIT ", n(), ";"]] }),
  () => ({ // hex dump
    head: [0, 1].map(() => dump()),
    word: w => [[hex(4), "n"], "  >> ", w, " <<"],
    fill: () => dump(),
    tail: [dump()] }),
  () => ({ // BASIC
    head: [["10 CLS"], ["20 POKE ", [String(num(65535)), "n"], ",", n()]],
    word: w => ["30 GOTO ", w],
    fill: () => one([[10 * (4 + num(90)) + " LET " + one("ABCXYZ".split("")) + "=PEEK(", n(), ")"], [10 * (4 + num(90)) + " REM ", [one(C).toUpperCase(), "c"]], [10 * (4 + num(90)) + " NEXT " + one("IJK".split(""))]]),
    tail: [["RUN"], ["READY."]] }),
];
const dump = () => [[hex(4), "n"], "  " + Array.from({ length: 6 }, () => hex(2).slice(2)).join(" ") + "  " + Array.from({ length: 6 }, () => one("..:;+*#@%?~".split(""))).join("")];

let last = [];
// Three different languages a screen, and none from the screen before if it can be helped.
export function codeBlocks(words, sizes, notes = []) {
  let pool = LANGS.map((_, i) => i).filter(i => !last.includes(i));
  if (pool.length < words.length) pool = LANGS.map((_, i) => i);
  last = words.map(() => pool.splice(num(pool.length), 1)[0]);
  return words.map((word, k) => {
    const lang = LANGS[last[k]](), lines = [...lang.head], room = sizes[k];
    while (lines.length + lang.tail.length + 1 > room && lines.length > 1) lines.splice(num(lines.length), 1);
    while (lines.length + lang.tail.length + 1 > room && lang.tail.length > 1) lang.tail.shift();
    const before = num(2), after = Math.max(0, room - lines.length - 1 - lang.tail.length);
    for (let i = 0; i < Math.min(before, after); i++) lines.push(lang.fill());
    if (notes[k]) lines.push([["    // " + notes[k], "i"]]);
    const at = lines.length;
    lines.push(lang.word([word, "k"]));
    while (lines.length + lang.tail.length < room) lines.push(lang.fill());
    lines.push(...lang.tail);
    return { word, at, lines: lines.map(l => l.map(p => (Array.isArray(p) ? p : [p, ""]))) };
  });
}
export const hexLevel = v => "0x" + v.toString(16).toUpperCase().padStart(4, "0");
// One loose line of code, for the background of gold levels.
export function codeLine() {
  const lang = LANGS[num(LANGS.length)](), line = Math.random() < 0.3 ? one(lang.head) : lang.fill();
  return line.map(p => (Array.isArray(p) ? p[0] : p)).join("");
}
