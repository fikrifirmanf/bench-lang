// parallel-histogram, one worker thread per CPU (os.availableParallelism reads the affinity mask on Linux).
"use strict";
const os = require("os");
const { Worker, isMainThread, parentPort, workerData } = require("worker_threads");

function histogram(start, end) {
  const count = new Float64Array(1024);
  for (let i = start; i < end; i++) {
    let h = i + 1;
    for (let k = 0; k < 8; k++) h = ((h ^ (h >> 7)) * 48271) % 2147483647;
    count[h & 1023]++;
  }
  return count;
}

if (isMainThread) {
  const n = Number(process.argv[2]);
  const workers = os.availableParallelism ? os.availableParallelism() : os.cpus().length;
  const step = Math.max(1, Math.ceil(n / workers));
  const jobs = [];
  for (let t = 0; t < workers; t++) {
    const start = Math.min(t * step, n), end = Math.min((t + 1) * step, n);
    jobs.push(new Promise((resolve, reject) => {
      const worker = new Worker(__filename, { workerData: { start, end } });
      worker.once("message", resolve);
      worker.once("error", reject);
    }));
  }
  Promise.all(jobs).then((parts) => {
    const count = new Float64Array(1024);
    for (const part of parts) for (let b = 0; b < 1024; b++) count[b] += part[b];
    let top = 0, low = 0, checksum = 0;
    for (let b = 0; b < 1024; b++) {
      if (count[b] > count[top]) top = b;
      if (count[b] < count[low]) low = b;
      checksum = (checksum * 31 + count[b]) % 1000000007;
    }
    console.log(`items ${n}\nmax ${top} ${count[top]}\nmin ${low} ${count[low]}\nchecksum ${checksum}`);
  });
} else {
  parentPort.postMessage(histogram(workerData.start, workerData.end));
}
