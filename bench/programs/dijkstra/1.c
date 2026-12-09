// dijkstra: fixed out-degree 5 adjacency arrays and a binary min-heap with lazy deletion.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int64_t dist;
    int32_t node;
} Entry;

static Entry *heap;
static size_t heap_len, heap_cap;

static void push(int64_t dist, int32_t node) {
    if (heap_len == heap_cap) {
        heap_cap *= 2;
        heap = realloc(heap, heap_cap * sizeof(Entry));
    }
    size_t i = heap_len++;
    while (i > 0) {
        size_t parent = (i - 1) / 2;
        if (heap[parent].dist <= dist) break;
        heap[i] = heap[parent];
        i = parent;
    }
    heap[i] = (Entry){dist, node};
}

static Entry pop(void) {
    Entry top = heap[0];
    Entry last = heap[--heap_len];
    size_t i = 0;
    for (;;) {
        size_t child = 2 * i + 1;
        if (child >= heap_len) break;
        if (child + 1 < heap_len && heap[child + 1].dist < heap[child].dist) child++;
        if (heap[child].dist >= last.dist) break;
        heap[i] = heap[child];
        i = child;
    }
    if (heap_len > 0) heap[i] = last;
    return top;
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int64_t n = atoll(argv[1]);
    int32_t *target = malloc(5 * n * sizeof(int32_t));
    int32_t *weight = malloc(5 * n * sizeof(int32_t));
    int64_t state = 42;
#define NEXT() (state = state * 48271 % 2147483647)
    for (int64_t i = 0, e = 0; i < n; i++) {
        NEXT();
        target[e] = (int32_t)((i + 1) % n);
        weight[e++] = (int32_t)(1 + state % 1000);
        for (int k = 0; k < 4; k++) {
            int32_t t = (int32_t)(NEXT() % n);
            NEXT();
            target[e] = t;
            weight[e++] = (int32_t)(1 + state % 1000);
        }
    }

    const int64_t inf = INT64_MAX;
    int64_t *dist = malloc(n * sizeof(int64_t));
    for (int64_t i = 0; i < n; i++) dist[i] = inf;
    heap_cap = 1024;
    heap = malloc(heap_cap * sizeof(Entry));
    dist[0] = 0;
    push(0, 0);
    while (heap_len > 0) {
        Entry e = pop();
        if (e.dist > dist[e.node]) continue;
        for (int64_t k = 5 * (int64_t)e.node, end = k + 5; k < end; k++) {
            int64_t nd = e.dist + weight[k];
            int32_t t = target[k];
            if (nd < dist[t]) {
                dist[t] = nd;
                push(nd, t);
            }
        }
    }

    int64_t reachable = 0, total = 0, longest = 0, checksum = 0;
    for (int64_t v = 0; v < n; v++) {
        if (dist[v] == inf) continue;
        reachable++;
        total += dist[v];
        if (dist[v] > longest) longest = dist[v];
        checksum = (checksum + dist[v] * (v % 1000 + 1)) % 1000000007;
    }
    printf("reachable %lld\ntotal %lld\nmax %lld\nchecksum %lld\n", (long long)reachable, (long long)total,
           (long long)longest, (long long)checksum);
    return 0;
}
