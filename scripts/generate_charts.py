#!/usr/bin/env python3
"""Generate every figure of the report as a standalone SVG file.

The script uses only the Python standard library: charts are emitted directly
as SVG, and read their numbers from the CSV files in ``results/``. Run it from
the project root:

    python scripts/generate_charts.py

All figures are written to ``docs/report/figures/``.
"""
from __future__ import annotations

import csv
import html
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
OUT = ROOT / "docs" / "report" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

ORDER = ["FCFS", "RR", "SJF", "LJF"]
LABEL = {"FCFS": "FCFS", "RR": "Round Robin", "SJF": "SJF", "LJF": "LJF (LPT)"}
LINES = {
    "FCFS": ["FCFS"],
    "RR": ["Round", "Robin"],
    "SJF": ["SJF"],
    "LJF": ["LJF", "(LPT)"],
}
COLORS = {"FCFS": "#2563EB", "RR": "#DC2626", "SJF": "#059669", "LJF": "#7C3AED"}
NAVY = "#0F2A4A"
INK = "#1F2937"
MUTED = "#64748B"
AXIS = "#CBD5E1"
GRID = "#E2E8F0"
VM_COLORS = ["#2563EB", "#059669", "#D97706", "#7C3AED"]
FONT = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"


# --------------------------------------------------------------------------- helpers
def esc(text: object) -> str:
    return html.escape(str(text), quote=True)


def fmt_tick(value: float) -> str:
    if abs(value - round(value)) < 1e-9:
        return str(int(round(value)))
    if abs(value * 10 - round(value * 10)) < 1e-9:
        return f"{value:.1f}"
    return f"{value:g}"


def nice_scale(vmax: float, target: int = 5):
    """Return (top, ticks) for a linear axis that covers at least vmax."""
    if vmax <= 0:
        return 1.0, [0, 1]
    raw = vmax / target
    mag = 10 ** math.floor(math.log10(raw))
    step = mag
    for mult in (1, 2, 2.5, 5, 10):
        if raw <= mult * mag + 1e-12:
            step = mult * mag
            break
    top = math.ceil(vmax / step - 1e-9) * step
    count = int(round(top / step))
    ticks = [i * step for i in range(count + 1)]
    return top, ticks


class Canvas:
    def __init__(self, width: float, height: float):
        self.w = width
        self.h = height
        self.items: list[str] = []

    def add(self, raw: str) -> None:
        self.items.append(raw)

    def rect(self, x, y, w, h, fill, rx=0.0, stroke=None, sw=0.0, opacity=None, extra=""):
        attrs = [f'x="{x:.2f}"', f'y="{y:.2f}"', f'width="{max(w, 0):.2f}"', f'height="{max(h, 0):.2f}"',
                 f'fill="{fill}"']
        if rx:
            attrs.append(f'rx="{rx}"')
        if stroke:
            attrs.append(f'stroke="{stroke}" stroke-width="{sw}"')
        if opacity is not None:
            attrs.append(f'opacity="{opacity}"')
        if extra:
            attrs.append(extra)
        self.add("<rect " + " ".join(attrs) + "/>")

    def line(self, x1, y1, x2, y2, stroke, sw=1.0, dash=None, opacity=None, extra=""):
        attrs = [f'x1="{x1:.2f}"', f'y1="{y1:.2f}"', f'x2="{x2:.2f}"', f'y2="{y2:.2f}"',
                 f'stroke="{stroke}" stroke-width="{sw}"']
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        if opacity is not None:
            attrs.append(f'opacity="{opacity}"')
        if extra:
            attrs.append(extra)
        self.add("<line " + " ".join(attrs) + "/>")

    def path(self, d, fill="none", stroke=None, sw=1.0, dash=None, opacity=None, linejoin=None):
        attrs = [f'd="{d}"', f'fill="{fill}"']
        if stroke:
            attrs.append(f'stroke="{stroke}" stroke-width="{sw}"')
        if dash:
            attrs.append(f'stroke-dasharray="{dash}"')
        if opacity is not None:
            attrs.append(f'opacity="{opacity}"')
        if linejoin:
            attrs.append(f'stroke-linejoin="{linejoin}"')
        self.add("<path " + " ".join(attrs) + "/>")

    def circle(self, cx, cy, r, fill, stroke=None, sw=0.0):
        attrs = [f'cx="{cx:.2f}"', f'cy="{cy:.2f}"', f'r="{r:.2f}"', f'fill="{fill}"']
        if stroke:
            attrs.append(f'stroke="{stroke}" stroke-width="{sw}"')
        self.add("<circle " + " ".join(attrs) + "/>")

    def text(self, x, y, content, size=11.5, fill=INK, weight="400", anchor="start",
             italic=False, opacity=None, extra=""):
        attrs = [f'x="{x:.2f}"', f'y="{y:.2f}"', f'font-size="{size}"', f'fill="{fill}"',
                 f'font-weight="{weight}"', f'text-anchor="{anchor}"']
        if italic:
            attrs.append('font-style="italic"')
        if opacity is not None:
            attrs.append(f'opacity="{opacity}"')
        if extra:
            attrs.append(extra)
        self.add("<text " + " ".join(attrs) + ">" + esc(content) + "</text>")

    def lines(self, x, y, lines, size=11.5, fill=INK, weight="400", anchor="start", leading=13.0):
        for i, line in enumerate(lines):
            self.text(x, y + i * leading, line, size=size, fill=fill, weight=weight, anchor=anchor)

    def render(self) -> str:
        head = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:.0f} {self.h:.0f}" '
                f'width="{self.w:.0f}" height="{self.h:.0f}" font-family="{FONT}" '
                f'role="img">')
        return head + "\n" + "\n".join(self.items) + "\n</svg>\n"

    def save(self, name: str) -> None:
        (OUT / name).write_text(self.render(), encoding="utf-8")


