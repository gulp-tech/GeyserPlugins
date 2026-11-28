package ru.voidpe.pnx.combat;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.entity.Entity;
import org.powernukkitx.entity.projectile.EntityProjectile;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.entity.EntityDamageEvent;
import org.powernukkitx.event.entity.EntityDamageByEntityEvent;
import org.powernukkitx.event.player.PlayerCommandPreprocessEvent;
import org.powernukkitx.event.player.PlayerDeathEvent;
import org.powernukkitx.event.player.PlayerQuitEvent;
import org.powernukkitx.plugin.PluginBase;
import java.util.*;

/** Partial test-only combat tagging; safe-zone integration and item rules are not implemented. */
public final class VoidCombat extends PluginBase implements Listener {
    private CombatTracker tracker;
    private boolean testEnabled;
    private Set<String> allowed;
    @Override public void onEnable() {
        saveDefaultConfig();
        testEnabled = getConfig().getBoolean("experimental-enable", false);
        int duration = getConfig().getInt("combat.duration-seconds", 30);
        if (duration < 1 || duration > 3600) {
            getLogger().error("Invalid combat duration; refusing to enable"); getServer().getPluginManager().disablePlugin(this); return;
        }
        tracker = new CombatTracker(duration, System::nanoTime);
        allowed = new HashSet<>();
        for (String entry : getConfig().getStringList("combat.allowed-commands")) {
            String label = commandLabel(entry);
            if (!label.isEmpty()) allowed.add(label);
        }
        var pm = getServer().getPluginManager();
        // PNX subclasses share the parent HandlerList: check the event type before casting.
        pm.registerEvent(EntityDamageEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).onDamage((EntityDamageEvent) e), this, true);
        pm.registerEvent(PlayerCommandPreprocessEvent.class, this, EventPriority.HIGH,
            (l, e) -> ((VoidCombat) l).onPlayerCommand((PlayerCommandPreprocessEvent) e), this, true);
        pm.registerEvent(PlayerDeathEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).tracker.clear(((PlayerDeathEvent) e).getEntity().getUniqueId()), this, true);
        pm.registerEvent(PlayerQuitEvent.class, this, EventPriority.NORMAL,
            (l, e) -> ((VoidCombat) l).tracker.clear(((PlayerQuitEvent) e).getPlayer().getUniqueId()), this);
        getLogger().warning("EXPERIMENTAL ONLY: combat=" + testEnabled + "; WorldGuard safe zones, cooldowns, flight and fireworks are NOT implemented. Do not use on a live server.");
    }
    private void onDamage(EntityDamageEvent source) {
        if (!testEnabled || !(source instanceof EntityDamageByEntityEvent hit) || !(hit.getEntity() instanceof Player victim)
                || !Float.isFinite(hit.getFinalDamage()) || hit.getFinalDamage() <= 0) return;
        Entity damager = hit.getDamager();
        if (damager instanceof EntityProjectile projectile) damager = projectile.shootingEntity;
        if (!(damager instanceof Player attacker) || attacker.getUniqueId().equals(victim.getUniqueId())
                || attacker.isCreative() || attacker.isSpectator() || victim.isCreative() || victim.isSpectator()) return;
        tracker.tag(attacker.getUniqueId()); tracker.tag(victim.getUniqueId());
        attacker.sendMessage("§cЭкспериментальная метка боя активна.");
        victim.sendMessage("§cЭкспериментальная метка боя активна.");
    }
    private void onPlayerCommand(PlayerCommandPreprocessEvent event) {
        if (!testEnabled || !tracker.active(event.getPlayer().getUniqueId())) return;
        if (allowed.contains(commandLabel(event.getMessage()))) return;
        event.setCancelled(); event.getPlayer().sendMessage("§cКоманды недоступны во время боя.");
    }
    static String commandLabel(String input) {
        if (input == null) return "";
        String trimmed = input.trim(); if (trimmed.startsWith("/")) trimmed = trimmed.substring(1).trim();
        int whitespace = 0; while (whitespace < trimmed.length() && !Character.isWhitespace(trimmed.charAt(whitespace))) whitespace++;
        String label = trimmed.substring(0, whitespace).toLowerCase(Locale.ROOT);
        int colon = label.lastIndexOf(':'); return colon >= 0 ? label.substring(colon + 1) : label;
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!(sender instanceof Player player)) { sender.sendMessage("Экспериментальная версия VoidCombat: только для тестов."); return true; }
        if (!testEnabled) { sender.sendMessage("§eЭкспериментальный режим боя выключен."); return true; }
        player.sendMessage(tracker.active(player.getUniqueId()) ? "§cВы в режиме боя." : "§aВы не в режиме боя."); return true;
    }
    @Override public void onDisable() { if (tracker != null) tracker.clearAll(); }
}
