package ru.voidpe.pnx.gifts;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.plugin.PluginBase;
import java.nio.file.*;
import java.util.*;

/** EXPERIMENTAL: configuration, loot editor and music-pack lifecycle only. */
public final class VoidGifts extends PluginBase implements org.powernukkitx.event.Listener {
    private Map<String,String> types = Map.of();
    private GiftLootStore loot;
    private GiftLootMenu menu;
    private Path active, music, staging;

    @Override public void onEnable() {
        try {
            saveDefaultConfig();
            saveResource("gifts.yml", false);
            Path data = getDataFolder().toPath();
            music = data.resolve("music"); staging = data.resolve("staging");
            active = Path.of(getServer().getDataPath(), "resource_packs", "VoidGiftsPack.mcpack");
            types = GiftTypes.load(data.resolve("gifts.yml"));
            loot = new GiftLootStore(data.resolve("loot-pnx.json"));
            menu = new GiftLootMenu(this, loot, () -> List.copyOf(types.keySet()));
            getServer().getPluginManager().registerEvent(org.powernukkitx.event.server.PacketSendEvent.class, this, org.powernukkitx.event.EventPriority.HIGHEST,
                (l,e) -> {
                    var packetEvent=(org.powernukkitx.event.server.PacketSendEvent)e;
                    if (packetEvent.getPacket() instanceof org.cloudburstmc.protocol.bedrock.packet.ItemStackResponsePacket packet
                        && packetEvent.getPlayer().getTopWindow().orElse(null) instanceof GuardedGiftChest chest
                        && chest.isOwner(packetEvent.getPlayer())) ChestResponseFilter.filter(packet);
                }, this, true);
            if (getConfig().getBoolean("auto-pack", true)) {
                var result = GiftMusicPack.prepare(music, active, staging);
                GiftPackActivation.activateBeforeNetwork(getServer(), result, active);
                getLogger().info("Gift music pack loaded: " + GiftPackActivation.loadedSoundIds(getServer(), result.uuid(), active).size() + " tracks");
            }
            getLogger().warning("EXPERIMENTAL: gift items, placement, rewards and music playback are NOT implemented. Do not use on a live server.");
        } catch (Exception e) {
            getLogger().error("VoidGifts initialization failed; refusing to enable: " + e.getMessage());
            getServer().getPluginManager().disablePlugin(this);
        }
    }

    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!isEnabled() || loot == null) { sender.sendMessage("§cVoidGifts недоступен."); return true; }
        String sub = args.length == 0 ? "help" : args[0].toLowerCase(Locale.ROOT);
        if (sub.equals("list")) {
            sender.sendMessage("§eТипы подарков (экспериментальная версия):");
            types.forEach((id, name) -> sender.sendMessage("§7- §f" + id + " §8— " + name.replace('&', '§')));
            return true;
        }
        if (sub.equals("menu") || sub.equals("loot") || sub.equals("reload")) {
            if (!sender.hasPermission("voidgifts.admin")) { sender.sendMessage("§cНет прав."); return true; }
            if (sub.equals("reload")) {
                try {
                    Map<String,String> candidate = GiftTypes.load(getDataFolder().toPath().resolve("gifts.yml"));
                    // Verify all files first. Reloading does not alter the active pack.
                    new GiftLootStore(getDataFolder().toPath().resolve("loot-pnx.json"));
                    GiftMusicPack.Result pack = getConfig().getBoolean("auto-pack", true) ? GiftMusicPack.prepare(music, active, staging) : null;
                    // Reuse the same store so existing menu sessions cannot write stale snapshots.
                    loot.reload(); types = candidate;
                    sender.sendMessage("§aТипы и лут обновлены." + (pack != null && pack.changed() ? " §eИзменённый музыкальный пак активируется после полного перезапуска." : ""));
                } catch (Exception e) {
                    getLogger().error("Gift reload refused: " + e.getMessage());
                    sender.sendMessage("§cНе удалось загрузить данные подарков; проверьте лог.");
                }
                return true;
            }
            if (!(sender instanceof Player player)) { sender.sendMessage("§cМеню можно открыть только в игре."); return true; }
            if (!getConfig().getBoolean("experimental-enable-loot-menu", false)) {
                sender.sendMessage("§cЭкспериментальное меню отключено до проверки транзакций Bedrock."); return true;
            }
            menu.open(player); return true;
        }
        sender.sendMessage("§e/gift list, menu, reload. Выдача и открытие подарков ещё не реализованы.");
        return true;
    }
}
