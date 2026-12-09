// word-freq: open-addressing hash table keyed by byte strings that point into the file buffer.
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

typedef struct {
    const unsigned char *word; // NULL marks an empty slot
    uint32_t len;
    uint32_t hash;
    uint64_t count;
} Slot;

static Slot *table;
static size_t capacity = 1 << 16, used = 0;

static uint32_t fnv1a(const unsigned char *p, size_t n) {
    uint32_t h = 2166136261u;
    for (size_t i = 0; i < n; i++) h = (h ^ p[i]) * 16777619u;
    return h;
}

static void grow(void) {
    size_t old_cap = capacity;
    Slot *old = table;
    capacity *= 2;
    table = calloc(capacity, sizeof(Slot));
    for (size_t i = 0; i < old_cap; i++) {
        if (!old[i].word) continue;
        size_t j = old[i].hash & (capacity - 1);
        while (table[j].word) j = (j + 1) & (capacity - 1);
        table[j] = old[i];
    }
    free(old);
}

static void count_word(const unsigned char *w, uint32_t len) {
    uint32_t h = fnv1a(w, len);
    size_t j = h & (capacity - 1);
    while (table[j].word) {
        if (table[j].hash == h && table[j].len == len && memcmp(table[j].word, w, len) == 0) {
            table[j].count++;
            return;
        }
        j = (j + 1) & (capacity - 1);
    }
    table[j] = (Slot){w, len, h, 1};
    if (++used * 2 > capacity) grow();
}

static int is_space(unsigned char c) { return c == ' ' || c == '\t' || c == '\n' || c == '\r'; }
static int is_strip(unsigned char c) { return c && strchr(".,;:!?\"()", c) != NULL; }

static int by_count_then_bytes(const void *pa, const void *pb) {
    const Slot *a = pa, *b = pb;
    if (a->count != b->count) return a->count < b->count ? 1 : -1;
    uint32_t n = a->len < b->len ? a->len : b->len;
    int c = memcmp(a->word, b->word, n);
    if (c) return c;
    return (a->len > b->len) - (a->len < b->len);
}

int main(int argc, char **argv) {
    if (argc < 2) return 1;
    FILE *f = fopen(argv[1], "rb");
    if (!f) return 1;
    fseek(f, 0, SEEK_END);
    long size = ftell(f);
    fseek(f, 0, SEEK_SET);
    unsigned char *buf = malloc((size_t)size + 1);
    if (fread(buf, 1, (size_t)size, f) != (size_t)size) return 1;
    fclose(f);

    table = calloc(capacity, sizeof(Slot));
    uint64_t total = 0;
    long i = 0;
    while (i < size) {
        while (i < size && is_space(buf[i])) i++;
        long start = i;
        while (i < size && !is_space(buf[i])) i++;
        long end = i;
        while (start < end && is_strip(buf[start])) start++;
        while (end > start && is_strip(buf[end - 1])) end--;
        if (start == end) continue;
        // Lower-casing in place is safe: every later occurrence of the word is lower-cased the same way.
        for (long k = start; k < end; k++)
            if (buf[k] >= 'A' && buf[k] <= 'Z') buf[k] += 32;
        count_word(buf + start, (uint32_t)(end - start));
        total++;
    }

    Slot *words = malloc(used * sizeof(Slot));
    size_t n = 0;
    for (size_t k = 0; k < capacity; k++)
        if (table[k].word) words[n++] = table[k];
    qsort(words, n, sizeof(Slot), by_count_then_bytes);
    printf("words %llu\nunique %zu\n", (unsigned long long)total, n);
    for (size_t k = 0; k < n && k < 20; k++)
        printf("%llu %.*s\n", (unsigned long long)words[k].count, (int)words[k].len, (const char *)words[k].word);
    return 0;
}
