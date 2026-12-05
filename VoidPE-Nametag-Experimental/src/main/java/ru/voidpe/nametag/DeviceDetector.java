package ru.voidpe.nametag;

import java.util.Locale;
import org.geysermc.geyser.session.GeyserSession;

/** Platform labels from client-reported data; no hardware identity or authenticity is implied. */
final class DeviceDetector {
    private DeviceDetector() {}

    static String label(GeyserSession session) {
        if (session == null) return "Неизвестно";
        String os = null;
        String model = null;
        try {
            var platform = session.platform();
            if (platform != null) os = platform.name();
        } catch (RuntimeException | LinkageError ignored) {
            // An unavailable field must not disable the entire nametag extension.
        }
        try {
            var data = session.getClientData();
            if (data != null) model = data.getDeviceModel();
        } catch (RuntimeException | LinkageError ignored) {
            // Older/newer Geyser can lack the internal method. Preserve OS-only labels.
        }
        return classify(os, model);
    }

    static String classify(String os, String model) {
        String platform = os == null ? "" : os.trim().toUpperCase(Locale.ROOT);
        String device = model == null ? "" : model.trim().toLowerCase(Locale.ROOT);
        // Only use a known model to refine its matching OS, or disambiguate UWP Xbox.
        // Never infer an OS from touch/controller/UI profile or a generic model string.
        return switch (platform) {
            case "GOOGLE", "ANDROID" -> "Android";
            case "IOS" -> device.startsWith("iphone") ? "iPhone"
                    : device.startsWith("ipad") ? "iPad" : "iOS";
            case "OSX", "MACOS" -> "macOS";
            case "AMAZON" -> "Amazon Fire";
            case "UWP" -> isXbox(device) ? "Xbox" : "Windows";
            case "WIN32", "WINDOWS" -> "Windows";
            case "XBOX" -> "Xbox";
            case "PS4", "PS5", "PLAYSTATION", "PLAYSTATION_4", "PLAYSTATION_5" -> "PlayStation";
            case "NX", "NINTENDO", "NINTENDO_SWITCH" -> "Nintendo Switch";
            case "LINUX" -> "Linux";
            case "WINDOWS_PHONE" -> "Windows Phone";
            case "TVOS" -> "Apple TV";
            case "GEARVR" -> "Gear VR";
            case "HOLOLENS" -> "HoloLens";
            case "DEDICATED" -> "Bedrock";
            default -> "Bedrock";
        };
    }

    private static boolean isXbox(String model) {
        return model.equals("xbox") || model.startsWith("xbox ") || model.startsWith("xbox-")
                || model.startsWith("xboxone") || model.startsWith("xboxseries");
    }
}
