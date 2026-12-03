package ru.voidpe.boar;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;

/** One session's monotonic sliding windows. Call while holding the listener's lock. */
public final class KickWindow {
    private final Map<String, ArrayDeque<Long>> byFamily = new HashMap<>();
    private boolean scheduled;

    public boolean record(String family, long nowNanos, KickSettings settings, boolean invalidPacket) {
        if (!settings.enabled() || scheduled) return false;
        if (invalidPacket) {
            if (!settings.invalidPacketKick()) return false;
            scheduled = true;
            return true;
        }
        ArrayDeque<Long> times = byFamily.computeIfAbsent(family, ignored -> new ArrayDeque<>());
        long windowNanos = settings.windowSeconds() * 1_000_000_000L;
        while (!times.isEmpty() && nowNanos - times.peekFirst() > windowNanos) times.removeFirst();
        times.addLast(nowNanos);
        // Bound memory per player/check while keeping the oldest timestamp in the active window.
        // Keep at most threshold events: replace only the newest when full so a sustained stream
        // may still span the configured minimum rather than becoming a continuous short burst.
        while (times.size() > settings.threshold()) times.removeLast();
        if (times.size() >= settings.threshold()
                && nowNanos - times.peekFirst() >= settings.minimumSpanSeconds() * 1_000_000_000L) {
            scheduled = true;
            return true;
        }
        return false;
    }
}
