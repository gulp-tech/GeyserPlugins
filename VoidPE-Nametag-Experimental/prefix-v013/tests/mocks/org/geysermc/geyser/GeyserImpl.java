package org.geysermc.geyser;
import java.util.*; import org.geysermc.geyser.session.GeyserSession;
public class GeyserImpl {
 private static final GeyserImpl singleton=new GeyserImpl(); public final Map<UUID,GeyserSession> sessions=new HashMap<>();
 public static GeyserImpl getInstance(){return singleton;} public GeyserSession connectionByUuid(UUID id){return sessions.get(id);}
}
