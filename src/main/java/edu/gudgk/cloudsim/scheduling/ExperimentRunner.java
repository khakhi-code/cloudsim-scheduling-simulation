package edu.gudgk.cloudsim.scheduling;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

/**
 * Runs the complete three-part experiment suite and writes CSV artifacts:
 *
 * <ol>
 *   <li><b>E1_balanced</b>: 40 tasks, 4 heterogeneous VMs, balanced workload, 30 seeds;</li>
 *   <li><b>E2_skewed</b>: 40 tasks, 4 heterogeneous VMs, heavy-tail workload, 30 seeds;</li>
 *   <li><b>E3_scalability</b>: 20/40/60/80/100 tasks, 4 VMs, heavy-tail workload, 15 seeds each.</li>
 * </ol>
 */
public final class ExperimentRunner {

    public static final String EXP_BALANCED = "E1_balanced";
    public static final String EXP_SKEWED = "E2_skewed";
    public static final String EXP_SCALABILITY = "E3_scalability";

    public static final int DEFAULT_TRIALS = 30;
    public static final int DEFAULT_SCALABILITY_TRIALS = 15;
    public static final int DEFAULT_VM_COUNT = 4;
    public static final int BALANCED_TASKS = 40;
    public static final int SKEWED_TASKS = 40;
    public static final int[] SCALABILITY_TASK_COUNTS = {20, 40, 60, 80, 100};

    public static final String TRIALS_FILE = "trials.csv";
    public static final String SUMMARY_FILE = "summary.csv";
    public static final String SAMPLE_BALANCED_FILE = "sample_balanced_40tasks_seed1.csv";
    public static final String SAMPLE_SKEWED_FILE = "sample_skewed_40tasks_seed1.csv";
    public static final String SAMPLE_VM_LOADS_FILE = "sample_vm_loads_skewed_seed1.csv";

    private final Path resultsDir;
    private final int trials;
    private final int scalabilityTrials;
    private final CloudSimExecutor executor;

    public ExperimentRunner(Path resultsDir, int trials, int scalabilityTrials) {
        this(resultsDir, trials, scalabilityTrials, new CloudSimExecutor());
    }

    public ExperimentRunner(Path resultsDir, int trials, int scalabilityTrials, CloudSimExecutor executor) {
        if (resultsDir == null) {
            throw new IllegalArgumentException("Results directory must not be null");
        }
        if (trials < 1) {
            throw new IllegalArgumentException("Number of trials must be at least 1");
        }
        if (scalabilityTrials < 1) {
            throw new IllegalArgumentException("Number of scalability trials must be at least 1");
        }
        if (executor == null) {
            throw new IllegalArgumentException("Executor must not be null");
        }
        this.resultsDir = resultsDir;
        this.trials = trials;
        this.scalabilityTrials = scalabilityTrials;
        this.executor = executor;
    }

    public RunSummary run() throws IOException {
        long startNanos = System.nanoTime();
        Files.createDirectories(resultsDir);

        List<TrialResult> allTrials = new ArrayList<TrialResult>();
        List<SummaryRow> summaryRows = new ArrayList<SummaryRow>();

        runGroup(EXP_BALANCED, WorkloadGenerator.BALANCED, BALANCED_TASKS, DEFAULT_VM_COUNT,
                trials, allTrials, summaryRows);
        runGroup(EXP_SKEWED, WorkloadGenerator.SKEWED, SKEWED_TASKS, DEFAULT_VM_COUNT,
                trials, allTrials, summaryRows);
        for (int taskCount : SCALABILITY_TASK_COUNTS) {
            runGroup(EXP_SCALABILITY, WorkloadGenerator.SKEWED, taskCount, DEFAULT_VM_COUNT,
                    scalabilityTrials, allTrials, summaryRows);
        }

        List<String> generated = new ArrayList<String>();
        generated.add(writeTrials(allTrials));
        generated.add(writeSummary(summaryRows));

        generated.add(writeSampleSchedule(allTrials, EXP_BALANCED, BALANCED_TASKS, 1L,
                SAMPLE_BALANCED_FILE));
        generated.add(writeSampleSchedule(allTrials, EXP_SKEWED, SKEWED_TASKS, 1L,
                SAMPLE_SKEWED_FILE));
        generated.add(writeSampleVmLoads(allTrials, EXP_SKEWED, SKEWED_TASKS, 1L));

        long elapsedMillis = (System.nanoTime() - startNanos) / 1_000_000L;
        return new RunSummary(resultsDir, allTrials, summaryRows, elapsedMillis, generated);
    }

