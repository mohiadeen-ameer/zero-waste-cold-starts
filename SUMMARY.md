# Project Summary & Review Handoff

> **Purpose:** feed this file to Claude Code (or any reviewer) to review the deliverables and
> suggest corrections. It contains the project overview, the exact facts and numbers used, and a
> review checklist.

---

## 1. Project at a glance

- **Title:** Zero-Waste Cold Starts on OpenShift — Taming Java & AI Startup Spikes with In-Place Pod Vertical Scaling
- **Target:** Red Hat Summit 2027 CFP — Breakout Session (40 min), Intermediate/Advanced
- **Speaker:** Mohiadeen Ameerkhan — Dell Technologies — Principal Software Engineer — Round Rock, Texas
- **Links:** https://www.linkedin.com/in/mohiadeen-ameer/ · https://github.com/mohiadeen-ameer · https://scholar.google.com/citations?user=u-GiG08AAAAJ
- **Repo:** https://github.com/mohiadeen-ameer/zero-waste-cold-starts (public)
- **Core idea:** a mutating admission webhook inflates a pod's CPU *requests & limits* before
  scheduling; a controller shrinks them back in place via the `pods/resize` subresource the moment
  the pod becomes Ready — **zero restarts, zero evictions**.

---

## 2. Deliverables to review

