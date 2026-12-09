// bytecode-vm: assemble program.vm into flat typed arrays, then a switch dispatch loop.
// Values reach about 10^11, past JavaScript's 32-bit bitwise operators, so and/xor/shr fall back to exact
// double arithmetic whenever an operand is 2^31 or more. Every value stays below 2^53 (the spec promises it).
"use strict";
const fs = require("fs");

const OPS = ["mov", "add", "sub", "mul", "div", "mod", "and", "xor", "shr", "ld", "st", "alloc",
  "jmp", "jlt", "jge", "jeq", "jne", "arg", "out", "halt"];
const [MOV, ADD, SUB, MUL, DIV, MOD, AND, XOR, SHR, LD, ST, ALLOC, JMP, JLT, JGE, JEQ, JNE, ARG, OUT, HALT] =
  OPS.map((_, i) => i);
const TWO32 = 4294967296;

function bigAnd(a, b) {
  if (a < 2147483648 && b < 2147483648) return a & b;
  const lo = ((a % TWO32) & (b % TWO32)) >>> 0;
  return (Math.floor(a / TWO32) & Math.floor(b / TWO32)) * TWO32 + lo;
}

function bigXor(a, b) {
  if (a < 2147483648 && b < 2147483648) return a ^ b;
  const lo = ((a % TWO32) ^ (b % TWO32)) >>> 0;
  return (Math.floor(a / TWO32) ^ Math.floor(b / TWO32)) * TWO32 + lo;
}

function assemble(text) {
  const lines = [];
  const labels = new Map();
  for (const raw of text.split("\n")) {
    const words = raw.split("#")[0].trim().split(/\s+/).filter(Boolean);
    if (words.length === 0) continue;
    if (words.length === 1 && words[0].endsWith(":")) {
      labels.set(words[0].slice(0, -1), lines.length);
      continue;
    }
    lines.push(words);
  }
  // Per instruction: op, a, b, c and a bit mask saying which of a, b, c are registers.
  const code = new Float64Array(lines.length * 5);
  lines.forEach((words, i) => {
    const op = OPS.indexOf(words[0]);
    const jump = op >= JMP && op <= JNE;
    let regs = 0;
    code[i * 5] = op;
    words.slice(1).forEach((w, k) => {
      if (jump && k === words.length - 2) code[i * 5 + 1 + k] = labels.get(w);
      else if (/^r\d+$/.test(w)) {
        code[i * 5 + 1 + k] = Number(w.slice(1));
        regs |= 1 << k;
      } else code[i * 5 + 1 + k] = Number(w);
    });
    code[i * 5 + 4] = regs;
  });
  return code;
}

function main() {
  const n = Number(process.argv[2]);
  const code = assemble(fs.readFileSync("program.vm", "utf8"));
  const r = new Float64Array(16);
  let mem = new Float64Array(0);
  const out = [];
  let pc = 0;
  for (;;) {
    const at = pc * 5;
    const op = code[at], a = code[at + 1], regs = code[at + 4];
    const b = regs & 2 ? r[code[at + 2]] : code[at + 2];
    const c = regs & 4 ? r[code[at + 3]] : code[at + 3];
    pc++;
    switch (op) {
      case MOV: r[a] = b; break;
      case ADD: r[a] = b + c; break;
      case SUB: r[a] = b - c; break;
      case MUL: r[a] = b * c; break;
      case DIV: r[a] = Math.trunc(b / c); break;
      case MOD: r[a] = b % c; break;
      case AND: r[a] = bigAnd(b, c); break;
      case XOR: r[a] = bigXor(b, c); break;
      case SHR: r[a] = b < 2147483648 ? b >> c : Math.floor(b / 2 ** c); break;
      case LD: r[a] = mem[b]; break;
      case ST: mem[r[a]] = b; break;
      case ALLOC: mem = new Float64Array(regs & 1 ? r[a] : a); break;
      case JMP: pc = a; break;
      case JLT: if (r[a] < b) pc = c; break;
      case JGE: if (r[a] >= b) pc = c; break;
      case JEQ: if (r[a] === b) pc = c; break;
      case JNE: if (r[a] !== b) pc = c; break;
      case ARG: r[a] = n; break;
      case OUT: out.push(String(regs & 1 ? r[a] : a)); break;
      case HALT: process.stdout.write(out.join("\n") + "\n"); return;
    }
  }
}

main();
