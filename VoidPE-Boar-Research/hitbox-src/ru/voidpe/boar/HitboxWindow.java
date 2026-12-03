package ru.voidpe.boar;

/** Alert-only heuristic; caller feeds only attacks whose geometry was evaluated. */
public final class HitboxWindow {
    private int misses;
    private long start;
    public boolean record(boolean eligible, boolean miss, long nowNanos) {
        if (!eligible || !miss) { misses = 0; start = 0; return false; }
        if (misses == 0 || nowNanos < start || nowNanos - start > 5_000_000_000L) {
            start = nowNanos; misses = 1; return false;
        }
        if (++misses < 5) return false;
        misses = 0; start = 0;
        return true;
    }
}
