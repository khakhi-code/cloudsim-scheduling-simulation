package edu.gudgk.cloudsim.scheduling;

/**
 * Entry point of the CloudSim task-scheduling simulation.
 */
public final class Main {

    private Main() {
    }

    public static void main(String[] args) {
        try {
            CliOptions options = CliOptions.parse(args);
            if (options.isHelp()) {
                System.out.println(CliOptions.usage());
                return;
            }

            ExperimentRunner runner = new ExperimentRunner(options.getOutputDir(),
                    options.getTrials(), options.getScalabilityTrials());
            RunSummary summary = runner.run();
            ConsoleReporter.print(System.out, summary);
        } catch (IllegalArgumentException ex) {
            System.err.println("Error: " + ex.getMessage());
            System.err.println();
            System.err.println(CliOptions.usage());
            System.exit(2);
        } catch (Exception ex) {
            System.err.println("Simulation failed: " + ex.getMessage());
            ex.printStackTrace(System.err);
            System.exit(1);
        }
    }
}
