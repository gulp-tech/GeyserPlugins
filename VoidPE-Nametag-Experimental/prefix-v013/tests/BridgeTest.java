package ru.voidpe.nametag;
import java.util.*;
import org.bukkit.*; import org.bukkit.entity.Player; import org.bukkit.plugin.*; import org.bukkit.scheduler.*;
import org.geysermc.geyser.*; import org.geysermc.geyser.session.GeyserSession; import org.geysermc.geyser.entity.type.player.PlayerEntity;
import org.cloudburstmc.protocol.bedrock.packet.SetEntityDataPacket; import org.cloudburstmc.protocol.bedrock.data.entity.EntityDataTypes;
import org.geysermc.api.util.BedrockPlatform; import org.geysermc.geyser.session.auth.BedrockClientData;
import net.luckperms.api.*; import net.luckperms.api.model.user.*; import net.luckperms.api.model.group.*;
public class BridgeTest {
 static class MockPlugin implements Plugin {boolean enabled=true;public boolean isEnabled(){return enabled;}}
 static class MockTask implements BukkitTask {public boolean cancelled;public void cancel(){cancelled=true;}}
 static class P implements Player {
  UUID uuid=UUID.randomUUID(); World world; double x; int id; boolean see=true; String display;
  P(World w,double x,int id){world=w;this.x=x;this.id=id;this.display="user"+id;}
  public UUID getUniqueId(){return uuid;} public int getEntityId(){return id;} public String getName(){return "user"+id;} public String getDisplayName(){return display;} public double getHealth(){return 20;} public int getPing(){return 10;}
  public Location getLocation(){return new Location(world,x,0,0);} public boolean canSee(Player p){return see;}
 }
 static String last(GeyserSession s){return ((SetEntityDataPacket)s.sent.get(s.sent.size()-1)).getMetadata().get(EntityDataTypes.NAME).toString();}
 static void check(boolean b,String msg){if(!b)throw new AssertionError(msg);}
 static PlayerEntity entity(int id,long eid){PlayerEntity e=new PlayerEntity();e.javaId=id;e.bedrockId=eid;return e;}
 public static void main(String[] args)throws Exception {
  MockPlugin main=new MockPlugin(), nick=new MockPlugin(); Bukkit.manager=name->name.equals("VoidNick")?nick:main; MockTask task=new MockTask();
  Bukkit.scheduler=(p,r,d,i)->task;
  final String[] prefix={null};
  LuckPermsProvider.instance=new LuckPerms(){public UserManager getUserManager(){return id->new User(){public String getPrimaryGroup(){return "knyaz";}public net.luckperms.api.cacheddata.CachedDataManager getCachedData(){return ()->()->prefix[0];}};}public GroupManager getGroupManager(){return id->null;}};
  World w=new World(){}; P viewer=new P(w,0,1), target=new P(w,5,2), distant=new P(w,11,3);
  target.display="§bNewNick"; Bukkit.players=Arrays.asList(viewer,target,distant);
  GeyserSession s=new GeyserSession(), s2=new GeyserSession();GeyserImpl.getInstance().sessions.put(viewer.uuid,s);GeyserImpl.getInstance().sessions.put(distant.uuid,s2);
  s.cache.players.put(target.uuid,entity(2,50));s2.cache.players.put(target.uuid,entity(2,51));
  Bridge bridge=new Bridge(new NametagExtension());bridge.update();
  check(last(s).contains("20 ❤") && last(s).contains("Князь") && last(s).contains("NewNick"),"near and VoidNick");
  check(last(s).contains("Java"),"non Bedrock player detected via Floodgate");
  GeyserSession targetSession=new GeyserSession();targetSession.device=BedrockPlatform.IOS;targetSession.clientData=new BedrockClientData();targetSession.clientData.model="iPhone16,2";
  GeyserImpl.getInstance().sessions.put(target.uuid,targetSession);bridge.update();check(last(s).contains("iPhone"),"target iPhone, not observer device");
  targetSession.device=BedrockPlatform.GOOGLE;bridge.update();check(last(s).contains("Android"),"target platform update");
  GeyserImpl.getInstance().sessions.remove(target.uuid);bridge.update();check(last(s).contains("Java"),"Java fallback after session removal");
  check(!last(s2).contains("❤") && last(s2).contains("NewNick"),"independent far viewer");
  target.display="§aOtherNick";bridge.update();check(last(s).contains("OtherNick") && last(s2).contains("OtherNick"),"nickname changed");
  nick.enabled=false;bridge.update();check(last(s).contains("user2") && !last(s).contains("OtherNick"),"fallback without VoidNick");
  nick.enabled=true;target.display="§c";bridge.update();check(last(s).contains("user2"),"empty display fallback");
  prefix[0]="&f\ue301&r ";for(int i=0;i<41;i++)bridge.update();
  check(last(s).startsWith("§f\ue301§r§r\n§b") && !last(s).contains("»"),"LuckPerms graphic prefix shown and refreshed");
  check(last(s).contains("20 ❤") && last(s).contains("Java") && last(s2).contains("\ue301"),"other fields and two observers with graphic prefix");
  prefix[0]=null;for(int i=0;i<41;i++)bridge.update();check(last(s).contains("Князь"),"fallback after prefix removal");
  target.x=5.01;bridge.update();check(!last(s).contains("❤"),"far boundary");
  viewer.see=false;bridge.update();check(last(s).equals(""),"hidden");
  target.world=new World(){};int n=s.sent.size();bridge.update();check(n==s.sent.size(),"cross-world");
  bridge.close();check(task.cancelled,"task");bridge.update();check(n==s.sent.size(),"after shutdown");
  System.out.println("Bridge: two viewer distances, VoidNick, fallback, worlds, visibility, shutdown passed");
 }
}
