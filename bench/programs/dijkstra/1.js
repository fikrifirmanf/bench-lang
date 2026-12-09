// dijkstra: typed-array adjacency and a binary heap stored in two parallel typed arrays.
"use strict";

function main() {
  const n = Number(process.argv[2]);
  const target = new Int32Array(5 * n);
  const weight = new Int32Array(5 * n);
  let state = 42;
  let e = 0;
  for (let i = 0; i < n; i++) {
    state = (state * 48271) % 2147483647;
    target[e] = (i + 1) % n;
    weight[e++] = 1 + (state % 1000);
    for (let k = 0; k < 4; k++) {
      state = (state * 48271) % 2147483647;
      const t = state % n;
      state = (state * 48271) % 2147483647;
      target[e] = t;
      weight[e++] = 1 + (state % 1000);
    }
  }

  const dist = new Float64Array(n).fill(Infinity);
  let cap = 1 << 16;
  let hd = new Float64Array(cap);
  let hn = new Int32Array(cap);
  let len = 0;
  const push = (d, v) => {
    if (len === cap) {
      cap *= 2;
      const nd = new Float64Array(cap);
      nd.set(hd);
      hd = nd;
      const nn = new Int32Array(cap);
      nn.set(hn);
      hn = nn;
    }
    let i = len++;
    while (i > 0) {
      const p = (i - 1) >> 1;
      if (hd[p] <= d) break;
      hd[i] = hd[p];
      hn[i] = hn[p];
      i = p;
    }
    hd[i] = d;
    hn[i] = v;
  };

  dist[0] = 0;
  push(0, 0);
  while (len > 0) {
    const d = hd[0];
    const v = hn[0];
    len--;
    const ld = hd[len];
    const lv = hn[len];
    let i = 0;
    for (;;) {
      let c = 2 * i + 1;
      if (c >= len) break;
      if (c + 1 < len && hd[c + 1] < hd[c]) c++;
      if (hd[c] >= ld) break;
      hd[i] = hd[c];
      hn[i] = hn[c];
      i = c;
    }
    if (len > 0) {
      hd[i] = ld;
      hn[i] = lv;
    }
    if (d > dist[v]) continue;
    for (let k = 5 * v, end = k + 5; k < end; k++) {
      const nd = d + weight[k];
      const t = target[k];
      if (nd < dist[t]) {
        dist[t] = nd;
        push(nd, t);
      }
    }
  }

  let reachable = 0, total = 0, longest = 0, checksum = 0;
  for (let v = 0; v < n; v++) {
    const d = dist[v];
    if (d === Infinity) continue;
    reachable++;
    total += d;
    if (d > longest) longest = d;
    checksum = (checksum + d * ((v % 1000) + 1)) % 1000000007;
  }
  console.log(`reachable ${reachable}\ntotal ${total}\nmax ${longest}\nchecksum ${checksum}`);
}

main();
