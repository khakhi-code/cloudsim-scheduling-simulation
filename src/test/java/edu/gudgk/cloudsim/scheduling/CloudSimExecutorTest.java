package edu.gudgk.cloudsim.scheduling;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.io.TempDir;

/**
 * End-to-end tests that run the real CloudSim 3.0.3 engine and check the
 * conformance between the analytical schedule and the observed execution.
 */
class CloudSimExecutorTest {

    private static final double EPS = 1e-9;

    @Test
    void singleTrialConformsToTheAnalyticalPlan() {
        List<TaskSpec> tasks = WorkloadGenerator.generate(WorkloadGenerator.BALANCED, 40, 1L);
        List<VmSpec> vms = VmSpec.heterogeneous(ExperimentRunner.DEFAULT_VM_COUNT);
        Algorithm algorithm = Algorithm.FCFS;
        TrialRequest request = new TrialRequest(ExperimentRunner.EXP_BALANCED,
                WorkloadGenerator.BALANCED, algorithm, 1L, tasks, vms);

        TrialResult result = new CloudSimExecutor().run(request);
        SchedulePlan plan = new SchedulePlanner().plan(algorithm, tasks, vms);

        assertEquals(40, result.getTaskCount());
        assertEquals(4, result.getVmCount());
        assertEquals(40, result.getObservations().size());
        assertEquals(ExperimentRunner.EXP_BALANCED, result.getExperiment());
        assertEquals(WorkloadGenerator.BALANCED, result.getScenario());
        assertEquals(algorithm, result.getAlgorithm());
        assertEquals(1L, result.getSeed());
        assertEquals(plan.getMakespan(), result.getPlanMakespan(), EPS);
        assertTrue(result.getMaxTimingDeviation() <= CloudSimExecutor.TIMING_TOLERANCE_SECONDS,
                "Timing deviation " + result.getMaxTimingDeviation() + " exceeds tolerance");
        assertTrue(Math.abs(result.getMakespan() - result.getPlanMakespan())
                        <= CloudSimExecutor.TIMING_TOLERANCE_SECONDS,
                "Makespan differs from the plan by more than the conformance tolerance");

        double minSubmission = Double.POSITIVE_INFINITY;
        for (TaskObservation observation : result.getObservations()) {
            assertEquals("SUCCESS", observation.getStatus());
            minSubmission = Math.min(minSubmission, observation.getSubmissionTime());
            Assignment planned = plan.assignmentForTask(observation.getTaskId());
            assertEquals(planned.getVmId(), observation.getVmId(),
                    "Task " + observation.getTaskId() + " ran on the wrong VM");
            assertTrue(observation.getStartTime() >= observation.getSubmissionTime() - EPS);
            assertTrue(observation.getFinishTime() >= observation.getStartTime() - EPS);
            assertEquals(observation.getWaitingTime(),
                    observation.getStartTime() - observation.getSubmissionTime(), EPS);
            assertEquals(observation.getTurnaroundTime(),
                    observation.getFinishTime() - observation.getSubmissionTime(), EPS);
            assertEquals(observation.getExecutionTime(),
                    observation.getFinishTime() - observation.getStartTime(), EPS);
        }

        // Metrics must be reproducible from the raw CloudSim observations.
        double maxFinish = 0.0;
        double sumTurnaround = 0.0;
        double sumWaiting = 0.0;
        double totalLoad = 0.0;
        double[] loadPerVm = new double[4];
        int[] countPerVm = new int[4];
        for (TaskObservation observation : result.getObservations()) {
            assertEquals(minSubmission, observation.getSubmissionTime(), EPS,
                    "All tasks must share the same submission time");
            maxFinish = Math.max(maxFinish, observation.getFinishTime());
            sumTurnaround += observation.getTurnaroundTime();
            sumWaiting += observation.getWaitingTime();
            totalLoad += observation.getExecutionTime();
            loadPerVm[observation.getVmId()] += observation.getExecutionTime();
            countPerVm[observation.getVmId()]++;
        }
        double makespan = maxFinish - minSubmission;
        assertEquals(makespan, result.getMakespan(), 1e-6);
        assertEquals(sumTurnaround / 40.0, result.getAvgTurnaround(), 1e-6);
        assertEquals(sumWaiting / 40.0, result.getAvgWaiting(), 1e-6);
        assertEquals(40.0 / makespan, result.getThroughput(), 1e-6);
        assertEquals(totalLoad, result.getTotalVmLoadSeconds(), 1e-6);

        double maxLoad = 0.0;
        double minLoad = Double.POSITIVE_INFINITY;
        for (VmLoad load : result.getVmLoads()) {
            assertEquals(loadPerVm[load.getVmId()], load.getBusyTimeSeconds(), 1e-6);
            assertEquals(countPerVm[load.getVmId()], load.getTaskCount());
            maxLoad = Math.max(maxLoad, load.getBusyTimeSeconds());
            minLoad = Math.min(minLoad, load.getBusyTimeSeconds());
        }
        double avgLoad = totalLoad / 4.0;
        assertEquals((maxLoad - avgLoad) / avgLoad * 100.0, result.getLoadImbalancePct(), 1e-6);
        assertEquals(totalLoad / (4.0 * makespan) * 100.0, result.getUtilizationPct(), 1e-6);
        assertTrue(minLoad >= 0.0);
    }

