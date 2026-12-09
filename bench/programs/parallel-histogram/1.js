// parallel-histogram, single thread. h stays below 2^31, so 32-bit bitwise operators are exact here.
"use strict";

function histogram(start, end) {
  const count = new Float64Array(1024);
  for (let i = start; i < end; i++) {
    let h = i + 1;
    for (let k = 0; k < 8; k++) h = ((h ^ (h >> 7)) * 48271) % 2147483647;
    count[h & 1023]++;
  }
  return count;
}

function report(n, count) {
  let top = 0, low = 0, checksum = 0;
  for (let b = 0; b < 1024; b++) {
    if (count[b] > count[top]) top = b;
    if (count[b] < count[low]) low = b;
    checksum = (checksum * 31 + count[b]) % 1000000007;
  }
  console.log(`items ${n}\nmax ${top} ${count[top]}\nmin ${low} ${count[low]}\nchecksum ${checksum}`);
}

if (require.main === module) {
  const n = Number(process.argv[2]);
  report(n, histogram(0, n));
}
