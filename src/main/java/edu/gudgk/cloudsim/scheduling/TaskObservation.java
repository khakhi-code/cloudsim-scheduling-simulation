package edu.gudgk.cloudsim.scheduling;

/**
 * CloudSim result of one executed Cloudlet, augmented with derived timing metrics.
 */
public final class TaskObservation {

    private final int taskId;
    private final long lengthMi;
    private final int vmId;
    private final double vmMips;
    private final double submissionTime;
    private final double startTime;
    private final double finishTime;
    private final double waitingTime;
    private final double turnaroundTime;
    private final double executionTime;
    private final String status;

    public TaskObservation(int taskId, long lengthMi, int vmId, double vmMips,
                           double submissionTime, double startTime, double finishTime,
                           double waitingTime, double turnaroundTime, double executionTime,
                           String status) {
        this.taskId = taskId;
        this.lengthMi = lengthMi;
        this.vmId = vmId;
        this.vmMips = vmMips;
        this.submissionTime = submissionTime;
        this.startTime = startTime;
        this.finishTime = finishTime;
        this.waitingTime = waitingTime;
        this.turnaroundTime = turnaroundTime;
        this.executionTime = executionTime;
        this.status = status;
    }

    public int getTaskId() {
        return taskId;
    }

    public long getLengthMi() {
        return lengthMi;
    }

    public int getVmId() {
        return vmId;
    }

    public double getVmMips() {
        return vmMips;
    }

    public double getSubmissionTime() {
        return submissionTime;
    }

    public double getStartTime() {
        return startTime;
    }

    public double getFinishTime() {
        return finishTime;
    }

    public double getWaitingTime() {
        return waitingTime;
    }

    public double getTurnaroundTime() {
        return turnaroundTime;
    }

    public double getExecutionTime() {
        return executionTime;
    }

    public String getStatus() {
        return status;
    }
}
