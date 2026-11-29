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
import org.powernukkitx.event.entity.ProjectileLaunchEvent;
import org.powernukkitx.entity.item.EntitySplashPotion;
import org.powernukkitx.entity.effect.PotionType;
import org.powernukkitx.event.player.PlayerCommandPreprocessEvent;
import org.powernukkitx.event.player.PlayerDeathEvent;
import org.powernukkitx.event.player.PlayerQuitEvent;
import org.powernukkitx.event.player.PlayerToggleFlightEvent;
import org.powernukkitx.event.player.PlayerToggleGlideEvent;
import org.powernukkitx.event.player.PlayerInteractEvent;
import org.powernukkitx.event.player.PlayerItemConsumeEvent;
import org.powernukkitx.item.Item;
import org.powernukkitx.item.ItemPotion;
import org.powernukkitx.item.ItemCrossbow;
import org.powernukkitx.nbt.tag.CompoundTag;
import org.powernukkitx.utils.DummyBossBar;
import org.powernukkitx.utils.BossBarColor;
import org.powernukkitx.plugin.PluginBase;
import java.util.*;

/** Experimental PNX subset; region protection and custom item rules are not implemented. */
public final class VoidCombat extends PluginBase implements Listener {
    private CombatTracker tracker;
    private CombatState state = CombatState.empty();
    private CombatStateStore stateStore;
    private boolean combatEnabled, ignoreZoneY;
    private final ItemCooldowns cooldowns = new ItemCooldowns(System::nanoTime);
    private boolean cooldownsEnabled, cooldownsOnlyInCombat;
    private int goldenAppleSeconds, enchantedAppleSeconds, healingPotionSeconds;
    private boolean bossbarEnabled, actionbarEnabled;
    private String bossbarFormat, actionbarFormat;
    private BossBarColor bossbarColor;
    private final Map<UUID, Long> bossbars = new HashMap<>();
    private boolean testEnabled;
    private Set<String> allowed;
    private final Set<String> blockedFlightCommands = new HashSet<>();
    private final Set<String> safeWorlds = new HashSet<>();
    private final Set<String> noFireworkWorlds = new HashSet<>();
    private final Set<String> noElytraWorlds = new HashSet<>();
    private boolean blockFireworksInCombat;
    private boolean disableFly;
    private boolean blockAll;
    @Override public void onEnable() {
        saveDefaultConfig();
        testEnabled = getConfig().getBoolean("experimental-enable", false);
        if (!getConfig().getStringList("combat.safe.worldguard-regions").isEmpty()) {
            testEnabled = false;
            getLogger().error("WorldGuard regions are not implemented; refusing to enable experimental combat.");
        }
        for (String world : getConfig().getStringList("combat.safe.worlds")) safeWorlds.add(world.toLowerCase(Locale.ROOT));
        int duration = getConfig().getInt("combat.duration-seconds", 30);
        if (duration < 1 || duration > 3600) {
            getLogger().error("Invalid combat duration; refusing to enable"); getServer().getPluginManager().disablePlugin(this); return;
        }
        stateStore = new CombatStateStore(getDataFolder().toPath().resolve("state.yml"));
        if (testEnabled) {
            try { state = stateStore.load(); }
            catch (java.io.IOException e) { testEnabled = false; getLogger().error("Не удалось загрузить state.yml: " + e.getMessage() + "; эксперимент выключен, файл не изменён."); }
        }
        combatEnabled = state.enabled() != null ? state.enabled() : getConfig().getBoolean("combat.enabled", true);
        ignoreZoneY = getConfig().getBoolean("combat.safe.ignore-y", true);
        tracker = new CombatTracker(state.durationSeconds() != null ? state.durationSeconds() : duration, System::nanoTime);
        allowed = new HashSet<>();
        for (String entry : getConfig().getStringList("combat.allowed-commands")) {
            String label = commandLabel(entry);
            if (!label.isEmpty()) allowed.add(label);
        }
        cooldownsEnabled = getConfig().getBoolean("cooldowns.enabled", true);
        cooldownsOnlyInCombat = getConfig().getBoolean("cooldowns.only-in-combat", true);
        goldenAppleSeconds = getConfig().getInt("cooldowns.vanilla.golden-apple", 30);
        enchantedAppleSeconds = getConfig().getInt("cooldowns.vanilla.enchanted-golden-apple", 180);
        healingPotionSeconds = getConfig().getInt("cooldowns.vanilla.healing-potion", 15);
        if (goldenAppleSeconds < 0 || goldenAppleSeconds > 86400 || enchantedAppleSeconds < 0 || enchantedAppleSeconds > 86400 || healingPotionSeconds < 0 || healingPotionSeconds > 86400) {
            getLogger().error("Invalid cooldown; refusing to enable"); getServer().getPluginManager().disablePlugin(this); return;
        }
        bossbarEnabled = getConfig().getBoolean("combat.display.bossbar", true);
        actionbarEnabled = getConfig().getBoolean("combat.display.actionbar", true);
        bossbarFormat = getConfig().getString("combat.display.bossbar-format", "&cРежим боя: &f{seconds} сек.");
        actionbarFormat = getConfig().getString("combat.display.actionbar-format", "&cРежим боя: &f{seconds} сек. &8[{bar}&8]");
        try { bossbarColor = BossBarColor.valueOf(getConfig().getString("combat.display.bossbar-color", "RED").toUpperCase(Locale.ROOT)); }
        catch (IllegalArgumentException ex) { bossbarColor = BossBarColor.RED; getLogger().warning("Invalid bossbar color, using RED"); }
        noFireworkWorlds.addAll(getConfig().getStringList("fireworks.banned-worlds"));
        noElytraWorlds.addAll(getConfig().getStringList("elytra.banned-worlds"));
        blockFireworksInCombat = getConfig().getBoolean("fireworks.block-in-combat", true);
        disableFly = getConfig().getBoolean("combat.disable-fly", true);
        blockAll = getConfig().getBoolean("combat.block-all-commands", true);
        for (String entry : getConfig().getStringList("combat.block-fly-commands")) {
            String label = commandLabel(entry);
            if (!label.isEmpty()) blockedFlightCommands.add(label);
        }
        var pm = getServer().getPluginManager();
        // PNX subclasses share the parent HandlerList: check the event type before casting.
        pm.registerEvent(EntityDamageEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).onDamage((EntityDamageEvent) e), this, true);
        pm.registerEvent(PlayerCommandPreprocessEvent.class, this, EventPriority.HIGH,
            (l, e) -> ((VoidCombat) l).onPlayerCommand((PlayerCommandPreprocessEvent) e), this, true);
        pm.registerEvent(PlayerToggleFlightEvent.class, this, EventPriority.HIGH,
            (l, e) -> ((VoidCombat) l).onFlight((PlayerToggleFlightEvent) e), this, true);
        pm.registerEvent(PlayerToggleGlideEvent.class, this, EventPriority.HIGH,
            (l, e) -> ((VoidCombat) l).onGlide((PlayerToggleGlideEvent) e), this, true);
        pm.registerEvent(PlayerInteractEvent.class, this, EventPriority.LOWEST,
            (l, e) -> ((VoidCombat) l).onInteract((PlayerInteractEvent) e), this, true);
        pm.registerEvent(PlayerItemConsumeEvent.class, this, EventPriority.HIGHEST,
            (l, e) -> ((VoidCombat) l).checkConsume((PlayerItemConsumeEvent) e), this, true);
        pm.registerEvent(PlayerItemConsumeEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).recordConsume((PlayerItemConsumeEvent) e), this, true);
        pm.registerEvent(ProjectileLaunchEvent.class, this, EventPriority.HIGHEST,
            (l, e) -> ((VoidCombat) l).checkProjectile((ProjectileLaunchEvent) e), this, true);
        pm.registerEvent(ProjectileLaunchEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).recordProjectile((ProjectileLaunchEvent) e), this, true);
        pm.registerEvent(PlayerDeathEvent.class, this, EventPriority.MONITOR,
            (l, e) -> ((VoidCombat) l).clearCombat((Player) ((PlayerDeathEvent) e).getEntity()), this, true);
        pm.registerEvent(PlayerQuitEvent.class, this, EventPriority.NORMAL,
            (l, e) -> { var plugin = (VoidCombat) l; var p = ((PlayerQuitEvent) e).getPlayer(); plugin.clearCombat(p); plugin.cooldowns.clear(p.getUniqueId()); }, this);
        getServer().getScheduler().scheduleRepeatingTask(this, () -> {
            if (!testEnabled) return;
            for (Player player : getServer().getOnlinePlayers().values()) {
                if (safe(player)) clearCombat(player);
                else if (disableFly && fighting(player)) stopFlight(player);
                if (noElytra(player) && player.isGliding()) player.setGliding(false);
            }
        }, 1);
        getServer().getScheduler().scheduleRepeatingTask(this, () -> {
            if (!testEnabled) return;
            for (Player player : getServer().getOnlinePlayers().values()) updateDisplay(player);
        }, 20);
        getLogger().warning("EXPERIMENTAL ONLY: combat=" + testEnabled + "; WorldGuard safe zones and custom-item cooldowns are NOT implemented; firework restrictions require real-client testing. Do not use on a live server.");
    }
    private void onDamage(EntityDamageEvent source) {
        if (!testEnabled || !combatEnabled || !(source instanceof EntityDamageByEntityEvent hit) || !(hit.getEntity() instanceof Player victim)
                || !Float.isFinite(hit.getFinalDamage()) || hit.getFinalDamage() <= 0) return;
        Entity damager = hit.getDamager();
        if (damager instanceof EntityProjectile projectile) damager = projectile.shootingEntity;
        if (!(damager instanceof Player attacker) || attacker.getUniqueId().equals(victim.getUniqueId())
                || attacker.isCreative() || attacker.isSpectator() || victim.isCreative() || victim.isSpectator()) return;
        boolean attackerSafe = safe(attacker), victimSafe = safe(victim);
        if (attackerSafe || victimSafe) {
            if (attackerSafe) clearCombat(attacker);
            if (victimSafe) clearCombat(victim);
            return;
        }
        tracker.tag(attacker.getUniqueId()); tracker.tag(victim.getUniqueId());
        if (disableFly) { stopFlight(attacker); stopFlight(victim); }
        updateDisplay(attacker); updateDisplay(victim);
        attacker.sendMessage("§cЭкспериментальная метка боя активна.");
        victim.sendMessage("§cЭкспериментальная метка боя активна.");
    }
    private boolean safe(Player player) {
        if (player.getLevel() == null) return true;
        String folder = player.getLevel().getFolderName(); int dim = player.getLevel().getDimension();
        if (WorldRules.matches(safeWorlds, folder, dim) || WorldRules.matches(state.safeWorlds(), folder, dim)) return true;
        for (CombatState.Zone zone : state.zones().values())
            if (zone.contains(folder, dim, player.x, player.y, player.z, ignoreZoneY)) return true;
        return false;
    }
    private boolean inWorlds(Player p, Set<String> worlds) {
        return p.getLevel() != null && WorldRules.matches(worlds, p.getLevel().getFolderName(), p.getLevel().getDimension());
    }
    private boolean noElytra(Player p) { return testEnabled && inWorlds(p, noElytraWorlds); }
    private boolean noFireworks(Player p) {
        return testEnabled && (inWorlds(p, noFireworkWorlds) || (blockFireworksInCombat && fighting(p)) || (noElytra(p) && p.isGliding()));
    }
    private void onGlide(PlayerToggleGlideEvent event) {
        if (event.isGliding() && noElytra(event.getPlayer())) {
            event.setCancelled(); event.getPlayer().sendMessage("§cЭлитры в этом мире запрещены.");
        }
    }
    private void onInteract(PlayerInteractEvent event) {
        PlayerInteractEvent.Action action = event.getAction();
        if (action != PlayerInteractEvent.Action.RIGHT_CLICK_AIR && action != PlayerInteractEvent.Action.RIGHT_CLICK_BLOCK
                && action != PlayerInteractEvent.Action.RIGHT_HOLD_BLOCK) return;
        Item item = event.getItem();
        if (item == null || !noFireworks(event.getPlayer())) return;
        boolean rocket = item.getId().equals(Item.FIREWORK_ROCKET);
        if (item instanceof ItemCrossbow && item.getNbtEntry("chargedItem") instanceof CompoundTag charged)
            rocket = charged.getByte("Count") > 0 && Item.FIREWORK_ROCKET.equals(charged.getString("Name"));
        if (!rocket) return;
        event.setCancelled(); event.getPlayer().sendMessage("§cФейерверки здесь запрещены.");
    }
    private boolean fighting(Player player) {
        if (!combatEnabled || safe(player)) { clearCombat(player); return false; }
        return tracker.active(player.getUniqueId());
    }
    private record CooldownItem(String key, String label, int seconds) {}
    private CooldownItem consumeItem(Item item) {
        if (item == null || item.isNull()) return null;
        if (item instanceof ItemPotion && healingPotion(item.getDamage())) return healingItem();
        return switch (item.getId()) {
            case "minecraft:golden_apple" -> goldenAppleSeconds > 0 ? new CooldownItem("golden", "Золотое яблоко", goldenAppleSeconds) : null;
            case "minecraft:enchanted_golden_apple" -> enchantedAppleSeconds > 0 ? new CooldownItem("enchanted", "Зачарованное золотое яблоко", enchantedAppleSeconds) : null;
            default -> null;
        };
    }
    private boolean healingPotion(int id) { return id == PotionType.HEALING.id() || id == PotionType.HEALING_STRONG.id(); }
    private CooldownItem healingItem() {
        return healingPotionSeconds > 0 ? new CooldownItem("healing", "Зелье исцеления", healingPotionSeconds) : null;
    }
    private CooldownItem projectileItem(ProjectileLaunchEvent event) {
        if (event.getEntity() instanceof EntitySplashPotion potion && healingPotion(potion.potionId)) return healingItem();
        return null;
    }
    private void checkProjectile(ProjectileLaunchEvent event) {
        if (!(event.getShooter() instanceof Player p)) return;
        CooldownItem item = projectileItem(event);
        if (blocked(p, item)) event.setCancelled();
    }
    private void recordProjectile(ProjectileLaunchEvent event) {
        if (!(event.getShooter() instanceof Player p)) return;
        CooldownItem item = projectileItem(event);
        if (item != null && cooldownApplies(p)) cooldowns.start(p.getUniqueId(), item.key(), item.seconds());
    }
    private boolean blocked(Player p, CooldownItem item) {
        if (item == null || !cooldownApplies(p)) return false;
        long remaining = cooldowns.remainingNanos(p.getUniqueId(), item.key());
        if (remaining <= 0) return false;
        p.sendMessage("§c" + item.label() + " будет доступно через " + ((remaining + 999_999_999L) / 1_000_000_000L) + " сек.");
        return true;
    }
    private boolean cooldownApplies(Player p) {
        return testEnabled && cooldownsEnabled && (!cooldownsOnlyInCombat || fighting(p));
    }
    private void checkConsume(PlayerItemConsumeEvent event) {
        Player p = event.getPlayer(); CooldownItem item = consumeItem(event.getItem());
        if (blocked(p, item)) event.setCancelled();
    }
    private void recordConsume(PlayerItemConsumeEvent event) {
        CooldownItem item = consumeItem(event.getItem()); Player p = event.getPlayer();
        if (item != null && cooldownApplies(p)) cooldowns.start(p.getUniqueId(), item.key(), item.seconds());
    }
    private void clearCombat(Player player) {
        tracker.clear(player.getUniqueId());
        Long id = bossbars.remove(player.getUniqueId());
        if (id != null) player.removeBossBar(id);
    }
    private String displayText(String format, long remaining, long duration) {
        long seconds = (remaining + 999_999_999L) / 1_000_000_000L;
        int length = Math.max(1, Math.min(40, getConfig().getInt("combat.display.bar-length", 10)));
        int filled = (int) Math.ceil((double) remaining * length / duration);
        filled = Math.max(0, Math.min(length, filled));
        String bar = "§c" + "█".repeat(filled) + "§7" + "░".repeat(length - filled);
        return format.replace("{seconds}", Long.toString(seconds)).replace("{bar}", bar).replace('&', '§');
    }
    private void updateDisplay(Player player) {
        if (!player.isOnline() || !combatEnabled || safe(player)) { clearCombat(player); return; }
        long remaining = tracker.remainingNanos(player.getUniqueId());
        if (remaining == 0) { clearCombat(player); return; }
        long tagDuration = tracker.tagDurationNanos(player.getUniqueId());
        if (bossbarEnabled) {
            String text = displayText(bossbarFormat, remaining, tagDuration);
            float percentage = (float) (100.0 * remaining / tagDuration);
            Long id = bossbars.get(player.getUniqueId());
            DummyBossBar bar = id == null ? null : player.getDummyBossBar(id);
            if (bar == null) {
                bar = new DummyBossBar.Builder(player).text(text).length(percentage).color(bossbarColor).build();
                bossbars.put(player.getUniqueId(), player.createBossBar(bar));
            } else { bar.setText(text); bar.setLength(percentage); }
        }
        if (actionbarEnabled) player.sendActionBar(displayText(actionbarFormat, remaining, tagDuration));
    }
    private void stopFlight(Player player) {
        if (player.isCreative() || player.isSpectator()) return;
        if (player.isFlying()) player.setFlying(false);
        if (player.getAllowFlight()) player.setAllowFlight(false);
    }
    private void onFlight(PlayerToggleFlightEvent event) {
        Player p = event.getPlayer();
        if (testEnabled && disableFly && event.isFlying() && !p.isCreative() && !p.isSpectator() && fighting(p)) {
            event.setCancelled();
            p.sendMessage("§cВ режиме боя летать нельзя.");
        }
    }
    private void onPlayerCommand(PlayerCommandPreprocessEvent event) {
        if (!testEnabled || !fighting(event.getPlayer())) return;
        String label = commandLabel(event.getMessage());
        if (blockAll && allowed.contains(label)) return;
        if (!blockAll && (!disableFly || !blockedFlightCommands.contains(label))) return;
        event.setCancelled(); event.getPlayer().sendMessage("§cКоманды недоступны во время боя.");
    }
    static String commandLabel(String input) {
        if (input == null) return "";
        String trimmed = input.trim(); if (trimmed.startsWith("/")) trimmed = trimmed.substring(1).trim();
        int whitespace = 0; while (whitespace < trimmed.length() && !Character.isWhitespace(trimmed.charAt(whitespace))) whitespace++;
        String label = trimmed.substring(0, whitespace).toLowerCase(Locale.ROOT);
        int colon = label.lastIndexOf(':'); return colon >= 0 ? label.substring(colon + 1) : label;
    }
    private boolean saveState(CommandSender sender, CombatState next) {
        try { stateStore.save(next); state = next; return true; }
        catch (java.io.IOException e) { getLogger().error("VoidCombat: " + e.getMessage()); sender.sendMessage("§cНе удалось сохранить настройки; изменения не применены."); return false; }
    }
    private static Integer parseInt(String value) {
        try { return Integer.valueOf(value); } catch (NumberFormatException e) { return null; }
    }
    private String currentWorld(Player player) {
        return player.getLevel().getFolderName().toLowerCase(Locale.ROOT) + "@" + player.getLevel().getDimension();
    }
    private boolean loadedWorld(String requested) {
        for (var level : getServer().getLevels().values())
            if (WorldRules.matches(List.of(requested), level.getFolderName(), level.getDimension())) return true;
        return false;
    }
    private void commandWorld(CommandSender sender, String[] args) {
        if (args.length == 2 && args[1].equalsIgnoreCase("list")) {
            Set<String> all = new TreeSet<>(safeWorlds); all.addAll(state.safeWorlds());
            sender.sendMessage("§eБезопасные миры: " + (all.isEmpty() ? "нет" : String.join(", ", all))); return;
        }
        if (args.length < 2 || args.length > 3 || !(args[1].equalsIgnoreCase("add") || args[1].equalsIgnoreCase("remove"))) {
            sender.sendMessage("§e/combat world add|remove [мир@измерение] | list"); return;
        }
        String world;
        if (args.length == 3) world = args[2].trim().toLowerCase(Locale.ROOT);
        else if (sender instanceof Player p && p.getLevel() != null) world = currentWorld(p);
        else { sender.sendMessage("§cУкажите мир."); return; }
        boolean add = args[1].equalsIgnoreCase("add");
        if (add && !loadedWorld(world)) { sender.sendMessage("§cМир или измерение не загружены."); return; }
        Set<String> next = new TreeSet<>(state.safeWorlds());
        boolean changed = add ? next.add(world) : next.remove(world);
        if (!changed) { sender.sendMessage("§eМир уже добавлен или отсутствует в state.yml."); return; }
        if (saveState(sender, new CombatState(state.enabled(), state.durationSeconds(), next, state.zones()))) {
            boolean configured = getServer().getLevels().values().stream().anyMatch(level ->
                WorldRules.matches(List.of(world), level.getFolderName(), level.getDimension())
                    && WorldRules.matches(safeWorlds, level.getFolderName(), level.getDimension()));
            sender.sendMessage(!add && configured ? "§eУдалено из state.yml, но мир всё ещё указан в config.yml." : "§aБезопасный мир " + (add ? "добавлен: " : "удалён: ") + world);
        }
    }
    private void commandZone(CommandSender sender, String[] args) {
        if (args.length == 2 && args[1].equalsIgnoreCase("list")) {
            sender.sendMessage("§eБезопасные зоны: " + (state.zones().isEmpty() ? "нет" : String.join(", ", state.zones().keySet()))); return;
        }
        if (args.length < 3 || args.length > 4 || !args[2].matches("[A-Za-z0-9_-]{1,32}")) {
            sender.sendMessage("§e/combat zone add <имя> [радиус] | remove <имя> | list"); return;
        }
        String name = args[2].toLowerCase(Locale.ROOT); Map<String, CombatState.Zone> zones = new TreeMap<>(state.zones());
        if (args[1].equalsIgnoreCase("remove") && args.length == 3) {
            if (zones.remove(name) == null) { sender.sendMessage("§cЗона не найдена."); return; }
            if (saveState(sender, new CombatState(state.enabled(), state.durationSeconds(), state.safeWorlds(), zones))) sender.sendMessage("§aЗона удалена: " + name);
            return;
        }
        if (!args[1].equalsIgnoreCase("add") || !(sender instanceof Player p) || p.getLevel() == null) {
            sender.sendMessage("§cСоздавать зону может только игрок: /combat zone add <имя> [радиус]"); return;
        }
        if (zones.containsKey(name)) { sender.sendMessage("§cЗона уже существует."); return; }
        Integer radius = args.length == 4 ? parseInt(args[3]) : getConfig().getInt("combat.safe.default-zone-radius", 30);
        if (radius == null || radius < 1 || radius > 1000) { sender.sendMessage("§cРадиус должен быть от 1 до 1000."); return; }
        zones.put(name, new CombatState.Zone(name, p.getLevel().getFolderName(), p.getLevel().getDimension(), p.x, p.y, p.z, radius));
        if (saveState(sender, new CombatState(state.enabled(), state.durationSeconds(), state.safeWorlds(), zones))) sender.sendMessage("§aЗона добавлена: " + name + ", радиус " + radius);
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!testEnabled) { sender.sendMessage("§eЭкспериментальный режим боя выключен."); return true; }
        if (args.length == 0) {
            if (!(sender instanceof Player player)) sender.sendMessage("§eИспользование: /combat help");
            else if (!combatEnabled) sender.sendMessage("§eРежим боя выключен.");
            else player.sendMessage(fighting(player) ? "§cВы в режиме боя." : "§aВы не в режиме боя.");
            return true;
        }
        String sub = args[0].toLowerCase(Locale.ROOT);
        if (!sender.hasPermission("voidcombat.admin")) { sender.sendMessage("§cНет прав (voidcombat.admin)."); return true; }
        switch (sub) {
            case "on", "off" -> {
                if (args.length != 1) { sender.sendMessage("§e/combat on|off"); break; }
                boolean enabled = sub.equals("on");
                if (saveState(sender, new CombatState(enabled, state.durationSeconds(), state.safeWorlds(), state.zones()))) {
                    combatEnabled = enabled;
                    if (!enabled) { for (Player p : getServer().getOnlinePlayers().values()) clearCombat(p); tracker.clearAll(); }
                    sender.sendMessage(enabled ? "§aРежим боя включён." : "§eРежим боя выключен; метки сняты.");
                }
            }
            case "settime", "time", "duration" -> {
                Integer seconds = args.length == 2 ? parseInt(args[1]) : null;
                if (seconds == null || seconds < 1 || seconds > 3600) { sender.sendMessage("§cВремя должно быть от 1 до 3600 секунд."); break; }
                if (saveState(sender, new CombatState(state.enabled(), seconds, state.safeWorlds(), state.zones()))) {
                    tracker.setDuration(seconds); sender.sendMessage("§aДлительность боя: " + seconds + " сек. для новых меток.");
                }
            }
            case "zone" -> commandZone(sender, args);
            case "world" -> commandWorld(sender, args);
            case "info" -> sender.sendMessage("§eРежим=" + (combatEnabled ? "включён" : "выключен") + ", секунд=" + (tracker.durationNanos() / 1_000_000_000L) + ", зон=" + state.zones().size() + ", миров в state=" + state.safeWorlds().size());
            default -> sender.sendMessage("§e/combat on|off|settime|world|zone|info (эксперимент)");
        }
        return true;
    }
    @Override public void onDisable() {
        if (tracker != null) {
            for (Player player : getServer().getOnlinePlayers().values()) clearCombat(player);
            tracker.clearAll();
        }
        bossbars.clear(); cooldowns.clearAll();
    }
}
