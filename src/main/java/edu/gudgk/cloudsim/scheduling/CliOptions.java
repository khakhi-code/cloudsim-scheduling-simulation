package edu.gudgk.cloudsim.scheduling;

import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * Command-line options of the simulation application.
 */
public final class CliOptions {

    private static final int MAX_TRIALS = 1000;

    private Path outputDir = Paths.get("results");
    private int trials = ExperimentRunner.DEFAULT_TRIALS;
    private int scalabilityTrials = ExperimentRunner.DEFAULT_SCALABILITY_TRIALS;
    private boolean help;

    private CliOptions() {
    }

    public static CliOptions parse(String[] args) {
        CliOptions options = new CliOptions();
        if (args == null) {
            return options;
        }
        for (int i = 0; i < args.length; i++) {
            String arg = args[i];
            if ("--help".equals(arg) || "-h".equals(arg)) {
                options.help = true;
            } else if ("--quick".equals(arg)) {
                options.trials = 5;
                options.scalabilityTrials = 3;
            } else if ("--output".equals(arg) || "-o".equals(arg)) {
                options.outputDir = Paths.get(requireValue(args, ++i, arg));
            } else if ("--trials".equals(arg)) {
                options.trials = parsePositiveInt(requireValue(args, ++i, arg), "--trials");
            } else if ("--scalability-trials".equals(arg)) {
                options.scalabilityTrials = parsePositiveInt(requireValue(args, ++i, arg), "--scalability-trials");
            } else {
                throw new IllegalArgumentException("Unknown option: " + arg);
            }
        }
        if (options.trials > MAX_TRIALS || options.scalabilityTrials > MAX_TRIALS) {
            throw new IllegalArgumentException("Number of trials must not exceed " + MAX_TRIALS);
        }
        return options;
    }

    private static String requireValue(String[] args, int index, String option) {
        if (index >= args.length) {
            throw new IllegalArgumentException("Missing value for " + option);
        }
        return args[index];
    }

    private static int parsePositiveInt(String text, String option) {
        try {
            int value = Integer.parseInt(text);
            if (value < 1) {
                throw new IllegalArgumentException(option + " must be at least 1, got " + text);
            }
            return value;
        } catch (NumberFormatException ex) {
            throw new IllegalArgumentException(option + " expects a positive integer, got '" + text + "'");
        }
    }

    public Path getOutputDir() {
        return outputDir;
    }

    public int getTrials() {
        return trials;
    }

    public int getScalabilityTrials() {
        return scalabilityTrials;
    }

    public boolean isHelp() {
        return help;
    }

    public static String usage() {
        return "Cloud Task Scheduling Simulation using CloudSim\n"
                + "\n"
                + "Usage:\n"
                + "  java -jar target/cloudsim-scheduling-simulation-1.0.0.jar [options]\n"
                + "\n"
                + "Options:\n"
                + "  -o, --output <dir>           Directory for CSV result files (default: results)\n"
                + "      --trials <n>             Seeds for Experiments 1 and 2 (default: 30)\n"
                + "      --scalability-trials <n> Seeds per task count in Experiment 3 (default: 15)\n"
                + "      --quick                  Fast smoke run (5 trials; 3 scalability trials)\n"
                + "  -h, --help                   Show this help message\n";
    }
}
