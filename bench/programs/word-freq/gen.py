"""Write a word-freq input file: `gen.py wf-<words>.txt <path>`.

The text is deterministic: the same name always produces the same bytes, on any machine and Python version.
It uses only integer arithmetic (MINSTD, the generator every problem in this project shares).
"""

import re
import sys

# Mostly ASCII syllables, plus Latin-1 and CJK ones, so programs must treat words as UTF-8 bytes or strings.
# All characters are in the Basic Multilingual Plane: byte order and UTF-16 order then sort words the same way.
SYLLABLES = ["ka", "to", "mi", "ré", "sü", "na", "lo", "ße", "pa", "ki", "日", "本", "ru", "ve", "zo", "qa"]
VOCABULARY = 60_000
PUNCTUATION = ".,;:!?"


class Minstd:
    def __init__(self, seed: int) -> None:
        self.state = seed

    def next(self) -> int:
        self.state = self.state * 48271 % 2147483647
        return self.state


def word(index: int) -> str:
    """Base-16 digits of index + 16, one syllable per digit: every index gives a different word of 2+ syllables."""
    digits = []
    n = index + 16
    while n:
        digits.append(SYLLABLES[n % 16])
        n //= 16
    return "".join(reversed(digits))


def generate(words: int, out) -> None:
    rng = Minstd(20261210)
    vocabulary = [word(i) for i in range(VOCABULARY)]
    line: list[str] = []
    for k in range(words):
        # The product of three uniform draws favours small indexes: a few words are very common, most are rare.
        index = (rng.next() % VOCABULARY) * (rng.next() % VOCABULARY) // VOCABULARY
        index = index * (rng.next() % VOCABULARY) // VOCABULARY
        token = vocabulary[index]
        style = rng.next() % 40
        if style < 5 and token[0].isascii():
            token = token[0].upper() + token[1:]
        elif style == 5:
            token = token.upper() if token.isascii() else token
        if rng.next() % 10 == 0:
            token += PUNCTUATION[rng.next() % len(PUNCTUATION)]
        if rng.next() % 25 == 0:
            token = f'"{token}"' if rng.next() % 2 else f"({token})"
        line.append(token)
        if len(line) == 12 or k == words - 1:
            separator = "\t" if rng.next() % 7 == 0 else " "
            out.write(separator.join(line).encode() + b"\n")
            line = []


def main() -> None:
    name, path = sys.argv[1], sys.argv[2]
    match = re.fullmatch(r"wf-(\d+)\.txt", name)
    if not match:
        raise SystemExit(f"expected an input named wf-<words>.txt, got {name!r}")
    with open(path, "wb") as out:
        generate(int(match.group(1)), out)


if __name__ == "__main__":
    main()
