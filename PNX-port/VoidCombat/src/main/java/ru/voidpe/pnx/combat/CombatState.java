package ru.voidpe.pnx.combat;

import java.util.*;

/** Data-only state; zone coordinates belong to a specific PNX dimension. */
record CombatState(Boolean enabled, Integer durationSeconds, Set<String> safeWorlds, Map<String, Zone> zones) {
    CombatState {
        safeWorlds = Collections.unmodifiableSet(new TreeSet<>(safeWorlds));
        zones = Collections.unmodifiableMap(new TreeMap<>(zones));
    }
    static CombatState empty() { return new CombatState(null, null, Set.of(), Map.of()); }
    record Zone(String name, String world, int dimension, double x, double y, double z, int radius) {
        boolean contains(String folder, int dim, double px, double py, double pz, boolean ignoreY) {
            if (folder == null || !world.equalsIgnoreCase(folder) || dim != dimension) return false;
            double dx = px - x, dy = py - y, dz = pz - z;
            return dx * dx + dz * dz + (ignoreY ? 0 : dy * dy) <= (double) radius * radius;
        }
    }
}
