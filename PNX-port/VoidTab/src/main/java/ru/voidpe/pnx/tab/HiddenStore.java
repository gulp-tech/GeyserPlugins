package ru.voidpe.pnx.tab;

import org.powernukkitx.utils.Config;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** Legacy-compatible hidden.yml, with validation and atomic replace. */
final class HiddenStore {
    private final Path file;
    HiddenStore(Path file) { this.file = file; }
    Set<UUID> load() throws IOException {
        if (!Files.exists(file)) return new HashSet<>();
        if (!Files.isRegularFile(file) || !Files.isReadable(file)) throw new IOException("hidden.yml недоступен");
        try {
            Config cfg = new Config(file.toFile(), Config.YAML);
            if (!cfg.isCorrect()) throw new IOException("повреждённый hidden.yml");
            if (!cfg.exists("hidden")) return new HashSet<>();
            Object raw = cfg.get("hidden");
            if (!(raw instanceof List<?> list)) throw new IOException("hidden должен быть списком UUID");
            Set<UUID> result = new HashSet<>();
            for (Object item : list) {
                if (!(item instanceof String text)) throw new IOException("некорректный UUID в hidden.yml");
                UUID id = UUID.fromString(text);
                if (!id.toString().equalsIgnoreCase(text)) throw new IOException("некорректный UUID в hidden.yml");
                result.add(id);
            }
            return result;
        } catch (IOException e) { throw e; }
        catch (RuntimeException e) { throw new IOException("ошибка hidden.yml", e); }
    }
    void save(Set<UUID> ids) throws IOException {
        Path parent = file.toAbsolutePath().getParent(); Files.createDirectories(parent);
        Path temp = Files.createTempFile(parent, ".hidden-", ".yml");
        try {
            Config cfg = new Config(temp.toFile(), Config.YAML);
            List<String> list = ids.stream().map(UUID::toString).sorted().toList();
            cfg.set("hidden", list);
            if (!cfg.save() || !new HiddenStore(temp).load().equals(ids)) throw new IOException("проверка записи hidden.yml не прошла");
            try { Files.move(temp, file, StandardCopyOption.ATOMIC_MOVE, StandardCopyOption.REPLACE_EXISTING); }
            catch (AtomicMoveNotSupportedException e) { throw new IOException("атомарная запись не поддерживается", e); }
        } finally { Files.deleteIfExists(temp); }
    }
}
