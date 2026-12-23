package edu.gudgk.cloudsim.scheduling;

import java.util.List;

/**
 * Aggregated metrics for one experimental group
 * (experiment, scenario, task count, number of VMs, algorithm).
 */
public final class SummaryRow {

    private final String experiment;
    private final String scenario;
    private final Algorithm algorithm;
    private final int taskCount;
    private final int vmCount;
    private final int trials;
    private final MetricStats makespan;
    private final MetricStats turnaround;
    private final MetricStats waiting;
    private final MetricStats throughput;
    private final MetricStats utilization;
    private final MetricStats imbalance;
    private final double maxTimingDeviation;

    private SummaryRow(String experiment, String scenario, Algorithm algorithm, int taskCount, int vmCount,
                       int trials, MetricStats makespan, MetricStats turnaround, MetricStats waiting,
                       MetricStats throughput, MetricStats utilization, MetricStats imbalance,
                       double maxTimingDeviation) {
        this.experiment = experiment;
        this.scenario = scenario;
        this.algorithm = algorithm;
        this.taskCount = taskCount;
        this.vmCount = vmCount;
        this.trials = trials;
        this.makespan = makespan;
        this.turnaround = turnaround;
        this.waiting = waiting;
        this.throughput = throughput;
        this.utilization = utilization;
        this.imbalance = imbalance;
        this.maxTimingDeviation = maxTimingDeviation;
    }

    public static SummaryRow from(List<TrialResult> group) {
        if (group == null || group.isEmpty()) {
            throw new IllegalArgumentException("Summary group must not be empty");
        }
        TrialResult first = group.get(0);
        int n = group.size();
        double[] makespan = new double[n];
        double[] turnaround = new double[n];
        double[] waiting = new double[n];
        double[] throughput = new double[n];
        double[] utilization = new double[n];
        double[] imbalance = new double[n];
        double maxDeviation = 0.0;

        for (int i = 0; i < n; i++) {
            TrialResult r = group.get(i);
            if (!first.getExperiment().equals(r.getExperiment())
                    || !first.getScenario().equals(r.getScenario())
                    || first.getAlgorithm() != r.getAlgorithm()
                    || first.getTaskCount() != r.getTaskCount()
                    || first.getVmCount() != r.getVmCount()) {
                throw new IllegalArgumentException("All trials in a summary group must share the same configuration");
            }
            makespan[i] = r.getMakespan();
            turnaround[i] = r.getAvgTurnaround();
            waiting[i] = r.getAvgWaiting();
            throughput[i] = r.getThroughput();
            utilization[i] = r.getUtilizationPct();
            imbalance[i] = r.getLoadImbalancePct();
            maxDeviation = Math.max(maxDeviation, r.getMaxTimingDeviation());
        }

        return new SummaryRow(first.getExperiment(), first.getScenario(), first.getAlgorithm(),
                first.getTaskCount(), first.getVmCount(), n,
                MetricStats.of(makespan), MetricStats.of(turnaround), MetricStats.of(waiting),
                MetricStats.of(throughput), MetricStats.of(utilization), MetricStats.of(imbalance),
                maxDeviation);
    }

    public String getExperiment() {
        return experiment;
    }

    public String getScenario() {
        return scenario;
    }

    public Algorithm getAlgorithm() {
        return algorithm;
    }

    public int getTaskCount() {
        return taskCount;
    }

    public int getVmCount() {
        return vmCount;
    }

    public int getTrials() {
        return trials;
    }

    public MetricStats getMakespan() {
        return makespan;
    }

    public MetricStats getTurnaround() {
        return turnaround;
    }

    public MetricStats getWaiting() {
        return waiting;
    }

    public MetricStats getThroughput() {
        return throughput;
    }

    public MetricStats getUtilization() {
        return utilization;
    }

    public MetricStats getImbalance() {
        return imbalance;
    }

    public double getMaxTimingDeviation() {
        return maxTimingDeviation;
    }
}
