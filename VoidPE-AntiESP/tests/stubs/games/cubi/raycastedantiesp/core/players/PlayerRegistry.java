package games.cubi.raycastedantiesp.core.players;
import java.util.UUID;
public class PlayerRegistry {
 public static boolean registered;
 private static final PlayerRegistry INSTANCE=new PlayerRegistry();
 public static PlayerRegistry getInstance(){return INSTANCE;}
 public PlayerData getPlayerData(UUID id){return registered ? new PlayerData() : null;}
}
