package org.bukkit.event.server;
import java.util.List;
import org.bukkit.command.CommandSender;
import org.bukkit.event.Event;
public class TabCompleteEvent extends Event {
    public TabCompleteEvent(CommandSender sender, String buffer, List<String> completions) { throw new UnsupportedOperationException(); }
    public boolean isCancelled() { throw new UnsupportedOperationException(); }
    public List<String> getCompletions() { throw new UnsupportedOperationException(); }
}
