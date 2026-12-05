package ru.voidpe.nametag;
import java.util.*;
import org.bukkit.plugin.Plugin;
import net.luckperms.api.*;
import net.luckperms.api.model.user.*;
import net.luckperms.api.model.group.*;
public class RankLookupTest {
 static class FakePlugin implements Plugin {public boolean isEnabled(){return true;}}
 public static void main(String[] args) throws Exception {
  final UUID id=UUID.randomUUID();
  LuckPermsProvider.instance=new LuckPerms() {
   public UserManager getUserManager(){return uuid->uuid.equals(id)?()->"newgroup":null;}
   public GroupManager getGroupManager(){return name->()->"&dНовый ранг";}
  };
  RankLookup lookup=new RankLookup(new FakePlugin());
  if(!lookup.get(id).equals(new RankLookup.Rank("Новый ранг",false)))throw new AssertionError("display name lookup");
  if(lookup.get(UUID.randomUUID())!=null)throw new AssertionError("missing user");
  LuckPermsProvider.instance=new LuckPerms() {
   public UserManager getUserManager(){return uuid->()->"newgroup";}
   public GroupManager getGroupManager(){return name->null;}
  };
  lookup=new RankLookup(new FakePlugin());
  if(!lookup.get(id).equals(new RankLookup.Rank("newgroup",false)))throw new AssertionError("unknown group fallback");
  LuckPermsProvider.instance=new LuckPerms() {
   public UserManager getUserManager(){return uuid->new User(){public String getPrimaryGroup(){return "owner";}public net.luckperms.api.cacheddata.CachedDataManager getCachedData(){return ()->()->"&f\ue301&r ";}};}
   public GroupManager getGroupManager(){return name->()->"OWNER";}
  };
  lookup=new RankLookup(new FakePlugin());
  if(!lookup.get(id).equals(new RankLookup.Rank("§f\ue301§r",true)))throw new AssertionError("actual prefix and private glyph");
  System.out.println("LuckPerms reflection: loaded user, display name, missing user and unknown group fallback passed");
 }
}
