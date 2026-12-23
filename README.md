# Cloud Task Scheduling Simulation using CloudSim

**Course:** Cloud Computing  
**Student:** Muhammad Haseeb Saleem — Student ID `3800000429`  
**Instructor:** Mr. Naeem  
**University:** Ghazi University, Dera Ghazi Khan

A self-contained CloudSim 3.0.3 simulation study that compares four task-scheduling
policies on a heterogeneous cloud data center:

| Code | Policy | Idea |
|------|--------|------|
| `FCFS` | First-Come, First-Served | Dispatch tasks in arrival order to the VM that becomes available first. |
| `RR` | Round Robin | Assign task *i* cyclically to VM `i mod m`, ignoring task length and VM speed. |
| `SJF` | Shortest Job First | Sort tasks by increasing length, place each on the VM giving the earliest completion. |
| `LJF` | Longest Job First (LPT) | Sort tasks by decreasing length, place each on the VM giving the earliest completion. |

All four policies are implemented as deterministic placements computed by a pure Java
planner and are then enforced inside a real CloudSim simulation through a custom
`DatacenterBroker`. CloudSim executes every Cloudlet with `CloudletSchedulerSpaceShared`
(one PE per VM, FIFO local queue), and every metric reported in `results/` is computed
from the values observed in CloudSim, not from the planner.

---

## 1. Experimental setup

| Component | Configuration |
|-----------|---------------|
| Simulator | Apache CloudSim 3.0.3 (vendored in `lib/`) |
| Broker | 1 custom `SchedulingBroker` (extends `DatacenterBroker`) |
| Data center | 1 `Datacenter`; 1 host per 2 VMs; each host has 2 PEs × 2,500 MIPS, 4,096 MB RAM, 10,000 Mbps, 1,000,000 MB storage |
| VMs | 4 heterogeneous VMs, 1 PE each, 1,024 MB RAM, 1,000 Mbps, 10,000 MB storage; speeds **1,000 / 1,500 / 2,000 / 2,500 MIPS** |
| Scheduler | `CloudletSchedulerSpaceShared` per VM (one Cloudlet runs at a time in FIFO order) |
| Tasks | One Cloudlet per task, all submitted at time 0, 1 PE, full utilization |
| Balanced workload (`E1_balanced`) | 40 tasks, length uniform in [2,000, 12,000] MI (rounded to 100 MI) |
| Skewed workload (`E2_skewed`) | 40 tasks, 75% short tasks in [1,000, 5,000] MI and 25% heavy tasks in [20,000, 40,000] MI |
| Scalability (`E3_scalability`) | Skewed workload with 20, 40, 60, 80 and 100 tasks |
| Repetitions | 30 seeds (1–30) for E1 and E2; 15 seeds (1–15) per task count for E3 — **540 trials in total** |

Metrics: makespan, average turnaround (`finish − submission`), average waiting
(`start − submission`), throughput (`tasks / makespan`), utilization
(`total VM busy time / (m × makespan)`), load imbalance
(`(max VM load − mean VM load) / mean VM load`).

## 2. Key results

All values are **mean ± sample standard deviation** over the trials, computed from
CloudSim observations (`results/summary.csv`). Full 30-seed results are in Section 2.1
and 2.2; scalability is in Section 2.3.

### 2.1 Experiment 1 — Balanced workload (40 tasks, 30 seeds)

| Algorithm | Makespan (s) | Turnaround (s) | Waiting (s) | Throughput (tasks/s) | Utilization (%) | Imbalance (%) |
|-----------|--------------|----------------|-------------|----------------------|-----------------|---------------|
| FCFS | 43.11 ± 2.99 | 21.85 ± 1.49 | 17.80 ± 1.27 | 0.932 ± 0.064 | 93.92 ± 3.08 | 6.59 ± 3.61 |
| Round Robin | 70.27 ± 8.46 | 24.76 ± 1.81 | 20.25 ± 1.55 | 0.577 ± 0.069 | 64.72 ± 6.28 | 55.98 ± 15.90 |
| SJF | 42.61 ± 2.86 | **17.44 ± 1.53** | **13.50 ± 1.26** | 0.943 ± 0.064 | 92.35 ± 1.23 | 8.30 ± 1.43 |
| LJF (LPT) | **40.63 ± 2.85** | 26.79 ± 1.65 | 22.77 ± 1.38 | **0.989 ± 0.070** | **98.99 ± 0.42** | **1.02 ± 0.43** |

