import sys

STRIP = b'.,;:!?"()'
TO_LOWER = bytes.maketrans(b"ABCDEFGHIJKLMNOPQRSTUVWXYZ", b"abcdefghijklmnopqrstuvwxyz")


def main():
    with open(sys.argv[1], "rb") as f:
        data = f.read()
    counts = {}
    total = 0
    # bytes.split() with no argument splits on ASCII whitespace, which includes the space, tab, CR and LF the
    # spec names (and also VT and FF, which the generator never writes).
    for token in data.split():
        token = token.strip(STRIP)
        if not token:
            continue
        token = token.translate(TO_LOWER)
        counts[token] = counts.get(token, 0) + 1
        total += 1
    top = sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))[:20]
    out = [f"words {total}", f"unique {len(counts)}"]
    out += [f"{count} {word.decode()}" for word, count in top]
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
