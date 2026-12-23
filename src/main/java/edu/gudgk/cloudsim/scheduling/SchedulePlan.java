package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Immutable formal schedule produced before the CloudSim simulation starts.
 *
 * <p>For every task it stores the assigned VM, the position in the local VM
 * queue, and the start/finish times predicted by the analytical model. The
 * analytical predictions are later compared with the values observed in
 * CloudSim ({@code validateInvariants} plus the integration tests).</p>
 */
public final class SchedulePlan {

    private final Algorithm algorithm;
    private final List<Assignment> assignments;
    private final Assignment[] byTaskId;
    private final int[] vmByTaskId;
    private final double[] vmLoadSeconds;
    private final int[] vmTaskCounts;
    private final double makespan;
    private final double totalProcessingSeconds;

    /**
     * @param algorithm    scheduling policy that produced this plan
     * @param tasks        tasks with ids 0..n-1
     * @param vms          VMs with ids 0..m-1
     * @param dispatchOrder task ids in the exact order in which they are sent to CloudSim
     * @param vmByTaskId   assigned VM id for every task id
     */
    public SchedulePlan(Algorithm algorithm, List<TaskSpec> tasks, List<VmSpec> vms,
                        List<Integer> dispatchOrder, int[] vmByTaskId) {
        if (algorithm == null) {
            throw new IllegalArgumentException("Algorithm must not be null");
        }
        TaskSpec[] tasksById = indexTasks(tasks);
        VmSpec[] vmsById = indexVms(vms);
        int n = tasksById.length;
        int m = vmsById.length;

        if (dispatchOrder == null || dispatchOrder.size() != n) {
            throw new IllegalArgumentException("Dispatch order must contain every task exactly once");
        }
        if (vmByTaskId == null || vmByTaskId.length != n) {
            throw new IllegalArgumentException("vmByTaskId must have one entry per task");
        }

        this.algorithm = algorithm;
        this.vmByTaskId = vmByTaskId.clone();
        this.byTaskId = new Assignment[n];
        this.vmLoadSeconds = new double[m];
        this.vmTaskCounts = new int[m];

        List<Assignment> built = new ArrayList<Assignment>(n);
        boolean[] dispatched = new boolean[n];
        double observedMakespan = 0.0;

        for (int rank = 0; rank < n; rank++) {
            Integer taskIdObject = dispatchOrder.get(rank);
            if (taskIdObject == null) {
                throw new IllegalArgumentException("Dispatch order contains null at rank " + rank);
            }
            int taskId = taskIdObject;
            if (taskId < 0 || taskId >= n) {
                throw new IllegalArgumentException("Invalid task id in dispatch order: " + taskId);
            }
            if (dispatched[taskId]) {
                throw new IllegalArgumentException("Task " + taskId + " appears twice in dispatch order");
            }
            int vmId = this.vmByTaskId[taskId];
            if (vmId < 0 || vmId >= m) {
                throw new IllegalArgumentException("Invalid VM " + vmId + " for task " + taskId);
            }

            double duration = tasksById[taskId].getLengthMi() / vmsById[vmId].getMips();
            double start = vmLoadSeconds[vmId];
            double finish = start + duration;
            vmLoadSeconds[vmId] = finish;

            Assignment assignment = new Assignment(
                    taskId, vmId, rank, vmTaskCounts[vmId]++, start, finish);
            built.add(assignment);
            byTaskId[taskId] = assignment;
            dispatched[taskId] = true;
            observedMakespan = Math.max(observedMakespan, finish);
        }

        for (int taskId = 0; taskId < n; taskId++) {
            if (!dispatched[taskId]) {
                throw new IllegalArgumentException("Task " + taskId + " is missing from dispatch order");
            }
        }

        this.assignments = Collections.unmodifiableList(built);
        this.makespan = observedMakespan;
        double total = 0.0;
        for (double load : vmLoadSeconds) {
            total += load;
        }
        this.totalProcessingSeconds = total;
    }

    /**
     * Checks that ids are contiguous 0..n-1 and returns an array indexed by id.
     */
    static TaskSpec[] indexTasks(List<TaskSpec> tasks) {
        if (tasks == null || tasks.isEmpty()) {
            throw new IllegalArgumentException("At least one task is required");
        }
        int n = tasks.size();
        TaskSpec[] byId = new TaskSpec[n];
        for (TaskSpec task : tasks) {
            if (task == null) {
                throw new IllegalArgumentException("Task list contains null");
            }
            int id = task.getId();
            if (id < 0 || id >= n) {
                throw new IllegalArgumentException("Task ids must be contiguous 0.." + (n - 1) + ", found " + id);
            }
            if (byId[id] != null) {
                throw new IllegalArgumentException("Duplicate task id: " + id);
            }
            byId[id] = task;
        }
        return byId;
    }

