package org.bukkit;
import java.util.List;
public class Bukkit { public static List<World> worlds; public static String message; public static List<World> getWorlds(){return worlds;} public static World getWorld(String n){return null;} public static int broadcastMessage(String m){message=m;return 0;} }
