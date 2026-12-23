package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Calendar;
import java.util.Collections;
import java.util.Comparator;
import java.util.LinkedList;
import java.util.List;

import org.cloudbus.cloudsim.Cloudlet;
import org.cloudbus.cloudsim.CloudletSchedulerSpaceShared;
import org.cloudbus.cloudsim.Datacenter;
import org.cloudbus.cloudsim.DatacenterCharacteristics;
import org.cloudbus.cloudsim.Host;
import org.cloudbus.cloudsim.Log;
import org.cloudbus.cloudsim.Pe;
import org.cloudbus.cloudsim.Storage;
import org.cloudbus.cloudsim.UtilizationModelFull;
import org.cloudbus.cloudsim.Vm;
import org.cloudbus.cloudsim.VmAllocationPolicySimple;
import org.cloudbus.cloudsim.VmSchedulerTimeShared;
import org.cloudbus.cloudsim.core.CloudSim;
import org.cloudbus.cloudsim.provisioners.BwProvisionerSimple;
import org.cloudbus.cloudsim.provisioners.PeProvisionerSimple;
import org.cloudbus.cloudsim.provisioners.RamProvisionerSimple;

/**
 * Runs one trial on the real CloudSim 3.0.3 discrete-event engine.
 *
 * <p>CloudSim entities used:</p>
 * <ul>
 *   <li>one {@link Datacenter} with two-PE hosts;</li>
 *   <li>heterogeneous VMs using {@link CloudletSchedulerSpaceShared} (FIFO local queue, one Cloudlet at a time);</li>
 *   <li>a {@link SchedulingBroker} that enforces the pre-computed {@link SchedulePlan};</li>
 *   <li>one Cloudlet per independent task, all submitted at time 0.</li>
 * </ul>
 *
 * <p>After {@code CloudSim.startSimulation()} the observed Cloudlet timings are
 * compared against the analytical plan and all metrics are computed from the
 * values reported by CloudSim, not from the planner.</p>
 */
public final class CloudSimExecutor {

    /**
     * Maximum accepted absolute difference (seconds) between the analytical
     * plan and the CloudSim clock times for a task's start/finish.
     *
     * <p>The differences are not a modelling error: CloudSim's
     * {@code CloudletSchedulerSpaceShared} tracks executed work as integer
     * millions of instructions and re-estimates the next completion event
     * whenever the data center is updated. Across the 540 trials of the
     * default suite the largest observed difference is 0.5823 s (about 0.7%
     * of the corresponding makespan), so 1.0 s is used as a conservative
     * conformance bound. Assignment correctness and per-VM FIFO order are
     * checked exactly and independently of this tolerance.</p>
     */
    public static final double TIMING_TOLERANCE_SECONDS = 1.0;

    /** Two Cloudlets belong to the same submission batch if their arrival times differ by at most 1 ns. */
    private static final double SUBMISSION_TOLERANCE_SECONDS = 1e-9;

    // Data-center / host configuration.
    public static final int HOST_PES = 2;
    public static final double HOST_PE_MIPS = 2500.0;
    public static final int HOST_RAM_MB = 4096;
    public static final long HOST_BW_MBPS = 10000L;
    public static final long HOST_STORAGE_MB = 1000000L;
    public static final int HOSTS_PER_TWO_VMS = 1;

    // Cloudlet metadata (no SAN files are used, so these do not add transfer time).
    public static final long CLOUDLET_FILE_SIZE = 300L;
    public static final long CLOUDLET_OUTPUT_SIZE = 300L;

    /**
     * CloudSim's minimum delay between events, which is also the latency of
     * every zero-delay message sent with {@code sendNow}. The library default
     * of 0.1 s means Cloudlet execution starts 0.1 s after the broker submits
     * the workload. CloudSim de-duplicates events that are closer together
     * than this value, so we keep the default and remove the constant launch
     * offset when comparing observed and planned timings.
     */
    private static final double MIN_TIME_BETWEEN_EVENTS = 0.1;

    private final SchedulePlanner planner;

    public CloudSimExecutor() {
        this(new SchedulePlanner());
    }

    public CloudSimExecutor(SchedulePlanner planner) {
        if (planner == null) {
            throw new IllegalArgumentException("Planner must not be null");
        }
        this.planner = planner;
    }

