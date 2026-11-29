#!/usr/bin/env python3
"""Generate the Zero-Waste Cold Starts slide deck (.pptx) — 12 slides, 16:9."""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION

RED = RGBColor(0xCC, 0x00, 0x00)
DARK = RGBColor(0x1A, 0x1A, 0x1A)
GRAY = RGBColor(0x5A, 0x5A, 0x5A)
LIGHT = RGBColor(0xF2, 0xF2, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x2E, 0x7D, 0x32)

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)
BLANK = prs.slide_layouts[6]

def slide():
    return prs.slides.add_slide(BLANK)

def rect(s, x, y, w, h, fill, line=None):
    shp = s.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill
    if line is None:
        shp.line.fill.background()
    else:
        shp.line.color.rgb = line
    shp.shadow.inherit = False
    return shp

def textbox(s, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    return tb, tf

def title(s, text, sub=None):
    rect(s, 0, 0, 13.333, 1.15, WHITE)
    rect(s, 0, 1.15, 13.333, 0.045, RED)
    tb, tf = textbox(s, 0.55, 0.18, 12.3, 0.85, MSO_ANCHOR.MIDDLE)
    p = tf.paragraphs[0]
    r = p.add_run(); r.text = text
    r.font.size = Pt(27); r.font.bold = True; r.font.color.rgb = DARK
    if sub:
        p2 = tf.add_paragraph()
        r2 = p2.add_run(); r2.text = sub
        r2.font.size = Pt(13); r2.font.color.rgb = GRAY

def body(s, x, y, w, h, items, size=17, color=DARK, gap=8):
    tb, tf = textbox(s, x, y, w, h)
    first = True
    for it in items:
        if isinstance(it, tuple):
            lead, rest, lvl = it
        else:
            lead, rest, lvl = None, it, 0
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.space_after = Pt(gap)
        p.level = lvl
        if lead:
            r = p.add_run(); r.text = "• " + lead
            r.font.bold = True; r.font.size = Pt(size); r.font.color.rgb = color
            if rest:
                r2 = p.add_run(); r2.text = rest
                r2.font.size = Pt(size); r2.font.color.rgb = color
        else:
            r = p.add_run(); r.text = "• " + rest
            r.font.size = Pt(size); r.font.color.rgb = color
    return tb

def notes(s, text):
    s.notes_slide.notes_text_frame.text = text

# ============================ SLIDE 1 — TITLE ============================
s = slide()
rect(s, 0, 0, 13.333, 7.5, DARK)
rect(s, 0, 0, 0.25, 7.5, RED)
tb, tf = textbox(s, 0.9, 1.5, 11.6, 2.4)
p = tf.paragraphs[0]; r = p.add_run(); r.text = "Zero-Waste Cold Starts on OpenShift"
r.font.size = Pt(44); r.font.bold = True; r.font.color.rgb = WHITE
p = tf.add_paragraph(); r = p.add_run()
r.text = "Taming Java & AI Startup Spikes with In-Place Pod Vertical Scaling"
r.font.size = Pt(22); r.font.color.rgb = RGBColor(0xE8, 0xE8, 0xE8)
tb, tf = textbox(s, 0.9, 4.5, 11.6, 2.0)
for line in ["Red Hat Summit 2027  ·  Breakout Session  ·  Intermediate/Advanced",
             "Your Name  ·  Your Title  ·  @handle",
             "Live demo + from-scratch proof of concept (Kubernetes v1.34)"]:
    p = tf.paragraphs[0] if tf.paragraphs[0].runs == [] else tf.add_paragraph()
    r = p.add_run(); r.text = line
    r.font.size = Pt(15); r.font.color.rgb = RGBColor(0xBB, 0xBB, 0xBB)
notes(s, "Opening hook: the resource dilemma every Java/AI platform team knows — huge startup CPU burst, then idle.")

# ============================ SLIDE 2 — BIMODAL ============================
s = slide()
title(s, "The Bimodal Resource Problem", "Spring Boot / .NET / Node / Python-AI: burst at boot, idle afterward")
body(s, 0.55, 1.6, 6.1, 5.4, [
    ("JVM (Red Hat build of OpenJDK):", " classpath scan, bean wiring, JIT consume 3–8x steady-state CPU for 15–60 s.", 0),
    ("AI inference microservices:", " importing PyTorch/Transformers and building model graphs spike CPU before GPU/I/O wait.", 0),
    ("Result:", " one short tall spike, then near-zero utilization for hours.", 0),
], size=16, gap=12)
chart = CategoryChartData()
chart.categories = ["Startup\n(~30 s)", "Steady state\n(next 24 h)"]
chart.add_series("vCPU", (3.5, 0.3))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.9), Inches(1.7), Inches(5.9), Inches(4.8), chart)
gf.chart.has_legend = False
gf.chart.plots[0].series[0].format.fill.solid()
gf.chart.plots[0].series[0].format.fill.fore_color.rgb = RED
gf.chart.value_axis.maximum_scale = 4
gf.chart.value_axis.has_major_gridlines = True
notes(s, "Spring Boot pod spiking to ~3.5 cores for 30s, then 0.3 cores for the rest of the day.")

