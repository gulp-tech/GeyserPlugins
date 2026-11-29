package ru.voidpe.pnx.tab;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.player.PlayerJoinEvent;
import org.powernukkitx.event.player.PlayerQuitEvent;
import org.powernukkitx.plugin.PluginBase;
import org.powernukkitx.scoreboard.Scoreboard;
import org.powernukkitx.scoreboard.data.DisplaySlot;
import org.powernukkitx.scoreboard.scorer.FakeScorer;
import org.cloudburstmc.protocol.bedrock.data.ObjectiveSortOrder;
import java.util.*;

/** Partial opt-in PNX port: local sidebar and welcome title, no economy or rank hooks. */
public final class VoidTab extends PluginBase implements Listener {
    private final Map<UUID, Scoreboard> boards = new HashMap<>();
    private final Map<UUID, List<String>> rendered = new HashMap<>();
    private final Set<UUID> hidden = new HashSet<>();
    private boolean enabled;
    private boolean persistent;
    private boolean storageHealthy = true;
    private HiddenStore hiddenStore;
    @Override public void onEnable() {
        saveDefaultConfig();
        enabled = getConfig().getBoolean("experimental-enable", false);
        if (!enabled) { getLogger().warning("VoidTab experimental implementation disabled by default."); return; }
        persistent = getConfig().getBoolean("scoreboard.remember-hidden", true);
        hiddenStore = new HiddenStore(getDataFolder().toPath().resolve("hidden.yml"));
        if (persistent) {
            try { hidden.addAll(hiddenStore.load()); }
            catch (java.io.IOException e) {
                storageHealthy = false;
                getLogger().error("VoidTab hidden.yml не загружен; сохранение toggle заблокировано: " + e.getMessage());
            }
        }
        var pm = getServer().getPluginManager();
        pm.registerEvent(PlayerJoinEvent.class, this, EventPriority.MONITOR, (l,e) -> ((VoidTab)l).join((PlayerJoinEvent)e), this);
        pm.registerEvent(PlayerQuitEvent.class, this, EventPriority.NORMAL, (l,e) -> ((VoidTab)l).quit((PlayerQuitEvent)e), this);
        int ticks = Math.max(20, Math.min(1200, getConfig().getInt("update-interval-ticks", 40)));
        getServer().getScheduler().scheduleRepeatingTask(this, () -> {
            for (Player p : getServer().getOnlinePlayers().values()) refresh(p);
        }, ticks);
        for (Player p : getServer().getOnlinePlayers().values()) refresh(p);
        getLogger().warning("EXPERIMENTAL VoidTab: sidebar/title only. No LuckPerms, economy, placeholders, nametags; not for live servers.");
    }
    private void join(PlayerJoinEvent event) {
        Player p = event.getPlayer();
        int delay = Math.max(1, Math.min(1200, getConfig().getInt("join-delay-ticks", 20)));
        getServer().getScheduler().scheduleDelayedTask(this, () -> {
            if (!p.isOnline()) return;
            if (getConfig().getBoolean("join-title.enabled", true)) {
                p.sendTitle(format(getConfig().getString("join-title.title", "&b&lVoidPE"), p),
                    format(getConfig().getString("join-title.subtitle", "&fДобро пожаловать, {player}!"), p), 10, 70, 20);
            }
            refresh(p);
        }, delay);
    }
    private void quit(PlayerQuitEvent event) {
        Player p = event.getPlayer(); remove(p); if (!persistent) hidden.remove(p.getUniqueId());
    }
    private String format(String text, Player p) {
        return text.replace("{player}", p.getName()).replace("{world}", p.getLevel().getFolderName())
            .replace("{online}", Integer.toString(getServer().getOnlinePlayers().size()))
            .replace("{max}", Integer.toString(getServer().getMaxPlayers()))
            .replace("{ping}", Long.toString(p.getPing())).replace('&', '§');
    }
    private void refresh(Player p) {
        if (!p.isOnline() || hidden.contains(p.getUniqueId())) return;
        // Do not displace a server-managed global sidebar. Other plugins that send
        // packets directly cannot be detected; never promise coexistence with them.
        if (getServer().getScoreboardManager().getDisplaySlot(DisplaySlot.SIDEBAR) != null) { detachForGlobalSidebar(p); return; }
        List<String> lines = new ArrayList<>();
        for (String line : getConfig().getStringList("scoreboard.lines")) {
            if (lines.size() == 15) break;
            lines.add(format(line, p));
        }
        String title = format(getConfig().getString("scoreboard.title", "&b&lVoidPE"), p);
        List<String> snapshot = new ArrayList<>(); snapshot.add(title); snapshot.addAll(lines);
        List<String> old = rendered.get(p.getUniqueId());
        if (snapshot.equals(old)) return;
        Scoreboard board = boards.get(p.getUniqueId());
        if (board != null && old != null && old.get(0).equals(title)) {
            int oldCount = old.size() - 1, newCount = lines.size();
            for (int i = 0; i < oldCount; i++) {
                if (i >= newCount || oldCount != newCount || !old.get(i + 1).equals(lines.get(i)))
                    board.removeLine(new FakeScorer(uniqueLine(old.get(i + 1), i)));
            }
            for (int i = 0; i < newCount; i++) {
                if (i >= oldCount || oldCount != newCount || !old.get(i + 1).equals(lines.get(i)))
                    board.addLine(uniqueLine(lines.get(i), i), newCount - i);
            }
        } else {
            remove(p);
            board = new Scoreboard("vt" + p.getUniqueId().toString().replace("-", "").substring(0, 12), title, "dummy", ObjectiveSortOrder.DESCENDING);
            for (int i = 0; i < lines.size(); i++) board.addLine(uniqueLine(lines.get(i), i), lines.size() - i);
            board.addViewer(p, DisplaySlot.SIDEBAR);
            boards.put(p.getUniqueId(), board);
        }
        rendered.put(p.getUniqueId(), snapshot);
    }
    // FakeScorer keys by text; unique invisible suffix keeps duplicate/blank lines.
    private static String uniqueLine(String line, int index) { return line + "§r§" + Integer.toHexString(index); }
    private void detachForGlobalSidebar(Player p) {
        Scoreboard old = boards.remove(p.getUniqueId()); rendered.remove(p.getUniqueId());
        if (old != null) { old.getViewers(DisplaySlot.SIDEBAR).remove(p); p.removeScoreboard(old); }
    }
    private void remove(Player p) {
        if (getServer().getScoreboardManager().getDisplaySlot(DisplaySlot.SIDEBAR) != null) { detachForGlobalSidebar(p); return; }
        Scoreboard old = boards.remove(p.getUniqueId()); rendered.remove(p.getUniqueId());
        if (old != null) { old.removeViewer(p, DisplaySlot.SIDEBAR); p.removeScoreboard(old); }
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!enabled) { sender.sendMessage("§eVoidTab: экспериментальный режим выключен."); return true; }
        if (!(sender instanceof Player p)) { sender.sendMessage("VoidTab: /voidtab toggle доступен игрокам."); return true; }
        if (args.length != 1 || !args[0].equalsIgnoreCase("toggle")) { p.sendMessage("§7Использование: /voidtab toggle"); return true; }
        if (!p.hasPermission("voidtab.toggle")) { p.sendMessage("§cНет прав."); return true; }
        boolean makeVisible = hidden.contains(p.getUniqueId());
        Set<UUID> next = new HashSet<>(hidden);
        if (makeVisible) next.remove(p.getUniqueId()); else next.add(p.getUniqueId());
        if (persistent) {
            if (!storageHealthy) { p.sendMessage("§cНе удалось сохранить настройку скорборда. Сообщите администратору."); return true; }
            try { hiddenStore.save(next); }
            catch (java.io.IOException e) { getLogger().error("VoidTab: " + e.getMessage()); p.sendMessage("§cНе удалось сохранить настройку скорборда."); return true; }
        }
        hidden.clear(); hidden.addAll(next);
        if (makeVisible) { refresh(p); p.sendMessage("§aСкорборд включён."); }
        else { remove(p); p.sendMessage("§eСкорборд выключен."); }
        return true;
    }
    @Override public void onDisable() {
        for (Player p : getServer().getOnlinePlayers().values()) remove(p);
        boards.clear(); rendered.clear(); hidden.clear();
    }
}