def arrow(c: Canvas, x1, y1, x2, y2, color="#334155", sw=1.7, dash=None, head=7.0):
    """Straight arrow with a small filled triangular head."""
    angle = math.atan2(y2 - y1, x2 - x1)
    bx = x2 - head * math.cos(angle)
    by = y2 - head * math.sin(angle)
    c.line(x1, y1, bx, by, color, sw, dash)
    left = (x2 - head * math.cos(angle) + head * 0.48 * math.sin(angle),
            y2 - head * math.sin(angle) - head * 0.48 * math.cos(angle))
    right = (x2 - head * math.cos(angle) - head * 0.48 * math.sin(angle),
             y2 - head * math.sin(angle) + head * 0.48 * math.cos(angle))
    c.path(f"M {x2:.2f} {y2:.2f} L {left[0]:.2f} {left[1]:.2f} L {right[0]:.2f} {right[1]:.2f} Z",
           fill=color)


# --------------------------------------------------------------------------- data
def load_summary():
    rows = list(csv.DictReader((RESULTS / "summary.csv").open(encoding="utf-8")))
    data = {}
    meta = {"experiment", "scenario", "algorithm", "tasks", "vms", "trials"}
    for r in rows:
        key = (r["experiment"], r["algorithm"], int(r["tasks"]))
        data[key] = {k: (v if k in meta else float(v)) for k, v in r.items()}
    return data


def load_trials():
    return list(csv.DictReader((RESULTS / "trials.csv").open(encoding="utf-8")))


def load_csv(name):
    return list(csv.DictReader((RESULTS / name).open(encoding="utf-8")))


def get_row(summary, exp, alg, tasks=40):
    return summary[(exp, alg, tasks)]


# --------------------------------------------------------------------------- panel primitives
def y_axis(c: Canvas, x0, y0, w, h, ylim, ticks, ylabel=None, tick_size=11.2, unit=""):
    base = y0 + h
    for t in ticks:
        y = base - (t / ylim) * h
        c.line(x0, y, x0 + w, y, GRID, 1.0)
        c.text(x0 - 8, y + 3.8, fmt_tick(t), size=tick_size, fill=MUTED, anchor="end")
    c.line(x0, base, x0 + w, base, AXIS, 1.3)
    c.line(x0, y0, x0, base, AXIS, 1.3)
    if ylabel:
        c.text(x0 - 42, y0 + h / 2, ylabel, size=12.0, fill=MUTED, anchor="middle",
               extra=f'transform="rotate(-90 {x0 - 42:.2f} {y0 + h / 2:.2f})"')


def x_labels(c: Canvas, x0, y0, w, h, lines, tick_size=11.4, leading=12.4):
    base = y0 + h
    slot = w / len(lines)
    for i, label_lines in enumerate(lines):
        cx = x0 + slot * (i + 0.5)
        for j, line in enumerate(label_lines):
            c.text(cx, base + 17 + j * leading, line, size=tick_size, fill="#334155", anchor="middle")


def bar_panel(c: Canvas, x0, y0, w, h, means, stds, colors, xlines, title,
              ylabel=None, ylim=None, ticks=None, fmt="{:.2f}", subtitle=None,
              title_size=13.4, tick_size=11.2, value_size=11.2):
    base = y0 + h
    top_data = max(m + s for m, s in zip(means, stds))
    if ylim is None or ticks is None:
        auto_top, auto_ticks = nice_scale(top_data * 1.13, target=5)
        ylim = ylim if ylim is not None else auto_top
        ticks = ticks if ticks is not None else auto_ticks
    y_axis(c, x0, y0, w, h, ylim, ticks, ylabel, tick_size)
    slot = w / len(means)
    barw = slot * 0.56
    for i, (m, s, color) in enumerate(zip(means, stds, colors)):
        cx = x0 + slot * (i + 0.5)
        y_mean = base - (m / ylim) * h
        c.rect(cx - barw / 2, y_mean, barw, base - y_mean, color, rx=2.4)
        y_hi = base - ((m + s) / ylim) * h
        y_lo = base - (max(0.0, m - s) / ylim) * h
        c.line(cx, y_hi, cx, y_lo, "#475569", 1.35)
        c.line(cx - 4.2, y_hi, cx + 4.2, y_hi, "#475569", 1.35)
        c.line(cx - 4.2, y_lo, cx + 4.2, y_lo, "#475569", 1.35)
        c.text(cx, y_hi - 6.0, fmt.format(m), size=value_size, fill=INK, weight="700", anchor="middle")
    x_labels(c, x0, y0, w, h, xlines, tick_size=tick_size)
    c.text(x0, y0 - 12, title, size=title_size, fill=NAVY, weight="700")
    if subtitle:
        c.text(x0 + w, y0 - 12, subtitle, size=10.6, fill=MUTED, anchor="end")


