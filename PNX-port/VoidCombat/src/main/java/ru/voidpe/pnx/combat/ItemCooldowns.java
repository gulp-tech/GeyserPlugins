package ru.voidpe.pnx.combat;

import java.util.*;
import java.util.function.LongSupplier;

/** In-memory cooldowns, using monotonic time and isolated per player and item. */
final class ItemCooldowns {
    private record Entry(long start, long duration) {}
    private final Map<UUID, Map<String, Entry>> entries = new HashMap<>();
    private final LongSupplier clock;
    ItemCooldowns(LongSupplier clock) { this.clock = Objects.requireNonNull(clock); }
    void start(UUID id, String key, int seconds) {
        if (seconds <= 0 || seconds > 86400) throw new IllegalArgumentException("seconds must be 1..86400");
        entries.computeIfAbsent(id, ignored -> new HashMap<>()).put(key, new Entry(clock.getAsLong(), seconds * 1_000_000_000L));
    }
    long remainingNanos(UUID id, String key) {
        Map<String, Entry> byKey = entries.get(id);
        if (byKey == null) return 0;
        Entry entry = byKey.get(key);
        if (entry == null) return 0;
        long elapsed = clock.getAsLong() - entry.start;
        if (elapsed >= 0 && elapsed < entry.duration) return entry.duration - elapsed;
        byKey.remove(key); if (byKey.isEmpty()) entries.remove(id);
        return 0;
    }
    void clear(UUID id) { entries.remove(id); }
    void clearAll() { entries.clear(); }
}
