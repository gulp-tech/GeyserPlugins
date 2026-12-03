package org.bukkit.event.server;
import java.util.ArrayList; import java.util.List; import org.bukkit.command.CommandSender; import org.bukkit.event.Event;
public class TabCompleteEvent extends Event {
 private final CommandSender sender; private final String buffer; private final List<String> values; private boolean cancelled;
 public TabCompleteEvent(CommandSender sender,String buffer,List<String> values) {this.sender=sender;this.buffer=buffer;this.values=new ArrayList<>(values);}
 public boolean isCancelled(){return cancelled;} public void setCancelled(boolean value){cancelled=value;}
 public List<String> getCompletions(){return values;} public String getBuffer(){return buffer;} public CommandSender getSender(){return sender;}
}