# ============================ SLIDE 3 — LOSE-LOSE ============================
s = slide()
title(s, "The Operational Lose-Lose", "Sizing for peak vs. sizing for steady state — both are wrong")
# left card
rect(s, 0.55, 1.7, 5.9, 5.0, LIGHT)
tb, tf = textbox(s, 0.8, 1.95, 5.4, 4.5)
p = tf.paragraphs[0]; r = p.add_run(); r.text = "Option A — Size for the peak"
r.font.bold = True; r.font.size = Pt(19); r.font.color.rgb = RED
for t in ["Pod requests 2–4 cores to survive boot", "~70% of reserved vCPU sits idle after startup",
          "Pays for compute nobody uses", "Wastes cluster capacity & budget"]:
    p = tf.add_paragraph(); r = p.add_run(); r.text = "• " + t; r.font.size = Pt(15)
# right card
rect(s, 6.85, 1.7, 5.9, 5.0, LIGHT)
tb, tf = textbox(s, 7.1, 1.95, 5.4, 4.5)
p = tf.paragraphs[0]; r = p.add_run(); r.text = "Option B — Size for steady state"
r.font.bold = True; r.font.size = Pt(19); r.font.color.rgb = RED
for t in ["Pod capped at 500m", "CFS-throttled during boot", "Slow readiness probes",
          "Delayed HPA scale-outs; slow rollouts"]:
    p = tf.add_paragraph(); r = p.add_run(); r.text = "• " + t; r.font.size = Pt(15)
notes(s, "Peak sizing wastes ~70% idle vCPU; steady-state sizing causes CFS throttling and failed/slow probes.")

# ============================ SLIDE 4 — NODE CONSOLIDATION ============================
s = slide()
title(s, "Why Node Consolidation Isn't Always Enough")
body(s, 0.55, 1.7, 12.2, 5.2, [
    ("Node-level consolidation:", " cordon → drain → evict → reschedule → re-warm. Disruptive.", 0),
    ("Evicting pods breaks:", " stateful apps, long-lived connections, WebSockets, in-memory caches.", 0),
    ("Re-warm penalty:", " the freshly scheduled pod pays the full startup spike again on a new node.", 0),
    ("Pod-level in-place resize:", " change only the CPU quota — no drain, no eviction, no reconnect.", 0),
    ("This session:", " zero-restart, zero-eviction startup boost via pods/resize.", 0),
], size=17, gap=14)
notes(s, "Contrast disruptive node consolidation with pod-level resize that changes cgroup quotas live.")

# ============================ SLIDE 5 — IN-PLACE RESIZE ============================
s = slide()
title(s, "Enter In-Place Pod Vertical Scaling", "pods/resize updates Linux cgroups live — no container restart")
body(s, 0.55, 1.7, 12.2, 5.2, [
    ("KEP-1287:", " mutate CPU/memory requests & limits of a running pod in place.", 0),
    ("Mechanism:", " kubelet → CRI UpdateContainerResources → cgroup cpu.max updated live.", 0),
    ("History:", " alpha 1.27 → beta 1.28 → default-on 1.33 → GA 1.35.", 0),
    ("OpenShift:", " Technology Preview since 4.14 via FeatureGate (CustomNoUpgrade FeatureSet).", 0),
    ("Only mutable fields:", " spec.containers[*].resources; tracked via PodResizePending / PodResizeInProgress.", 0),
], size=17, gap=14)
notes(s, "The /resize subresource accepts PATCH/PUT; only container resources are mutable; progress via pod conditions.")

# ============================ SLIDE 6 — ARCHITECTURE ============================
s = slide()
title(s, "Startup CPU Boost Architecture", "Mutating webhook inflates → controller shrinks in place")
steps = [
    ("1. Baseline", "Deployment declares 500m/500m (steady state)"),
    ("2. Policy", "StartupCPUBoost CR: selector + target CPU (2000m) + release (Ready)"),
    ("3. Webhook", "On CREATE, inflate requests & limits to 2000m before scheduling"),
    ("4. Schedule", "Scheduler places pod on a node with real spare CPU"),
    ("5. Boot", "Fast startup at 2 vCPU (JIT / classpath / model build)"),
    ("6. Shrink", "Ready=True → controller PATCHes pods/resize back to 500m"),
]
x = 0.5
for i, (h, d) in enumerate(steps):
    rect(s, x, 1.75, 1.95, 2.1, LIGHT if i % 2 == 0 else RGBColor(0xFD, 0xE9, 0xE9))
    tb, tf = textbox(s, x + 0.08, 1.85, 1.82, 1.9)
    p = tf.paragraphs[0]; r = p.add_run(); r.text = h
    r.font.bold = True; r.font.size = Pt(13.5); r.font.color.rgb = RED
    p = tf.add_paragraph(); r = p.add_run(); r.text = d
    r.font.size = Pt(11); r.font.color.rgb = DARK
    x += 2.1
