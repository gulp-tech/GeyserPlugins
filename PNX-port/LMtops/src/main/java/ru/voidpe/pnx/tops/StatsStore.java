package ru.voidpe.pnx.tops;

import org.powernukkitx.utils.Config;
import java.io.IOException;
import java.nio.file.*;
import java.util.*;

/** Separate PNX state: strictly validated and atomically replaced, never Bukkit data. */
final class StatsStore {
    private final Path file;
    StatsStore(Path file) { this.file=file; }
    Map<UUID,Stats> load() throws IOException {
        if (!Files.exists(file)) return new HashMap<>();
        if (!Files.isRegularFile(file) || !Files.isReadable(file)) throw new IOException("playerdata-pnx.yml unavailable");
        try {
            Config c=new Config(file.toFile(), Config.YAML);
            if (!c.isCorrect() || !c.getKeys(false).equals(Set.of("players")) || !(c.get("players") instanceof List<?> rows)) throw new IOException("invalid player data");
            Map<UUID,Stats> result=new HashMap<>();
            for (Object row: rows) {
                if (!(row instanceof Map<?,?> m) || !m.keySet().equals(Set.of("uuid","name","kills","deaths","blocks","playtime"))) throw new IOException("invalid player entry");
                if (!(m.get("uuid") instanceof String idText) || !(m.get("name") instanceof String name)) throw new IOException("invalid identity");
                UUID id=UUID.fromString(idText);
                if (!id.toString().equalsIgnoreCase(idText)) throw new IOException("invalid UUID");
                Stats stat=new Stats(name, integer(m.get("kills")), integer(m.get("deaths")), integer(m.get("blocks")), integer(m.get("playtime")));
                if (result.putIfAbsent(id,stat)!=null) throw new IOException("duplicate UUID");
            }
            return result;
        } catch (IOException e) { throw e; }
        catch (RuntimeException e) { throw new IOException("invalid playerdata-pnx.yml",e); }
    }
    private static long integer(Object v) throws IOException {
        if (!(v instanceof Byte || v instanceof Short || v instanceof Integer || v instanceof Long)) throw new IOException("invalid counter type");
        long n=((Number)v).longValue(); if (n<0) throw new IOException("negative counter"); return n;
    }
    void save(Map<UUID,Stats> players) throws IOException {
        Path parent=file.toAbsolutePath().getParent(); Files.createDirectories(parent);
        Path tmp=Files.createTempFile(parent,".lmtops-", ".yml");
        try {
            Config c=new Config(tmp.toFile(), Config.YAML); List<Map<String,Object>> rows=new ArrayList<>();
            players.entrySet().stream().sorted(Map.Entry.comparingByKey()).forEach(e -> {
                Stats s=e.getValue(); Map<String,Object> row=new LinkedHashMap<>();
                row.put("uuid",e.getKey().toString()); row.put("name",s.name()); row.put("kills",s.kills()); row.put("deaths",s.deaths()); row.put("blocks",s.blocks()); row.put("playtime",s.playtime()); rows.add(row);
            });
            c.set("players",rows);
            if (!c.save() || !new StatsStore(tmp).load().equals(players)) throw new IOException("saved data failed verification");
            try { Files.move(tmp,file,StandardCopyOption.ATOMIC_MOVE,StandardCopyOption.REPLACE_EXISTING); }
            catch (AtomicMoveNotSupportedException e) { throw new IOException("atomic move unsupported",e); }
        } finally { Files.deleteIfExists(tmp); }
    }
}
