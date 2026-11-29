package ru.voidpe.pnx.music;

public final class MusicPolicyTest {
    public static void main(String[] args) {
        check(MusicPolicy.periodTicks(172, 300) == 9440, "configured cycle");
        check(MusicPolicy.periodTicks(-1, -1) == 100, "minimum cycle");
        check(MusicPolicy.periodTicks(Integer.MAX_VALUE, Integer.MAX_VALUE) == Integer.MAX_VALUE, "overflow clamp");
        check(MusicPolicy.isWorld("world", "WORLD"), "world case");
        check(!MusicPolicy.isWorld("world", "world_nether") && !MusicPolicy.isWorld("world", null), "other worlds");
        check(MusicPolicy.isWorld("world", "WORLD", "world", 0), "bare overworld");
        check(!MusicPolicy.isWorld("world", "world", "world", 1), "shared folder is not overworld");
        check(MusicPolicy.isWorld("world@1", "world", "world", 1), "nether");
        check(MusicPolicy.isWorld("WORLD@2", "world", "world", 2), "end");
        check(!MusicPolicy.isWorld("world@bad", "world", "world", 0), "malformed dimension");
        check(!MusicPolicy.isWorld("world@3", "world", "world", 3), "invalid dimension");
        check(MusicPolicy.boundedVolume(-1) == 0 && MusicPolicy.boundedVolume(3) == 1, "volume");
        check(MusicPolicy.boundedPitch(-2) == 0 && MusicPolicy.boundedPitch(Double.NaN) == 1, "pitch");
        System.out.println("MusicPolicyTest passed");
    }
    private static void check(boolean condition, String name) { if (!condition) throw new AssertionError(name); }
}