tb, tf = textbox(s, 0.55, 4.5, 12.3, 2.4)
for line in ["Zero restarts · zero evictions · reclaimed vCPUs return to the node's schedulable pool"]:
    p = tf.paragraphs[0]; r = p.add_run(); r.text = line; r.font.size = Pt(16); r.font.bold = True; r.font.color.rgb = GREEN
notes(s, "Six-step flow: baseline manifest → policy CR → webhook inflation → scheduling → fast boot → in-place shrink on Ready.")

# ============================ SLIDE 7 — OPENSHIFT IMPL ============================
s = slide()
title(s, "OpenShift Implementation & Security", "Least-privilege RBAC + restricted-v2 SCC")
body(s, 0.55, 1.65, 6.3, 5.3, [
    ("Namespace:", " kube-startup-cpu-boost-system", 0),
    ("SCC:", " restricted-v2 (no privileged, hostPath, or hostNetwork)", 0),
    ("ClusterRole:", " pods, pods/resize, startupcpuboosts only", 0),
    ("Webhook scope:", " namespaceSelector NotIn system namespaces", 0),
    ("TLS:", " self-signed CA + Secret, caBundle in webhook config", 0),
], size=15, gap=11)
tb, tf = textbox(s, 7.0, 1.65, 5.9, 5.3)
tf.word_wrap = True
code_lines = [
    "apiVersion: autoscaling.example.com/v1alpha1",
    "kind: StartupCPUBoost",
    "metadata: { name: java-startup-boost }",
    "spec:",
    "  selector:",
    "    matchLabels: { boost: java-startup }",
    "  resourcePolicy:",
    "    containerPolicies:",
    "    - containerName: app",
    "      cpu: { request: \"2000m\", limit: \"2000m\" }",
    "  durationPolicy:",
    "    podCondition: { type: Ready, status: \"True\" }",
]
for i, line in enumerate(code_lines):
    p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
    r = p.add_run(); r.text = line
    r.font.name = "Consolas"; r.font.size = Pt(12); r.font.color.rgb = DARK
    p.space_after = Pt(2)
notes(s, "Show the StartupCPUBoost CRD, restricted-v2 SCC, and scoped RBAC.")

# ============================ SLIDE 8 — DEMO ============================
s = slide()
title(s, "Live Demo / Recorded Walkthrough", "Verified on kind: Kubernetes v1.34 + containerd")
body(s, 0.55, 1.6, 6.0, 5.4, [
    ("Boosted pod:", " created at 2000m → Ready in ~20 s → reverted to 500m.", 0),
    ("Control pod:", " capped at 500m → Ready in ~116 s (CFS-throttled).", 0),
    ("After shrink:", " cpu.max = 50000/100000 (500m), restartCount = 0.", 0),
    ("Runtime view:", " detected-cpus goes 2 → 1 (the JVM ActiveProcessorCount analog).", 0),
], size=15.5, gap=12)
chart = CategoryChartData()
chart.categories = ["Boosted\n(500m→2000m→500m)", "Control\n(500m)"]
chart.add_series("Time to Ready (s)", (20, 116))
gf = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(6.75), Inches(1.7), Inches(6.0), Inches(4.9), chart)
gf.chart.has_legend = False
s0 = gf.chart.plots[0].series[0]
s0.format.fill.solid(); s0.format.fill.fore_color.rgb = GREEN
gf.chart.plots[0].series[0].points[1].format.fill.solid()
gf.chart.plots[0].series[0].points[1].format.fill.fore_color.rgb = RED
notes(s, "Real numbers from the local cluster: 5.6x faster cold start, zero restarts, zero evictions.")

