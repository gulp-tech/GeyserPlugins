package ru.voidpe.pnx.gifts;

import java.nio.file.*;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** Verifies definition parsing without running commands or modifying the file. */
public final class GiftTypesTest {
    private static void ok(boolean condition, String what) { if (!condition) throw new AssertionError(what); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("gift-types-test-");
        try {
            Path file = dir.resolve("gifts.yml");
            Files.writeString(file, "gifts:\n  present:\n    display-name: '&dПодарок'\n    commands: ['give %player% diamond 1']\n  other: {}\n", StandardCharsets.UTF_8);
            var types = GiftTypes.load(file);
            ok(new ArrayList<>(types.keySet()).equals(List.of("present", "other")), "ordered keys");
            ok(types.get("present").equals("&dПодарок") && types.get("other").equals("other"), "names");
            try { types.put("x", "y"); throw new AssertionError("mutable types"); } catch (UnsupportedOperationException expected) {}
            for (String bad : List.of("gifts: [broken", "gifts: []", "gifts:\n  bad.name: {}\n", "gifts:\n  x: {}\n  x: {}\n", "gifts:\n  x:\n    display-name: 123\n")) {
                Files.writeString(file, bad, StandardCharsets.UTF_8);
                try { GiftTypes.load(file); throw new AssertionError("invalid types accepted: " + bad); } catch (java.io.IOException expected) {}
                ok(Files.readString(file).equals(bad), "invalid file was overwritten");
                ok(types.get("present").equals("&dПодарок"), "previous snapshot changed");
            }
            Files.delete(file); Files.createSymbolicLink(file, dir.resolve("elsewhere"));
            try { GiftTypes.load(file); throw new AssertionError("symlink accepted"); } catch (java.io.IOException expected) {}
            System.out.println("Gift type parsing and failure tests passed");
        } finally {
            try (var walk = Files.walk(dir)) { for (Path p : walk.sorted(Comparator.reverseOrder()).toList()) Files.deleteIfExists(p); }
        }
    }
}
