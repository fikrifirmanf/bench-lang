// word-freq: tokens are found on the raw bytes, then decoded to strings for a Map.
"use strict";
const fs = require("fs");

const SPACE = new Uint8Array(256);
for (const c of " \t\n\r") SPACE[c.charCodeAt(0)] = 1;
const STRIP = new Uint8Array(256);
for (const c of '.,;:!?"()') STRIP[c.charCodeAt(0)] = 1;

function main() {
  const data = fs.readFileSync(process.argv[2]);
  for (let i = 0; i < data.length; i++) if (data[i] >= 65 && data[i] <= 90) data[i] += 32;
  const counts = new Map();
  let total = 0;
  let i = 0;
  const n = data.length;
  while (i < n) {
    while (i < n && SPACE[data[i]]) i++;
    let start = i;
    while (i < n && !SPACE[data[i]]) i++;
    let end = i;
    while (start < end && STRIP[data[start]]) start++;
    while (end > start && STRIP[data[end - 1]]) end--;
    if (start === end) continue;
    const word = data.toString("utf8", start, end);
    counts.set(word, (counts.get(word) || 0) + 1);
    total++;
  }
  // All characters are in the BMP, where JavaScript's UTF-16 comparison matches byte order.
  const entries = [...counts].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : a[0] > b[0] ? 1 : 0));
  const out = [`words ${total}`, `unique ${entries.length}`];
  for (const [word, count] of entries.slice(0, 20)) out.push(`${count} ${word}`);
  process.stdout.write(out.join("\n") + "\n");
}

main();
