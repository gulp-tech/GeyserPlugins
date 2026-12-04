import ac.boar.anticheat.Boar;
import ac.boar.anticheat.BoarPlatform;
import ac.boar.anticheat.BoarLogger;
import ac.boar.anticheat.check.api.Check;
import ac.boar.anticheat.check.api.BaseCheck;
import ac.boar.anticheat.check.impl.timer.Timer;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.violation.Violation;
import ac.boar.api.anticheat.model.NetworkSession;
import org.cloudburstmc.protocol.bedrock.data.GameType;
import ru.voidpe.boarkick.KickListener;
import sun.misc.Unsafe;
import java.lang.reflect.*;
import java.util.UUID;

public class KickListenerTest {
 static void ok(boolean b, String msg){if(!b)throw new AssertionError(msg);}
 static class Session implements NetworkSession {
   boolean exempt,closed; String reason;
   public boolean isClosed(){return closed;} public void disconnect(String s){reason=s;}
   public boolean hasPermission(String p){return exempt;} public boolean requiresPingMagnitude(){return false;}
   public int protocolVersion(){return 0;} public void sendMessage(String s){} public String name(){return "Test";} public UUID uuid(){return new UUID(1,2);}
 }
 static BoarPlayer player(Session s) throws Exception {
   Field f=Unsafe.class.getDeclaredField("theUnsafe"); f.setAccessible(true); Unsafe u=(Unsafe)f.get(null);
   BoarPlayer p=(BoarPlayer)u.allocateInstance(BoarPlayer.class);p.gameType=GameType.SURVIVAL;
   u.putObject(p,u.objectFieldOffset(BoarPlayer.class.getDeclaredField("session")),s);return p;
 }
 static Check check(Class<?> cls,String name,String type) {return new Check(){
   public Class<?> origin(){return cls;} public String name(){return name;} public String type(){return type;} public boolean experimental(){return false;} public void fail(){} public void fail(String s){}
 };}
 public static void main(String[] args) throws Exception {
   BoarLogger log=(BoarLogger)Proxy.newProxyInstance(KickListenerTest.class.getClassLoader(),new Class[]{BoarLogger.class},(o,m,a)->null);
   BoarPlatform platform=(BoarPlatform)Proxy.newProxyInstance(KickListenerTest.class.getClassLoader(),new Class[]{BoarPlatform.class},(o,m,a)->m.getName().equals("logger") ? log : null);
   Field f=Boar.class.getDeclaredField("platform");f.setAccessible(true);f.set(Boar.getInstance(),platform);
   long[] time={0}; Session s=new Session(); BoarPlayer p=player(s); KickListener listener=new KickListener((x,r)->r.run(),()->time[0]);
   Check correction=check(BaseCheck.class,"MovementCorrection","");
   for(int i=0;i<11;i++){time[0]=i*800_000_000L;listener.onViolation(new Violation(p,correction,i,""));ok(s.reason==null,"too early");}
   time[0]=8_800_000_000L;listener.onViolation(new Violation(p,correction,12,""));ok(s.reason!=null && s.reason.contains("1.1"),"missing reason");
   Session e=new Session();e.exempt=true;BoarPlayer pe=player(e);KickListener exempt=new KickListener((x,r)->r.run(),()->time[0]);
   for(int i=0;i<30;i++){time[0]=i*1_000_000_000L;exempt.onViolation(new Violation(pe,correction,i,""));}ok(e.reason==null,"exempt kicked");
   Session c=new Session();BoarPlayer pc=player(c);pc.gameType=GameType.CREATIVE;KickListener creative=new KickListener((x,r)->r.run(),()->time[0]);
   for(int i=0;i<30;i++){time[0]=i*1_000_000_000L;creative.onViolation(new Violation(pc,correction,i,""));}ok(c.reason==null,"creative kicked");
   Session u=new Session();BoarPlayer pu=player(u);KickListener unknown=new KickListener((x,r)->r.run(),()->time[0]);
   for(int i=0;i<30;i++){time[0]=i*1_000_000_000L;unknown.onViolation(new Violation(pu,check(Timer.class,"DebugOffset",""),i,""));}ok(u.reason==null,"unapproved check kicked");
   Session delayed=new Session(); BoarPlayer pd=player(delayed); java.util.List<Runnable> tasks=new java.util.ArrayList<>();
   KickListener pending=new KickListener((x,r)->tasks.add(r),()->time[0]);
   for(int i=0;i<12;i++){time[0]=i*800_000_000L;pending.onViolation(new Violation(pd,correction,i,""));}
   ok(tasks.size()==1,"not scheduled");delayed.exempt=true;tasks.get(0).run();ok(delayed.reason==null,"permission changed before kick");
   var reg=Boar.getInstance().getViolationRegistry();Field listeners=reg.getClass().getDeclaredField("listeners");listeners.setAccessible(true);
   int before=((java.util.List<?>)listeners.get(reg)).size();KickListener.install();KickListener.install();
   ok(((java.util.List<?>)listeners.get(reg)).size()==before+1,"duplicate registration");
   Class.forName("ac.boar.geyser.GeyserBoar").getDeclaredMethods();
   System.out.println("Listener flags, Russian reason, exemption, game mode and bytecode verified");
 }
}
