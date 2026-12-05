package ru.voidpe.nametag;

import org.geysermc.event.subscribe.Subscribe;
import org.geysermc.geyser.api.event.lifecycle.GeyserPostInitializeEvent;
import org.geysermc.geyser.api.event.lifecycle.GeyserShutdownEvent;
import org.geysermc.geyser.api.extension.Extension;

public final class NametagExtension implements Extension {
    private Bridge bridge;
    @Subscribe public void start(GeyserPostInitializeEvent event) {
        try { bridge = new Bridge(this); logger().info("VoidPE nametag: экспериментальный режим включён."); }
        catch (Throwable ex) { logger().warning("VoidPE nametag отключён: " + ex.getClass().getSimpleName() + ": " + ex.getMessage()); }
    }
    @Subscribe public void stop(GeyserShutdownEvent event) { if (bridge!=null) bridge.close(); }
}
