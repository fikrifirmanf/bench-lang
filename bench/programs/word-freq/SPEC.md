# word-freq

Count the words in a large UTF-8 text and print the most common ones.

**Measures:** reading a file, splitting bytes into tokens, a hash map that grows to tens of thousands of string
keys, and sorting. None of the upstream problems combine string handling with hash-map growth like everyday
log or text processing does.

## Input

`argv[1]` is the name of a text file in the working directory, `wf-<words>.txt`. `gen.py` writes it (the runner
calls it before measuring). It is UTF-8 and uses only characters from the Basic Multilingual Plane.

## What to compute

1. Read the whole file as bytes.
2. Split it into tokens on these bytes: space (0x20), tab (0x09), line feed (0x0A), carriage return (0x0D).
   Runs of separators produce no empty tokens.
3. Remove these ASCII bytes from both ends of each token, as many as there are: `. , ; : ! ? " ( )`.
   Skip a token that becomes empty.
4. Lower-case ASCII letters `A`–`Z` only. Leave every other byte as it is.
5. Count how often each resulting word occurs.

## Output

```
words <number of counted words>
unique <number of distinct words>
<count> <word>     ← 20 lines
```

The 20 lines list the most frequent words, highest count first. Words with the same count are ordered by their
UTF-8 bytes, ascending. (For text in the Basic Multilingual Plane, comparing Unicode code points or UTF-16 code
units gives the same order, so a language's ordinary string comparison is fine.)

## Rules

- Any hash map is fine, including one from a library. Reading the file in chunks or all at once are both fine.
- A program may treat the text as bytes or decode it as UTF-8. It must not use locale-aware lower-casing or
  comparison.
- Single-threaded, unless the file name says otherwise (`-m`).
