package org.geysermc.floodgate.api;
import java.util.UUID;
public interface FloodgateApi {
 class State { public static boolean bedrock, fail; }
 static FloodgateApi getInstance(){if(State.fail)throw new IllegalStateException("test");return uuid -> State.bedrock;}
 boolean isFloodgatePlayer(UUID uuid);
}
