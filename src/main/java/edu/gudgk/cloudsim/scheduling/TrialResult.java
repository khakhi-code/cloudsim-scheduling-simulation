package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Complete outcome of one simulated trial.
 */
public final class TrialResult {

    private final String experiment;
    private final String scenario;
    private final Algorithm algorithm;
    private final long seed;
    private final int taskCount;
    private final int vmCount;

    private final double makespan;
    private final double avgTurnaround;
    private final double avgWaiting;
    private final double avgExecution;
    private final double throughput;
    private final double utilizationPct;
    private final double loadImbalancePct;
    private final double totalVmLoadSeconds;

    private final double planMakespan;
    private final double maxTimingDeviation;
    private final double clockAtEnd;

    private final List<TaskObservation> observations;
    private final List<VmLoad> vmLoads;

    public TrialResult(String experiment, String scenario, Algorithm algorithm, long seed,
                       int taskCount, int vmCount,
                       double makespan, double avgTurnaround, double avgWaiting, double avgExecution,
                       double throughput, double utilizationPct, double loadImbalancePct,
                       double totalVmLoadSeconds, double planMakespan, double maxTimingDeviation,
                       double clockAtEnd, List<TaskObservation> observations, List<VmLoad> vmLoads) {
        this.experiment = experiment;
        this.scenario = scenario;
        this.algorithm = algorithm;
        this.seed = seed;
        this.taskCount = taskCount;
        this.vmCount = vmCount;
        this.makespan = makespan;
        this.avgTurnaround = avgTurnaround;
        this.avgWaiting = avgWaiting;
        this.avgExecution = avgExecution;
        this.throughput = throughput;
        this.utilizationPct = utilizationPct;
        this.loadImbalancePct = loadImbalancePct;
        this.totalVmLoadSeconds = totalVmLoadSeconds;
        this.planMakespan = planMakespan;
        this.maxTimingDeviation = maxTimingDeviation;
        this.clockAtEnd = clockAtEnd;

        List<TaskObservation> obs = new ArrayList<TaskObservation>(observations);
        Collections.sort(obs, new Comparator<TaskObservation>() {
            @Override
            public int compare(TaskObservation a, TaskObservation b) {
                return Integer.compare(a.getTaskId(), b.getTaskId());
            }
        });
        this.observations = Collections.unmodifiableList(obs);
        this.vmLoads = Collections.unmodifiableList(new ArrayList<VmLoad>(vmLoads));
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

    public long getSeed() {
        return seed;
    }

    public int getTaskCount() {
        return taskCount;
    }

    public int getVmCount() {
        return vmCount;
    }

    /** Maximum completion time over all tasks (seconds). */
    public double getMakespan() {
        return makespan;
    }

    /** Mean of (finish - submission) over all tasks (seconds). */
    public double getAvgTurnaround() {
        return avgTurnaround;
    }

    /** Mean of (start - submission) over all tasks (seconds). */
    public double getAvgWaiting() {
        return avgWaiting;
    }

    /** Mean of (finish - start) over all tasks (seconds). */
    public double getAvgExecution() {
        return avgExecution;
    }

    /** Tasks completed per simulated second (taskCount / makespan). */
    public double getThroughput() {
        return throughput;
    }

    /** Total VM busy time divided by (number of VMs * makespan), in percent. */
    public double getUtilizationPct() {
        return utilizationPct;
    }

    /** (max VM busy time - mean VM busy time) / mean VM busy time, in percent. */
    public double getLoadImbalancePct() {
        return loadImbalancePct;
    }

    public double getTotalVmLoadSeconds() {
        return totalVmLoadSeconds;
    }

    public double getPlanMakespan() {
        return planMakespan;
    }

    /** Largest absolute difference between planned and observed start/finish times (seconds). */
    public double getMaxTimingDeviation() {
        return maxTimingDeviation;
    }

    public double getClockAtEnd() {
        return clockAtEnd;
    }

    public List<TaskObservation> getObservations() {
        return observations;
    }

    public List<VmLoad> getVmLoads() {
        return vmLoads;
    }
}
