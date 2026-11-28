package ru.voidpe.pnx.gifts;

import org.yaml.snakeyaml.LoaderOptions;
import org.yaml.snakeyaml.Yaml;
import org.yaml.snakeyaml.constructor.SafeConstructor;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;

/** Read-only type names and display names. Commands and Bukkit textures are not executed. */
final class GiftTypes {
    private GiftTypes() {}
    static Map<String, String> load(Path path) throws IOException {
        if (Files.isSymbolicLink(path) || !Files.isRegularFile(path, LinkOption.NOFOLLOW_LINKS) || Files.size(path) > 1024 * 1024)
            throw new IOException("Invalid gifts.yml");
        try {
            LoaderOptions options = new LoaderOptions();
            options.setAllowDuplicateKeys(false);
            options.setMaxAliasesForCollections(10);
            options.setCodePointLimit(1024 * 1024);
            Object parsed = new Yaml(new SafeConstructor(options)).load(Files.readString(path, StandardCharsets.UTF_8));
            if (!(parsed instanceof Map<?, ?> root) || !(root.get("gifts") instanceof Map<?, ?> gifts) || gifts.size() > 1024)
                throw new IOException("gifts.yml must contain a gifts map of at most 1024 entries");
            Map<String,String> result = new LinkedHashMap<>();
            for (var entry : gifts.entrySet()) {
                if (!(entry.getKey() instanceof String type) || !(entry.getValue() instanceof Map<?, ?> data))
                    throw new IOException("Invalid gift type definition");
                GiftMarker.requireType(type);
                Object raw = data.containsKey("display-name") ? data.get("display-name") : type;
                if (!(raw instanceof String name) || name.length() > 256) throw new IOException("Invalid gift display name");
                result.put(type, name);
            }
            return Collections.unmodifiableMap(result);
        } catch (IOException e) { throw e; }
        catch (RuntimeException e) { throw new IOException("Invalid gifts.yml; existing types remain unchanged", e); }
    }
}
