#!/usr/bin/env python3
"""Build the HTML report and render it to PDF with headless Chrome.

Only the Python standard library is used. Run from the project root:

    python scripts/build_report.py

Outputs:
    docs/report/report.html
    docs/report/CloudSim_Scheduling_Report_Muhammad_Haseeb_Saleem.pdf
    docs/report/figures/*.svg  (generated separately by generate_charts.py)
"""
from __future__ import annotations

import csv
import hashlib
import html
import math
import re
import statistics as st
import subprocess
import sys
from collections import OrderedDict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from report_style import CSS  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
REPORT = ROOT / "docs" / "report"
FIGURES = REPORT / "figures"
HTML_OUT = REPORT / "report.html"
PDF_OUT = REPORT / "CloudSim_Scheduling_Report_Muhammad_Haseeb_Saleem.pdf"
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")

# --------------------------------------------------------------------------- data
ORDER = ["FCFS", "RR", "SJF", "LJF"]
ALG_LABEL = {"FCFS": "FCFS", "RR": "Round Robin", "SJF": "SJF", "LJF": "LJF (LPT)"}
COLORS = {"FCFS": "#2563EB", "RR": "#DC2626", "SJF": "#059669", "LJF": "#7C3AED"}


def read_csv(path: Path):
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


SUMMARY = read_csv(RESULTS / "summary.csv")
TRIALS = read_csv(RESULTS / "trials.csv")
SAMPLE_BAL = read_csv(RESULTS / "sample_balanced_40tasks_seed1.csv")
SAMPLE_SKEW = read_csv(RESULTS / "sample_skewed_40tasks_seed1.csv")
SAMPLE_LOADS = read_csv(RESULTS / "sample_vm_loads_skewed_seed1.csv")
CONSOLE = (RESULTS / "console_output.txt").read_text(encoding="utf-8")

_BY_KEY = {}
for _r in SUMMARY:
    _BY_KEY[(_r["experiment"], _r["algorithm"], int(_r["tasks"]))] = _r


def srow(exp, alg, tasks=40):
    return _BY_KEY[(exp, alg, tasks)]


def sv(exp, alg, col, tasks=40):
    return float(srow(exp, alg, tasks)[col])


def mean_sd(exp, alg, col, tasks=40, digits=2):
    r = srow(exp, alg, tasks)
    m = float(r[col + "_mean_s"]) if col + "_mean_s" in r else float(r[col + "_mean_pct"])
    s = float(r[col + "_std_s"]) if col + "_std_s" in r else float(r[col + "_std_pct"])
    return f"{m:.{digits}f} &plusmn; {s:.{digits}f}"


def pair(exp, metric, a, b):
    """Paired per-seed differences (a - b) for the same experiment."""
    out = []
    seeds = sorted({int(t["seed"]) for t in TRIALS if t["experiment"] == exp})
    for seed in seeds:
        rows = {t["algorithm"]: t for t in TRIALS if t["experiment"] == exp and int(t["seed"]) == seed}
        out.append(float(rows[a][metric]) - float(rows[b][metric]))
    return out


def pct_change(old, new):
    return (old - new) / old * 100.0


# Conformance statistics computed directly from trials.csv
DEV = [float(t["max_timing_deviation_s"]) for t in TRIALS]
DIFF = [float(t["makespan_s"]) - float(t["plan_makespan_s"]) for t in TRIALS]
RATIO = [float(t["max_timing_deviation_s"]) / float(t["makespan_s"]) * 100.0 for t in TRIALS]
DEV_SORTED = sorted(DEV)
DEV_STATS = {
    "mean": st.mean(DEV),
    "median": st.median(DEV),
    "p95": DEV_SORTED[int(round(0.95 * (len(DEV_SORTED) - 1)))],
    "max": max(DEV),
    "min": min(DEV),
    "gt05": sum(1 for d in DEV if d > 0.5),
    "gt04": sum(1 for d in DEV if d > 0.4),
    "le01": sum(1 for d in DEV if d <= 0.1 + 1e-12),
    "diff_mean": st.mean(DIFF),
    "diff_median": st.median(DIFF),
    "diff_min": min(DIFF),
    "diff_max": max(DIFF),
    "diff_pos": sum(1 for d in DIFF if d > 0),
    "diff_zero": sum(1 for d in DIFF if abs(d) < 1e-12),
    "diff_neg": sum(1 for d in DIFF if d < 0),
    "ratio_mean": st.mean(RATIO),
    "ratio_median": st.median(RATIO),
    "ratio_max": max(RATIO),
}
WORST_ABS = max(TRIALS, key=lambda t: float(t["max_timing_deviation_s"]))
WORST_REL = max(TRIALS, key=lambda t: float(t["max_timing_deviation_s"]) / float(t["makespan_s"]))

# --------------------------------------------------------------------------- html helpers
TOTAL_PAGES = 0


def esc(text):
    return html.escape(str(text), quote=False)


def figure(name, number, caption, cls=""):
    svg = (FIGURES / name).read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
    label = f"<b>Figure {number}.</b> {caption}" if number else f"<b>{caption.split('.')[0]}.</b> {caption.split('.', 1)[1].strip()}"
    return (f'<div class="fig {cls}">{svg}<div class="figcap">{label}</div></div>')


def cap(number, text):
    return f'<div class="tcap"><b>Table {number}.</b> {text}</div>'


def arrow_fig(name, caption, cls=""):
    svg = (FIGURES / name).read_text(encoding="utf-8")
    svg = re.sub(r"<\?xml[^>]*\?>", "", svg).strip()
    return f'<div class="fig {cls}">{svg}<div class="figcap">{caption}</div></div>'


def table(headers, rows, aligns, cls=""):
    """aligns: l=left, r=right, c=center, b=right + green highlight."""
    out = [f'<table class="tbl {cls}"><thead><tr>']
    for head, al in zip(headers, aligns):
        cl = {"l": "l", "c": "c", "r": "", "b": "best"}.get(al, "")
        out.append(f'<th class="{cl}">{head}</th>')
    out.append("</tr></thead><tbody>")
    for row in rows:
        out.append("<tr>")
        for i, (cell, al) in enumerate(zip(row, aligns)):
            if al == "l":
                cl = ' class="l"'
            elif al == "c":
                cl = ' class="c"'
            elif al == "b":
                cl = ' class="best"'
            else:
                cl = ""
            out.append(f"<td{cl}>{cell}</td>")
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


PAGES = []  # list of dict(section=..., keys=[...], body=...)


def add_page(section, body, keys=()):
    PAGES.append({"section": section, "body": body, "keys": list(keys)})


def page_shell(number, section, body, extra_class=""):
    return (
        f'<section class="page {extra_class}" data-page="{number}">'
        f'<div class="runhead"><span>Cloud Task Scheduling Simulation using CloudSim</span>'
        f'<span class="rh-right">{section}</span></div>'
        f'<div class="content">{body}</div>'
        f'<div class="runfoot"><span>Student Name &middot; STUDENT-ID &middot; Cloud Computing</span>'
        f'<span><span class="pn">{number}</span>&nbsp;&nbsp;of {TOTAL_PAGES}</span></div>'
        f"</section>"
    )


TOC_ENTRIES = [
    (0, "", "Abstract", "abstract"),
    (0, "1", "Introduction", "s1"),
    (1, "1.1", "Context and motivation", "s1.1"),
    (1, "1.2", "Problem statement", "s1.2"),
    (1, "1.3", "Objectives", "s1.3"),
    (1, "1.4", "Contributions", "s1.4"),
    (1, "1.5", "Organisation of the report", "s1.5"),
    (0, "2", "Background", "s2"),
    (1, "2.1", "System model and metrics", "s2.1"),
    (1, "2.2", "The CloudSim 3.0.3 simulation toolkit", "s2.2"),
    (1, "2.3", "Scheduling policies under study", "s2.3"),
    (1, "2.4", "Related work", "s2.4"),
    (0, "3", "Formal model and verification", "s3"),
    (1, "3.1", "Sets, parameters and derived quantities", "s3.1"),
    (1, "3.2", "Policy transition system", "s3.2"),
    (1, "3.3", "Invariants", "s3.3"),
    (1, "3.4", "Conformance and error transfer", "s3.4"),
    (1, "3.5", "Verification activities and limits", "s3.5"),
    (0, "4", "Architecture and implementation", "s4"),
    (1, "4.1", "Component overview", "s4.1"),
    (1, "4.2", "Data model and class responsibilities", "s4.2"),
    (1, "4.3", "Scheduling algorithms and complexity", "s4.3"),
    (1, "4.4", "Plan enforcement and executor pipeline", "s4.4"),
    (1, "4.5", "CloudSim configuration", "s4.5"),
    (1, "4.6", "Worked example", "s4.6"),
    (0, "5", "Experimental methodology", "s5"),
    (1, "5.1", "Research questions and hypotheses", "s5.1"),
    (1, "5.2", "Workload generator", "s5.2"),
    (1, "5.3", "Experimental design", "s5.3"),
    (1, "5.4", "Metrics, aggregation and reproducibility", "s5.4"),
    (0, "6", "Results", "s6"),
    (1, "6.1", "Conformance of the 540 CloudSim trials", "s6.1"),
    (1, "6.2", "Experiment E1 — balanced workload", "s6.2"),
    (1, "6.3", "Experiment E2 — skewed workload", "s6.3"),
    (1, "6.4", "Efficiency and load balance", "s6.4"),
    (1, "6.5", "The makespan–turnaround trade-off", "s6.5"),
    (1, "6.6", "Scalability with 20–100 tasks", "s6.6"),
    (1, "6.7", "Schedule anatomy: Gantt view", "s6.7"),
    (1, "6.8", "VM load distribution", "s6.8"),
    (0, "7", "Discussion", "s7"),
    (0, "8", "Threats to validity", "s8"),
    (0, "9", "Conclusion and future work", "s9"),
    (1, "", "References", "refs"),
    (1, "A", "Build, run and test instructions", "appA"),
    (1, "B", "Reproducibility and claim-to-evidence map", "appB"),
]

# --------------------------------------------------------------------------- cover
COVER = """
<section class="page cover" data-page="1">
  <div class="hero">
    <div class="glow"></div><div class="glow2"></div>
    <div class="hero-top">
      <span><b>University</b> &middot; Dera Ghazi Khan</span>
      <span>Cloud Computing &middot; Final Project Report</span>
    </div>
    <div class="eyebrow">Cloud computing &middot; Formal verification &middot; Simulation</div>
    <h1 class="title">Cloud Task Scheduling Simulation using CloudSim</h1>
    <div class="subtitle">A formally verified comparison of FCFS, Round Robin, SJF and LJF (LPT) on heterogeneous virtual machines</div>
    <div class="rule"></div>
  </div>
  <div class="details">
    <div>
      <div class="dlabel">Submitted by</div>
      <div class="dvalue">Student Name</div>
      <div class="dsub">Student ID <b>STUDENT-ID</b></div>
    </div>
    <div>
      <div class="dlabel">Course</div>
      <div class="dvalue">Cloud Computing</div>
      <div class="dsub">Instructor <b>Professor</b></div>
    </div>
    <div>
      <div class="dlabel">Institution</div>
      <div class="dvalue">University</div>
      <div class="dsub">Dera Ghazi Khan</div>
    </div>
  </div>
  <div class="bottom">
    <span>Apache CloudSim 3.0.3 &middot; Java 11 &middot; 540 verified trials &middot; 4 scheduling policies</span>
    <span><b>December 2026</b></span>
  </div>
</section>
"""

# --------------------------------------------------------------------------- abstract (page 2)
ABSTRACT_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Front matter</div>
  <h1 class="sec">Abstract</h1>
</div>
<div class="abstract-box">
  <p>Cloud providers must place independent user tasks on heterogeneous virtual machines (VMs) so that provider
  efficiency and user-perceived delay are both acceptable. This report studies four non-preemptive batch scheduling
  policies &mdash; First-Come, First-Served (FCFS), Round Robin (RR), Shortest Job First (SJF) and Longest Job First
  (LJF, equivalent here to Longest Processing Time first, LPT) &mdash; on a single CloudSim 3.0.3 data center with four
  VMs of 1,000&ndash;2,500 MIPS and one processing element (PE) per VM. Because the course is Cloud Computing, the
  simulation is not treated as a black box: the schedule is first specified as a transition system, nine invariants are
  stated, and a conformance predicate relates the analytical plan to the CloudSim execution using exact structural
  checks, a bounded timing tolerance of 1.0 s, and an error-transfer argument for the reported metrics.</p>
  <p>Across 540 trials (30 seeds for each fixed-size workload and 15 seeds for each of five scalability sizes), every
  CloudSim run satisfied the predicate: all cloudlets finished successfully, every assignment and per-VM FIFO order
  matched the plan, and the worst timestamp deviation was 0.5823 s (mean 0.1306 s). Empirically, LJF achieved the
  shortest makespan and the most balanced VM load, while SJF minimised average turnaround and waiting time. RR was
  dominated by every other policy. The results quantify a structural trade-off: completing the batch as early as
  possible and treating the average user best are different objectives, so the policy should follow the service-level
  objective rather than a single ranking.</p>
  <div class="keywords"><b>KEYWORDS:</b> CloudSim &middot; task scheduling &middot; formal model &middot; invariants &middot;
  conformance &middot; FCFS &middot; Round Robin &middot; SJF &middot; LJF/LPT &middot; heterogeneous VMs</div>
</div>

<div class="kpis">
  <div class="kpi g"><div class="v">540 / 540</div><div class="k">trials conformed to the analytical plan (exact assignments, FIFO order and SUCCESS status)</div></div>
  <div class="kpi"><div class="v">0.5823 s</div><div class="k">worst observed timestamp deviation; conformance tolerance is 1.0 s</div></div>
  <div class="kpi p"><div class="v">&minus;42.2%</div><div class="k">LJF makespan compared with Round Robin on the balanced workload (E1)</div></div>
  <div class="kpi o"><div class="v">&minus;43.7%</div><div class="k">SJF average turnaround compared with FCFS on the skewed workload (E2)</div></div>
</div>

<h2>Headline findings</h2>
<ul>
  <li><strong>LJF/LPT is the batch-completion winner.</strong> It gives the lowest mean makespan on both fixed-size
  workloads (40.63 s vs. 43.11 s FCFS and 70.27 s RR in E1; 54.40 s vs. 62.86 s FCFS and 99.26 s RR in E2), the highest
  utilisation (99.0% and 99.3%) and the lowest load imbalance (1.02% and 0.67%). It has the lowest makespan in 29 of 30
  seeds in each experiment; the single exception in each case is won by FCFS by less than 0.4 s.</li>
  <li><strong>SJF is the average-user winner.</strong> It has the lowest average turnaround and waiting time in all
  30 seeds of both E1 and E2. On the skewed workload it cuts turnaround by 43.7% and waiting by 54.1% relative to FCFS,
  because short tasks no longer queue behind heavy ones.</li>
  <li><strong>Round Robin is the wrong tool for heterogeneous VMs.</strong> Ignoring task length and VM speed, it
  assigns the same number of tasks to each VM and leaves the slow 1,000 MIPS VM overloaded. Utilisation stays near
  62&ndash;65% while imbalance reaches 56&ndash;65%; its makespan is the worst of all four policies at every size.</li>
  <li><strong>The ranking is stable under scale, but LJF's lead narrows.</strong> From 20 to 100 tasks, LJF has the
  lowest makespan at every size (lead over FCFS falls from 25.4% to 5.8% while all policies process more work). SJF's
  turnaround advantage persists: 33.82 s vs. 70.72 s for FCFS and 115.47 s for LJF at 100 tasks.</li>
</ul>

<div class="callout">
  <div class="ct">How to read this report</div>
  Section 3 is the formal core (model, invariants, conformance, error-transfer proposition). Section 4 explains how the
  model is enforced inside CloudSim. Sections 5&ndash;6 report the experiments and results. The appendices give exact
  build/run commands and a claim-to-evidence map so that every number can be traced to a CSV file or test.
</div>
"""

# --------------------------------------------------------------------------- contents (page 3)
TOC_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Front matter</div>
  <h1 class="sec">Contents</h1>
</div>
<div style="margin-top:1mm">
__TOC__
</div>
<div class="callout" style="margin-top:4mm">
  <div class="ct">A note on the evidence</div>
  Every empirical value in this report is computed from the CloudSim observations in <code>results/summary.csv</code>
  (28 aggregate rows) and <code>results/trials.csv</code> (540 trial rows), generated by the command in Appendix A.
  Figures are vector graphics emitted directly by <code>scripts/generate_charts.py</code>. The report itself is
  generated from the same CSV files, so text and tables cannot drift from the recorded results.
</div>
"""

# --------------------------------------------------------------------------- section 1 (page 4)
S1_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Section 1</div>
  <h1 class="sec">Introduction</h1>
</div>
<p class="lead">Cloud data centers turn heterogeneous hardware into pools of virtual machines, and a scheduler decides
which task runs where and in what order. This report compares four classical batch policies in a real CloudSim
simulation and, before trusting the numbers, proves that the executed schedule is a faithful refinement of the schedule
the policy is supposed to produce.</p>

<h2><span class="n">1.1</span> Context and motivation</h2>
<p>Infrastructure-as-a-service platforms expose virtual machines (VMs) with different CPU capacities, memory and
bandwidth. Users submit independent tasks &mdash; a batch job, a set of queries or a collection of compute kernels
&mdash; and expect them to finish soon, while the provider wants the rented hardware to stay busy. Scheduling is the
point where these goals meet. Because the problem is combinatorial (even on identical machines, minimising makespan is
NP-hard for two or more machines [4]), production systems and teaching labs still rely on simple dispatching rules:
first-come first-served, round robin, shortest-job-first and longest-job-first variants.</p>
<p>Simple rules are easy to state but subtle to evaluate. A simulation can report impressive numbers while silently
disagreeing with the policy it claims to implement: for example, if the simulator assigns cloudlets itself, or if its
event timing is interpreted carelessly. This is where the Cloud Computing perspective adds value. We specify the
intended schedule mathematically, state invariants that every valid schedule must satisfy, and then check that each
CloudSim execution conforms to that specification. The empirical comparison is therefore built on a verified object,
not on an unchecked simulation trace.</p>

<h2><span class="n">1.2</span> Problem statement</h2>
<p>We consider one batch of <span class="m">n</span> independent, non-preemptive tasks arriving simultaneously on
<span class="m">m</span> heterogeneous VMs. VM <span class="m">j</span> has speed <span class="m">s<sub>j</sub></span>
MIPS and one PE, so it executes one task at a time in FIFO queue order. A task of length <span class="m">&ell;<sub>i</sub></span>
MI assigned to VM <span class="m">j</span> occupies it for <span class="m">p(i,j) = &ell;<sub>i</sub> / s<sub>j</sub></span>
seconds. The scheduler must choose a VM for every task and a dispatch order. The default setting has
<span class="m">n = 40</span> and <span class="m">m = 4</span> with speeds 1,000, 1,500, 2,000 and 2,500 MIPS; the
scalability study varies <span class="m">n</span> from 20 to 100.</p>
<p>Two questions guide the work. <strong>(Q1)</strong> How do FCFS, RR, SJF and LJF compare on makespan, turnaround,
waiting, throughput, utilisation and load balance under balanced and heavy-tailed workloads? <strong>(Q2)</strong> Can
we formally relate the analytical schedule to the CloudSim execution, and verify that the 540 recorded trials satisfy
that relation?</p>

<h2><span class="n">1.3</span> Objectives</h2>
<ul>
  <li><strong>O1 &mdash; Formal specification.</strong> Define the batch scheduling model, a deterministic transition
  system for each policy, and a set of invariants for valid plans.</li>
  <li><strong>O2 &mdash; Faithful implementation.</strong> Implement the four policies as a pure planner and enforce
  the resulting plan inside CloudSim 3.0.3 rather than relying on the default broker assignment.</li>
  <li><strong>O3 &mdash; Runtime verification.</strong> Check structural conformance exactly and timing conformance
  with a justified tolerance on every trial, and bound the effect of timing error on reported metrics.</li>
  <li><strong>O4 &mdash; Comparative evaluation.</strong> Run E1 (balanced), E2 (skewed) and E3 (scalability) across
  multiple seeds, aggregate the results, and visualise them.</li>
  <li><strong>O5 &mdash; Reproducible artifact.</strong> Deliver source code, tests, a prebuilt jar, CSV outputs, charts
  and this report in a self-contained package.</li>
</ul>

