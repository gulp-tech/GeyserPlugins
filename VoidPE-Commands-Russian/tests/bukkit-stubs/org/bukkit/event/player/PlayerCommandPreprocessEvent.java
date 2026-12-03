package org.bukkit.event.player;
import org.bukkit.entity.Player;
public class PlayerCommandPreprocessEvent {
    private final Player player; private final String message; private boolean cancelled;
    public PlayerCommandPreprocessEvent(Player player, String message) { this.player = player; this.message = message; }
    public Player getPlayer() { return player; }
    public String getMessage() { return message; }
    public boolean isCancelled() { return cancelled; }
    public void setCancelled(boolean state) { cancelled = state; }
}
