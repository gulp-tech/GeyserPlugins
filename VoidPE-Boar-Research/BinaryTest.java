// Smoke tests against the actual patched distributable, not a Paper/Geyser integration test.
import ac.boar.anticheat.config.Config;
import ac.boar.anticheat.config.ConfigLoader;
import ac.boar.anticheat.BoarLogger;
import ac.boar.anticheat.BoarPlatform;
import java.lang.reflect.Proxy;
import java.nio.file.Files;
import java.nio.file.Path;

public class BinaryTest {
    static void check(boolean condition, String text) {
        if (!condition) throw new AssertionError(text);
    }
    public static void main(String[] args) throws Exception {
        Path folder = Path.of(args[0]);
        Files.createDirectories(folder);
        BoarLogger logger = (BoarLogger) Proxy.newProxyInstance(BinaryTest.class.getClassLoader(), new Class<?>[]{BoarLogger.class},
                (p,m,a) -> { throw new AssertionError("unexpected logger call: " + m.getName()); });
        BoarPlatform platform = (BoarPlatform) Proxy.newProxyInstance(BinaryTest.class.getClassLoader(), new Class<?>[]{BoarPlatform.class},
                (p,m,a) -> switch (m.getName()) { case "dataFolder" -> folder; case "logger" -> logger; default -> null; });
        Config defaults = new Config();
        check(defaults.disableMitigations(), "new Config should start in observation mode");
        Config first = ConfigLoader.load(platform, ConfigLoader.class, Config.class, defaults);
        check(first.disableMitigations(), "new installation should use observation mode");
        Path config = folder.resolve("config.yml");
        check(Files.readString(config).contains("\ndisable-mitigations: true\n"), "generated config must be true");
        Config read = ConfigLoader.load(platform, ConfigLoader.class, Config.class, defaults);
        check(read.disableMitigations(), "deserialization should retain true");
        read.setDisableMitigations(false);
        ConfigLoader.save(platform, ConfigLoader.class, read);
        check(Files.readString(config).contains("\ndisable-mitigations: false\n"), "explicit false should survive save");
        check(!ConfigLoader.load(platform, ConfigLoader.class, Config.class, defaults).disableMitigations(), "explicit false should survive reload");
        read.setDisableMitigations(true);
        ConfigLoader.save(platform, ConfigLoader.class, read);
        check(Files.readString(config).contains("\ndisable-mitigations: true\n"), "explicit true should survive save");
        Files.writeString(config, "disable-mitigations: [not a boolean]\n");
        // The expected parse error is logged; test the fallback separately with a logger that accepts errors.
        BoarLogger quietLogger = (BoarLogger) Proxy.newProxyInstance(BinaryTest.class.getClassLoader(), new Class<?>[]{BoarLogger.class}, (p,m,a) -> null);
        BoarPlatform fallbackPlatform = (BoarPlatform) Proxy.newProxyInstance(BinaryTest.class.getClassLoader(), new Class<?>[]{BoarPlatform.class},
                (p,m,a) -> switch (m.getName()) { case "dataFolder" -> folder; case "logger" -> quietLogger; default -> null; });
        check(ConfigLoader.load(fallbackPlatform, ConfigLoader.class, Config.class, new Config()).disableMitigations(), "parse error fallback should observe");
        System.out.println("binary config tests: initial, reload, save true/false and malformed-config fallback passed");
        Class.forName("ac.boar.anticheat.packets.player.PlayerInventoryPackets").getDeclaredMethods();
        System.out.println("inventory class loaded with JVM verification");
    }
}
