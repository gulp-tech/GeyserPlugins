package ru.voidpe.nametag;

import java.lang.reflect.Method;
import java.util.UUID;
import org.bukkit.plugin.Plugin;

/** Lookup through public LuckPerms interfaces, without assuming plugin implementation classes. */
final class RankLookup {
    private final Object api;
    private final Method users, groups, userById, groupByName, primary, display, cachedData, metaData, prefix;
    record Rank(String value, boolean prefix) {}
    RankLookup(Plugin luckPerms) throws ReflectiveOperationException {
        ClassLoader loader = luckPerms.getClass().getClassLoader();
        Class<?> provider=Class.forName("net.luckperms.api.LuckPermsProvider", true, loader);
        Class<?> apiClass=Class.forName("net.luckperms.api.LuckPerms", true, loader);
        Class<?> userManager=Class.forName("net.luckperms.api.model.user.UserManager", true, loader);
        Class<?> groupManager=Class.forName("net.luckperms.api.model.group.GroupManager", true, loader);
        Class<?> user=Class.forName("net.luckperms.api.model.user.User", true, loader);
        Class<?> group=Class.forName("net.luckperms.api.model.group.Group", true, loader);
        Class<?> cached=Class.forName("net.luckperms.api.cacheddata.CachedDataManager", true, loader);
        Class<?> meta=Class.forName("net.luckperms.api.cacheddata.CachedMetaData", true, loader);
        api=provider.getMethod("get").invoke(null);
        users=apiClass.getMethod("getUserManager"); groups=apiClass.getMethod("getGroupManager");
        userById=userManager.getMethod("getUser",UUID.class); groupByName=groupManager.getMethod("getGroup",String.class);
        primary=user.getMethod("getPrimaryGroup"); display=group.getMethod("getDisplayName");
        cachedData=user.getMethod("getCachedData"); metaData=cached.getMethod("getMetaData"); prefix=meta.getMethod("getPrefix");
    }
    Rank get(UUID uuid) throws ReflectiveOperationException {
        Object u=userById.invoke(users.invoke(api),uuid); if (u==null) return null;
        Object data=cachedData.invoke(u);
        Object meta=data == null ? null : metaData.invoke(data);
        String selected=DisplayPolicy.prefix(meta == null ? null : (String)prefix.invoke(meta));
        if (!selected.isBlank()) return new Rank(selected,true);
        String name=(String)primary.invoke(u); if (name==null || name.isBlank()) return null;
        Object g=groupByName.invoke(groups.invoke(api),name);
        return new Rank(DisplayPolicy.rank(name,g == null ? null : (String)display.invoke(g)), false);
    }
}
