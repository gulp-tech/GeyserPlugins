package ru.voidpe.geyser.description;

import java.io.BufferedReader;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.Collections;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.Properties;

/** Only changes Geyser's outgoing descriptions, never the Java command graph. */
public final class RussianCommandDescriptions {
    private static final Map<String, String> DESCRIPTIONS = load();
    private RussianCommandDescriptions() { }

    private static Map<String, String> load() {
        try (InputStream in = RussianCommandDescriptions.class.getResourceAsStream("/voidpe-command-descriptions.properties")) {
            if (in == null) return Collections.emptyMap();
            Properties p = new Properties();
            p.load(new BufferedReader(new InputStreamReader(in, StandardCharsets.UTF_8)));
            Map<String, String> map = new HashMap<>();
            for (String key : p.stringPropertyNames()) {
                String description = p.getProperty(key).trim();
                if (!description.isEmpty()) map.put(key.toLowerCase(Locale.ROOT), description);
            }
            return Collections.unmodifiableMap(map);
        } catch (Exception e) {
            // An absent or invalid dictionary must not prevent a player joining.
            return Collections.emptyMap();
        }
    }

    public static String translate(String original, String command) {
        if (command == null) return original;
        String key = command.toLowerCase(Locale.ROOT);
        String text = DESCRIPTIONS.get(key);
        if (text == null) {
            int colon = key.indexOf(':');
            if (colon >= 0 && colon + 1 < key.length()) {
                String prefix = key.substring(0, colon);
                // WorldEdit names may start with a slash (the // commands).
                String suffix = key.substring(colon + 1);
                if (prefix.equals("worldedit") || prefix.equals("fawe")) {
                    text = DESCRIPTIONS.get("/" + suffix.replaceFirst("^/", ""));
                } else {
                    text = DESCRIPTIONS.get(suffix);
                }
            }
        }
        if (text != null) return "\u00a76" + text;
        if (original == null || original.isBlank()) return "\u00a76Команда сервера";
        String normalized = original.trim().toLowerCase(Locale.ROOT);
        if (normalized.equals("registered mycommand command") || normalized.equals("deluxemenus main commands")) {
            return "\u00a76Команда сервера";
        }
        return original;
    }
}
