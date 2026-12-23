package edu.gudgk.cloudsim.scheduling;

import java.util.Locale;

/**
 * Small helpers for CSV generation and deterministic number formatting.
 */
final class CsvSupport {

    private CsvSupport() {
    }

    static String fmt(double value) {
        if (Math.abs(value) < 0.0000005) {
            value = 0.0; // avoid "-0.000000"
        }
        return String.format(Locale.US, "%.6f", value);
    }

    static String escape(String value) {
        if (value == null) {
            return "";
        }
        boolean needsQuotes = value.indexOf(',') >= 0 || value.indexOf('"') >= 0
                || value.indexOf('\n') >= 0 || value.indexOf('\r') >= 0;
        if (!needsQuotes) {
            return value;
        }
        return '"' + value.replace("\"", "\"\"") + '"';
    }

    static String row(String... fields) {
        StringBuilder sb = new StringBuilder();
        for (int i = 0; i < fields.length; i++) {
            if (i > 0) {
                sb.append(',');
            }
            sb.append(escape(fields[i]));
        }
        return sb.toString();
    }
}
