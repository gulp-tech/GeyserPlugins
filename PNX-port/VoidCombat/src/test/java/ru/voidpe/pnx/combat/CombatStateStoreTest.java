package ru.voidpe.pnx.combat;
import java.nio.file.*;
import java.util.*;
import java.io.IOException;

public final class CombatStateStoreTest {
    static void check(boolean ok, String m) { if (!ok) throw new AssertionError(m); }
    public static void main(String[] args) throws Exception {
        Path file = Files.createTempDirectory("combat-state").resolve("state.yml");
        var store = new CombatStateStore(file); check(store.load().equals(CombatState.empty()), "empty state");
        var zone = new CombatState.Zone("spawn", "world", 1, 1.5, 67, -4.25, 30);
        var state = new CombatState(true, 60, Set.of("world", "world@1"), Map.of("spawn", zone));
        store.save(state); check(store.load().equals(state), "round trip");
        check(zone.contains("WORLD", 1, 31.5, 9000, -4.25, true), "circle boundary");
        check(!zone.contains("world", 0, 1.5, 67, -4.25, true), "dimension isolated");
        check(!zone.contains("world", 1, 31.51, 67, -4.25, true), "outside circle");
        check(!zone.contains("world", 1, 1.5, 98, -4.25, false), "vertical boundary");
        Files.writeString(file, "enabled: false\nduration-seconds: 30\nsafe-worlds: [world]\nzones:\n  - name: Spawn\n    world: world\n    x: 1.5\n    y: 67\n    z: -4.25\n    radius: 30\n");
        var legacy = store.load(); check(legacy.zones().get("spawn").dimension() == 0 && !legacy.enabled(), "legacy format default dimension");
        for (String bad : List.of("zones: [broken\n", "zones: wrong\n", "safe-worlds: wrong\n", "duration-seconds: 99999\n", "unknown: 1\n", "zones: [{name: z, world: w, x: 0, y: 0, z: 0, radius: -1}]\n")) {
            Files.writeString(file, bad);
            try { store.load(); throw new AssertionError("bad file accepted: " + bad); } catch (IOException expected) {}
            check(Files.readString(file).equals(bad), "invalid file preserved");
        }
        System.out.println("CombatStateStoreTest passed");
    }
}
