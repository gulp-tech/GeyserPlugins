package ru.voidpe.bedrocklab;

import java.net.NetworkInterface;
import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.player.PlayerTeleportEvent;
import org.powernukkitx.level.Location;
import org.powernukkitx.plugin.PluginBase;

/** Test-only control fixture. Never install on a real server. */
public final class LabProbe extends PluginBase implements Listener {
    private boolean cancelNext;
    private boolean cancelNextDamage;
    private boolean cancelSeen;
    private final java.util.Set<String> ready = new java.util.HashSet<>();
    @Override public void onEnable() {
        try {
            var all = NetworkInterface.getNetworkInterfaces();
            while (all.hasMoreElements()) {
                var iface = all.nextElement();
                if (iface.isUp() && !iface.isLoopback()) throw new IllegalStateException("Not an isolated test network");
            }
        } catch (Exception e) { throw new IllegalStateException("Test probe refuses non-isolated server",e); }
        getServer().getPluginManager().registerEvent(PlayerTeleportEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelNext) ((PlayerTeleportEvent) event).setCancelled(); }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.entity.EntityDamageEvent.class, this, EventPriority.LOWEST,
            (listener, event) -> { if (((LabProbe) listener).cancelNextDamage) { ((LabProbe) listener).cancelSeen = true; ((org.powernukkitx.event.entity.EntityDamageEvent) event).setCancelled(); } }, this);
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (command.getName().equalsIgnoreCase("labmark")) {
            if (!(sender instanceof Player) && args.length == 1) getServer().broadcastMessage("LAB_ZONE_" + args[0]);
            return true;
        }
        if (command.getName().equalsIgnoreCase("labattack")) {
            if (!(sender instanceof Player attacker) || args.length < 1) return true;
            if (args[0].equals("ready")) {
                ready.add(attacker.getName());
                if (ready.contains("ArenaTestBot1") && ready.contains("ArenaTestBot2")) getServer().broadcastMessage("LAB_COMBAT_BOTH_READY");
                return true;
            }
            if (args.length != 2 || !(args[0].equals("hit") || args[0].equals("cancel"))) return true;
            Player victim = getServer().getPlayerExact(args[1]);
            if (victim == null || !victim.isOnline() || victim == attacker) { attacker.sendMessage("LAB_HIT_NO_TARGET"); return true; }
            cancelNextDamage = args[0].equals("cancel");
            cancelSeen = false;
            boolean success;
            try { success = victim.attack(new org.powernukkitx.event.entity.EntityDamageByEntityEvent(attacker, victim, org.powernukkitx.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK, 1f)); }
            finally { cancelNextDamage = false; }
            attacker.sendMessage("LAB_HIT_" + args[0] + "_" + (success ? "OK" : "REJECTED") + (cancelSeen ? "_EVENT_CANCELLED" : ""));
            return true;
        }
        if (!(sender instanceof Player p) || args.length != 1) return true;
        String action = args[0];
        boolean inside = action.equals("inside") || action.equals("nullinside") || action.equals("cancel");
        if (!inside && !action.equals("outside") && !action.equals("nulloutside")) return true;
        var destination = new Location(inside ? 105.5 : 30.5, 100, inside ? 105.5 : 30.5, p.getLevel());
        cancelNext = action.equals("cancel");
        boolean result;
        try { result = p.teleport(destination, action.startsWith("null") ? null : PlayerTeleportEvent.TeleportCause.PLUGIN); }
        finally { cancelNext = false; }
        p.sendMessage("LAB_TP_" + action + "_" + (result ? "OK" : "REJECTED"));
        return true;
    }
}
