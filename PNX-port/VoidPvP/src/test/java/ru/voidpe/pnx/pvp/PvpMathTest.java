package ru.voidpe.pnx.pvp;
public final class PvpMathTest {
    static void check(boolean b) { if (!b) throw new AssertionError(); }
    static void near(double a, double b) { check(Math.abs(a-b)<0.00001); }
    public static void main(String[] args) {
        near(PvpMath.damage(10, true, 1.15, true, .65, true, 5), 2.475);
        near(PvpMath.damage(2, false, 1.15, false, .65, true, 5), 0);
        near(PvpMath.knockback(.3f, false, .5, .3), .15);
        near(PvpMath.knockback(.3f, true, .5, .3), .045);
        check(!PvpMath.repeat(null, 10, 10));
        check(PvpMath.repeat(10, 20, 10)); check(!PvpMath.repeat(10, 21, 10));
        check(PvpMath.repeat(Integer.MAX_VALUE, Integer.MIN_VALUE, 1));
        System.out.println("PvpMathTest passed");
    }
}
