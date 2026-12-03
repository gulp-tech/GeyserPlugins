package ru.voidpe.boar;

import ac.boar.anticheat.Boar;
import ac.boar.anticheat.BoarPlatform;
import ac.boar.api.anticheat.model.NetworkSession;
import ac.boar.geyser.model.GeyserNetworkSession;

public final class KickBootstrap {
    private static KickListener installed;
    private KickBootstrap() {}
    public static synchronized void install(BoarPlatform platform) {
        if (installed != null) {
            installed.disable();
            Boar.getInstance().getViolationRegistry().unregister(installed);
            installed = null;
        }
        try {
            KickSettings settings = KickSettings.load(platform.dataFolder());
            if (!settings.enabled()) {
                platform.logger().info("[VoidPE kick] Disabled by voidpe-kick.properties");
                return;
            }
            KickListener.Scheduler scheduler = (NetworkSession session, Runnable task) -> {
                if (!(session instanceof GeyserNetworkSession geyser))
                    throw new IllegalStateException("Unknown session implementation; refusing kick");
                geyser.session().executeInEventLoop(task);
            };
            installed = new KickListener(settings, platform.logger(), scheduler, System::nanoTime);
            Boar.getInstance().getViolationRegistry().register(installed);
            platform.logger().warn("[VoidPE kick] ENABLED: " + settings.threshold() + " same-check flags / "
                    + settings.windowSeconds() + "s, min span " + settings.minimumSpanSeconds()
                    + "s; invalid packet kick=" + settings.invalidPacketKick()
                    + ". Independent of Boar disable-mitigations. Test server only until verified.");
        } catch (Exception | LinkageError ex) {
            // Bad configuration or initialization failure must never leave an active listener.
            if (installed != null) {
                installed.disable();
                Boar.getInstance().getViolationRegistry().unregister(installed);
                installed = null;
            }
            platform.logger().error("[VoidPE kick] Failed to load settings; kick policy DISABLED", ex);
        }
    }
}
