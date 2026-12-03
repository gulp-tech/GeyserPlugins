package ru.voidpe.geyser.commands;

import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Supplier;
import java.util.Set;

/** Pure text helpers, kept independent from Bukkit/Geyser for regression tests. */
final class SuggestionText {
    private static final int MAX_VALUE_LENGTH = 64;

    private SuggestionText() {
    }

    static List<String> clean(Iterable<String> raw, int limit) {
        if (raw == null || limit <= 0) return List.of();
        Set<String> unique = new LinkedHashSet<>();
        for (String candidate : raw) {
            if (candidate == null) continue;
            String value = candidate.trim();
            // Do not truncate or rewrite suggestions into a different command argument.
            if (value.isEmpty() || value.length() > MAX_VALUE_LENGTH || value.chars().anyMatch(Character::isISOControl)) continue;
            unique.add(value);
            if (unique.size() >= limit) break;
        }
        return List.copyOf(unique);
    }

    /** Per-refresh cache: never shared between players or subsequent refreshes. */
    static List<String> cachedCompletion(Map<String, List<String>> cache, String line,
                                         Supplier<? extends Iterable<String>> complete, int limit) {
        List<String> cached = cache.get(line);
        if (cached != null) return cached;
        List<String> result = clean(complete.get(), limit);
        cache.put(line, result);
        return result;
    }

    static String enumName(String command, int overload, int parameter) {
        String digest = java.util.UUID.nameUUIDFromBytes(command.toLowerCase(Locale.ROOT).getBytes(java.nio.charset.StandardCharsets.UTF_8)).toString().replace("-", "");
        return "vpc_" + digest + "_" + overload + "_" + parameter;
    }

    static String commandLine(String command, List<String> prefix) {
        StringBuilder result = new StringBuilder(command);
        for (String token : prefix) result.append(' ').append(quote(token));
        return result.append(' ').toString();
    }

    private static String quote(String token) {
        if (token.indexOf(' ') < 0 && token.indexOf('\t') < 0) return token;
        return '"' + token.replace("\\", "\\\\").replace("\"", "\\\"") + '"';
    }

}
