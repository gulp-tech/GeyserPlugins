package ru.voidpe.nametag;
import java.lang.reflect.*;import java.util.UUID;import org.bukkit.plugin.Plugin;
public class RealLuckPermsTest {
 static Object proxy(Class<?> c,java.util.function.BiFunction<String,Object[],Object> f){return Proxy.newProxyInstance(c.getClassLoader(),new Class[]{c},(o,m,a)->f.apply(m.getName(),a));}
 static class P implements Plugin {public boolean isEnabled(){return true;}}
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args)throws Exception {
  Class<?> api=Class.forName("net.luckperms.api.LuckPerms"), provider=Class.forName("net.luckperms.api.LuckPermsProvider"), users=Class.forName("net.luckperms.api.model.user.UserManager"), user=Class.forName("net.luckperms.api.model.user.User"), cached=Class.forName("net.luckperms.api.cacheddata.CachedDataManager"), meta=Class.forName("net.luckperms.api.cacheddata.CachedMetaData"),groups=Class.forName("net.luckperms.api.model.group.GroupManager");
  Object md=proxy(meta,(n,a)->n.equals("getPrefix")?"&f\ue301&r ":null);
  Object ca=proxy(cached,(n,a)->n.equals("getMetaData")?md:null);
  Object u=proxy(user,(n,a)->n.equals("getCachedData")?ca:n.equals("getPrimaryGroup")?"owner":null);
  Object um=proxy(users,(n,a)->n.equals("getUser")?u:null),gm=proxy(groups,(n,a)->null);
  Object lp=proxy(api,(n,a)->n.equals("getUserManager")?um:n.equals("getGroupManager")?gm:null);
  Field f=provider.getDeclaredField("instance");f.setAccessible(true);f.set(null,lp);
  var found=new RankLookup(new P()).get(UUID.randomUUID());
  check(found.equals(new RankLookup.Rank("§f\ue301§r",true)));
  System.out.println("PASS RankLookup against real LuckPerms API 5.5.81 with proxy data");
 }
}
