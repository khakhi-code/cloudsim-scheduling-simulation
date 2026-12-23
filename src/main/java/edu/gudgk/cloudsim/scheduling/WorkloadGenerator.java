package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Random;

/**
 * Deterministic workload generator. Re-using the same scenario, task count and
 * seed always produces exactly the same list of tasks.
 */
public final class WorkloadGenerator {

    public static final String BALANCED = "balanced";
    public static final String SKEWED = "skewed";

    public static final long BALANCED_MIN_MI = 2000L;
    public static final long BALANCED_MAX_MI = 12000L;
    public static final long SKEWED_SHORT_MIN_MI = 1000L;
    public static final long SKEWED_SHORT_MAX_MI = 5000L;
    public static final long SKEWED_HEAVY_MIN_MI = 20000L;
    public static final long SKEWED_HEAVY_MAX_MI = 40000L;
    /** Probability that a task belongs to the heavy class in the skewed workload. */
    public static final double SKEWED_HEAVY_PROBABILITY = 0.25;

    private WorkloadGenerator() {
    }

    /**
     * Generates an arrival-ordered list of tasks.
     *
     * <ul>
     *   <li>{@code balanced}: every length is uniform in [2,000, 12,000] MI;</li>
     *   <li>{@code skewed}: 25% heavy tasks in [20,000, 40,000] MI and 75% short
     *       tasks in [1,000, 5,000] MI (the class is drawn randomly).</li>
     * </ul>
     * Lengths are rounded to the nearest 100 MI for readability.
     *
     * @param scenario  workload profile ({@link #BALANCED} or {@link #SKEWED})
     * @param taskCount number of tasks, at least 1
     * @param seed      seed of the pseudo-random generator
     * @return immutable list of tasks with ids 0..taskCount-1
     */
    public static List<TaskSpec> generate(String scenario, int taskCount, long seed) {
        if (taskCount <= 0) {
            throw new IllegalArgumentException("Task count must be positive: " + taskCount);
        }
        boolean balanced;
        if (BALANCED.equals(scenario)) {
            balanced = true;
        } else if (SKEWED.equals(scenario)) {
            balanced = false;
        } else {
            throw new IllegalArgumentException("Unknown workload scenario: " + scenario);
        }

        Random random = new Random(seed);
        List<TaskSpec> tasks = new ArrayList<TaskSpec>(taskCount);
        for (int id = 0; id < taskCount; id++) {
            long rawLength;
            if (balanced) {
                rawLength = BALANCED_MIN_MI
                        + random.nextInt((int) (BALANCED_MAX_MI - BALANCED_MIN_MI + 1));
            } else if (random.nextDouble() < SKEWED_HEAVY_PROBABILITY) {
                rawLength = SKEWED_HEAVY_MIN_MI
                        + random.nextInt((int) (SKEWED_HEAVY_MAX_MI - SKEWED_HEAVY_MIN_MI + 1));
            } else {
                rawLength = SKEWED_SHORT_MIN_MI
                        + random.nextInt((int) (SKEWED_SHORT_MAX_MI - SKEWED_SHORT_MIN_MI + 1));
            }
            tasks.add(new TaskSpec(id, roundToNearestHundred(rawLength)));
        }
        return Collections.unmodifiableList(tasks);
    }

    private static long roundToNearestHundred(long value) {
        return Math.round(value / 100.0) * 100L;
    }
}
