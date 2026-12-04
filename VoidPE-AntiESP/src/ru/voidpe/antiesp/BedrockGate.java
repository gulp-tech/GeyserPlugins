/* VoidPE Bedrock-only adaptation of RaycastedAntiESP, AGPL-3.0-only. */
package ru.voidpe.antiesp;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicBoolean;
import org.geysermc.floodgate.api.FloodgateApi;
import games.cubi.raycastedantiesp.core.players.PlayerRegistry;

public final class BedrockGate {
    private static final AtomicBoolean apiWarning = new AtomicBoolean(), stateWarning = new AtomicBoolean(), bedrockLogged = new AtomicBoolean();
    private BedrockGate() {}
    /** Called on packet thread, before RaycastedAntiESP touches packets. */
    public static boolean packet(UUID player) {
        if (player == null) return false;
        try {
            boolean bedrock = FloodgateApi.getInstance().isFloodgatePlayer(player);
            if (bedrock && bedrockLogged.compareAndSet(false,true)) System.out.println("[VoidPE AntiESP] Floodgate Bedrock session detected; verify visibility on a test server.");
            return bedrock;
        } catch (RuntimeException | LinkageError e) { warn(apiWarning, "Floodgate unavailable; protection skipped: " + e); return false; }
    }
    /** Skip the upstream missing-state kick if the state is absent at handler entry. */
    public static boolean loaded(UUID player) {
        if (!packet(player)) return false;
        if (PlayerRegistry.getInstance().getPlayerData(player) == null) {
            warn(stateWarning, "Bedrock packet state missing; protection skipped for this session; reconnect and report this warning.");
            return false;
        }
        return true;
    }
    private static void warn(AtomicBoolean flag, String message) {
        if (flag.compareAndSet(false,true)) System.err.println("[VoidPE AntiESP] " + message);
    }
}
