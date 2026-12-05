package ru.voidpe.plhide;

import java.io.File;
import java.util.IdentityHashMap;
import java.util.Locale;
import java.util.Map;
import java.util.logging.Level;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandMap;
import org.bukkit.configuration.ConfigurationSection;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.plugin.java.JavaPlugin;

/** Optional shared Bukkit command-description translations. No command or permission registration. */
public final class Descriptions {
    private static final String FILE = "command-descriptions.yml";
    private static final Map<Command, Change> changes = new IdentityHashMap<>();
    private record Change(String original, String applied) {}
    private Descriptions() {}

    public static void install(JavaPlugin plugin) {
        try {
            File file = new File(plugin.getDataFolder(), FILE);
            if (!file.exists()) plugin.saveResource(FILE, false);
            // The first global tick is after server plugins have registered their commands.
            Bukkit.getGlobalRegionScheduler().runDelayed(plugin, task -> apply(plugin, file), 1L);
        } catch (RuntimeException | LinkageError e) {
            plugin.getLogger().log(Level.WARNING, "[RU descriptions] Setup failed; Pl-Hide-Pro continues unchanged", e);
        }
    }

    private static void apply(JavaPlugin plugin, File file) {
        try {
            YamlConfiguration config = new YamlConfiguration();
            config.load(file);
            ConfigurationSection section = config.getConfigurationSection("commands");
            if (section == null) {
                plugin.getLogger().warning("[RU descriptions] Missing commands section; no descriptions changed");
                return;
            }
            CommandMap map = Bukkit.getServer().getCommandMap();
            Map<Command, String> planned = new IdentityHashMap<>();
            int missing = 0;
            for (String key : section.getKeys(false)) {
                String label = key.toLowerCase(Locale.ROOT);
                if (!label.matches("[a-z0-9_:-]+") || !section.isString(key)) {
                    plugin.getLogger().warning("[RU descriptions] Invalid command entry: " + key);
                    continue;
                }
                String text = section.getString(key);
                if (text == null || text.isBlank() || text.length() > 256 || text.indexOf('\n') >= 0 || text.indexOf('\r') >= 0) {
                    plugin.getLogger().warning("[RU descriptions] Invalid description for " + key);
                    continue;
                }
                Command command = map.getCommand(label);
                if (command == null) { missing++; continue; }
                String previous = planned.putIfAbsent(command, text);
                if (previous != null && !previous.equals(text)) {
                    // Shared command aliases cannot have different Bukkit descriptions.
                    plugin.getLogger().warning("[RU descriptions] Aliases resolve to one command; first translation wins: " + key);
                }
            }
            for (Map.Entry<Command, String> entry : planned.entrySet()) {
                Command command = entry.getKey();
                String current = command.getDescription();
                Change prior = changes.get(command);
                String original = prior != null && current.equals(prior.applied()) ? prior.original() : current;
                command.setDescription(entry.getValue());
                changes.put(command, new Change(original, entry.getValue()));
            }
            plugin.getLogger().info("[RU descriptions] Updated " + planned.size() + " commands; " + missing + " names not registered. Reconnect Bedrock to refresh.");
        } catch (Exception | LinkageError e) {
            plugin.getLogger().log(Level.WARNING, "[RU descriptions] Could not load descriptions; Pl-Hide-Pro continues unchanged", e);
        }
    }

    public static void restore(JavaPlugin plugin) {
        try {
            for (Map.Entry<Command, Change> entry : changes.entrySet()) {
                Command command = entry.getKey(); Change change = entry.getValue();
                if (change.applied().equals(command.getDescription())) command.setDescription(change.original());
            }
            changes.clear();
        } catch (RuntimeException | LinkageError e) {
            plugin.getLogger().log(Level.WARNING, "[RU descriptions] Could not restore old descriptions", e);
        }
    }
}