### 2.2 Experiment 2 — Skewed heavy-tail workload (40 tasks, 30 seeds)

| Algorithm | Makespan (s) | Turnaround (s) | Waiting (s) | Throughput (tasks/s) | Utilization (%) | Imbalance (%) |
|-----------|--------------|----------------|-------------|----------------------|-----------------|---------------|
| FCFS | 62.86 ± 15.55 | 26.24 ± 6.97 | 20.76 ± 5.76 | 0.689 ± 0.241 | 87.63 ± 8.16 | 15.20 ± 12.24 |
| Round Robin | 99.26 ± 32.58 | 32.16 ± 8.37 | 26.16 ± 6.95 | 0.451 ± 0.159 | 62.05 ± 9.06 | 64.53 ± 24.08 |
| SJF | 62.13 ± 13.15 | **14.78 ± 3.73** | **9.52 ± 2.41** | 0.678 ± 0.174 | 83.79 ± 7.30 | 20.27 ± 11.04 |
| LJF (LPT) | **54.40 ± 13.40** | 44.56 ± 11.19 | 39.16 ± 9.85 | **0.793 ± 0.257** | **99.33 ± 0.36** | **0.67 ± 0.37** |

### 2.3 Experiment 3 — Scalability (skewed workload, 15 seeds per point)

Makespan (s):

| Tasks | FCFS | Round Robin | SJF | LJF (LPT) |
|------:|------|-------------|-----|-----------|
| 20 | 38.35 ± 11.59 | 58.47 ± 28.31 | 36.36 ± 10.36 | **28.61 ± 10.00** |
| 40 | 64.07 ± 15.50 | 105.90 ± 37.65 | 64.10 ± 14.30 | **56.44 ± 14.28** |
| 60 | 98.82 ± 17.10 | 156.75 ± 51.56 | 95.68 ± 17.52 | **86.58 ± 17.75** |
| 80 | 124.64 ± 21.21 | 193.52 ± 56.31 | 121.44 ± 18.49 | **114.22 ± 18.94** |
| 100 | 152.89 ± 25.39 | 260.38 ± 67.94 | 152.23 ± 24.59 | **143.98 ± 23.98** |

Average turnaround (s):

| Tasks | FCFS | Round Robin | SJF | LJF (LPT) |
|------:|------|-------------|-----|-----------|
| 20 | 13.81 | 17.93 | **9.59** | 23.66 |
| 40 | 27.86 | 34.38 | **15.33** | 46.31 |
| 60 | 42.28 | 50.71 | **21.74** | 70.20 |
| 80 | 56.67 | 66.93 | **27.36** | 92.13 |
| 100 | 70.72 | 82.69 | **33.82** | 115.47 |

### 2.4 Main findings

1. **Makespan vs. turnaround trade-off.** LJF/LPT gives the lowest makespan, the
   highest throughput and near-perfect balance (imbalance ≤ 1.1%) on both fixed-size
   workloads: 40.63 s vs. 70.27 s for Round Robin on `E1` (−42.2%) and 54.40 s vs.
   99.26 s on `E2` (−45.2%). SJF is clearly better for the **average user**: it has
   the lowest average turnaround and waiting time on every scenario (e.g., 14.78 s
   turnaround vs. 44.56 s for LJF on `E2`), because short tasks are not queued behind
   long ones.
2. **Longest jobs create the bottleneck.** SJF places large tasks last, so on the
   skewed workload it leaves a heavy tail on one VM; its makespan (62.13 s) is almost
   identical to FCFS (62.86 s), while LJF places the heavy tasks first and fills the
   remaining gaps with short tasks, giving the best load balance.
