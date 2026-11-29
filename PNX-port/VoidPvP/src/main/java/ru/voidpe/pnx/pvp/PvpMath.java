package ru.voidpe.pnx.pvp;

/** Damage base and knockback only; other PNX damage modifiers stay untouched. */
final class PvpMath {
    private PvpMath() {}
    static float damage(float base, boolean crit, double critMultiplier, boolean repeat, double repeatScale, boolean mace, double reduction) {
        double result = base;
        if (crit) result *= critMultiplier;
        if (repeat) result *= repeatScale;
        if (mace) result = Math.max(0, result - reduction);
        return (float) Math.min(Float.MAX_VALUE, result);
    }
    static float knockback(float base, boolean repeat, double normalScale, double repeatScale) {
        return (float) (base * normalScale * (repeat ? repeatScale : 1));
    }
    static boolean repeat(Integer previous, int now, int window) {
        // Unsigned subtraction remains correct across int tick rollover for short intervals.
        return previous != null && Integer.toUnsignedLong(now - previous) <= window;
    }
}
