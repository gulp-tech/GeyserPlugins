package ru.voidpe.pnx.tab;
import java.nio.file.*;
import java.util.*;
import java.io.IOException;

public final class HiddenStoreTest {
    private static void check(boolean condition, String msg) { if (!condition) throw new AssertionError(msg); }
    public static void main(String[] args) throws Exception {
        Path dir = Files.createTempDirectory("voidtab-hidden-test"), file = dir.resolve("hidden.yml");
        HiddenStore store = new HiddenStore(file); UUID first = UUID.randomUUID(), second = UUID.randomUUID();
        check(store.load().isEmpty(), "new store empty");
        Set<UUID> expected = new HashSet<>(List.of(first, second)); store.save(expected);
        check(store.load().equals(expected), "two UUIDs round trip");
        store.save(Set.of()); check(store.load().isEmpty(), "empty list round trip");
        Files.writeString(file, "hidden:\n  - '" + first + "'\n");
        check(store.load().equals(Set.of(first)), "legacy Bukkit hidden.yml");
        for (String bad : List.of("hidden: [oops\n", "hidden: nope\n", "hidden:\n - not-a-uuid\n")) {
            Files.writeString(file, bad);
            try { store.load(); throw new AssertionError("corrupt file accepted"); } catch (IOException expectedError) {}
            check(Files.readString(file).equals(bad), "corrupt source not overwritten");
        }
        System.out.println("HiddenStoreTest passed");
    }
}
