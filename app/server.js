// Bimodal CPU demo workload.
//
// Simulates the cold-start behavior of JVM/AI services: a short, intense,
// CPU-bound "initialization" phase (classpath scanning / JIT / model graph
// build), followed by a near-idle steady state.
//
//   - On startup it fans a fixed amount of work across N worker threads.
//   - A readiness endpoint (/readyz) returns 200 only after the work finishes.
//   - After becoming ready it idles, logging the cgroup-detected CPU count to
//     demonstrate how runtimes size themselves from the CPU quota (the JVM
//     ActiveProcessorCount analog).
//
// The amount of work is FIXED, so wall-clock startup time scales inversely with
// the CPU available to the pod — the boosted pod finishes ~4x faster than the
// throttled (steady-state-sized) control pod.

import http from 'node:http';
import os from 'node:os';
import fs from 'node:fs';
import { Worker, isMainThread, parentPort, workerData } from 'node:worker_threads';

const WORK_UNITS = Number(process.env.WORK_UNITS || 10000000000); // total busy iterations
const WORKERS = Number(process.env.WORKERS || 4); // parallel workers
const PORT = Number(process.env.PORT || 8080);

const t0 = Date.now();
const log = (...a) => console.log(`[${((Date.now() - t0) / 1000).toFixed(1)}s]`, ...a);

// Mirrors how the JVM computes ActiveProcessorCount: read the cgroup CPU
// quota/period (cpu.max on cgroup v2) and take ceil(quota/period). This is the
// number the OpenJDK uses to size GC/JIT/ForkJoin pools, so it is exactly the
// value that matters for the "thread-pool bloat" discussion. Falls back to
// os.availableParallelism() when the cgroup is not readable.
function detectedCpus() {
  try {
    const s = fs.readFileSync('/sys/fs/cgroup/cpu.max', 'utf8').trim();
    const parts = s.split(/\s+/);
    const quota = parts[0];
    const period = parts[1];
    if (quota && quota !== 'max' && Number(quota) > 0 && period && Number(period) > 0) {
      return Math.ceil(Number(quota) / Number(period));
    }
  } catch {
    /* fall through */
  }
  try {
    return os.availableParallelism();
  } catch {
    return os.cpus().length;
  }
}

// Deterministic integer workload (checksum accumulation).
function burn(iterations) {
  let acc = 0x9e3779b9;
  for (let i = 0; i < iterations; i++) {
    acc = (acc ^ (i * 2654435761)) >>> 0;
    acc = (acc + ((acc << 13) | (acc >>> 19))) >>> 0;
  }
  return acc;
}

if (isMainThread) {
  log(`start: workers=${WORKERS} units=${WORK_UNITS} detected-cpus=${detectedCpus()}`);
  let done = 0;
  const per = Math.floor(WORK_UNITS / WORKERS);

  for (let i = 0; i < WORKERS; i++) {
    const w = new Worker(new URL(import.meta.url), { workerData: { units: per } });
    w.on('message', () => {
      done += 1;
      if (done === WORKERS) {
        log(`READY after ${((Date.now() - t0) / 1000).toFixed(1)}s (detected-cpus=${detectedCpus()})`);
        setInterval(() => log(`steady-state detected-cpus=${detectedCpus()}`), 15000).unref();
      }
    });
    w.on('error', (e) => log('worker error', e.message));
  }

  const server = http.createServer((req, res) => {
    if (req.url === '/readyz') {
      if (done === WORKERS) {
        res.writeHead(200);
        res.end('ready\n');
      } else {
        res.writeHead(503);
        res.end('starting\n');
      }
    } else if (req.url === '/status') {
      res.writeHead(200, { 'Content-Type': 'application/json' });
      res.end(
        JSON.stringify({
          ready: done === WORKERS,
          elapsedSeconds: (Date.now() - t0) / 1000,
          detectedCpus: detectedCpus(),
        }),
      );
    } else {
      res.writeHead(404);
      res.end();
    }
  });
  server.listen(PORT, () => log(`http on :${PORT}`));
} else {
  parentPort.postMessage(burn(workerData.units));
}