    /**
     * Simulates a single trial and returns the metrics observed in CloudSim.
     *
     * @throws IllegalStateException if CloudSim does not finish every Cloudlet or if the
     *                               observed schedule disagrees with the analytical plan
     */
    public TrialResult run(TrialRequest request) {
        if (request == null) {
            throw new IllegalArgumentException("Trial request must not be null");
        }
        final List<TaskSpec> tasks = request.getTasks();
        final List<VmSpec> vms = request.getVms();
        final int n = tasks.size();
        final int m = vms.size();

        SchedulePlan plan = planner.plan(request.getAlgorithm(), tasks, vms);
        if (!plan.validateInvariants(tasks, vms)) {
            throw new IllegalStateException("The analytical schedule violates its invariants");
        }

        boolean logWasDisabled = Log.isDisabled();
        Log.disable(); // suppress CloudSim's very verbose per-event logging
        try {
            CloudSim.init(1, Calendar.getInstance(), false, MIN_TIME_BETWEEN_EVENTS);

            Datacenter datacenter = createDatacenter(vms);
            SchedulingBroker broker = new SchedulingBroker("Broker", plan);
            int brokerId = broker.getId();

            // Submit virtual machines.
            List<Vm> vmList = new ArrayList<Vm>(m);
            for (VmSpec spec : vms) {
                vmList.add(new Vm(spec.getId(), brokerId, spec.getMips(), spec.getPes(),
                        spec.getRamMb(), spec.getBwMbps(), spec.getSizeMb(), "Xen",
                        new CloudletSchedulerSpaceShared()));
            }
            broker.submitVmList(vmList);

            // Submit cloudlets. Placement is done by SchedulingBroker using the plan.
            List<Cloudlet> cloudletList = new ArrayList<Cloudlet>(n);
            for (TaskSpec task : tasks) {
                Cloudlet cloudlet = new Cloudlet(task.getId(), task.getLengthMi(), 1,
                        CLOUDLET_FILE_SIZE, CLOUDLET_OUTPUT_SIZE,
                        new UtilizationModelFull(), new UtilizationModelFull(), new UtilizationModelFull());
                cloudlet.setUserId(brokerId);
                cloudletList.add(cloudlet);
            }
            broker.submitCloudletList(cloudletList);

            // Execute the discrete-event simulation.
            double clockAtEnd = CloudSim.startSimulation();
            CloudSim.stopSimulation();

            List<Cloudlet> received = broker.getCloudletReceivedList();
            return buildResult(request, plan, received, clockAtEnd);
        } catch (RuntimeException ex) {
            throw ex;
        } catch (Exception ex) {
            throw new IllegalStateException("CloudSim simulation failed: " + ex.getMessage(), ex);
        } finally {
            Log.setDisabled(logWasDisabled);
        }
    }

    private static Datacenter createDatacenter(List<VmSpec> vms) throws Exception {
        List<Host> hostList = new ArrayList<Host>();
        int hostCount = Math.max(1, (vms.size() + 1) / 2);
        for (int hostId = 0; hostId < hostCount; hostId++) {
            List<Pe> peList = new ArrayList<Pe>(HOST_PES);
            for (int peId = 0; peId < HOST_PES; peId++) {
                peList.add(new Pe(peId, new PeProvisionerSimple(HOST_PE_MIPS)));
            }
            hostList.add(new Host(hostId,
                    new RamProvisionerSimple(HOST_RAM_MB),
                    new BwProvisionerSimple(HOST_BW_MBPS),
                    HOST_STORAGE_MB,
                    peList,
                    new VmSchedulerTimeShared(peList)));
        }

        DatacenterCharacteristics characteristics = new DatacenterCharacteristics(
                "x86", "Linux", "Xen", hostList,
                0.0,      // time zone
                3.0,      // cost per second
                0.05,     // cost per MB of RAM
                0.001,    // cost per MB of storage
                0.0);     // cost per Mbps of bandwidth

        return new Datacenter("Datacenter_0", characteristics,
                new VmAllocationPolicySimple(hostList),
                new LinkedList<Storage>(), 0.0);
    }