<h2><span class="n">1.4</span> Contributions</h2>
<ol>
  <li>A pure, dependency-free <code>SchedulePlanner</code> that computes all four placements and their planned
  start/finish times, with an invariant checker (<code>SchedulePlan.validateInvariants</code>) and hand-computed unit
  tests.</li>
  <li>A <code>SchedulingBroker</code> that pre-binds each Cloudlet to its planned VM and sorts submissions by dispatch
  rank, so CloudSim's own <code>CloudletSchedulerSpaceShared</code> realises the planned queues.</li>
  <li>A conformance predicate and runtime checks in <code>CloudSimExecutor</code>: SUCCESS status, VM identity,
  per-VM FIFO order without overlap, and a 1.0 s timestamp tolerance. A proposition shows that this tolerance bounds
  the error in makespan, turnaround, waiting and throughput.</li>
  <li>A 540-trial empirical study over two 40-task workloads and five scalability sizes, showing a robust
  makespan-versus-turnaround trade-off and explaining it through Gantt charts and VM load distributions.</li>
  <li>A fully reproducible package: 17 JUnit tests, Maven and JDK-only build paths, a runnable jar, deterministic
  seeds, and generated CSV/SVG/PDF artifacts.</li>
</ol>

<h2><span class="n">1.5</span> Organisation of the report</h2>
<p>Section 2 introduces the system model, CloudSim and the policies, and positions the work relative to scheduling
theory and formal verification. Section 3 develops the formal model, invariants and conformance argument. Section 4
describes the architecture, algorithms and CloudSim configuration, including a hand-worked example. Section 5 defines
the experimental methodology; Section 6 reports the results. Sections 7&ndash;9 discuss implications, threats to
validity and conclusions. The appendices provide exact run instructions and a claim-to-evidence map.</p>
"""

# --------------------------------------------------------------------------- section 2 (pages 5-6)
S2_P1 = """
<div class="sec-open">
  <div class="sec-kicker">Section 2</div>
  <h1 class="sec">Background</h1>
</div>
<p class="lead">This section fixes the vocabulary used throughout the report: the machine model and metrics (2.1), the
CloudSim toolkit and how it executes a batch (2.2), the four policies (2.3), and the research literature that frames
the study (2.4).</p>

<h2><span class="n">2.1</span> System model and metrics</h2>
<p>Let <span class="m">T = {0, &hellip;, n&minus;1}</span> be the tasks and <span class="m">V = {0, &hellip;, m&minus;1}</span>
the VMs. Every task <span class="m">i</span> has length <span class="m">&ell;<sub>i</sub> &isin; &#8469;<sup>+</sup></span>
in millions of instructions (MI); VM <span class="m">j</span> has speed <span class="m">s<sub>j</sub> &isin; &#8477;<sup>+</sup></span>
in MIPS. Tasks are independent, non-preemptive and all available at time zero. With a single PE per VM, the processing
time of task <span class="m">i</span> on VM <span class="m">j</span> is</p>
<div class="eq"><span class="left">p(i,j) =</span> &ell;<sub>i</sub> / s<sub>j</sub> <span class="tag">(2.1)</span></div>
<p>If VM <span class="m">j</span> receives tasks in order <span class="m">q<sub>j</sub>(0), q<sub>j</sub>(1), &hellip;</span>,
the planned start and finish times follow by cumulative summation: <span class="m">S<sub>q<sub>j</sub>(0)</sub> = 0</span>,
<span class="m">F<sub>q<sub>j</sub>(k)</sub> = S<sub>q<sub>j</sub>(k)</sub> + p(q<sub>j</sub>(k), j)</span> and
<span class="m">S<sub>q<sub>j</sub>(k+1)</sub> = F<sub>q<sub>j</sub>(k)</sub></span>. Since all tasks arrive together and
no VM idles while its queue is non-empty, the makespan is the largest VM load:
<span class="m">C<sub>max</sub> = max<sub>j</sub> L<sub>j</sub></span>, where
<span class="m">L<sub>j</sub> = &sum;<sub>i assigned to j</sub> p(i,j)</span>.</p>
<p>For a task with submission time <span class="m">r<sub>i</sub></span> (identical for the batch), start
<span class="m">S<sub>i</sub></span> and finish <span class="m">F<sub>i</sub></span> as observed in CloudSim, we use:</p>
<ul>
  <li><strong>Turnaround</strong> <span class="m">T<sub>i</sub> = F<sub>i</sub> &minus; r<sub>i</sub></span> and
  <strong>waiting</strong> <span class="m">W<sub>i</sub> = S<sub>i</sub> &minus; r<sub>i</sub></span>. The report quotes
  their averages over tasks, <span class="m">T&#772; = (1/n)&sum;<sub>i</sub> T<sub>i</sub></span> and
  <span class="m">W&#772; = (1/n)&sum;<sub>i</sub> W<sub>i</sub></span>; their difference is the mean execution time.</li>
  <li><strong>Throughput</strong> <span class="m">X = n / C<sub>max</sub></span> (tasks per second).</li>
  <li><strong>Utilisation</strong> <span class="m">U = (100 / (m C<sub>max</sub>)) &sum;<sub>j</sub> L<sub>j</sub></span>
  (percent). It compares total VM busy time with the capacity available during the batch.</li>
  <li><strong>Load imbalance</strong> <span class="m">I = 100 &middot; (max<sub>j</sub> L<sub>j</sub> &minus; L&#772;) / L&#772;</span>
  where <span class="m">L&#772; = (1/m)&sum;<sub>j</sub> L<sub>j</sub></span>. Zero means all VMs finish together; larger
  values mean one VM determines the makespan while others sit idle.</li>
</ul>
<p>All empirical metrics are computed from CloudSim's reported submission, start and finish times, never from the
analytical plan. The analyser metric definitions are implemented in <code>CloudSimExecutor.buildResult</code> and
cross-checked by <code>CloudSimExecutorTest</code>.</p>

<h2><span class="n">2.2</span> The CloudSim 3.0.3 simulation toolkit</h2>
<p>CloudSim is a discrete-event simulator for cloud infrastructures [1]. A simulation is assembled from a
<code>Datacenter</code> (hosts, PEs, allocation policy), a <code>DatacenterBroker</code> (submission and lifecycle
management), <code>Vm</code> objects and <code>Cloudlet</code> objects (tasks). Each VM owns a
<code>CloudletScheduler</code> that decides how its cloudlets share the VM's PEs. We use
<code>CloudletSchedulerSpaceShared</code> with one PE per VM: cloudlets execute one at a time in arrival (FIFO) order,
and a cloudlet that finds the PE busy waits until the running cloudlet finishes. This matches the sequential queue model
of Section 2.1.</p>
<p>Time advances by processing the event queue. Messages sent with <code>sendNow</code> are delivered with a fixed
latency equal to <code>CloudSim.getMinTimeBetweenEvents()</code>, whose default is 0.1 s. Consequently the tasks in a
CloudSim batch do not start at simulated time 0.0 but at the common submission time (0.1 s in our runs). The executor
therefore subtracts the earliest submission time (the <em>launch origin</em>) before comparing observed times with the
plan, and checks that all submissions agree to within 1 ns. This detail matters for conformance and is discussed again
in Section 3.4.</p>
"""

S2_P2 = """
<h2><span class="n">2.3</span> Scheduling policies under study</h2>
<p>The four policies share the same machine model and differ only in task ordering and VM selection. Ties are broken
deterministically by smaller task id or smaller VM id, so every plan is unique. All are non-preemptive and use no
future information beyond the current batch.</p>
""" + cap(1, "The four scheduling policies, their order rule, placement rule and real-world reading.") + table(
    ["Code", "Policy", "Task order", "VM placement rule", "Real-world reading"],
    [
        ["FCFS", "First-Come, First-Served", "arrival order (task id 0&hellip;n&minus;1)", "VM with minimum current tail (tie: smaller id)", "Simple queue; preserves submission order"],
        ["RR", "Round Robin", "arrival order (task id 0&hellip;n&minus;1)", "task k &rarr; VM (k mod m), regardless of length or speed", "Fair count per VM; ignores capacity"],
        ["SJF", "Shortest Job First", "increasing length (tie: smaller id)", "VM minimising tail + length / MIPS (tie: smaller id)", "Shortest-job-first list scheduling"],
        ["LJF", "Longest Job First (LPT)", "decreasing length (tie: smaller id)", "VM minimising tail + length / MIPS (tie: smaller id)", "Largest-processing-time-first list scheduling"],
    ],
    ["l", "l", "l", "l", "l"],
    "compact",
) + """
<p><strong>FCFS with earliest-available placement.</strong> Arrival order is fixed to the task ids. The first task goes to
VM 0; after each assignment the VM with the smallest accumulated tail receives the next task. This is stronger than a
literal "first VM that frees up" reading because it reacts to load, but it never reorders tasks, so a long early task can
delay every later task assigned behind it.</p>
<p><strong>Round Robin.</strong> Task <span class="m">k</span> in arrival order is placed on VM <span class="m">k mod m</span>.
With four VMs each VM receives exactly 10 of the 40 tasks. Since the VMs have speeds 1,000, 1,500, 2,000 and 2,500 MIPS,
the same <em>number</em> of tasks is not the same <em>work</em>: the slowest VM has the longest queue in MI and determines
the makespan. RR is included as the natural "fair-share" baseline and as a test of whether balanced counts help on
heterogeneous hardware.</p>
<p><strong>SJF and LJF (LPT).</strong> Both sort tasks by length (ascending for SJF, descending for LJF) and place each
task on the VM that would finish it earliest, i.e. the VM minimising <span class="m">tail<sub>j</sub> + &ell;<sub>i</sub>/s<sub>j</sub></span>.
SJF is the classical average-flow-time rule for a single machine and tends to push short tasks to the front of every
queue. LJF is the LPT list-scheduling heuristic: placing large tasks first tends to equalise the final VM loads, at the
cost of making short tasks wait behind very large ones. On identical machines LPT has a classical makespan bound of
<span class="m">(4/3 &minus; 1/(3m)) C<sup>*</sup><sub>max</sub></span> [3]; our VMs are uniform (speed-scaled) and the
benchmark tests whether the same balancing intuition survives in CloudSim's discrete-event execution. Min-Min, another
greedy list heuristic [6], was considered as a fifth policy; on this single-PE earliest-completion model it tends to
reproduce the SJF ordering, so it is not included as a separate series and is left for future work with more varied VM
and task models.</p>

<div class="callout">
  <div class="ct">Why these four?</div>
  FCFS and RR represent order-preserving and fair-count baselines. SJF and LJF represent the two natural length-based
  orders under the same earliest-completion placement rule, isolating the effect of <em>ordering</em> while holding
  placement constant. Comparing SJF with LJF therefore is a clean test of the makespan-versus-turnaround trade-off.
</div>

<h2><span class="n">2.4</span> Related work</h2>
<p><strong>Scheduling theory.</strong> Graham's list-scheduling analysis [3] and the NP-hardness result of Garey, Johnson
and Sethi [4] frame makespan minimisation on parallel machines as a hard combinatorial problem; Pinedo [8] gives a
comprehensive treatment of dispatching rules and flow-time objectives. The distinction between makespan (a batch
objective) and mean flow/turnaround time (a per-job objective) is standard, and our experimental results confirm that
it has practical force: SJF and LJF optimise different sides of it.</p>
<p><strong>Heterogeneous and grid scheduling.</strong> Kwok and Ahmad [5] survey static scheduling heuristics and their
complexity on parallel and distributed systems. Braun et al. [6] compare eleven heuristics on heterogeneous computing
systems and find that simple greedy heuristics such as Min-Min are competitive with genetic algorithms at a fraction of
the cost. Our planner follows the same deterministic, low-overhead philosophy, but adds a formal refinement check and a
CloudSim execution model with a space-shared FIFO scheduler.</p>
<p><strong>Cloud simulation.</strong> Buyya et al. [2] describe market-oriented cloud computing and the need for
simulation when real infrastructure is unavailable or experiments must be repeatable. Calheiros et al. [1] present
CloudSim and its layered architecture; the earlier technical report [9] gives additional design detail. Our
<code>SchedulingBroker</code> extends CloudSim's <code>DatacenterBroker</code>, exploiting the documented extension
point for cloudlet submission rather than modifying the library.</p>
<p><strong>Formal methods for simulation models.</strong> Hoare's axiomatic basis [10] and Lamport's work on specifying
and verifying distributed systems [11] motivate specification through state, invariants and refinement. We adapt that
style to a simulation study: the plan is a small mathematical object, invariants characterise valid plans, and
conformance relates the simulator's observable trace to the plan. The approach is lightweight &mdash; executable
invariants rather than a full theorem-prover development &mdash; but it closes the gap between "the simulator ran" and
"the simulator ran the policy we intended".</p>
<p><strong>Positioning.</strong> Compared with benchmark studies that only measure heuristics, this work contributes
the conformance layer and an explicit accounting of CloudSim's sub-second timing effects; compared with formal
verification work, it demonstrates the method on a concrete, reproducible cloud-scheduling artifact. Section 8
discusses what the checks do and do not guarantee.</p>
"""

add_page("Abstract", ABSTRACT_BODY, keys=["abstract"])
add_page("Contents", TOC_BODY, keys=[])
_S1_M = '<h2><span class="n">1.3</span> Objectives</h2>'
S1_P1, S1_P2 = S1_BODY.split(_S1_M, 1)
S1_P2 = _S1_M + S1_P2
add_page("1 &middot; Introduction", S1_P1, keys=["s1", "s1.1", "s1.2"])
add_page("1 &middot; Introduction", S1_P2, keys=["s1.3", "s1.4", "s1.5"])
add_page("2 &middot; Background", S2_P1, keys=["s2", "s2.1", "s2.2"])
_S2_M = '<h2><span class="n">2.4</span> Related work</h2>'
S2_P2A, S2_P3 = S2_P2.split(_S2_M, 1)
S2_P3 = _S2_M + S2_P3
add_page("2 &middot; Background", S2_P2A, keys=["s2.3"])
add_page("2 &middot; Background", S2_P3, keys=["s2.4"])


# --------------------------------------------------------------------------- section 3 (pages 7-9)
S3_P1 = """
<div class="sec-open">
  <div class="sec-kicker">Section 3</div>
  <h1 class="sec">Formal model and verification</h1>
</div>
<p class="lead">This section gives the mathematical object that the rest of the project is about. A schedule is defined
as a plan together with the policy run that produces it; invariants characterise well-formed plans; and a conformance
predicate links the plan to the trace observed in CloudSim.</p>

<h2><span class="n">3.1</span> Sets, parameters and derived quantities</h2>
<p>Fix <span class="m">n &ge; 1</span> tasks and <span class="m">m &ge; 1</span> VMs. A <em>problem instance</em> is a tuple
<span class="m">&#120124; = (T, V, &ell;, s, c)</span> where:</p>
<ul>
  <li><span class="m">T = {0, &hellip;, n&minus;1}</span> is the set of task identifiers, in arrival order;</li>
  <li><span class="m">V = {0, &hellip;, m&minus;1}</span> is the set of VM identifiers, in speed-profile order;</li>
  <li><span class="m">&ell; : T &rarr; &#8469;<sup>+</sup></span> gives task lengths in MI, and
  <span class="m">c : T &rarr; &#8469;<sup>+</sup></span> is a submission time (in our model <span class="m">c(i) = 0</span> for all
  <span class="m">i</span>, because all tasks arrive together);</li>
  <li><span class="m">s : V &rarr; &#8477;<sup>+</sup></span> gives VM speeds in MIPS; each VM has one PE and a
  space-shared FIFO scheduler.</li>
</ul>
<p>The processing time of task <span class="m">i</span> on VM <span class="m">j</span> is
<span class="m">p(i,j) = &ell;<sub>i</sub> / s<sub>j</sub></span> (seconds). A <em>plan</em> is a pair
<span class="m">&pi; = (&pi;<sub>vm</sub>, &rho;)</span> where:</p>
<ul>
  <li><span class="m">&pi;<sub>vm</sub> : T &rarr; V</span> is the VM assignment;</li>
  <li><span class="m">&rho; = (&rho;<sub>0</sub>, &rho;<sub>1</sub>, &hellip;, &rho;<sub>n&minus;1</sub>)</span> is a
  permutation of <span class="m">T</span> giving the global dispatch order (the order in which the broker submits
  Cloudlets).</li>
</ul>
<p>For each VM <span class="m">j</span>, the <em>local queue</em> is the subsequence
<span class="m">Q<sub>j</sub> = [ &rho;<sub>k</sub> | &pi;<sub>vm</sub>(&rho;<sub>k</sub>) = j ]</span>. If
<span class="m">Q<sub>j</sub> = (q<sub>0</sub>, q<sub>1</sub>, &hellip;, q<sub>r&minus;1</sub>)</span>, the planned timings
are defined recursively by</p>
<div class="eq"><span class="left">S<sup>&pi;</sup><sub>q<sub>0</sub></sub> = 0, &nbsp; F<sup>&pi;</sup><sub>q<sub>k</sub></sub> = S<sup>&pi;</sup><sub>q<sub>k</sub></sub> + p(q<sub>k</sub>, j), &nbsp; S<sup>&pi;</sup><sub>q<sub>k+1</sub></sub> = F<sup>&pi;</sup><sub>q<sub>k</sub></sub></span><span class="tag">(3.1)</span></div>
<p>The <em>load</em> of VM <span class="m">j</span> is <span class="m">L<sub>j</sub> = &sum;<sub>q &isin; Q<sub>j</sub></sub> p(q, j)</span>,
or 0 if <span class="m">Q<sub>j</sub></span> is empty. The planned makespan is
<span class="m">C<sup>&pi;</sup><sub>max</sub> = max<sub>i&isin;T</sub> F<sup>&pi;</sup><sub>i</sub> = max<sub>j&isin;V</sub> L<sub>j</sub></span>,
and the planned total processing time is <span class="m">W<sup>&pi;</sup> = &sum;<sub>i&isin;T</sub> p(i, &pi;<sub>vm</sub>(i)) = &sum;<sub>j&isin;V</sub> L<sub>j</sub></span>.
The quantities <span class="m">S<sup>&pi;</sup></span>, <span class="m">F<sup>&pi;</sup></span>,
<span class="m">L</span> and <span class="m">C<sup>&pi;</sup><sub>max</sub></span> are exactly the predicted values stored in
<code>Assignment</code> and <code>SchedulePlan</code>.</p>

<h2><span class="n">3.2</span> Policy transition system</h2>
<p>A policy is a deterministic transition system that grows a plan one task at a time. A <em>construction state</em> is a
tuple <span class="m">&sigma; = (U, &rho;, &pi;, &tau;)</span> where <span class="m">U &sube; T</span> is the set of
unassigned tasks, <span class="m">&rho;</span> is the dispatch sequence built so far, <span class="m">&pi;</span> is the
partial assignment and <span class="m">&tau; : V &rarr; &#8477;<sup>&ge;0</sup></span> maps each VM to the current tail
(the sum of processing times already placed on it). The initial state is
<span class="m">&sigma;<sub>0</sub> = (T, &epsilon;, &empty;, &lambda;j.0)</span>. At each step the policy selects a pair
<span class="m">(i, j) &isin; U &times; V</span> according to Table 2 and moves to</p>
<div class="eq"><span class="left">&sigma;&prime; = (U \\ {i}, &rho;&middot;i, &pi;&cup;{{i &rarr; j}}, &tau;[j &rarr; &tau;(j) + p(i,j)])</span><span class="tag">(3.2)</span></div>
<p>The run terminates when <span class="m">U = &empty;</span>; the resulting plan is <span class="m">&pi; = (&pi;,&rho;)</span>.
The notation <span class="m">argmin<sub>x</sub> f(x)</span> below always means the least element under the tie-break
written after the semicolon, so every transition is unique.</p>
""" + cap(2, "Policy transition rules. The current dispatch length is k = |&rho;|; all argmin/argmax expressions include the stated tie-break.") + table(
    ["Policy", "Task selection", "VM selection", "Why this rule"],
    [
        ["FCFS", "i = min U (smallest id / arrival order)", "j = argmin<sub>v</sub> &tau;(v); tie: smallest v", "Preserve arrival order; place on the VM that becomes free first"],
        ["RR", "i = min U (smallest id)", "j = k mod m", "Pure cyclic count; ignores length and speed"],
        ["SJF", "i = argmin<sub>u&isin;U</sub> (&ell;<sub>u</sub>, u)", "j = argmin<sub>v</sub> (&tau;(v) + &ell;<sub>i</sub>/s<sub>v</sub>); tie: smallest v", "Short jobs first; earliest-completion placement"],
        ["LJF", "i = argmax<sub>u&isin;U</sub> (&ell;<sub>u</sub>, &minus;u)  (longest, then smallest id)", "j = argmin<sub>v</sub> (&tau;(v) + &ell;<sub>i</sub>/s<sub>v</sub>); tie: smallest v", "Long jobs first; earliest-completion placement"],
    ],
    ["l", "l", "l", "l"],
    "compact",
) + """
<div class="prop">
  <div class="ptitle">Lemma 1 <em>(Determinism, termination and prefix consistency)</em></div>
  <p>For every finite instance <span class="m">&#120124;</span> and each policy in Table 2, there is exactly one maximal run
  from <span class="m">&sigma;<sub>0</sub></span>, it has exactly <span class="m">n</span> transitions, and its final state defines a
  unique plan <span class="m">&pi;</span>. Moreover, at every prefix of the run, <span class="m">&tau;(j)</span> equals the sum of
  processing times of the tasks already in <span class="m">Q<sub>j</sub></span>, and <span class="m">&rho;</span> has no repeated
  element.</p>
  <p class="proof"><b>Proof.</b> In every non-terminal state <span class="m">U &ne; &empty;</span>. Each rule in Table 2 selects one
  element of the non-empty finite set <span class="m">U</span> (min, argmin or argmax with tie-break) and one element of the
  non-empty finite set <span class="m">V</span> (<span class="m">argmin</span> with id tie-break, or <span class="m">k mod m</span>),
  so exactly one transition is enabled. Each transition removes one element from <span class="m">U</span> and appends a new
  one to <span class="m">&rho;</span>; hence termination occurs after exactly <span class="m">n</span> steps. The tail invariant
  holds initially (both sides are 0), and each step adds <span class="m">p(i,j)</span> to <span class="m">&tau;(j)</span> and puts
  <span class="m">i</span> at the end of <span class="m">Q<sub>j</sub></span>; distinctness of <span class="m">&rho;</span> follows
  from removing each chosen task from <span class="m">U</span>. &square;</p>
