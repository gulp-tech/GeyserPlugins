package org.geysermc.floodgate.api;
import java.util.*;
import org.geysermc.floodgate.api.player.FloodgatePlayer;
public interface FloodgateApi {
    Map<UUID,FloodgatePlayer> players=new HashMap<>();
    static FloodgateApi getInstance(){return new FloodgateApi(){
        public boolean isFloodgatePlayer(UUID id){return players.containsKey(id);}
        public FloodgatePlayer getPlayer(UUID id){return players.get(id);}
    };}
    boolean isFloodgatePlayer(UUID id);
    FloodgatePlayer getPlayer(UUID id);
}
