package ru.voidpe.boar;

import ac.boar.anticheat.Boar;
import ac.boar.anticheat.BoarLogger;
import ac.boar.anticheat.BoarPlatform;
import ac.boar.anticheat.check.api.BaseCheck;
import ac.boar.anticheat.check.api.Check;
import ac.boar.anticheat.check.impl.badpackets.BadPacketA;
import ac.boar.anticheat.check.impl.reach.Reach;
import ac.boar.anticheat.check.impl.timer.Timer;
import ac.boar.anticheat.check.impl.velocity.Velocity;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.anticheat.violation.BoarViolationRegistry;
import ac.boar.anticheat.violation.Violation;
import ac.boar.api.anticheat.model.NetworkSession;
import java.lang.reflect.Field;
import java.lang.reflect.Proxy;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;
import org.cloudburstmc.protocol.bedrock.data.GameType;
import sun.misc.Unsafe;

/** Exercises the actual listener in the packaged JAR; no real network or Paper server. */
public class KickPolicyTest {
    static final long SECOND = 1_000_000_000L;
    static final Check TIMER = new CheckStub("Timer", "", Timer.class);
    static final Check REACH = new CheckStub("Reach", "", Reach.class);
    static final Check VELOCITY = new CheckStub("Velocity", "Vertical", Velocity.class);
    static final Check CORRECTION = new CheckStub("MovementCorrection", "", BaseCheck.class);
    static final Check BAD_A = new CheckStub("Bad Packet", "A", BadPacketA.class);
    static final Check INVENTORY = new CheckStub("Inventory", "", CheckStub.class);
    static class CheckStub implements Check {
        final String name, type; final Class<?> origin;
        CheckStub(String n, String t, Class<?> o) { name=n; type=t; origin=o; }
        public String name() { return name; } public String type() { return type; }
        public Class<?> origin() { return origin; } public boolean experimental() { return false; }
        public void fail() {} public void fail(String s) {}
    }
    static class Session implements NetworkSession {
        boolean closed, exempt, permissionThrows; int kicks; String reason;
        public String name() { return "Test"; } public UUID uuid() { return new UUID(0, 123); }
        public boolean isClosed() { return closed; } public void disconnect(String s) { kicks++; reason=s; closed=true; }
        public boolean hasPermission(String p) { if (permissionThrows) throw new RuntimeException("permission unavailable"); return exempt; }
        public boolean requiresPingMagnitude() { return false; } public int protocolVersion() { return 1; }
        public void sendMessage(String s) {}
    }
    static class Logger implements BoarLogger {
        int warns, errors; public void info(String s) {} public void warn(String s) { warns++; }
        public void error(String s) { errors++; } public void error(String s, Throwable t) { errors++; }
    }
    static class Harness {
        final AtomicLong now = new AtomicLong(); final List<Runnable> scheduled = new ArrayList<>();
        final Logger logger = new Logger(); final BoarViolationRegistry registry = new BoarViolationRegistry();
        final KickListener listener;
        Harness(KickSettings settings) { listener = new KickListener(settings, logger, (s,r) -> scheduled.add(r), now::get); registry.register(listener); }
        void flag(BoarPlayer p, Check c, String text, int time) { now.set(time * SECOND); registry.dispatch(new Violation(p,c,1,text)); }
        void complete() { for (Runnable r : List.copyOf(scheduled)) r.run(); scheduled.clear(); }
    }
    static void ok(boolean condition, String msg) { if (!condition) throw new AssertionError(msg); }
    static BoarPlayer makePlayer(Session session, GameType game) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe"); field.setAccessible(true);
        Unsafe u = (Unsafe) field.get(null);
        BoarPlayer p = (BoarPlayer) u.allocateInstance(BoarPlayer.class);
        u.putObject(p, u.objectFieldOffset(BoarPlayer.class.getDeclaredField("session")), session);
        p.gameType=game; return p;
    }
    static void flags(Harness h, BoarPlayer p, Check c) { for (int t=0;t<=10;t+=2) h.flag(p,c,"test",t); }
    public static void main(String[] args) throws Exception {
        KickSettings set = new KickSettings(true, 6, 20, 8, true);
        // Too few, then span + threshold: exactly one scheduled task, only one disconnect.
        Session a = new Session(); BoarPlayer pa=makePlayer(a, GameType.SURVIVAL); Harness h=new Harness(set);
        for (int t=0;t<10;t+=2) h.flag(pa,TIMER,"test",t);
        ok(h.scheduled.isEmpty(), "kicked before threshold");
        h.flag(pa,TIMER,"test",10); h.flag(pa,TIMER,"test",12);
        ok(h.scheduled.size()==1 && a.kicks==0, "must defer a single kick"); h.complete(); ok(a.kicks==1, "missing kick");
        // Same session has independent check families, including velocity subtypes.
        Session b=new Session(); BoarPlayer pb=makePlayer(b,GameType.SURVIVAL); Harness hb=new Harness(set);
        for(int t=0;t<6;t++) { hb.flag(pb,TIMER,"",t); hb.flag(pb,REACH,"",t); }
        ok(hb.scheduled.isEmpty(), "different checks were combined");
        hb.flag(pb,TIMER,"",9); ok(hb.scheduled.size()==1, "same-check threshold not detected");
        // Burst cannot trigger before min span; a later valid event triggers once.
        Session c=new Session(); BoarPlayer pc=makePlayer(c,GameType.SURVIVAL); Harness hc=new Harness(set);
        for(int i=0;i<30;i++) hc.flag(pc,REACH,"",0);
        ok(hc.scheduled.isEmpty(), "burst kicked"); hc.flag(pc,REACH,"",8); ok(hc.scheduled.size()==1, "sustained flags did not kick");
        // Expired window does not accumulate across time.
        Session d=new Session(); BoarPlayer pd=makePlayer(d,GameType.SURVIVAL); Harness hd=new Harness(set);
        for(int i=0;i<5;i++) hd.flag(pd,TIMER,"",i); hd.flag(pd,TIMER,"",25);
        ok(hd.scheduled.isEmpty(), "expired events counted");
        // Exempt, creative and permission failures must fail closed.
        Session e=new Session(); e.exempt=true; BoarPlayer pe=makePlayer(e,GameType.SURVIVAL); Harness he=new Harness(set);
        flags(he,pe,TIMER); ok(he.scheduled.isEmpty(), "exempt was kicked");
        e.exempt=false; e.permissionThrows=true; flags(he,pe,TIMER); ok(he.scheduled.isEmpty() && he.logger.errors>0, "permission failure not safe");
        Session f=new Session(); BoarPlayer pf=makePlayer(f,GameType.CREATIVE); Harness hf=new Harness(set);
        flags(hf,pf,TIMER); hf.flag(pf,BAD_A,"pos=NaN",11); ok(hf.scheduled.isEmpty(), "creative kicked");
        // Genuine bad packet A is the only single-event path, not the impossible tick manual flag.
        Session g=new Session(); BoarPlayer pg=makePlayer(g,GameType.SURVIVAL); Harness hg=new Harness(set);
        hg.flag(pg,BAD_A,"impossible tick=-1",1); ok(hg.scheduled.isEmpty(), "manual bad tick treated as invalid vector");
        hg.flag(pg,BAD_A,"pos=(NaN, 1, 1)",2); ok(hg.scheduled.size()==1, "malformed position not detected"); hg.complete(); ok(g.kicks==1, "invalid vector not kicked");
        Session i=new Session(); BoarPlayer pi=makePlayer(i,GameType.SURVIVAL); Harness hi=new Harness(new KickSettings(true,6,20,8,false));
        hi.flag(pi,BAD_A,"pos=(NaN, 1, 1)",1); flags(hi,pi,INVENTORY); ok(hi.scheduled.isEmpty(), "disabled bad packet or unrelated check kicked");
        // Explicit policy off, session isolation, event-loop recheck.
        Harness off=new Harness(new KickSettings(false,6,20,8,true)); Session so=new Session(); BoarPlayer po=makePlayer(so,GameType.SURVIVAL);
        flags(off,po,TIMER); off.flag(po,BAD_A,"pos=NaN",11); ok(off.scheduled.isEmpty(), "disabled policy kicked");
        Session j=new Session(), k=new Session(); BoarPlayer pj=makePlayer(j,GameType.SURVIVAL), pk=makePlayer(k,GameType.SURVIVAL); Harness hj=new Harness(set);
        for(int t=0;t<6;t++) {hj.flag(pj,VELOCITY,"",t); hj.flag(pk,VELOCITY,"",t);}
        ok(hj.scheduled.isEmpty(), "different players shared counts"); hj.flag(pj,VELOCITY,"",9); ok(hj.scheduled.size()==1, "velocity not counted");
        j.exempt=true; hj.complete(); ok(j.kicks==0, "permission not rechecked");
        Session sd=new Session(); BoarPlayer pdis=makePlayer(sd,GameType.SURVIVAL); Harness hd2=new Harness(set);
        flags(hd2,pdis,TIMER); ok(hd2.scheduled.size()==1, "failed to queue disabled test");
        hd2.listener.disable(); hd2.complete(); ok(sd.kicks==0, "disabled listener executed queued kick");
        Session sc=new Session(); BoarPlayer pcreative=makePlayer(sc,GameType.SURVIVAL); Harness hcreative=new Harness(set);
        flags(hcreative,pcreative,TIMER); pcreative.gameType=GameType.CREATIVE; hcreative.complete(); ok(sc.kicks==0, "gamemode not rechecked");
        Session m=new Session(); BoarPlayer pm=makePlayer(m,GameType.SURVIVAL); Harness hm=new Harness(set); flags(hm,pm,CORRECTION); ok(hm.scheduled.size()==1, "correction not counted");
        // Configuration creates defaults once, keeps admin edits, rejects malformed values.
        Path folder=Path.of(args[0]); Files.createDirectories(folder); KickSettings defaults=KickSettings.load(folder);
        ok(defaults.enabled() && defaults.threshold()==12 && defaults.windowSeconds()==90, "bad defaults");
        Path path=folder.resolve("voidpe-kick.properties"); Files.writeString(path,"enabled=false\nthreshold=10\n");
        KickSettings read=KickSettings.load(folder); ok(!read.enabled() && read.threshold()==10, "existing settings overwritten");
        Files.writeString(path,"enabled=yes\n"); boolean rejected=false; try { KickSettings.load(folder); } catch(IllegalArgumentException ex) {rejected=true;}
        ok(rejected, "invalid config accepted");
        // Bootstrap registers exactly once across repeated installs and removes the listener when disabled.
        Path boot=folder.resolve("bootstrap"); Logger bootLog=new Logger();
        BoarPlatform platform=(BoarPlatform) Proxy.newProxyInstance(KickPolicyTest.class.getClassLoader(), new Class<?>[]{BoarPlatform.class},
            (proxy,method,params) -> switch (method.getName()) { case "dataFolder" -> boot; case "logger" -> bootLog; default -> null; });
        Field listenersField=BoarViolationRegistry.class.getDeclaredField("listeners"); listenersField.setAccessible(true);
        List<?> listeners=(List<?>) listenersField.get(Boar.getInstance().getViolationRegistry());
        int initial=listeners.size(); KickBootstrap.install(platform); ok(listeners.size()==initial+1, "bootstrap did not register");
        KickBootstrap.install(platform); ok(listeners.size()==initial+1, "bootstrap registered twice");
        Files.writeString(boot.resolve("voidpe-kick.properties"),"enabled=false\n"); KickBootstrap.install(platform);
        ok(listeners.size()==initial, "disabled bootstrap left active listener");
        Files.writeString(boot.resolve("voidpe-kick.properties"),"enabled=garbage\n"); KickBootstrap.install(platform);
        ok(listeners.size()==initial && bootLog.errors>0, "invalid config did not fail closed");
        Files.writeString(boot.resolve("voidpe-kick.properties"),"enabled=true\n");
        Logger throwsOnWarn = new Logger() { @Override public void warn(String s) { throw new IllegalStateException("logger failure"); } };
        BoarPlatform failingLogPlatform=(BoarPlatform) Proxy.newProxyInstance(KickPolicyTest.class.getClassLoader(), new Class<?>[]{BoarPlatform.class},
            (proxy,method,params) -> switch (method.getName()) { case "dataFolder" -> boot; case "logger" -> throwsOnWarn; default -> null; });
        KickBootstrap.install(failingLogPlatform);
        ok(listeners.size()==initial && throwsOnWarn.errors==1, "failure during install left policy enabled");
        Class.forName("ac.boar.geyser.GeyserBoar").getDeclaredMethods();
        System.out.println("kick listener, windows, permissions, invalid packet, config and bytecode smoke tests passed");
    }
}