    @Test
    void allAlgorithmsConformOnBothWorkloads() {
        for (String scenario : new String[]{WorkloadGenerator.BALANCED, WorkloadGenerator.SKEWED}) {
            for (long seed = 1; seed <= 2; seed++) {
                List<TaskSpec> tasks = WorkloadGenerator.generate(scenario, 40, seed);
                List<VmSpec> vms = VmSpec.heterogeneous(4);
                for (Algorithm algorithm : Algorithm.values()) {
                    TrialRequest request = new TrialRequest("test", scenario, algorithm, seed, tasks, vms);
                    TrialResult result = new CloudSimExecutor().run(request);

                    assertEquals(40, result.getObservations().size(), scenario + "/" + algorithm);
                    assertEquals(40.0 / result.getMakespan(), result.getThroughput(), 1e-6);
                    assertTrue(result.getMaxTimingDeviation() <= CloudSimExecutor.TIMING_TOLERANCE_SECONDS,
                            scenario + " seed " + seed + " " + algorithm + " deviation "
                                    + result.getMaxTimingDeviation());
                    assertTrue(result.getLoadImbalancePct() >= -1e-9,
                            "Load imbalance cannot be negative");
                    assertTrue(result.getUtilizationPct() > 0.0 && result.getUtilizationPct() <= 100.0 + 1e-6,
                            "Utilization must be in (0, 100]");

                    int[] tasksPerVm = new int[4];
                    double[] busyPerVm = new double[4];
                    for (TaskObservation observation : result.getObservations()) {
                        assertEquals("SUCCESS", observation.getStatus());
                        tasksPerVm[observation.getVmId()]++;
                        busyPerVm[observation.getVmId()] += observation.getExecutionTime();
                    }
                    int totalTasks = 0;
                    for (int vm = 0; vm < 4; vm++) {
                        totalTasks += tasksPerVm[vm];
                        VmLoad load = result.getVmLoads().get(vm);
                        assertEquals(vm, load.getVmId());
                        assertEquals(tasksPerVm[vm], load.getTaskCount());
                        assertEquals(busyPerVm[vm], load.getBusyTimeSeconds(), 1e-6);
                    }
                    assertEquals(40, totalTasks);
                }
            }
        }
    }

    @Test
    void repeatedTrialsAreDeterministic() {
        List<TaskSpec> tasks = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, 11L);
        List<VmSpec> vms = VmSpec.heterogeneous(4);
        TrialRequest request = new TrialRequest(ExperimentRunner.EXP_SKEWED,
                WorkloadGenerator.SKEWED, Algorithm.LJF, 11L, tasks, vms);

        TrialResult first = new CloudSimExecutor().run(request);
        TrialResult second = new CloudSimExecutor().run(request);