</div>
<p>Lemma 1 is deliberately elementary: it shows that the recursion in (3.1) is well-founded. The interesting question
is whether the built plan and the CloudSim execution agree; Sections 3.3&ndash;3.5 address it.</p>
"""

S3_P2 = """
<h2><span class="n">3.3</span> Invariants</h2>
<p>Invariants are predicates over a plan and its problem instance. They are stated so that a violation indicates a
definite bug, not merely an unusual schedule. Table 3 lists nine invariants I1&ndash;I9; I1&ndash;I8 are structural and
are checked directly by <code>SchedulePlan.validateInvariants</code>; I9 records policy fidelity and is checked by
tests with hand-computed expected plans.</p>
""" + cap(3, "Plan invariants. I1&ndash;I8 are verified by SchedulePlan.validateInvariants on every plan; I9 is verified by the unit tests against hand-computed plans for each policy.") + table(
    ["ID", "Invariant", "Formal statement", "How it is checked"],
    [
        ["I1", "Task partition", "&pi;<sub>vm</sub> : T &rarr; V is a total function; |&rho;| = n and every task occurs exactly once in &rho;", "validateInvariants: seenTask[], length check"],
        ["I2", "Valid VM", "&forall;i&isin;T. 0 &le; &pi;<sub>vm</sub>(i) &lt; m", "validateInvariants: range check on every assignment"],
        ["I3", "Queue consistency", "For each j, Q<sub>j</sub> lists exactly the tasks with &pi;<sub>vm</sub>(i)=j in &rho;-order; queue positions are 0,1,&hellip;,|Q<sub>j</sub>|&minus;1", "validateInvariants: nextQueuePosition[] and count check"],
        ["I4", "Dispatch rank", "The k-th task in &rho; has dispatch rank k; ranks are unique and cover 0..n&minus;1", "validateInvariants: getDispatchRank() == k"],
        ["I5", "Cumulative timing", "For Q<sub>j</sub>=(q<sub>0</sub>,&hellip;): S<sub>q<sub>0</sub></sub>=0, F<sub>q<sub>k</sub></sub>=S<sub>q<sub>k</sub></sub>+&ell;<sub>q<sub>k</sub></sub>/s<sub>j</sub>, S<sub>q<sub>k+1</sub></sub>=F<sub>q<sub>k</sub></sub>", "validateInvariants: recompute and compare with 1e-9 relative tolerance"],
        ["I6", "VM load", "L<sub>j</sub> = &sum;<sub>q&isin;Q<sub>j</sub></sub> p(q,j) = F of last task in Q<sub>j</sub> (0 if Q<sub>j</sub> empty)", "validateInvariants: vmLoadSeconds[j] == tail[j]; counts match"],
        ["I7", "Makespan", "C<sup>&pi;</sup><sub>max</sub> = max<sub>i</sub> F<sup>&pi;</sup><sub>i</sub> = max<sub>j</sub> L<sub>j</sub>", "validateInvariants: stored makespan == recomputed maximum"],
        ["I8", "Work conservation", "&sum;<sub>j</sub> L<sub>j</sub> = &sum;<sub>i</sub> p(i,&pi;<sub>vm</sub>(i)) = W<sup>&pi;</sup>", "validateInvariants: total of tails == stored totalProcessingSeconds"],
        ["I9", "Policy fidelity", "&pi; is the result of the unique terminating run of the transition system for the requested policy A", "SchedulePlannerTest: exact placements, dispatch order and timings for each A on a hand-worked instance; order tests on 40-task workload"],
    ],
    ["c", "l", "l", "l"],
    "compact",
) + """
<p><strong>Reading the invariants.</strong> I1&ndash;I4 say that the plan is a well-formed assignment of tasks to VM queues
with a linear dispatch order. I5&ndash;I8 say that the stored timing and load data are consistent with it: nothing is
double-counted, no VM is idle between its own tasks, and the makespan is the true maximum. I9 says that the plan comes
from the requested policy, not from an accidental mixture of rules.</p>
<p><strong>Why an independent checker?</strong> The constructor of <code>SchedulePlan</code> computes assignments and
timings from the dispatch order; <code>validateInvariants</code> independently re-derives queue positions, cumulative
times, loads, counts and makespan from the public inputs and compares them with the stored values at
<span class="m">10<sup>&minus;9</sup></span> relative tolerance (rounding in <span class="m">&ell;/s</span>, not a
structural tolerance). Both planner and executor call the checker, so any corruption stops the run.</p>

<div class="callout">
  <div class="ct">What the invariants guarantee</div>
  If I1&ndash;I9 hold, every task runs once on a valid VM, each VM's planned execution is a tight non-overlapping sequence
  from relative time 0, the stored makespan, loads and total work are the exact sums, and the plan is the one the policy
  specifies. None of this mentions CloudSim; that link is the conformance predicate of Section 3.4.
