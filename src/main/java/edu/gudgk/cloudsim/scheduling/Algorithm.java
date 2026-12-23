package edu.gudgk.cloudsim.scheduling;

/**
 * Task-scheduling policies compared in the simulation.
 */
public enum Algorithm {

    FCFS("FCFS", "First-Come, First-Served",
            "Tasks are dispatched in arrival order to the VM that becomes available first."),

    ROUND_ROBIN("RR", "Round Robin",
            "Task i is assigned cyclically to VM (i mod m), ignoring task length and VM speed."),

    SJF("SJF", "Shortest Job First",
            "Tasks are sorted by increasing length and each is placed on the VM giving the earliest completion time."),

    LJF("LJF", "Longest Job First (LPT)",
            "Tasks are sorted by decreasing length and each is placed on the VM giving the earliest completion time.");

    private final String code;
    private final String displayName;
    private final String description;

    Algorithm(String code, String displayName, String description) {
        this.code = code;
        this.displayName = displayName;
        this.description = description;
    }

    /** Short identifier used in CSV files and console tables. */
    public String getCode() {
        return code;
    }

    /** Human-readable algorithm name. */
    public String getDisplayName() {
        return displayName;
    }

    public String getDescription() {
        return description;
    }
}
