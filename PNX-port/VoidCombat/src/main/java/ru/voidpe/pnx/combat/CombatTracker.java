package ru.voidpe.pnx.combat;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.LongSupplier;

/** Ephemeral monotonic combat tags. Never claim persistence across a restart. */
public final class CombatTracker {
    private final Map<UUID, Long> startNanos = new ConcurrentHashMap<>();
    private final LongSupplier clock;
    private final long durationNanos;
    public CombatTracker(long seconds, LongSupplier clock) {
        if (seconds < 1 || seconds > 3600) throw new IllegalArgumentException("duration must be 1..3600 seconds");
        this.durationNanos = seconds * 1_000_000_000L;
        this.clock = Objects.requireNonNull(clock);
    }
    public void tag(UUID player) { startNanos.put(Objects.requireNonNull(player), clock.getAsLong()); }
    public boolean active(UUID player) { return remainingNanos(player) > 0; }
    public long remainingNanos(UUID player) {
        Long start = startNanos.get(Objects.requireNonNull(player));
        if (start == null) return 0;
        long elapsed = clock.getAsLong() - start;
        if (elapsed >= 0 && elapsed < durationNanos) return durationNanos - elapsed;
        startNanos.remove(player, start); return 0;
    }
    public long durationNanos() { return durationNanos; }
    public void clear(UUID player) { startNanos.remove(Objects.requireNonNull(player)); }
    public void clearAll() { startNanos.clear(); }
}
