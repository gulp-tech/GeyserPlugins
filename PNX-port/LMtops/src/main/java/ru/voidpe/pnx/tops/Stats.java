package ru.voidpe.pnx.tops;

import java.util.*;

/** Data model and deterministic top calculation, independent of the platform. */
record Stats(String name, long kills, long deaths, long blocks, long playtime) {
    Stats {
        if (name == null || name.length() > 64 || name.chars().anyMatch(c -> Character.isISOControl(c) || c == '§')) throw new IllegalArgumentException("invalid name");
        if (kills < 0 || deaths < 0 || blocks < 0 || playtime < 0) throw new IllegalArgumentException("negative value");
    }
    static Stats empty(String name) { return new Stats(name, 0, 0, 0, 0); }
    Stats named(String value) { return new Stats(value, kills, deaths, blocks, playtime); }
    static long add(long a, long b) { if (b < 0) throw new IllegalArgumentException(); return a > Long.MAX_VALUE - b ? Long.MAX_VALUE : a + b; }
    Stats increment(String field, long amount) {
        return switch (field) {
            case "kills" -> new Stats(name, add(kills,amount), deaths, blocks, playtime);
            case "deaths" -> new Stats(name, kills, add(deaths,amount), blocks, playtime);
            case "blocks" -> new Stats(name, kills, deaths, add(blocks,amount), playtime);
            case "playtime" -> new Stats(name, kills, deaths, blocks, add(playtime,amount));
            default -> throw new IllegalArgumentException("unknown field");
        };
    }
    long value(String field) {
        return switch (field) { case "kills" -> kills; case "deaths" -> deaths; case "blocks" -> blocks; case "playtime" -> playtime; default -> throw new IllegalArgumentException("unknown field"); };
    }
    record Entry(UUID id, Stats stats) {}
    static List<Entry> top(Map<UUID, Stats> players, String field, int limit) {
        if (!Set.of("kills","deaths","blocks","playtime").contains(field)) throw new IllegalArgumentException("unknown field");
        if (limit < 0 || limit > 100) throw new IllegalArgumentException("invalid limit");
        return players.entrySet().stream().map(e -> new Entry(e.getKey(), e.getValue()))
            .sorted(Comparator.<Entry>comparingLong(e -> e.stats.value(field)).reversed()
                .thenComparing(e -> e.stats.name, String.CASE_INSENSITIVE_ORDER).thenComparing(e -> e.id.toString()))
            .limit(limit).toList();
    }
}
