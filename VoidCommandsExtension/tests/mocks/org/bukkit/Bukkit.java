package org.bukkit;
import java.util.Map; import java.util.UUID;
import org.bukkit.command.CommandMap; import org.bukkit.entity.Player; import org.bukkit.plugin.PluginManager; import org.bukkit.scheduler.BukkitScheduler;
public final class Bukkit {
 public static CommandMap commands; public static PluginManager plugins; public static Map<String, Player> online;
 public static CommandMap getCommandMap() { return commands; } public static PluginManager getPluginManager() { return plugins; }
 public static Player getPlayerExact(String name) { return online.get(name); }
 public static Player getPlayer(UUID id) { return null; } public static BukkitScheduler getScheduler() { return null; }
}
