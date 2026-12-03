package org.bukkit.plugin;
import org.bukkit.event.Listener;
public interface PluginManager {
    Plugin getPlugin(String name);
    void callEvent(org.bukkit.event.Event event);
    void registerEvents(Listener listener, Plugin plugin);
}
