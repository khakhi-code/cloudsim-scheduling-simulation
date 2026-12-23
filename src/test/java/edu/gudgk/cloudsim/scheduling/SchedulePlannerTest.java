package edu.gudgk.cloudsim.scheduling;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collections;
import java.util.List;

import org.junit.jupiter.api.Test;

class SchedulePlannerTest {

    private final SchedulePlanner planner = new SchedulePlanner();

    private static List<TaskSpec> tasks(long... lengths) {
        List<TaskSpec> tasks = new ArrayList<TaskSpec>();
        for (int i = 0; i < lengths.length; i++) {
            tasks.add(new TaskSpec(i, lengths[i]));
        }
        return tasks;
    }

    private static List<VmSpec> vms(double... mips) {
        List<VmSpec> vms = new ArrayList<VmSpec>();
        for (int i = 0; i < mips.length; i++) {
            vms.add(new VmSpec(i, mips[i], 1, 1024, 1000, 10000));
        }
        return vms;
    }

    private static void assertClose(double expected, double actual, String message) {
        assertEquals(expected, actual, 1e-9, message);
    }

    @Test
    void roundRobinAssignsCyclicallyAndQueuesPerVm() {
        List<TaskSpec> tasks = tasks(10000, 5000, 20000, 4000);
        List<VmSpec> vms = vms(1000, 2000, 2500);

        SchedulePlan plan = planner.plan(Algorithm.ROUND_ROBIN, tasks, vms);

        assertTrue(plan.validateInvariants(tasks, vms));
        assertEquals(Arrays.asList(0, 1, 2, 3), dispatchOrder(plan));
        assertEquals(0, plan.assignmentForTask(0).getVmId());
        assertEquals(1, plan.assignmentForTask(1).getVmId());
        assertEquals(2, plan.assignmentForTask(2).getVmId());
        assertEquals(0, plan.assignmentForTask(3).getVmId());

        // Task 3 waits behind task 0 on VM 0: 10 s + 4 s.
        Assignment third = plan.assignmentForTask(3);
        assertEquals(1, third.getQueuePosition());
        assertClose(10.0, third.getEstimatedStart(), "Task 3 start");
        assertClose(14.0, third.getEstimatedFinish(), "Task 3 finish");
        assertClose(14.0, plan.getMakespan(), "RR makespan");
    }

    @Test
    void fcfsAssignsArrivalOrderToEarliestAvailableVm() {
        List<TaskSpec> tasks = tasks(10000, 5000, 20000, 4000);
        List<VmSpec> vms = vms(1000, 2000, 2500);

        SchedulePlan plan = planner.plan(Algorithm.FCFS, tasks, vms);

        assertTrue(plan.validateInvariants(tasks, vms));
        assertEquals(Arrays.asList(0, 1, 2, 3), dispatchOrder(plan));
        assertEquals(0, plan.assignmentForTask(0).getVmId());
        assertEquals(1, plan.assignmentForTask(1).getVmId());
        assertEquals(2, plan.assignmentForTask(2).getVmId());
        // Tails after first three tasks: VM0=10, VM1=2.5, VM2=8 -> task 3 goes to VM1.
        assertEquals(1, plan.assignmentForTask(3).getVmId());
        assertClose(2.5, plan.assignmentForTask(3).getEstimatedStart(), "Task 3 start");
        assertClose(4.5, plan.assignmentForTask(3).getEstimatedFinish(), "Task 3 finish");
        assertClose(10.0, plan.getMakespan(), "FCFS makespan");
    }

    @Test
    void sjfSortsByIncreasingLengthAndPlacesOnEarliestCompletionVm() {
        List<TaskSpec> tasks = tasks(10000, 5000, 20000, 4000);
        List<VmSpec> vms = vms(1000, 2000, 2500);

        SchedulePlan plan = planner.plan(Algorithm.SJF, tasks, vms);

        assertTrue(plan.validateInvariants(tasks, vms));
        assertEquals(Arrays.asList(3, 1, 0, 2), dispatchOrder(plan));
        // Hand-computed placements: 4000->VM2, 5000->VM1, 10000->VM2, 20000->VM1.
        assertEquals(2, plan.assignmentForTask(3).getVmId());
        assertEquals(1, plan.assignmentForTask(1).getVmId());
        assertEquals(2, plan.assignmentForTask(0).getVmId());
        assertEquals(1, plan.assignmentForTask(2).getVmId());
        assertClose(1.6, plan.assignmentForTask(0).getEstimatedStart(), "Task 0 start");
        assertClose(5.6, plan.assignmentForTask(0).getEstimatedFinish(), "Task 0 finish");
        assertClose(2.5, plan.assignmentForTask(2).getEstimatedStart(), "Task 2 start");
        assertClose(12.5, plan.assignmentForTask(2).getEstimatedFinish(), "Task 2 finish");
        assertClose(12.5, plan.getMakespan(), "SJF makespan");
    }

    @Test
    void ljfSortsByDecreasingLengthAndPlacesOnEarliestCompletionVm() {
        List<TaskSpec> tasks = tasks(10000, 5000, 20000, 4000);
        List<VmSpec> vms = vms(1000, 2000, 2500);

        SchedulePlan plan = planner.plan(Algorithm.LJF, tasks, vms);

        assertTrue(plan.validateInvariants(tasks, vms));
        assertEquals(Arrays.asList(2, 0, 1, 3), dispatchOrder(plan));
        // Hand-computed placements: 20000->VM2, 10000->VM1, 5000->VM0, 4000->VM1.
        assertEquals(2, plan.assignmentForTask(2).getVmId());
        assertEquals(1, plan.assignmentForTask(0).getVmId());
        assertEquals(0, plan.assignmentForTask(1).getVmId());
        assertEquals(1, plan.assignmentForTask(3).getVmId());
        assertClose(8.0, plan.getMakespan(), "LJF makespan");
        assertClose(7.0, plan.getVmLoadSeconds()[1], "VM1 load");
    }

