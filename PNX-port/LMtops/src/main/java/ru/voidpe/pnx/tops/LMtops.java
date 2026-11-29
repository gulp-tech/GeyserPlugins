package ru.voidpe.pnx.tops;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.block.BlockBreakEvent;
import org.powernukkitx.event.player.PlayerDeathEvent;
import org.powernukkitx.event.player.PlayerJoinEvent;
import org.powernukkitx.event.player.PlayerQuitEvent;
import org.powernukkitx.plugin.PluginBase;
import java.io.IOException;
import java.util.*;

/** Partial opt-in port. Data is confined to this server and is not a Bukkit import. */
public final class LMtops extends PluginBase implements Listener {
    private boolean active, dirty;
    private StatsStore store;
    private Map<UUID,Stats> players = new HashMap<>();
    private final Map<UUID,Long> sessions = new HashMap<>();
    private final Map<UUID,Map<UUID,Long>> kills = new HashMap<>();
    private long killCooldownNanos;
    private int limit;
    private TopMenu menu;

    @Override public void onEnable() {
        saveDefaultConfig();
        if (!getConfig().getBoolean("experimental-enable",false)) { getLogger().warning("EXPERIMENTAL LMtops disabled"); return; }
        int seconds=getConfig().getInt("kill-farm-interval-seconds",60);
        int saveSeconds=getConfig().getInt("auto-save-seconds",60);
        limit=getConfig().getInt("top-limit",10);
        if (seconds<0 || seconds>86400 || saveSeconds<1 || saveSeconds>86400 || limit<1 || limit>100) {
            getLogger().error("Invalid LMtops configuration; experiment disabled"); return;
        }
        killCooldownNanos=seconds*1_000_000_000L;
        store=new StatsStore(getDataFolder().toPath().resolve("playerdata-pnx.yml"));
        try { players=store.load(); }
        catch (IOException e) { getLogger().error("Cannot load PNX stats; experiment disabled, file not overwritten: "+e.getMessage()); return; }
        active=true;
        menu = new TopMenu(this, field -> { flushSessions(); return Stats.top(players,field,Math.min(10,limit)); });
        getServer().getPluginManager().registerEvent(org.powernukkitx.event.server.PacketSendEvent.class,this,EventPriority.HIGHEST,(l,e)->((LMtops)l).menu.filterResponse((org.powernukkitx.event.server.PacketSendEvent)e),this,true);
        getServer().getPluginManager().registerEvent(PlayerJoinEvent.class,this,EventPriority.MONITOR,(l,e)->((LMtops)l).join(((PlayerJoinEvent)e).getPlayer()),this);
        getServer().getPluginManager().registerEvent(PlayerQuitEvent.class,this,EventPriority.MONITOR,(l,e)->((LMtops)l).quit(((PlayerQuitEvent)e).getPlayer()),this);
        getServer().getPluginManager().registerEvent(BlockBreakEvent.class,this,EventPriority.MONITOR,(l,e)->((LMtops)l).block((BlockBreakEvent)e),this,true);
        getServer().getPluginManager().registerEvent(PlayerDeathEvent.class,this,EventPriority.MONITOR,(l,e)->((LMtops)l).death((PlayerDeathEvent)e),this,true);
        for (Player p:getServer().getOnlinePlayers().values()) join(p);
        getServer().getScheduler().scheduleRepeatingTask(this,()->{ flushSessions(); save(); prune(); },saveSeconds*20);
        getLogger().warning("EXPERIMENTAL LMtops active=true; incomplete, not for production");
    }
    private String name(Player p) {
        String s=p.getName().replace("§","").replaceAll("[\\p{Cntrl}]", "");
        return s.length()>64 ? s.substring(0,64) : s;
    }
    private void touch(Player p) {
        UUID id=p.getUniqueId(); Stats old=players.get(id); String name=name(p);
        Stats next=old==null ? Stats.empty(name) : old.named(name);
        if (!next.equals(old)) { players.put(id,next); dirty=true; }
    }
    private void add(Player p,String field,long count) {
        touch(p); UUID id=p.getUniqueId(); Stats old=players.get(id), next=old.increment(field,count);
        if (!next.equals(old)) { players.put(id,next); dirty=true; }
    }
    private void join(Player p) { touch(p); sessions.putIfAbsent(p.getUniqueId(),System.nanoTime()); }
    private void record(UUID id,long now,boolean keep) {
        Long start=sessions.get(id); if (start==null) return;
        long elapsed=now-start; long seconds=elapsed>0 ? elapsed/1_000_000_000L : 0;
        Stats old=players.get(id);
        if (seconds>0 && old!=null) { players.put(id,old.increment("playtime",seconds)); dirty=true; }
        if (keep) sessions.put(id, start+seconds*1_000_000_000L); else sessions.remove(id);
    }
    private void flushSessions() { long now=System.nanoTime(); for(UUID id:List.copyOf(sessions.keySet())) record(id,now,true); }
    private void quit(Player p) { record(p.getUniqueId(),System.nanoTime(),false); save(); }
    private void block(BlockBreakEvent e) { if (!e.isCancelled()) add(e.getPlayer(),"blocks",1); }
    private void death(PlayerDeathEvent e) {
        if (e.isCancelled()) return;
        Player victim=e.getEntity(); add(victim,"deaths",1);
        var cause=victim.getLastDamageCause();
        if (!(cause instanceof org.powernukkitx.event.entity.EntityDamageByEntityEvent hit)
                || (cause.getCause()!=org.powernukkitx.event.entity.EntityDamageEvent.DamageCause.ENTITY_ATTACK && cause.getCause()!=org.powernukkitx.event.entity.EntityDamageEvent.DamageCause.PROJECTILE)
                || !(hit.getDamager() instanceof Player attacker) || attacker.getUniqueId().equals(victim.getUniqueId())) return;
        long now=System.nanoTime(); var targets=kills.computeIfAbsent(attacker.getUniqueId(),k->new HashMap<>());
        Long previous=targets.get(victim.getUniqueId());
        if (previous==null || now-previous>=killCooldownNanos) { add(attacker,"kills",1); targets.put(victim.getUniqueId(),now); }
    }
    private void prune() {
        long now=System.nanoTime();
        for (var targets:kills.values()) targets.values().removeIf(t->now-t>=killCooldownNanos);
        kills.values().removeIf(Map::isEmpty);
    }
    private void save() {
        if (!dirty) return;
        try { store.save(players); dirty=false; }
        catch (IOException e) { getLogger().error("Cannot save PNX stats; will retry, in-memory changes retained: "+e.getMessage()); }
    }
    @Override public boolean onCommand(CommandSender sender,Command command,String label,String[] args) {
        if (!active) { sender.sendMessage("§eLMtops: эксперимент выключен или данные недоступны."); return true; }
        if (!sender.hasPermission("lmtops.use")) { sender.sendMessage("§cНет прав."); return true; }
        if (args.length==0 && sender instanceof Player p && getConfig().getBoolean("experimental-enable-menu",false)) {
            menu.open(p); return true;
        }
        if (args.length!=1 || !Set.of("kills","deaths","blocks","playtime").contains(args[0].toLowerCase(Locale.ROOT))) {
            sender.sendMessage("§e/top kills|deaths|blocks|playtime (эксперимент)"); return true;
        }
        flushSessions(); String field=args[0].toLowerCase(Locale.ROOT);
        var top=Stats.top(players,field,limit); sender.sendMessage("§eТоп: "+field);
        int pos=0;
        for (var entry:top) sender.sendMessage("§7"+(++pos)+". §f"+(entry.stats().name().isBlank()?entry.id():entry.stats().name())+" §7— §f"+entry.stats().value(field));
        return true;
    }
    @Override public void onDisable() { if(active) { if (menu!=null) menu.closeAll(); flushSessions(); save(); } sessions.clear(); kills.clear(); }
}
