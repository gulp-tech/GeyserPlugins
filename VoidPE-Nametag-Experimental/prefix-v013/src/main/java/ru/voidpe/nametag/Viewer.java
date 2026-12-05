package ru.voidpe.nametag;

import java.util.*;
import java.util.concurrent.atomic.AtomicBoolean;
import org.cloudburstmc.protocol.bedrock.data.entity.EntityDataTypes;
import org.cloudburstmc.protocol.bedrock.data.entity.EntityFlag;
import org.cloudburstmc.protocol.bedrock.packet.SetEntityDataPacket;
import org.geysermc.geyser.entity.type.player.PlayerEntity;
import org.geysermc.geyser.session.GeyserSession;

/** Confined to the Geyser viewer event loop. Never creates entities or changes server scoreboards. */
final class Viewer {
    final GeyserSession session;
    final AtomicBoolean pending=new AtomicBoolean();
    private final Map<UUID, State> last=new HashMap<>();
    Viewer(GeyserSession session) { this.session=session; }
    record State(long id,String originalName,String sent) {}
    void apply(GeyserSession session,List<Bridge.View> views) {
        Set<UUID> present=new HashSet<>();
        for(Bridge.View v:views) {
            Bridge.Target t=v.target();
            PlayerEntity entity=session.getEntityCache().getPlayerEntity(t.id());
            // Player-list entities and NPCs must not acquire another player's tag.
            if(entity==null || !entity.isValid() || entity.getEntityId()!=t.javaId()) continue;
            present.add(t.id());
            String original=entity.getNametag();
            boolean visible=v.visible() && original!=null && !original.isEmpty() && !entity.getFlag(EntityFlag.INVISIBLE);
            String name=visible?DisplayPolicy.format(t.rank().value(),t.rank().prefix(),t.name(),t.health(),t.platform(),t.ping(),DisplayPolicy.near(v.distanceSquared())):"";
            State state=new State(entity.geyserId(),original,name);
            if(state.equals(last.get(t.id()))) continue;
            SetEntityDataPacket packet=new SetEntityDataPacket();
            packet.setRuntimeEntityId(entity.geyserId());
            packet.getMetadata().put(EntityDataTypes.NAME,name);
            packet.getMetadata().put(EntityDataTypes.SCORE,"");
            session.sendUpstreamPacket(packet);
            last.put(t.id(),state);
        }
        last.keySet().retainAll(present);
    }
}