3. **Round Robin is unsuitable for heterogeneous VMs.** It ignores both VM speed and
   task length and therefore overloads the slow VM while leaving the fast VM idle:
   utilization is only 64.7% (`E1`) and 62.0% (`E2`), and imbalance is 56–65%.
   It is also the worst policy for makespan and throughput in every experiment.
4. **Scalability.** With 20 → 100 tasks, makespan grows roughly linearly for all
   policies, but LJF remains best at every size (28.61 s → 143.98 s). SJF's waiting
   time and turnaround stay far below FCFS and LJF as load grows (33.82 s turnaround
   vs. 70.72 s for FCFS at 100 tasks).
5. **FCFS vs. SJF.** FCFS is simple and achieves good makespan and utilization, but
   its average waiting time is 1.3–2.2× higher than SJF's (2.2× on the skewed workload).

## 3. Verification and formal-model summary

The **Cloud Computing** part of the project is a mathematical model of the
schedule and a set of invariants checked both by JUnit tests and at runtime:

* The pure `SchedulePlanner` builds a schedule from tasks, VMs and a policy without
  any CloudSim dependency.
* `SchedulePlan.validateInvariants(...)` checks: every task is assigned exactly once;
  VM ids are valid; local queue positions are `0, 1, 2, ...` per VM; predicted
  start/finish times equal cumulative processing times `p(t,v)=length(t)/MIPS(v)`;
  VM loads, task counts, total processing time and makespan agree with the
  assignments.
* During every CloudSim run, `CloudSimExecutor` checks conformance with the plan:
  every Cloudlet (i) completes with status `SUCCESS`, (ii) runs on the planned VM,
  (iii) runs in the planned FIFO order on each VM without overlap, and (iv) its
  start/finish times differ from the analytical prediction by at most `1.0 s`.
  That tolerance is needed only because CloudSim's `CloudletSchedulerSpaceShared`
  accounts work in integer millions of instructions and re-estimates completion
  events with rounding; across all 540 trials the largest observed deviation is
  **0.5823 s** (about 0.7% of the corresponding makespan). Structural conditions
  (i)–(iii) are checked exactly.
* `results/summary.csv` records the worst timing deviation of every configuration.

The full formal model (states, transition relation, invariants I1–I8), the verification
argument, the architecture, and all charts are in the report (`docs/report/` and
`CloudSim_Scheduling_Report_Muhammad_Haseeb_Saleem.pdf`).

## 4. Project structure

```text
cloudsim-scheduling-simulation/
├── pom.xml                        Maven build (Java 11 target, JUnit 5, runnable jar)
├── run.bat / run.sh               One-command compile + run using only a JDK
├── lib/
│   ├── cloudsim-3.0.3.jar         Apache CloudSim 3.0.3
│   └── commons-math3-3.6.1.jar    CloudSim runtime dependency
├── src/main/java/edu/gudgk/cloudsim/scheduling/
│   ├── Algorithm.java             Enumeration of FCFS, RR, SJF, LJF
│   ├── TaskSpec.java, VmSpec.java Value objects for tasks and VMs
│   ├── WorkloadGenerator.java     Deterministic seeded workloads
│   ├── Assignment.java, SchedulePlan.java   Formal schedule + invariants
│   ├── SchedulePlanner.java       Pure analytical placement algorithms
│   ├── SchedulingBroker.java      CloudSim broker enforcing the plan
│   ├── CloudSimExecutor.java      Runs one trial on CloudSim and checks conformance
│   ├── TrialRequest.java, TrialResult.java, TaskObservation.java, VmLoad.java
│   ├── MetricStats.java, SummaryRow.java, RunSummary.java
│   ├── ExperimentRunner.java      Runs E1, E2, E3 and writes CSV files
│   ├── CsvSupport.java, ConsoleReporter.java, CliOptions.java, Main.java
├── src/test/java/...             17 JUnit 5 tests
├── results/                      Generated CSVs and console output (full run)
│   ├── summary.csv               Mean/std/min/max per experiment and algorithm
│   ├── trials.csv                One row per trial (540 rows)
│   ├── sample_*.csv              Per-task schedules and per-VM loads (seed 1)
│   └── console_output.txt        Captured console output of the full run
├── docs/                         Report sources/assets and generated charts
├── dist/                         Prebuilt standalone jar + runtime libraries
└── scripts/                      Helper scripts (results charts, distribution)
```