| File | What it is |
| --- | --- |
| `deliverables/zero-waste-cold-starts-paper.docx` | Technical paper (11 sections + appendix) |
| `deliverables/zero-waste-cold-starts-deck.pptx` | 16-slide diagram deck (10×5.625", Google-Slides style) |
| `CFP.md` | Complete copy-paste CFP submission |
| `BLOG.md` | Blog post |
| `README.md` | Project README (with mermaid diagram) |
| `ARCHITECTURE.md` | Detailed architecture (mermaid diagrams) |
| `RESULTS.md` | Benchmark results and raw evidence (Spring Boot) |
| `controller/server.js` | Independent webhook + resize controller (Node.js, no deps) |
| `springboot-demo/` | Real Spring Boot 3.3.5 (Java 21) benchmark workload |
| `deploy/` | CRD, RBAC, controller, webhook, demo manifests |
| `tools/generate_*.py`, `tools/benchmark.py` | Doc/deck generators + benchmark harness |

---

## 3. Key technical facts (verify these are correct)

- **In-Place Pod Vertical Scaling** (KEP-1287): alpha in Kubernetes 1.27–1.32 → beta (enabled by
  default) 1.33 → GA 1.35. Feature gate: `InPlacePodVerticalScaling`.
- **`pods/resize` subresource** accepts PATCH/PUT; only `spec.containers[*].resources` is mutable.
  Progress via `PodResizePending` / `PodResizeInProgress` conditions.
- **OpenShift:** Technology Preview since 4.14; on releases before it ships natively it is enabled via
  a `CustomNoUpgrade` FeatureSet in the `FeatureGate` object (`config.openshift.io/v1`). `*NoUpgrade`
  feature sets make the cluster permanently non-upgradeable, so use them for lab validation only.
- **JVM processor count** derives from the cgroup CPU *quota* (`cpu.max`), not requests/shares —
  JDK-8281181. The fix for post-scale-down thread bloat (`-XX:ActiveProcessorCount`) has a
  **measured trade-off** (see §6 below).
- **Memory limits cannot safely shrink** in place (OOM risk) — the POC boosts CPU only.
- **HPA** boot bursts can cause false scale-out → tune `behavior.scaleUp.stabilizationWindowSeconds`.
- Sources:
  - https://kubernetes.io/docs/tasks/configure-pod-container/resize-pod-resources/
  - https://github.com/kubernetes/enhancements/tree/master/keps/sig-node/1287-in-place-update-pod-resources
  - https://cloud.redhat.com/blog/in-place-resource-resize-of-openshift-pod-spec
  - https://github.com/google/kube-startup-cpu-boost (prior art, not reused)
  - https://bugs.openjdk.org/browse/JDK-8281181

---

## 4. Benchmark — real Spring Boot workload (N=3 each)

**Workload:** Spring Boot 3.3.5 (Java 21) + Spring Data JPA + H2 + Actuator, seeding **2,000,000**
reference records and warming an in-memory index before ready. **Clusters:** kind (Kubernetes v1.34.0,
containerd 2.1.3) and OpenShift Local 5.0 (Kubernetes 1.36.5, CRI-O); `InPlacePodVerticalScaling` on by
default.

| Variant | CPU during startup | Time to Ready (pod) | App boot | `availableProcessors` |
| --- | --- | --- | --- | --- |
| Boosted (500m → 2000m → 500m) | 2 vCPU | **16.7 s** (median 17.0, min 16.0, max 17.0, σ 0.6) | 13.6 s | **2** |
| Control (500m) | 0.5 vCPU | **49.7 s** (median 49.0, min 47.0, max 53.0, σ 3.1) | 37.3 s | 1 |
| Burstable (req 500m / lim 2000m, no webhook) | 2 vCPU | **18.0 s** (σ 0.0) | 14.6 s | 2 |
| Boosted + `-XX:ActiveProcessorCount=1` | 2 vCPU | 16.3 s (σ 0.6) | 13.7 s | 1 (forced) |

**Speedup ≈ 3.0× (pod) / 2.7× (app boot).** Zero restarts, zero evictions; cgroup `cpu.max =
50000/100000` after shrink.

**Scope (important):** validated on kind (K8s 1.34) **and** OpenShift Local 5.0 (K8s 1.36, CRI-O,
restricted-v2 SCC, non-root container). Speedup ~3.0× on kind, ~2.6× on OpenShift Local (single-node
lab, not production). Figures are for *this* workload only.

---

## 5. Reviewer objections addressed

1. **Evidence vs framing** → real Spring Boot benchmark, validated on kind + OpenShift Local; the ~3×
   figure is vs the 500m control, and the Burstable baseline (18 s) shows the speedup comes from the limit.
2. **More context needed** → repeated runs (N=3), mean/median/min/max/σ reported; control variance
   (σ 3.1, first-run warm-up) disclosed.
3. **`-XX:ActiveProcessorCount` guidance** → reworked to a *measured trade-off*: for this workload
   it had no startup penalty (16.3 s vs 16.7 s); caveat for JIT-heavy apps added; no longer a blanket
   recommendation.
4. **Session duration** → corrected to a **40-minute** breakout (was 50).
5. **Differentiator** → repositioned as *operationalizing + measuring* the pattern on OpenShift, not
   claiming novel technique vs. Google's `kube-startup-cpu-boost`.

---

## 6. Review checklist

1. **Factual accuracy** — §3 version/gate claims, §4 numbers.
2. **Typos / grammar** across all `.md` and the paper/deck text.
3. **CFP fit** — abstract length (trimmed to ~1,100 chars clean; still confirm the portal's limit),
   rubric points, 40-min duration.
4. **Consistency** — all docs must use 16.7 s / 49.7 s (~3×) on kind and 20.0 s / 51.3 s (~2.6×) on
   OpenShift Local.
5. **Unsupported claims** — flag anything stated as fact without source/benchmark backing.
6. **Speaker bio** — now includes 14 years + Dell OpenManage Enterprise + white paper + prior talks
   (Conf42 Cloud Native 2026, STAI 2026, AIC 2026).

---

## 7. Known limitations (context for the reviewer)

- Single-replica controller (no leader election); in-memory duplicate-release guard — flagged in the
  paper's "Limitations".
- Results are one workload, on kind and OpenShift Local; not a production multi-node OpenShift cluster
  or a multi-workload study.
- No pixel-level render check of the DOCX/PPTX (generating environment can't return images);
  structure verified programmatically.

---

## 8. Regeneration commands

```sh
# paper
python3 tools/generate_paper.py
# deck
python3 tools/generate_deck_detailed.py
# benchmark (after make cluster/images/load/deploy/demo)
python3 tools/benchmark.py springboot-boosted 3
python3 tools/benchmark.py springboot-control 3
python3 tools/benchmark.py springboot-boosted-apc1 3
```
