# Zero-Waste Cold Starts on OpenShift

*How In-Place Pod Vertical Scaling stops you from paying for CPU you only need for 30 seconds.*

Your Spring Boot service pegs 3.5 cores for 30 seconds while it scans the classpath, wires beans,
and lets the JIT warm up. Then it idles at 0.3 cores for the next 24 hours. Your PyTorch
inference service does the same thing while it imports Transformers and builds its model graph.
That 30-second spike is the most expensive 30 seconds in your cluster.

Today you have two bad options. Size the pod for the peak and you've reserved 3.5 cores that sit
~70% idle after boot — multiplied across hundreds of pods, that's real money. Size for steady
state and the Linux CFS throttles your pod to 0.5 cores during boot, so readiness probes crawl,
rolling updates stall, and the HPA scales out late.

There's a third option: **give the pod the CPU it needs to boot, then take it back the moment it
becomes ready — without a restart.** That's exactly what Kubernetes In-Place Pod Vertical Scaling
(the `pods/resize` subresource) makes possible.

## The mechanism in one diagram

```mermaid
sequenceDiagram
    autonumber
    participant API as kube-apiserver
    participant WH as Mutating Webhook
    participant KL as Kubelet
    participant CTL as Resize Controller

    API->>WH: Pod CREATE (500m/500m)
    WH-->>API: inflate to 2000m + save originals
    API->>KL: schedule @ 2 vCPU
    Note over KL: readiness passes → Ready=True
    CTL->>API: PATCH pods/resize → 500m/500m
    API->>KL: cgroup cpu.max = 50000/100000
    Note over KL: 0 restarts, 0 evictions
```

1. Your Deployment declares CPU for steady state only: `500m` request, `500m` limit.
2. A `StartupCPUBoost` custom resource targets that workload by label and says: *inflate to
   `2000m`, release on `Ready`*.
3. A **mutating admission webhook** intercepts pod creation and bumps the CPU *before the
   scheduler runs* — so the pod lands on a node with genuine spare capacity.
4. A **controller** watches the pod; the instant its readiness probe passes, it PATCHes
   `pods/resize`, and the kubelet updates the container's `cpu.max` live.

No drain. No eviction. No reconnect storm. The container never restarts.

## The result

I built a clean-room implementation (no reuse of existing startup-boost projects — just a
mutating webhook and controller in ~300 lines of dependency-free Node.js) and ran it on a local
`kind` cluster with Kubernetes v1.34. Two identical pods ran the same fixed amount of CPU-bound
"initialization" work; one was boosted, one wasn't.

| Workload | CPU during startup | Time to Ready | Restarts |
| --- | --- | --- | --- |
| Boosted (500m → 2000m → 500m) | 2 vCPU | **~20 s** | 0 |
| Control (500m, CFS-throttled) | 0.5 vCPU | **~116 s** | 0 |

**A 5.6× faster cold start** — and after boot, the boosted pod was back at `cpu.max =
50000/100000` (500m), with `restartCount = 0`.

There's a subtle detail in there worth paying attention to. The demo logs the cgroup-derived CPU
count the way the JVM computes `ActiveProcessorCount` — `ceil(quota/period)` from `cpu.max`:

```
[0.0s] start: detected-cpus=2        # boosted to 2000m
[19.9s] READY after 19.9s
[34.9s] steady-state detected-cpus=1  # after in-place shrink to 500m
```

## The gotchas that bite in production

**JVM thread-pool bloat.** OpenJDK reads the cgroup quota at startup to size its GC, JIT, and
ForkJoin pools. Boot with 4 vCPU and shrink to 0.5, and those pools don't shrink — you get
context-switching overhead at steady state. The fix is explicit: set
`-XX:ActiveProcessorCount=<steady-state-cores>` in `JAVA_TOOL_OPTIONS`.

**HPA false scale-out.** Boosted pods look like load to the autoscaler. Tune
`behavior.scaleUp.stabilizationWindowSeconds` so a 20-second boot burst doesn't trigger a
cascading scale-out.

**Memory can't safely shrink.** Lower a container's memory limit below its usage and you get an
OOM kill. Boost CPU only.

**Cluster Autoscaler.** Boosted requests make a pod temporarily "heavy," which can trigger node
provisioning that's wasteful after the shrink. Prefer static node pools or deliberate headroom.

## Boost vs. VPA vs. Quarkus

- **Startup CPU boost** — best for existing Spring Boot/.NET/Node apps where code changes aren't
  feasible and zero-eviction resizing is required.
- **OpenShift VPA** — best for long-term right-sizing across days/weeks, not 30-second spikes.
- **Quarkus / build-time initialization** — best for greenfield Java where you can eliminate the
  startup work entirely.

## Try it yourself

```sh
git clone https://github.com/mohiadeen-ameer/zero-waste-cold-starts
cd zero-waste-cold-starts
make cluster && make images && make load && make deploy && make demo
make observe
```

The full paper, slide deck, and benchmark evidence are in the repo. If you're sizing Java or AI
pods for their startup spike, you can stop now.
