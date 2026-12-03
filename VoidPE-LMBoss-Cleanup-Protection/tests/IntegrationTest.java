import java.lang.reflect.*;
import java.util.*;
import org.bukkit.*;
import org.bukkit.entity.*;
import org.bukkit.inventory.ItemStack;

public class IntegrationTest {
    static class Base implements Entity {
        final Set<String> tags = new HashSet<String>(); boolean removed;
        public Set<String> getScoreboardTags(){return tags;}
        public boolean addScoreboardTag(String s){return tags.add(s);}
        public void remove(){removed=true;}
    }
    static class Mob extends Base implements LivingEntity {
        final EntityType type; Mob(EntityType t){type=t;} public EntityType getType(){return type;}
    }
    static class Person extends Mob implements Player { Person(){super(EntityType.ZOMBIE);} }
    static class Drop extends Base implements Item {
        final ItemStack stack; Drop(Material material){stack=new ItemStack(material);} public ItemStack getItemStack(){return stack;}
    }
    static void set(Object obj,String name,Object val)throws Exception { Field f=obj.getClass().getDeclaredField(name); f.setAccessible(true); f.set(obj,val); }
    static Object call(Object obj,String name)throws Exception { Method m=obj.getClass().getDeclaredMethod(name); m.setAccessible(true); return m.invoke(obj); }
    static void check(boolean condition, String message){if(!condition)throw new AssertionError(message);}
    public static void main(String[] args) throws Exception {
        Mob boss=new Mob(EntityType.ZOMBIE); boss.addScoreboardTag("voidpe.lmboss.protected");
        Mob ordinary=new Mob(EntityType.ZOMBIE); Mob excluded=new Mob(EntityType.VILLAGER);
        Person player=new Person(); Drop dirt=new Drop(Material.DIRT); Drop diamond=new Drop(Material.DIAMOND);
        final List<Entity> entities=Arrays.<Entity>asList(boss, ordinary, excluded, player, dirt, diamond);
        Bukkit.worlds=Collections.<World>singletonList(new World(){public List<Entity> getEntities(){return entities;}});
        Object plugin=Class.forName("com.svortex.timeclear.SvortexTimeClear").getConstructor().newInstance();
        set(plugin,"includedWorlds",Collections.emptyList()); set(plugin,"excludedMobs",Arrays.asList("VILLAGER"));
        set(plugin,"excludedItems",Arrays.asList("DIAMOND")); set(plugin,"clearMobs",true);set(plugin,"clearItems",true);
        set(plugin,"cleanupMessages",Arrays.asList("Очищено: {items} предметов и {mobs} мобов!")); set(plugin,"playSounds",false);
        int[] count=(int[])call(plugin,"countEntities");
        check(count[0]==2 && count[1]==2,"counts should exclude player and boss, not ordinary or excluded mobs: "+Arrays.toString(count));
        call(plugin,"performCleanup");
        check(!boss.removed,"boss removed"); check(ordinary.removed,"ordinary mob not removed");
        check(!excluded.removed,"excluded villager removed"); check(!player.removed,"player removed");
        check(dirt.removed && !diamond.removed,"item cleanup/exclusion changed");
        check(Bukkit.message.contains("1 предметов") && Bukkit.message.contains("1 мобов"),"incorrect broadcast: "+Bukkit.message);
        ordinary.removed=false; dirt.removed=false;
        set(plugin,"clearMobs",false); set(plugin,"clearItems",false); call(plugin,"performCleanup");
        check(!ordinary.removed && !dirt.removed && !boss.removed,"disabled cleanup flags ignored");
        System.out.println("Patched cleaner: boss skipped and not counted; normal mob/item removed; player, exclusions and disabled flags preserved; counts correct");
    }
}
