package org.bukkit.event.player;
import org.bukkit.entity.Player;
import java.util.Collection;
public class PlayerCommandSendEvent {
    private final Player player; private final Collection<String> commands;
    public PlayerCommandSendEvent(Player player, Collection<String> commands) { this.player = player; this.commands = commands; }
    public Player getPlayer() { return player; }
    public Collection<String> getCommands() { return commands; }
}
