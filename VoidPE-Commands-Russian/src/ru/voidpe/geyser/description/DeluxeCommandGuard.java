package ru.voidpe.geyser.description;

import java.util.Locale;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.event.player.PlayerCommandSendEvent;
import org.bukkit.plugin.Plugin;

/** Hide the four DeluxeMenus management roots from non-administrators on Java and Bedrock. */
public final class DeluxeCommandGuard implements Listener {
    public static void install(Plugin owner) {
        Bukkit.getPluginManager().registerEvents(new DeluxeCommandGuard(), owner);
        owner.getLogger().info("VoidPE: корневые команды DeluxeMenus скрыты от обычных игроков.");
    }

    static boolean isManagementCommand(String label) {
        if (label == null || label.isEmpty()) return false;
        String name = label.toLowerCase(Locale.ROOT);
        if (name.charAt(0) == '/') name = name.substring(1);
        int space = 0;
        while (space < name.length() && !Character.isWhitespace(name.charAt(space))) space++;
        name = name.substring(0, space);
        int colon = name.indexOf(':');
        if (colon >= 0) {
            if (!name.substring(0, colon).equals("deluxemenus")) return false;
            name = name.substring(colon + 1);
        }
        return name.equals("deluxemenus") || name.equals("deluxemenu") || name.equals("dm") || name.equals("dmenu");
    }

    private static boolean allowed(Player player) {
        return player.isOp() || player.hasPermission("deluxemenus.admin")
                || (player.isPermissionSet("voidpe.deluxemenus.bypass")
                    && player.hasPermission("voidpe.deluxemenus.bypass"));
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onSend(PlayerCommandSendEvent event) {
        if (!allowed(event.getPlayer())) event.getCommands().removeIf(DeluxeCommandGuard::isManagementCommand);
    }

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onCommand(PlayerCommandPreprocessEvent event) {
        if (!allowed(event.getPlayer()) && isManagementCommand(event.getMessage())) {
            event.setCancelled(true);
            event.getPlayer().sendMessage("§cНеизвестная команда. Используйте /help.");
        }
    }
}