    private void runGroup(String experiment, String scenario, int taskCount, int vmCount, int trialCount,
                          List<TrialResult> allTrials, List<SummaryRow> summaryRows) {
        for (Algorithm algorithm : Algorithm.values()) {
            List<TrialResult> group = new ArrayList<TrialResult>(trialCount);
            for (int seed = 1; seed <= trialCount; seed++) {
                // Regenerate the same workload for every algorithm and every seed.
                List<TaskSpec> tasks = WorkloadGenerator.generate(scenario, taskCount, seed);
                List<VmSpec> vms = VmSpec.heterogeneous(vmCount);
                TrialRequest request = new TrialRequest(experiment, scenario, algorithm, seed, tasks, vms);
                TrialResult result = executor.run(request);
                group.add(result);
                allTrials.add(result);
            }
            summaryRows.add(SummaryRow.from(group));
        }
    }

    private String writeTrials(List<TrialResult> trials) throws IOException {
        List<String> lines = new ArrayList<String>(trials.size() + 1);
        lines.add(CsvSupport.row("experiment", "scenario", "algorithm", "seed", "tasks", "vms",
                "makespan_s", "avg_turnaround_s", "avg_waiting_s", "avg_execution_s",
                "throughput_tasks_per_s", "utilization_pct", "load_imbalance_pct",
                "total_vm_load_s", "plan_makespan_s", "max_timing_deviation_s", "clock_at_end_s",
                "completed_tasks", "status"));
        for (TrialResult t : trials) {
            lines.add(CsvSupport.row(t.getExperiment(), t.getScenario(), t.getAlgorithm().getCode(),
                    Long.toString(t.getSeed()), Integer.toString(t.getTaskCount()), Integer.toString(t.getVmCount()),
                    CsvSupport.fmt(t.getMakespan()), CsvSupport.fmt(t.getAvgTurnaround()),
                    CsvSupport.fmt(t.getAvgWaiting()), CsvSupport.fmt(t.getAvgExecution()),
                    CsvSupport.fmt(t.getThroughput()), CsvSupport.fmt(t.getUtilizationPct()),
                    CsvSupport.fmt(t.getLoadImbalancePct()), CsvSupport.fmt(t.getTotalVmLoadSeconds()),
                    CsvSupport.fmt(t.getPlanMakespan()), CsvSupport.fmt(t.getMaxTimingDeviation()),
                    CsvSupport.fmt(t.getClockAtEnd()), Integer.toString(t.getObservations().size()), "SUCCESS"));
        }
        Path file = resultsDir.resolve(TRIALS_FILE);
        Files.write(file, lines, StandardCharsets.UTF_8);
        return TRIALS_FILE;
    }

    private String writeSummary(List<SummaryRow> rows) throws IOException {
        List<String> lines = new ArrayList<String>(rows.size() + 1);
        lines.add(CsvSupport.row("experiment", "scenario", "algorithm", "tasks", "vms", "trials",
                "makespan_mean_s", "makespan_std_s", "makespan_min_s", "makespan_max_s",
                "turnaround_mean_s", "turnaround_std_s",
                "waiting_mean_s", "waiting_std_s",
                "throughput_mean_tasks_per_s", "throughput_std_tasks_per_s",
                "utilization_mean_pct", "utilization_std_pct",
                "load_imbalance_mean_pct", "load_imbalance_std_pct",
                "worst_timing_deviation_s"));
        for (SummaryRow r : rows) {
            lines.add(CsvSupport.row(r.getExperiment(), r.getScenario(), r.getAlgorithm().getCode(),
                    Integer.toString(r.getTaskCount()), Integer.toString(r.getVmCount()), Integer.toString(r.getTrials()),
                    CsvSupport.fmt(r.getMakespan().getMean()), CsvSupport.fmt(r.getMakespan().getStd()),
                    CsvSupport.fmt(r.getMakespan().getMin()), CsvSupport.fmt(r.getMakespan().getMax()),
                    CsvSupport.fmt(r.getTurnaround().getMean()), CsvSupport.fmt(r.getTurnaround().getStd()),
                    CsvSupport.fmt(r.getWaiting().getMean()), CsvSupport.fmt(r.getWaiting().getStd()),
                    CsvSupport.fmt(r.getThroughput().getMean()), CsvSupport.fmt(r.getThroughput().getStd()),
                    CsvSupport.fmt(r.getUtilization().getMean()), CsvSupport.fmt(r.getUtilization().getStd()),
                    CsvSupport.fmt(r.getImbalance().getMean()), CsvSupport.fmt(r.getImbalance().getStd()),
                    CsvSupport.fmt(r.getMaxTimingDeviation())));
        }
        Path file = resultsDir.resolve(SUMMARY_FILE);
        Files.write(file, lines, StandardCharsets.UTF_8);
        return SUMMARY_FILE;
    }

