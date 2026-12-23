package edu.gudgk.cloudsim.scheduling;

import java.util.Collections;
import java.util.Comparator;
import java.util.List;

import org.cloudbus.cloudsim.Cloudlet;
import org.cloudbus.cloudsim.DatacenterBroker;

/**
 * CloudSim broker that enforces the dispatch order and VM placement computed by
 * {@link SchedulePlanner}.
 *
 * <p>CloudSim's default {@code submitCloudlets()} performs a simple round-robin
 * assignment for unbound cloudlets. Here every cloudlet is pre-bound to its
 * planned VM, the list is sorted by dispatch rank, and the sorted list is
 * submitted through CloudSim's normal event mechanism. Because each VM uses a
 * one-PE {@code CloudletSchedulerSpaceShared}, cloudlets bound to the same VM
 * are queued and executed in that order.</p>
 */
public final class SchedulingBroker extends DatacenterBroker {

    private final SchedulePlan plan;

    public SchedulingBroker(String name, SchedulePlan plan) throws Exception {
        super(name);
        if (plan == null) {
            throw new IllegalArgumentException("Schedule plan must not be null");
        }
        this.plan = plan;
    }

    @Override
    protected void submitCloudlets() {
        List<Cloudlet> cloudlets = getCloudletList();

        // CloudSim delivers same-time events in submission order. Sorting here
        // therefore defines the exact order in which each VM receives its queue.
        Collections.sort(cloudlets, new Comparator<Cloudlet>() {
            @Override
            public int compare(Cloudlet a, Cloudlet b) {
                return Integer.compare(plan.assignmentForTask(a.getCloudletId()).getDispatchRank(),
                        plan.assignmentForTask(b.getCloudletId()).getDispatchRank());
            }
        });

        for (Cloudlet cloudlet : cloudlets) {
            cloudlet.setVmId(plan.assignmentForTask(cloudlet.getCloudletId()).getVmId());
        }
        super.submitCloudlets();
    }

    public SchedulePlan getPlan() {
        return plan;
    }
}
