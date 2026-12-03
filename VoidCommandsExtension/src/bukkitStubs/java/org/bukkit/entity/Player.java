package org.bukkit.entity;
import org.bukkit.command.CommandSender;
import java.util.UUID;
public interface Player extends CommandSender {
    boolean isOnline();
    boolean canSee(Player player);
    boolean hasPermission(String permission);
    String getName();
    UUID getUniqueId();
}
