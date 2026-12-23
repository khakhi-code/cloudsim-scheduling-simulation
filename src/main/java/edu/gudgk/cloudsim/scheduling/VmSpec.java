package edu.gudgk.cloudsim.scheduling;

import java.util.ArrayList;
import java.util.List;

/**
 * Specification of a virtual machine in the simulated data center.
 *
 * <p>The default experiment uses four heterogeneous VM classes with
 * 1,000, 1,500, 2,000 and 2,500 MIPS. When more than four VMs are requested
 * (not used by the default experiments, but supported by the model) the speed
 * profile is repeated cyclically.</p>
 */
public final class VmSpec {

    public static final double[] DEFAULT_SPEEDS_MIPS = {1000.0, 1500.0, 2000.0, 2500.0};
    public static final int DEFAULT_PES = 1;
    public static final int DEFAULT_RAM_MB = 1024;
    public static final long DEFAULT_BW_MBPS = 1000L;
    public static final long DEFAULT_SIZE_MB = 10000L;

    private final int id;
    private final double mips;
    private final int pes;
    private final int ramMb;
    private final long bwMbps;
    private final long sizeMb;

    public VmSpec(int id, double mips, int pes, int ramMb, long bwMbps, long sizeMb) {
        if (id < 0) {
            throw new IllegalArgumentException("VM id must be non-negative: " + id);
        }
        if (!(mips > 0.0) || Double.isInfinite(mips) || Double.isNaN(mips)) {
            throw new IllegalArgumentException("VM MIPS must be finite and positive: " + mips);
        }
        if (pes <= 0 || ramMb <= 0 || bwMbps <= 0 || sizeMb <= 0) {
            throw new IllegalArgumentException("VM resources must be positive");
        }
        this.id = id;
        this.mips = mips;
        this.pes = pes;
        this.ramMb = ramMb;
        this.bwMbps = bwMbps;
        this.sizeMb = sizeMb;
    }

    /**
     * Creates {@code count} heterogeneous VMs with ids 0..count-1 and speeds
     * cycling through 1000, 1500, 2000 and 2500 MIPS.
     */
    public static List<VmSpec> heterogeneous(int count) {
        if (count <= 0) {
            throw new IllegalArgumentException("VM count must be positive: " + count);
        }
        List<VmSpec> vms = new ArrayList<VmSpec>(count);
        for (int i = 0; i < count; i++) {
            double mips = DEFAULT_SPEEDS_MIPS[i % DEFAULT_SPEEDS_MIPS.length];
            vms.add(new VmSpec(i, mips, DEFAULT_PES, DEFAULT_RAM_MB, DEFAULT_BW_MBPS, DEFAULT_SIZE_MB));
        }
        return vms;
    }

    public int getId() {
        return id;
    }

    public double getMips() {
        return mips;
    }

    public int getPes() {
        return pes;
    }

    public int getRamMb() {
        return ramMb;
    }

    public long getBwMbps() {
        return bwMbps;
    }

    public long getSizeMb() {
        return sizeMb;
    }

    @Override
    public String toString() {
        return "VmSpec{id=" + id + ", mips=" + mips + "}";
    }
}
