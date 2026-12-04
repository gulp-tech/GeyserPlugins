package ru.voidpe.boarkick;

import ac.boar.anticheat.Boar;
import ac.boar.anticheat.check.api.Check;
import ac.boar.anticheat.check.api.BaseCheck;
import ac.boar.anticheat.check.impl.badpackets.BadPacketA;
import ac.boar.anticheat.check.impl.badpackets.BadPacketB;
import ac.boar.anticheat.check.impl.reach.Reach;
import ac.boar.anticheat.check.impl.timer.Timer;
import ac.boar.anticheat.check.impl.velocity.Velocity;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.violation.Violation;
import ac.boar.anticheat.violation.ViolationListener;
import ac.boar.geyser.model.GeyserNetworkSession;
import ac.boar.api.anticheat.model.NetworkSession;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.LongSupplier;
import org.cloudburstmc.protocol.bedrock.data.GameType;

/** Receives Boar flags only. Does not alter any check, packet, configuration or mitigation. */
public final class KickListener implements ViolationListener {
    private final Map<BoarPlayer, KickWindow> players = new WeakHashMap<>();
    @FunctionalInterface public interface Scheduler { void schedule(NetworkSession session, Runnable task); }
    private final Scheduler scheduler;
    private final LongSupplier clock;
    public KickListener() { this((session, task) -> {
        if (session instanceof GeyserNetworkSession gs) gs.session().executeInEventLoop(task);
    }, System::nanoTime); }
    public KickListener(Scheduler scheduler, LongSupplier clock) { this.scheduler = scheduler; this.clock = clock; }
    private static KickListener installed;
    private volatile boolean active = true;
    public static synchronized void install() {
        try {
            if (installed != null) { installed.active = false; Boar.getInstance().getViolationRegistry().unregister(installed); installed = null; }
            KickListener next = new KickListener();
            Boar.getInstance().getViolationRegistry().register(next);
            installed = next;
            Boar.getInstance().getPlatform().logger().warn("[Boar kick] Enabled: 12 flags of one check within 90s, spanning at least 8s. Test on a staging server.");
        } catch (Exception | LinkageError e) {
            if (installed != null) { installed.active = false; Boar.getInstance().getViolationRegistry().unregister(installed); installed = null; }
            System.err.println("[Boar kick] Could not enable kick listener; Boar continues without it: " + e);
        }
    }
    private static boolean allowed(Check c) {
        Class<?> o = c.origin(); String n = c.name();
        return (o == Reach.class && n.equals("Reach")) || (o == Timer.class && n.equals("Timer"))
            || (o == Velocity.class && n.equals("Velocity"))
            || (o == BadPacketA.class && n.equals("Bad Packet") && c.type().equals("A"))
            || (o == BadPacketB.class && n.equals("Bad Packet") && c.type().equals("B"))
            || (o == BaseCheck.class && n.equals("MovementCorrection") && c.type().isEmpty());
    }
    private static boolean eligible(BoarPlayer p, NetworkSession s) {
        return s != null && !s.isClosed() && !s.hasPermission("boar.exempt")
            && (p.gameType == GameType.SURVIVAL || p.gameType == GameType.ADVENTURE);
    }
    @Override public void onViolation(Violation v) {
        if (!active || v == null || v.player() == null || v.check() == null || !allowed(v.check())) return;
        BoarPlayer p = v.player(); NetworkSession s = p.getSession();
        if (!eligible(p,s)) return;
        String key = v.check().origin().getName() + ":" + v.check().name() + ":" + v.check().type();
        boolean kick;
        synchronized (players) { kick = players.computeIfAbsent(p, k -> new KickWindow()).add(key, clock.getAsLong()); }
        if (!kick) return;
        scheduler.schedule(s, () -> {
            if (!active || !eligible(p,s)) return;
            Boar.getInstance().getPlatform().logger().warn("[Boar kick] " + s.name() + " kicked after repeated flags: " + key);
            s.disconnect("Подозрение на нарушение правил сервера (пункт 1.1). Обратитесь к администрации.");
        });
    }
}
