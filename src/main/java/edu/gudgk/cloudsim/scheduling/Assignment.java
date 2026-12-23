package edu.gudgk.cloudsim.scheduling;

/**
 * One planned placement of a task in the formal schedule.
 */
public final class Assignment {

    private final int taskId;
    private final int vmId;
    private final int dispatchRank;
    private final int queuePosition;
    private final double estimatedStart;
    private final double estimatedFinish;

    Assignment(int taskId, int vmId, int dispatchRank, int queuePosition,
               double estimatedStart, double estimatedFinish) {
        this.taskId = taskId;
        this.vmId = vmId;
        this.dispatchRank = dispatchRank;
        this.queuePosition = queuePosition;
        this.estimatedStart = estimatedStart;
        this.estimatedFinish = estimatedFinish;
    }

    public int getTaskId() {
        return taskId;
    }

    public int getVmId() {
        return vmId;
    }

    /** Position of this task in the global dispatch order (0-based). */
    public int getDispatchRank() {
        return dispatchRank;
    }

    /** Position of this task in the local queue of its VM (0-based). */
    public int getQueuePosition() {
        return queuePosition;
    }

    public double getEstimatedStart() {
        return estimatedStart;
    }

    public double getEstimatedFinish() {
        return estimatedFinish;
    }
}