    private static TrialResult buildResult(TrialRequest request, SchedulePlan plan,
                                           List<Cloudlet> received, double clockAtEnd) {
        final List<TaskSpec> tasks = request.getTasks();
        final List<VmSpec> vms = request.getVms();
        final int n = tasks.size();
        final int m = vms.size();

        if (received == null || received.size() != n) {
            throw new IllegalStateException("Expected " + n + " completed Cloudlets but CloudSim returned "
                    + (received == null ? 0 : received.size()));
        }

        TaskSpec[] taskById = SchedulePlan.indexTasks(tasks);
        VmSpec[] vmById = SchedulePlan.indexVms(vms);
        TaskObservation[] observations = new TaskObservation[n];

        double[] submissionTimes = new double[n];
        double[] startTimes = new double[n];
        double[] finishTimes = new double[n];
        double maxFinish = Double.NEGATIVE_INFINITY;
        double minSubmission = Double.POSITIVE_INFINITY;
        double maxSubmission = Double.NEGATIVE_INFINITY;

        for (Cloudlet cloudlet : received) {
            if (cloudlet == null) {
                throw new IllegalStateException("CloudSim returned a null Cloudlet");
            }
            int taskId = cloudlet.getCloudletId();
            if (taskId < 0 || taskId >= n) {
                throw new IllegalStateException("CloudSim returned a Cloudlet with unknown id " + taskId);
            }
            if (observations[taskId] != null) {
                throw new IllegalStateException("CloudSim returned Cloudlet " + taskId + " more than once");
            }
            if (cloudlet.getCloudletStatus() != Cloudlet.SUCCESS) {
                throw new IllegalStateException("Cloudlet " + taskId + " did not finish successfully (status="
                        + cloudlet.getCloudletStatusString() + ")");
            }
            observations[taskId] = new TaskObservation(taskId, 0, 0, 0, 0, 0, 0, 0, 0, 0, "PENDING");

            Assignment planned = plan.assignmentForTask(taskId);
            int vmId = cloudlet.getVmId();
            if (vmId != planned.getVmId() || vmId < 0 || vmId >= m) {
                throw new IllegalStateException("Cloudlet " + taskId + " ran on VM " + vmId
                        + " but was planned for VM " + planned.getVmId());
            }

            submissionTimes[taskId] = cloudlet.getSubmissionTime();
            startTimes[taskId] = cloudlet.getExecStartTime();
            finishTimes[taskId] = cloudlet.getFinishTime();
            maxFinish = Math.max(maxFinish, finishTimes[taskId]);
            minSubmission = Math.min(minSubmission, submissionTimes[taskId]);
            maxSubmission = Math.max(maxSubmission, submissionTimes[taskId]);
        }

        for (int taskId = 0; taskId < n; taskId++) {
            if (observations[taskId] == null) {
                throw new IllegalStateException("CloudSim did not return Cloudlet " + taskId);
            }
        }
        if (minSubmission < 0.0) {
            throw new IllegalStateException("Negative submission time observed");
        }
        if (maxSubmission - minSubmission > SUBMISSION_TOLERANCE_SECONDS) {
            throw new IllegalStateException("Cloudlets were not submitted together: submission times range from "
                    + minSubmission + " to " + maxSubmission);
        }

        // CloudSim's sendNow() adds a fixed control-message latency (the
        // minimum time between events, 0.1 s) before the batch reaches the
        // data center. Every Cloudlet shares this submission time, so we use it
        // as time origin and compare the schedule relative to it.
        final double launchOrigin = minSubmission;
        double maxTimingDeviation = 0.0;
        for (int taskId = 0; taskId < n; taskId++) {
            Assignment planned = plan.assignmentForTask(taskId);
            int vmId = planned.getVmId();
            double submission = submissionTimes[taskId];
            double start = startTimes[taskId];
            double finish = finishTimes[taskId];
            double waiting = start - submission;
            double turnaround = finish - submission;
            double execution = finish - start;

            double relativeStart = start - launchOrigin;
            double relativeFinish = finish - launchOrigin;
            double deviation = Math.max(Math.abs(relativeStart - planned.getEstimatedStart()),
                    Math.abs(relativeFinish - planned.getEstimatedFinish()));
            maxTimingDeviation = Math.max(maxTimingDeviation, deviation);
            if (deviation > TIMING_TOLERANCE_SECONDS) {
                throw new IllegalStateException("CloudSim timing disagrees with the planned schedule for task "
                        + taskId + ": relative start=" + relativeStart + " (planned " + planned.getEstimatedStart()
                        + "), relative finish=" + relativeFinish + " (planned " + planned.getEstimatedFinish()
                        + "), deviation=" + deviation);
            }

            observations[taskId] = new TaskObservation(taskId, taskById[taskId].getLengthMi(), vmId,
                    vmById[vmId].getMips(), submission, start, finish, waiting, turnaround, execution, "SUCCESS");
        }

        verifyFifoOrder(plan, observations, m);

        // All tasks arrive together, so makespan is the latest completion time
        // measured from the common submission instant.
        double makespan = maxFinish - launchOrigin;

        double sumTurnaround = 0.0;
        double sumWaiting = 0.0;
        double sumExecution = 0.0;
        for (TaskObservation o : observations) {
            sumTurnaround += o.getTurnaroundTime();
            sumWaiting += o.getWaitingTime();
            sumExecution += o.getExecutionTime();
        }
        double avgTurnaround = sumTurnaround / n;
        double avgWaiting = sumWaiting / n;
        double avgExecution = sumExecution / n;
        double throughput = n / makespan;

        // VM loads observed in CloudSim: busy time is the sum of execution
        // times, equivalent to the finish time of each VM's local queue.
        double[] vmLoads = new double[m];
        int[] vmTaskCounts = new int[m];
        for (TaskObservation o : observations) {
            vmLoads[o.getVmId()] += o.getExecutionTime();
            vmTaskCounts[o.getVmId()]++;
        }
        double totalLoad = 0.0;
        double maxLoad = 0.0;
        List<VmLoad> vmLoadList = new ArrayList<VmLoad>(m);
        for (int vmId = 0; vmId < m; vmId++) {
            totalLoad += vmLoads[vmId];
            maxLoad = Math.max(maxLoad, vmLoads[vmId]);
            vmLoadList.add(new VmLoad(vmId, vmById[vmId].getMips(), vmTaskCounts[vmId], vmLoads[vmId]));
        }
        double avgLoad = totalLoad / m;
        double utilizationPct = (totalLoad / (m * makespan)) * 100.0;
        double loadImbalancePct = avgLoad > 0.0 ? ((maxLoad - avgLoad) / avgLoad) * 100.0 : 0.0;

        List<TaskObservation> observationList = new ArrayList<TaskObservation>(n);
        for (TaskObservation o : observations) {
            observationList.add(o);
        }

        return new TrialResult(request.getExperiment(), request.getScenario(), request.getAlgorithm(),
                request.getSeed(), n, m, makespan, avgTurnaround, avgWaiting, avgExecution,
                throughput, utilizationPct, loadImbalancePct, totalLoad,
                plan.getMakespan(), maxTimingDeviation, clockAtEnd, observationList, vmLoadList);
    }

