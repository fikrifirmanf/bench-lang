import sys


def histogram(start, end):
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
    report(n, histogram(0, n))


if __name__ == "__main__":
    main()
