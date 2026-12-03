package ru.voidpe.eventhud;

import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.logging.Level;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.boss.BarColor;
import org.bukkit.boss.BarStyle;
import org.bukkit.boss.BossBar;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;
import org.geysermc.floodgate.api.FloodgateApi;
import ru.musd348.lmevent.LMevent;
import ru.musd348.lmevent.Utils;
import ru.musd348.lmevent.managers.PvpChestManager;
import ru.musd348.lmevent.managers.ShardVolcanoService;

/** Read-only LMevent display bridge; never changes the event plugin state. */
public final class VoidEventHud extends JavaPlugin {
    private static final String MARKER = "[VPEVENT]";
    private BossBar carrier;
    private BukkitTask task;
    private long ticks;
    private boolean warned;
    private Field volcanoCenters, pvpLocations, pvpOpen, pvpTiers;

    @Override public void onEnable() {
        if (Bukkit.getPluginManager().getPlugin("LMevent") == null || Bukkit.getPluginManager().getPlugin("floodgate") == null) {
            getLogger().severe("LMevent and Floodgate are required; event HUD disabled.");
            Bukkit.getPluginManager().disablePlugin(this);
            return;
        }
        try {
            volcanoCenters = field(ShardVolcanoService.class, "volcanoCenters");
            pvpLocations = field(PvpChestManager.class, "chestLocById");
            pvpOpen = field(PvpChestManager.class, "chestOpen");
            pvpTiers = field(PvpChestManager.class, "tierById");
        } catch (ReflectiveOperationException e) {
            getLogger().log(Level.WARNING, "LMevent version differs; only normal events will be shown.", e);
        }
        carrier = Bukkit.createBossBar(MARKER, BarColor.WHITE, BarStyle.SOLID);
        carrier.setVisible(false);
        task = Bukkit.getScheduler().runTaskTimer(this, this::update, 20L, 20L);
    }
    private static Field field(Class<?> type, String name) throws ReflectiveOperationException {
        Field f = type.getDeclaredField(name); f.setAccessible(true); return f;
    }
    @Override public void onDisable() {
        if (task != null) task.cancel();
        if (carrier != null) { carrier.setVisible(false); carrier.removeAll(); }
    }
    private void update() {
        try {
            List<Entry> entries = snapshot();
            if (entries.isEmpty()) {
                carrier.setVisible(false); carrier.removeAll(); ticks = 0; return;
            }
            entries.sort(Comparator.comparing((Entry e) -> e.key));
            Entry entry = entries.get((int)((ticks++ / 5) % entries.size()));
            String title = MARKER + Utils.color(entry.name) + "\n§fКоординаты: §e" + entry.x + " " + entry.y + " " + entry.z;
            if (!title.equals(carrier.getTitle())) carrier.setTitle(title);
            Set<Player> desired = new HashSet<>();
            for (Player player : Bukkit.getOnlinePlayers()) {
                if (FloodgateApi.getInstance().isFloodgatePlayer(player.getUniqueId())) desired.add(player);
            }
            for (Player player : new ArrayList<>(carrier.getPlayers())) if (!desired.contains(player)) carrier.removePlayer(player);
            for (Player player : desired) if (!carrier.getPlayers().contains(player)) carrier.addPlayer(player);
            carrier.setVisible(true);
        } catch (Exception | LinkageError e) {
            if (!warned) { warned = true; getLogger().log(Level.WARNING, "Could not update event HUD; hiding it. Check LMevent/Floodgate versions.", e); }
            carrier.setVisible(false); carrier.removeAll();
        }
    }
    private List<Entry> snapshot() throws ReflectiveOperationException {
        List<Entry> result = new ArrayList<>();
        LMevent plugin = LMevent.getInstance();
        if (plugin == null || !plugin.isEnabled()) return result;
        if (plugin.getEventManager() != null) {
            for (Map.Entry<Location,String> e : plugin.getEventManager().activeEvents.entrySet()) {
                String type=e.getValue(); Location loc=e.getKey();
                String name=plugin.getConfig().getString("events."+type+".prefix", "&e"+type);
                add(result,"event:"+type, name,loc);
            }
        }
        ShardVolcanoService volcano = plugin.getShardVolcanoService();
        if (volcano != null && volcanoCenters != null) {
            Map<?,?> locations=(Map<?,?>)volcanoCenters.get(volcano);
            for (String id : volcano.getActiveVolcanoes()) {
                Object loc=locations.get(id);
                if (loc instanceof Location) add(result,"volcano:"+id,"&cВулкан",(Location)loc);
            }
        }
        PvpChestManager pvp=plugin.getPvpChestManager();
        if (pvp != null && pvpLocations != null && pvpOpen != null && pvpTiers != null) {
            Map<?,?> locations=(Map<?,?>)pvpLocations.get(pvp), opened=(Map<?,?>)pvpOpen.get(pvp), tiers=(Map<?,?>)pvpTiers.get(pvp);
            for (Map.Entry<?,?> e : opened.entrySet()) {
                if (!Boolean.TRUE.equals(e.getValue())) continue;
                Object loc=locations.get(e.getKey()), tier=tiers.get(e.getKey());
                if (!(loc instanceof Location) || !(tier instanceof String)) continue;
                String prefix=plugin.getConfig().getString("pvp-chests.tiers."+tier+".prefix", "&cPvP");
                add(result,"pvp:"+e.getKey(),prefix+" &fPvP-сундук",(Location)loc);
            }
        }
        return result;
    }
    private static void add(List<Entry> out,String key,String name,Location loc) {
        if (loc==null || loc.getWorld()==null || name==null) return;
        out.add(new Entry(key,name,loc.getBlockX(),loc.getBlockY(),loc.getBlockZ()));
    }
    private static final class Entry {
        final String key,name; final int x,y,z;
        Entry(String key,String name,int x,int y,int z){this.key=key;this.name=name;this.x=x;this.y=y;this.z=z;}
    }
}
