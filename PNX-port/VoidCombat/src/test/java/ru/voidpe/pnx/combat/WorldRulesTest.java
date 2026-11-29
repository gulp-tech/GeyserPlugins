package ru.voidpe.pnx.combat;
import java.util.*;

public final class WorldRulesTest {
    private static void check(boolean ok, String m) { if (!ok) throw new AssertionError(m); }
    public static void main(String[] args) {
        List<String> worlds = Arrays.asList(" WoRLD ", "world@1", "pvp@2", null);
        check(WorldRules.matches(worlds,"world",0), "bare overworld");
        check(WorldRules.matches(worlds,"WORLD",1), "qualified nether");
        check(!WorldRules.matches(worlds,"world",2), "same-folder end distinct");
        check(!WorldRules.matches(worlds,"pvp",0), "qualified end does not match overworld");
        check(WorldRules.matches(worlds,"PVP",2), "qualified end");
        check(!WorldRules.matches(worlds,null,0), "null level");
        check(!WorldRules.matches(List.of("world@bad"),"world",0), "malformed suffix");
        System.out.println("WorldRulesTest passed");
    }
}
