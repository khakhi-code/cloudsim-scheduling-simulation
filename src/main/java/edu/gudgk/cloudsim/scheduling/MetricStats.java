package edu.gudgk.cloudsim.scheduling;

/**
 * Descriptive statistics (mean, sample standard deviation, min, max) of one metric.
 */
public final class MetricStats {

    private final double mean;
    private final double std;
    private final double min;
    private final double max;
    private final int count;

    private MetricStats(double mean, double std, double min, double max, int count) {
        this.mean = mean;
        this.std = std;
        this.min = min;
        this.max = max;
        this.count = count;
    }

    public static MetricStats of(double[] values) {
        if (values == null || values.length == 0) {
            throw new IllegalArgumentException("At least one value is required");
        }
        int n = values.length;
        double sum = 0.0;
        double min = Double.POSITIVE_INFINITY;
        double max = Double.NEGATIVE_INFINITY;
        for (double value : values) {
            if (Double.isNaN(value) || Double.isInfinite(value)) {
                throw new IllegalArgumentException("Metric values must be finite");
            }
            sum += value;
            min = Math.min(min, value);
            max = Math.max(max, value);
        }
        double mean = sum / n;
        double sumSquares = 0.0;
        for (double value : values) {
            double diff = value - mean;
            sumSquares += diff * diff;
        }
        double std = n > 1 ? Math.sqrt(sumSquares / (n - 1)) : 0.0; // sample std (n-1)
        return new MetricStats(mean, std, min, max, n);
    }

    public double getMean() {
        return mean;
    }

    public double getStd() {
        return std;
    }

    public double getMin() {
        return min;
    }

    public double getMax() {
        return max;
    }

    public int getCount() {
        return count;
    }
}
