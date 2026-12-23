package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;

/**
 * Pure analytical scheduler. It turns a set of tasks and VMs into a
 * {@link SchedulePlan} without any dependency on CloudSim, which makes the
 * placement logic deterministic and directly testable.
 *
 * <p>All processing times use the related-machine model
 * {@code p(t, v) = length(t) / mips(v)}. Every VM has a single PE and executes
 * its queue sequentially (CloudSim {@code CloudletSchedulerSpaceShared} with
 * one PE).</p>
 */
public final class SchedulePlanner {

    private static final double EPS = 1e-12;

    /**
     * Computes a complete schedule.
     *
     * @throws IllegalArgumentException if inputs are null, empty, contain
     *                                  duplicate/non-contiguous ids or non-positive values
     */
    public SchedulePlan plan(Algorithm algorithm, List<TaskSpec> tasks, List<VmSpec> vms) {
        if (algorithm == null) {
            throw new IllegalArgumentException("Algorithm must not be null");
        }
        TaskSpec[] taskById = SchedulePlan.indexTasks(tasks);
        VmSpec[] vmById = SchedulePlan.indexVms(vms);
        int n = taskById.length;
        int m = vmById.length;

        double[] tail = new double[m];          // predicted finish time of the VM queue
        int[] vmByTask = new int[n];
        Arrays.fill(vmByTask, -1);
        List<Integer> dispatchOrder = new ArrayList<Integer>(n);

        switch (algorithm) {
            case FCFS:
                // Arrival order (task ids 0..n-1); first VM that becomes available.
                for (int taskId = 0; taskId < n; taskId++) {
                    int vmId = earliestAvailableVm(tail, m);
                    assign(taskId, vmId, taskById, vmById, tail, vmByTask, dispatchOrder);
                }
                break;

            case ROUND_ROBIN:
                // Pure cyclic assignment; do not inspect task length or VM speed.
                for (int taskId = 0; taskId < n; taskId++) {
                    int vmId = taskId % m;
                    assign(taskId, vmId, taskById, vmById, tail, vmByTask, dispatchOrder);
                }
                break;

            case SJF: {
                List<Integer> sorted = sortedTaskIds(taskById, false);
                for (int taskId : sorted) {
                    int vmId = earliestCompletionVm(taskId, taskById, vmById, tail, m);
                    assign(taskId, vmId, taskById, vmById, tail, vmByTask, dispatchOrder);
                }
                break;
            }

            case LJF: {
                List<Integer> sorted = sortedTaskIds(taskById, true);
                for (int taskId : sorted) {
                    int vmId = earliestCompletionVm(taskId, taskById, vmById, tail, m);
                    assign(taskId, vmId, taskById, vmById, tail, vmByTask, dispatchOrder);
                }
                break;
            }

            default:
                throw new IllegalArgumentException("Unsupported algorithm: " + algorithm);
        }

        SchedulePlan plan = new SchedulePlan(algorithm, tasks, vms, dispatchOrder, vmByTask);
        if (!plan.validateInvariants(tasks, vms)) {
            throw new IllegalStateException("Planner produced a plan that violates its invariants");
        }
        return plan;
    }

    /** Returns the VM with the smallest current tail; ties go to the smaller VM id. */
    private static int earliestAvailableVm(double[] tail, int m) {
        int bestVm = 0;
        for (int vm = 1; vm < m; vm++) {
            if (tail[vm] < tail[bestVm] - EPS) {
                bestVm = vm;
            }
        }
        return bestVm;
    }

    /** Returns the VM minimising tail[vm] + length(task)/mips(vm); ties go to the smaller VM id. */
    private static int earliestCompletionVm(int taskId, TaskSpec[] taskById, VmSpec[] vmById,
                                            double[] tail, int m) {
        long length = taskById[taskId].getLengthMi();
        int bestVm = 0;
        double bestFinish = tail[0] + length / vmById[0].getMips();
        for (int vm = 1; vm < m; vm++) {
            double finish = tail[vm] + length / vmById[vm].getMips();
            if (finish < bestFinish - EPS) {
                bestFinish = finish;
                bestVm = vm;
            }
        }
        return bestVm;
    }

    private static void assign(int taskId, int vmId, TaskSpec[] taskById, VmSpec[] vmById,
                               double[] tail, int[] vmByTask, List<Integer> dispatchOrder) {
        double duration = taskById[taskId].getLengthMi() / vmById[vmId].getMips();
        tail[vmId] += duration;
        vmByTask[taskId] = vmId;
        dispatchOrder.add(taskId);
    }

    /**
     * @param descending false for ascending length (SJF), true for descending length (LJF)
     */
    private static List<Integer> sortedTaskIds(TaskSpec[] taskById, final boolean descending) {
        List<Integer> ids = new ArrayList<Integer>(taskById.length);
        for (int i = 0; i < taskById.length; i++) {
            ids.add(i);
        }
        Collections.sort(ids, new Comparator<Integer>() {
            @Override
            public int compare(Integer a, Integer b) {
                int cmp = Long.compare(taskById[a].getLengthMi(), taskById[b].getLengthMi());
                if (descending) {
                    cmp = -cmp;
                }
                return cmp != 0 ? cmp : Integer.compare(a, b);
            }
        });
        return ids;
    }
}
