"""Print stylesheet for the report (A4 pages, 210 mm x 297 mm)."""

CSS = r"""
@page { size: A4; margin: 0; }
* { box-sizing: border-box; }
html, body { margin: 0; padding: 0; }
body {
  font-family: "Cambria", "Georgia", "Times New Roman", serif;
  font-size: 10pt;
  line-height: 1.39;
  color: #1F2937;
  background: #DDE3EA;
  -webkit-print-color-adjust: exact;
  print-color-adjust: exact;
}
.page {
  width: 210mm;
  height: 296.8mm;
  position: relative;
  overflow: hidden;
  background: #FFFFFF;
  margin: 0 auto;
  page-break-after: always;
  break-after: page;
}
.page:last-child { page-break-after: auto; break-after: auto; }
@media screen {
  .page { margin: 8mm auto; box-shadow: 0 2px 14px rgba(15, 23, 42, .28); }
}
@media print {
  body { background: #FFFFFF; }
  .page { margin: 0; box-shadow: none; }
}
h1, h2, h3, h4, .sans { font-family: "Segoe UI", "Helvetica Neue", Arial, sans-serif; }
p { margin: 0 0 1.72mm; text-align: justify; }
p.tight { margin-bottom: 1.2mm; }
strong { color: #0F2A4A; }
em { font-style: italic; }
ul, ol { margin: 0.2mm 0 1.8mm; padding-left: 5.2mm; }
li { margin-bottom: 0.62mm; text-align: justify; }
ul li::marker { color: #2563EB; }
ol li::marker { color: #0F2A4A; font-weight: 700; font-family: "Segoe UI"; font-size: 9pt; }
a { color: #1D4ED8; text-decoration: none; }
.small { font-size: 8.8pt; }
.muted { color: #64748B; }
.nobreak { page-break-inside: avoid; break-inside: avoid; }

/* ---------------------------------------------------------------- running head / foot */
.runhead {
  position: absolute; top: 9mm; left: 18mm; right: 18mm;
  display: flex; justify-content: space-between; align-items: flex-end;
  font-family: "Segoe UI", Arial, sans-serif; font-size: 7.1pt; font-weight: 600;
  letter-spacing: .07em; text-transform: uppercase; color: #64748B;
  border-bottom: 0.5pt solid #CBD5E1; padding-bottom: 1.5mm;
}
.runhead .rh-right { font-weight: 400; letter-spacing: .04em; }
.runfoot {
  position: absolute; bottom: 7.2mm; left: 18mm; right: 18mm;
  display: flex; justify-content: space-between; align-items: center;
  font-family: "Segoe UI", Arial, sans-serif; font-size: 7.3pt; color: #64748B;
  border-top: 0.5pt solid #CBD5E1; padding-top: 1.7mm;
}
.runfoot .pn { font-weight: 700; color: #FFFFFF; background: #0F2A4A; border-radius: 2.6mm; padding: 0.45mm 2.3mm 0.6mm; font-size: 7.3pt; }
.content { position: absolute; left: 18mm; right: 18mm; top: 17.6mm; bottom: 18.2mm; }

/* ---------------------------------------------------------------- section headings */
.sec-open { border-bottom: 0.9pt solid #CBD5E1; padding-bottom: 2.3mm; margin-bottom: 3.2mm; }
.sec-kicker {
  font-family: "Segoe UI", Arial, sans-serif; font-size: 7.6pt; font-weight: 700;
  letter-spacing: .15em; text-transform: uppercase; color: #2563EB; margin-bottom: 1.2mm;
}
h1.sec { font-family: "Segoe UI", Arial, sans-serif; font-size: 18.5pt; font-weight: 700; color: #0F2A4A; margin: 0; line-height: 1.12; letter-spacing: -.012em; }
h2 { font-family: "Segoe UI", Arial, sans-serif; font-size: 12pt; font-weight: 700; color: #0F2A4A; margin: 3.2mm 0 1.25mm; line-height: 1.2; }
h2 .n { color: #2563EB; margin-right: 1.7mm; }
h2:first-child { margin-top: 0; }
h3 { font-family: "Segoe UI", Arial, sans-serif; font-size: 10.1pt; font-weight: 700; color: #1E3A5F; margin: 2.7mm 0 1.0mm; line-height: 1.25; }
p.lead { font-size: 10.9pt; color: #1E293B; }

/* ---------------------------------------------------------------- abstract / toc */
.abstract-box { background: #F1F5F9; border-left: 1.5mm solid #0F2A4A; border-radius: 0 1.6mm 1.6mm 0; padding: 3.2mm 4mm 2.8mm; margin-bottom: 4.2mm; }
.abstract-box h2 { margin: 0 0 1.4mm; font-size: 10.5pt; letter-spacing: .12em; text-transform: uppercase; color: #0F2A4A; }
.abstract-box p { font-size: 9.55pt; line-height: 1.43; margin-bottom: 1.5mm; }
.keywords { font-family: "Segoe UI", Arial, sans-serif; font-size: 8pt; color: #475569; margin-top: 1.2mm; line-height: 1.4; }
.keywords b { color: #0F2A4A; letter-spacing: .03em; }
.toc-title { font-family: "Segoe UI", Arial, sans-serif; font-size: 11.4pt; font-weight: 700; color: #0F2A4A; margin: 0 0 1.5mm; padding-bottom: 1.0mm; border-bottom: 0.8pt solid #CBD5E1; display: flex; justify-content: space-between; align-items: baseline; }
.toc-title span { font-size: 7.6pt; font-weight: 400; color: #64748B; letter-spacing: .05em; text-transform: uppercase; }
.toc-row { display: flex; align-items: baseline; font-family: "Segoe UI", Arial, sans-serif; font-size: 9.05pt; color: #1F2937; margin-bottom: 0.72mm; }
.toc-row.sub { font-size: 8.35pt; color: #475569; padding-left: 6.2mm; margin-bottom: 0.18mm; }
.toc-row .num { min-width: 7.2mm; font-weight: 700; color: #2563EB; }
.toc-row.sub .num { font-weight: 600; color: #64748B; min-width: 9.5mm; }
.toc-row .dots { flex: 1; border-bottom: 0.6pt dotted #94A3B8; margin: 0 1.8mm; transform: translateY(-0.9mm); }
.toc-row .pg { font-weight: 700; color: #0F2A4A; min-width: 5mm; text-align: right; }

/* ---------------------------------------------------------------- tables */
.tcap { font-family: "Segoe UI", Arial, sans-serif; font-size: 8.1pt; color: #475569; margin: 2.2mm 0 1.15mm; line-height: 1.33; }
.tcap b { color: #0F2A4A; }
table.tbl { width: 100%; border-collapse: collapse; font-family: "Segoe UI", Arial, sans-serif; font-size: 8.05pt; line-height: 1.25; margin: 0 0 1.4mm; }
table.tbl th { background: #0F2A4A; color: #FFFFFF; font-weight: 600; padding: 1.45mm 1.6mm; text-align: right; vertical-align: bottom; }
table.tbl th:first-child, table.tbl td:first-child { text-align: left; }
table.tbl th.c, table.tbl td.c { text-align: center; }
table.tbl th.l, table.tbl td.l { text-align: left; }
table.tbl td { padding: 1.2mm 1.6mm; text-align: right; border-bottom: 0.5pt solid #E2E8F0; color: #1F2937; }
table.tbl tr:nth-child(even) td { background: #F8FAFC; }
table.tbl tr.grp td { background: #E8EEF6 !important; color: #0F2A4A; font-weight: 700; font-size: 7.9pt; padding: 1.1mm 1.6mm; }
table.tbl td.alg { font-weight: 600; color: #0F2A4A; }
table.tbl td.best { font-weight: 700; color: #065F46; background: #ECFDF5 !important; }
table.tbl.compact td { padding: 0.88mm 1.4mm; }
table.tbl.compact th { padding: 1.1mm 1.4mm; }
.tnote { font-family: "Segoe UI", Arial, sans-serif; font-size: 7.35pt; color: #64748B; margin: -0.4mm 0 2.4mm; line-height: 1.36; }
.dot { display: inline-block; width: 2mm; height: 2mm; border-radius: 50%; margin-right: 1.3mm; vertical-align: 0.1mm; }

/* ---------------------------------------------------------------- figures */
.fig { margin: 1.5mm 0 1.8mm; }
.fig svg { width: 94% !important; height: auto !important; display: block; margin: 0 auto; }
.figcap { font-family: "Segoe UI", Arial, sans-serif; font-size: 7.95pt; color: #475569; line-height: 1.34; margin-top: 0.9mm; text-align: justify; }
.figcap b { color: #0F2A4A; }
.fig.narrow { width: 84%; margin-left: auto; margin-right: auto; }

/* ---------------------------------------------------------------- callouts, cards, KPIs */
.callout { background: #F8FAFC; border: 0.5pt solid #E2E8F0; border-left: 1.2mm solid #2563EB; border-radius: 1.2mm; padding: 1.9mm 3mm 1.7mm; margin: 1.7mm 0 2.1mm; font-size: 9.2pt; line-height: 1.37; }
.callout .ct { font-family: "Segoe UI", Arial, sans-serif; font-weight: 700; color: #0F2A4A; font-size: 8.2pt; text-transform: uppercase; letter-spacing: .07em; margin-bottom: 0.8mm; }
.callout p:last-child, .callout ul:last-child { margin-bottom: 0; }
.callout.warn { border-left-color: #D97706; background: #FFFBEB; }
.callout.warn .ct { color: #92400E; }
.callout.ok { border-left-color: #059669; background: #F0FDF4; }
.callout.ok .ct { color: #065F46; }
.card { background: #F8FAFC; border: 0.5pt solid #E2E8F0; border-radius: 1.6mm; padding: 2.5mm 3.2mm 2.1mm; font-size: 9.25pt; line-height: 1.4; }
.card h3 { margin: 0 0 1.1mm; font-size: 9.9pt; }
.card p:last-child, .card ul:last-child, .card ol:last-child { margin-bottom: 0; }
.card ul, .card ol { padding-left: 4.4mm; margin-bottom: 0; }
.card li { margin-bottom: 0.6mm; }
.cols2 { display: grid; grid-template-columns: 1fr 1fr; gap: 4.2mm; align-items: start; }
.cols3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 3.6mm; align-items: start; }
.cols-wide { display: grid; grid-template-columns: 1.42fr 1fr; gap: 5mm; align-items: start; }
.kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 2.8mm; margin: 2.2mm 0 3.0mm; }
.kpi { background: #F1F5F9; border-top: 0.95mm solid #2563EB; border-radius: 1.2mm; padding: 2.3mm 2.6mm 2.1mm; }
.kpi .v { font-family: "Segoe UI", Arial, sans-serif; font-size: 15.3pt; font-weight: 700; color: #0F2A4A; line-height: 1.08; }
.kpi .k { font-family: "Segoe UI", Arial, sans-serif; font-size: 7.3pt; color: #475569; line-height: 1.32; margin-top: 0.9mm; }
.kpi.g { border-top-color: #059669; } .kpi.g .v { color: #065F46; }
.kpi.p { border-top-color: #7C3AED; } .kpi.p .v { color: #5B21B6; }
.kpi.r { border-top-color: #DC2626; } .kpi.r .v { color: #991B1B; }
.kpi.o { border-top-color: #D97706; } .kpi.o .v { color: #92400E; }

/* ---------------------------------------------------------------- math, equations, code */
.m, .eq { font-family: "Cambria Math", "Cambria", Georgia, serif; }
.eq { position: relative; display: flex; justify-content: center; align-items: center; margin: 1.3mm 0 1.5mm; font-size: 10.2pt; color: #0F2A4A; line-height: 1.4; }
.eq .tag { position: absolute; right: 0; font-family: "Segoe UI", Arial, sans-serif; font-size: 8.1pt; color: #64748B; }
.eq .left { margin-right: 2mm; }
sub, sup { font-size: 70%; line-height: 0; }
.algcap { font-family: "Segoe UI", Arial, sans-serif; font-size: 8.3pt; color: #0F2A4A; font-weight: 700; margin: 2.1mm 0 1.15mm; }
.algcap span { font-weight: 400; color: #64748B; }
pre.code { margin: 0 0 1.9mm; background: #F8FAFC; border: 0.5pt solid #E2E8F0; border-radius: 1.4mm; padding: 1.7mm 3mm 1.7mm 0; font-family: "Consolas", "Courier New", monospace; font-size: 7.6pt; line-height: 1.38; color: #1E293B; white-space: pre; overflow: hidden; }
pre.code .ln { display: inline-block; width: 7.4mm; text-align: right; color: #94A3B8; margin-right: 2.6mm; }
pre.code .kw { color: #1D4ED8; font-weight: 600; }
pre.code .cm { color: #64748B; font-style: italic; }
pre.code .fn { color: #7C3AED; }
pre.code .ty { color: #0F766E; }
pre.code .hd { color: #0F2A4A; font-weight: 700; }
.prop { border: 0.5pt solid #CBD5E1; border-top: 1.1mm solid #0F2A4A; border-radius: 1.3mm; background: #FFFFFF; padding: 2.1mm 3.2mm 1.8mm; margin: 1.8mm 0 2.1mm; font-size: 9.4pt; line-height: 1.37; }
.prop .ptitle { font-family: "Segoe UI", Arial, sans-serif; font-weight: 700; color: #0F2A4A; font-size: 8.9pt; margin-bottom: 1.1mm; }
.prop .ptitle em { font-style: italic; font-weight: 700; color: #2563EB; }
.prop p { margin-bottom: 1.3mm; }
.prop .proof { font-size: 9.05pt; color: #334155; margin-bottom: 0; }
.prop .proof b { font-family: "Segoe UI", Arial, sans-serif; font-size: 8.2pt; color: #0F2A4A; }
.iid { font-family: "Consolas", monospace; font-weight: 700; color: #0F2A4A; background: #E2E8F0; border-radius: 1mm; padding: 0.15mm 1.3mm; font-size: 7.6pt; white-space: nowrap; }
.formula-cell { font-family: "Cambria Math", "Cambria", Georgia, serif; font-size: 8.6pt; color: #0F2A4A; }
.two-col-list { column-count: 2; column-gap: 6mm; }
.check { color: #059669; font-weight: 700; }
.xmark { color: #DC2626; font-weight: 700; }

/* ---------------------------------------------------------------- references */
.refs { counter-reset: ref; margin: 0; padding: 0; list-style: none; }
.refs li { position: relative; padding-left: 8mm; margin-bottom: 2mm; font-size: 9.3pt; line-height: 1.4; text-align: left; }
.refs li::before { counter-increment: ref; content: "[" counter(ref) "]"; position: absolute; left: 0; top: 0; font-family: "Segoe UI", Arial, sans-serif; font-weight: 700; color: #0F2A4A; font-size: 8.6pt; }
.refs li .ven { font-style: italic; }

/* ---------------------------------------------------------------- cover */
.cover .hero { position: absolute; left: 0; top: 0; width: 210mm; height: 171mm; background: linear-gradient(135deg, #0A2240 0%, #123B66 56%, #1C4F86 100%); color: #FFFFFF; overflow: hidden; }
.cover .hero .glow { position: absolute; right: -32mm; top: -38mm; width: 110mm; height: 110mm; border-radius: 50%; background: radial-gradient(circle, rgba(56,189,248,.30) 0%, rgba(56,189,248,0) 68%); }
.cover .hero .glow2 { position: absolute; right: 18mm; top: 30mm; width: 70mm; height: 70mm; border-radius: 50%; border: 0.6mm solid rgba(147,197,253,.20); }
.cover .hero-top { position: absolute; top: 14mm; left: 18mm; right: 18mm; display: flex; justify-content: space-between; align-items: baseline; font-family: "Segoe UI", Arial, sans-serif; font-size: 7.7pt; letter-spacing: .16em; text-transform: uppercase; color: #BFDBFE; }
.cover .hero-top b { color: #FFFFFF; font-weight: 600; }
.cover .eyebrow { position: absolute; top: 49mm; left: 18mm; font-family: "Segoe UI", Arial, sans-serif; font-size: 8.4pt; font-weight: 700; letter-spacing: .22em; text-transform: uppercase; color: #7DD3FC; }
.cover h1.title { position: absolute; top: 57mm; left: 18mm; width: 166mm; font-family: "Segoe UI", Arial, sans-serif; font-weight: 700; font-size: 31.5pt; line-height: 1.08; letter-spacing: -.018em; margin: 0; color: #FFFFFF; }
.cover .subtitle { position: absolute; top: 107mm; left: 18mm; width: 158mm; font-family: Georgia, Cambria, serif; font-size: 12.2pt; line-height: 1.42; color: #DBEAFE; font-style: italic; }
.cover .rule { position: absolute; top: 134mm; left: 18mm; width: 36mm; height: 1.25mm; background: #38BDF8; border-radius: 1mm; }
.cover .hero-strip { position: absolute; left: 18mm; right: 18mm; bottom: 11mm; height: 17mm; }
.cover .details { position: absolute; top: 183mm; left: 18mm; right: 18mm; display: grid; grid-template-columns: 1.25fr 1fr 1.1fr; gap: 6mm; }
.cover .dlabel { font-family: "Segoe UI", Arial, sans-serif; font-size: 7.4pt; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: #2563EB; margin-bottom: 1.6mm; }
.cover .dvalue { font-family: "Segoe UI", Arial, sans-serif; font-size: 13.2pt; font-weight: 700; color: #0F2A4A; line-height: 1.25; }
.cover .dsub { font-family: "Segoe UI", Arial, sans-serif; font-size: 9.1pt; color: #475569; margin-top: 1.3mm; line-height: 1.5; }
.cover .dsub b { color: #0F2A4A; font-weight: 600; }
.cover .bottom { position: absolute; left: 18mm; right: 18mm; bottom: 11mm; display: flex; justify-content: space-between; align-items: center; border-top: 0.6pt solid #CBD5E1; padding-top: 2.6mm; font-family: "Segoe UI", Arial, sans-serif; font-size: 7.9pt; color: #64748B; }
.cover .bottom b { color: #0F2A4A; font-weight: 600; }
"""
