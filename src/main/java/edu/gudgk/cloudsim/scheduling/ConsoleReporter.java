package edu.gudgk.cloudsim.scheduling;

import java.io.PrintStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Prints human-readable experiment tables to the console.
 */
public final class ConsoleReporter {

    private ConsoleReporter() {
    }

    public static void print(PrintStream out, RunSummary summary) {
        out.println("==========================================================================================");
        out.println(" Cloud Task Scheduling Simulation using CloudSim 3.0.3");
        out.println(" Algorithms: FCFS, Round Robin, SJF, LJF (Longest Processing Time first)");
        out.println(" VMs: 4 heterogeneous instances (1000, 1500, 2000, 2500 MIPS), 1 PE each");
        out.println(" Workloads: balanced (2,000-12,000 MI) and skewed (75% short, 25% heavy)");
        out.println("==========================================================================================");
        out.println();

        List<SummaryRow> rows = summary.getSummaryRows();

        printFixedExperiment(out, rows, ExperimentRunner.EXP_BALANCED,
                "Experiment 1 - Balanced random workload (40 tasks, 4 VMs)");
        printFixedExperiment(out, rows, ExperimentRunner.EXP_SKEWED,
                "Experiment 2 - Skewed heavy-tail workload (40 tasks, 4 VMs)");
        printScalability(out, rows);

        out.println("------------------------------------------------------------------------------------------");
        out.printf(Locale.US, "Simulation completed: %d trials in %.2f s.%n",
                summary.getTrials().size(), summary.getElapsedMillis() / 1000.0);
        out.println("All Cloudlets finished with status SUCCESS.");
        out.printf(Locale.US,
                "Verification: max |observed - planned| timing deviation = %.6f s (tolerance %.6f s).%n",
                summary.getMaxTimingDeviation(), CloudSimExecutor.TIMING_TOLERANCE_SECONDS);
        out.println("All assignments, per-VM FIFO queue orders and Cloudlet completion statuses matched the plan.");
        out.println("Generated files in " + summary.getResultsDir() + ":");
        for (String file : summary.getGeneratedFiles()) {
            out.println("  - " + file);
        }
        out.println("==========================================================================================");
    }

    private static void printFixedExperiment(PrintStream out, List<SummaryRow> rows,
                                             String experiment, String title) {
        List<SummaryRow> group = new ArrayList<SummaryRow>();
        for (SummaryRow row : rows) {
            if (row.getExperiment().equals(experiment)) {
                group.add(row);
            }
        }
        if (group.isEmpty()) {
            return;
        }
        SummaryRow first = group.get(0);

        out.println(title);
        out.printf(Locale.US, "Trials per algorithm: %d (seeds 1..%d)%n", first.getTrials(), first.getTrials());
        out.println();
        out.printf(Locale.US, "%-12s %-17s %-17s %-17s %-17s %-17s %-17s%n",
                "Algorithm", "Makespan (s)", "Turnaround (s)", "Waiting (s)",
                "Throughput(t/s)", "Utilization(%)", "Imbalance(%)");
        out.println("------------------------------------------------------------------------------------------");
        for (SummaryRow row : group) {
            out.printf(Locale.US, "%-12s %-17s %-17s %-17s %-17s %-17s %-17s%n",
                    label(row.getAlgorithm()),
                    meanStd(row.getMakespan()), meanStd(row.getTurnaround()), meanStd(row.getWaiting()),
                    meanStd(row.getThroughput()), meanStd(row.getUtilization()), meanStd(row.getImbalance()));
        }
        out.println();

        SummaryRow bestMakespan = null;
        SummaryRow worstMakespan = null;
        SummaryRow bestTurnaround = null;
        for (SummaryRow row : group) {
            if (bestMakespan == null || row.getMakespan().getMean() < bestMakespan.getMakespan().getMean()) {
                bestMakespan = row;
            }
            if (worstMakespan == null || row.getMakespan().getMean() > worstMakespan.getMakespan().getMean()) {
                worstMakespan = row;
            }
            if (bestTurnaround == null || row.getTurnaround().getMean() < bestTurnaround.getTurnaround().getMean()) {
                bestTurnaround = row;
            }
        }
        double reduction = (worstMakespan.getMakespan().getMean() - bestMakespan.getMakespan().getMean())
                / worstMakespan.getMakespan().getMean() * 100.0;

        out.printf(Locale.US, "  Lowest makespan: %s (%.2f s); lowest average turnaround: %s (%.2f s).%n",
                label(bestMakespan.getAlgorithm()), bestMakespan.getMakespan().getMean(),
                label(bestTurnaround.getAlgorithm()), bestTurnaround.getTurnaround().getMean());
        out.printf(Locale.US, "  %s reduces makespan by %.1f%% compared with %s.%n",
                label(bestMakespan.getAlgorithm()), reduction, label(worstMakespan.getAlgorithm()));
        out.println();
    }

    private static void printScalability(PrintStream out, List<SummaryRow> rows) {
        List<SummaryRow> group = new ArrayList<SummaryRow>();
        for (SummaryRow row : rows) {
            if (row.getExperiment().equals(ExperimentRunner.EXP_SCALABILITY)) {
                group.add(row);
            }
        }
        if (group.isEmpty()) {
            return;
        }
        out.println("Experiment 3 - Scalability under skewed workload (4 VMs, varying number of tasks)");
        out.printf(Locale.US, "Trials per algorithm and task count: %d (seeds 1..%d)%n",
                group.get(0).getTrials(), group.get(0).getTrials());
        out.println();
        out.printf(Locale.US, "%-7s %-12s %-17s %-17s %-17s %-17s%n",
                "Tasks", "Algorithm", "Makespan (s)", "Turnaround (s)", "Waiting (s)", "Throughput(t/s)");
        out.println("------------------------------------------------------------------------------------------");
        int previousTasks = -1;
        for (SummaryRow row : group) {
            if (previousTasks != -1 && row.getTaskCount() != previousTasks) {
                out.println();
            }
            out.printf(Locale.US, "%-7d %-12s %-17s %-17s %-17s %-17s%n",
                    row.getTaskCount(), label(row.getAlgorithm()), meanStd(row.getMakespan()),
                    meanStd(row.getTurnaround()), meanStd(row.getWaiting()), meanStd(row.getThroughput()));
            previousTasks = row.getTaskCount();
        }
        out.println();
    }

    private static String label(Algorithm algorithm) {
        switch (algorithm) {
            case ROUND_ROBIN:
                return "Round Robin";
            case LJF:
                return "LJF (LPT)";
            case SJF:
                return "SJF";
            case FCFS:
                return "FCFS";
            default:
                return algorithm.getCode();
        }
    }

    private static String meanStd(MetricStats stats) {
        return String.format(Locale.US, "%.2f +/- %.2f", stats.getMean(), stats.getStd());
    }
}
