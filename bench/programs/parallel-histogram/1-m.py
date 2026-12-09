import os
import sys
import multiprocessing

# The pure-Python loop holds the GIL, so the workers are processes, not threads. They fork: Python 3.14 made
# forkserver the Linux default, which would re-import the compiled main module in every worker.


def histogram(bounds):
    start, end = bounds
    count = [0] * 1024
    for i in range(start, end):
        h = i + 1
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        h = ((h ^ (h >> 7)) * 48271) % 2147483647
        count[h & 1023] += 1
    return count


def report(n, count):
    top = max(range(1024), key=lambda b: (count[b], -b))
    low = min(range(1024), key=lambda b: (count[b], b))
    checksum = 0
    for c in count:
        checksum = (checksum * 31 + c) % 1000000007
    print(f"items {n}\nmax {top} {count[top]}\nmin {low} {count[low]}\nchecksum {checksum}")


def main():
    n = int(sys.argv[1])
    workers = len(os.sched_getaffinity(0))
    step = max(1, -(-n // workers))
    chunks = [(s, min(s + step, n)) for s in range(0, n, step)] or [(0, 0)]
    with multiprocessing.get_context("fork").Pool(workers) as pool:
        parts = pool.map(histogram, chunks)
    count = [sum(column) for column in zip(*parts)]
    report(n, count)


if __name__ == "__main__":
    main()
