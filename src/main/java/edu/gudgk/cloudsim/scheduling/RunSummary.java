package edu.gudgk.cloudsim.scheduling;

import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

/**
 * Outcome of a complete experiment-suite run.
 */
public final class RunSummary {

    private final Path resultsDir;
    private final List<TrialResult> trials;
    private final List<SummaryRow> summaryRows;
    private final double maxTimingDeviation;
    private final long elapsedMillis;
    private final List<String> generatedFiles;

    public RunSummary(Path resultsDir, List<TrialResult> trials, List<SummaryRow> summaryRows,
                      long elapsedMillis, List<String> generatedFiles) {
        this.resultsDir = resultsDir;
        this.trials = Collections.unmodifiableList(new ArrayList<TrialResult>(trials));
        this.summaryRows = Collections.unmodifiableList(new ArrayList<SummaryRow>(summaryRows));
        this.elapsedMillis = elapsedMillis;
        this.generatedFiles = Collections.unmodifiableList(new ArrayList<String>(generatedFiles));
        double maxDeviation = 0.0;
        for (TrialResult trial : trials) {
            maxDeviation = Math.max(maxDeviation, trial.getMaxTimingDeviation());
        }
        this.maxTimingDeviation = maxDeviation;
    }

    public Path getResultsDir() {
        return resultsDir;
    }

    public List<TrialResult> getTrials() {
        return trials;
    }

    public List<SummaryRow> getSummaryRows() {
        return summaryRows;
    }

    public double getMaxTimingDeviation() {
        return maxTimingDeviation;
    }

    public long getElapsedMillis() {
        return elapsedMillis;
    }

    public List<String> getGeneratedFiles() {
        return generatedFiles;
    }
}
