package ru.voidpe.nametag;

import java.lang.reflect.Method;
import java.util.UUID;
import org.bukkit.Bukkit;
import org.bukkit.plugin.Plugin;

/** Floodgate fallback for players whose local Geyser session is unavailable. */
final class FloodgateDevices {
    private final Object api;
    private final Method isBedrock, player, deviceOs;
    FloodgateDevices() {
        Object a=null; Method b=null,p=null,d=null;
        try {
            Plugin plugin=Bukkit.getPluginManager().getPlugin("floodgate");
            if (plugin != null && plugin.isEnabled()) {
                ClassLoader loader=plugin.getClass().getClassLoader();
                Class<?> apiType=Class.forName("org.geysermc.floodgate.api.FloodgateApi",true,loader);
                Class<?> playerType=Class.forName("org.geysermc.floodgate.api.player.FloodgatePlayer",true,loader);
                a=apiType.getMethod("getInstance").invoke(null);
                b=apiType.getMethod("isFloodgatePlayer",UUID.class);
                p=apiType.getMethod("getPlayer",UUID.class);
                d=playerType.getMethod("getDeviceOs");
            }
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ignored) {
            a=null;b=null;p=null;d=null;
        }
        api=a;isBedrock=b;player=p;deviceOs=d;
    }
    String label(UUID id) {
        if(api==null || isBedrock==null || id==null) return "Неизвестно";
        try {
            if (!Boolean.TRUE.equals(isBedrock.invoke(api,id))) return "Java";
            Object value=player.invoke(api,id);
            if(value==null) return "Bedrock";
            Object os=deviceOs.invoke(value);
            return DeviceDetector.classify(os instanceof Enum<?> e ? e.name() : null, null);
        } catch (ReflectiveOperationException | RuntimeException | LinkageError ignored) {
            return "Неизвестно";
        }
    }
}
