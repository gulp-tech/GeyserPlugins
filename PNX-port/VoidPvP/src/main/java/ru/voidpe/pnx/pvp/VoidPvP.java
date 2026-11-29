package ru.voidpe.pnx.pvp;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.entity.EntityLiving;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.entity.EntityDamageEvent;
import org.powernukkitx.event.entity.EntityDamageByEntityEvent;
import org.powernukkitx.plugin.PluginBase;
import java.util.*;

/** Incomplete, opt-in PNX adaptation, not a replacement for the Bukkit plugin. */
public final class VoidPvP extends PluginBase implements Listener {
    private boolean enabled, crits, airborne, always, cooldown;
    private int window, interval;
    private double multiplier, repeatScale, knockbackScale, repeatKnockbackScale, maceReduction;
    private Set<String> disabledWorlds, ignored;
    private String required, bypass;
    private final Map<UUID, Integer> lastHit = new HashMap<>();

    private double bounded(String key, double fallback, double min, double max) {
        double value = getConfig().getDouble(key, fallback);
        if (!Double.isFinite(value) || value < min || value > max) throw new IllegalArgumentException(key + " out of range");
        return value;
    }
    @Override public void onEnable() {
        saveDefaultConfig();
        enabled = getConfig().getBoolean("experimental-enable", false) && getConfig().getBoolean("enabled", true);
        try {
            crits = getConfig().getBoolean("crits.enabled", true);
            airborne = getConfig().getBoolean("crits.while-airborne", true);
            always = getConfig().getBoolean("crits.always", false);
            multiplier = bounded("crits.multiplier", 1.15, 1, 10);
            repeatScale = bounded("tap-tap.repeat-damage-scale", .65, 0, 1);
            knockbackScale = bounded("tap-tap.knockback-scale", .5, 0, 1);
            repeatKnockbackScale = bounded("tap-tap.repeat-knockback-scale", .3, 0, 1);
            maceReduction = bounded("mace.damage-reduction", 5, 0, 10000);
            window = getConfig().getInt("tap-tap.repeat-window-ticks", 10);
            interval = getConfig().getInt("no-invulnerability.min-interval-ticks", 4);
            if (window < 0 || window > 1200 || interval < 0 || interval > 1200) throw new IllegalArgumentException("invalid tick interval");
            cooldown = getConfig().getBoolean("no-invulnerability.enabled", true);
            required = getConfig().getString("permissions.require", "").trim();
            bypass = getConfig().getString("permissions.bypass-off", "voidpvp.off").trim();
            disabledWorlds = lower(getConfig().getStringList("worlds.disabled"));
            ignored = lower(getConfig().getStringList("crits.ignored-entities"));
        } catch (RuntimeException ex) { enabled = false; getLogger().error("Invalid settings: " + ex.getMessage()); }
        if (enabled && getServer().getPluginManager().getPlugin("BedrockPvP") != null) {
            enabled = false; getLogger().error("BedrockPvP detected: refusing to enable conflicting combat plugins.");
        }
        if (enabled) {
            getServer().getPluginManager().registerEvent(EntityDamageEvent.class, this, EventPriority.HIGH,
                (l,e) -> ((VoidPvP)l).modify((EntityDamageEvent)e), this, true);
            getServer().getPluginManager().registerEvent(EntityDamageEvent.class, this, EventPriority.MONITOR,
                (l,e) -> ((VoidPvP)l).remember((EntityDamageEvent)e), this, true);
            getServer().getScheduler().scheduleRepeatingTask(this, () -> {
                int now = getServer().getTick();
                lastHit.entrySet().removeIf(e -> Integer.toUnsignedLong(now - e.getValue()) > 1200);
            }, 1200);
        }
        getLogger().warning("EXPERIMENTAL VoidPvP enabled=" + enabled + "; partial PNX port, not for production.");
    }
    private static Set<String> lower(List<String> list) {
        Set<String> out = new HashSet<>();
        for (String s : list) if (s != null) out.add(s.toLowerCase(Locale.ROOT));
        return out;
    }
    private EntityDamageByEntityEvent eligible(EntityDamageEvent event) {
        if (!(event instanceof EntityDamageByEntityEvent hit) || event.isCancelled()
                || event.getCause() != EntityDamageEvent.DamageCause.ENTITY_ATTACK
                || !(hit.getDamager() instanceof Player p) || !(hit.getEntity() instanceof EntityLiving)
                || hit.getEntity() == p || p.isCreative() || p.isSpectator() || p.getLevel() == null) return null;
        String folder = p.getLevel().getFolderName().toLowerCase(Locale.ROOT);
        if (disabledWorlds.contains(folder + "@" + p.getLevel().getDimension())
                || (p.getLevel().getDimension() == 0 && disabledWorlds.contains(folder))) return null;
        if ((!required.isEmpty() && !p.hasPermission(required)) || (!bypass.isEmpty() && p.hasPermission(bypass))) return null;
        return hit;
    }
    private void modify(EntityDamageEvent event) {
        var hit = eligible(event); if (hit == null) return;
        Player attacker = (Player) hit.getDamager();
        float base = hit.getDamage();
        if (!Float.isFinite(base) || base <= 0 || !Float.isFinite(hit.getKnockBack())) return;
        boolean repeat = PvpMath.repeat(lastHit.get(hit.getEntity().getUniqueId()), getServer().getTick(), window);
        String id = hit.getEntity().getIdentifier().toLowerCase(Locale.ROOT);
        boolean excluded = ignored.contains(id) || ignored.contains(id.replace("minecraft:", ""));
        boolean crit = crits && !excluded && !hit.isCriticalHit() && (always || (airborne && !attacker.isOnGround()));
        boolean mace = "minecraft:mace".equals(attacker.getItemInHand().getId());
        hit.setDamage(PvpMath.damage(base, crit, multiplier, repeat, repeatScale, mace, maceReduction));
        if (hit.getEntity() instanceof Player) hit.setKnockBack(PvpMath.knockback(hit.getKnockBack(), repeat, knockbackScale, repeatKnockbackScale));
        if (cooldown) hit.setAttackCooldown(interval);
    }
    private void remember(EntityDamageEvent event) {
        var hit = eligible(event); if (hit != null && Float.isFinite(hit.getDamage()) && hit.getDamage() > 0)
            lastHit.put(hit.getEntity().getUniqueId(), getServer().getTick());
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!sender.hasPermission("voidpvp.admin")) { sender.sendMessage("§cНет прав."); return true; }
        sender.sendMessage("§eVoidPvP PNX: experimental=" + enabled + "; частичный перенос, изменение config — только после рестарта.");
        return true;
    }
    @Override public void onDisable() { lastHit.clear(); }
}
