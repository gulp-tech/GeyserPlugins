package ru.voidpe.pnx.rtpzone;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/** Server-thread snapshots; initial position is a baseline, not an entry. */
final class PositionMonitor {
    record BlockPosition(String world, int dimension, int x, int y, int z) {}
    private final Map<UUID, BlockPosition> positions = new HashMap<>();

    boolean changed(UUID id, BlockPosition current) {
        BlockPosition previous = positions.put(id, current);
        return previous != null && !previous.equals(current);
    }
    void forget(UUID id) { positions.remove(id); }
}
