package ru.voidpe.geyser.commands;

import java.util.*;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.Listener;
import org.bukkit.event.server.TabCompleteEvent;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.PluginManager;

/** Run against test Bukkit mocks, never packaged into the extension. */
public final class CompletionBridgeTest {
    static class P implements Player {
        String name; boolean visible=true; boolean admin=false; UUID id=UUID.randomUUID();
        P(String n) { name=n; }
        public boolean isOnline() { return true; } public String getName() { return name; }
        public UUID getUniqueId() { return id; } public boolean canSee(Player p) { return ((P)p).visible; }
        public boolean hasPermission(String s) { return admin && s.equals("voidclans.admin"); }
    }
    static class PM implements PluginManager {
        boolean cancelled; String buffer; int count;
        public Plugin getPlugin(String s) { return null; } public void registerEvents(Listener l, Plugin p) { }
        public void callEvent(Event event) { TabCompleteEvent tab=(TabCompleteEvent)event; count++; buffer=tab.getBuffer();
            tab.getCompletions().remove("secret"); tab.setCancelled(cancelled); }
    }
    public static void main(String[] args) {
        P a=new P("Alice"), b=new P("Bob"), hidden=new P("Hidden"); hidden.visible=false;
        Bukkit.online=Map.of("Alice",a,"Bob",b,"Hidden",hidden); PM pm=new PM(); Bukkit.plugins=pm;
        List<String> queries=new ArrayList<>();
        Bukkit.commands=(player,line)-> { queries.add(line); assert !line.startsWith("/") : line;
            if (line.equals("home ")) return player==a ? List.of("alice_home", "Bob:other") : List.of("bob_home");
            if (line.equals("warp ")) return List.of("spawn", "secret");
            if (line.equals("tpa ")) return List.of("Alice", "Bob", "Hidden", "offline", "@a");
            if (line.equals("clan ")) return List.of("help", "reload");
            return null; };
        assert BukkitBridge.complete(a,"home","home ").equals(List.of("alice_home"));
        assert BukkitBridge.complete(b,"home","home ").equals(List.of("bob_home"));
        assert BukkitBridge.complete(a,"warp","warp ").equals(List.of("spawn"));
        assert pm.buffer.equals("/warp ");
        assert BukkitBridge.complete(a,"tpa","tpa ").equals(List.of("Bob"));
        assert BukkitBridge.complete(a,"clan","clan ").equals(List.of("help"));
        a.admin=true; assert BukkitBridge.complete(a,"clan","clan ").equals(List.of("help","reload"));
        int count=pm.count; assert BukkitBridge.complete(a,"home","invalid ").isEmpty(); assert pm.count==count;
        pm.cancelled=true; assert BukkitBridge.complete(a,"warp","warp ").isEmpty();
        assert queries.get(0).equals("home ");
        System.out.println("CompletionBridgeTest: per-player homes, no-slash lookup, event filters, vanish, cancellation passed");
    }
}
