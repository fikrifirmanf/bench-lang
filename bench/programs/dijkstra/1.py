import heapq
import sys


def main():
    n = int(sys.argv[1])
    state = 42
    targets = [0] * (5 * n)
    weights = [0] * (5 * n)
    e = 0
    for i in range(n):
        state = state * 48271 % 2147483647
        targets[e] = (i + 1) % n
        weights[e] = 1 + state % 1000
        e += 1
        for _ in range(4):
            state = state * 48271 % 2147483647
            t = state % n
            state = state * 48271 % 2147483647
            targets[e] = t
            weights[e] = 1 + state % 1000
            e += 1

    # Every node has exactly five outgoing edges, stored at 5*v .. 5*v+4.
    inf = 1 << 62
    dist = [inf] * n
    dist[0] = 0
    heap = [(0, 0)]
    pop, push = heapq.heappop, heapq.heappush
    while heap:
        d, v = pop(heap)
        if d > dist[v]:
            continue
        base = 5 * v
        for k in range(base, base + 5):
            nd = d + weights[k]
            t = targets[k]
            if nd < dist[t]:
                dist[t] = nd
                push(heap, (nd, t))

    reachable = total = longest = checksum = 0
    for v in range(n):
        d = dist[v]
        if d == inf:
            continue
        reachable += 1
        total += d
        if d > longest:
            longest = d
        checksum = (checksum + d * (v % 1000 + 1)) % 1000000007
    print(f"reachable {reachable}\ntotal {total}\nmax {longest}\nchecksum {checksum}")


if __name__ == "__main__":
    main()
