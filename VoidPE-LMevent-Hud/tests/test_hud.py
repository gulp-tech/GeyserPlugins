#!/usr/bin/env python3
"""Run the plugin against mocked Bukkit/LMevent/Floodgate on a JVM (not a server)."""
import os,subprocess,tempfile
from pathlib import Path
root=Path(__file__).resolve().parents[1]
java=os.environ['JAVA'];ecj=os.environ['ECJ']
sources={
'org/bukkit/World.java':'''package org.bukkit; public class World {}''',
'org/bukkit/Location.java':'''package org.bukkit; public class Location { private final int x,y,z; public Location(int x,int y,int z){this.x=x;this.y=y;this.z=z;} public World getWorld(){return new World();} public int getBlockX(){return x;} public int getBlockY(){return y;} public int getBlockZ(){return z;} }''',
'org/bukkit/entity/Player.java':'''package org.bukkit.entity; public class Player {private final java.util.UUID id;public Player(java.util.UUID id){this.id=id;}public java.util.UUID getUniqueId(){return id;}}''',
'org/bukkit/boss/BarColor.java':'''package org.bukkit.boss;public enum BarColor {WHITE}''',
'org/bukkit/boss/BarStyle.java':'''package org.bukkit.boss;public enum BarStyle {SOLID}''',
'org/bukkit/boss/BossBar.java':'''package org.bukkit.boss;import org.bukkit.entity.Player;import java.util.*;public class BossBar{public boolean visible;public String title;public List<Player> players=new ArrayList<>();public void setVisible(boolean b){visible=b;}public void removeAll(){players.clear();}public String getTitle(){return title;}public void setTitle(String s){title=s;}public List<Player> getPlayers(){return players;}public void addPlayer(Player p){players.add(p);}public void removePlayer(Player p){players.remove(p);}}''',
'org/bukkit/plugin/Plugin.java':'''package org.bukkit.plugin;public interface Plugin{}''',
'org/bukkit/plugin/PluginManager.java':'''package org.bukkit.plugin; public class PluginManager {public Plugin getPlugin(String s){return new Plugin(){};}public void disablePlugin(Plugin p){}}''',
'org/bukkit/plugin/java/JavaPlugin.java':'''package org.bukkit.plugin.java;public class JavaPlugin implements org.bukkit.plugin.Plugin { public void onEnable(){} public void onDisable(){} public java.util.logging.Logger getLogger(){return java.util.logging.Logger.getAnonymousLogger();}}''',
'org/bukkit/scheduler/BukkitTask.java':'''package org.bukkit.scheduler;public class BukkitTask{public void cancel(){}}''',
'org/bukkit/scheduler/BukkitScheduler.java':'''package org.bukkit.scheduler;public class BukkitScheduler{public BukkitTask runTaskTimer(org.bukkit.plugin.Plugin p,Runnable r,long a,long b){return new BukkitTask();}}''',
'org/bukkit/Bukkit.java':'''package org.bukkit;import org.bukkit.boss.*;import org.bukkit.entity.Player;import java.util.*;import org.bukkit.plugin.PluginManager;import org.bukkit.scheduler.BukkitScheduler;public class Bukkit{public static BossBar bar;public static List<Player> players=new ArrayList<>();public static PluginManager getPluginManager(){return new PluginManager();}public static BossBar createBossBar(String s,BarColor a,BarStyle b){bar=new BossBar();bar.title=s;return bar;}public static BukkitScheduler getScheduler(){return new BukkitScheduler();}public static Collection<? extends Player> getOnlinePlayers(){return players;}}''',
'org/bukkit/configuration/file/FileConfiguration.java':'''package org.bukkit.configuration.file;public class FileConfiguration{public String getString(String k,String d){return k.equals("events.mistic.prefix")?"&dМистический сундук":d;}}''',
'org/geysermc/floodgate/api/FloodgateApi.java':'''package org.geysermc.floodgate.api;import java.util.*;public class FloodgateApi{private static final FloodgateApi I=new FloodgateApi();public static Set<UUID> ids=new HashSet<>();public static FloodgateApi getInstance(){return I;}public boolean isFloodgatePlayer(UUID id){return ids.contains(id);}}''',
'ru/musd348/lmevent/Utils.java':'''package ru.musd348.lmevent;public class Utils{public static String color(String s){return s.replace('&','§');}}''',
'ru/musd348/lmevent/managers/EventManager.java':'''package ru.musd348.lmevent.managers;import org.bukkit.Location;import java.util.*;public class EventManager{public Map<Location,String> activeEvents=new HashMap<>();}''',
'ru/musd348/lmevent/managers/ShardVolcanoService.java':'''package ru.musd348.lmevent.managers;import java.util.*;import org.bukkit.Location;public class ShardVolcanoService{private Map<String,Location> volcanoCenters=new HashMap<>();private Set<String> active=new HashSet<>();public Set<String> getActiveVolcanoes(){return active;}public void add(String id,Location l){volcanoCenters.put(id,l);active.add(id);}public void clear(){active.clear();}}''',
'ru/musd348/lmevent/managers/PvpChestManager.java':'''package ru.musd348.lmevent.managers;import java.util.*;import org.bukkit.Location;public class PvpChestManager{private Map<Integer,Location> chestLocById=new HashMap<>();private Map<Integer,Boolean> chestOpen=new HashMap<>();private Map<Integer,String> tierById=new HashMap<>();public void add(int id,Location l,boolean open){chestLocById.put(id,l);chestOpen.put(id,open);tierById.put(id,"deadly");}public void clear(){chestOpen.clear();}}''',
'ru/musd348/lmevent/LMevent.java':'''package ru.musd348.lmevent;import ru.musd348.lmevent.managers.*;import org.bukkit.configuration.file.FileConfiguration;public class LMevent{private static final LMevent I=new LMevent();public EventManager events=new EventManager();public ShardVolcanoService volcano=new ShardVolcanoService();public PvpChestManager pvp=new PvpChestManager();public static LMevent getInstance(){return I;}public boolean isEnabled(){return true;}public EventManager getEventManager(){return events;}public ShardVolcanoService getShardVolcanoService(){return volcano;}public PvpChestManager getPvpChestManager(){return pvp;}public FileConfiguration getConfig(){return new FileConfiguration();}}''',
'Test.java':'''import ru.voidpe.eventhud.VoidEventHud;import ru.musd348.lmevent.LMevent;import org.bukkit.*;import org.bukkit.entity.Player;import org.geysermc.floodgate.api.FloodgateApi;import java.util.*;import java.lang.reflect.*;public class Test{
 static void ok(boolean b,String s){if(!b)throw new AssertionError(s);}static void tick(VoidEventHud p)throws Exception{Method m=VoidEventHud.class.getDeclaredMethod("update");m.setAccessible(true);m.invoke(p);}
 public static void main(String[] args)throws Exception{
  VoidEventHud h=new VoidEventHud();h.onEnable();LMevent l=LMevent.getInstance();Player bedrock=new Player(UUID.randomUUID()),javaPlayer=new Player(UUID.randomUUID());Bukkit.players.add(bedrock);Bukkit.players.add(javaPlayer);FloodgateApi.ids.add(bedrock.getUniqueId());tick(h);ok(!Bukkit.bar.visible && Bukkit.bar.players.isEmpty(),"no event");
  Location loc=new Location(-57,69,25);l.events.activeEvents.put(loc,"mistic");tick(h);ok(Bukkit.bar.visible,"visible");ok(Bukkit.bar.title.equals("[VPEVENT]§dМистический сундук\\n§fКоординаты: §e-57 69 25"),"name coordinates");ok(Bukkit.bar.players.size()==1 && Bukkit.bar.players.get(0)==bedrock,"bedrock only");
  l.events.activeEvents.clear();tick(h);ok(!Bukkit.bar.visible && Bukkit.bar.players.isEmpty(),"event stopped");
  l.volcano.add("main",new Location(100,80,100));tick(h);ok(Bukkit.bar.title.contains("Вулкан")&&Bukkit.bar.title.contains("100 80 100"),"volcano");
  l.pvp.add(2,new Location(1,2,3),false);for(int i=0;i<7;i++)tick(h);ok(Bukkit.bar.title.contains("Вулкан"),"closed pvp omitted");
  l.pvp.add(2,new Location(1,2,3),true);boolean sawPvp=false,sawVolcano=false;for(int i=0;i<12;i++){tick(h);sawPvp|=Bukkit.bar.title.contains("PvP-сундук");sawVolcano|=Bukkit.bar.title.contains("Вулкан");}ok(sawPvp&&sawVolcano,"event rotation");
  Bukkit.players.remove(bedrock);tick(h);ok(Bukkit.bar.players.isEmpty(),"quit");h.onDisable();ok(!Bukkit.bar.visible,"disable");System.out.println("OK: mock JVM event lifecycle, coordinates, color, volcano, PvP, rotation, floodgate filter");}}
'''
}
with tempfile.TemporaryDirectory() as t:
 t=Path(t);files=[]
 for name,content in sources.items():
  p=t/'src'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content,encoding='utf8');files.append(str(p))
 out=t/'classes';out.mkdir()
 subprocess.run([java,'-cp',ecj,'org.eclipse.jdt.internal.compiler.batch.Main','-17','-proc:none','-encoding','UTF-8','-d',str(out),*files,str(root/'src/ru/voidpe/eventhud/VoidEventHud.java')],check=True)
 subprocess.run([java,'-Xverify:all','-cp',str(out),'Test'],check=True)
