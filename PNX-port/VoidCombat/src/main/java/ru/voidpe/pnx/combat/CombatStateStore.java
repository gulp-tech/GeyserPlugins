package ru.voidpe.pnx.combat;

import org.powernukkitx.utils.Config;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** Validates legacy-format state.yml and saves atomically without silently dropping malformed protection. */
final class CombatStateStore {
    private final Path path;
    CombatStateStore(Path path) { this.path = path; }
    CombatState load() throws IOException {
        if (!Files.exists(path)) return CombatState.empty();
        if (!Files.isRegularFile(path) || !Files.isReadable(path)) throw new IOException("state.yml недоступен");
        try {
            Config c = new Config(path.toFile(), Config.YAML);
            if (!c.isCorrect()) throw new IOException("ошибка YAML");
            for (String key : c.getKeys(false)) if (!Set.of("enabled", "duration-seconds", "safe-worlds", "zones").contains(key))
                throw new IOException("неизвестное поле " + key);
            Boolean enabled = null; Integer duration = null;
            if (c.exists("enabled")) {
                if (!(c.get("enabled") instanceof Boolean b)) throw new IOException("enabled должен быть boolean"); enabled = b;
            }
            if (c.exists("duration-seconds")) duration = integer(c.get("duration-seconds"), 1, 3600, "duration-seconds");
            Set<String> worlds = new TreeSet<>();
            if (c.exists("safe-worlds")) {
                if (!(c.get("safe-worlds") instanceof List<?> list)) throw new IOException("safe-worlds должен быть списком");
                for (Object o : list) {
                    if (!(o instanceof String text) || text.isBlank() || text.length() > 256 || text.indexOf('\n') >= 0 || text.indexOf('\r') >= 0)
                        throw new IOException("неверное имя мира");
                    if (!worlds.add(text.trim().toLowerCase(Locale.ROOT))) throw new IOException("повтор мира");
                }
            }
            Map<String, CombatState.Zone> zones = new TreeMap<>();
            if (c.exists("zones")) {
                if (!(c.get("zones") instanceof List<?> list)) throw new IOException("zones должен быть списком");
                for (Object row : list) {
                    if (!(row instanceof Map<?, ?> m)) throw new IOException("неверная запись зоны");
                    for (Object k : m.keySet()) if (!(k instanceof String) || !Set.of("name", "world", "dimension", "x", "y", "z", "radius").contains(k)) throw new IOException("неизвестное поле зоны");
                    if (!(m.get("name") instanceof String rawName) || !rawName.matches("[A-Za-z0-9_-]{1,32}")) throw new IOException("неверное имя зоны");
                    String name = rawName.toLowerCase(Locale.ROOT);
                    if (!(m.get("world") instanceof String world) || world.isBlank() || world.length() > 256 || world.indexOf('\n') >= 0 || world.indexOf('\r') >= 0) throw new IOException("неверный мир зоны");
                    int dim = m.containsKey("dimension") ? integer(m.get("dimension"), 0, 2, "dimension") : 0;
                    int radius = integer(m.get("radius"), 1, 1000, "radius");
                    var z = new CombatState.Zone(name, world, dim, coordinate(m.get("x")), coordinate(m.get("y")), coordinate(m.get("z")), radius);
                    if (zones.putIfAbsent(name, z) != null) throw new IOException("повтор зоны " + name);
                }
            }
            return new CombatState(enabled, duration, worlds, zones);
        } catch (IOException e) { throw e; }
        catch (RuntimeException e) { throw new IOException("некорректный state.yml", e); }
    }
    private static double coordinate(Object raw) throws IOException {
        if (!(raw instanceof Number n) || !Double.isFinite(n.doubleValue()) || Math.abs(n.doubleValue()) > 30_000_000) throw new IOException("неверная координата");
        return n.doubleValue();
    }
    private static int integer(Object raw, int min, int max, String key) throws IOException {
        if (!(raw instanceof Number n)) throw new IOException("неверное число " + key);
        double d = n.doubleValue();
        if (!Double.isFinite(d) || d != Math.rint(d) || d < min || d > max) throw new IOException("число вне диапазона " + key);
        return (int) d;
    }
    void save(CombatState state) throws IOException {
        Path parent = path.toAbsolutePath().getParent(); Files.createDirectories(parent);
        Path tmp = Files.createTempFile(parent, ".combat-state-", ".yml");
        try {
            Config c = new Config(tmp.toFile(), Config.YAML);
            if (state.enabled() != null) c.set("enabled", state.enabled());
            if (state.durationSeconds() != null) c.set("duration-seconds", state.durationSeconds());
            c.set("safe-worlds", new ArrayList<>(state.safeWorlds()));
            List<Map<String, Object>> zones = new ArrayList<>();
            for (var z : state.zones().values()) {
                Map<String,Object> row = new LinkedHashMap<>();
                row.put("name", z.name()); row.put("world", z.world()); row.put("dimension", z.dimension());
                row.put("x", z.x()); row.put("y", z.y()); row.put("z", z.z()); row.put("radius", z.radius()); zones.add(row);
            }
            c.set("zones", zones);
            if (!c.save() || !new CombatStateStore(tmp).load().equals(state)) throw new IOException("не удалось проверить записанный state.yml");
            try { Files.move(tmp, path, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING); }
            catch (AtomicMoveNotSupportedException e) { throw new IOException("атомарная запись не поддерживается", e); }
        } finally { Files.deleteIfExists(tmp); }
    }
}
