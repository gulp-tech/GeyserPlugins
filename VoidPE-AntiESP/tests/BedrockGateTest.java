import java.util.UUID;
import ru.voidpe.antiesp.BedrockGate;
import org.geysermc.floodgate.api.FloodgateApi;
import games.cubi.raycastedantiesp.core.players.PlayerRegistry;
public class BedrockGateTest {
 static void ok(boolean value){if(!value)throw new AssertionError();}
 public static void main(String[] args){
  UUID id=UUID.randomUUID();ok(!BedrockGate.packet(null));ok(!BedrockGate.packet(id));ok(!BedrockGate.loaded(id));
  FloodgateApi.State.bedrock=true;ok(BedrockGate.packet(id));ok(!BedrockGate.loaded(id));PlayerRegistry.registered=true;ok(BedrockGate.loaded(id));
  FloodgateApi.State.fail=true;ok(!BedrockGate.packet(id));ok(!BedrockGate.loaded(id));
  System.out.println("Gate: Java, unknown, Bedrock, unregistered and Floodgate failure verified with test stubs");
 }
}
