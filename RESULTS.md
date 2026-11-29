# Benchmark Results

Full evidence for the "5.6× faster cold start" claim in the paper, deck, and blog.

## Environment

| Item | Value |
| --- | --- |
| Cluster | `kind` v0.30.0, Kubernetes **v1.34.0** (2 nodes) |
| Container runtime | containerd **2.1.3** |
| Feature gate | `InPlacePodVerticalScaling` (default-on in 1.33+) |
| Controller | Node.js 22 (alpine), zero third-party runtime dependencies |
| Workload | Node.js demo: fixed CPU-bound initialization across 4 workers, then idle |

## Method

Two Deployments run the **same image, same env, and same fixed work amount**; only the label
differs. Both declare a steady-state request/limit of **500m**.

- `spring-demo-boosted` carries `boost: java-startup` → the webhook inflates it to **2000m** and
  the controller reverts it on `Ready`.
- `spring-demo-control` carries no boost label → stays at **500m** the whole time.

"Time to Ready" = pod creation timestamp → `Ready=True` condition transition.

## Results

| Workload | CPU during startup | Time to Ready | CPU after Ready | Restarts |
| --- | --- | --- | --- | --- |
| Boosted (500m → 2000m → 500m) | 2000m (2 vCPU) | **~20 s** | 500m | **0** |
| Control (500m) | 500m (0.5 vCPU) | **~116 s** | 500m | 0 |
| **Speedup** | | **5.6×** | | |

## Evidence

### Boosted pod — cgroup quota after revert

```
cpu.max: 50000 100000     # = 500m (2000m would be 200000 100000)
nproc: 10                 # node cores; quota governs the pod, not nproc
restartCount=0  ready=True
```

### Boosted pod — app logs (cgroup-derived CPU count = JVM ActiveProcessorCount analog)

```
[0.0s] start: workers=4 units=50000000000 detected-cpus=2
[0.0s] http on :8080
[19.9s] READY after 19.9s (detected-cpus=2)
[34.9s] steady-state detected-cpus=1
[49.9s] steady-state detected-cpus=1
```

### Control pod — app logs

```
[0.0s] start: workers=4 units=50000000000 detected-cpus=1
[0.0s] http on :8080
[115.9s] READY after 115.9s (detected-cpus=1)
```

### Controller logs — BOOST then RELEASE

```
BOOST demo/spring-demo-boosted-... via java-startup-boost (+7 patch ops)
RELEASE demo/spring-demo-boosted-...: CPU reverted to {"app":{"request":"500m","limit":"500m"}}
```

### Pod lifecycle (polled)

```
t=  0s  spring-demo-boosted  NotReady  req=2    lim=2    boost=java-startup-boost
t= 18s  spring-demo-boosted  NotReady  req=2    lim=2    boost=java-startup-boost
t= 22s  spring-demo-boosted  Ready     req=500m lim=500m  boost=java-startup-boost reverted=true
...
t=117s  spring-demo-control  Ready     req=500m lim=500m  (never boosted)
```

The boosted pod ran at `req=2` (2000m) from creation until `Ready`, then was reverted in place to
`500m` with `reverted=true` and zero restarts.

## Reproduction

```sh
git clone https://github.com/mohiadeen-ameer/zero-waste-cold-starts
cd zero-waste-cold-starts
make cluster && make images && make load && make deploy && make demo
python3 tools/observe.py 240   # polls the pods and prints startup times
```

To re-tune the startup duration, change `WORK_UNITS` in
`deploy/demo/app-boosted.yaml` and `deploy/demo/app-control.yaml` (both must match).
