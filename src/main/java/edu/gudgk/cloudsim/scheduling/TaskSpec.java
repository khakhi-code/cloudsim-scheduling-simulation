package edu.gudgk.cloudsim.scheduling;

/**
 * An independent task (Cloudlet) that has to be executed on one VM.
 * The length is expressed in Millions of Instructions (MI).
 */
public final class TaskSpec {

    private final int id;
    private final long lengthMi;

    public TaskSpec(int id, long lengthMi) {
        if (id < 0) {
            throw new IllegalArgumentException("Task id must be non-negative: " + id);
        }
        if (lengthMi <= 0) {
            throw new IllegalArgumentException("Task length must be positive: " + lengthMi);
        }
        this.id = id;
        this.lengthMi = lengthMi;
    }

    public int getId() {
        return id;
    }

    public long getLengthMi() {
        return lengthMi;
    }

    @Override
    public String toString() {
        return "TaskSpec{id=" + id + ", lengthMi=" + lengthMi + "}";
    }
}
