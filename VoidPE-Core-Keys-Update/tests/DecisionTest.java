import com.voidpe.itemappearance.ModelDecision;
public class DecisionTest {
    static void check(String m, Byte core, String key, String type, String id, Integer current, int expected) {
        int actual=ModelDecision.target(m,core,key,type,id,current);
        if (actual!=expected) throw new AssertionError(m+" expected "+expected+" got "+actual);
    }
    public static void main(String[] args) {
        check("PLAYER_HEAD",(byte)1,null,null,null,null,731001);
        check("PLAYER_HEAD",(byte)1,null,null,null,731001,731001);
        check("PLAYER_HEAD",(byte)1,null,null,null,42,0);
        check("PLAYER_HEAD",null,null,null,null,null,0);
        check("PLAYER_HEAD",(byte)0,null,null,null,null,0);
        check("PLAYER_HEAD",null,"sphere",null,null,null,0);
        check("TRIPWIRE_HOOK",null,"talisman",null,null,null,732001);
        check("TRIPWIRE_HOOK",null,"resource",null,null,null,732002);
        check("TRIPWIRE_HOOK",null,"sphere",null,null,null,732003);
        check("TRIPWIRE_HOOK",null,"POTION",null,null,null,732004);
        check("TRIPWIRE_HOOK",null,"unknown",null,null,null,0);
        check("TRIPWIRE_HOOK",null,null,null,null,null,0);
        check("TRIPWIRE_HOOK",null,"sphere",null,null,42,0);
        check("TOTEM_OF_UNDYING",null,null,"talisman","rock",null,730001);
        check("TOTEM_OF_UNDYING",null,null,"talisman","krait",null,730002);
        check("TOTEM_OF_UNDYING",null,null,"talisman","dionysus",null,730003);
        check("TOTEM_OF_UNDYING",null,null,"talisman","pufferfish",null,730004);
        check("TOTEM_OF_UNDYING",null,null,"talisman","cobra",null,730005);
        check("TOTEM_OF_UNDYING",null,null,"talisman","aegis",null,730006);
        check("TOTEM_OF_UNDYING",null,null,"talisman","rocket",null,730007);
        check("TOTEM_OF_UNDYING",null,null,"sphere","rock",null,0);
        check("TOTEM_OF_UNDYING",null,null,null,null,null,0);
        check("TOTEM_OF_UNDYING",null,null,"talisman","rock",999,0);
        check("DIRT",(byte)1,"sphere","talisman","rock",null,0);
        System.out.println("Decision tests passed: known plugin items only; vanilla and foreign models unchanged.");
    }
}
