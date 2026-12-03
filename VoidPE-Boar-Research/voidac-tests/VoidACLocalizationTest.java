import ac.boar.anticheat.Boar;
import ac.boar.anticheat.alert.AlertManager;
import ac.boar.anticheat.alert.AlertViolationListener;
import ac.boar.anticheat.check.api.Check;
import ac.boar.anticheat.config.Config;
import ac.boar.anticheat.config.ConfigLoader;
import ac.boar.anticheat.BoarLogger;
import ac.boar.anticheat.BoarPlatform;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.violation.Violation;
import ac.boar.api.anticheat.model.NetworkSession;
import ac.boar.geyser.GeyserBoar;
import ac.boar.geyser.model.GeyserMessageRecipient;
import java.lang.reflect.Field;
import java.lang.reflect.Method;
import java.lang.reflect.Proxy;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import ac.boar.anticheat.check.impl.badpackets.BadPacketA;
import org.cloudburstmc.protocol.bedrock.data.GameType;
import ru.voidpe.boar.KickListener;
import ru.voidpe.boar.KickSettings;
import org.geysermc.geyser.api.command.Command;
import org.geysermc.geyser.api.command.CommandSource;
import sun.misc.Unsafe;

/** Actual localized JAR classes with fake command source and network session; not a live Geyser test. */
public class VoidACLocalizationTest {
    static void ok(boolean b,String s){if(!b)throw new AssertionError(s);}
    static class Session implements NetworkSession {
        String reason;
        public String name(){return "Tester";} public UUID uuid(){return new UUID(0,1);}
        public boolean isClosed(){return false;} public void disconnect(String s){reason=s;} public boolean requiresPingMagnitude(){return false;}
        public int protocolVersion(){return 1;} public void sendMessage(String s){} public boolean hasPermission(String p){return false;}
    }
    static class DemoCheck implements Check {
        public String name(){return "Reach";} public String type(){return "A";} public boolean experimental(){return true;}
        public void fail(){} public void fail(String v){}
    }
    public static void main(String[] args)throws Exception {
        ok(new GeyserBoar().rootCommand().equals("voidac"),"command root");
        Config config=new Config(); ok(config.prefix().contains("VoidAC"),"fallback prefix"); Boar.setConfig(config);
        AlertManager manager=new AlertManager(); Field a=Boar.class.getDeclaredField("alertManager");a.setAccessible(true);a.set(Boar.getInstance(),manager);
        List<String> messages=new ArrayList<>();
        CommandSource source=(CommandSource)Proxy.newProxyInstance(VoidACLocalizationTest.class.getClassLoader(), new Class<?>[]{CommandSource.class},
            (p,m,v)->switch(m.getName()){
                case "sendMessage" -> {if(v[0] instanceof String)messages.add((String)v[0]);yield null;}
                case "playerUuid" -> new UUID(0,2); case "name" -> "Moderator"; case "hasPermission" -> true;
                case "isConsole" -> false; case "locale" -> "ru_ru"; default -> null;
            });
        Method toggle=GeyserBoar.class.getDeclaredMethod("lambda$onDefineCommands$1", CommandSource.class,Command.class,String[].class); toggle.setAccessible(true);
        toggle.invoke(null,source,null,new String[0]); ok(messages.getLast().contains("Оповещения включены"),"enable message");
        Field uf=Unsafe.class.getDeclaredField("theUnsafe");uf.setAccessible(true);Unsafe unsafe=(Unsafe)uf.get(null);
        BoarPlayer player=(BoarPlayer)unsafe.allocateInstance(BoarPlayer.class);
        Session session=new Session(); player.gameType=GameType.SURVIVAL;
        unsafe.putObject(player,unsafe.objectFieldOffset(BoarPlayer.class.getDeclaredField("session")),session);
        new AlertViolationListener().onViolation(new Violation(player,new DemoCheck(),3,"distance=3.5"));
        String alert=messages.getLast(); ok(alert.contains("VoidAC") && alert.contains("подозрение") && alert.contains("экспериментально") && alert.contains("Reach"),"alert localization: "+alert);
        toggle.invoke(null,source,null,new String[0]); ok(messages.getLast().contains("Оповещения выключены"),"disable message");
        BoarLogger quiet=(BoarLogger)Proxy.newProxyInstance(VoidACLocalizationTest.class.getClassLoader(),new Class<?>[]{BoarLogger.class},(p,m,v)->null);
        Check bad=new Check(){public String name(){return "Bad Packet";} public String type(){return "A";} public boolean experimental(){return false;} public Class<?> origin(){return BadPacketA.class;} public void fail(){} public void fail(String v){}};
        new KickListener(new KickSettings(true,12,90,8,true),quiet,(s,r)->r.run(),System::nanoTime).onViolation(new Violation(player,bad,1,"pos=(NaN, 0, 0)"));
        ok(session.reason != null && session.reason.contains("VoidAC") && session.reason.contains("Некорректные данные движения"),"kick localization");
        // Existing user-config prefix is preserved; new template and save path use VoidAC consistently.
        Path folder=Path.of(args[0]);Files.createDirectories(folder); Files.copy(Path.of(args[1]),folder.resolve("config.yml"));
        BoarLogger logger=(BoarLogger)Proxy.newProxyInstance(VoidACLocalizationTest.class.getClassLoader(),new Class<?>[]{BoarLogger.class},(p,m,v)->{throw new AssertionError("unexpected error "+m.getName());});
        BoarPlatform platform=(BoarPlatform)Proxy.newProxyInstance(VoidACLocalizationTest.class.getClassLoader(),new Class<?>[]{BoarPlatform.class},(p,m,v)->switch(m.getName()){case "dataFolder" -> folder;case "logger" -> logger;default -> null;});
        Config loaded=ConfigLoader.load(platform,ConfigLoader.class,Config.class,new Config());
        ok(loaded.prefix().contains("VoidAC") && loaded.disableMitigations(),"user config parsing");
        loaded.setPrefix("&aCustom &r"); ConfigLoader.save(platform,ConfigLoader.class,loaded);
        ok(Files.readString(folder.resolve("config.yml")).contains("prefix: \"&aCustom &r\""),"save custom prefix");
        System.out.println("VoidAC root, Russian toggle/alerts and config read/save verified");
    }
}