    @Test
    void queueOrderOnEveryVmMatchesEstimatedTimings() {
        List<TaskSpec> tasks = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, 3L);
        List<VmSpec> vms = VmSpec.heterogeneous(4);

        for (Algorithm algorithm : Algorithm.values()) {
            SchedulePlan plan = planner.plan(algorithm, tasks, vms);
            assertTrue(plan.validateInvariants(tasks, vms), algorithm + " invariants");
            assertEquals(40, plan.getAssignments().size());
            assertEquals(4, plan.getVmCount());

            // Every queue position 0..count-1 must occur exactly once per VM,
            // and start times must be non-decreasing in dispatch order.
            double[] vmTail = new double[4];
            int[] queuePositions = new int[4];
            for (int rank = 0; rank < plan.getAssignments().size(); rank++) {
                Assignment a = plan.getAssignments().get(rank);
                assertEquals(rank, a.getDispatchRank());
                assertEquals(queuePositions[a.getVmId()], a.getQueuePosition());
                queuePositions[a.getVmId()]++;
                assertClose(vmTail[a.getVmId()], a.getEstimatedStart(), "start");
                double duration = tasks.get(a.getTaskId()).getLengthMi() / vms.get(a.getVmId()).getMips();
                vmTail[a.getVmId()] = a.getEstimatedStart() + duration;
                assertClose(vmTail[a.getVmId()], a.getEstimatedFinish(), "finish");
            }
            assertArrayEqualsWithTolerance(vmTail, plan.getVmLoadSeconds());
            assertEquals(queuePositions[0], plan.getVmTaskCounts()[0]);
            assertEquals(queuePositions[1], plan.getVmTaskCounts()[1]);
            assertEquals(queuePositions[2], plan.getVmTaskCounts()[2]);
            assertEquals(queuePositions[3], plan.getVmTaskCounts()[3]);
        }
    }

    @Test
    void sjfAndLjfProduceSortedDispatchOrders() {
        List<TaskSpec> tasks = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, 5L);
        List<VmSpec> vms = VmSpec.heterogeneous(4);

        SchedulePlan sjf = planner.plan(Algorithm.SJF, tasks, vms);
        for (int i = 1; i < sjf.getAssignments().size(); i++) {
            long previous = tasks.get(sjf.getAssignments().get(i - 1).getTaskId()).getLengthMi();
            long current = tasks.get(sjf.getAssignments().get(i).getTaskId()).getLengthMi();
            assertTrue(previous <= current, "SJF dispatch order must be non-decreasing");
        }

        SchedulePlan ljf = planner.plan(Algorithm.LJF, tasks, vms);
        for (int i = 1; i < ljf.getAssignments().size(); i++) {
            long previous = tasks.get(ljf.getAssignments().get(i - 1).getTaskId()).getLengthMi();
            long current = tasks.get(ljf.getAssignments().get(i).getTaskId()).getLengthMi();
            assertTrue(previous >= current, "LJF dispatch order must be non-increasing");
        }
    }

    @Test
    void invalidPlannerInputsAreRejected() {
        List<TaskSpec> validTasks = tasks(1000, 2000);
        List<VmSpec> validVms = vms(1000, 2000);

        assertThrows(IllegalArgumentException.class,
                () -> planner.plan(null, validTasks, validVms));
        assertThrows(IllegalArgumentException.class,
                () -> planner.plan(Algorithm.FCFS, Collections.<TaskSpec>emptyList(), validVms));
        assertThrows(IllegalArgumentException.class,
                () -> planner.plan(Algorithm.FCFS, validTasks, Collections.<VmSpec>emptyList()));

        // Non-contiguous task ids: ids 0 and 2 for a two-task list.
        List<TaskSpec> badTasks = Arrays.asList(new TaskSpec(0, 1000), new TaskSpec(2, 2000));
        assertThrows(IllegalArgumentException.class,
                () -> planner.plan(Algorithm.FCFS, badTasks, validVms));

        // Duplicate VM ids.
        List<VmSpec> badVms = Arrays.asList(new VmSpec(0, 1000, 1, 1024, 1000, 10000),
                new VmSpec(0, 2000, 1, 1024, 1000, 10000));
        assertThrows(IllegalArgumentException.class,
                () -> planner.plan(Algorithm.SJF, validTasks, badVms));
    }

    @Test
    void planRejectsMismatchedTaskListInInvariantCheck() {
        List<TaskSpec> tasks = tasks(1000, 2000, 3000);
        List<VmSpec> vms = vms(1000, 2000);
        SchedulePlan plan = planner.plan(Algorithm.SJF, tasks, vms);

        assertTrue(plan.validateInvariants(tasks, vms));
        assertFalse(plan.validateInvariants(tasks(1000, 2000), vms));
        assertFalse(plan.validateInvariants(tasks, vms(1000)));
    }

    private static List<Integer> dispatchOrder(SchedulePlan plan) {
        List<Integer> order = new ArrayList<Integer>();
        for (Assignment assignment : plan.getAssignments()) {
            order.add(assignment.getTaskId());
        }
        return order;
    }

    private static void assertArrayEqualsWithTolerance(double[] expected, double[] actual) {
        assertEquals(expected.length, actual.length);
        for (int i = 0; i < expected.length; i++) {
            assertClose(expected[i], actual[i], "array element " + i);
        }
    }
}
