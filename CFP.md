# Red Hat Summit 2027 — Complete Session Proposal

> Copy-paste ready. Each section maps to a Red Hat Summit CFP portal field.

---

## 1. Session Title

**Zero-Waste Cold Starts on OpenShift: Taming Java & AI Startup Spikes with In-Place Pod Vertical Scaling**

---

## 2. Session Format

**Breakout Session (40 minutes)** — also deliverable as a **20-minute Lightning Talk** (see §11).

---

## 3. Primary Topic Area

**Application of Red Hat technologies**

---

## 4. Secondary Topic Area

**Development trends**

---

## 5. Technical Level

**Intermediate / Advanced**

---

## 6. Abstract (copy-paste ready)

Enterprise workloads built on Spring Boot, .NET, Node.js, and Python AI frameworks share a costly
operational trait: intense, short-lived CPU spikes during initialization (3–8× steady-state for
15–60 seconds) followed by low steady-state utilization. On Red Hat OpenShift, platform teams are
forced into a losing trade-off — over-provisioning pod CPU requests to survive startup peaks
(leaving massive compute idle post-boot) or sizing for steady state (causing CFS throttling, slow
readiness probes, and delayed HPA scale-outs).

In this session, we eliminate startup over-provisioning on OpenShift **without pod evictions or node
churn**. Using Kubernetes In-Place Pod Vertical Scaling (the `pods/resize` subresource) and a
startup-CPU-boost controller, we show how a mutating admission webhook injects extra vCPU at pod
creation and reverts the container to its steady-state baseline the moment its readiness probe
passes. You will learn how to configure this under OpenShift Security Context Constraints (SCCs) and
RBAC, reason about the JVM thread-pool trade-off (`-XX:ActiveProcessorCount`) after CPU scale-down,
tune HPA stabilization windows, and benchmark this against OpenShift VPA and Quarkus. We share a
measured result on a real Spring Boot workload — a **~3× faster cold start (16.7 s vs 49.7 s, mean
of 3 runs)** with **zero restarts and zero evictions** — plus the open-source implementation.

> **Scope note:** the benchmark is a **kind-based prototype** on Kubernetes 1.34 using a real
> Spring Boot (JVM) workload. OpenShift is the **intended deployment context**; the OpenShift
> specifics (FeatureGate/SCC/RBAC) are documented but not yet validated on a live OpenShift cluster.

---

## 7. What Attendees Will Learn (Learning Outcomes)

By the end of this session, attendees will be able to:

1. **Diagnose** bimodal CPU usage and CFS throttling from pod metrics, and quantify idle-vCPU waste
   from peak-sizing.
2. **Configure** Kubernetes In-Place Pod Vertical Scaling (`pods/resize`) on OpenShift — feature
   gate, SCCs, and least-privilege RBAC — and deploy a startup-CPU-boost mutating webhook +
   controller.
3. **Reason about** the JVM thread-pool trade-off: after CPU scale-down the GC/JIT/ForkJoin pools
   stay sized for the boosted core count, and `-XX:ActiveProcessorCount` fixes that — but it must be
   measured (in our test it carried no startup penalty for this workload). Tune HPA stabilization
   windows so boot bursts don't trigger cascading scale-outs.
4. **Choose** the right strategy using a decision matrix: startup CPU boost vs. OpenShift VPA vs.
   Quarkus build-time initialization.

---

## 8. Target Audience

Platform engineers, SREs, OpenShift administrators, and performance-minded application architects
who run (or pay for) Java, .NET, and Python/AI microservices at scale. Attendees should be
comfortable with pods, Deployments, and the basics of OpenShift resource management; deep Kubernetes
internals are explained as we go.

---

## 9. Prerequisites

- Familiarity with OpenShift/Kubernetes pods, CPU requests/limits, and readiness probes.
- Optional: a laptop with `kind`, `kubectl`, and Docker if you want to follow the live demo locally
  (all manifests are public).

---

## 10. Session Outline

