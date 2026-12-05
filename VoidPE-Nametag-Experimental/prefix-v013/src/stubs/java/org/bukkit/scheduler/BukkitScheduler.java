package org.bukkit.scheduler;
import org.bukkit.plugin.Plugin;
public interface BukkitScheduler { BukkitTask runTaskTimer(Plugin owner, Runnable run, long delay, long period); }
