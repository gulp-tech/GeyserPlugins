/* Real upstream entity-view/transition classes; no real PacketEvents or Bedrock connection. */
import java.util.*;
import games.cubi.raycastedantiesp.core.view.EntityViewTransition;
import games.cubi.raycastedantiesp.packetevents.tracked.PacketEventsEntity;
import games.cubi.raycastedantiesp.packetevents.view.PacketEventsEntityView;

public final class EntityTransitionRegressionTest {
 static void check(boolean ok,String m){if(!ok)throw new AssertionError(m);}
 public static void main(String[] args){
  UUID world=UUID.randomUUID(); UUID id=UUID.randomUUID();
  PacketEventsEntityView view=PacketEventsEntityView.createPlayerView(()->2);
  PacketEventsEntity entity=new PacketEventsEntity(null,10,64,0,42,id,false,1,true);
  view.insertEntity(world,entity);
  List<EntityViewTransition.Type> types=new ArrayList<>();
  view.setVisibility(entity,false,1,2);view.flushPendingTransitions();
  view.drainTransitions((type,e,epoch)->{check(e==entity&&epoch==2,"hide context");types.add(type);});
  check(types.equals(List.of(EntityViewTransition.Type.HIDE)),"hide transition "+types);
  types.clear(); view.setVisibility(entity,true,2,2);view.flushPendingTransitions();
  view.drainTransitions((type,e,epoch)->{check(e==entity&&epoch==2,"show context");types.add(type);});
  check(types.equals(List.of(EntityViewTransition.Type.SHOW)),"show transition "+types);
  check(entity.visible(),"visible flag");
  System.out.println("PASS: real player view HIDE then SHOW transitions");
 }
}