    private String writeSampleSchedule(List<TrialResult> allTrials, String experiment, int taskCount,
                                       long seed, String fileName) throws IOException {
        List<String> lines = new ArrayList<String>();
        lines.add(CsvSupport.row("scenario", "algorithm", "task_count", "seed", "task_id", "length_mi",
                "vm_id", "vm_mips", "submission_time_s", "start_time_s", "finish_time_s",
                "waiting_time_s", "turnaround_time_s", "execution_time_s", "status"));
        boolean found = false;
        for (TrialResult trial : allTrials) {
            if (trial.getExperiment().equals(experiment) && trial.getTaskCount() == taskCount
                    && trial.getSeed() == seed) {
                found = true;
                for (TaskObservation o : trial.getObservations()) {
                    lines.add(CsvSupport.row(trial.getScenario(), trial.getAlgorithm().getCode(),
                            Integer.toString(taskCount), Long.toString(seed), Integer.toString(o.getTaskId()),
                            Long.toString(o.getLengthMi()), Integer.toString(o.getVmId()), CsvSupport.fmt(o.getVmMips()),
                            CsvSupport.fmt(o.getSubmissionTime()), CsvSupport.fmt(o.getStartTime()),
                            CsvSupport.fmt(o.getFinishTime()), CsvSupport.fmt(o.getWaitingTime()),
                            CsvSupport.fmt(o.getTurnaroundTime()), CsvSupport.fmt(o.getExecutionTime()),
                            o.getStatus()));
                }
            }
        }
        if (!found) {
            throw new IllegalStateException("No trial found for sample schedule " + experiment + " seed " + seed);
        }
        Path file = resultsDir.resolve(fileName);
        Files.write(file, lines, StandardCharsets.UTF_8);
        return fileName;
    }

    private String writeSampleVmLoads(List<TrialResult> allTrials, String experiment, int taskCount,
                                      long seed) throws IOException {
        List<String> lines = new ArrayList<String>();
        lines.add(CsvSupport.row("experiment", "scenario", "algorithm", "tasks", "seed", "vm_id", "vm_mips",
                "tasks_assigned", "busy_time_s", "load_share_pct"));
        boolean found = false;
        for (TrialResult trial : allTrials) {
            if (trial.getExperiment().equals(experiment) && trial.getTaskCount() == taskCount
                    && trial.getSeed() == seed) {
                found = true;
                double totalLoad = trial.getTotalVmLoadSeconds();
                for (VmLoad load : trial.getVmLoads()) {
                    double sharePct = totalLoad > 0.0 ? load.getBusyTimeSeconds() / totalLoad * 100.0 : 0.0;
                    lines.add(CsvSupport.row(trial.getExperiment(), trial.getScenario(), trial.getAlgorithm().getCode(),
                            Integer.toString(taskCount), Long.toString(seed), Integer.toString(load.getVmId()),
                            CsvSupport.fmt(load.getMips()), Integer.toString(load.getTaskCount()),
                            CsvSupport.fmt(load.getBusyTimeSeconds()), CsvSupport.fmt(sharePct)));
                }
            }
        }
        if (!found) {
            throw new IllegalStateException("No trial found for VM-load sample");
        }
        Path file = resultsDir.resolve(SAMPLE_VM_LOADS_FILE);
        Files.write(file, lines, StandardCharsets.UTF_8);
        return SAMPLE_VM_LOADS_FILE;
    }
}
