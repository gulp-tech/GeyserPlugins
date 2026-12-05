package ru.voidpe.nametag;

import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicBoolean;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.entity.Player;
import org.bukkit.plugin.Plugin;
import org.bukkit.scheduler.BukkitTask;
import org.geysermc.geyser.GeyserImpl;
import org.geysermc.geyser.session.GeyserSession;

/** Bukkit reads/visibility happen on its main thread; Geyser packets on the viewer's event loop. */
final class Bridge {
    private final NametagExtension extension;
    private final RankLookup ranks;
    private final FloodgateDevices floodgate;
    private final BukkitTask task;
    private final Map<UUID, Viewer> viewers = new ConcurrentHashMap<>();
    private volatile boolean closed;
    private final AtomicBoolean failureReported=new AtomicBoolean();
    private int cursor;
    private long ticks;
    private final Map<UUID, CachedRank> rankCache=new HashMap<>();
    private record CachedRank(RankLookup.Rank rank,long expires) {}
    record Target(UUID id,int javaId,String name,RankLookup.Rank rank,double health,String platform,int ping,Location location) {}
    record View(Target target,boolean visible,double distanceSquared) {}
    Bridge(NametagExtension extension) throws ReflectiveOperationException {
        this.extension=extension;
        Plugin owner=Bukkit.getPluginManager().getPlugin("Geyser-Spigot");
        if(owner==null) owner=Bukkit.getPluginManager().getPlugin("Geyser");
        Plugin luck=Bukkit.getPluginManager().getPlugin("LuckPerms");
        if(owner==null || luck==null || !luck.isEnabled()) throw new IllegalStateException("Geyser-Spigot и LuckPerms должны быть включены");
        ranks=new RankLookup(luck);
        floodgate=new FloodgateDevices();
        task=Bukkit.getScheduler().runTaskTimer(owner,this::update,20L,1L);
    }
    void update() {
        if(closed) { task.cancel(); return; }
        try {
            List<Player> online=new ArrayList<>(Bukkit.getOnlinePlayers());
            online.sort(Comparator.comparing(Player::getUniqueId));
            ticks++;
            Map<UUID,Target> targets=new HashMap<>();
            Set<UUID> onlineIds=new HashSet<>();
            Plugin voidNick=Bukkit.getPluginManager().getPlugin("VoidNick");
            boolean useVoidNick=voidNick!=null && voidNick.isEnabled();
            for(Player p:online) {
                UUID pid=p.getUniqueId(); onlineIds.add(pid);
                CachedRank cached=rankCache.get(pid);
                if(cached==null || cached.expires()<=ticks) {
                    RankLookup.Rank refreshed=ranks.get(pid);
                    cached=new CachedRank(refreshed,ticks+40);
                    rankCache.put(pid,cached);
                }
                RankLookup.Rank rank=cached.rank();
                if(rank==null) continue;
                GeyserSession target=GeyserImpl.getInstance().connectionByUuid(p.getUniqueId());
                String platform=target==null?floodgate.label(pid):DeviceDetector.label(target);
                int ping=target==null?p.getPing():target.ping();
                // VoidNick 1.0.2 stores its current nickname as Bukkit displayName.
                // Do not generally trust displayName when that plugin is absent: other
                // plugins can prepend ranks/chat formatting to it.
                String nick=useVoidNick?DisplayPolicy.safe(p.getDisplayName()):"";
                if(nick.isBlank()) nick=p.getName();
                targets.put(p.getUniqueId(),new Target(p.getUniqueId(),p.getEntityId(),nick,rank,p.getHealth(),platform,ping,p.getLocation()));
            }
            rankCache.keySet().retainAll(onlineIds);
            viewers.keySet().retainAll(onlineIds);
            if(online.isEmpty()) { cursor=0; return; }
            int amount=Math.min(8,online.size());
            for(int index=0;index<amount;index++) {
                Player p=online.get((cursor+index)%online.size());
                UUID id=p.getUniqueId(); GeyserSession session=GeyserImpl.getInstance().connectionByUuid(id);
                if(session==null) continue;
                Viewer viewer=viewers.compute(id,(x, previous) -> previous != null && previous.session == session ? previous : new Viewer(session));
                if(!viewer.pending.compareAndSet(false,true)) continue;
                Location from=p.getLocation(); List<View> data=new ArrayList<>();
                for(Player other:online) {
                    if(other==p) continue;
                    Target t=targets.get(other.getUniqueId());
                    if(t==null || !Objects.equals(from.getWorld(),t.location().getWorld())) continue;
                    data.add(new View(t,p.canSee(other),from.distanceSquared(t.location())));
                }
                try { session.executeInEventLoop(() -> {
                    try { if(!closed) viewer.apply(session,data); }
                    catch(Throwable e) { fail(e); }
                    finally { viewer.pending.set(false); }
                }); } catch(java.util.concurrent.RejectedExecutionException stopped) {
                    // The Bedrock session may close between the snapshot and enqueueing the task.
                    viewer.pending.set(false); viewers.remove(id,viewer);
                } catch(Throwable t) {viewer.pending.set(false); throw t;}
            }
            cursor=(cursor+amount)%online.size();
        } catch(Throwable e) {
            fail(e);
        }
    }
    private void fail(Throwable e) {
        closed=true;
        if(failureReported.compareAndSet(false,true)) extension.logger().warning(
            "VoidPE nametag отключён из-за ошибки (перезапустите сервер для восстановления имён): "
                    + e.getClass().getSimpleName()+": "+e.getMessage());
    }
    void close() {closed=true; task.cancel();viewers.clear();rankCache.clear();}
}