    /**
     * Checks that ids are contiguous 0..m-1 and returns an array indexed by id.
     */
    static VmSpec[] indexVms(List<VmSpec> vms) {
        if (vms == null || vms.isEmpty()) {
            throw new IllegalArgumentException("At least one VM is required");
        }
        int m = vms.size();
        VmSpec[] byId = new VmSpec[m];
        for (VmSpec vm : vms) {
            if (vm == null) {
                throw new IllegalArgumentException("VM list contains null");
            }
            int id = vm.getId();
            if (id < 0 || id >= m) {
                throw new IllegalArgumentException("VM ids must be contiguous 0.." + (m - 1) + ", found " + id);
            }
            if (byId[id] != null) {
                throw new IllegalArgumentException("Duplicate VM id: " + id);
            }
            byId[id] = vm;
        }
        return byId;
    }

    public Algorithm getAlgorithm() {
        return algorithm;
    }

    /** Assignments in global dispatch order. */
    public List<Assignment> getAssignments() {
        return assignments;
    }

    public Assignment assignmentForTask(int taskId) {
        if (taskId < 0 || taskId >= byTaskId.length) {
            throw new IllegalArgumentException("Unknown task id: " + taskId);
        }
        return byTaskId[taskId];
    }

    public int getTaskCount() {
        return byTaskId.length;
    }

    public int getVmCount() {
        return vmLoadSeconds.length;
    }

    /** Predicted total busy time (seconds) of each VM, indexed by VM id. */
    public double[] getVmLoadSeconds() {
        return vmLoadSeconds.clone();
    }

    /** Number of tasks assigned to each VM, indexed by VM id. */
    public int[] getVmTaskCounts() {
        return vmTaskCounts.clone();
    }

    public double getMakespan() {
        return makespan;
    }

    public double getTotalProcessingSeconds() {
        return totalProcessingSeconds;
    }

    /**
     * Formal consistency check of the plan. It verifies:
     * <ol>
     *   <li>every task is assigned exactly once to a valid VM;</li>
     *   <li>local queue positions are 0,1,2,... per VM in dispatch order;</li>
     *   <li>predicted start/finish times equal the cumulative processing times in that order;</li>
     *   <li>VM loads, task counts, total processing time and makespan agree with the assignments.</li>
     * </ol>
     */
    public boolean validateInvariants(List<TaskSpec> tasks, List<VmSpec> vms) {
        final TaskSpec[] tasksById;
        final VmSpec[] vmsById;
        try {
            tasksById = indexTasks(tasks);
            vmsById = indexVms(vms);
        } catch (RuntimeException ex) {
            return false;
        }
        int n = tasksById.length;
        int m = vmsById.length;
        if (assignments.size() != n || byTaskId.length != n || vmLoadSeconds.length != m) {
            return false;
        }

        boolean[] seenTask = new boolean[n];
        int[] nextQueuePosition = new int[m];
        double[] tail = new double[m];
        double maxFinish = 0.0;

        for (int rank = 0; rank < assignments.size(); rank++) {
            Assignment a = assignments.get(rank);
            if (a.getDispatchRank() != rank) {
                return false;
            }
            int taskId = a.getTaskId();
            int vmId = a.getVmId();
            if (taskId < 0 || taskId >= n || seenTask[taskId]) {
                return false;
            }
            if (vmId < 0 || vmId >= m || vmByTaskId[taskId] != vmId) {
                return false;
            }
            seenTask[taskId] = true;
            if (a.getQueuePosition() != nextQueuePosition[vmId]) {
                return false;
            }
            nextQueuePosition[vmId]++;

            double duration = tasksById[taskId].getLengthMi() / vmsById[vmId].getMips();
            double expectedStart = tail[vmId];
            double expectedFinish = expectedStart + duration;
            if (!close(a.getEstimatedStart(), expectedStart) || !close(a.getEstimatedFinish(), expectedFinish)) {
                return false;
            }
            if (a.getEstimatedStart() < 0.0 || a.getEstimatedFinish() < 0.0) {
                return false;
            }
            tail[vmId] = expectedFinish;
            maxFinish = Math.max(maxFinish, expectedFinish);
        }

        for (int taskId = 0; taskId < n; taskId++) {
            if (!seenTask[taskId] || byTaskId[taskId] == null) {
                return false;
            }
        }

        double total = 0.0;
        for (int vmId = 0; vmId < m; vmId++) {
            if (!close(vmLoadSeconds[vmId], tail[vmId])) {
                return false;
            }
            if (vmTaskCounts[vmId] != nextQueuePosition[vmId]) {
                return false;
            }
            total += tail[vmId];
        }
        return close(makespan, maxFinish) && close(totalProcessingSeconds, total);
    }

    private static boolean close(double a, double b) {
        double scale = Math.max(1.0, Math.max(Math.abs(a), Math.abs(b)));
        return Math.abs(a - b) <= 1e-9 * scale;
    }
}
