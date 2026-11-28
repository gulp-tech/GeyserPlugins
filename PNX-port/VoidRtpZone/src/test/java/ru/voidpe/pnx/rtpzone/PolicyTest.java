package ru.voidpe.pnx.rtpzone;
import java.util.UUID;
public final class PolicyTest {
    private static void ok(boolean condition) { if (!condition) throw new AssertionError(); }
    private static boolean sample(PositionMonitor monitor, EntryTracker tracker, UUID id,
                                  PositionMonitor.BlockPosition position, boolean inZone, long time) {
        return monitor.changed(id, position) && tracker.update(id, inZone, false, time, 1000);
    }
    public static void main(String[] args) {
        Zone z = Zone.between("spawn", "world", 0, 10, 5, -2, -4, -1, 2);
        ok(z.contains(-4,-1,-2) && z.contains(10,5,2) && !z.contains(-5,0,0));
        ok(z.volume().equals("525"));
        try { Zone.between("bad.name", "world", 0, 0,0,0, 1,1,1); throw new AssertionError(); } catch (IllegalArgumentException expected) {}
        ok(Zone.between("huge", "w", 0, Integer.MIN_VALUE,Integer.MIN_VALUE,Integer.MIN_VALUE,Integer.MAX_VALUE,Integer.MAX_VALUE,Integer.MAX_VALUE).volume().equals("79228162514264337593543950336"));
        EntryTracker t = new EntryTracker(); UUID id = UUID.randomUUID();
        ok(t.update(id, true, false, 10000, 1000));
        ok(!t.update(id, true, false, 11000, 1000));
        ok(!t.update(id, false, false, 11000, 1000));
        ok(!t.update(id, true, false, 10500, 1000));
        ok(!t.update(id, true, false, 12000, 1000));
        t.leave(id); ok(t.update(id, true, false, 12000, 1000));
        t.leave(id); ok(!t.update(id, true, true, 14000, 1000));
        t.leave(id); ok(t.update(id, true, false, 14000, 1000));
        t.forget(id); ok(t.update(id, true, false, 1, 1000));
        PositionMonitor monitor = new PositionMonitor(); UUID traveller = UUID.randomUUID();
        var outside = new PositionMonitor.BlockPosition("world",0,0,64,0);
        var inside = new PositionMonitor.BlockPosition("world",0,10,64,0);
        var nether = new PositionMonitor.BlockPosition("world",1,10,64,0);
        ok(!monitor.changed(traveller,outside)); // login is a baseline
        ok(!monitor.changed(traveller,outside));
        ok(monitor.changed(traveller,inside));
        ok(!monitor.changed(traveller,inside)); // failed/cancelled teleport didn't move
        ok(monitor.changed(traveller,nether)); // dimension matters
        ok(monitor.changed(traveller,outside));
        monitor.forget(traveller); ok(!monitor.changed(traveller,inside));
        // An observed exit resets entry; a failed teleport (unchanged actual
        // position) does not. The cooldown still applies to a later re-entry.
        PositionMonitor m = new PositionMonitor(); EntryTracker entries = new EntryTracker(); UUID u = UUID.randomUUID();
        ok(!sample(m, entries, u, outside, false, 0));
        ok(sample(m, entries, u, inside, true, 10_000));
        ok(!sample(m, entries, u, inside, true, 11_000)); // teleport failed, still inside
        ok(!sample(m, entries, u, outside, false, 11_000));
        ok(sample(m, entries, u, inside, true, 12_000));
        ok(!sample(m, entries, u, outside, false, 12_100));
        ok(!sample(m, entries, u, inside, true, 12_500)); // cooldown
        System.out.println("VoidRtpZone policy passed");
    }
}