## 5. Requirements

* **JDK 11 or newer** (tested with Temurin 21; the code targets Java 11).
* **Apache Maven 3.9+** is optional — only needed to run the JUnit tests or build
  with Maven. CloudSim and commons-math are already bundled in `lib/`, so no
  network access is needed on the grading machine.

## 6. How to run

### Option A — one command, JDK only (recommended for grading)

Windows (Command Prompt or PowerShell):

```bat
run.bat
```

Linux / macOS:

```bash
./run.sh
```

The scripts compile the 21 main classes into `build/classes`, run all 540 trials
in a couple of seconds, print the result tables to the console, and regenerate
all CSV files in `results/`.

Useful options (pass them after the script name):

```bat
run.bat --quick                    REM fast smoke run: 5 trials, 3 scalability trials
run.bat --help
run.bat --trials 30 --scalability-trials 15
run.bat --output my_results
```

### Option B — prebuilt standalone jar (JDK only)

```bat
java -jar dist\cloudsim-scheduling-simulation-1.0.0.jar
java -jar dist\cloudsim-scheduling-simulation-1.0.0.jar --quick --output results_quick
```

The `dist/` folder contains the jar and its `lib/` dependencies. Keep the folder
structure intact.

### Option C — Maven (tests + jar)

```bat
mvn clean package          REM compiles, runs the 17 JUnit tests, builds target/*.jar
java -jar target\cloudsim-scheduling-simulation-1.0.0.jar
```

Or run tests only with `mvn test`. The `target/*.jar` resolves its dependencies
from `../lib/`, so run it from the project folder.

## 7. Output files

| File | Contents |
|------|----------|
| `results/summary.csv` | 28 rows (E1 ×4, E2 ×4, E3 × 5 sizes × 4): mean, std, min and max of each metric, plus worst timing deviation |
| `results/trials.csv` | 540 trial rows with all metrics, plan makespan, worst timing deviation, CloudSim clock, status |
| `results/sample_balanced_40tasks_seed1.csv` | Per-task schedule (submission, start, finish, waiting, turnaround, execution, VM) for all four algorithms |
| `results/sample_skewed_40tasks_seed1.csv` | Same for the skewed workload |
| `results/sample_vm_loads_skewed_seed1.csv` | Per-VM task counts, busy time and load share |
| `results/console_output.txt` | Exact console report of the full run |

Every run also prints a verification line, e.g.:

```text
Simulation completed: 540 trials in 1.64 s.
All Cloudlets finished with status SUCCESS.
Verification: max |observed - planned| timing deviation = 0.582300 s (tolerance 1.000000 s).
All assignments, per-VM FIFO queue orders and Cloudlet completion statuses matched the plan.
```

## 8. Tests (17)

* `WorkloadGeneratorTest` (4) — determinism, value ranges, short/heavy classes, invalid input.
* `SchedulePlannerTest` (8) — hand-computed placements for each algorithm, queue-order
  and timing invariants, invalid inputs, invariant checker rejection.
* `CloudSimExecutorTest` (5) — end-to-end CloudSim conformance for one trial,
  conformance across all four algorithms on both workloads, determinism across repeated
  runs, CSV artifact consistency of a small experiment suite, CLI option parsing.

## 9. Notes and limitations

* All tasks are independent, have no I/O or network file transfer (no SAN), and arrive
  at time 0; the study therefore isolates placement and ordering decisions.
* VMs are heterogeneous only in CPU speed; RAM, bandwidth and storage are uniform.
* CloudSim's discrete-event accounting introduces sub-second rounding differences
  relative to the analytical plan; the report discusses the cause and the 1.0 s
  conformance bound in detail.
* Min-Min and other list-scheduling heuristics are discussed in the report as related
  work and future extension.