# --------------------------------------------------------------------------- 1. workloads
def fig_workloads():
    bal = [int(r["length_mi"]) for r in load_csv("sample_balanced_40tasks_seed1.csv") if r["algorithm"] == "FCFS"]
    skw = [int(r["length_mi"]) for r in load_csv("sample_skewed_40tasks_seed1.csv") if r["algorithm"] == "FCFS"]
    heavy = sum(1 for v in skw if v >= 20000)
    short = len(skw) - heavy
    c = Canvas(720, 286)
    panels = [
        (56, bal, "#3B82F6", "(a) Balanced workload (seed 1)", "40 tasks · uniform 2,000–12,000 MI"),
        (400, skw, "#F97316", "(b) Skewed workload (seed 1)", f"{short} short + {heavy} heavy tasks"),
    ]
    w, h, y0 = 286, 166, 66
    counts_all = []
    hist = []
    bins = list(range(0, 42001, 1000))
    for _, data, _, _, _ in panels:
        cnt = [0] * (len(bins) - 1)
        for v in data:
            idx = min(len(cnt) - 1, v // 1000)
            cnt[idx] += 1
        hist.append(cnt)
    ymax = max(max(cnt) for cnt in hist)
    ylim, ticks = nice_scale(ymax * 1.1, target=4)
    for (x0, data, color, title, sub), cnt in zip(panels, hist):
        base = y0 + h
        c.text(x0, 24, title, size=13.4, fill=NAVY, weight="700")
        c.text(x0, 41, sub, size=10.8, fill=MUTED)
        for t in ticks:
            y = base - (t / ylim) * h
            c.line(x0, y, x0 + w, y, GRID, 1.0)
            c.text(x0 - 8, y + 3.8, fmt_tick(t), size=11.2, fill=MUTED, anchor="end")
        c.line(x0, base, x0 + w, base, AXIS, 1.3)
        c.line(x0, y0, x0, base, AXIS, 1.3)
        c.text(x0 - 38, y0 + h / 2, "Tasks per 1,000 MI bin", size=12.0, fill=MUTED, anchor="middle",
               extra=f'transform="rotate(-90 {x0 - 38:.2f} {y0 + h / 2:.2f})"')
        step = 42000 / len(cnt)
        for i, v in enumerate(cnt):
            if v == 0:
                continue
            bx = x0 + (i * step / 42000) * w
            bw = (step / 42000) * w
            bh = (v / ylim) * h
            c.rect(bx + 0.6, base - bh, bw - 1.2, bh, color, rx=1.2)
        for t in range(0, 40001, 10000):
            tx = x0 + (t / 42000) * w
            c.line(tx, base, tx, base + 4, AXIS, 1.1)
            c.text(tx, base + 18, f"{t // 1000:,}k" if t else "0", size=11.2, fill="#334155", anchor="middle")
        c.text(x0 + w / 2, base + 36, "Task length (MI)", size=11.8, fill=MUTED, anchor="middle")
    c.save("fig_workloads.svg")


# --------------------------------------------------------------------------- 2. makespan
def fig_makespan(summary):
    c = Canvas(720, 316)
    panels = [
        ("E1_balanced", "(a) Balanced workload (E1)", "Makespan (s) — lower is better", (58, 60, 280, 182)),
        ("E2_skewed", "(b) Skewed workload (E2)", None, (404, 60, 280, 182)),
    ]
    for exp, title, ylabel, (x0, y0, w, h) in panels:
        means = [get_row(summary, exp, a)["makespan_mean_s"] for a in ORDER]
        stds = [get_row(summary, exp, a)["makespan_std_s"] for a in ORDER]
        top, ticks = nice_scale(max(m + s for m, s in zip(means, stds)) * 1.15, target=5)
        bar_panel(c, x0, y0, w, h, means, stds, [COLORS[a] for a in ORDER],
                  [LINES[a] for a in ORDER], title, ylabel=ylabel, ylim=top, ticks=ticks,
                  subtitle="mean ± 1 SD, 30 seeds")
    c.save("fig_makespan.svg")


# --------------------------------------------------------------------------- 3. turnaround & waiting
def fig_turnaround_waiting(summary):
    c = Canvas(720, 486)
    specs = [
        ("E1_balanced", "turnaround", "(a) Balanced — average turnaround", "Seconds", (60, 56, 274, 136)),
        ("E1_balanced", "waiting", "(b) Balanced — average waiting", None, (406, 56, 274, 136)),
        ("E2_skewed", "turnaround", "(c) Skewed — average turnaround", "Seconds", (60, 276, 274, 136)),
        ("E2_skewed", "waiting", "(d) Skewed — average waiting", None, (406, 276, 274, 136)),
    ]
    for exp, metric, title, ylabel, (x0, y0, w, h) in specs:
        means = [get_row(summary, exp, a)[metric + "_mean_s"] for a in ORDER]
        stds = [get_row(summary, exp, a)[metric + "_std_s"] for a in ORDER]
        top, ticks = nice_scale(max(m + s for m, s in zip(means, stds)) * 1.15, target=5)
        bar_panel(c, x0, y0, w, h, means, stds, [COLORS[a] for a in ORDER],
                  [LINES[a] for a in ORDER], title, ylabel=ylabel, ylim=top, ticks=ticks)
    c.save("fig_turnaround_waiting.svg")


# --------------------------------------------------------------------------- 4. efficiency
def fig_efficiency(summary):
    c = Canvas(720, 486)
    specs = [
        ("E1_balanced", "utilization", "(a) Balanced — utilization", "Percent (%) — higher is better", (60, 56, 274, 136)),
        ("E1_balanced", "load_imbalance", "(b) Balanced — load imbalance", None, (406, 56, 274, 136)),
        ("E2_skewed", "utilization", "(c) Skewed — utilization", "Percent (%) — higher is better", (60, 276, 274, 136)),
        ("E2_skewed", "load_imbalance", "(d) Skewed — load imbalance", None, (406, 276, 274, 136)),
    ]
    for exp, metric, title, ylabel, (x0, y0, w, h) in specs:
        if metric == "utilization":
            means = [get_row(summary, exp, a)["utilization_mean_pct"] for a in ORDER]
            stds = [get_row(summary, exp, a)["utilization_std_pct"] for a in ORDER]
            top, ticks = 120.0, [0, 20, 40, 60, 80, 100]
            fmt = "{:.1f}"
        else:
            means = [get_row(summary, exp, a)["load_imbalance_mean_pct"] for a in ORDER]
            stds = [get_row(summary, exp, a)["load_imbalance_std_pct"] for a in ORDER]
            top, ticks = nice_scale(max(m + s for m, s in zip(means, stds)) * 1.16, target=5)
            fmt = "{:.1f}"
        bar_panel(c, x0, y0, w, h, means, stds, [COLORS[a] for a in ORDER],
                  [LINES[a] for a in ORDER], title, ylabel=ylabel, ylim=top, ticks=ticks, fmt=fmt)
    c.save("fig_efficiency.svg")


# --------------------------------------------------------------------------- 5. scalability
def fig_scalability(summary):
    sizes = [20, 40, 60, 80, 100]
    c = Canvas(720, 486)
    markers = {"FCFS": "o", "RR": "s", "SJF": "^", "LJF": "D"}
    panels = [
        ("makespan", "(a) Makespan vs. number of tasks", "Time (s)",
         (64, 54, 592, 148), [676, 680, 684, 688]),
        ("turnaround", "(b) Average turnaround vs. number of tasks", "Time (s)",
         (64, 280, 592, 148), None),
    ]
    for idx, (metric, title, ylabel, (x0, y0, w, h), _) in enumerate(panels):
        base = y0 + h
        series = {}
        for a in ORDER:
            key = "makespan" if metric == "makespan" else "turnaround"
            ms = [get_row(summary, "E3_scalability", a, n)[key + "_mean_s"] for n in sizes]
            ss = [get_row(summary, "E3_scalability", a, n)[key + "_std_s"] for n in sizes]
            series[a] = (ms, ss)
        vmax = max(m + s for ms, ss in series.values() for m, s in zip(ms, ss))
        top, ticks = nice_scale(vmax * 1.08, target=5)
        y_axis(c, x0, y0, w, h, top, ticks, ylabel, tick_size=11.2)
        c.text(x0, y0 - 12, title, size=13.4, fill=NAVY, weight="700")

        def xmap(n):
            return x0 + (n - 16) / (108 - 16) * w

        def ymap(v):
            return base - (v / top) * h

        for n in sizes:
            c.line(xmap(n), y0, xmap(n), base, "#F1F5F9", 1.0)
        for a in ORDER:
            ms, ss = series[a]
            col = COLORS[a]
            upper = " ".join(f"{xmap(n):.2f},{ymap(m + s):.2f}" for n, m, s in zip(sizes, ms, ss))
            lower = " ".join(f"{xmap(n):.2f},{ymap(max(0.0, m - s)):.2f}"
                             for n, m, s in reversed(list(zip(sizes, ms, ss))))
            c.path(f"M {upper} L {lower} Z", fill=col, opacity=0.10)
            pts = " ".join(f"{xmap(n):.2f},{ymap(m):.2f}" for n, m in zip(sizes, ms))
            c.path(f"M {pts}", fill="none", stroke=col, sw=2.1, linejoin="round")
            for n, m in zip(sizes, ms):
                cx, cy = xmap(n), ymap(m)
                if markers[a] == "o":
                    c.circle(cx, cy, 3.6, "#FFFFFF", stroke=col, sw=2.0)
                elif markers[a] == "s":
                    c.rect(cx - 3.4, cy - 3.4, 6.8, 6.8, col, rx=0.8)
                elif markers[a] == "^":
                    c.path(f"M {cx:.2f} {cy - 4.2:.2f} L {cx + 4.0:.2f} {cy + 3.2:.2f} "
                           f"L {cx - 4.0:.2f} {cy + 3.2:.2f} Z", fill=col)
                else:
                    c.path(f"M {cx:.2f} {cy - 4.4:.2f} L {cx + 4.4:.2f} {cy:.2f} "
                           f"L {cx:.2f} {cy + 4.4:.2f} L {cx - 4.4:.2f} {cy:.2f} Z", fill=col)
        for t in sizes:
            c.text(xmap(t), base + 18, str(t), size=11.4, fill="#334155", anchor="middle")
        c.text(x0 + w / 2, base + 37, "Number of tasks", size=11.8, fill=MUTED, anchor="middle")
        # direct end labels
        if metric == "makespan":
            # RR above its end point, LJF below, FCFS and SJF merged in a small callout
            ms, _ = series["RR"]
            c.text(xmap(100) + 10, ymap(ms[-1]) + 4, f"{ms[-1]:.1f}", size=11.4, fill=COLORS["RR"], weight="700")
            ms, _ = series["LJF"]
            c.text(xmap(100) + 10, ymap(ms[-1]) + 4, f"{ms[-1]:.1f}", size=11.4, fill=COLORS["LJF"], weight="700")
            f_ms, _ = series["FCFS"]
            s_ms, _ = series["SJF"]
            ymid = (ymap(f_ms[-1]) + ymap(s_ms[-1])) / 2
            c.line(xmap(100) + 8, ymid + 0.2, xmap(100) + 8, ymid - 24, "#94A3B8", 0.9)
            c.line(xmap(100) + 8, ymid + 0.2, xmap(100) + 8, ymid + 22, "#94A3B8", 0.9)
            c.text(xmap(100) + 12, ymid - 27, f"FCFS {f_ms[-1]:.1f}", size=10.6, fill=COLORS["FCFS"], weight="700")
            c.text(xmap(100) + 12, ymid + 31, f"SJF {s_ms[-1]:.1f}", size=10.6, fill=COLORS["SJF"], weight="700")
            # legend
            lx = x0 + 14
            ly = y0 + 18
            for i, a in enumerate(ORDER):
                col = i % 2
                row = i // 2
                xx = lx + col * 104
                yy = ly + row * 20
                c.line(xx, yy, xx + 22, yy, COLORS[a], 2.1)
                if markers[a] == "o":
                    c.circle(xx + 11, yy, 3.2, "#FFFFFF", stroke=COLORS[a], sw=1.9)
                elif markers[a] == "s":
                    c.rect(xx + 7.6, yy - 3.2, 6.4, 6.4, COLORS[a])
                elif markers[a] == "^":
                    c.path(f"M {xx + 11:.2f} {yy - 4:.2f} L {xx + 15:.2f} {yy + 2.9:.2f} "
                           f"L {xx + 7:.2f} {yy + 2.9:.2f} Z", fill=COLORS[a])
                else:
                    c.path(f"M {xx + 11:.2f} {yy - 4.2:.2f} L {xx + 15:.2f} {yy:.2f} "
                           f"L {xx + 11:.2f} {yy + 4.2:.2f} L {xx + 7:.2f} {yy:.2f} Z", fill=COLORS[a])
                c.text(xx + 29, yy + 4, LABEL[a], size=11.0, fill=INK)
        else:
            offsets = {"RR": 4, "LJF": 4, "FCFS": 4, "SJF": 4}
            for a in ORDER:
                ms, _ = series[a]
                c.text(xmap(100) + 10, ymap(ms[-1]) + offsets[a], f"{ms[-1]:.1f}", size=11.4,
                       fill=COLORS[a], weight="700")
    c.save("fig_scalability.svg")


# --------------------------------------------------------------------------- 6. trade-off scatter
def fig_tradeoff(summary):
    c = Canvas(660, 420)
    x0, y0, w, h = 62, 52, 548, 302
    base = y0 + h
    xmin, xmax = 8.0, 54.0
    ymin, ymax = 33.0, 110.0

    def xm(v):
        return x0 + (v - xmin) / (xmax - xmin) * w

    def ym(v):
        return base - (v - ymin) / (ymax - ymin) * h

    c.text(x0, 26, "Trade-off between makespan and average turnaround", size=14.0, fill=NAVY, weight="700")
    for t in range(10, 51, 10):
        c.line(xm(t), y0, xm(t), base, GRID, 1.0)
        c.text(xm(t), base + 18, str(t), size=11.2, fill=MUTED, anchor="middle")
    for t in range(40, 111, 10):
        c.line(x0, ym(t), x0 + w, ym(t), GRID, 1.0)
        c.text(x0 - 8, ym(t) + 3.8, str(t), size=11.2, fill=MUTED, anchor="end")
    c.line(x0, base, x0 + w, base, AXIS, 1.3)
    c.line(x0, y0, x0, base, AXIS, 1.3)
    c.text(x0 + w / 2, base + 39, "Average turnaround (s) — lower is better (←)", size=12.0, fill=MUTED, anchor="middle")
    c.text(x0 - 42, y0 + h / 2, "Makespan (s) — lower is better (↓)", size=12.0, fill=MUTED, anchor="middle",
           extra=f'transform="rotate(-90 {x0 - 42:.2f} {y0 + h / 2:.2f})"')

    p1 = {a: (get_row(summary, "E1_balanced", a)["turnaround_mean_s"],
              get_row(summary, "E1_balanced", a)["makespan_mean_s"]) for a in ORDER}
    p2 = {a: (get_row(summary, "E2_skewed", a)["turnaround_mean_s"],
              get_row(summary, "E2_skewed", a)["makespan_mean_s"]) for a in ORDER}

    # arrows from balanced to skewed
    for a in ORDER:
        x1, y1 = xm(p1[a][0]), ym(p1[a][1])
        x2, y2 = xm(p2[a][0]), ym(p2[a][1])
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1:
            continue
        ux, uy = dx / dist, dy / dist
        arrow(c, x1 + ux * 8, y1 + uy * 8, x2 - ux * 9, y2 - uy * 9, color="#94A3B8", sw=1.2, head=6.0)

    # balanced points: hollow circles
    for a in ORDER:
        cx, cy = xm(p1[a][0]), ym(p1[a][1])
        c.circle(cx, cy, 5.4, "#FFFFFF", stroke=COLORS[a], sw=2.0)
    # skewed points: filled squares
    for a in ORDER:
        cx, cy = xm(p2[a][0]), ym(p2[a][1])
        c.rect(cx - 5.6, cy - 5.6, 11.2, 11.2, COLORS[a], rx=1.2, stroke="#FFFFFF", sw=0.8)

    # labels near E1
    labels_e1 = {
        "SJF": (xm(p1["SJF"][0]) - 8, ym(p1["SJF"][1]) + 18, "end"),
        "FCFS": (xm(p1["FCFS"][0]) + 2, ym(p1["FCFS"][1]) - 11, "start"),
        "LJF": (xm(p1["LJF"][0]) + 8, ym(p1["LJF"][1]) + 18, "start"),
        "RR": (xm(p1["RR"][0]) + 10, ym(p1["RR"][1]) + 3, "start"),
    }
    for a, (lx, ly, anch) in labels_e1.items():
        c.text(lx, ly, LABEL[a], size=10.3, fill=COLORS[a], weight="700", anchor=anch)

    # labels near E2
    labels_e2 = {
        "SJF": (xm(p2["SJF"][0]) - 10, ym(p2["SJF"][1]) - 8, "end"),
        "FCFS": (xm(p2["FCFS"][0]) + 9, ym(p2["FCFS"][1]) + 17, "start"),
        "LJF": (xm(p2["LJF"][0]), ym(p2["LJF"][1]) - 12, "middle"),
        "RR": (xm(p2["RR"][0]) + 11, ym(p2["RR"][1]) - 3, "start"),
    }
    for a, (lx, ly, anch) in labels_e2.items():
        c.text(lx, ly, f"{LABEL[a]}", size=11.6, fill=COLORS[a], weight="700", anchor=anch)

    # legend (top-left, where the plot is empty)
    lx = x0 + 12
    ly = y0 + 10
    c.rect(lx, ly, 204, 45, "#FFFFFF", rx=6, stroke="#CBD5E1", sw=1.0, opacity=0.96)
    c.circle(lx + 16, ly + 14.5, 4.6, "#FFFFFF", stroke="#475569", sw=1.6)
    c.text(lx + 28, ly + 18.5, "Balanced workload (E1)", size=10.8, fill=INK)
    c.rect(lx + 106.4, ly + 28.9, 9.2, 9.2, "#475569", rx=1.0)
    c.text(lx + 123, ly + 37.5, "Skewed workload (E2)", size=10.8, fill=INK)
    c.save("fig_tradeoff.svg")


# --------------------------------------------------------------------------- 7. Gantt
def fig_gantt():
    rows = load_csv("sample_skewed_40tasks_seed1.csv")
    by_alg = {a: [r for r in rows if r["algorithm"] == a] for a in ORDER}
    stats = {}
    for a, tasks in by_alg.items():
        sub = float(tasks[0]["submission_time_s"])
        mk = max(float(t["finish_time_s"]) for t in tasks) - sub
        loads = [0.0] * 4
        for t in tasks:
            loads[int(t["vm_id"])] += float(t["execution_time_s"])
        mean = sum(loads) / 4
        stats[a] = (mk, (max(loads) - mean) / mean * 100.0)
    xmax = max(v[0] for v in stats.values()) * 1.04
    c = Canvas(720, 514)
    lefts = [64, 408]
    row_tops = [52, 284]
    pw, row_h, band_h = 278, 36, 21
    panel_title_y = [22, 254]
    for idx, a in enumerate(ORDER):
        col, row = idx % 2, idx // 2
        x0 = lefts[col]
        top = row_tops[row]
        base = top + 4 * row_h
        letter = "abcd"[idx]
        mk, imb = stats[a]
        c.text(x0, panel_title_y[row], f"({letter}) {LABEL[a]} — {mk:.1f} s, imbalance {imb:.1f}%",
               size=11.8, fill=NAVY, weight="700")
        for v in range(4):
            yc = top + v * row_h + row_h / 2
            c.line(x0, yc - band_h / 2 - 3, x0 + pw, yc - band_h / 2 - 3, "#F1F5F9", 0.8)
            c.text(x0 - 8, yc + 3.5, f"VM {v} ({int(1000 + 500 * v)})", size=10.6, fill="#334155", anchor="end")
        for t in range(0, int(xmax) + 1, 10):
            tx = x0 + (t / xmax) * pw
            c.line(tx, base, tx, base + 4, AXIS, 1.0)
            c.text(tx, base + 17, str(t), size=10.8, fill=MUTED, anchor="middle")
        c.line(x0, base, x0 + pw, base, AXIS, 1.2)
        for t in by_alg[a]:
            vm = int(t["vm_id"])
            start = float(t["start_time_s"]) - float(t["submission_time_s"])
            dur = float(t["execution_time_s"])
            heavy = int(t["length_mi"]) >= 20000
            yc = top + vm * row_h + row_h / 2
            bx = x0 + (start / xmax) * pw
            bw = max(1.0, (dur / xmax) * pw)
            c.rect(bx, yc - band_h / 2, bw, band_h, "#F97316" if heavy else "#38BDF8",
                   rx=1.6, stroke="#FFFFFF", sw=0.55)
        if row == 1:
            c.text(x0 + pw / 2, base + 34, "Time since submission (s)", size=11.4, fill=MUTED, anchor="middle")
    # legend
    ly = 496
    handles = [("#38BDF8", "Short task (1,000–5,000 MI)"), ("#F97316", "Heavy task (20,000–40,000 MI)")]
    total_w = 240 + 250
    sx = (720 - total_w) / 2
    for i, (color, text) in enumerate(handles):
        hx = sx + i * 244
        c.rect(hx, ly - 9, 14, 11, color, rx=2.0)
        c.text(hx + 20, ly, text, size=11.0, fill=INK)
    c.save("fig_gantt.svg")


# --------------------------------------------------------------------------- 8. VM loads
def fig_vm_loads():
    rows = load_csv("sample_vm_loads_skewed_seed1.csv")
    by_alg = {a: [r for r in rows if r["algorithm"] == a] for a in ORDER}
    c = Canvas(720, 452)
    specs = []
    for i, a in enumerate(ORDER):
        col, row = i % 2, i // 2
        specs.append((a, 62 + col * 344, 54 + row * 204, "abcd"[i]))
    ylim, ticks = 56.0, [0, 10, 20, 30, 40, 50]
    for a, x0, y0, letter in specs:
        w, h = 272, 130
        base = y0 + h
        tasks = sorted(by_alg[a], key=lambda r: int(r["vm_id"]))
        loads = [float(r["busy_time_s"]) for r in tasks]
        counts = [int(r["tasks_assigned"]) for r in tasks]
        mean = sum(loads) / 4
        imb = (max(loads) - mean) / mean * 100
        c.text(x0, y0 - 12, f"({letter}) {LABEL[a]} — imbalance {imb:.1f}%", size=12.6, fill=NAVY, weight="700")
        y_axis(c, x0, y0, w, h, ylim, ticks, "Busy time (s)" if letter in "ac" else None, tick_size=11.0)
        slot = w / 4
        barw = slot * 0.56
        for v in range(4):
            cx = x0 + slot * (v + 0.5)
            bh = (loads[v] / ylim) * h
            c.rect(cx - barw / 2, base - bh, barw, bh, VM_COLORS[v], rx=2.2)
            c.text(cx, base - bh - 5.5, f"{loads[v]:.1f}", size=10.8, fill=INK, weight="700", anchor="middle")
            c.text(cx, base + 15, f"VM {v}", size=10.8, fill="#334155", anchor="middle")
            c.text(cx, base + 27, f"{counts[v]} tasks", size=9.6, fill=MUTED, anchor="middle")
        ym = base - (mean / ylim) * h
        c.line(x0, ym, x0 + w, ym, "#DC2626", 1.25, dash="5 3")
        c.rect(x0 + 2, ym - 17.5, 66, 15.0, "#FFFFFF", rx=3.5, stroke="#FCA5A5", sw=0.8, opacity=0.96)
        c.text(x0 + 8, ym - 6.8, f"mean {mean:.1f} s", size=10.0, fill="#DC2626", weight="700")
    c.save("fig_vm_loads.svg")


# --------------------------------------------------------------------------- 9. architecture
def fig_architecture():
    c = Canvas(740, 356)
    boxes_top = [
        ("1", "Inputs", ["WorkloadGenerator (seeded)", "4 heterogeneous VMs", "1,000–2,500 MIPS"]),
        ("2", "SchedulePlanner (pure)", ["FCFS · RR · SJF · LJF", "placement + dispatch order", "no CloudSim dependency"]),
        ("3", "SchedulePlan", ["assignments, queue position", "planned start / finish", "invariants I1–I9 checked"]),
        ("4", "CloudSim 3.0.3 run", ["SchedulingBroker enforces", "VM id + dispatch order", "SpaceShared FIFO queues"]),
    ]
    boxes_bottom = [
        ("5", "Observed run + checks", ["Cloudlet times, VM, status", "exact VM & FIFO order", "|observed − planned| ≤ 1.0 s"]),
        ("6", "Metrics (observed)", ["makespan, turnaround, waiting", "throughput, utilization,", "load imbalance"]),
        ("7", "Aggregation", ["mean / std / min / max", "summary.csv (28 rows)", "trials.csv (540 rows)"]),
        ("8", "Artifacts & report", ["sample schedules, VM loads", "console verification", "charts and this report"]),
    ]
    styles_top = [("#EFF6FF", "#2563EB"), ("#ECFDF5", "#059669"), ("#FFFBEB", "#D97706"), ("#F5F3FF", "#7C3AED")]
    styles_bottom = [("#F5F3FF", "#7C3AED"), ("#ECFDF5", "#059669"), ("#ECFDF5", "#059669"), ("#EFF6FF", "#2563EB")]
    bw, bh = 164, 112
    xs = [10, 196, 382, 568]
    top_y, bottom_y = 24, 216

    def draw_box(x, y, num, title, lines, fill, edge):
        c.rect(x, y, bw, bh, fill, rx=10, stroke=edge, sw=1.4)
        # numbered badge sits on the top border, left corner
        c.circle(x + 17, y, 9.4, edge, stroke="#FFFFFF", sw=2.4)
        c.text(x + 17, y + 4.0, num, size=11.0, fill="#FFFFFF", weight="700", anchor="middle")
        c.text(x + bw / 2, y + 29, title, size=12.2, fill=edge, weight="700", anchor="middle")
        for j, line in enumerate(lines):
            c.text(x + bw / 2, y + 53 + j * 18.5, line, size=10.4, fill=INK, anchor="middle")

    for i, (num, title, lines) in enumerate(boxes_top):
        draw_box(xs[i], top_y, num, title, lines, *styles_top[i])
    for i, (num, title, lines) in enumerate(boxes_bottom):
        draw_box(xs[i], bottom_y, num, title, lines, *styles_bottom[i])
    # arrows along the top row
    for i in range(3):
        x1 = xs[i] + bw + 2
        x2 = xs[i + 1] - 3
        arrow(c, x1, top_y + bh / 2, x2, top_y + bh / 2)
    # down from box 4 to box 5
    arrow(c, xs[3] + bw / 2, top_y + bh + 2, xs[3] + bw / 2, bottom_y - 3)
    # arrows along the bottom row right -> left
    for i in range(3, 0, -1):
        x1 = xs[i] - 3
        x2 = xs[i - 1] + bw + 2
        arrow(c, x1, bottom_y + bh / 2, x2, bottom_y + bh / 2)
    # dashed feedback of planned timestamps into the conformance check
    px = xs[2] + bw / 2
    c.line(px, top_y + bh + 2, px, 189, "#D97706", 1.3, dash="4 3")
    c.line(px, 189, xs[3] + bw / 2, 189, "#D97706", 1.3, dash="4 3")
    c.line(xs[3] + bw / 2, 189, xs[3] + bw / 2, bottom_y - 3, "#D97706", 1.3, dash="4 3")
    c.text((px + xs[3] + bw / 2) / 2, 183, "planned timestamps are compared with observations",
           size=9.8, fill="#B45309", italic=True, anchor="middle")
    c.save("fig_architecture.svg")


# --------------------------------------------------------------------------- 10. conformance
def fig_conformance():
    trials = load_trials()
    devs = [float(t["max_timing_deviation_s"]) for t in trials]
    diffs = [float(t["makespan_s"]) - float(t["plan_makespan_s"]) for t in trials]
    c = Canvas(720, 276)
    # panel (a): deviations histogram
    x0, y0, w, h = 58, 56, 282, 142
    base = y0 + h
    bw = 0.05
    nb = 21
    cnt = [0] * nb
    for d in devs:
        idx = min(nb - 1, max(0, int(d / bw)))
        cnt[idx] += 1
    ylim, ticks = nice_scale(max(cnt) * 1.12, target=4)
    c.text(x0, 24, "(a) Worst timestamp deviation per trial", size=13.2, fill=NAVY, weight="700")
    c.text(x0, 41, "540 trials; 0–1.0 s shown, tolerance line at right", size=10.4, fill=MUTED)
    y_axis(c, x0, y0, w, h, ylim, ticks, "Trials", tick_size=11.0)
    for i, v in enumerate(cnt):
        bx = x0 + (i * bw / 1.05) * w
        bwidth = (bw / 1.05) * w
        bh = (v / ylim) * h
        c.rect(bx + 0.5, base - bh, bwidth - 1.0, bh, "#3B82F6", rx=1.0)
    for t in [0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        tx = x0 + (t / 1.05) * w
        c.line(tx, base, tx, base + 4, AXIS, 1.0)
        c.text(tx, base + 17, f"{t:.1f}", size=10.8, fill=MUTED, anchor="middle")
    tolerance_x = x0 + (1.0 / 1.05) * w
    c.line(tolerance_x, y0 - 2, tolerance_x, base, "#DC2626", 1.4, dash="5 3")
    c.text(tolerance_x - 4, y0 + 12, "ε = 1.0 s", size=10.8, fill="#DC2626", weight="700", anchor="end")
    worst = max(devs)
    wx = x0 + (worst / 1.05) * w
    c.line(wx, y0 + 24, wx, base, "#7C3AED", 1.2, dash="2 3")
    c.text(wx - 5, y0 + 35, f"max {worst:.4f} s", size=10.6, fill="#7C3AED", weight="700", anchor="end")
    c.text(x0 + w / 2, base + 36, "max |observed − planned| timestamp difference (s)", size=11.2,
           fill=MUTED, anchor="middle")

    # panel (b): observed - planned makespan
    x0, y0, w, h = 406, 56, 282, 142
    base = y0 + h
    c.text(x0, 24, "(b) Observed minus planned makespan", size=13.2, fill=NAVY, weight="700")
    c.text(x0, 41, f"mean {sum(diffs) / len(diffs):+.3f} s · range {min(diffs):+.3f} … {max(diffs):+.3f} s",
           size=10.4, fill=MUTED)
    lo, hi, bw2 = -0.05, 0.60, 0.05
    nb2 = int(round((hi - lo) / bw2))
    cnt2 = [0] * nb2
    for d in diffs:
        idx = min(nb2 - 1, max(0, int((d - lo) / bw2)))
        cnt2[idx] += 1
    ylim2, ticks2 = nice_scale(max(cnt2) * 1.12, target=4)
    y_axis(c, x0, y0, w, h, ylim2, ticks2, "Trials", tick_size=11.0)
    for i, v in enumerate(cnt2):
        bx = x0 + (i * bw2 / (hi - lo)) * w
        bwidth = (bw2 / (hi - lo)) * w
        bh = (v / ylim2) * h
        c.rect(bx + 0.5, base - bh, bwidth - 1.0, bh, "#059669", rx=1.0)
    for t in [0.0, 0.1, 0.2, 0.3, 0.4, 0.5]:
        tx = x0 + ((t - lo) / (hi - lo)) * w
        c.line(tx, base, tx, base + 4, AXIS, 1.0)
        c.text(tx, base + 17, f"{t:.1f}", size=10.8, fill=MUTED, anchor="middle")
    zx = x0 + ((0.0 - lo) / (hi - lo)) * w
    c.line(zx, y0 - 2, zx, base, "#475569", 1.2, dash="3 3")
    mx = x0 + ((sum(diffs) / len(diffs) - lo) / (hi - lo)) * w
    c.line(mx, y0 - 2, mx, base, "#DC2626", 1.3, dash="5 3")
    c.text(mx + 5, y0 + 12, "mean", size=10.6, fill="#DC2626", weight="700")
    c.text(x0 + w / 2, base + 36, "observed makespan − analytical plan makespan (s)", size=11.2,
           fill=MUTED, anchor="middle")
    c.save("fig_conformance.svg")


def main():
    summary = load_summary()
    fig_workloads()
    fig_makespan(summary)
    fig_turnaround_waiting(summary)
    fig_efficiency(summary)
    fig_scalability(summary)
    fig_tradeoff(summary)
    fig_gantt()
    fig_vm_loads()
    fig_architecture()
    fig_conformance()
    print("Charts written to", OUT)
    for path in sorted(OUT.glob("*.svg")):
        print(f" - {path.name} ({path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
