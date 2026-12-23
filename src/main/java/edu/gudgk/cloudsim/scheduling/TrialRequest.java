package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Input of one CloudSim trial (one algorithm on one workload instance).
 */
public final class TrialRequest {

    private final String experiment;
    private final String scenario;
    private final Algorithm algorithm;
    private final long seed;
    private final List<TaskSpec> tasks;
    private final List<VmSpec> vms;

    public TrialRequest(String experiment, String scenario, Algorithm algorithm, long seed,
                        List<TaskSpec> tasks, List<VmSpec> vms) {
        if (experiment == null || experiment.trim().isEmpty()) {
            throw new IllegalArgumentException("Experiment id must not be empty");
        }
        if (scenario == null || scenario.trim().isEmpty()) {
            throw new IllegalArgumentException("Scenario must not be empty");
        }
        if (algorithm == null) {
            throw new IllegalArgumentException("Algorithm must not be null");
        }
        if (tasks == null || tasks.isEmpty()) {
            throw new IllegalArgumentException("Task list must not be empty");
        }
        if (vms == null || vms.isEmpty()) {
            throw new IllegalArgumentException("VM list must not be empty");
        }
        this.experiment = experiment;
        this.scenario = scenario;
        this.algorithm = algorithm;
        this.seed = seed;
        this.tasks = Collections.unmodifiableList(new ArrayList<TaskSpec>(tasks));
        this.vms = Collections.unmodifiableList(new ArrayList<VmSpec>(vms));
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

    public List<TaskSpec> getTasks() {
        return tasks;
    }

    public List<VmSpec> getVms() {
        return vms;
    }
}
