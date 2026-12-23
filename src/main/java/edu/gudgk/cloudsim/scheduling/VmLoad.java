package edu.gudgk.cloudsim.scheduling;

/**
 * Aggregated load of one VM in a trial.
 */
public final class VmLoad {

    private final int vmId;
    private final double mips;
    private final int taskCount;
    private final double busyTimeSeconds;

    public VmLoad(int vmId, double mips, int taskCount, double busyTimeSeconds) {
        this.vmId = vmId;
        this.mips = mips;
        this.taskCount = taskCount;
        this.busyTimeSeconds = busyTimeSeconds;
    }

    public int getVmId() {
        return vmId;
    }

    public double getMips() {
        return mips;
    }

    public int getTaskCount() {
        return taskCount;
    }

    public double getBusyTimeSeconds() {
        return busyTimeSeconds;
    }
}
