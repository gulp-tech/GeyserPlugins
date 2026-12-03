import ac.boar.anticheat.Boar;
import ac.boar.anticheat.config.Config;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.check.impl.reach.Reach;
import ac.boar.anticheat.violation.Violation;
import org.cloudburstmc.protocol.bedrock.data.GameType;
import org.cloudburstmc.protocol.bedrock.data.InputMode;
import ru.voidpe.boar.HitboxMonitor;
import sun.misc.Unsafe;
import java.lang.reflect.Field;
import java.util.ArrayList;
import java.util.List;

/** Real JAR monitor and registry; not a simulated client/server or raycast test. */
public class HitboxIntegrationTest {
    static void ok(boolean x,String text){if(!x)throw new AssertionError(text);}
    public static void main(String[] args)throws Exception {
        Field f=Unsafe.class.getDeclaredField("theUnsafe");f.setAccessible(true);
        BoarPlayer p=(BoarPlayer)((Unsafe)f.get(null)).allocateInstance(BoarPlayer.class);
        p.gameType=GameType.SURVIVAL; p.inputMode=InputMode.MOUSE;
        Boar.setConfig(new Config()); List<Violation> flags=new ArrayList<>();
        Boar.getInstance().getViolationRegistry().register(flags::add);
        // Verify the patched constructor actually initializes the monitor field.
        Reach reach=new Reach(p); Field monitorField=Reach.class.getDeclaredField("voidacHitbox");monitorField.setAccessible(true);
        HitboxMonitor m=(HitboxMonitor)monitorField.get(reach); ok(m!=null,"constructor hook");
        for(int i=0;i<5;i++)m.observe(Float.MAX_VALUE,false);
        ok(flags.size()==1 && flags.get(0).check().name().equals("Hitbox") && flags.get(0).check().experimental(),"missing experimental alert");
        p.inputMode=InputMode.TOUCH; for(int i=0;i<6;i++)m.observe(Float.MAX_VALUE,false);
        p.inputMode=InputMode.UNDEFINED; for(int i=0;i<6;i++)m.observe(Float.MAX_VALUE,false);
        p.inputMode=InputMode.MOUSE; for(int i=0;i<6;i++)m.observe(Float.MAX_VALUE,true);
        p.gameType=GameType.CREATIVE; for(int i=0;i<6;i++)m.observe(Float.MAX_VALUE,false);
        p.gameType=GameType.SURVIVAL; for(int i=0;i<6;i++)m.observe(2.5f,false);
        Boar.getConfig().disabledChecks().add("Hitbox-A"); for(int i=0;i<6;i++)m.observe(Float.MAX_VALUE,false);
        ok(flags.size()==1,"ineligible input flagged");
        System.out.println("Patched Reach constructor and Hitbox monitor registry/gates verified");
    }
}
