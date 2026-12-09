# parallel-histogram

Hash `N` integers into a 1024-bucket histogram, on one core and on every core the program is given.

**Measures:** how well a language spreads pure CPU work over cores: starting workers, splitting the range,
merging per-worker results. coro-prime-sieve measures channel hand-offs and http-server measures I/O; neither
shows whether a runtime can keep four cores busy. Each language has a single-threaded program (`1.<ext>`)
and a parallel one (`1-m.<ext>`), so the site can show the speedup.

## Input

`argv[1]` is `N`.

## What to compute

For each `i` from `0` to `N - 1`:

```
h = i + 1
repeat 8 times:
    h = ((h xor (h >> 7)) * 48271) mod 2147483647
bucket = h mod 1024
count[bucket] += 1
```

`h` stays below 2^31, so every product stays below 2^47: 64-bit integers and IEEE doubles (JavaScript) both
compute it exactly. `>>` is a plain right shift of a non-negative number.

## Output

```
items <N>
max <bucket> <count>      ← the bucket with the highest count; on a tie, the lowest bucket number
min <bucket> <count>      ← the bucket with the lowest count; on a tie, the lowest bucket number
checksum <C>
```

`C` starts at 0; for each bucket `b` from 0 to 1023: `C = (C * 31 + count[b]) mod 1000000007`.

## Rules

- `1.<ext>`: one thread.
- `1-m.<ext>`: as many workers as CPUs the process may run on. Read that from the CPU affinity mask where the
  language exposes it (for example `os.sched_getaffinity(0)` in Python or `runtime.NumCPU()` in Go), because the
  benchmark pins the process to a subset of the machine's cores. Threads, processes or a parallel library are all
  fine. Each worker should fill its own histogram, and the program merges them at the end.
- Both programs must print exactly the same output.
