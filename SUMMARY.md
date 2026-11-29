# Project Summary & Review Handoff

> **Purpose:** feed this file to Claude Code (or any reviewer) to review the deliverables and
> suggest corrections. It contains the project overview, the exact facts and numbers used, and a
> review checklist.

---

## 1. Project at a glance

- **Title:** Zero-Waste Cold Starts on OpenShift — Taming Java & AI Startup Spikes with In-Place Pod Vertical Scaling
- **Target:** Red Hat Summit 2027 CFP — Breakout Session (50 min), Intermediate/Advanced
- **Speaker:** Mohiadeen Ameer — Dell Technologies — Principal Software Engineer — Round Rock, Texas
- **Repo:** https://github.com/mohiadeen-ameer/zero-waste-cold-starts (public)
- **Core idea:** a mutating admission webhook inflates a pod's CPU *requests & limits* before
  scheduling; a controller shrinks them back in place via the `pods/resize` subresource the moment
  the pod becomes Ready — **zero restarts, zero evictions**.

---

## 2. Deliverables to review

| File | What it is |
| --- | --- |
| `deliverables/zero-waste-cold-starts-paper.docx` | Technical paper (11 sections + appendix, 4 tables) |
| `deliverables/zero-waste-cold-starts-deck.pptx` | 16-slide diagram deck (10×5.625", Google-Slides style) |
| `CFP.md` | Complete copy-paste CFP submission |
| `BLOG.md` | Blog post |
| `README.md` | Project README (with mermaid diagram) |
| `ARCHITECTURE.md` | Detailed architecture (mermaid diagrams) |
| `RESULTS.md` | Benchmark results and raw evidence |
| `controller/server.js` | From-scratch webhook + resize controller (Node.js, no deps) |
| `app/server.js` | Bimodal CPU demo workload |
| `deploy/` | CRD, RBAC, controller, webhook, demo manifests |
| `tools/generate_*.py` | Doc/deck generators |

---

## 3. Key technical facts (verify these are correct)

- **In-Place Pod Vertical Scaling** (KEP-1287): alpha in Kubernetes 1.27 → beta 1.28 → enabled by
  default 1.33 → GA 1.35. Feature gate: `InPlacePodVerticalScaling`.
- **`pods/resize` subresource** accepts PATCH/PUT; only `spec.containers[*].resources` (plus init
  container resources and `resizePolicy`) are mutable. Progress via `PodResizePending` /
  `PodResizeInProgress` conditions.
- **OpenShift:** Technology Preview since 4.14; enabled via a `CustomNoUpgrade` FeatureSet in the
  `FeatureGate` object (`config.openshift.io/v1`).
- **JVM processor count** derives from the cgroup CPU *quota* (`cpu.max`), not requests/shares —
  JDK-8281181. Fix for post-scale-down thread bloat: `-XX:ActiveProcessorCount=<steady-state-cores>`.
- **Memory limits cannot safely shrink** in place (OOM risk) — the POC boosts CPU only.
- **HPA** boot bursts can cause false scale-out → tune `behavior.scaleUp.stabilizationWindowSeconds`.
- Sources:
  - https://kubernetes.io/docs/tasks/configure-pod-container/resize-pod-resources/
  - https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/1287-in-place-update-pod-resources
  - https://cloud.redhat.com/blog/in-place-resource-resize-of-openshift-pod-spec
  - https://github.com/google/kube-startup-cpu-boost (prior art, not reused)
  - https://bugs.openjdk.org/browse/JDK-8281181

---

## 4. Benchmark results (the numbers)

Local `kind` cluster, Kubernetes **v1.34.0**, containerd 2.1.3, `InPlacePodVerticalScaling` enabled.
Identical workloads, same 500m baseline; only the boost label differs.

| Workload | CPU during startup | Time to Ready | CPU after Ready | Restarts |
| --- | --- | --- | --- | --- |
| Boosted (500m → 2000m → 500m) | 2000m (2 vCPU) | **~20 s** | 500m (`cpu.max 50000/100000`) | 0 |
| Control (500m) | 500m (0.5 vCPU) | **~116 s** | 500m | 0 |

**5.6× faster cold start, zero restarts, zero evictions.** The demo logs the cgroup-derived CPU
count (JVM `ActiveProcessorCount` analog): `2` during boost → `1` after shrink.

---

## 5. Review checklist

Please check and correct:

1. **Factual accuracy** — the version history and feature-gate claims in §3 above.
2. **Typos / grammar** — across CFP.md, BLOG.md, README.md, RESULTS.md, ARCHITECTURE.md, and the
   paper/deck text.
3. **CFP fit** — does `CFP.md` hit every Red Hat Summit reviewer rubric point (problem, solution,
   takeaways, audience, level, demo, differentiators)? Is the abstract within a typical ~1,200
   character limit? (Current abstract is longer — may need a trimmed variant.)
4. **Consistency** — the 16-slide deck outline should match the CFP session outline; the paper,
   blog, and results should use the same numbers (20 s vs 116 s, 5.6×).
5. **Unsupported claims** — flag anything stated as fact without a source or without the benchmark
   backing it.
6. **Speaker bio** — `CFP.md` §13 is written but should be expanded with years of experience and
   prior talks if available.

---

## 6. Known limitations (context for the reviewer)

- The demo workload is **Node.js simulating JVM/AI startup** (fixed CPU-bound work), not a real
  Spring Boot/PyTorch app. The "detected CPUs" log reads `cpu.max` the same way the JVM computes
  `ActiveProcessorCount`.
- The controller is **single-replica** (no leader election) and the duplicate-release guard is
  in-memory — flagged in the paper's "Limitations" section.
- **No pixel-level visual check** was performed on the DOCX/PPTX (the generating environment cannot
  render images back to the model). Structure was verified programmatically.
- The deck title slide and paper header now carry the speaker name.

---

## 7. Regeneration commands

```sh
# paper
/Users/mj/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3 tools/generate_paper.py

# 16-slide deck
/Users/mj/.dsh/dsh-runtimes/dsh-primary-runtime/dependencies/python/bin/python3 tools/generate_deck_detailed.py
```

Run from the repo root; outputs land in `deliverables/`.
