package ru.voidpe.nametag;
import java.util.*;
import org.geysermc.geyser.session.GeyserSession;
import org.geysermc.geyser.entity.type.player.PlayerEntity;
import org.cloudburstmc.protocol.bedrock.packet.SetEntityDataPacket;
import org.cloudburstmc.protocol.bedrock.data.entity.EntityDataTypes;
public class ViewerTest {
 static void check(boolean value,String msg){if(!value)throw new AssertionError(msg);}
 static String sent(GeyserSession s){return ((SetEntityDataPacket)s.sent.get(s.sent.size()-1)).getMetadata().get(EntityDataTypes.NAME).toString();}
 public static void main(String[] args) {
  GeyserSession s=new GeyserSession(); Viewer v=new Viewer(s); UUID uuid=UUID.randomUUID(); PlayerEntity e=new PlayerEntity();
  e.javaId=8; e.bedrockId=12; s.cache.players.put(uuid,e);
  Bridge.Target target=new Bridge.Target(uuid,8,"zbhka",new RankLookup.Rank("Князь",false),24,"Windows",33,null);
  v.apply(s,List.of(new Bridge.View(target,true,25))); check(sent(s).contains("24 ❤"),"near");
  check(((SetEntityDataPacket)s.sent.get(0)).getMetadata().get(EntityDataTypes.SCORE).equals(""),"old objective cleared");
  v.apply(s,List.of(new Bridge.View(target,true,25))); check(s.sent.size()==1,"unchanged sent twice");
  v.apply(s,List.of(new Bridge.View(target,true,26))); check(!sent(s).contains("❤") && !sent(s).contains("Windows"),"far");
  v.apply(s,List.of(new Bridge.View(target,false,1)));check(sent(s).equals(""),"vanish");
  e.name=""; v.apply(s,List.of(new Bridge.View(target,true,1)));check(sent(s).equals(""),"scoreboard hidden");
  e.name="name"; e.invisible=true; v.apply(s,List.of(new Bridge.View(target,true,1)));check(sent(s).equals(""),"invisible");
  e.invisible=false;v.apply(s,List.of(new Bridge.View(target,true,1)));check(sent(s).contains("24 ❤"),"visible again");
  int n=s.sent.size(); e.javaId=9; v.apply(s,List.of(new Bridge.View(target,true,1)));check(s.sent.size()==n,"wrong entity id");
  e.javaId=8;e.valid=false;v.apply(s,List.of(new Bridge.View(target,true,1)));check(s.sent.size()==n,"unspawned entity");
  e.valid=true;e.bedrockId=99;v.apply(s,List.of(new Bridge.View(target,true,1)));check(((SetEntityDataPacket)s.sent.get(s.sent.size()-1)).getRuntimeEntityId()==99,"respawn");
  System.out.println("Viewer: distance, no redundant packets, vanish/invisibility/team visibility, NPC id, despawn and respawn passed");
 }
}
