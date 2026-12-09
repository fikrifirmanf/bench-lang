# dijkstra

Shortest paths from one node in a large random directed graph.

**Measures:** a priority queue (usually a binary heap) under millions of pushes and pops, and adjacency lists
read in random order. binarytrees and merkletrees walk trees; this walks a graph with no locality, which is
how route planners, schedulers and dependency solvers spend their time.

## Input

`argv[1]` is `n`, the number of nodes.

## Building the graph

All problems in this project share one random generator, MINSTD:

```
state = seed
next():  state = state * 48271 mod 2147483647;  return state
```

The product stays below 2^47, so 64-bit integers and IEEE doubles (JavaScript) both compute it exactly.

With seed `42`, for each node `i` from `0` to `n - 1`, in order:

1. Add the edge `i → (i + 1) mod n` with weight `1 + next() mod 1000`.
2. Four times: `t = next() mod n`, then `w = 1 + next() mod 1000`, and add the edge `i → t` with weight `w`.
   (Self-loops and duplicate edges stay; they change nothing.)

The ring edge in step 1 makes every node reachable from node 0.

## What to compute

The shortest distance from node 0 to every node, with Dijkstra's algorithm. Any priority queue is fine (a
binary heap with lazy deletion is the usual choice).

## Output

```
reachable <number of nodes with a finite distance>
total <sum of all finite distances>
max <largest finite distance>
checksum <C>
```

`C` starts at 0; for each node `v` in order from 0 to `n - 1`: `C = (C + dist[v] * (v mod 1000 + 1)) mod 1000000007`.
Every intermediate value fits easily in 64 bits (and below 2^53).

## Rules

- Build the graph inside the program, as above; building it is part of the measured time.
- Single-threaded.
