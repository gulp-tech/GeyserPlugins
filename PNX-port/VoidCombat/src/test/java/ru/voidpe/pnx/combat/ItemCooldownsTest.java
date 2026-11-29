package ru.voidpe.pnx.combat;
import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

public final class ItemCooldownsTest {
    private static void check(boolean ok, String msg) { if (!ok) throw new AssertionError(msg); }
    public static void main(String[] args) {
        AtomicLong time = new AtomicLong(); ItemCooldowns cd = new ItemCooldowns(time::get);
        UUID a=UUID.randomUUID(), b=UUID.randomUUID();
        cd.start(a, "golden", 2); cd.start(a, "enchanted", 3); cd.start(b, "golden", 4);
        check(cd.remainingNanos(a,"golden")==2_000_000_000L, "initial");
        time.addAndGet(2_000_000_000L);
        check(cd.remainingNanos(a,"golden")==0 && cd.remainingNanos(a,"enchanted")==1_000_000_000L && cd.remainingNanos(b,"golden")==2_000_000_000L, "players and keys separate");
        cd.clear(a); check(cd.remainingNanos(a,"enchanted")==0 && cd.remainingNanos(b,"golden")>0, "clear player");
        cd.clearAll(); check(cd.remainingNanos(b,"golden")==0, "clear all");
        time.set(Long.MAX_VALUE-1_000_000_000L); cd.start(a,"golden",3); time.addAndGet(2_000_000_000L);
        check(cd.remainingNanos(a,"golden")==1_000_000_000L, "monotonic wrap");
        time.addAndGet(1_000_000_000L); check(cd.remainingNanos(a,"golden")==0, "expiration");
        for (int invalid : new int[]{0, -1, 86401}) {
            try { cd.start(a,"golden",invalid); throw new AssertionError("invalid duration"); } catch (IllegalArgumentException expected) {}
        }
        System.out.println("ItemCooldownsTest passed");
    }
}
