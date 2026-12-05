package org.bukkit;
import org.bukkit.entity.Player; import org.bukkit.plugin.PluginManager; import org.bukkit.scheduler.BukkitScheduler; import java.util.Collection;
public class Bukkit {public static PluginManager manager;public static BukkitScheduler scheduler; public static Collection<? extends Player> players; public static PluginManager getPluginManager(){return manager;}public static BukkitScheduler getScheduler(){return scheduler;} public static Collection<? extends Player> getOnlinePlayers(){return players;}}
