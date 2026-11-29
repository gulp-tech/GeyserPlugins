package ru.voidpe.pnx.combat;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.LongSupplier;

/** Monotonic, in-memory combat tags; changing duration affects only future tags. */
public final class CombatTracker {
    private record Tag(long start, long duration) {}
    private final Map<UUID, Tag> tags = new ConcurrentHashMap<>();
    private final LongSupplier clock;
    private volatile long durationNanos;
    public CombatTracker(long seconds, LongSupplier clock) {
        this.clock = Objects.requireNonNull(clock); setDuration(seconds);
    }
    public void setDuration(long seconds) {
        if (seconds < 1 || seconds > 3600) throw new IllegalArgumentException("duration must be 1..3600 seconds");
        this.durationNanos = seconds * 1_000_000_000L;
    }
    public void tag(UUID player) { tags.put(Objects.requireNonNull(player), new Tag(clock.getAsLong(), durationNanos)); }
    public boolean active(UUID player) { return remainingNanos(player) > 0; }
    public long remainingNanos(UUID player) {
        Tag tag = tags.get(Objects.requireNonNull(player));
        if (tag == null) return 0;
        long elapsed = clock.getAsLong() - tag.start();
        if (elapsed >= 0 && elapsed < tag.duration()) return tag.duration() - elapsed;
        tags.remove(player, tag); return 0;
    }
    public long durationNanos() { return durationNanos; }
    public long tagDurationNanos(UUID player) {
        Tag tag = tags.get(Objects.requireNonNull(player)); return tag == null ? durationNanos : tag.duration();
    }
    public void clear(UUID player) { tags.remove(Objects.requireNonNull(player)); }
    public void clearAll() { tags.clear(); }
}
