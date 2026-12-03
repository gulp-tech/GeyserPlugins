package ru.voidpe.geyser.commands;

import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.HandlerList;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerChangedWorldEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.server.TabCompleteEvent;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitTask;

import java.util.HashMap;
import java.util.List;
import java.util.Map;

/** All Bukkit API and tab-complete calls are confined to the server main thread. */
final class BukkitBridge implements Listener {
    private final VoidCommandsExtension extension;
    private final Plugin schedulerOwner;
    private BukkitTask periodicTask;
    private volatile boolean closed;

    BukkitBridge(VoidCommandsExtension extension) {
        this.extension = extension;
        Plugin plugin = Bukkit.getPluginManager().getPlugin("Geyser-Spigot");
        if (plugin == null) plugin = Bukkit.getPluginManager().getPlugin("Geyser");
        if (plugin == null) throw new IllegalStateException("Geyser-Spigot plugin not found");
        this.schedulerOwner = plugin;
        Bukkit.getPluginManager().registerEvents(this, plugin);
        long period = extension.config().periodicRefreshTicks();
        if (period > 0) {
            periodicTask = Bukkit.getScheduler().runTaskTimer(plugin, extension::scheduleAll, period, period);
        }
    }

    void scheduleRefresh(SuggestionSession session, long delay) {
        if (closed || session.closed()) return;
        int generation = session.nextGeneration();
        Bukkit.getScheduler().runTaskLater(schedulerOwner,
                () -> extension.refresh(session, generation), Math.max(0, delay));
    }

    void refresh(SuggestionSession session, int generation) {
        if (closed || !session.isCurrent(generation)) return;
        runBatch(session, generation, session.targets(), 0, new HashMap<>());
    }

    private void runBatch(SuggestionSession session, int generation, List<DynamicParam> targets, int offset,
                          Map<String, List<String>> completedByLine) {
        if (closed || !session.isCurrent(generation)) return;
        Player player = Bukkit.getPlayer(session.playerId);
        if (player == null || !player.isOnline()) {
            extension.close(session.playerId);
            return;
        }

        int end = Math.min(targets.size(), offset + extension.config().paramsPerTick());
        for (int i = offset; i < end; i++) {
            DynamicParam target = targets.get(i);
            String commandLine = target.completionLine(session.values);
            if (commandLine == null) continue;

            List<String> values;
            try {
                values = SuggestionText.cachedCompletion(completedByLine, commandLine,
                        () -> complete(player, target.command(), commandLine),
                        extension.config().maxSuggestions());
            } catch (RuntimeException e) {
                if (extension.config().verbose()) {
                    extension.logger().warning("VoidCommands: tabComplete failed for " + commandLine + ": " + e);
                }
                // A failed refresh must not leave previously authorised values visible.
                if (session.updateValues(target.enumName(), List.of())) {
                    extension.sendSoftEnum(session, target.enumName(), List.of());
                }
                continue;
            }
            if (session.updateValues(target.enumName(), values)) {
                extension.sendSoftEnum(session, target.enumName(), values);
            }
        }

        if (end < targets.size()) {
            Bukkit.getScheduler().runTaskLater(schedulerOwner,
                    () -> runBatch(session, generation, targets, end, completedByLine), 1);
        } else if (extension.config().verbose()) {
            extension.logger().info("VoidCommands: обновлено " + targets.size() + " аргументов для "
                    + player.getName() + ".");
        }
    }

    /** Run the actual player's completer and let Bukkit tab filters inspect its result. */
    static List<String> complete(Player player, String root, String commandLine) {
        // SimpleCommandMap expects a command line WITHOUT the chat's leading slash.
        List<String> result = Bukkit.getCommandMap().tabComplete(player, commandLine);
        if (result == null) return List.of();
        TabCompleteEvent event = new TabCompleteEvent(player, "/" + commandLine, result);
        Bukkit.getPluginManager().callEvent(event);
        if (event.isCancelled()) return List.of();
        java.util.ArrayList<String> visible = new java.util.ArrayList<>();
        for (String value : event.getCompletions()) {
            if (value == null) continue;
            // EssentialsX may add "otherPlayer:" for staff. This feature is for own homes only.
            if (SuggestionPolicy.isHome(root) && value.indexOf(':') >= 0) continue;
            if (SuggestionPolicy.isClan(root) && value.equalsIgnoreCase("reload") && !player.hasPermission("voidclans.admin")) continue;
            if (SuggestionPolicy.isPlayerTarget(root)) {
                Player target = Bukkit.getPlayerExact(value);
                if (target == null || !target.isOnline() || target.getUniqueId().equals(player.getUniqueId()) || !player.canSee(target)) continue;
            }
            visible.add(value);
        }
        return visible;
    }

    private void scheduleAllLater(long ticks) {
        if (!closed) Bukkit.getScheduler().runTaskLater(schedulerOwner, () -> {
            if (!closed) extension.scheduleAll();
        }, ticks);
    }

    @EventHandler
    public void onCommand(PlayerCommandPreprocessEvent event) {
        extension.schedule(event.getPlayer().getUniqueId(), extension.config().refreshAfterCommandTicks());
        String label = event.getMessage().toLowerCase(java.util.Locale.ROOT).split("\\s+", 2)[0];
        if (label.equals("/vanish") || label.equals("/v") || label.equals("/setwarp") || label.equals("/delwarp")) {
            scheduleAllLater(20);
        }
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        extension.schedule(event.getPlayer().getUniqueId(), 20);
        scheduleAllLater(20);
    }

    @EventHandler
    public void onWorldChange(PlayerChangedWorldEvent event) {
        extension.schedule(event.getPlayer().getUniqueId(), 5);
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        extension.close(event.getPlayer().getUniqueId());
        scheduleAllLater(2);
    }

    void close() {
        closed = true;
        HandlerList.unregisterAll(this);
        if (periodicTask != null) periodicTask.cancel();
    }
}
