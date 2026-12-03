package ru.voidpe.boar;

import ac.boar.anticheat.BoarLogger;
import ac.boar.anticheat.check.api.BaseCheck;
import ac.boar.anticheat.check.api.Check;
import ac.boar.anticheat.check.impl.badpackets.BadPacketA;
import ac.boar.anticheat.check.impl.reach.Reach;
import ac.boar.anticheat.check.impl.timer.Timer;
import ac.boar.anticheat.check.impl.velocity.Velocity;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.violation.Violation;
import ac.boar.anticheat.violation.ViolationListener;
import ac.boar.api.anticheat.model.NetworkSession;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.LongSupplier;
import org.cloudburstmc.protocol.bedrock.data.GameType;

/** Only Boar violations for explicit check families can trigger this separate policy. */
public final class KickListener implements ViolationListener {
    @FunctionalInterface public interface Scheduler { void schedule(NetworkSession session, Runnable task); }
    private final KickSettings settings;
    private final BoarLogger logger;
    private final Scheduler scheduler;
    private final LongSupplier clock;
    private volatile boolean active = true;
    // Values never reference their key; discarded sessions may be collected.
    private final Map<BoarPlayer, KickWindow> windows = new WeakHashMap<>();

    public KickListener(KickSettings settings, BoarLogger logger, Scheduler scheduler, LongSupplier clock) {
        this.settings = settings; this.logger = logger; this.scheduler = scheduler; this.clock = clock;
    }
    private static String family(Check check) {
        Class<?> origin = check.origin();
        if (origin == Reach.class && "Reach".equals(check.name())) return "Reach";
        if (origin == Timer.class && "Timer".equals(check.name())) return "Timer";
        if (origin == Velocity.class && "Velocity".equals(check.name())) return "Velocity";
        // Boar's Prediction owns a synthetic BaseCheck called MovementCorrection.
        if (origin == BaseCheck.class && "MovementCorrection".equals(check.name()) && check.type().isEmpty()) return "MovementCorrection";
        return null;
    }
    public void disable() { active = false; }
    private static boolean eligibleGameMode(BoarPlayer player) {
        return player.gameType != null && player.gameType != GameType.CREATIVE && player.gameType != GameType.SPECTATOR;
    }
    private boolean exempt(NetworkSession session) {
        try { return session.hasPermission("boar.exempt"); }
        catch (Exception ex) {
            logger.error("[VoidPE kick] Permission check failed; skip kick", ex);
            return true;
        }
    }
    @Override public void onViolation(Violation violation) {
        if (!active || !settings.enabled() || violation == null || violation.player() == null || violation.check() == null) return;
        BoarPlayer player = violation.player();
        NetworkSession session = player.getSession();
        if (session == null || session.isClosed() || exempt(session)) return;
        // Creative/spectator and unknown gamemode must not be punished by this policy.
        if (!eligibleGameMode(player)) return;
        Check check = violation.check();
        boolean invalidPacket = check.origin() == BadPacketA.class && "Bad Packet".equals(check.name())
                && "A".equals(check.type()) && violation.verbose() != null && violation.verbose().startsWith("pos=");
        String family = invalidPacket ? "Invalid movement packet" : family(check);
        if (family == null) return; // inventory/debug and unrelated integrations cannot trigger kicks
        boolean kick;
        synchronized (windows) {
            kick = windows.computeIfAbsent(player, ignored -> new KickWindow()).record(family, clock.getAsLong(), settings, invalidPacket);
        }
        if (!kick) return;
        try {
            scheduler.schedule(session, () -> {
                // Re-check state/permission on the session event loop, then disconnect only this session.
                if (!active || session.isClosed() || !eligibleGameMode(player) || exempt(session)) return;
                logger.warn("[VoidPE kick] " + session.name() + " kicked: " + family
                        + (invalidPacket ? " (non-finite movement packet)" : " (" + settings.threshold() + " flags within " + settings.windowSeconds() + "s)"));
                session.disconnect("VoidAC: " + (invalidPacket ? "Некорректные данные движения" : "Повторяющиеся подозрительные действия (" + family + ")"));
            });
        } catch (Exception ex) {
            logger.error("[VoidPE kick] Failed to schedule kick", ex);
        }
    }
}
