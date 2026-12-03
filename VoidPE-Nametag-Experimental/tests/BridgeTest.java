package ru.voidpe.nametag;
import java.util.*;
import org.bukkit.*; import org.bukkit.entity.Player; import org.bukkit.plugin.*; import org.bukkit.scheduler.*;
import org.geysermc.geyser.*; import org.geysermc.geyser.session.GeyserSession; import org.geysermc.geyser.entity.type.player.PlayerEntity;
import org.cloudburstmc.protocol.bedrock.packet.SetEntityDataPacket; import org.cloudburstmc.protocol.bedrock.data.entity.EntityDataTypes;
import net.luckperms.api.*; import net.luckperms.api.model.user.*; import net.luckperms.api.model.group.*;
public class BridgeTest {
 static class MockPlugin implements Plugin {public boolean isEnabled(){return true;}}
 static class MockTask implements BukkitTask {public boolean cancelled;public void cancel(){cancelled=true;}}
 static class P implements Player {
  UUID uuid=UUID.randomUUID(); World world; double x; int id; boolean see=true;
  P(World w,double x,int id){world=w;this.x=x;this.id=id;}
  public UUID getUniqueId(){return uuid;} public int getEntityId(){return id;} public String getName(){return "user"+id;} public double getHealth(){return 20;} public int getPing(){return 10;}
  public Location getLocation(){return new Location(world,x,0,0);} public boolean canSee(Player p){return see;}
 }
 static String last(GeyserSession s){return ((SetEntityDataPacket)s.sent.get(s.sent.size()-1)).getMetadata().get(EntityDataTypes.NAME).toString();}
 public static void main(String[] args)throws Exception {
  MockPlugin plugin=new MockPlugin(); Bukkit.manager=name->plugin; MockTask task=new MockTask();
  Bukkit.scheduler=(p,r,d,i)->task;
  LuckPermsProvider.instance=new LuckPerms(){public UserManager getUserManager(){return id->()->"knyaz";}public GroupManager getGroupManager(){return id->null;}};
  World w=new World(){}; P viewer=new P(w,0,1), target=new P(w,5,2);Bukkit.players=Arrays.asList(viewer,target);
  GeyserSession s=new GeyserSession();GeyserImpl.getInstance().sessions.put(viewer.uuid,s);
  PlayerEntity entity=new PlayerEntity(); entity.javaId=2;entity.bedrockId=50;s.cache.players.put(target.uuid,entity);
  Bridge bridge=new Bridge(new NametagExtension());bridge.update();
  if(!last(s).contains("20 ❤") || !last(s).contains("Князь"))throw new AssertionError("near");
  target.x=5.01;bridge.update(); if(last(s).contains("❤"))throw new AssertionError("far");
  viewer.see=false;bridge.update(); if(!last(s).equals(""))throw new AssertionError("hidden");
  target.world=new World(){};int n=s.sent.size();bridge.update();if(n!=s.sent.size())throw new AssertionError("cross-world");
  bridge.close();if(!task.cancelled)throw new AssertionError("task");bridge.update();if(n!=s.sent.size())throw new AssertionError("after shutdown");
  System.out.println("Bridge: Bukkit snapshots, near/far, viewer visibility, worlds and task shutdown passed");
 }
}