    /**
     * Checks the structural part of schedule conformance exactly: on every VM
     * the Cloudlets must run in the planned queue order and must not overlap
     * in time.
     */
    private static void verifyFifoOrder(SchedulePlan plan, TaskObservation[] observations, int vmCount) {
        List<List<Integer>> expected = new ArrayList<List<Integer>>(vmCount);
        List<List<TaskObservation>> observed = new ArrayList<List<TaskObservation>>(vmCount);
        for (int vm = 0; vm < vmCount; vm++) {
            expected.add(new ArrayList<Integer>());
            observed.add(new ArrayList<TaskObservation>());
        }
        for (Assignment assignment : plan.getAssignments()) {
            expected.get(assignment.getVmId()).add(assignment.getTaskId());
        }
        for (TaskObservation observation : observations) {
            observed.get(observation.getVmId()).add(observation);
        }
        for (int vm = 0; vm < vmCount; vm++) {
            final List<TaskObservation> queue = observed.get(vm);
            Collections.sort(queue, new Comparator<TaskObservation>() {
                @Override
                public int compare(TaskObservation a, TaskObservation b) {
                    int cmp = Double.compare(a.getStartTime(), b.getStartTime());
                    return cmp != 0 ? cmp : Integer.compare(a.getTaskId(), b.getTaskId());
                }
            });
            List<Integer> expectedOrder = expected.get(vm);
            if (queue.size() != expectedOrder.size()) {
                throw new IllegalStateException("VM " + vm + " executed " + queue.size()
                        + " tasks but the plan assigned " + expectedOrder.size());
            }
            for (int position = 0; position < queue.size(); position++) {
                TaskObservation current = queue.get(position);
                if (current.getTaskId() != expectedOrder.get(position)) {
                    throw new IllegalStateException("VM " + vm + " executed task " + current.getTaskId()
                            + " at queue position " + position + " but the plan expects task "
                            + expectedOrder.get(position));
                }
                if (position > 0) {
                    TaskObservation previous = queue.get(position - 1);
                    if (current.getStartTime() < previous.getFinishTime() - 1e-9) {
                        throw new IllegalStateException("Tasks " + previous.getTaskId() + " and "
                                + current.getTaskId() + " overlap on VM " + vm);
                    }
                }
            }
        }
    }
}
