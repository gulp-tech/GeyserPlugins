package isolatedprobe;

import java.lang.reflect.Proxy;
import java.util.*;
import org.bukkit.*;
import org.bukkit.block.Block;
import org.bukkit.entity.Player;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.inventory.*;
import org.bukkit.plugin.java.JavaPlugin;
import ru.voidpe.items.VoidItems;
import ru.voidpe.items.ItemsService;
import ru.voidpe.items.CustomItem;

public final class Probe extends JavaPlugin {
 private int passed=0,failed=0;
 private void check(boolean ok,String name){ if(ok){passed++;getLogger().info("PROBE PASS "+name);}else{failed++;getLogger().severe("PROBE FAIL "+name);} }
 @Override public void onEnable(){getServer().getScheduler().runTask(this,()->{try{runTests();}catch(Throwable e){failed++;getLogger().severe("PROBE EXCEPTION "+e);e.printStackTrace();}getLogger().info("PROBE RESULT passed="+passed+" failed="+failed);});}
 private Player fakePlayer(boolean admin){return (Player)Proxy.newProxyInstance(Player.class.getClassLoader(),new Class<?>[]{Player.class},(o,m,a)->{
   if(m.getName().equals("hasPermission"))return admin;
   if(m.getName().equals("getName"))return admin?"TestAdmin":"TestPlayer";
   if(m.getReturnType()==boolean.class)return false;
   if(m.getReturnType()==int.class)return 0;
   if(m.getReturnType()==long.class)return 0L;
   if(m.getReturnType()==float.class)return 0f;
   if(m.getReturnType()==double.class)return 0d;
   return null;
  });}
 private void runTests() throws Exception {
  VoidItems plug=(VoidItems)getServer().getPluginManager().getPlugin("VoidItems");
  ItemsService service=plug.service();
  for(String id:List.of("pot_berserk","pot_warrior","pot_runner","pot_tank")) {
   CustomItem def=service.byId(id); ItemStack full=service.createItem(def,64); ItemStack single=service.createItem(def,1);
   check(full.getAmount()==64 && full.getMaxStackSize()==64 && ("voiditems:"+id).equals(full.getItemMeta().getItemModel().toString()) && id.equals(service.identify(full)),id+" metadata+count");
   Inventory chest=Bukkit.createInventory(null,27); Map<Integer,ItemStack> rest=chest.addItem(full.clone()); check(rest.isEmpty()&&chest.getItem(0).getAmount()==64,id+" insert64");
   Map<Integer,ItemStack> removed=chest.removeItem(single.clone()); check(removed.isEmpty()&&chest.getItem(0).getAmount()==63&&service.identify(chest.getItem(0)).equals(id),id+" remove1 preserves id");
  }
  org.bukkit.plugin.Plugin city=getServer().getPluginManager().getPlugin("VoidWardenCity");
  java.lang.reflect.Method refill=city.getClass().getDeclaredMethod("refill",Inventory.class,Player.class);refill.setAccessible(true);
  int low=0,min=27,max=0,total=0; Map<String,Integer> totals=new HashMap<>();
  for(int n=0;n<300;n++) { Inventory c=Bukkit.createInventory(null,27);refill.invoke(city,c,null);int count=0;
   for(ItemStack stack:c.getContents())if(stack!=null&&!stack.getType().isAir()){count++;totals.merge(stack.getType().name(),1,Integer::sum);}
   min=Math.min(min,count); max=Math.max(max,count);total+=count;if(count<5)low++;
  }
  getLogger().info("PROBE LOOT v1.4.4 runs=300 min="+min+" max="+max+" mean="+((double)total/300)+" below5="+low+" top="+totals.entrySet().stream().sorted((a,b)->b.getValue()-a.getValue()).limit(6).toList());
  check(max>0,"warden loot test produced items");
  World w=Bukkit.getWorld("world");
  for(boolean admin:new boolean[]{false,true}){ Block b=w.getBlockAt(0,70,0);Block against=w.getBlockAt(0,69,0);
   BlockPlaceEvent e=new BlockPlaceEvent(b,b.getState(),against,new ItemStack(Material.STONE),fakePlayer(admin),true,EquipmentSlot.HAND);
   getServer().getPluginManager().callEvent(e);check(e.isCancelled()!=admin,"warden city place "+(admin?"admin bypass":"nonadmin blocked"));
  }
  Block b=w.getBlockAt(200,70,0);BlockPlaceEvent e=new BlockPlaceEvent(b,b.getState(),w.getBlockAt(200,69,0),new ItemStack(Material.STONE),fakePlayer(false),true,EquipmentSlot.HAND);getServer().getPluginManager().callEvent(e);check(!e.isCancelled(),"warden outside radius allowed");
 }
}
