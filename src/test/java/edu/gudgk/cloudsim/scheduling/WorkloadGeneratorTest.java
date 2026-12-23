package edu.gudgk.cloudsim.scheduling;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

class WorkloadGeneratorTest {

    @Test
    void balancedWorkloadIsDeterministicAndWithinRange() {
        List<TaskSpec> first = WorkloadGenerator.generate(WorkloadGenerator.BALANCED, 40, 7L);
        List<TaskSpec> second = WorkloadGenerator.generate(WorkloadGenerator.BALANCED, 40, 7L);

        assertEquals(40, first.size());
        for (int i = 0; i < first.size(); i++) {
            assertEquals(i, first.get(i).getId());
            assertEquals(first.get(i).getLengthMi(), second.get(i).getLengthMi());
            long length = first.get(i).getLengthMi();
            assertTrue(length >= WorkloadGenerator.BALANCED_MIN_MI && length <= WorkloadGenerator.BALANCED_MAX_MI,
                    "Length out of range: " + length);
            assertEquals(0L, length % 100L, "Length must be rounded to 100 MI");
        }
    }

    @Test
    void skewedWorkloadHasShortAndHeavyClasses() {
        int heavy = 0;
        int shortTasks = 0;
        for (long seed = 1; seed <= 5; seed++) {
            List<TaskSpec> tasks = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, seed);
            assertEquals(40, tasks.size());
            for (TaskSpec task : tasks) {
                long length = task.getLengthMi();
                assertEquals(0L, length % 100L);
                boolean isShort = length >= WorkloadGenerator.SKEWED_SHORT_MIN_MI
                        && length <= WorkloadGenerator.SKEWED_SHORT_MAX_MI;
                boolean isHeavy = length >= WorkloadGenerator.SKEWED_HEAVY_MIN_MI
                        && length <= WorkloadGenerator.SKEWED_HEAVY_MAX_MI;
                assertTrue(isShort || isHeavy, "Length outside both classes: " + length);
                assertFalse(isShort && isHeavy, "Classes must be disjoint");
                if (isHeavy) {
                    heavy++;
                } else {
                    shortTasks++;
                }
            }
        }
        assertTrue(heavy > 0, "Expected at least one heavy task");
        assertTrue(shortTasks > heavy, "Short tasks should be the majority (75% expected)");
    }

    @Test
    void differentSeedsProduceDifferentWorkloads() {
        List<TaskSpec> a = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, 1L);
        List<TaskSpec> b = WorkloadGenerator.generate(WorkloadGenerator.SKEWED, 40, 2L);
        Set<Long> lengthsA = new HashSet<Long>();
        Set<Long> lengthsB = new HashSet<Long>();
        for (int i = 0; i < a.size(); i++) {
            lengthsA.add(a.get(i).getLengthMi());
            lengthsB.add(b.get(i).getLengthMi());
        }
        // Compare element-wise; two independent 40-task samples should differ.
        boolean different = false;
        for (int i = 0; i < a.size(); i++) {
            if (a.get(i).getLengthMi() != b.get(i).getLengthMi()) {
                different = true;
                break;
            }
        }
        assertTrue(different, "Different seeds should not produce identical workloads");
        assertFalse(lengthsA.isEmpty() || lengthsB.isEmpty());
    }

    @Test
    void invalidInputsAreRejected() {
        assertThrows(IllegalArgumentException.class,
                () -> WorkloadGenerator.generate("unknown", 10, 1L));
        assertThrows(IllegalArgumentException.class,
                () -> WorkloadGenerator.generate(WorkloadGenerator.BALANCED, 0, 1L));
        assertThrows(IllegalArgumentException.class,
                () -> WorkloadGenerator.generate(WorkloadGenerator.BALANCED, -5, 1L));
    }
}