| # | Section | Focus |
|---|---------|-------|
| 1 | The bimodal resource problem | Spring Boot/AI pods spike 3.5 cores for 30 s, then idle at 0.3 cores for 24 h |
| 2 | The operational lose-lose | Peak sizing = ~70% idle vCPU; steady-state sizing = CFS throttling |
| 3 | Why node consolidation isn't enough | Evictions break stateful/long-lived connections |
| 4 | In-Place Pod Vertical Scaling | `pods/resize` updates Linux cgroups live, no restart |
| 5 | Startup-CPU-boost architecture | Webhook inflates → scheduler → readiness → controller shrinks |
| 6 | OpenShift implementation & security | StartupCPUBoost CRD, restricted-v2 SCC, scoped RBAC |
| 7 | **Live demo** | Real Spring Boot pod: creation, 4× CPU allocation, instant post-ready shrink |
| 8 | Gotcha #1: JVM thread bloat | `ActiveProcessorCount` — the measured trade-off |
| 9 | Gotcha #2: HPA & memory limits | Stabilization windows; why memory can't shrink in place |
| 10 | Benchmark & decision matrix | Static sizing vs. boost vs. VPA vs. Quarkus |
| 11 | Takeaways & Q&A | 3 bullets + open-source repo |

---

## 11. Why This Session Stands Out (Differentiators)

- **The operational playbook, not the mechanism.** Google's `kube-startup-cpu-boost` already exists;
  this session is not claiming novelty in the technique. Its value is *operationalizing it on
  OpenShift*: the FeatureGate/SCC/RBAC setup, the failure modes, a decision matrix — plus independent
  measurements that verify where the pattern helps and where it doesn't.
- **A measured result, not a slideware promise.** We benchmark a real Spring Boot workload (3 runs
  each, mean + σ reported): ~3× faster cold start, and we *measure* the `-XX:ActiveProcessorCount`
  trade-off instead of asserting it.
- **The full production picture**, not a happy-path demo: SCCs/RBAC, JVM thread-pool bloat, HPA
  stabilization, memory-limit OOM risk, and Cluster Autoscaler interaction.
- **Timely and forward-looking**: In-Place Pod Vertical Scaling hit GA in Kubernetes 1.35 and is
  available on modern OpenShift releases — this makes that capability concrete and safe.
- **Adaptable format**: 40-minute breakout with live demo, or a tight 20-minute lightning talk.

---

## 12. Demo & Evidence

- Local `kind` cluster, Kubernetes v1.34.0, containerd 2.1.3, `InPlacePodVerticalScaling` enabled.
- Workload: **real Spring Boot 3.3 (Java 21) + JPA + H2**, seeding 2,000,000 records + warming an
  in-memory index at startup.
- Boost policy: 500m → 2000m, release on `Ready=True`.
- Boosted pod: Ready in **16.7 s** (mean of 3, σ 0.6), reverted to 500m (`cpu.max = 50000/100000`),
  **restartCount = 0**.
- Control pod (no boost): Ready in **49.7 s** (mean of 3, σ 3.1).
- The real JVM's `Runtime.availableProcessors()` reports `2` while boosted and `1` for control —
  the exact `ActiveProcessorCount` mechanism discussed in the talk.
- **Scope:** kind-based prototype; OpenShift is the intended deployment context (SCC/RBAC/FeatureGate
  documented, not yet validated on OpenShift).

---

## 13. Speaker Bio

**Mohiadeen Ameer** is a Principal Software Engineer at **Dell Technologies** (Round Rock, Texas),
specializing in Kubernetes, OpenShift, and cloud-native platform engineering. He works on
large-scale Java and AI/ML workloads, with a focus on resource optimization, cost efficiency, and
platform reliability.

- LinkedIn: https://www.linkedin.com/in/mohiadeen-ameer/
- GitHub: https://github.com/mohiadeen-ameer

---

## 14. Keywords / Tags

`OpenShift`, `Kubernetes`, `In-Place Pod Vertical Scaling`, `pods/resize`, `startup CPU boost`,
`Spring Boot`, `JVM`, `ActiveProcessorCount`, `HPA`, `VPA`, `Quarkus`, `cost optimization`,
`CFS throttling`
