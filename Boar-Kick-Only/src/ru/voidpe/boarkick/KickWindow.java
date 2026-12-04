package ru.voidpe.boarkick;

import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;

/** All times are monotonic nanoseconds, one instance per player. */
public final class KickWindow {
    private final Map<String, ArrayDeque<Long>> events = new HashMap<>();
    private boolean kicked;
    public boolean add(String key, long now) {
        if (kicked) return false;
        ArrayDeque<Long> times = events.computeIfAbsent(key, k -> new ArrayDeque<>());
        if (!times.isEmpty() && now < times.peekLast()) times.clear();
        while (!times.isEmpty() && now - times.peekFirst() > 90_000_000_000L) times.removeFirst();
        times.addLast(now);
        while (times.size() > 256) times.removeFirst();
        if (times.size() >= 12 && now - times.peekFirst() >= 8_000_000_000L) {
            kicked = true;
            return true;
        }
        return false;
    }
}