        assertEquals(first.getMakespan(), second.getMakespan(), 0.0);
        assertEquals(first.getPlanMakespan(), second.getPlanMakespan(), 0.0);
        assertEquals(first.getAvgTurnaround(), second.getAvgTurnaround(), 0.0);
        assertEquals(first.getAvgWaiting(), second.getAvgWaiting(), 0.0);
        assertEquals(first.getThroughput(), second.getThroughput(), 0.0);
        assertEquals(first.getUtilizationPct(), second.getUtilizationPct(), 0.0);
        assertEquals(first.getLoadImbalancePct(), second.getLoadImbalancePct(), 0.0);
        assertEquals(first.getMaxTimingDeviation(), second.getMaxTimingDeviation(), 0.0);
        assertEquals(first.getObservations().size(), second.getObservations().size());
        for (int i = 0; i < first.getObservations().size(); i++) {
            TaskObservation a = first.getObservations().get(i);
            TaskObservation b = second.getObservations().get(i);
            assertEquals(a.getTaskId(), b.getTaskId());
            assertEquals(a.getVmId(), b.getVmId());
            assertEquals(a.getStartTime(), b.getStartTime(), 0.0);
            assertEquals(a.getFinishTime(), b.getFinishTime(), 0.0);
        }
    }

    @Test
    void experimentRunnerWritesConsistentArtifacts(@TempDir Path tempDir) throws IOException {
        RunSummary run = new ExperimentRunner(tempDir, 1, 1).run();

        assertEquals(28, run.getTrials().size());   // 4 + 4 + 5 task counts * 4
        assertEquals(28, run.getSummaryRows().size());
        assertTrue(run.getMaxTimingDeviation() <= CloudSimExecutor.TIMING_TOLERANCE_SECONDS);
        for (String file : new String[]{ExperimentRunner.TRIALS_FILE, ExperimentRunner.SUMMARY_FILE,
                ExperimentRunner.SAMPLE_BALANCED_FILE, ExperimentRunner.SAMPLE_SKEWED_FILE,
                ExperimentRunner.SAMPLE_VM_LOADS_FILE}) {
            assertTrue(run.getGeneratedFiles().contains(file), "Missing generated file " + file);
            assertTrue(Files.exists(tempDir.resolve(file)), "File not written: " + file);
            assertTrue(Files.size(tempDir.resolve(file)) > 0, "File is empty: " + file);
        }

        List<String> trialLines = Files.readAllLines(tempDir.resolve(ExperimentRunner.TRIALS_FILE),
                StandardCharsets.UTF_8);
        assertEquals(1 + 28, trialLines.size());
        String trialsHeader = trialLines.get(0);
        assertTrue(trialsHeader.startsWith("experiment,scenario,algorithm,seed,tasks,vms,makespan_s,"));
        for (int i = 1; i < trialLines.size(); i++) {
            assertEquals(19, trialLines.get(i).split(",", -1).length, "Unexpected column count: " + trialLines.get(i));
            assertTrue(trialLines.get(i).endsWith(",SUCCESS"));
        }

        List<String> summaryLines = Files.readAllLines(tempDir.resolve(ExperimentRunner.SUMMARY_FILE),
                StandardCharsets.UTF_8);
        assertEquals(1 + 28, summaryLines.size());
        double worst = 0.0;
        for (int i = 1; i < summaryLines.size(); i++) {
            String[] fields = summaryLines.get(i).split(",", -1);
            assertEquals(21, fields.length, "Summary row has wrong column count: " + summaryLines.get(i));
            double deviation = Double.parseDouble(fields[20]);
            assertTrue(deviation <= CloudSimExecutor.TIMING_TOLERANCE_SECONDS,
                    "Summary reports timing deviation above tolerance: " + deviation);
            worst = Math.max(worst, deviation);
        }
        assertEquals(run.getMaxTimingDeviation(), worst, 1e-6);

        List<String> sampleLines = Files.readAllLines(tempDir.resolve(ExperimentRunner.SAMPLE_SKEWED_FILE),
                StandardCharsets.UTF_8);
        assertEquals(1 + 4 * 40, sampleLines.size()); // header + 4 algorithms * 40 tasks
        Map<String, Integer> seen = new HashMap<String, Integer>();
        for (int i = 1; i < sampleLines.size(); i++) {
            String algorithm = sampleLines.get(i).split(",", -1)[1];
            Integer previous = seen.get(algorithm);
            seen.put(algorithm, previous == null ? 1 : previous + 1);
        }
        assertEquals(4, seen.size());
        for (Algorithm algorithm : Algorithm.values()) {
            assertNotNull(seen.get(algorithm.getCode()));
            assertEquals(Integer.valueOf(40), seen.get(algorithm.getCode()));
        }

        List<String> loadLines = Files.readAllLines(tempDir.resolve(ExperimentRunner.SAMPLE_VM_LOADS_FILE),
                StandardCharsets.UTF_8);
        assertEquals(1 + 4 * 4, loadLines.size()); // header + 4 algorithms * 4 VMs
        for (int i = 1; i < loadLines.size(); i++) {
            assertEquals(10, loadLines.get(i).split(",", -1).length);
        }

        // Running the same small suite twice must give identical summary CSVs.
        Path secondDir = tempDir.resolve("second");
        new ExperimentRunner(secondDir, 1, 1).run();
        assertEquals(Files.readAllLines(tempDir.resolve(ExperimentRunner.SUMMARY_FILE), StandardCharsets.UTF_8),
                Files.readAllLines(secondDir.resolve(ExperimentRunner.SUMMARY_FILE), StandardCharsets.UTF_8));
        assertEquals(Files.readAllLines(tempDir.resolve(ExperimentRunner.TRIALS_FILE), StandardCharsets.UTF_8),
                Files.readAllLines(secondDir.resolve(ExperimentRunner.TRIALS_FILE), StandardCharsets.UTF_8));
    }

    @Test
    void cliOptionsParseExpectedArguments() {
        CliOptions defaults = CliOptions.parse(new String[0]);
        assertEquals(30, defaults.getTrials());
        assertEquals(15, defaults.getScalabilityTrials());
        assertEquals("results", defaults.getOutputDir().toString());

        CliOptions quick = CliOptions.parse(new String[]{"--quick", "--output", "out"});
        assertEquals(5, quick.getTrials());
        assertEquals(3, quick.getScalabilityTrials());
        assertEquals("out", quick.getOutputDir().toString());

        CliOptions custom = CliOptions.parse(new String[]{"--trials", "7", "--scalability-trials", "2"});
        assertEquals(7, custom.getTrials());
        assertEquals(2, custom.getScalabilityTrials());
    }
}
