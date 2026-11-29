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
    private boolean cancelProjectile;
    private final java.util.Set<java.util.UUID> blockedMenuActions = new java.util.HashSet<>();
    private final java.util.Set<java.util.UUID> watchInteract = new java.util.HashSet<>();
    private final java.util.Map<java.util.UUID, Long> foreignBars = new java.util.HashMap<>();
    private final java.util.Set<String> ready = new java.util.HashSet<>();
    @Override public void onEnable() {
        try {
            var all = NetworkInterface.getNetworkInterfaces();
            while (all.hasMoreElements()) {
                var iface = all.nextElement();
                if (iface.isUp() && !iface.isLoopback()) throw new IllegalStateException("Not an isolated test network");
            }
        } catch (Exception e) { throw new IllegalStateException("Test probe refuses non-isolated server",e); }
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.inventory.ItemStackRequestActionEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> {
                var ev=(org.powernukkitx.event.inventory.ItemStackRequestActionEvent) event;
                if (((LabProbe)listener).blockedMenuActions.contains(ev.getPlayer().getUniqueId())) {
                    ev.setCancelled(); ev.setResponse(ev.getContext().success(java.util.List.of()));
                }
            }, this);
        getServer().getPluginManager().registerEvent(PlayerTeleportEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelNext) ((PlayerTeleportEvent) event).setCancelled(); }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.entity.EntityDamageEvent.class, this, EventPriority.LOWEST,
            (listener, event) -> { if (((LabProbe) listener).cancelNextDamage) { ((LabProbe) listener).cancelSeen = true; ((org.powernukkitx.event.entity.EntityDamageEvent) event).setCancelled(); } }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.entity.EntityDamageEvent.class, this, EventPriority.MONITOR,
            (listener, event) -> {
                var ev = (org.powernukkitx.event.entity.EntityDamageEvent) event;
                if (ev instanceof org.powernukkitx.event.entity.EntityDamageByEntityEvent hit
                    && hit.getDamager() instanceof Player p && p.getName().equals("ArenaTestBot1")
                    && hit.getEntity() instanceof Player target && target.getName().equals("ArenaTestBot2")
                    && ev.getCause() == org.powernukkitx.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK) {
                    p.sendMessage("LAB_PVP_EVENT_" + ev.isCancelled() + "_" + ev.getDamage() + "_" + hit.getKnockBack() + "_" + ev.getAttackCooldown());
                }
            }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.player.PlayerInteractEvent.class, this, EventPriority.MONITOR,
            (listener, event) -> {
                var plugin = (LabProbe) listener; var ev = (org.powernukkitx.event.player.PlayerInteractEvent) event;
                if (plugin.watchInteract.remove(ev.getPlayer().getUniqueId())) ev.getPlayer().sendMessage("LAB_NET_INTERACT_" + ev.isCancelled());
            }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.player.PlayerItemConsumeEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelConsume) ((org.powernukkitx.event.player.PlayerItemConsumeEvent) event).setCancelled(); }, this);
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.entity.ProjectileLaunchEvent.class, this, EventPriority.HIGHEST,
            (listener, event) -> { if (((LabProbe) listener).cancelProjectile) ((org.powernukkitx.event.entity.ProjectileLaunchEvent) event).setCancelled(); }, this);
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
                var tool = org.powernukkitx.item.Item.get("minecraft:diamond_pickaxe");
                tool.setLore("§7Fixture lore"); var tag = tool.getOrCreateNbt().copy(); tag.putString("fixture_keep", "yes"); tool.setNbt(tag);
                boolean ok = p.getInventory().setItemInHand(tool);
                p.sendMessage("LAB_TOOL_" + ok); return true;
            }
            if (args[0].equals("lore")) {
                var item = p.getItemInHand();
                p.sendMessage("LAB_LORE_" + String.join("|", item.getLore()) + "_" + item.getNbt().getString("fixture_keep")); return true;
            }
            if (args[0].equals("silk")) {
                var item = p.getItemInHand().clone();
                item.addEnchantment(org.powernukkitx.item.enchantment.Enchantment.getEnchantment(org.powernukkitx.item.enchantment.Enchantment.ID_SILK_TOUCH));
                var ev = new org.powernukkitx.event.block.BlockBreakEvent(p, org.powernukkitx.block.Block.get("minecraft:stone"), item, new org.powernukkitx.item.Item[]{org.powernukkitx.item.Item.get("minecraft:raw_iron", 0, 3)});
                getServer().getPluginManager().callEvent(ev);
                p.sendMessage("LAB_SILK_" + ev.getDrops()[0].getId() + ":" + ev.getDrops()[0].getCount()); return true;
            }
            if (args[0].equals("real") || args[0].equals("realcancel") || args[0].equals("realsilk") || args[0].equals("realfortune")) {
                var level = p.getLevel();
                var pos = new org.powernukkitx.math.Vector3(p.getFloorX() + 32, 100, p.getFloorZ() + 32);
                if (!level.setBlock(pos, org.powernukkitx.block.Block.get("minecraft:iron_ore"))) { p.sendMessage("LAB_REAL_PLACE_FAIL"); return true; }
                p.lastBreak = 0; cancelBlock = args[0].equals("realcancel");
                org.powernukkitx.item.Item result;
                var tool = p.getItemInHand().clone();
                if (args[0].equals("realsilk")) tool.addEnchantment(org.powernukkitx.item.enchantment.Enchantment.getEnchantment(org.powernukkitx.item.enchantment.Enchantment.ID_SILK_TOUCH));
                if (args[0].equals("realfortune")) tool.addEnchantment(org.powernukkitx.item.enchantment.Enchantment.getEnchantment(org.powernukkitx.item.enchantment.Enchantment.ID_FORTUNE_DIGGING).setLevel(3));
                try { result = level.useBreakOn(pos, tool, p, false); }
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
            if (!java.util.Set.of("raw", "cancel", "plain", "nbt", "mixed", "mapped", "unmapped").contains(args[0])) return true;
            var iron = org.powernukkitx.item.Item.get(args[0].equals("mapped") ? "minecraft:raw_copper" : args[0].equals("unmapped") ? "minecraft:raw_gold" : "minecraft:raw_iron", 0, 3);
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
            if (args[0].equals("pvpsetup")) {
                Player victim = getServer().getPlayerExact("ArenaTestBot2");
                if (victim == null || victim == attacker) { attacker.sendMessage("LAB_PVP_NO_VICTIM"); return true; }
                var level = attacker.getLevel();
                for (int x = 200; x <= 202; x++) for (int z = 199; z <= 201; z++) {
                    var floor = new org.powernukkitx.math.Vector3(x, 118, z);
                    level.setBlock(floor, org.powernukkitx.block.Block.get("minecraft:bedrock"));
                    level.setBlock(floor.add(0, 1, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                    level.setBlock(floor.add(0, 2, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                }
                boolean a = attacker.teleport(new Location(200.5, 119, 200.5, level));
                boolean v = victim.teleport(new Location(201.5, 119, 200.5, level));
                victim.noDamageTicks = 0; victim.setHealth(victim.getMaxHealth());
                boolean item = attacker.getInventory().setItemInHand(org.powernukkitx.item.Item.get("minecraft:diamond_sword"));
                attacker.sendMessage("LAB_PVP_SETUP_" + a + "_" + v + "_" + item + "_" + victim.getId() + "_" + attacker.getInventory().getHeldItemIndex());
                return true;
            }
            if (args[0].equals("pvpsynthetic") && args.length == 2) {
                Player victim = getServer().getPlayerExact("ArenaTestBot2");
                if (victim == null) return true;
                String mode = args[1];
                var original = attacker.getItemInHand().clone();
                if (mode.equals("mace")) attacker.getInventory().setItemInHand(org.powernukkitx.item.Item.get("minecraft:mace"));
                var bypass = mode.equals("bypass") ? attacker.addAttachment(this, "voidpvp.off", true) : null;
                try {
                    var ev = new org.powernukkitx.event.entity.EntityDamageByEntityEvent(attacker, victim, org.powernukkitx.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK, 7f);
                    if (mode.equals("cancel")) ev.setCancelled();
                    getServer().getPluginManager().callEvent(ev);
                    attacker.sendMessage("LAB_PVP_SYN_" + mode + "_" + ev.isCancelled() + "_" + ev.getDamage() + "_" + ev.getKnockBack() + "_" + ev.getAttackCooldown());
                } finally {
                    if (bypass != null) bypass.remove();
                    if (mode.equals("mace")) attacker.getInventory().setItemInHand(original);
                }
                return true;
            }
            if (args[0].equals("lmtweaken")) {
                Player victim = getServer().getPlayerExact("ArenaTestBot2");
                if (victim == null) return true;
                victim.noDamageTicks = 0; victim.setHealth(2);
                attacker.sendMessage("LAB_LMT_WEAKENED"); return true;
            }
            if (args[0].equals("lmtsynth")) {
                Player victim = getServer().getPlayerExact("ArenaTestBot2");
                if (victim == null) return true;
                var cancelled = new org.powernukkitx.event.player.PlayerDeathEvent(victim, org.powernukkitx.item.Item.EMPTY_ARRAY, "fixture", 0);
                cancelled.setCancelled(); getServer().getPluginManager().callEvent(cancelled);
                var accepted = new org.powernukkitx.event.player.PlayerDeathEvent(victim, org.powernukkitx.item.Item.EMPTY_ARRAY, "fixture", 0);
                getServer().getPluginManager().callEvent(accepted);
                attacker.sendMessage("LAB_LMT_SYNTH_DONE"); return true;
            }
            if (args[0].equals("pvphealth")) {
                Player victim = getServer().getPlayerExact("ArenaTestBot2");
                attacker.sendMessage("LAB_PVP_HEALTH_" + (victim == null ? "missing" : victim.getHealthCurrent())); return true;
            }
            if (args[0].equals("giftadmin")) {
                attacker.addAttachment(this, "voidgifts.admin", true);
                attacker.sendMessage("LAB_GIFT_ADMIN_GRANTED"); return true;
            }
            if (args[0].equals("menublock")) {
                boolean enabled=args.length>1 && args[1].equals("on");
                if (enabled) blockedMenuActions.add(attacker.getUniqueId()); else blockedMenuActions.remove(attacker.getUniqueId());
                attacker.sendMessage("LAB_MENU_BLOCK_" + enabled); return true;
            }
            if (args[0].equals("menucursor")) {
                var cursorItem = args.length > 1 && args[1].equals("fill") ? org.powernukkitx.item.Item.get("minecraft:stone") : org.powernukkitx.item.Item.AIR;
                attacker.getCursorInventory().setItem(0, cursorItem);
                attacker.sendMessage("LAB_MENU_CURSOR_" + (cursorItem.isNull() ? "empty" : "full")); return true;
            }
            if (args[0].equals("menustatus")) {
                var item = attacker.getInventory().getItemInMainHand();
                var cursor = attacker.getCursorInventory().getItem(0);
                attacker.sendMessage("LAB_MENU_STATUS_" + item.getId() + "_" + item.getCount() + "_" + cursor.getId() + "_" + cursor.getCount()); return true;
            }
            if (args[0].equals("admin")) {
                attacker.addAttachment(this, "voidcombat.admin", true);
                attacker.sendMessage("LAB_ADMIN_GRANTED"); return true;
            }
            if (args[0].equals("signal") && args.length == 2 && args[1].matches("[A-Za-z0-9_]{1,32}")) {
                getServer().broadcastMessage("LAB_SIGNAL_" + args[1]); return true;
            }
            if (args[0].equals("center") || args[0].equals("outside")) {
                int x = args[0].equals("center") ? 200 : 230;
                var floor = new org.powernukkitx.math.Vector3(x, 118, 200);
                var level = attacker.getLevel();
                level.setBlock(floor, org.powernukkitx.block.Block.get("minecraft:bedrock"));
                level.setBlock(floor.add(0, 1, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                level.setBlock(floor.add(0, 2, 0), org.powernukkitx.block.Block.get("minecraft:air"));
                boolean ok = attacker.teleport(new Location(x + 0.5, 119, 200.5, level));
                attacker.sendMessage("LAB_POSITION_" + args[0] + "_" + ok); return true;
            }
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
            if (java.util.Set.of("drinkcancel", "drink", "drinkstrong", "splash", "splashcancel", "lingering", "water").contains(args[0])) {
                String action = args[0];
                boolean drink = action.startsWith("drink");
                String type = drink ? "minecraft:potion" : action.equals("lingering") ? "minecraft:lingering_potion" : "minecraft:splash_potion";
                int meta = action.equals("water") ? 0 : action.equals("drinkstrong") || action.equals("splash") || action.equals("splashcancel") ? 22 : 21;
                var stack = org.powernukkitx.item.Item.get(type, meta, 1);
                if (!attacker.getInventory().setItemInHand(stack)) { attacker.sendMessage("LAB_POTION_SETUP_FAILED"); return true; }
                stack = attacker.getItemInHand();
                cancelConsume = action.equals("drinkcancel"); cancelProjectile = action.equals("splashcancel");
                boolean result;
                try {
                    result = drink ? stack.onUse(attacker, stack.getUsingTicks()) : stack.onClickAir(attacker, new org.powernukkitx.math.Vector3(0, 1, 0));
                } finally { cancelConsume = false; cancelProjectile = false; }
                int left = stack.getCount();
                attacker.sendMessage("LAB_POTION_" + action + "_" + result + "_" + left); return true;
            }
            if (args[0].equals("foreignbar")) {
                long id = attacker.createBossBar("LAB_OTHER_PLUGIN_BAR", 100);
                foreignBars.put(attacker.getUniqueId(), id); attacker.sendMessage("LAB_FOREIGN_CREATED"); return true;
            }
            if (args[0].equals("foreigncheck")) {
                Long id = foreignBars.get(attacker.getUniqueId());
                attacker.sendMessage("LAB_FOREIGN_EXISTS_" + (id != null && attacker.getDummyBossBar(id) != null)); return true;
            }
            if (args[0].equals("netrocket") || args[0].equals("netcross")) {
                boolean cross = args[0].equals("netcross");
                var item = org.powernukkitx.item.Item.get(cross ? "minecraft:crossbow" : "minecraft:firework_rocket");
                if (cross) ((org.powernukkitx.item.ItemCrossbow) item).loadArrow(attacker, org.powernukkitx.item.Item.get("minecraft:firework_rocket"));
                attacker.getInventory().setItemInMainHand(item);
                int slot = attacker.getInventory().getHeldItemIndex();
                watchInteract.add(attacker.getUniqueId()); attacker.getInventory().sendSlot(slot, attacker);
                attacker.sendMessage("LAB_NET_READY_" + slot); return true;
            }
            if (args[0].equals("netcheck")) {
                var item = attacker.getItemInHand();
                boolean charged = item instanceof org.powernukkitx.item.ItemCrossbow bow && bow.isLoaded();
                attacker.sendMessage("LAB_NET_CHECK_" + item.getId() + "_" + item.getCount() + "_" + charged); return true;
            }
            if (args[0].startsWith("testglide")) {
                String mode = args[0].substring("testglide".length());
                if (mode.equals("set")) { attacker.getInventory().setChestplate(org.powernukkitx.item.Item.get("minecraft:elytra")); attacker.setGliding(true); attacker.sendMessage("LAB_GLIDE_SET_" + attacker.isGliding()); return true; }
                if (mode.equals("status")) { attacker.sendMessage("LAB_GLIDE_STATUS_" + attacker.isGliding()); return true; }
                boolean start = mode.equals("start");
                var ev = new org.powernukkitx.event.player.PlayerToggleGlideEvent(attacker, start);
                getServer().getPluginManager().callEvent(ev);
                attacker.sendMessage("LAB_GLIDE_" + mode + "_" + ev.isCancelled()); return true;
            }
            if (args[0].startsWith("testfire")) {
                String mode = args[0].substring("testfire".length());
                boolean cross = mode.startsWith("cross");
                var item = org.powernukkitx.item.Item.get(cross ? "minecraft:crossbow" : "minecraft:firework_rocket");
                if (cross && !mode.equals("crossempty")) {
                    var bow = (org.powernukkitx.item.ItemCrossbow) item;
                    bow.loadArrow(attacker, org.powernukkitx.item.Item.get(mode.equals("crossarrow") ? "minecraft:arrow" : "minecraft:firework_rocket"));
                }
                var action = mode.equals("left") ? org.powernukkitx.event.player.PlayerInteractEvent.Action.LEFT_CLICK_BLOCK : mode.equals("block") ? org.powernukkitx.event.player.PlayerInteractEvent.Action.RIGHT_CLICK_BLOCK : mode.equals("hold") ? org.powernukkitx.event.player.PlayerInteractEvent.Action.RIGHT_HOLD_BLOCK : org.powernukkitx.event.player.PlayerInteractEvent.Action.RIGHT_CLICK_AIR;
                var ev = new org.powernukkitx.event.player.PlayerInteractEvent(attacker, item, attacker.getPosition(), org.powernukkitx.math.BlockFace.UP, action);
                getServer().getPluginManager().callEvent(ev);
                if (mode.equals("crossfire") && !ev.isCancelled()) item.onClickAir(attacker, attacker.getDirectionVector());
                String charged = item instanceof org.powernukkitx.item.ItemCrossbow bow ? "_" + bow.isLoaded() : "";
                attacker.sendMessage("LAB_FIRE_" + mode + "_" + ev.isCancelled() + charged); return true;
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
