// parallel-histogram, one pthread per CPU in the affinity mask, each with its own histogram.
#define _GNU_SOURCE
#include <pthread.h>
#include <sched.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    int64_t start, end;
    int64_t count[1024];
} Work;

static void *histogram(void *arg) {
    Work *w = arg;
    for (int64_t i = w->start; i < w->end; i++) {
        int64_t h = i + 1;
        for (int k = 0; k < 8; k++) h = ((h ^ (h >> 7)) * 48271) % 2147483647;
        w->count[h & 1023]++;
    }
    return NULL;
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int64_t n = atoll(argv[1]);
    cpu_set_t set;
    int workers = sched_getaffinity(0, sizeof set, &set) == 0 ? CPU_COUNT(&set) : 1;
    if (workers < 1) workers = 1;

    Work *work = calloc((size_t)workers, sizeof(Work));
    pthread_t *threads = malloc((size_t)workers * sizeof(pthread_t));
    int64_t step = (n + workers - 1) / workers;
    for (int t = 0; t < workers; t++) {
        work[t].start = t * step < n ? t * step : n;
        work[t].end = (t + 1) * step < n ? (t + 1) * step : n;
        pthread_create(&threads[t], NULL, histogram, &work[t]);
    }
    int64_t count[1024] = {0};
    for (int t = 0; t < workers; t++) {
        pthread_join(threads[t], NULL);
        for (int b = 0; b < 1024; b++) count[b] += work[t].count[b];
    }

    int top = 0, low = 0;
    int64_t checksum = 0;
    for (int b = 0; b < 1024; b++) {
        if (count[b] > count[top]) top = b;
        if (count[b] < count[low]) low = b;
        checksum = (checksum * 31 + count[b]) % 1000000007;
    }
    printf("items %lld\nmax %d %lld\nmin %d %lld\nchecksum %lld\n", (long long)n, top, (long long)count[top], low,
           (long long)count[low], (long long)checksum);
    return 0;
}
