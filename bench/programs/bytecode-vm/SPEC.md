# bytecode-vm

Assemble a small register-machine program from text, then interpret it.

**Measures:** the dispatch loop at the heart of every interpreter: fetching an instruction, branching on its
opcode, reading registers and immediates, jumping. None of the upstream problems run an interpreter loop, yet
that loop is what scripting engines, emulators and query engines spend their time in.

## Input

`argv[1]` is `N`. The program to run is always `program.vm` in the working directory (the runner copies it there).

## The machine

- 16 registers `r0`–`r15`, 64-bit signed integers, all starting at 0. The workload keeps every value in
  `[0, 2^53)`, so doubles (JavaScript) are exact too.
- One memory array of integers, empty at start. `alloc` replaces it with a new zero-filled array.
- A program counter that starts at the first instruction.

## Text format

- One instruction per line. `#` starts a comment that runs to the end of the line. Blank lines are ignored.
- Tokens are separated by spaces or tabs.
- A line holding only `name:` defines a label: the index of the next instruction.
- An operand is a register (`r` followed by its number), an integer (decimal, possibly negative), or, as the
  last operand of a jump, a label.

## Instructions

`d`, `a` are registers; `v` is a register or an integer; `L` is a label.

| instruction | effect |
|---|---|
| `mov d v` | `d = v` |
| `add d a v`, `sub d a v`, `mul d a v` | `d = a + v`, `a - v`, `a * v` |
| `div d a v`, `mod d a v` | quotient and remainder (the workload only uses `a ≥ 0`, `v > 0`) |
| `and d a v`, `xor d a v` | bitwise and, exclusive or |
| `shr d a v` | `d = a >> v` (`a ≥ 0`) |
| `ld d a` | `d = mem[a]` |
| `st a v` | `mem[a] = v` |
| `alloc v` | `mem` = new array of `v` zeros |
| `jmp L` | jump to `L` |
| `jlt a v L`, `jge a v L`, `jeq a v L`, `jne a v L` | jump to `L` if `a < v`, `a ≥ v`, `a = v`, `a ≠ v` |
| `arg d` | `d = N` |
| `out v` | print `v` in decimal, then a newline |
| `halt` | stop |

## Rules

- Read and assemble the text once into an in-memory form (an array of decoded instructions, or threaded
  code), then interpret that. Assembly is part of the measured time, but it is tiny.
- Interpret. Do not translate the program into host-language source and compile or `eval` it, and do not use
  a JIT library. (A runtime that JIT-compiles the interpreter itself, like the JVM or V8, is of course fine.)
- Single-threaded.

## Output

Whatever the program's `out` instructions print. `program.vm` prints five lines: the number of primes below
`8N`, the total and largest Collatz step counts for `1..N`, and a checksum of a table mixed with `4N` MINSTD
values.
