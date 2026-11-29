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
    private boolean cancelBlock;
    private boolean cancelConsume;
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
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.player.PlayerItemConsumeEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelConsume) ((org.powernukkitx.event.player.PlayerItemConsumeEvent) event).setCancelled(); }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.block.BlockBreakEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelBlock) ((org.powernukkitx.event.block.BlockBreakEvent) event).setCancelled(); }, this);
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (command.getName().equalsIgnoreCase("labmark")) {
            if (!(sender instanceof Player) && args.length == 1) getServer().broadcastMessage("LAB_ZONE_" + args[0]);
            return true;
        }
        if (command.getName().equalsIgnoreCase("labfeatures")) {
            if (!(sender instanceof Player p) || args.length != 1) return true;
            if (args[0].equals("done")) { getServer().broadcastMessage("LAB_FEATURE_DONE"); return true; }
            if (args[0].equals("tool")) {
                p.addAttachment(this, "voidenchants.admin", true);
                boolean ok = p.getInventory().setItemInHand(org.powernukkitx.item.Item.get("minecraft:diamond_pickaxe"));
                p.sendMessage("LAB_TOOL_" + ok); return true;
            }
            if (args[0].equals("silk")) {
                var item = p.getItemInHand().clone();
                item.addEnchantment(org.powernukkitx.item.enchantment.Enchantment.getEnchantment(org.powernukkitx.item.enchantment.Enchantment.ID_SILK_TOUCH));
                var ev = new org.powernukkitx.event.block.BlockBreakEvent(p, org.powernukkitx.block.Block.get("minecraft:stone"), item, new org.powernukkitx.item.Item[]{org.powernukkitx.item.Item.get("minecraft:raw_iron", 0, 3)});
                getServer().getPluginManager().callEvent(ev);
                p.sendMessage("LAB_SILK_" + ev.getDrops()[0].getId() + ":" + ev.getDrops()[0].getCount()); return true;
            }
            if (args[0].equals("real") || args[0].equals("realcancel")) {
                var level = p.getLevel();
                var pos = new org.powernukkitx.math.Vector3(p.getFloorX() + 32, 100, p.getFloorZ() + 32);
                if (!level.setBlock(pos, org.powernukkitx.block.Block.get("minecraft:iron_ore"))) { p.sendMessage("LAB_REAL_PLACE_FAIL"); return true; }
                p.lastBreak = 0; cancelBlock = args[0].equals("realcancel");
                org.powernukkitx.item.Item result;
                try { result = level.useBreakOn(pos, p.getItemInHand(), p, false); }
                finally { cancelBlock = false; }
                StringBuilder found = new StringBuilder();
                for (var entity : level.getEntities()) {
                    if (entity instanceof org.powernukkitx.entity.item.EntityItem item && item.distance(pos) < 3) {
                        found.append(item.getItem().getId()).append(':').append(item.getItem().getCount()).append(',');
                        item.close();
                    }
                }
                p.sendMessage("LAB_REAL_" + args[0] + "_" + (result != null) + "_" + level.getBlock(pos).getId() + "_" + found);
                level.setBlock(pos, org.powernukkitx.block.Block.get("minecraft:air")); return true;
            }
            if (!java.util.Set.of("raw", "cancel", "plain", "nbt", "mixed").contains(args[0])) return true;
            var iron = org.powernukkitx.item.Item.get("minecraft:raw_iron", 0, 3);
            if (args[0].equals("nbt")) { var tag = iron.getOrCreateNbt(); tag.putString("fixture_custom", "do_not_smelt"); iron.setNbt(tag); }
            var other = org.powernukkitx.item.Item.get("minecraft:diamond", 0, 2);
            org.powernukkitx.item.Item tool = args[0].equals("plain") ? org.powernukkitx.item.Item.get("minecraft:diamond_pickaxe") : p.getItemInHand();
            var drops = args[0].equals("mixed") ? new org.powernukkitx.item.Item[]{iron, other} : new org.powernukkitx.item.Item[]{iron};
            var ev = new org.powernukkitx.event.block.BlockBreakEvent(p, org.powernukkitx.block.Block.get("minecraft:stone"), tool, drops);
            if (args[0].equals("cancel")) ev.setCancelled();
            getServer().getPluginManager().callEvent(ev);
            StringBuilder result = new StringBuilder("LAB_SMELT_").append(args[0]).append("_");
            for (var d : ev.getDrops()) result.append(d.getId()).append(":").append(d.getCount()).append(d.hasNbt() ? ":nbt" : "").append(",");
            p.sendMessage(result.toString()); return true;
        }
        if (command.getName().equalsIgnoreCase("labattack")) {
            if (!(sender instanceof Player attacker) || args.length < 1) return true;
            if (args[0].equals("ready")) {
                ready.add(attacker.getName());
                if (ready.contains("ArenaTestBot1") && ready.contains("ArenaTestBot2")) getServer().broadcastMessage("LAB_COMBAT_BOTH_READY");
                return true;
            }
            if (java.util.Set.of("applecancel", "apple", "enchanted").contains(args[0])) {
                String type = args[0].equals("enchanted") ? "minecraft:enchanted_golden_apple" : "minecraft:golden_apple";
                var stack = org.powernukkitx.item.Item.get(type, 0, 3);
                if (!attacker.getInventory().setItemInHand(stack)) { attacker.sendMessage("LAB_APPLE_SETUP_FAILED"); return true; }
                stack = attacker.getItemInHand();
                cancelConsume = args[0].equals("applecancel");
                boolean result;
                try { result = stack.foodOnUse(attacker, stack.getUsingTicks()); }
                finally { cancelConsume = false; }
                attacker.sendMessage("LAB_APPLE_" + args[0] + "_" + result + "_" + attacker.getItemInHand().getCount()); return true;
            }
            if (args[0].equals("flyon")) {
                attacker.setAllowFlight(true); attacker.setFlying(true);
                attacker.sendMessage("LAB_FLY_PREP_" + attacker.isFlying() + "_" + attacker.getAllowFlight()); return true;
            }
            if (args[0].equals("flytest")) {
                var ev = new org.powernukkitx.event.player.PlayerToggleFlightEvent(attacker, true);
                getServer().getPluginManager().callEvent(ev);
                attacker.sendMessage("LAB_FLY_TEST_" + ev.isCancelled() + "_" + attacker.isFlying() + "_" + attacker.getAllowFlight()); return true;
            }
            if (args[0].equals("return")) {
                var world = attacker.getLevel().getDimensionDestinationLevel(0);
                boolean ok = false;
                if (world != null) {
                    var floor = new org.powernukkitx.math.Vector3(0, 118, 0);
                    world.setBlock(floor, org.powernukkitx.block.Block.get("minecraft:bedrock"));
                    world.setBlock(floor.add(0, 1, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                    world.setBlock(floor.add(0, 2, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                    ok = attacker.teleport(new Location(0.5, 119, 0.5, world));
                }
                attacker.sendMessage("LAB_RETURN_" + (ok ? "OK" : "REJECTED")); return true;
            }
            if (args[0].equals("safe")) {
                var world = attacker.getLevel().getDimensionDestinationLevel(1);
                boolean ok = false;
                if (world != null) {
                    var floor = new org.powernukkitx.math.Vector3(0, 118, 0);
                    world.setBlock(floor, org.powernukkitx.block.Block.get("minecraft:bedrock"));
                    world.setBlock(floor.add(0, 1, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                    world.setBlock(floor.add(0, 2, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                    ok = attacker.teleport(new Location(0.5, 119, 0.5, world));
                }
                attacker.sendMessage("LAB_SAFE_" + (ok ? "OK" : "REJECTED")); return true;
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
