package ru.voidpe.pnx.combat;

import java.util.UUID;
import java.util.concurrent.atomic.AtomicLong;

public final class CombatTrackerTest {
    private static void check(boolean ok, String message) { if (!ok) throw new AssertionError(message); }
    public static void main(String[] args) {
        AtomicLong time = new AtomicLong(); CombatTracker tracker = new CombatTracker(3, time::get);
        UUID a = UUID.randomUUID(), b = UUID.randomUUID();
        check(!tracker.active(a), "no tag at startup"); tracker.tag(a);
        check(tracker.durationNanos() == 3_000_000_000L && tracker.remainingNanos(a) == 3_000_000_000L, "initial duration");
        time.set(2_999_999_999L); check(tracker.active(a) && tracker.remainingNanos(a) == 1, "tag before deadline");
        time.set(3_000_000_000L); check(!tracker.active(a) && tracker.remainingNanos(a) == 0, "tag expires at deadline");
        tracker.tag(a); time.addAndGet(2_000_000_000L); tracker.tag(a); tracker.tag(b);
        time.addAndGet(2_000_000_000L); check(tracker.active(a) && tracker.active(b), "refresh and separate players");
        tracker.setDuration(1); check(tracker.tagDurationNanos(a) == 3_000_000_000L && tracker.active(a), "existing deadline unchanged");
        tracker.tag(b); check(tracker.tagDurationNanos(b) == 1_000_000_000L, "new tag uses new duration");
        tracker.setDuration(3);
        tracker.clear(a); check(!tracker.active(a) && tracker.active(b), "clear only one player");
        tracker.clearAll(); check(!tracker.active(b), "clear all on disable");
        time.set(Long.MAX_VALUE - 1_000_000_000L); tracker.tag(a); time.addAndGet(2_000_000_000L);
        check(tracker.active(a), "nanoTime wrap"); time.addAndGet(1_000_000_000L); check(!tracker.active(a), "nanoTime wrap expiration");
        try { new CombatTracker(0, time::get); throw new AssertionError("zero duration"); } catch (IllegalArgumentException expected) {}
        try { new CombatTracker(3601, time::get); throw new AssertionError("excess duration"); } catch (IllegalArgumentException expected) {}
        check(VoidCombat.commandLabel(" /minecraft:FLY\tplayer ").equals("fly"), "namespaced label");
        check(VoidCombat.commandLabel("/foo:bar:HOME test").equals("home"), "nested namespace");
        check(VoidCombat.commandLabel("   ").isEmpty() && VoidCombat.commandLabel(null).isEmpty(), "empty label");
        System.out.println("CombatTrackerTest passed");
    }
}
