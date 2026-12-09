// parallel-histogram, single thread.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void histogram(int64_t start, int64_t end, int64_t *count) {
    for (int64_t i = start; i < end; i++) {
        int64_t h = i + 1;
        for (int k = 0; k < 8; k++) h = ((h ^ (h >> 7)) * 48271) % 2147483647;
        count[h & 1023]++;
    }
}

static void report(int64_t n, const int64_t *count) {
    int top = 0, low = 0;
    int64_t checksum = 0;
    for (int b = 0; b < 1024; b++) {
        if (count[b] > count[top]) top = b;
        if (count[b] < count[low]) low = b;
        checksum = (checksum * 31 + count[b]) % 1000000007;
    }
    printf("items %lld\nmax %d %lld\nmin %d %lld\nchecksum %lld\n", (long long)n, top, (long long)count[top], low,
           (long long)count[low], (long long)checksum);
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    int64_t n = atoll(argv[1]);
    int64_t count[1024] = {0};
    histogram(0, n, count);
    report(n, count);
    return 0;
}
