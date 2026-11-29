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
trait: intense, short-lived CPU spikes during initialization, often several times the steady-state
rate for under a minute, then near-idle operation. On OpenShift, platform teams face a losing
trade-off. They can over-provision CPU to survive the startup peak and leave most of that capacity
idle afterward, or size for steady state and accept CFS throttling, slow readiness probes, and
delayed HPA scale-outs.

This session removes startup over-provisioning on OpenShift without evicting pods or churning nodes.
Using Kubernetes In-Place Pod Vertical Scaling (the `pods/resize` subresource) and a startup-CPU-boost
controller, a mutating admission webhook injects extra vCPU at pod creation, and a controller reverts
it to the steady-state baseline as soon as the readiness probe goes green. You will learn the
FeatureGate, SCC, and RBAC setup, how to reason about the JVM thread-pool trade-off after CPU
scale-down, and how to tune HPA stabilization windows. We share a measured result on a real Spring
Boot workload: a ~3× faster cold start (16.7 s vs 49.7 s, mean of 3 runs) with no pod restarts or
evictions. The implementation is open source.

> **Scope note:** the benchmark is a **kind-based prototype** on Kubernetes 1.34 using a real Spring
> Boot (JVM) workload. OpenShift is the **intended deployment context**; the OpenShift specifics
> (FeatureGate/SCC/RBAC) are documented but not yet validated on a live OpenShift cluster.

---

## 7. What Attendees Will Learn (Learning Outcomes)

By the end of this session, attendees will be able to:

1. **Diagnose** bimodal CPU usage and CFS throttling from pod metrics, and quantify the idle-vCPU
   waste caused by peak sizing.
2. **Configure** Kubernetes In-Place Pod Vertical Scaling (`pods/resize`) on OpenShift: the feature
   gate, SCCs, and least-privilege RBAC, plus a startup-CPU-boost mutating webhook and controller.
3. **Manage** the JVM thread-pool trade-off after CPU scale-down, including when `-XX:ActiveProcessorCount`
   helps and when it must be measured first.
4. **Tune** HPA stabilization windows so a boot burst doesn't trigger cascading scale-outs, and
   **choose** the right strategy with a decision matrix (startup boost vs OpenShift VPA vs Quarkus).

---

## 8. Target Audience

Platform engineers, SREs, OpenShift administrators, and performance-minded application architects who
run (or pay for) Java, .NET, and Python/AI microservices at scale. Attendees should be comfortable
with pods, Deployments, and the basics of OpenShift resource management; deeper Kubernetes internals
are explained as we go.

---

## 9. Prerequisites

- Familiarity with OpenShift/Kubernetes pods, CPU requests/limits, and readiness probes.
- Optional: a laptop with `kind`, `kubectl`, and Docker to follow the live demo locally (all manifests
  are public).

---

## 10. Session Outline

| # | Section | Focus |
|---|---------|-------|
| 1 | The bimodal resource problem | Spring Boot/AI pods spike to several cores for 30 s, then idle for hours (illustrative) |
| 2 | The operational lose-lose | Peak sizing leaves ~90% of reserved vCPU idle; steady-state sizing causes CFS throttling |
| 3 | Why node consolidation isn't enough | Evictions break stateful and long-lived connections |
| 4 | In-Place Pod Vertical Scaling | `pods/resize` updates Linux cgroups live, no restart |
| 5 | Startup-CPU-boost architecture | Webhook inflates, scheduler places, readiness, controller shrinks |
| 6 | OpenShift implementation & security | StartupCPUBoost CRD, restricted-v2 SCC, scoped RBAC |
| 7 | **Live demo** | Real Spring Boot pod: creation, 4× CPU allocation, instant post-ready shrink |
| 8 | Gotcha #1: JVM thread bloat | `ActiveProcessorCount` and the measured trade-off |
| 9 | Gotcha #2: HPA & memory limits | Stabilization windows; why memory can't shrink in place |
| 10 | Benchmark & decision matrix | Static sizing vs boost vs VPA vs Quarkus |
| 11 | Takeaways & Q&A | 3 bullets + open-source repo |

---

## 11. Why This Session Stands Out

- **It is an operational playbook, not a new mechanism.** Google's `kube-startup-cpu-boost` already
  exists, so we make no novelty claim there. The value is the OpenShift specifics: the exact
  FeatureGate, SCC, and RBAC setup, the failure modes, and a decision matrix, backed by our own
  measurements of where the pattern helps and where it does not.
- **We ran the benchmark so you don't have to trust a slide.** A real Spring Boot workload, three runs
  each, mean and standard deviation reported. We also measured the `-XX:ActiveProcessorCount`
  trade-off rather than asserting it.
- **It covers the failure modes a demo skips.** SCCs and RBAC, JVM thread-pool bloat, HPA
  stabilization, memory-limit OOM risk, and Cluster Autoscaler interaction.
- **The timing is good.** In-Place Pod Vertical Scaling reached GA in Kubernetes 1.35 and is available
  on modern OpenShift releases. This session makes that capability concrete.
- **It fits either slot.** A 40-minute breakout with a live demo, or a tight 20-minute lightning talk.

---

## 12. Demo & Evidence

- Local `kind` cluster, Kubernetes v1.34.0, containerd 2.1.3, `InPlacePodVerticalScaling` enabled.
- Workload: **real Spring Boot 3.3.5 (Java 21) + JPA + H2**, seeding 2,000,000 records and warming an
  in-memory index at startup.
- Boost policy: 500m → 2000m, release on `Ready=True`.
- Boosted pod: Ready in **16.7 s** (mean of 3, σ 0.6), reverted to 500m (`cpu.max = 50000/100000`),
  **restartCount = 0**.
- Control pod (no boost): Ready in **49.7 s** (mean of 3, σ 3.1).
- The real JVM's `Runtime.availableProcessors()` reports `2` while boosted and `1` for control: the
  exact `ActiveProcessorCount` mechanism discussed in the talk.
- **Scope:** kind-based prototype; OpenShift is the intended deployment context (SCC/RBAC/FeatureGate
  documented, not yet validated on OpenShift).

---

## 13. Speaker Bio

**Mohiadeen Ameer** is a Principal Software Engineer at **Dell Technologies** in Round Rock, Texas,
where he works on Kubernetes, OpenShift, and cloud-native platform engineering. His focus is
large-scale Java and AI/ML workloads, resource optimization, and platform reliability.

- LinkedIn: https://www.linkedin.com/in/mohiadeen-ameer/
- GitHub: https://github.com/mohiadeen-ameer

---

## 14. Keywords / Tags

`OpenShift`, `Kubernetes`, `In-Place Pod Vertical Scaling`, `pods/resize`, `startup CPU boost`,
`Spring Boot`, `JVM`, `ActiveProcessorCount`, `HPA`, `VPA`, `Quarkus`, `cost optimization`,
`CFS throttling`