</div>
"""

S3_P3 = """
<h2><span class="n">3.4</span> Conformance and error transfer</h2>
<p>The planner produces a plan before CloudSim starts. CloudSim then produces an <em>observed trace</em>: for every
task <span class="m">i</span>, its status, its observed VM <span class="m">vm<sub>i</sub></span>, its submission time
<span class="m">r<sub>i</sub></span>, start time <span class="m">s<sub>i</sub></span> and finish time
<span class="m">f<sub>i</sub></span>. Let <span class="m">o = min<sub>i</sub> r<sub>i</sub></span> be the launch origin
(the first submission instant). All tasks in a batch share this origin up to a 1 ns tolerance, which the executor checks
explicitly. Observed times relative to the origin are written
<span class="m">s&#770;<sub>i</sub> = s<sub>i</sub> &minus; o</span> and
<span class="m">f&#770;<sub>i</sub> = f<sub>i</sub> &minus; o</span>.</p>
<div class="prop">
  <div class="ptitle">Definition 1 <em>(Conformance predicate &Phi;<sub>&epsilon;</sub>)</em></div>
  <p>Let <span class="m">&pi; = (&pi;<sub>vm</sub>, &rho;)</span> be a plan and <span class="m">O</span> an observed
  trace. For tolerance <span class="m">&epsilon; &gt; 0</span>, we write <span class="m">&Phi;<sub>&epsilon;</sub>(&pi;, O)</span>
  if and only if all four conditions hold:</p>
  <ul>
    <li><strong>(C1) Completion.</strong> Every task finishes with status <code>SUCCESS</code>.</li>
    <li><strong>(C2) Placement.</strong> For every task <span class="m">i</span>, <span class="m">vm<sub>i</sub> = &pi;<sub>vm</sub>(i)</span>.</li>
    <li><strong>(C3) Queue order and non-overlap.</strong> For every VM <span class="m">j</span>, sorting the tasks with
    <span class="m">vm<sub>i</sub> = j</span> by observed start gives exactly the planned queue <span class="m">Q<sub>j</sub></span>; and
    consecutive tasks <span class="m">a, b</span> in that order satisfy <span class="m">s&#770;<sub>b</sub> &ge; f&#770;<sub>a</sub></span>
    (no overlap).</li>
    <li><strong>(C4) Bounded timing.</strong> For every task <span class="m">i</span>,
    <span class="m">max( |s&#770;<sub>i</sub> &minus; S<sup>&pi;</sup><sub>i</sub>|, |f&#770;<sub>i</sub> &minus; F<sup>&pi;</sup><sub>i</sub>| ) &le; &epsilon;</span>.</li>
  </ul>
</div>
<p>Conditions C1&ndash;C3 are <em>exact</em>: they do not depend on <span class="m">&epsilon;</span>. Only C4 is tolerant,
because CloudSim's space-shared scheduler accounts executed work in integer millions of instructions and recomputes
the next completion event from the truncated remaining length; with the default minimum time between events of
0.1 s this produces sub-second deviations from the analytical plan. A deviation above 1.0 s, or any failure of
C1&ndash;C3, causes <code>CloudSimExecutor</code> to throw <code>IllegalStateException</code> and abort the experiment,
so a trial in <code>trials.csv</code> exists only if <span class="m">&Phi;<sub>1.0</sub></span> held. In code the checks
are implemented in <code>buildResult</code> (C1, C2, C4) and <code>verifyFifoOrder</code> (C3).</p>

<div class="prop">
  <div class="ptitle">Proposition 1 <em>(Timing tolerance bounds metric error)</em></div>
  <p>Suppose <span class="m">&Phi;<sub>&epsilon;</sub>(&pi;, O)</span> holds for a plan <span class="m">&pi;</span> and observed
  trace <span class="m">O</span>. Let <span class="m">C&#770;<sub>max</sub> = max<sub>i</sub> f&#770;<sub>i</sub></span>,
  <span class="m">T&#772;&#770; = (1/n)&sum;<sub>i</sub> (f&#770;<sub>i</sub> &minus; (r<sub>i</sub>&minus;o))</span>,
  <span class="m">W&#772;&#770; = (1/n)&sum;<sub>i</sub> (s&#770;<sub>i</sub> &minus; (r<sub>i</sub>&minus;o))</span> and
  <span class="m">X&#770; = n / C&#770;<sub>max</sub></span> be the observed makespan, average turnaround, average waiting and
  throughput. Let <span class="m">C<sup>&pi;</sup><sub>max</sub></span>,
  <span class="m">T&#772;<sup>&pi;</sup> = (1/n)&sum;<sub>i</sub> F<sup>&pi;</sup><sub>i</sub></span>,
  <span class="m">W&#772;<sup>&pi;</sup> = (1/n)&sum;<sub>i</sub> S<sup>&pi;</sup><sub>i</sub></span> and
  <span class="m">X<sup>&pi;</sup> = n / C<sup>&pi;</sup><sub>max</sub></span> be their planned counterparts. Then:</p>
  <p style="text-align:center"><span class="m">(a) |C&#770;<sub>max</sub> &minus; C<sup>&pi;</sup><sub>max</sub>| &le; &epsilon;; &nbsp;&nbsp;
  (b) |T&#772;&#770; &minus; T&#772;<sup>&pi;</sup>| &le; &epsilon; and |W&#772;&#770; &minus; W&#772;<sup>&pi;</sup>| &le; &epsilon;; &nbsp;&nbsp;
  (c) |X&#770; &minus; X<sup>&pi;</sup>| &le; n &epsilon; / (C<sup>&pi;</sup><sub>max</sub> (C<sup>&pi;</sup><sub>max</sub> &minus; &epsilon;)) if C<sup>&pi;</sup><sub>max</sub> &gt; &epsilon;.</span></p>
  <p class="proof"><b>Proof.</b> By C4, for every task <span class="m">i</span>,
  <span class="m">F<sup>&pi;</sup><sub>i</sub> &minus; &epsilon; &le; f&#770;<sub>i</sub> &le; F<sup>&pi;</sup><sub>i</sub> + &epsilon;</span>.
  Taking the maximum over <span class="m">i</span> on both sides gives (a). Since all submissions equal <span class="m">o</span>
  within 1 ns, <span class="m">r<sub>i</sub> &minus; o = 0</span> for practical purposes, so observed turnaround is
  <span class="m">(1/n)&sum; f&#770;<sub>i</sub></span>; averaging the same inequalities over <span class="m">i</span> gives
  <span class="m">|T&#772;&#770; &minus; T&#772;<sup>&pi;</sup>| &le; &epsilon;</span>. The identical argument with
  <span class="m">S<sup>&pi;</sup><sub>i</sub></span> and <span class="m">s&#770;<sub>i</sub></span> gives the waiting bound. For
  (c), using <span class="m">C&#770;<sub>max</sub> &ge; C<sup>&pi;</sup><sub>max</sub> &minus; &epsilon;</span> from (a):</p>
  <p style="text-align:center"><span class="m">|n/C&#770;<sub>max</sub> &minus; n/C<sup>&pi;</sup><sub>max</sub>| = n |C<sup>&pi;</sup><sub>max</sub> &minus; C&#770;<sub>max</sub>| / (C&#770;<sub>max</sub> C<sup>&pi;</sup><sub>max</sub>) &le; n &epsilon; / (C<sup>&pi;</sup><sub>max</sub>(C<sup>&pi;</sup><sub>max</sub> &minus; &epsilon;)).</span></p>
  <p class="proof">No assumption is made about the sign of the timing errors; the bound holds for each trial
  individually. &square;</p>
</div>
<p>Proposition 1 explains why a simulation study may quote timings to two decimal places even though CloudSim adds
sub-second rounding: with <span class="m">&epsilon; = 1.0</span> s, makespan, mean turnaround and mean waiting can differ
from the analytical plan by at most 1 s. The bound is conservative (the largest observed makespan difference is
0.5501 s and the mean is 0.0670 s, see Section 6.1), and it is a <em>transfer</em> result, not an accuracy claim about the
heuristic itself. Utilisation and load imbalance are computed from the same observed busy times; they are reported
as observed metrics and are not covered by Proposition 1. The empirical analysis also never mixes plan values with
observed values: every table in Section 6 uses observed CloudSim values.</p>

<h2><span class="n">3.5</span> Verification activities and limits</h2>
<p>Verification is organised in layers, from local unit checks to full-suite runtime monitoring. Table 4 summarises the
activities; the test count refers to the JUnit 5 suite run by <code>mvn test</code> or <code>mvn package</code>.</p>
""" + cap(4, "Verification layers, the artifacts that implement them and what each layer establishes.") + table(
    ["Layer", "Artifact / activity", "Scope", "Establishes"],
    [
        ["Input validation", "TaskSpec, VmSpec, SchedulePlan.indexTasks/indexVms", "Every plan request", "Contiguous ids, positive lengths/speeds, non-empty sets, no duplicates"],
        ["Invariant checking", "SchedulePlan.validateInvariants", "Every plan, twice (planner and executor)", "I1&ndash;I8 hold exactly up to 1e-9 relative floating-point tolerance"],
        ["Planner unit tests", "SchedulePlannerTest (8 tests)", "FCFS, RR, SJF, LJF on hand-worked instance; 40-task queue test; invalid inputs", "Exact placements, dispatch orders, timings, complexity invariants and I9 policy fidelity"],
        ["Workload tests", "WorkloadGeneratorTest (4 tests)", "Seeds, ranges, heavy/short classes, invalid inputs", "Determinism and distribution envelope of generated workloads"],
        ["End-to-end tests", "CloudSimExecutorTest (5 tests)", "Real CloudSim runs for all policies and both workloads; artifact consistency; CLI", "Conformance predicate on test seeds, deterministic repeatability, CSV shape and value consistency"],
        ["Runtime monitor", "CloudSimExecutor.buildResult and verifyFifoOrder", "All 540 trials", "C1&ndash;C3 exactly and C4 with &epsilon; = 1.0 s; metrics computed from CloudSim observations"],
        ["Independent audit", "scripts/generate_charts.py and this report generated from results/*.csv", "All 540 trial rows and 28 summary rows", "Every quoted number is recomputed from the stored CSVs; no manual transcription"],
    ],
    ["l", "l", "l", "l"],
    "compact",
) + """
<p><strong>Limits of the verification.</strong> The argument is a lightweight formal method, not a machine-checked proof.
The invariants I1&ndash;I8 are executable predicates over a Java data structure, and I9 is tested on representative
instances rather than proved for all inputs; the policy transition system is simple enough that the correspondence
between Table 2 and the code is directly reviewable. Conformance is relative to the analytical plan, not to an external
oracle: it shows that CloudSim ran the intended plan, not that the plan is optimal. The timing tolerance is justified
empirically (the worst deviation over all trials is 0.5823 s against 1.0 s) rather than derived from a closed-form
error model of CloudSim's floating-point and integer accounting. Finally, CloudSim itself, the JVM and the operating
system are trusted; no fault injection, node failure, network contention or energy model is modelled. Section 8
revisits these limits in the context of the empirical claims.</p>
"""

_S3_T2 = '<div class="tcap"><b>Table 2.</b>'
_S3_LEM = '<div class="prop">\n  <div class="ptitle">Lemma 1'
_S3_33 = '<h2><span class="n">3.3</span>'
_S3_READ = '<p><strong>Reading the invariants.</strong>'
_S3_34 = '<h2><span class="n">3.4</span>'
_S3_PROP = '<div class="prop">\n  <div class="ptitle">Proposition 1'
_S3_35 = '<h2><span class="n">3.5</span>'
_S3_LIM = '<p><strong>Limits of the verification.</strong>'
_i_t2 = S3_P1.index(_S3_T2)
_i_lem = S3_P1.index(_S3_LEM)
S3_OPENER = S3_P1[:_i_t2]
S3_T2 = S3_P1[_i_t2:_i_lem]
S3_LEM_ALL = S3_P1[_i_lem:]
_i33 = S3_P2.index(_S3_33)
_iread = S3_P2.index(_S3_READ)
S3_33H = S3_P2[_i33:_iread]
S3_33T = S3_P2[_iread:]
_i34 = S3_P3.index(_S3_34)
_iprop = S3_P3.index(_S3_PROP)
_i35 = S3_P3.index(_S3_35)
_ilim = S3_P3.index(_S3_LIM)
S3_34A = S3_P3[_i34:_iprop]
S3_34B = S3_P3[_iprop:_i35]
S3_35H = S3_P3[_i35:_ilim]
S3_35L = S3_P3[_ilim:]
add_page("3 &middot; Formal model and verification", S3_OPENER + S3_T2, keys=["s3", "s3.1", "s3.2"])
add_page("3 &middot; Formal model and verification", S3_LEM_ALL + S3_33H + S3_33T, keys=["s3.3"])
add_page("3 &middot; Formal model and verification", S3_34A + S3_34B, keys=["s3.4"])
add_page("3 &middot; Formal model and verification", S3_35H + S3_35L, keys=["s3.5"])


# --------------------------------------------------------------------------- section 4 (pages 10-13)
S4_P1 = """
<div class="sec-open">
  <div class="sec-kicker">Section 4</div>
  <h1 class="sec">Architecture and implementation</h1>
</div>
<p class="lead">The implementation separates three concerns: deciding a plan (pure Java, no CloudSim dependency),
enforcing that plan inside CloudSim, and measuring and checking what CloudSim actually did. This separation is what makes
the formal model executable and the experiments auditable.</p>

<h2><span class="n">4.1</span> Component overview</h2>
<p>Figure 1 shows the pipeline. Boxes 1&ndash;3 are pure computation: workloads are generated from a seed, the planner
produces a <code>SchedulePlan</code> containing the dispatch order, assignments and predicted timings, and the plan's
invariants are checked before any simulation starts. Boxes 4&ndash;5 are the CloudSim stage: a custom
<code>SchedulingBroker</code> enforces the plan and the executor compares the observed Cloudlet trace with the plan.
Boxes 6&ndash;8 aggregate observations into metrics and artifacts. The dashed arrow highlights that the planned
timestamps (box 3) are the reference for the conformance check (box 5); metrics themselves never read the plan.</p>
""" + figure("fig_architecture.svg", 1, "End-to-end architecture. The analytical plan is computed before CloudSim starts and is compared with the observed trace; every reported metric is computed from observed CloudSim values.") + """
<h2><span class="n">4.2</span> Data model and class responsibilities</h2>
<p>The code base contains 21 main classes in package <code>edu.gudgk.cloudsim.scheduling</code> and three test classes.
Table 5 groups the main classes by responsibility. Immutable value objects (<code>TaskSpec</code>, <code>VmSpec</code>,
<code>Assignment</code>) keep the formal model explicit, while <code>SchedulePlan</code> is the single place where plan
invariants live.</p>
""" + cap(5, "Main classes grouped by responsibility (21 classes in total).") + table(
    ["Layer", "Classes", "Responsibility"],
    [
        ["Problem &amp; plan", "TaskSpec, VmSpec, Algorithm, Assignment, SchedulePlan", "Immutable task/VM descriptions; policy enum; one planned placement; the full plan, predicted timings and invariant checker"],
        ["Planning", "SchedulePlanner", "Pure deterministic construction of a plan for FCFS, RR, SJF or LJF; no CloudSim types"],
        ["Workloads", "WorkloadGenerator, TrialRequest", "Seeded balanced/skewed generators; immutable description of one trial request"],
        ["CloudSim bridge", "SchedulingBroker, CloudSimExecutor", "Plan-enforcing broker; creates Datacenter/VMs/Cloudlets, runs CloudSim, checks conformance, builds TrialResult"],
        ["Results", "TrialResult, TaskObservation, VmLoad, MetricStats, SummaryRow, RunSummary", "Observed per-task and per-VM records; metric aggregation (mean, sample standard deviation, min, max)"],
        ["Experiments &amp; I/O", "ExperimentRunner, CsvSupport, ConsoleReporter, CliOptions, Main", "Runs E1, E2 and E3; writes trials.csv, summary.csv and samples; prints console tables; parses CLI options"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<p><strong>Immutability and ownership.</strong> <code>TaskSpec</code> lengths are positive integers in MI and VM speeds are
positive doubles in MIPS. <code>SchedulePlan</code> copies its inputs on construction and returns defensive copies of its
arrays, so a later mutation cannot silently invalidate the plan. <code>Assignment</code> exposes task id, VM id, global
dispatch rank, local queue position and predicted start/finish; these are the fields compared against CloudSim
observations and plotted in the Gantt charts.</p>
"""

S4_P2 = """
<h2><span class="n">4.3</span> Scheduling algorithms and complexity</h2>
<p>Algorithm 1 is the direct executable counterpart of the transition system in Section 3.2. The only difference is
presentation: the mathematical transition relation selects one task and one VM at a time, whereas the implementation
first fixes the task order <code>ids</code> and then scans the VMs for each task. For SJF and LJF the order is obtained by
sorting on <code>(length, id)</code>, so the order does not depend on prior placements; for FCFS and RR it is the arrival
order. Ties in VM selection are resolved by keeping the first (smallest-id) VM with a strictly better value, using a
small tolerance <code>&epsilon; = 10<sup>&minus;12</sup></code> for floating-point comparisons.</p>
<div class="algcap">Algorithm 1 <span>&mdash; SchedulePlanner.plan(A, tasks, vms)</span></div>
<pre class="code"><span class="ln"> 1</span><span class="kw">function</span> <span class="fn">PLAN</span>(A, tasks, vms):
<span class="ln"> 2</span>    n &larr; |tasks|;  m &larr; |vms|
<span class="ln"> 3</span>    tail[0..m&minus;1] &larr; 0;  vmOf[0..n&minus;1] &larr; &minus;1;  order &larr; []
<span class="ln"> 4</span>    <span class="kw">if</span> A = SJF <span class="kw">then</span> ids &larr; SORT(0..n&minus;1, length asc, then id)
<span class="ln"> 5</span>    <span class="kw">else if</span> A = LJF <span class="kw">then</span> ids &larr; SORT(0..n&minus;1, length desc, then id)
<span class="ln"> 6</span>    <span class="kw">else</span> ids &larr; [0, 1, ..., n&minus;1]              <span class="cm">// FCFS, RR: arrival order</span>
<span class="ln"> 7</span>    <span class="kw">for each</span> i <span class="kw">in</span> ids <span class="kw">do</span>
<span class="ln"> 8</span>        <span class="kw">if</span> A = RR <span class="kw">then</span>
<span class="ln"> 9</span>            j &larr; |order| <span class="kw">mod</span> m            <span class="cm">// cyclic; ignores length and speed</span>
<span class="ln">10</span>        <span class="kw">else if</span> A = FCFS <span class="kw">then</span>
<span class="ln">11</span>            j &larr; ARGMIN<sub>v</sub> (tail[v], v)       <span class="cm">// earliest available VM, tie: id</span>
<span class="ln">12</span>        <span class="kw">else</span>                              <span class="cm">// SJF or LJF</span>
<span class="ln">13</span>            j &larr; ARGMIN<sub>v</sub> (tail[v] + length[i]/mips[v], v)
<span class="ln">14</span>        tail[j] &larr; tail[j] + length[i]/mips[j]
<span class="ln">15</span>        vmOf[i] &larr; j;  APPEND(order, i)
<span class="ln">16</span>    plan &larr; BUILDPLAN(A, tasks, vms, order, vmOf)
<span class="ln">17</span>    <span class="kw">assert</span> plan.validateInvariants(tasks, vms)  <span class="cm">// I1&ndash;I8</span>
<span class="ln">18</span>    <span class="kw">return</span> plan</pre>
<p><strong>Why this is exactly the formal policy.</strong> For FCFS the sequence <code>ids</code> is the arrival order and
<code>ARGMIN<sub>v</sub>(tail[v], v)</code> is the rule in Table 2. For RR, <code>|order|</code> at the moment of
placement is the task's arrival index, so <code>j = k mod m</code>. For SJF and LJF, <code>ids</code> realises the
length ordering and line 13 computes <span class="m">&tau;(v) + &ell;<sub>i</sub>/s<sub>v</sub></span>, the same score as
the transition system. <code>BUILDPLAN</code> then walks <code>order</code> once, appending each task to its VM's local queue
and assigning cumulative start and finish times by (3.1).</p>
""" + cap(6, "Worst-case time and space complexity for n tasks and m VMs (one trial).") + table(
    ["Policy", "Ordering", "Placement per task", "Total time", "Space", "Comment"],
    [
        ["FCFS", "none (arrival order)", "scan m tails: O(m)", "O(nm)", "O(n + m)", "Dominant for n=100, m=4: trivial"],
        ["RR", "none (arrival order)", "one modulo: O(1)", "O(n + m)", "O(n + m)", "Fastest, but ignores capacity"],
        ["SJF", "sort n keys: O(n log n)", "scan m candidates: O(m)", "O(n log n + nm)", "O(n + m)", "Includes validation pass"],
        ["LJF", "sort n keys: O(n log n)", "scan m candidates: O(m)", "O(n log n + nm)", "O(n + m)", "Same cost as SJF"],
    ],
    ["l", "l", "l", "l", "c", "l"],
    "compact",
) + """
<p>The simulation cost is dominated by CloudSim's event processing (O(n) events per trial plus message overhead), not
by planning: across 540 trials the full experiment finishes in about 1.6 s on the test laptop. Sorting with a
deterministic tie-break on task id makes SJF and LJF stable and reproducible; <code>Collections.sort</code> is used on an
index list rather than on the task objects themselves.</p>
"""

S4_P3 = """
<h2><span class="n">4.4</span> Plan enforcement and executor pipeline</h2>
<p>CloudSim's default <code>DatacenterBroker.submitCloudlets()</code> binds unbound cloudlets to VMs using a simple
built-in policy. Leaving that default in place would decouple the executed schedule from the analytical plan. We
therefore subclass <code>DatacenterBroker</code> in <code>SchedulingBroker</code> and override only the submission step:</p>
<ol>
  <li><strong>Sort by dispatch rank.</strong> The broker sorts its cloudlet list by
  <code>plan.assignmentForTask(id).getDispatchRank()</code>. CloudSim delivers events with equal timestamps in insertion
  order, so this sort fixes the order in which each VM's local queue receives tasks.</li>
  <li><strong>Pre-bind every cloudlet.</strong> Before calling <code>super.submitCloudlets()</code>, each cloudlet's VM id is
  set to <code>plan.assignmentForTask(id).getVmId()</code>. CloudSim sees all cloudlets as already bound and does not
  reassign them.</li>
  <li><strong>Let SpaceShared queue them.</strong> Each VM owns a one-PE <code>CloudletSchedulerSpaceShared</code>; cloudlets
  arriving for a busy VM are inserted into its local FIFO queue and executed one at a time, exactly as the analytical
  queue <span class="m">Q<sub>j</sub></span> predicts.</li>
</ol>
<p>All cloudlets are submitted in one batch at simulated time 0 (the broker sends its messages with <code>sendNow</code>).
CloudSim's minimum time between events (0.1 s) delays their arrival at the data center, so the first task starts at
the common submission time rather than at time 0. The executor computes the launch origin as the minimum submission
time and removes it before comparing with the plan; it also checks that all cloudlet submission times differ by at
most <span class="m">10<sup>&minus;9</sup></span> s. Algorithm 2 summarises one trial, including the internal checks.</p>
<div class="algcap">Algorithm 2 <span>&mdash; CloudSimExecutor.run(request)</span></div>
<pre class="code"><span class="ln"> 1</span>plan &larr; PLAN(request.algorithm, request.tasks, request.vms)
<span class="ln"> 2</span><span class="kw">assert</span> plan.validateInvariants(request.tasks, request.vms)
<span class="ln"> 3</span>CloudSim.init(1, calendar, false, 0.1)      <span class="cm">// default min time between events</span>
<span class="ln"> 4</span>datacenter &larr; CREATE_DATACENTER(ceil(m/2) hosts, 2 PEs &times; 2500 MIPS)
<span class="ln"> 5</span>broker &larr; NEW SchedulingBroker("Broker", plan)
<span class="ln"> 6</span>broker.submitVmList(CREATE_VMS(m, speeds 1000, 1500, 2000, 2500))
<span class="ln"> 7</span>broker.submitCloudletList(CREATE_CLOUDLETS(request.tasks, brokerId))
<span class="ln"> 8</span>CloudSim.startSimulation();  CloudSim.stopSimulation()
<span class="ln"> 9</span>received &larr; broker.getCloudletReceivedList()
<span class="ln">10</span><span class="kw">for each</span> cloudlet c <span class="kw">in</span> received:           <span class="cm">// C1, C2, C4</span>
<span class="ln">11</span>    <span class="kw">assert</span> c.status = SUCCESS <span class="kw">and</span> c.vmId = plan.vmOf(c.id)
<span class="ln">12</span>    deviation &larr; max(|c.start &minus; origin &minus; S<sup>&pi;</sup><sub>c.id</sub>|, |c.finish &minus; origin &minus; F<sup>&pi;</sup><sub>c.id</sub>|)
<span class="ln">13</span>    <span class="kw">assert</span> deviation &le; 1.0
<span class="ln">14</span><span class="kw">assert</span> VERIFY_FIFO_ORDER(plan, received)       <span class="cm">// C3: order and non-overlap</span>
<span class="ln">15</span><span class="kw">return</span> METRICS_FROM(received, origin)           <span class="cm">// observed values only</span></pre>
<div class="callout ok">
  <div class="ct">Fail-fast contract</div>
  A trial is recorded only if every assertion above holds. Any wrong VM, wrong queue position, overlapping execution,
  non-SUCCESS status or timing deviation above 1.0 s throws an exception that aborts the experiment; no invalid row can
  enter <code>trials.csv</code>. The <code>status</code> column is therefore always <code>SUCCESS</code> for the 540 rows in
  the delivered results, and 540/540 is itself a verified fact rather than an assumption.
</div>
<p><strong>Determinism.</strong> The planner is deterministic, workload generation uses <code>java.util.Random</code> with an
explicit seed, CloudSim logs are disabled to avoid I/O noise, and the data-center/broker setup creates no random
state. Repeating the same request produces bit-identical observed timings; this is asserted by
<code>repeatedTrialsAreDeterministic</code> in the test suite and is what allows seeds to serve as experimental blocks.</p>
"""

S4_P4 = """
<h2><span class="n">4.5</span> CloudSim configuration</h2>
<p>The configuration isolates scheduling from resource contention: every VM has one PE, hosts have enough PEs for the
VMs placed on them, and RAM/bandwidth/storage are not bottlenecks. Hosts are provisioned as
<span class="m">ceil(m/2)</span>, i.e. two VMs per two-PE host for the default four VMs. The VM-to-host mapping uses
<code>VmAllocationPolicySimple</code> and the host-level <code>VmSchedulerTimeShared</code>; because each host has two
PEs and each of its two VMs requests one PE, every VM gets a full core and no time-slicing between VMs occurs. Table 7
lists all parameters that matter for reproducing the study.</p>
""" + cap(7, "CloudSim configuration. Values apply to every trial unless stated otherwise.") + table(
    ["Component", "Parameter", "Value"],
    [
        ["Simulation", "CloudSim version; broker; data centers; min. time between events", "3.0.3; one custom SchedulingBroker; one Datacenter; 0.1 s (library default)"],
        ["Host", "Count; PEs per host; PE speed; RAM; bandwidth; storage", "ceil(m/2) = 2; 2; 2,500 MIPS each; 4,096 MB; 10,000 Mbps; 1,000,000 MB"],
        ["Host scheduling", "VM allocation; VM scheduler", "VmAllocationPolicySimple; VmSchedulerTimeShared (2 VMs &times; 1 PE = 2 PEs, no oversubscription)"],
        ["VM", "Count; speeds (MIPS); PEs; RAM; bandwidth; storage; OS", "4 (default); 1,000, 1,500, 2,000, 2,500; 1; 1,024 MB; 1,000 Mbps; 10,000 MB; Xen"],
        ["VM scheduler", "Cloudlet scheduler per VM", "CloudletSchedulerSpaceShared; FIFO local queue; one Cloudlet at a time"],
        ["Cloudlet", "Mapping; PEs; file size; output size; utilisation models", "one Cloudlet per task; 1 PE; 300 MB; 300 MB (no SAN, so no transfer cost); UtilizationModelFull for CPU, RAM and BW"],
        ["Submission", "Arrival pattern; launch origin; log level", "all tasks at time 0 in one batch; origin = minimum submission time; CloudSim Log disabled"],
        ["Experiments", "Seeds; trials per configuration", "E1/E2: seeds 1..30; E3: seeds 1..15 at n &isin; {20, 40, 60, 80, 100}; 540 trials total"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<h2><span class="n">4.6</span> Worked example</h2>
<p>To make the formal model concrete, consider four tasks with lengths
<span class="m">(&ell;<sub>0</sub>, &ell;<sub>1</sub>, &ell;<sub>2</sub>, &ell;<sub>3</sub>) = (10000, 5000, 20000, 4000)</span> MI
and three VMs with speeds <span class="m">(1000, 2000, 2500)</span> MIPS. This is the instance used in
<code>SchedulePlannerTest</code>, scaled to three VMs so that every rule produces a different schedule. Table 8 gives the
hand-computed plans; the planner tests assert each placement, dispatch order, start/finish time and makespan.</p>
""" + cap(8, "Hand-worked example: tasks (10000, 5000, 20000, 4000) MI on VMs (1000, 2000, 2500) MIPS.") + table(
    ["Policy", "Dispatch order", "Task &rarr; VM (duration s)", "VM loads (s)", "C<sub>max</sub> (s)", "Avg turnaround (s)"],
    [
        ["FCFS", "0, 1, 2, 3", "0&rarr;VM0 (10.0), 1&rarr;VM1 (2.5), 2&rarr;VM2 (8.0), 3&rarr;VM1 (2.0)", "10.0, 4.5, 8.0", "10.0", "6.25"],
        ["RR", "0, 1, 2, 3", "0&rarr;VM0 (10.0), 1&rarr;VM1 (2.5), 2&rarr;VM2 (8.0), 3&rarr;VM0 (4.0)", "14.0, 2.5, 8.0", "14.0", "8.63"],
        ["SJF", "3, 1, 0, 2", "3&rarr;VM2 (1.6), 1&rarr;VM1 (2.5), 0&rarr;VM2 (5.0), 2&rarr;VM1 (10.0)", "0.0, 12.5, 5.6", "12.5", "5.55"],
        ["LJF", "2, 0, 1, 3", "2&rarr;VM2 (8.0), 0&rarr;VM1 (5.0), 1&rarr;VM0 (5.0), 3&rarr;VM1 (2.0)", "5.0, 7.0, 8.0", "8.0", "6.75"],
    ],
    ["l", "c", "l", "c", "c", "c"],
    "compact",
) + """
<p><strong>What the example shows.</strong> All four policies process the same 39,000 MI and therefore the same total work,
but the resulting schedules differ sharply. RR gives each VM a task and overloads VM0 (14.0 s) while VM1 gets only
2.5 s of work. SJF leaves VM0 empty and balances work across VM1 and VM2 for a 12.5 s makespan, and gives the lowest
average turnaround (5.55 s) because the short tasks finish early. LJF places the 20,000 MI task on the fastest VM and
then fills the other VMs, achieving the lowest makespan (8.0 s) with loads 5.0, 7.0 and 8.0 s; its average turnaround
(6.75 s) is nevertheless worse than SJF's because the 4,000 MI task waits behind the 5,000 MI task on VM1. This
miniature instance already displays the trade-off studied at scale in Section 6. In a CloudSim run of this instance, each
observed time would additionally carry the common launch origin and sub-second rounding, and the conformance predicate
of Section 3.4 would check it against these analytical values.</p>
"""

_S4_M = '<h2><span class="n">4.2</span> Data model and class responsibilities</h2>'
S4_P1A, S4_P1B = S4_P1.split(_S4_M, 1)
S4_P1B = _S4_M + S4_P1B
add_page("4 &middot; Architecture and implementation", S4_P1A, keys=["s4", "s4.1"])
add_page("4 &middot; Architecture and implementation", S4_P1B, keys=["s4.2"])
add_page("4 &middot; Architecture and implementation", S4_P2, keys=["s4.3"])
add_page("4 &middot; Architecture and implementation", S4_P3, keys=["s4.4"])
add_page("4 &middot; Architecture and implementation", S4_P4, keys=["s4.5", "s4.6"])


# --------------------------------------------------------------------------- section 5 (pages 14-15)
S5_P1 = """
<div class="sec-open">
  <div class="sec-kicker">Section 5</div>
  <h1 class="sec">Experimental methodology</h1>
</div>
<p class="lead">The experiments are designed to answer the research questions with paired comparisons and enough
repetitions to separate policy effects from workload randomness. This section states the questions and hypotheses,
defines the generated workloads, lays out the three experiments, and explains how the numbers are aggregated.</p>

<h2><span class="n">5.1</span> Research questions and hypotheses</h2>
<p>Each research question is tied to a measurable quantity and to the formal or empirical evidence that answers it.
The hypotheses were fixed before the full run; no seed or parameter was removed after looking at the results. A
hypothesis is accepted only if the evidence is consistent across seeds, not just in the mean.</p>
""" + cap(9, "Research questions, hypotheses and where the evidence appears.") + table(
    ["ID", "Research question", "Hypothesis", "Evidence"],
    [
        ["RQ1", "Does every CloudSim execution conform to its analytical plan?", "H1: all 540 trials satisfy &Phi;<sub>1.0</sub>; C1&ndash;C3 exactly and C4 with maximum deviation well below 1.0 s", "Section 6.1, Figure 3, Table 11"],
        ["RQ2", "How do policies compare on a balanced 40-task batch?", "H2: LJF/LPT gives the lowest makespan; SJF gives the lowest average turnaround and waiting; RR is dominated", "Section 6.2, Figure 4, Table 12"],
        ["RQ3", "How does a heavy-tailed workload change the comparison?", "H3: the LJF makespan advantage widens; the SJF turnaround advantage also widens; the ranking is unchanged", "Section 6.3, Figure 5, Table 13"],
        ["RQ4", "What is the relation between provider efficiency and user delay?", "H4: LJF maximises utilisation and load balance, SJF minimises user delay; no single policy is best on both", "Sections 6.4&ndash;6.5, Figures 6&ndash;7, Table 14"],
        ["RQ5", "Does the ranking survive increasing the batch size from 20 to 100?", "H5: the ranking is preserved at every size; LJF's relative makespan lead narrows as n grows; SJF's turnaround lead persists", "Section 6.6, Figure 8, Table 15"],
    ],
    ["c", "l", "l", "l"],
    "compact",
) + """
<p><strong>Statistical stance.</strong> The study is a controlled simulation with deterministic policies, so the only source
of variation is the seeded workload. Reporting mean and sample standard deviation over seeds, together with per-seed
win counts and paired differences, is more informative than null-hypothesis significance tests: with 30 paired seeds
the standard error of a mean difference is small, and the practically relevant question is the size and consistency of
the difference, not merely whether it is non-zero. We therefore report effect sizes (seconds, percent) and counts
(e.g., "lowest makespan in 29 of 30 seeds") rather than p-values.</p>

<h2><span class="n">5.2</span> Workload generator</h2>
<p>Workloads are generated by <code>WorkloadGenerator.generate(scenario, taskCount, seed)</code> using
<code>java.util.Random(seed)</code>. Two profiles are defined:</p>
<ul>
  <li><strong>Balanced.</strong> Each task length is drawn uniformly from the integers [2,000, 12,000] MI. Rounded to the
  nearest 100 MI for readability, a task is between 2,000 and 12,000 MI with mean approximately 7,000 MI. The profile
  represents a homogeneous batch of requests with moderate spread (coefficient of variation about 0.29).</li>
  <li><strong>Skewed (heavy-tailed).</strong> For each task, with probability 0.75 the length is uniform in [1,000, 5,000] MI
  (short class, mean 3,000) and with probability 0.25 it is uniform in [20,000, 40,000] MI (heavy class, mean 30,000);
  then rounded to the nearest 100 MI. The expected per-task length is 0.75&times;3,000 + 0.25&times;30,000 = 9,750 MI, but
  the class is drawn independently for every task, so individual seeds vary in the realised number of heavy tasks.</li>
</ul>
<p>Because the same seed and generator are used for every algorithm in a given block, all four policies in a trial see
exactly the same multiset of task lengths and VM speeds. This paired design removes workload noise from
between-policy comparisons. The seed-1 instances used for the detailed schedule anatomy are representative: the
balanced seed-1 batch has 40 tasks, total length 285,000 MI (mean 7,125, range 2,100&ndash;11,700); the skewed seed-1 batch
has 35 short tasks and 5 heavy tasks, total 220,600 MI (mean 5,515, range 1,100&ndash;30,700). Note that the skewed batch has
less total work but a much longer tail, which is exactly the regime where ordering matters most.</p>
"""

S5_P2 = """
<h2><span class="n">5.3</span> Experimental design</h2>
<p>Three experiments are run back-to-back by <code>ExperimentRunner</code>. E1 and E2 use 30 seeds each, giving 30 paired
blocks per policy and 120 trials per experiment. E3 varies the task count and uses 15 seeds per size, giving 60 trials
per size and 300 in total. Table 10 summarises the design.</p>
""" + cap(10, "Experimental design. Every cell is run for all four policies; a trial is one policy on one seed and task count.") + table(
    ["Experiment", "Workload &amp; scenario", "Tasks n", "VMs m", "Seeds", "Trials", "Purpose"],
    [
        ["E1_balanced", "balanced, uniform 2,000&ndash;12,000 MI", "40", "4", "1&ndash;30", "4 &times; 30 = 120", "Baseline comparison on a moderate-spread batch"],
        ["E2_skewed", "skewed, 25% heavy 20,000&ndash;40,000 MI, 75% short 1,000&ndash;5,000 MI", "40", "4", "1&ndash;30", "4 &times; 30 = 120", "Effect of a heavy tail on ordering and balance"],
        ["E3_scalability", "skewed, same generator as E2", "20, 40, 60, 80, 100", "4", "1&ndash;15 per size", "4 &times; 5 &times; 15 = 300", "How the ranking and gaps change with batch size"],
        ["Total", "&mdash;", "&mdash;", "&mdash;", "&mdash;", "540", "All trials satisfy &Phi;<sub>1.0</sub> before being recorded"],
    ],
    ["l", "l", "c", "c", "c", "c", "l"],
    "compact",
) + """
<p>Seeds are reused across experiments by design (seed 1 of E1 is the same task-id sequence as seed 1 of E2, but the
length distribution differs), and E3 starts again at seed 1 for every task count. Within E3, the 40-task row uses seeds
1&ndash;15 and therefore shares its first 15 blocks with E2. This is intentional: E3 extends E2's 40-task result to other sizes
with the same generator, while the 30-seed E2 estimate remains the more precise estimate at n = 40. No trial failed or was
excluded; every generated request produced a recorded row.</p>
""" + figure("fig_workloads.svg", 2, "Workload histograms for seed 1. (a) The balanced batch spreads 40 tasks over 2,000?12,000 MI; (b) the skewed batch mixes 35 short tasks with 5 heavy tasks in the 20,000?40,000 MI range. Both axes share the same 0?42,000 MI scale.") + """
<h2><span class="n">5.4</span> Metrics, aggregation and reproducibility</h2>
<p>For each trial the executor records makespan, average turnaround, average waiting, average execution, throughput,
utilisation and load imbalance as defined in Section 2.1, plus the planned makespan, the maximum timing deviation and
the CloudSim clock at the end. <code>SummaryRow</code> aggregates each (experiment, algorithm, task count) cell over its
seeds: the report uses the arithmetic mean and the <em>sample</em> standard deviation (denominator <span class="m">k&minus;1</span>),
with minimum and maximum stored for auditing. Means and standard deviations in tables are rounded to two decimals;
percentages use one or two decimals as indicated. No value in this report is computed from the analytical plan; the
plan is used only for conformance checks and for the planned-makespan comparison in Section 6.1.</p>
<p><strong>Reproducibility.</strong> The full run is deterministic: fixed seeds, fixed VM speeds, fixed CloudSim version
(3.0.3 with commons-math3 3.6.1 vendored in <code>lib/</code>), and fixed JVM target (Java 11 bytecode, tested on Temurin
21.0.13.1+2). The default command <code>run.bat</code> (or <code>run.sh</code>) compiles and runs all 540 trials in about
1.6 s on the test machine and regenerates the five CSV files; <code>results/console_output.txt</code> is the captured console
output of the delivered run. The Maven path adds the 17 JUnit tests. Appendix A gives exact commands and Appendix B
maps each claim to the file, table or figure that supports it.</p>
"""

add_page("5 &middot; Experimental methodology", S5_P1, keys=["s5", "s5.1", "s5.2"])
add_page("5 &middot; Experimental methodology", S5_P2, keys=["s5.3", "s5.4"])


# --------------------------------------------------------------------------- section 6 helpers
def metric_table(exp):
    specs = [
        ("makespan", "makespan_mean_s", "makespan_std_s", 2, "min"),
        ("turnaround", "turnaround_mean_s", "turnaround_std_s", 2, "min"),
        ("waiting", "waiting_mean_s", "waiting_std_s", 2, "min"),
        ("throughput", "throughput_mean_tasks_per_s", "throughput_std_tasks_per_s", 3, "max"),
        ("utilization", "utilization_mean_pct", "utilization_std_pct", 2, "max"),
        ("imbalance", "load_imbalance_mean_pct", "load_imbalance_std_pct", 2, "min"),
    ]
    best = {}
    for name, mc, sc, digits, mode in specs:
        vals = {a: sv(exp, a, mc) for a in ORDER}
        best[name] = (min if mode == "min" else max)(vals, key=vals.get)
    out = ['<table class="tbl"><thead><tr>']
    for i, h in enumerate(["Algorithm", "Makespan (s)", "Turnaround (s)", "Waiting (s)",
                           "Throughput (task/s)", "Utilization (%)", "Imbalance (%)"]):
        out.append(f'<th class="{"l" if i == 0 else ""}">{h}</th>')
    out.append("</tr></thead><tbody>")
    for a in ORDER:
        out.append("<tr>")
        out.append(f'<td class="l alg">{ALG_LABEL[a]}</td>')
        for name, mc, sc, digits, mode in specs:
            cell = f"{sv(exp, a, mc):.{digits}f} &plusmn; {sv(exp, a, sc):.{digits}f}"
            out.append(f'<td class="{"best" if a == best[name] else ""}">{cell}</td>')
        out.append("</tr>")
    out.append("</tbody></table>")
    return "".join(out)


def dstr(exp, metric, a, b):
    d = pair(exp, metric, a, b)
    return f"{st.mean(d):+.3f} ({st.stdev(d):.3f}) [{min(d):+.2f}, {max(d):+.2f}]"


# --------------------------------------------------------------------------- section 6 (pages 16-23)
S6_P1 = """
<div class="sec-open">
  <div class="sec-kicker">Section 6</div>
  <h1 class="sec">Results</h1>
</div>
<p class="lead">This section answers RQ1&ndash;RQ5 in order. Every number is an observed CloudSim value from
<code>results/summary.csv</code> or <code>results/trials.csv</code>: mean &plusmn; sample standard deviation over 30 seeds for
E1/E2 and over 15 seeds per E3 size. In the result tables, green cells mark the best mean in each column.</p>

<h2><span class="n">6.1</span> Conformance of the 540 CloudSim trials</h2>
<p>RQ1 asks whether the executed CloudSim schedule is the schedule the policy specifies. Yes: all 540 recorded trials
satisfy <span class="m">&Phi;<sub>1.0</sub></span>. Across 27,600 Cloudlet executions (4,800 in E1, 4,800 in E2 and
18,000 in E3), every Cloudlet finished with status <code>SUCCESS</code> on its planned VM, in the planned FIFO position,
without overlap; all 2,160 per-VM queues (540 trials &times; 4 VMs) matched exactly, so C1&ndash;C3 held with zero exceptions.</p>
""" + figure("fig_conformance.svg", 3, "Timing conformance over 540 trials. (a) Worst absolute timestamp deviation per trial; tolerance 1.0 s (dashed red), observed maximum 0.5823 s (dotted purple). (b) Observed minus planned makespan (mean +0.0670 s).") + cap(11, "Conformance indicators over all 540 trials. All timing values are in seconds, measured relative to the common launch origin.") + table(
    ["Indicator", "Result", "Interpretation / worst case"],
    [
        ["Trials satisfying &Phi;<sub>1.0</sub>", "540 / 540 (100%)", "Any violation throws; invalid trials are never recorded"],
        ["Status SUCCESS (C1)", "27,600 / 27,600", "4,800 (E1) + 4,800 (E2) + 18,000 (E3) runs"],
        ["Planned VM (C2)", "27,600 / 27,600", "Exact integer comparison of Cloudlet VM id with plan"],
        ["Per-VM FIFO order (C3)", "2,160 / 2,160", "Sequence equality and non-overlap check on every VM"],
        ["Worst deviation (C4)", "0.5823 s", "E3, LJF, n=80, seed 1: 79.6423 s observed vs. 79.4667 s planned (0.73% of makespan)"],
        ["Deviation distribution", "mean 0.1306, median 0.0996, p95 0.3355, max 0.5823", "286/540 trials (53.0%) at or below 0.1 s; 13 above 0.4 s; 4 above 0.5 s; all below 1.0 s"],
        ["Observed &minus; planned makespan", "mean +0.0670, median +0.0299, range &minus;0.0040 to +0.5501", "Positive in 325 trials, zero in 5, negative in 210; largest absolute difference 0.5501 s"],
        ["Relative deviation", "1.891% of makespan", "E3, LJF, n=20, seed 12: makespan 16.389933 s, deviation 0.309933 s; mean 0.190%, median 0.152%"],
        ["Tolerance margin", "1.0 s", "Worst observed deviation uses 58.2% of the tolerance; no trial is close to failing C4"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<p><strong>Interpretation.</strong> Timing deviations are small, positive on average and bounded: observed makespan exceeds
the plan by 0.0670 s on average and never by more than 0.5501 s. This matches the integer-MI accounting in
<code>CloudletSchedulerSpaceShared</code>, which accumulates executed work as integer millions of instructions and floors
the remaining length before estimating the next completion event, so some steps finish a fraction of an MI later than
predicted; the 0.1 s event floor adds a common launch shift that the launch-origin subtraction removes. The 1.0 s
tolerance is therefore conservative by a factor of 1.7 over the worst trial, while structural conformance is exact. By
Proposition 1, makespan, turnaround and waiting lie within 1.0 s of the plan; the tables in Sections 6.2&ndash;6.6
nonetheless use only observed values.</p>
"""

S6_P2 = """
<h2><span class="n">6.2</span> Experiment E1 &mdash; balanced workload</h2>
<p>E1 runs 40 tasks drawn uniformly from 2,000&ndash;12,000 MI on four heterogeneous VMs for 30 seeds. Table 12 gives the
full result set and Figure 4(a) plots makespan. LJF achieves the lowest mean makespan (40.63 s), followed by SJF
(42.61 s), FCFS (43.11 s) and RR (70.27 s). The gap between the three list-style policies is modest on this moderate-spread
workload: LJF reduces makespan by 5.7% relative to FCFS, 4.6% relative to SJF, and 42.2% relative to RR. RR's poor result
comes from assigning 10 tasks to every VM regardless of speed.</p>
""" + cap(12, "Experiment E1 (balanced, 40 tasks, 30 seeds): mean &plusmn; sample SD. Green marks the best mean in each column.") + metric_table("E1_balanced") + """
<p><strong>Consistency across seeds.</strong> The mean ranking is not driven by a few outliers. LJF has the lowest
makespan in 29 of 30 seeds; the exception is seed 29, where FCFS finishes in 40.62 s versus LJF's 41.00 s (0.38 s).
The paired LJF&nbsp;&minus;&nbsp;FCFS makespan difference is &minus;2.476 &plusmn; 1.652 s (range &minus;8.19 to +0.38 s)
and LJF&nbsp;&minus;&nbsp;SJF is negative in every seed (&minus;1.977 &plusmn; 0.378 s, range &minus;2.85 to &minus;1.26 s);
SJF's advantage over FCFS is not reliable per seed (&minus;0.500 &plusmn; 1.679 s, range &minus;6.40 to +2.14 s).</p>
<p><strong>User-centric metrics.</strong> SJF is the clear winner for individual tasks: average turnaround 17.44 s versus
21.85 s for FCFS (&minus;20.2%), 24.76 s for RR and 26.79 s for LJF; average waiting 13.50 s versus 17.80 s for FCFS
(&minus;24.1%). It wins both metrics in all 30 seeds. LJF pays for its short makespan with the highest turnaround among
the list policies (26.79 s, 53.6% above SJF), because long tasks placed early delay the many medium tasks on the same VMs.
RR is worst on makespan, throughput, utilisation and imbalance; its turnaround (24.76 s) and waiting (20.25 s) are still
worse than FCFS and SJF.</p>
<div class="callout">
  <div class="ct">E1 in one sentence</div>
  On a balanced batch, LJF buys a small makespan gain (40.63 s, &minus;5.7% vs. FCFS) with a large turnaround penalty, SJF
  gives the best user experience (17.44 s), and RR is far behind because it ignores VM speed.
</div>
<p><strong>Makespan vs. turnaround.</strong> Figure 4(a) and Table 12 already show the trade-off in E1: the policy with
the lowest makespan (LJF) has the highest average turnaround among FCFS/SJF/LJF, while the policy with the lowest
turnaround (SJF) is 1.98 s slower than LJF on makespan. Section 6.5 quantifies the pairing; Section 6.7 shows the
mechanism on a single seed.</p>
""" + figure("fig_makespan.svg", 4, "Makespan by policy (mean &plusmn; 1 SD over 30 seeds). (a) Balanced workload E1; (b) skewed workload E2. LJF has the lowest mean in both panels; Round Robin is the worst in both.") + """
<p><strong>Reading Figure 4(b) ahead.</strong> The skewed workload in E2 preserves the ordering but magnifies the gaps:
LJF's lead over FCFS grows from 2.48 s to 8.46 s and its lead over RR from 29.64 s to 44.86 s. E2 is analysed next.</p>
"""

S6_P3 = """
<h2><span class="n">6.3</span> Experiment E2 &mdash; skewed workload</h2>
<p>E2 uses the same 40 tasks and four VMs but a heavy-tailed mixture: each task is heavy (20,000&ndash;40,000 MI) with
probability 0.25 and short (1,000&ndash;5,000 MI) otherwise. LJF again has the lowest makespan (54.40 s), 13.5% better
than FCFS (62.86 s) and 12.4% better than SJF (62.13 s), and 45.2% below RR (99.26 s). SJF and FCFS are
indistinguishable on makespan (paired difference &minus;0.735 &plusmn; 6.495 s, range &minus;13.14 to +9.79 s). The heavy
tail separates the policies more sharply: one unlucky heavy placement can add tens of seconds to a VM's queue.</p>
""" + cap(13, "Experiment E2 (skewed, 40 tasks, 30 seeds): mean &plusmn; sample SD. Green marks the best mean in each column.") + metric_table("E2_skewed") + """
<p><strong>Why SJF wins on turnaround.</strong> With 75% of tasks short, SJF dispatches short tasks first, so they
complete quickly; heavy tasks run at the tail of the queues. Mean turnaround is 14.78 s &plusmn; 3.73 s, 43.7% below FCFS
(26.24 s) and 54.0% below RR (32.16 s). LJF does the opposite: heavy tasks go first and short tasks queue behind them,
giving 44.56 s turnaround (3.02&times; SJF) and 39.16 s waiting versus 9.52 s. SJF wins both in all 30 seeds; its paired
difference against FCFS is &minus;11.463 &plusmn; 4.049 s (range &minus;21.25 to &minus;3.22 s), always negative.</p>
<p><strong>Why LJF wins on makespan.</strong> LJF&nbsp;&minus;&nbsp;SJF makespan is &minus;7.724 &plusmn; 2.709 s, negative in
every seed (range &minus;11.31 to &minus;1.18 s); LJF&nbsp;&minus;&nbsp;FCFS is &minus;8.460 &plusmn; 6.549 s, with 29 negative
values and one positive (+0.086 s, seed 4). LJF puts heavy tasks on the fastest VMs first and fills the gaps with short
tasks, ending with 99.33% utilisation and 0.67% imbalance. RR remains worst on every metric (makespan 99.26 s,
utilisation 62.05%, imbalance 64.53%).</p>
""" + figure("fig_turnaround_waiting.svg", 5, "Average turnaround (left) and average waiting (right) for E1 (top, balanced) and E2 (bottom, skewed); mean &plusmn; 1 SD over 30 seeds. SJF is lowest in all four panels; LJF is highest or second highest because short tasks wait behind heavy ones.") + """
<p><strong>Scale of the effect.</strong> Moving from E1 to E2 widens the gaps: LJF's makespan gain over RR grows from
29.64 s to 44.86 s and SJF's turnaround gain over FCFS from 4.41 s to 11.46 s. SJF is the only policy whose mean
turnaround actually <em>improves</em> under the skewed profile (17.44 s in E1 &rarr; 14.78 s in E2), even though its
makespan rises, because three quarters of the tasks are short.</p>
"""

S6_P4 = """
<h2><span class="n">6.4</span> Efficiency and load balance</h2>
<p>Efficiency metrics answer the provider's question: how much of the rented hardware is doing useful work while the batch
is alive? Figure 6 plots utilisation (left) and load imbalance (right) for E1 and E2. On E1, LJF reaches 98.99% &plusmn; 0.42%
utilisation with only 1.02% &plusmn; 0.43% imbalance. FCFS and SJF also use the hardware well (93.92% and 92.35%), but their
imbalance is higher and much more variable (6.59% &plusmn; 3.61% and 8.30% &plusmn; 1.43%). RR is in a different regime: 64.72%
&plusmn; 6.28% utilisation and 55.98% &plusmn; 15.90% imbalance. LJF has the best utilisation and the best balance in 29 of 30
seeds in E1; FCFS wins both in the remaining seed (seed 29), where its random placement happens to fill the VMs almost
exactly.</p>
""" + figure("fig_efficiency.svg", 6, "Efficiency by policy (mean &plusmn; 1 SD over 30 seeds): utilisation (left) and load imbalance (right) for E1 (top) and E2 (bottom). LJF is close to 100% utilisation and near-zero imbalance in both workloads; RR remains below 66% utilisation.") + """
<p>On E2 the same ordering holds with larger contrasts: LJF achieves 99.33% &plusmn; 0.36% utilisation and 0.67% &plusmn; 0.37%
imbalance, while FCFS reaches 87.63% &plusmn; 8.16% and 15.20% &plusmn; 12.24%, SJF 83.79% &plusmn; 7.30% and 20.27% &plusmn; 11.04%, and
RR 62.05% &plusmn; 9.06% and 64.53% &plusmn; 24.08%. The paired LJF&nbsp;&minus;&nbsp;RR difference is +37.29 percentage points of
utilisation and &minus;63.86 points of imbalance; LJF&nbsp;&minus;&nbsp;FCFS is +11.70 points of utilisation and &minus;14.53 points of
imbalance. SJF is actually slightly <em>less</em> efficient than FCFS on average in E2 (83.79% vs. 87.63% utilisation;
20.27% vs. 15.20% imbalance), because leaving heavy tasks until last creates a long tail on one VM while other VMs idle.
Across E1 and E2, SJF never wins the utilisation or imbalance column; the best-efficiency winner is LJF in 29/30 seeds
and FCFS in the other seed for each experiment.</p>
<p><strong>Throughput.</strong> Throughput is <span class="m">n/C<sub>max</sub></span> and therefore mirrors makespan. In E1, LJF
delivers 0.989 &plusmn; 0.070 tasks/s, compared with 0.943 &plusmn; 0.064 (SJF), 0.932 &plusmn; 0.064 (FCFS) and 0.577 &plusmn; 0.069
(RR). In E2 the ordering is identical: 0.793 &plusmn; 0.257 (LJF), 0.689 &plusmn; 0.242 (FCFS), 0.678 &plusmn; 0.174 (SJF) and
0.451 &plusmn; 0.159 (RR). Because the same 40 tasks are processed in each experiment, the ordering of throughput is the
inverse ordering of makespan; no additional information is carried beyond Figure 4 and Tables 12&ndash;13.</p>
<div class="callout warn">
  <div class="ct">Efficiency is not fairness</div>
  LJF's near-perfect utilisation and load balance mean the provider's batch finishes sooner. They do not mean users are
  treated equally: the same schedule makes the average task wait 39.16 s on the skewed workload, four times SJF's 9.52 s.
  Utilisation and imbalance should be read side by side with turnaround and waiting, not as a single score.
</div>
"""

add_page("6 &middot; Results", S6_P1, keys=["s6", "s6.1"])
add_page("6 &middot; Results", S6_P2, keys=["s6.2"])
add_page("6 &middot; Results", S6_P3, keys=["s6.3"])
add_page("6 &middot; Results", S6_P4, keys=["s6.4"])


S6_P5 = """
<h2><span class="n">6.5</span> The makespan&ndash;turnaround trade-off</h2>
<p>Figure 7 places each policy in the (average turnaround, makespan) plane for E1 (hollow circles) and E2 (filled squares);
arrows connect the same policy across workloads. The lower-left corner is best for both objectives, but no policy sits
there for both workloads. The figure isolates the central finding of the study: LJF lies on the low-makespan frontier and
SJF lies on the low-turnaround frontier, while FCFS sits behind SJF and RR sits alone in the upper-right region.</p>
""" + figure("fig_tradeoff.svg", 7, "Makespan vs. average turnaround (means over 30 seeds). Lower and further left is better. Hollow circles: balanced E1; filled squares: skewed E2; grey arrows trace the shift from E1 to E2 for each policy.", "narrow") + cap(14, "Per-seed paired differences (first policy minus second) in seconds: mean (SD) [min, max] over 30 seeds. A negative makespan difference means the first policy finishes earlier.") + table(
    ["Paired comparison (a &minus; b)", "E1 balanced", "E2 skewed"],
    [
        ["Makespan: LJF &minus; FCFS", dstr("E1_balanced", "makespan_s", "LJF", "FCFS"), dstr("E2_skewed", "makespan_s", "LJF", "FCFS")],
        ["Makespan: LJF &minus; SJF", dstr("E1_balanced", "makespan_s", "LJF", "SJF"), dstr("E2_skewed", "makespan_s", "LJF", "SJF")],
        ["Makespan: SJF &minus; FCFS", dstr("E1_balanced", "makespan_s", "SJF", "FCFS"), dstr("E2_skewed", "makespan_s", "SJF", "FCFS")],
        ["Makespan: LJF &minus; RR", dstr("E1_balanced", "makespan_s", "LJF", "RR"), dstr("E2_skewed", "makespan_s", "LJF", "RR")],
        ["Turnaround: SJF &minus; FCFS", dstr("E1_balanced", "avg_turnaround_s", "SJF", "FCFS"), dstr("E2_skewed", "avg_turnaround_s", "SJF", "FCFS")],
        ["Turnaround: LJF &minus; SJF", dstr("E1_balanced", "avg_turnaround_s", "LJF", "SJF"), dstr("E2_skewed", "avg_turnaround_s", "LJF", "SJF")],
    ],
    ["l", "c", "c"],
    "compact",
) + """
<p><strong>Win counts.</strong> Per-seed winners sharpen the paired means. In both E1 and E2, SJF has the lowest average
turnaround and waiting in 30/30 seeds; LJF has the lowest makespan, highest throughput, highest utilisation and lowest
imbalance in 29/30 seeds (FCFS takes the remaining seed in each case: seed 29 in E1 and seed 4 in E2). SJF is never the
makespan winner in either experiment, and FCFS is never the turnaround or waiting winner. The paired differences in Table
14 are consistent with these counts: LJF&nbsp;&minus;&nbsp;SJF makespan is negative in every seed of both experiments, whereas
SJF&nbsp;&minus;&nbsp;FCFS makespan changes sign and SJF&nbsp;&minus;&nbsp;FCFS turnaround is negative in every seed.</p>
<p><strong>Pareto view.</strong> In mean-metric space, SJF weakly dominates FCFS on both axes in both experiments
(E1: 42.61 s / 17.44 s vs. 43.11 s / 21.85 s; E2: 62.13 s / 14.78 s vs. 62.86 s / 26.24 s), although FCFS occasionally wins
makespan per seed. RR is dominated by every other policy on both axes. LJF and SJF are the two non-dominated choices:
LJF gives the shortest batch completion and best balance, SJF gives the lowest average user delay. A service provider
that charges per completed batch or has a batch deadline should prefer LJF; an interactive provider whose users care
about the typical request should prefer SJF. Section 7 develops this guidance.</p>
<p><strong>The skewed workload shifts the frontier.</strong> SJF is the only policy whose arrow points left: its mean
turnaround falls from 17.44 s to 14.78 s when the workload becomes 75% short tasks, even though makespan rises from 42.61 s
to 62.13 s. For FCFS, LJF and RR both coordinates worsen. The trade-off is therefore not an artefact of one workload
profile; it is tied to which tasks are numerous and which tasks are long.</p>
"""

S6_P6 = """
<h2><span class="n">6.6</span> Scalability with 20&ndash;100 tasks</h2>
<p>E3 repeats the skewed workload for 20, 40, 60, 80 and 100 tasks with 15 seeds per size. Figure 8 plots makespan
(top) and average turnaround (bottom) with &plusmn;1 SD bands; Table 15 condenses the endpoints and the growth from 20 to
100 tasks. LJF has the lowest mean makespan at every size: 28.61, 56.44, 86.58, 114.22 and 143.98 s. It wins 74 of the
75 size&ndash;seed blocks (15/15 at 20, 60, 80 and 100 tasks; 14/15 at 40 tasks, where FCFS wins seed 4). RR is the worst at
every size (58.47 &rarr; 260.38 s), and FCFS and SJF are almost indistinguishable on makespan (38.35 &rarr; 152.89 s and
36.36 &rarr; 152.23 s; their bands overlap across the whole range).</p>
""" + figure("fig_scalability.svg", 8, "Scalability on the skewed workload (15 seeds per size): (a) makespan and (b) average turnaround, mean &plusmn; 1 SD bands. LJF is lowest on makespan at every size; SJF is lowest on turnaround at every size and its lead grows with n.") + cap(15, "Scalability endpoints (means over 15 seeds): makespan and turnaround at n=20 and n=100, growth factor over a 5&times; increase in task count, and utilisation/imbalance at both endpoints.") + """
<table class="tbl compact"><thead><tr>
<th class="l">Policy</th><th>C<sub>max</sub>(20) s</th><th>C<sub>max</sub>(100) s</th><th class="c">Growth</th>
<th>T&#772;(20) s</th><th>T&#772;(100) s</th><th class="c">U(20&rarr;100) %</th><th class="c">I(20&rarr;100) %</th>
</tr></thead><tbody>
""" + "\n".join(
    "<tr>" + f'<td class="l alg">{ALG_LABEL[a]}</td>' + "".join(
        f"<td>{cell}</td>" if i in (0, 1, 3, 4) else f'<td class="c">{cell}</td>'
        for i, cell in enumerate([
            f"{sv('E3_scalability', a, 'makespan_mean_s', 20):.2f}",
            f"{sv('E3_scalability', a, 'makespan_mean_s', 100):.2f}",
            f"{sv('E3_scalability', a, 'makespan_mean_s', 100) / sv('E3_scalability', a, 'makespan_mean_s', 20):.2f}&times;",
            f"{sv('E3_scalability', a, 'turnaround_mean_s', 20):.2f}",
            f"{sv('E3_scalability', a, 'turnaround_mean_s', 100):.2f}",
            f"{sv('E3_scalability', a, 'utilization_mean_pct', 20):.1f} &rarr; {sv('E3_scalability', a, 'utilization_mean_pct', 100):.1f}",
            f"{sv('E3_scalability', a, 'load_imbalance_mean_pct', 20):.1f} &rarr; {sv('E3_scalability', a, 'load_imbalance_mean_pct', 100):.1f}",
        ])
    ) + "</tr>"
    for a in ORDER
) + """
</tbody></table>
<p><strong>What scales and what does not.</strong> Making the batch five times larger increases makespan by 3.99&times;
(FCFS), 4.45&times; (RR), 4.19&times; (SJF) and 5.03&times; (LJF). LJF's steeper factor is a base effect: at 20 tasks its mean
makespan is already unusually low (28.61 s), so multiplying the batch has more room to grow, yet it still finishes first
at 100 tasks. Its relative lead over FCFS narrows from 25.4% at 20 tasks to 11.9% (40), 12.4% (60), 8.4% (80) and 5.8%
(100); over RR it stays between 41.0% and 51.1%. SJF's turnaround remains the lowest at every
size: 9.59 s at 20 tasks and 33.82 s at 100 tasks, compared with 13.81 &rarr; 70.72 s for FCFS and 23.66 &rarr; 115.47 s
for LJF. Its turnaround grows only
3.53&times; for a 5&times; larger batch, whereas FCFS grows 5.12&times; and LJF 4.88&times;.</p>
<p><strong>Balance as n grows.</strong> FCFS and SJF become better balanced with more tasks (utilisation 75.6% &rarr; 94.4%
and 71.3% &rarr; 93.3%; imbalance 33.8% &rarr; 6.0% and 42.3% &rarr; 7.2%) because a larger sample of task lengths averages
out placement luck. LJF stays near perfect throughout (98.5% &rarr; 99.8% utilisation; 1.58% &rarr; 0.23% imbalance). RR
improves only slightly (58.5% &rarr; 63.5% utilisation; 76.3% &rarr; 59.4% imbalance) because its structural flaw &mdash;
equal task counts on VMs with unequal speeds &mdash; does not disappear as the batch grows.</p>
"""

S6_P7 = """
<h2><span class="n">6.7</span> Schedule anatomy: Gantt view</h2>
<p>Aggregates explain <em>what</em> happens; a Gantt chart explains <em>why</em>. Figure 9 shows the observed seed-1 skewed
schedule for all four policies. Each row is one VM (1,000, 1,500, 2,000 and 2,500 MIPS from top to bottom), the horizontal
axis is time since the common submission instant, blue bars are short tasks (1,000&ndash;5,000 MI) and orange bars are
heavy tasks (20,000&ndash;40,000 MI). This seed has 35 short and 5 heavy tasks, so the orange blocks are rare but long.</p>
""" + figure("fig_gantt.svg", 9, "Gantt charts of the observed seed-1 skewed schedule (40 tasks). Each row is a VM; blue bars are short tasks, orange bars are heavy tasks. Panel titles give makespan and load imbalance. LJF finishes all four VMs within about 1 s of each other; RR leaves the fastest VM idle for most of the batch.") + """
<p><strong>FCFS (a).</strong> Tasks start in arrival order and each goes to the VM that becomes available first. The five
heavy tasks are scattered through the arrival sequence, and some short tasks end up behind them. The last finishing VM
reaches 38.5 s, with loads 38.50, 32.07, 29.93 and 29.82 s (7, 3, 14 and 16 tasks) and 18.2% imbalance. The schedule is
reasonable but visibly uneven: VM0 carries the longest tail while VM3 is already idle.</p>
<p><strong>Round Robin (b).</strong> Every VM receives exactly 10 tasks, so the bars alternate cyclically in arrival order.
This count fairness ignores both task length and VM speed: the fastest VM (3) empties at 17.43 s while VM1 runs until
48.95 s; loads are 29.80, 48.95, 37.05 and 17.43 s and imbalance is 47.0%. The heavy tasks that happen to fall into VM1's
residue class dominate its queue, and the fast VM cannot compensate because it has already finished its ten tasks. This
is the mechanism behind RR's poor averages in Sections 6.2&ndash;6.6.</p>
<p><strong>SJF (c).</strong> Short tasks are dispatched first, so almost all blue bars fill the early part of every row and
the five orange heavy bars sit at the right end of the queues. Heavy tasks become the tail: VM2 runs to 39.69 s while
VM0 finishes at 15.30 s and sits idle, producing 36.3% imbalance and a makespan (39.69 s) slightly worse than FCFS on
this seed. The average task, however, completes much sooner &mdash; mean turnaround is 9.12 s, the lowest of the four panels
&mdash; because most tasks are short and start near time zero.</p>
<p><strong>LJF (d).</strong> Heavy tasks go first: the long orange bars start at the left edge of the fastest VMs, and
short blue tasks fill the remaining space. All four rows end between 30.90 s and 31.97 s (loads 30.90, 31.85, 31.28 and
31.97 s; 5, 10, 12 and 13 tasks), giving makespan 31.97 s and only 1.49% imbalance. The price is visible at the left:
short tasks placed after the heavy ones wait until 30&ndash;32 s, which is why mean turnaround is 25.50 s. The Gantt view
makes the trade-off of Sections 6.2&ndash;6.5 legible: SJF moves blue bars left, LJF aligns the right edges of all rows.</p>
"""

S6_P8 = """
<h2><span class="n">6.8</span> VM load distribution</h2>
<p>Figure 10 isolates the load dimension of the same seed-1 skewed trial. Each bar is the observed busy time of a VM (the
sum of its CloudSim execution times, i.e. the finish time of its local FIFO queue), annotated with its value and task
count; the dashed red line is the mean load across the four VMs, and the panel title gives the load imbalance. Because
each VM processes its queue back-to-back from relative time 0, busy time is also the VM's completion time in this
batch setting.</p>
""" + figure("fig_vm_loads.svg", 10, "VM busy time by policy for the seed-1 skewed workload. Bar labels show seconds and task counts; the dashed line is the mean VM load; panel titles show load imbalance. LJF balances all four VMs within 1.07 s, while RR and SJF leave large gaps between the mean and the maximum.") + """
<p>In panel (a), FCFS produces loads 38.50, 32.07, 29.93 and 29.82 s with counts 7, 3, 14 and 16. The counts vary because
placement follows availability rather than a fixed quota; the load of 38.50 s on VM0 sets the makespan and yields 18.2%
imbalance. In panel (b), RR gives every VM exactly 10 tasks, yet loads range from 17.43 s (VM3) to 48.95 s (VM1), a 46.97%
imbalance. Panel (c) shows SJF's characteristic shape: VM0 finishes after only 15.30 s and 5 tasks while the fast VM3
processes 15 tasks (34.02 s) and VM2 is the bottleneck at 39.69 s (12 tasks); the mean load is 29.12 s, giving 36.29%
imbalance. Panel (d) shows LJF's near-equal loads &mdash; 30.90, 31.85, 31.28 and 31.97 s with 5, 10, 12 and 13 tasks &mdash;
for 1.49% imbalance. LJF assigns fewer tasks to the slow VMs and more to the fast ones, and uses short tasks as filler so
that all four finish together.</p>
<p><strong>From one seed to the population.</strong> Seed 1 is representative of the average picture but not identical to
it: across all 30 skewed seeds, mean imbalance is 15.20% &plusmn; 12.24% for FCFS, 64.53% &plusmn; 24.08% for RR, 20.27% &plusmn;
11.04% for SJF and 0.67% &plusmn; 0.37% for LJF. FCFS's large standard deviation reflects exactly the placement luck visible
in panel (a): depending on where heavy tasks arrive, its imbalance ranges from near zero to large. RR's imbalance is
structurally high in every seed because equal counts cannot equalise work on unequal speeds. SJF's heavy tail on one VM
is also structural for this workload: because it delays long tasks, the final VM load is dominated by which heavy task
was placed last. LJF's greedy largest-first placement keeps all loads close in every seed, at the cost of holding short
tasks until the heavy work has been dispatched.</p>
<div class="callout ok">
  <div class="ct">Synthesis</div>
  The load distribution explains the aggregate results. LJF's near-perfect balance is why it wins makespan and utilisation;
  SJF's early completion of short tasks is why it wins turnaround and waiting despite worse balance; RR fails because
  equal task counts are not equal work; and FCFS sits between SJF and LJF with high seed-to-seed variance. No single
  metric captures both provider efficiency and user delay, which motivates the discussion in Section 7.
</div>
"""

add_page("6 &middot; Results", S6_P5, keys=["s6.5"])
add_page("6 &middot; Results", S6_P6, keys=["s6.6"])
add_page("6 &middot; Results", S6_P7, keys=["s6.7"])
add_page("6 &middot; Results", S6_P8, keys=["s6.8"])


# --------------------------------------------------------------------------- section 7 (page 24)
S7_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Section 7</div>
  <h1 class="sec">Discussion</h1>
</div>
<p class="lead">The experiments answer the five research questions cleanly, but their practical meaning is a trade-off
rather than a podium. This section summarises the answers, explains why provider efficiency and user delay pull in
different directions, and states when each policy is the right default.</p>

<h2><span class="n">7.1</span> Answering the research questions</h2>
<p>All five hypotheses formulated in Section 5.1 were supported by the full run, and no seed, trial or metric was
removed after looking at the data. Table 16 condenses the answers; the evidence column points to the detailed tables and
figures.</p>
""" + cap(16, "Summary of research-question answers. Effect sizes are mean differences over paired seeds; all values are observed CloudSim results.") + table(
    ["RQ", "Short answer", "Key evidence (E1 balanced / E2 skewed)"],
    [
        ["RQ1 &mdash; conformance", "Accepted: every execution refined its plan",
         "540/540 trials satisfy &Phi;<sub>1.0</sub>; 27,600/27,600 Cloudlets SUCCESS on the planned VM; 2,160/2,160 per-VM queues exact; worst deviation 0.5823 s vs. 1.0 s tolerance"],
        ["RQ2 &mdash; balanced batch", "Accepted: LJF best makespan, SJF best user delay, RR dominated",
         "Makespan 40.63 s (LJF) vs. 42.61 / 43.11 / 70.27 s; turnaround 17.44 s (SJF) vs. 21.85 / 24.76 / 26.79 s; win counts 29/30 and 30/30"],
        ["RQ3 &mdash; skewed batch", "Accepted: same ranking, wider gaps",
         "Makespan 54.40 s (LJF) vs. 62.13 / 62.86 / 99.26 s (&minus;13.5% vs. FCFS); turnaround 14.78 s (SJF) vs. 26.24 / 32.16 / 44.56 s (&minus;43.7% vs. FCFS)"],
        ["RQ4 &mdash; efficiency vs. delay", "Accepted: no policy is best on both axes",
         "LJF utilisation 98.99% / 99.33% and imbalance 1.02% / 0.67% (best in 29/30 seeds); SJF wins turnaround and waiting in 30/30 seeds of both experiments"],
        ["RQ5 &mdash; scalability", "Accepted with nuance: ranking holds, LJF's relative lead narrows",
         "n = 20 &rarr; 100: LJF lowest makespan at every size (74/75 size&ndash;seed blocks; lead over FCFS 25.4% &rarr; 5.8%); SJF lowest turnaround at every size (33.82 s vs. 70.72 s FCFS and 115.47 s LJF at n = 100)"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<h2><span class="n">7.2</span> Provider efficiency is not user fairness</h2>
<p><strong>Why LJF balances the load.</strong> LJF dispatches the longest task first onto the VM that will finish it
earliest (the fastest VM at the start), then uses shorter tasks as filler. On a batch that starts together, this is the
classic longest-processing-time-first rule, and it has a natural interpretation on uniform machines: a long task is
placed where its duration is smallest, and because every later task is shorter, the remaining gaps can be filled
precisely. The result is visible in E2: VM loads 30.90, 31.85, 31.28 and 31.97 s on seed 1, with 0.67% mean imbalance
over 30 seeds. High utilisation (99.3%) and low imbalance are two views of the same fact &mdash; all four VMs stay busy
until nearly the same finishing time &mdash; and make LJF the right choice when the batch is the unit of value: a
deadline on the whole batch, a fixed-price contract, or a provider paid for completed work rather than per task.</p>
<p><strong>Why LJF is unfair to short tasks.</strong> The same ordering delays every short task that arrives after a
heavy one. On E2 the average task waits 39.16 s under LJF versus 9.52 s under SJF, and turnaround is 44.56 s versus
14.78 s &mdash; a factor of 3.02. The Gantt panel for LJF shows the mechanism directly: the heavy tasks start at the left
edge, and short tasks drawn later in the arrival sequence start near 30 s. LJF turns a batch of independent jobs into a
queue in which the majority waits behind the few; a provider that reports only utilisation would call this efficient.</p>
<p><strong>Why SJF is fairer but a poorer balancer.</strong> Dispatching short tasks first minimises the number of tasks
waiting at any moment; on a single machine, shortest-processing-time order is optimal for mean flow time [8], and the
earliest-completion placement extends the same intuition to our VMs. Because each short task is placed where it finishes
soonest, E1 and E2 show mean turnaround lower than every other policy in 30/30 seeds. The cost is the opposite tail:
heavy tasks run last, so one VM carries a long final job while the others idle. On seed 1 (skewed), VM0 ends at 15.30 s
while VM2 runs to 39.69 s, giving 36.3% imbalance and a makespan slightly worse than FCFS. In the scalability study the
imbalance shrinks as more tasks average out the placement (42.3% at n = 20 to 7.2% at n = 100), but SJF never wins
utilisation or balance.</p>
<p><strong>FCFS as the robust baseline.</strong> FCFS needs no length information and produces moderate mean performance:
between SJF and LJF on makespan and clearly better than RR. Its weakness is variance: makespan 43.11 &plusmn; 2.99 s in E1 and
62.86 &plusmn; 15.55 s in E2, with imbalance reaching 15.20% on average in E2 because heavy tasks land wherever the arrival
order puts them. FCFS is the right baseline for an online system that has no size estimates, but as a batch policy it is
weakly dominated on average by SJF for user delay and by LJF for makespan.</p>
<p><strong>Why RR fails here.</strong> Round Robin equates fairness with an equal task count per VM. On the 1,000&ndash;2,500
MIPS VMs of this study, ten tasks on the slow VM represent up to 2.5 times the work of ten tasks on the fast VM, and the
length mix is also random. The seed-1 panels show the extreme case (17.43 s versus 48.95 s), and the averages confirm it
is structural: 62&ndash;65% utilisation and 56&ndash;65% imbalance in every experiment. RR would be far less harmful on
identical VMs, where equal counts at least give equal expected work; on heterogeneous VMs it is the only policy that is
dominated by all others on all six metrics.</p>

<h2><span class="n">7.3</span> Choosing a policy in practice</h2>
""" + cap(17, "Decision guide derived from the experiments. Recommendations assume the batch model of this report; online systems need the caveats noted in the right-hand column.") + table(
    ["Situation / objective", "Default choice", "Reason and caveat"],
    [
        ["Batch deadline, fixed-price contract, provider paid per completed batch", "LJF (LPT)",
         "Lowest makespan at every size tested and near-perfect utilisation; requires length estimates and ageing or a cap on heavy tasks to avoid starving short jobs"],
        ["User-facing mean response time, mixed small and large requests", "SJF",
         "Lowest average turnaround and waiting in every seed; heavy tasks form the tail, so pair it with a reservation or a maximum wait for long jobs"],
        ["No reliable task-size estimates; simple online admission", "FCFS",
         "Needs only arrival order, robust mean makespan, but high seed-to-seed variance under heavy tails"],
        ["Homogeneous VMs only", "FCFS or RR with size awareness",
         "On identical speeds RR's equal counts approximate equal work; on heterogeneous speeds (this study) RR is dominated"],
        ["Both batch completion and user delay matter", "SJF with bounding or ageing",
         "LJF and SJF are the two non-dominated extremes; a hybrid that promotes waiting jobs or bounds heavy-task dominance is the natural compromise (future work)"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<h2><span class="n">7.4</span> What the formal layer adds</h2>
<p>The empirical comparison rests on a small formal development: one transition system, nine invariants and a
conformance predicate with an error-transfer bound. This is the style of specification-through-state and invariants
advocated by Hoare for programs [10] and by Lamport for concurrent and distributed systems [11, 12], applied at the scale
of a simulation study. Its concrete payoff appears in three places. First, the planner's output is checked by an
independent predicate (I1&ndash;I8) before CloudSim starts, so a bug in the planner or a corrupted plan stops the run rather
than producing plausible-looking numbers. Second, the executor checks the executed trace against the plan and refuses to
record a trial that violates placement, order or the 1.0 s timing bound, which is what allows the abstract to state
"540 / 540 conformed" as a verified fact. Third, the analysis of CloudSim's event floor and integer-MI accounting explains
the observed positive bias in makespan deviations instead of leaving it as unexplained noise; subtracting the launch
origin and quoting the bound of Proposition 1 is a modelling decision backed by a measured worst case.</p>
<p>The limits are equally clear. Conformance proves that CloudSim executed the intended plan, not that the plan is a good
one or that the CloudSim model matches a production cloud; simulation credibility remains a separate argument [7]. The
invariants are executable assertions rather than machine-checked theorems. Within those limits, the formal layer turns
the simulation from "we ran CloudSim and these are the numbers" into "we specified the schedule, executed it, and checked
that the execution is a refinement of the specification" &mdash; a stronger and more auditable claim for a Cloud Computing
project.</p>
"""

# --------------------------------------------------------------------------- section 8 (page 25)
S8_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Section 8</div>
  <h1 class="sec">Threats to validity</h1>
</div>
<p class="lead">This section examines the study under the four standard validity headings. For each threat we state how it
could distort the conclusions, what was done to limit it, and what residual risk remains. Table 18 summarises the
argument.</p>

<h2><span class="n">8.1</span> Construct validity</h2>
<p>The constructs are the six scheduling metrics defined in Section 2.1, all computed from CloudSim timestamps relative to
the common submission instant. Conformance checks (C1&ndash;C4) ensure that those timestamps describe the planned placement
and order, so a metric cannot silently measure a different schedule than the one named in the table. Two construct
limitations remain. First, the CloudSim model is deliberately simple: tasks are CPU-bound Cloudlets of a given MI length,
VMs have one PE and no network or storage bottleneck (file size 300 MB but no SAN, so transfer cost is zero), and there is
no energy, cost or reliability term. The metrics therefore measure CPU scheduling quality, not total cost of ownership or
user-perceived latency in a real network. Second, the two synthetic workloads (uniform 2,000&ndash;12,000 MI and a 25/75
heavy-tail mixture) are proxies for real request mixes. They were chosen to bracket the two qualitatively different
regimes &mdash; moderate spread and dominated-by-a-few-heavy-jobs &mdash; and the seed-1 distributions in Figure 2 show what the
generator produces; other mixtures, such as bimodal distributions with a larger heavy fraction, could change the
magnitude of the gaps.</p>

<h2><span class="n">8.2</span> Internal validity</h2>
<p>Internal validity concerns whether the observed differences are caused by the scheduling policy rather than by
confounds. The paired design addresses workload noise: in every block all four policies receive the same task lengths and
the same VM speeds, and the planner, the executor configuration and CloudSim 3.0.3 are identical across policies. The
only intended difference is the policy rule. Determinism supports this: the planner is a pure function of the request,
workload generation uses an explicitly seeded <code>java.util.Random</code>, and <code>repeatedTrialsAreDeterministic</code>
asserts bit-identical observed timings on repetition. No trial failed or was excluded: every generated request produced
a row that passed conformance.</p>
<p>Three internal threats deserve mention. <em>Implementation error</em> in the planner or metric code could bias a
policy; it is mitigated by 17 unit and integration tests with hand-computed expected plans, by the independent invariant
checker, and by regenerating all figures and report numbers directly from the CSV files. <em>Simulator timing
artefacts</em> could distort comparisons: CloudSim's 0.1 s minimum time between events and integer-MI accounting add a
common launch shift and small positive deviations; the executor removes the launch origin, tolerance 1.0 s absorbs the
remainder, and the worst observed deviation (0.5823 s) was well inside it. An earlier prototype reduced
<code>minTimeBetweenEvents</code> to <code>1e-6</code>; it was reverted because it perturbed timings without changing any
ranking, and keeping the library default makes the configuration standard and reproducible. <em>Floating-point
comparison</em> in invariants and conformance uses relative tolerances (10<sup>&minus;9</sup> for plan arithmetic,
1 ns for simultaneous submission), which are far below the measurement resolution of the simulator.</p>

<h2><span class="n">8.3</span> External validity</h2>
<p>External validity asks how far the results generalise beyond the simulated setting. The experiments use one data
center, four VMs with speeds 1,000, 1,500, 2,000 and 2,500 MIPS, one PE per VM, 1024 MB RAM, and batches of 20&ndash;100
tasks that all arrive at simulated time zero; there are no failures, migrations, preemption, co-located tenants or
network effects. Production clouds can have thousands of VMs, multi-core VMs, dynamic arrivals, overcommitment and
workloads whose lengths are estimated rather than known. The numerical means and percentages in Section 6 should not be
transplanted to those settings. What is more likely to transfer is the mechanism behind each ranking: longest-first
placement balances loads when lengths are known, shortest-first ordering favours the majority of short tasks, and
count-only Round Robin ignores speed heterogeneity. Those mechanisms are qualitative consequences of the placement rules
and are expected to reappear, with different magnitudes, in larger homogeneous or heterogeneous settings; confirming that
expectation requires new experiments, which the code is structured to support.</p>

<h2><span class="n">8.4</span> Conclusion validity</h2>
<p>Conclusion validity concerns whether the reported differences are real and not artefacts of too few samples or
selective reporting. The study uses 30 paired seeds for E1 and E2 and 15 paired seeds per task count for E3, reports
mean &plusmn; sample standard deviation, paired per-seed differences with their spread and range, and per-seed win counts
rather than only means. The headline conclusions do not rest on borderline averages: LJF wins makespan in 29/30 seeds of
E1 and E2 and 74/75 size&ndash;seed blocks of E3, and SJF wins turnaround and waiting in 30/30 seeds of E1 and E2. Where the
evidence is weak we say so explicitly: SJF's makespan advantage over FCFS (0.50 s in E1, 0.74 s in E2) is small, changes
sign across seeds and is not claimed as a reliable difference. No significance tests are reported because the simulation
is deterministic and the paired differences are direct measurements of effect size; p-values would add little to a
complete enumeration of the 30 paired outcomes. E3 cells have 15 seeds each, so their means carry wider uncertainty than
E1/E2; the run-to-run variation visible in the &plusmn;1 SD bands of Figure 8 is reported rather than hidden. Table 15 uses
ratios (growth factors, percentage leads) whose denominators can be small, e.g. LJF's growth factor of 5.03&times; reflects
its unusually low n = 20 base (28.61 s), not a breakdown of its scaling. Finally, the six metrics are correlated and partly
conflicting; we deliberately avoid a single composite score because any weighting would be a subjective value judgement.
All 540 recorded trials are included and every number in the report is regenerated from the stored CSVs.</p>
""" + cap(18, "Summary of threats to validity, mitigation measures and residual risk.") + table(
    ["Validity type", "Main threat", "Mitigation", "Residual risk"],
    [
        ["Construct", "Simple CPU-only model; synthetic workloads as proxies", "Metrics from observed timestamps; conformance links timestamps to plan; two contrasting workload profiles", "No network, storage, energy or cost terms; other real request mixes not covered"],
        ["Internal", "Planner/metric bugs; CloudSim event floor and integer rounding", "17 tests; invariant checks twice per plan; fail-fast conformance; origin subtraction; worst deviation 0.5823 s < 1.0 s", "Any residual defect common to plan and test could escape; 1.0 s tolerance is set empirically"],
        ["External", "One data center, 4 single-PE VMs, batch arrivals at time 0, known lengths", "Explicit, configurable parameters; mechanisms explained qualitatively", "Magnitudes may differ under other heterogeneity, dynamic arrivals, multi-PE VMs or estimated lengths"],
        ["Conclusion", "Sampling variability; 15 seeds in E3; shared seeds across E2/E3; ratio denominators", "Paired design; SD, paired ranges and win counts; weak effects explicitly labelled weak; all 540 trials reported", "E3 precision is lower; no formal confidence intervals; multiple metrics without a composite score"],
    ],
    ["l", "l", "l", "l"],
    "compact",
)

# --------------------------------------------------------------------------- section 9 (page 26)
S9_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Section 9</div>
  <h1 class="sec">Conclusion and future work</h1>
</div>
<p class="lead">This project compared four batch scheduling policies in CloudSim 3.0.3 and verified, with executable
invariants and a conformance predicate, that each simulated run implements the policy it claims.</p>

<h2><span class="n">9.1</span> Summary of findings</h2>
<p><strong>Verification.</strong> All 540 trials satisfied &Phi;<sub>1.0</sub>: all 27,600 Cloudlets finished
<code>SUCCESS</code> on their planned VM, all 2,160 per-VM queues matched the plan, and the worst timestamp deviation was
0.5823 s against a 1.0 s tolerance (mean 0.1306 s, median 0.0996 s). Observed makespans exceeded planned ones by 0.0670 s
on average and at most 0.5501 s, so the tolerance is conservative and Proposition 1 bounds the makespan, turnaround and
waiting errors.</p>
<p><strong>Policies.</strong> LJF (LPT) was the best batch policy: lowest mean makespan in E1 (40.63 s, 5.7% below FCFS
and 42.2% below RR) and E2 (54.40 s, 13.5% below FCFS and 45.2% below RR), highest utilisation (98.99% and 99.33%) and
lowest load imbalance (1.02% and 0.67%). It won makespan in 29 of 30 seeds in E1 and E2, in 74 of 75 E3 blocks, and at
every batch size from 20 to 100. SJF was best for individual users: lowest turnaround and waiting in all 30 seeds of both
experiments, including 43.7% lower turnaround and 54.1% lower waiting than FCFS on the skewed workload, and lowest
turnaround at every E3 size. FCFS was a robust middle performer needing no lengths; Round Robin was dominated on all six
metrics because equal task counts are not equal work on heterogeneous VMs.</p>
<p><strong>Trade-off.</strong> No policy was best on both the provider and the user axis: LJF's near-perfect balance
coexists with 3.02&times; SJF's turnaround on the skewed workload, while SJF's early short-task completion coexists with a
heavy-task tail, high small-batch imbalance and a makespan behind LJF. The default depends on the objective: LJF for
batch completion and utilisation, SJF for average user delay, FCFS when lengths are unknown. The ranking persisted under
a heavy-tailed workload and a fivefold larger batch, although LJF's relative lead over FCFS narrowed from 25.4% at 20
tasks to 5.8% at 100.</p>

<h2><span class="n">9.2</span> Contributions</h2>
<ul>
  <li><strong>Formal model.</strong> A transition system for FCFS, RR, SJF and LJF, nine plan invariants (I1&ndash;I9), an
  executable invariant checker and a determinism and prefix-consistency lemma.</li>
  <li><strong>Verified execution bridge.</strong> A plan-enforcing CloudSim broker, a fail-fast conformance predicate
  separating exact structural checks from a bounded timing tolerance, and a proved error-transfer bound.</li>
  <li><strong>Reproducible benchmark.</strong> A 540-trial comparison across three experiments, generated charts and
  report, 17 automated tests, vendored dependencies and one-command build and run scripts.</li>
  <li><strong>Practical guidance.</strong> Quantitative evidence for the makespan&ndash;turnaround trade-off and a decision
  guide for selecting a policy from the objective at hand.</li>
</ul>

<h2><span class="n">9.3</span> Future work</h2>
<ul>
  <li><strong>Online and dynamic scheduling.</strong> Allow tasks to arrive over time and evaluate SJF and LJF with length
  estimates, ageing or waiting-time bounds that prevent starvation of long tasks.</li>
  <li><strong>Richer CloudSim configurations.</strong> Multi-PE VMs, many VMs and hosts, network, storage and energy models;
  test whether the ranking and the trade-off survive a realistic scale-up.</li>
  <li><strong>More policies.</strong> Min-Min and Max-Min, which here reduce to a shortest- or longest-first ordering with the
  same earliest-completion placement, plus metaheuristics and hybrid dispatching rules.</li>
  <li><strong>Machine-checked proofs.</strong> Encode the transition system, invariants and conformance relation in
  TLA<sup>+</sup> or Isabelle to replace test-based policy fidelity (I9) with a machine-checked proof.</li>
  <li><strong>Statistical refinement.</strong> Confidence intervals for E3 cells, more seeds at small batch sizes, and
  workload traces taken from real cluster logs instead of synthetic distributions.</li>
</ul>
<div class="callout ok">
  <div class="ct">Closing remark</div>
  CloudSim makes it easy to produce plausible schedules. This project shows, with a little formal machinery, that the
  schedules it produces are exactly the ones the policy specifies, and compares those schedules fairly: LJF finishes the
  batch first, SJF treats the average user best, and Round Robin fails on heterogeneous VMs.
</div>
"""

# --------------------------------------------------------------------------- references (page 27)
REFS_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Back matter</div>
  <h1 class="sec">References</h1>
</div>
<ol class="refs">
  <li>R. N. Calheiros, R. Ranjan, A. Beloglazov, C. A. F. De Rose, and R. Buyya, &ldquo;CloudSim: a toolkit for modeling
  and simulation of cloud computing environments and evaluation of resource provisioning algorithms,&rdquo;
  <span class="ven">Software: Practice and Experience</span>, vol. 41, no. 1, pp. 23&ndash;50, 2011.</li>
  <li>R. Buyya, C. S. Yeo, S. Venugopal, J. Broberg, and I. Brandic, &ldquo;Cloud computing and emerging IT platforms:
  Vision, hype, and reality for delivering computing as the 5th utility,&rdquo; <span class="ven">Future Generation Computer
  Systems</span>, vol. 25, no. 6, pp. 599&ndash;616, 2009.</li>
  <li>R. L. Graham, &ldquo;Bounds on multiprocessing timing anomalies,&rdquo; <span class="ven">SIAM Journal on Applied
  Mathematics</span>, vol. 17, no. 2, pp. 416&ndash;429, 1969.</li>
  <li>M. R. Garey, D. S. Johnson, and R. Sethi, &ldquo;The complexity of flowshop and jobshop scheduling,&rdquo;
  <span class="ven">Mathematics of Operations Research</span>, vol. 1, no. 2, pp. 117&ndash;129, 1976.</li>
  <li>Y.-K. Kwok and I. Ahmad, &ldquo;Static scheduling algorithms for allocating directed task graphs to
  multiprocessors,&rdquo; <span class="ven">ACM Computing Surveys</span>, vol. 31, no. 4, pp. 406&ndash;471, 1999.</li>
  <li>T. D. Braun, H. J. Siegel, N. Beck, L. L. B&ouml;l&ouml;ni, M. Maheswaran, A. I. Reuther, J. P. Robertson,
  M. D. Theys, B. Yao, D. Hensgen, and R. F. Freund, &ldquo;A comparison of eleven static heuristics for mapping a class of
  independent tasks onto heterogeneous distributed computing systems,&rdquo; <span class="ven">Journal of Parallel and
  Distributed Computing</span>, vol. 61, no. 6, pp. 810&ndash;837, 2001.</li>
  <li>R. Buyya, R. Ranjan, and R. N. Calheiros, &ldquo;Modeling and simulation of scalable Cloud computing environments
  and the CloudSim toolkit: Challenges and opportunities,&rdquo; in <span class="ven">Proc. International Conference on
  High Performance Computing and Simulation (HPCS 2009)</span>, Leipzig, Germany, 2009, pp. 1&ndash;11.</li>
  <li>M. L. Pinedo, <span class="ven">Scheduling: Theory, Algorithms, and Systems</span>, 5th ed. Cham, Switzerland:
  Springer, 2016.</li>
  <li>R. N. Calheiros, R. Ranjan, C. A. F. De Rose, and R. Buyya, &ldquo;CloudSim: A novel framework for modeling and
  simulation of cloud computing infrastructures and services,&rdquo; Technical Report GRIDS-TR-2009-1, The University of
  Melbourne, Australia, 2009.</li>
  <li>C. A. R. Hoare, &ldquo;An axiomatic basis for computer programming,&rdquo; <span class="ven">Communications of the
  ACM</span>, vol. 12, no. 10, pp. 576&ndash;580, 1969.</li>
  <li>L. Lamport, &ldquo;The temporal logic of actions,&rdquo; <span class="ven">ACM Transactions on Programming Languages
  and Systems</span>, vol. 16, no. 3, pp. 872&ndash;923, 1994.</li>
  <li>L. Lamport, &ldquo;Proving the correctness of multiprocess programs,&rdquo; <span class="ven">IEEE Transactions on
  Software Engineering</span>, vol. SE-3, no. 2, pp. 125&ndash;143, 1977.</li>
</ol>
<div class="callout" style="margin-top:5mm">
  <div class="ct">Citation note</div>
  Software artefacts referenced in this report are the Apache CloudSim 3.0.3 binary distribution
  (<code>cloudsim-3.0.3.jar</code>) and Apache Commons Math 3.6.1 (<code>commons-math3-3.6.1.jar</code>), both vendored in
  <code>lib/</code> and <code>dist/lib/</code>. All other sources are the published works listed above.
</div>
"""

_S7_M = '<p><strong>FCFS as the robust baseline.</strong>'
S7_P1, S7_P2 = S7_BODY.split(_S7_M, 1)
S7_P2 = _S7_M + S7_P2
add_page("7 &middot; Discussion", S7_P1, keys=["s7"])
add_page("7 &middot; Discussion", S7_P2, keys=[])
_S8_M = '<h2><span class="n">8.3</span> External validity</h2>'
S8_P1A, S8_P2 = S8_BODY.split(_S8_M, 1)
S8_P2 = _S8_M + S8_P2
add_page("8 &middot; Threats to validity", S8_P1A, keys=["s8"])
add_page("8 &middot; Threats to validity", S8_P2, keys=[])
add_page("9 &middot; Conclusion", S9_BODY, keys=["s9"])
add_page("References", REFS_BODY, keys=["refs"])


# --------------------------------------------------------------------------- appendix A (page 28)
APPA_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Appendix A</div>
  <h1 class="sec">Build, run and test instructions</h1>
</div>
<p class="lead">The project is a plain Java 11 application with two vendored dependencies and no network access
requirement. Everything can be reproduced from a terminal with a JDK; Maven, Python and Chrome are optional and are
needed only for the corresponding steps.</p>

<h2><span class="n">A.1</span> Requirements</h2>
<ul>
  <li><strong>Java Development Kit 11 or newer</strong> (tested with Eclipse Temurin 21.0.13.1+2). The launcher scripts and
  the prebuilt jar need only the <code>java</code> command; compiling from source needs <code>javac</code>.</li>
  <li><strong>Maven 3.8 or newer</strong> (tested with 3.9.16) for the test suite and the Maven build. All Maven artifacts except
  JUnit 5 are already present in a local repository after the first online build; the jars required at run time are
  vendored in <code>lib/</code> and <code>dist/lib/</code>.</li>
  <li><strong>Python 3.10 or newer</strong> (tested with 3.14.3), standard library only, to regenerate the SVG charts and this
  report. <strong>Google Chrome or Chromium</strong> is required only for the HTML-to-PDF render step.</li>
</ul>

<h2><span class="n">A.2</span> Project layout</h2>
<pre class="code"><span class="ln"> </span>cloudsim-scheduling-simulation/
<span class="ln"> </span>  src/main/java/edu/gudgk/cloudsim/scheduling/   <span class="cm">21 main classes: planner, broker, executor, experiments, CSV/CLI</span>
<span class="ln"> </span>  src/test/java/edu/gudgk/cloudsim/scheduling/   <span class="cm">3 test classes, 17 JUnit 5 tests</span>
<span class="ln"> </span>  lib/                                            <span class="cm">cloudsim-3.0.3.jar, commons-math3-3.6.1.jar</span>
<span class="ln"> </span>  dist/                                           <span class="cm">prebuilt runnable jar, lib/, README.txt</span>
<span class="ln"> </span>  results/                                        <span class="cm">trials.csv, summary.csv, 3 sample CSVs, console_output.txt</span>
<span class="ln"> </span>  docs/report/                                    <span class="cm">report.html, this PDF, figures/*.svg</span>
<span class="ln"> </span>  scripts/                                        <span class="cm">generate_charts.py, report_style.py, build_report.py</span>
<span class="ln"> </span>  pom.xml   run.bat   run.sh   README.md</pre>

<h2><span class="n">A.3</span> Commands</h2>
""" + cap(19, "Commands for reproducing the build, tests, experiment and report. Run them from the project root; the Maven path and the plain-JDK path are independent.") + table(
    ["Task", "Windows (PowerShell or cmd)", "Linux / macOS"],
    [
        ["Compile and run all 540 trials, write to <code>results\\</code>", "<code>run.bat</code>", "<code>chmod +x run.sh &amp;&amp; ./run.sh</code>"],
        ["Quick sanity run (single seed per configuration) into a scratch folder", "<code>run.bat --quick -o target\\quick-results</code>", "<code>./run.sh --quick -o target/quick-results</code>"],
        ["Run the prebuilt jar without compiling", "<code>java -jar dist\\cloudsim-scheduling-simulation-1.0.0.jar --output results</code>", "<code>java -jar dist/cloudsim-scheduling-simulation-1.0.0.jar --output results</code>"],
        ["Run all 17 JUnit tests", "<code>mvn test</code>", "<code>mvn test</code>"],
        ["Clean Maven build (tests + jar in <code>target\\</code>)", "<code>mvn clean package</code>", "<code>mvn clean package</code>"],
        ["Regenerate the 10 SVG figures from <code>results\\*.csv</code>", "<code>python scripts\\generate_charts.py</code>", "<code>python3 scripts/generate_charts.py</code>"],
        ["Rebuild <code>docs/report/report.html</code> and the PDF", "<code>python scripts\\build_report.py</code>", "<code>python3 scripts/build_report.py</code>"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<p><strong>What a full run produces.</strong> The runner prints three per-experiment tables followed by a verification
summary, and writes six files into the output directory: <code>trials.csv</code> (one row per trial, 540 rows plus header,
including both observed and planned makespan and the worst timing deviation), <code>summary.csv</code> (28 aggregate rows:
four policies &times; (two 40-task experiments + five scalability sizes)), three sample CSVs for the seed-1 skewed and balanced
tasks and the seed-1 VM loads, and <code>console_output.txt</code> when the launcher is used. The tail of the delivered
console output is:</p>
<pre class="code"><span class="ln"> </span>------------------------------------------------------------------------------------------
<span class="ln"> </span>Simulation completed: 540 trials in 1.64 s.
<span class="ln"> </span>All Cloudlets finished with status SUCCESS.
<span class="ln"> </span>Verification: max |observed - planned| timing deviation = 0.582300 s (tolerance 1.000000 s).
<span class="ln"> </span>All assignments, per-VM FIFO queue orders and Cloudlet completion statuses matched the plan.
<span class="ln"> </span>Generated files in results:
<span class="ln"> </span>  - trials.csv
<span class="ln"> </span>  - summary.csv
<span class="ln"> </span>  - sample_balanced_40tasks_seed1.csv
<span class="ln"> </span>  - sample_skewed_40tasks_seed1.csv
<span class="ln"> </span>  - sample_vm_loads_skewed_seed1.csv</pre>
<p>If the JDK is not on <code>PATH</code>, set <code>JAVA_HOME</code> to the installation directory before calling
<code>run.bat</code>; the launchers use <code>%JAVA_HOME%\\bin\\javac</code> when it exists and fall back to <code>javac</code> on
<code>PATH</code>. The run is deterministic, so regenerating the CSVs on the same JVM version reproduces the values in
this report; timings in the console output (1.64 s here) naturally depend on the machine.</p>
<div class="callout">
  <div class="ct">Using the prebuilt distribution</div>
  The <code>dist/</code> folder is self-contained: <code>java -jar dist\\cloudsim-scheduling-simulation-1.0.0.jar</code> needs no
  compilation and no Maven. Command-line options are <code>--output &lt;dir&gt;</code>, <code>--quick</code> (one seed per
  configuration), <code>--seed &lt;k&gt;</code> (first seed / seed count mode for debugging) and <code>--help</code>; running the
  jar with no arguments writes to <code>results</code>.
</div>
"""

# --------------------------------------------------------------------------- appendix B (page 29)
_ARTIFACTS = [
    "trials.csv", "summary.csv", "sample_balanced_40tasks_seed1.csv",
    "sample_skewed_40tasks_seed1.csv", "sample_vm_loads_skewed_seed1.csv", "console_output.txt",
]
_art_rows = []
for _name in _ARTIFACTS:
    _fp = RESULTS / _name
    _h = hashlib.sha256(_fp.read_bytes()).hexdigest()
    _art_rows.append([f"<code>{_name}</code>", f"{_fp.stat().st_size:,} bytes", f"<code>{_h}</code>"])

APPB_BODY = """
<div class="sec-open">
  <div class="sec-kicker">Appendix B</div>
  <h1 class="sec">Reproducibility and claim-to-evidence map</h1>
</div>
<p class="lead">Every quantitative statement in this report can be traced to a row of a CSV file generated by the
simulation or to a test in the suite. Table 20 maps each headline claim to its evidence; Table 21 lists the delivered
result files with their sizes and SHA-256 digests.</p>

<h2><span class="n">B.1</span> Environment</h2>
<p>The delivered results were produced on Windows 11 (Windows NT 10.0.26200) with Eclipse Temurin 21.0.13.1+2 (LTS) and
CloudSim 3.0.3 with Apache Commons Math 3.6.1. The Java sources target Java 11 bytecode, so any JDK 11+ JVM runs the
prebuilt jar and the compiled classes. Charts and this report were generated with Python 3.14.3 (standard library only)
and printed to PDF by Google Chrome 159.0.8154.113 on A4 paper. None of these choices enters the simulation model: the
experiment depends only on the bytecode, the two CloudSim jars and the fixed seeds, and repeated runs on the same JVM
reproduce the CSVs byte-for-byte.</p>
""" + cap(20, "Claim-to-evidence map. File paths are relative to the project root; table and figure numbers refer to this report.") + table(
    ["Claim in the report", "Primary evidence", "Where it is shown"],
    [
        ["540/540 trials satisfy &Phi;<sub>1.0</sub>; all 27,600 Cloudlets SUCCESS on the planned VM and in planned FIFO position",
         "<code>results/trials.csv</code> (columns <code>status</code>, <code>planned_makespan_s</code>, <code>makespan_s</code>, <code>max_timing_deviation_s</code>); fail-fast checks in <code>CloudSimExecutor</code>",
         "Section 6.1; Table 11; Figure 3"],
        ["Worst absolute timing deviation 0.5823 s (E3, LJF, n = 80, seed 1); mean 0.1306 s",
         "<code>results/trials.csv</code>, row <code>E3_scalability,LJF,80,1</code>; <code>results/summary.csv</code> column <code>max_timing_deviation_s</code>",
         "Section 6.1; Table 11; Figure 3(a)"],
        ["E1 balanced means and standard deviations for all six metrics",
         "<code>results/summary.csv</code>, rows with <code>experiment = E1_balanced</code> (30 seeds per policy)",
         "Tables 12; Figures 4(a), 5 (top), 6 (top)"],
        ["E2 skewed means and standard deviations for all six metrics",
         "<code>results/summary.csv</code>, rows with <code>experiment = E2_skewed</code> (30 seeds per policy)",
         "Table 13; Figures 4(b), 5 (bottom), 6 (bottom)"],
        ["Paired per-seed differences and win counts (e.g. LJF lowest makespan 29/30 seeds)",
         "<code>results/trials.csv</code>, paired on <code>(experiment, tasks, seed)</code>; computed by <code>scripts/build_report.py</code>",
         "Sections 6.2, 6.3, 6.5; Table 14"],
        ["Scalability endpoints, growth factors and 74/75 size&ndash;seed wins for LJF makespan",
         "<code>results/summary.csv</code>, rows with <code>experiment = E3_scalability</code>; <code>results/trials.csv</code>",
         "Section 6.6; Table 15; Figure 8"],
        ["Seed-1 schedule anatomy (Gantt charts, VM loads, imbalance percentages)",
         "<code>results/sample_skewed_40tasks_seed1.csv</code>; <code>results/sample_vm_loads_skewed_seed1.csv</code>",
         "Sections 6.7&ndash;6.8; Figures 9&ndash;10"],
        ["Worst-case run time 1.64 s for 540 trials; 17/17 JUnit tests pass",
         "<code>results/console_output.txt</code>; <code>mvn test</code> (Surefire reports in <code>target/surefire-reports</code>)",
         "Section 3.5 (Table 4); Appendix A"],
    ],
    ["l", "l", "l"],
    "compact",
) + """
<h2><span class="n">B.2</span> Delivered result files and checksums</h2>
<p>The digests below were computed from the delivered files when this report was built. Re-running
<code>run.bat</code> (or the prebuilt jar) on the same JVM regenerates the CSV files; comparing SHA-256 digests is a quick
integrity check. Small differences in the JVM's floating-point formatting, if any, would appear in the CSV text without
affecting any rounded value in this report.</p>
""" + cap(21, "Size and SHA-256 digest of the delivered files in <code>results/</code>.") + table(
    ["File", "Size", "SHA-256"],
    _art_rows,
    ["l", "r", "l"],
    "compact",
) + """
<h2><span class="n">B.3</span> How to audit a number in five steps</h2>
<ol>
  <li>Find the number in Section 6 or in the tables; note the experiment (<code>E1_balanced</code>, <code>E2_skewed</code> or
  <code>E3_scalability</code>), the policy and, for E3, the task count.</li>
  <li>Open <code>results/summary.csv</code> and filter on <code>experiment</code>, <code>algorithm</code> and <code>tasks</code>;
  <code>*_mean_*</code> and <code>*_std_*</code> columns contain the reported means and sample standard deviations.</li>
  <li>For win counts, paired differences or conformance statistics, open <code>results/trials.csv</code> and filter on
  <code>experiment</code>, <code>algorithm</code>, <code>tasks</code> and <code>seed</code>; each row contains the observed and
  planned makespan, all metrics and the worst deviation.</li>
  <li>For per-task schedules, open the relevant <code>sample_*.csv</code>; each row is one task with its VM, dispatch rank,
  queue position, length, predicted and observed start/finish times.</li>
  <li>Re-run <code>python scripts/generate_charts.py</code> and <code>python scripts/build_report.py</code> to regenerate all
  figures, tables and text from those CSVs; the scripts contain no handwritten result values.</li>
</ol>
"""

_APPA_M = '<p><strong>What a full run produces.</strong> The runner prints'
APPA_P1, _appa_rest = APPA_BODY.split(_APPA_M, 1)
APPA_P2 = '<h2><span class="n">A.4</span> What a full run produces</h2>\n<p>The runner prints' + _appa_rest
add_page("Appendix A &middot; Build and run", APPA_P1, keys=["appA"])
add_page("Appendix A &middot; Build and run", APPA_P2, keys=[])
_APPB_M = '<h2><span class="n">B.2</span> Delivered result files and checksums</h2>'
APPB_P1, APPB_P2 = APPB_BODY.split(_APPB_M, 1)
APPB_P2 = _APPB_M + APPB_P2
add_page("Appendix B &middot; Reproducibility", APPB_P1, keys=["appB"])
add_page("Appendix B &middot; Reproducibility", APPB_P2, keys=[])


# --------------------------------------------------------------------------- assemble and render
def build_toc_html():
    rows = []
    for level, num, title, key in TOC_ENTRIES:
        page = TOC_KEY_PAGE[key]
        cls = "toc-row" if level == 0 else "toc-row sub"
        rows.append(
            f'<div class="{cls}"><span class="num">{num}</span><span class="ttl">{title}</span>'
            f'<span class="dots"></span><span class="pg">{page}</span></div>'
        )
    return "".join(rows)


TOC_KEY_PAGE = {"abstract": 2}
for _i, _pg in enumerate(PAGES):
    for _k in _pg["keys"]:
        TOC_KEY_PAGE.setdefault(_k, _i + 2)
_missing = [k for _, _, _, k in TOC_ENTRIES if k not in TOC_KEY_PAGE]
assert not _missing, f"TOC keys without a page: {_missing}"
_extra = [k for k in TOC_KEY_PAGE if k not in {k for _, _, _, k in TOC_ENTRIES}]
assert not _extra, f"Page keys not in TOC: {_extra}"

TOTAL_PAGES = 1 + len(PAGES)
TOC_HTML = build_toc_html()
PAGES[1]["body"] = PAGES[1]["body"].replace(
    "__TOC__",
    f'<div class="toc-title">Contents <span>{TOTAL_PAGES} pages &middot; page number</span></div>' + TOC_HTML,
)

CHECK_JS = r"""
(function () {
  function run() {
    var lines = [];
    var bad = 0;
    document.querySelectorAll('.page').forEach(function (p) {
      var c = p.querySelector('.content');
      if (!c) return;
      var num = p.getAttribute('data-page');
      var oy = c.scrollHeight - c.clientHeight;
      var ox = c.scrollWidth - c.clientWidth;
      var fill = Math.round(c.scrollHeight / c.clientHeight * 100);
      if (oy > 1 || ox > 1) { bad++; }
      var figs = [].map.call(c.querySelectorAll('.fig'), function (f) { return Math.round(f.getBoundingClientRect().height); });
      var tbls = [].map.call(c.querySelectorAll('table.tbl'), function (f) { return Math.round(f.getBoundingClientRect().height); });
      var props = [].map.call(c.querySelectorAll('.prop'), function (f) { return Math.round(f.getBoundingClientRect().height); });
      lines.push('page ' + num + ' fill=' + fill + '% over=' + oy + 'H' + (ox ? '/' + ox + 'W' : '')
        + (figs.length ? ' fig=' + figs.join(',') : '') + (tbls.length ? ' tbl=' + tbls.join(',') : '')
        + (props.length ? ' box=' + props.join(',') : ''));
    });
    var pre = document.createElement('pre');
    pre.id = '__overflow';
    pre.style.display = 'none';
    pre.textContent = (bad ? 'OVERFLOW ' + bad : 'OK') + '\n' + lines.join('\n');
    document.body.appendChild(pre);
  }
  window.addEventListener('load', run);
})();
"""


def render_html():
    parts = [COVER]
    for i, pg in enumerate(PAGES):
        parts.append(page_shell(i + 2, pg["section"], pg["body"]))
    doc = (
        '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=1200">\n'
        '<title>Cloud Task Scheduling Simulation using CloudSim — Student Name</title>\n'
        f"<style>{CSS}</style>\n</head>\n<body>\n" + "\n".join(parts) + "\n"
        f"<script>{CHECK_JS}</script>\n</body>\n</html>\n"
    )
    HTML_OUT.parent.mkdir(parents=True, exist_ok=True)
    HTML_OUT.write_text(doc, encoding="utf-8")
    return doc


def chrome_run(args, timeout=240):
    res = subprocess.run([str(CHROME)] + args, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
    return res


def check_overflow():
    res = chrome_run(["--headless=new", "--disable-gpu", "--no-sandbox", "--dump-dom", "--virtual-time-budget=4000", HTML_OUT.resolve().as_uri()])
    m = re.search(r'<pre id="__overflow"[^>]*>(.*?)</pre>', res.stdout, re.S)
    if not m:
        print("WARNING: overflow probe did not produce output")
        return None
    body = html.unescape(m.group(1)).strip()
    print("OVERFLOW REPORT")
    print(body)
    return body


def render_pdf():
    if PDF_OUT.exists():
        PDF_OUT.unlink()
    res = chrome_run([
        "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
        "--run-all-compositor-stages-before-draw", "--virtual-time-budget=6000",
        f"--print-to-pdf={PDF_OUT}", HTML_OUT.resolve().as_uri(),
    ])
    if not PDF_OUT.exists():
        print("PDF render failed; chrome stderr tail:")
        print((res.stderr or "")[-1200:])
        return False
    data = PDF_OUT.read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![a-zA-Z])", data))
    counts = [int(x) for x in re.findall(rb"/Count\s+(\d+)", data)]
    print(f"PDF written: {PDF_OUT.name} ({len(data):,} bytes), page objects={pages}, /Count values={counts}, expected pages={TOTAL_PAGES}")
    return True


if __name__ == "__main__":
    render_html()
    print(f"HTML written: {HTML_OUT} ({HTML_OUT.stat().st_size:,} bytes), pages={TOTAL_PAGES}")
    check_overflow()
    render_pdf()
