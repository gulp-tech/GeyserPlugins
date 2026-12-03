package ru.voidpe.boar;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.nio.file.FileAlreadyExistsException;
import java.util.Properties;

/** A separate, deliberately explicit kick policy; does not alter Boar's mitigation config. */
public record KickSettings(boolean enabled, int threshold, int windowSeconds, int minimumSpanSeconds, boolean invalidPacketKick) {
    private static final String DEFAULTS = """
        # VoidPE test kick policy. Applied on full server restart, not /boar reload.
        # IMPORTANT: this independent policy can kick even if Boar disable-mitigations is true.
        enabled=true
        # Same check family, same player session, within this time window.
        threshold=12
        window-seconds=90
        # Flags must span at least this many seconds; a single packet burst cannot trigger a kick.
        minimum-span-seconds=8
        # Only malformed non-finite movement data flagged by Boar's BadPacketA.
        invalid-packet-kick=true
        """;

    public static KickSettings load(Path folder) throws IOException {
        Files.createDirectories(folder);
        Path file = folder.resolve("voidpe-kick.properties");
        try {
            Files.writeString(file, DEFAULTS, StandardCharsets.UTF_8, StandardOpenOption.CREATE_NEW);
        } catch (FileAlreadyExistsException ignored) {
            // Never replace a server administrator's existing settings.
        }
        Properties p = new Properties();
        try (Reader reader = Files.newBufferedReader(file, StandardCharsets.UTF_8)) { p.load(reader); }
        boolean enabled = bool(p, "enabled", true);
        boolean invalid = bool(p, "invalid-packet-kick", true);
        int threshold = integer(p, "threshold", 12, 6, 200);
        int window = integer(p, "window-seconds", 90, 10, 300);
        int span = integer(p, "minimum-span-seconds", 8, 1, 300);
        if (span >= window) throw new IllegalArgumentException("minimum-span-seconds must be less than window-seconds");
        return new KickSettings(enabled, threshold, window, span, invalid);
    }
    private static boolean bool(Properties p, String key, boolean def) {
        String s = p.getProperty(key, Boolean.toString(def)).trim();
        if (s.equalsIgnoreCase("true")) return true;
        if (s.equalsIgnoreCase("false")) return false;
        throw new IllegalArgumentException("invalid boolean: " + key);
    }
    private static int integer(Properties p, String key, int def, int min, int max) {
        int value = Integer.parseInt(p.getProperty(key, Integer.toString(def)).trim());
        if (value < min || value > max) throw new IllegalArgumentException(key + " out of range " + min + ".." + max);
        return value;
    }
}