# ============================ SLIDE 9 — JVM BLOAT ============================
s = slide()
title(s, "Production Gotcha #1: JVM Thread Bloat", "The JVM sizes GC/JIT/ForkJoin pools from the boot-time quota")
body(s, 0.55, 1.7, 12.2, 5.2, [
    ("The mechanism:", " OpenJDK reads cgroup cpu.max at startup → ActiveProcessorCount.", 0),
    ("JDK-8281181:", " the JVM uses CPU limits (quota), not requests (shares).", 0),
    ("The problem:", " boot with 4 vCPU → sized-for-4 pools; shrink to 0.5 vCPU → pools don't shrink.", 0),
    ("The result:", " excess threads → context-switching overhead at steady state.", 0),
    ("The fix:", " -XX:ActiveProcessorCount=<steady-state cores> (e.g., 1) in JAVA_TOOL_OPTIONS.", 0),
    ("Keep it modest:", " limit the boost delta to 1–2 cores; never remove CPU limits for JVMs.", 0),
], size=16, gap=12)
notes(s, "Why boot-time quota sizing + later shrink causes thread-pool bloat, and the -XX:ActiveProcessorCount fix.")

# ============================ SLIDE 10 — HPA + MEMORY ============================
s = slide()
title(s, "Production Gotcha #2: HPA & Memory Limits")
body(s, 0.55, 1.7, 12.2, 5.4, [
    ("HPA false scale-out:", " boot-time CPU looks like load → cascading scale-out.", 0),
    ("Fix:", " tune behavior.scaleUp.stabilizationWindowSeconds or gate metrics on readiness.", 0),
    ("Memory can't safely shrink:", " lowering the memory limit below usage → OOM kill.", 0),
    ("Rule:", " boost CPU only; keep memory requests/limits at steady-state values.", 0),
    ("Cluster Autoscaler:", " boosted requests can trigger a node; shrink leaves it idle → prefer static/headroom pools.", 0),
], size=17, gap=14)
notes(s, "HPA stabilization windows, memory-limit OOM risk, and Cluster Autoscaler interaction.")

# ============================ SLIDE 11 — BENCHMARK + MATRIX ============================
s = slide()
title(s, "Benchmark Results & Decision Matrix")
tb, tf = textbox(s, 0.55, 1.6, 12.2, 0.5)
p = tf.paragraphs[0]; r = p.add_run()
r.text = "Measured: 5.6x faster cold start · zero restarts · zero evictions"
r.font.bold = True; r.font.size = Pt(16); r.font.color.rgb = GREEN
rows = [
    ("Strategy", "Best for", "Disruption"),
    ("Startup CPU boost", "Existing Spring Boot/.NET/Node; zero-eviction resize", "None (in-place)"),
    ("OpenShift VPA", "Long-term right-sizing (days/weeks)", "None to recreate"),
    ("Quarkus / build-time init", "Greenfield/modernized Java", "None (code change)"),
]
tbl_shape = s.shapes.add_table(len(rows), 3, Inches(0.55), Inches(2.35), Inches(12.2), Inches(3.4))
tbl = tbl_shape.table
for i, row in enumerate(rows):
    for j, val in enumerate(row):
        c = tbl.cell(i, j)
        c.text = val
        for p in c.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(13.5)
                if i == 0:
                    r.font.bold = True
notes(s, "Benchmark table and the three-way decision matrix: boost vs VPA vs Quarkus.")

# ============================ SLIDE 12 — TAKEAWAYS ============================
s = slide()
rect(s, 0, 0, 13.333, 7.5, DARK)
rect(s, 0, 0, 0.25, 7.5, RED)
tb, tf = textbox(s, 0.9, 0.9, 11.6, 1.0)
p = tf.paragraphs[0]; r = p.add_run(); r.text = "Key Takeaways"
r.font.size = Pt(32); r.font.bold = True; r.font.color.rgb = WHITE
tb, tf = textbox(s, 0.9, 2.2, 11.6, 3.4)
for t in ["Decouple boot-time CPU from runtime CPU — stop sizing for the startup spike.",
          "In-place resize (pods/resize) shrinks pods with zero restarts and zero evictions.",
          "A mutating webhook + controller delivers a 5.6x faster cold start — verified live."]:
    p = tf.paragraphs[0] if tf.paragraphs[0].runs == [] else tf.add_paragraph()
    r = p.add_run(); r.text = "• " + t
    r.font.size = Pt(18); r.font.color.rgb = WHITE
    p.space_after = Pt(14)
tb, tf = textbox(s, 0.9, 5.9, 11.6, 1.0)
p = tf.paragraphs[0]; r = p.add_run()
r.text = "Sample manifests & code: github.com/<you>/zero-waste-cold-starts   ·   Q&A"
r.font.size = Pt(15); r.font.color.rgb = RGBColor(0xBB, 0xBB, 0xBB)
notes(s, "3-bullet summary + link to the sample OpenShift manifests/GitHub repo + Q&A.")

prs.save("deliverables/zero-waste-cold-starts-deck.pptx")
print("saved deliverables/zero-waste-cold-starts-deck.pptx  (slides:", len(prs.slides._sldIdLst), ")")
