import java.util.*;
import org.bukkit.Bukkit;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerCommandSendEvent;
import org.bukkit.event.player.PlayerCommandPreprocessEvent;
import org.bukkit.plugin.Plugin;
import ru.voidpe.geyser.description.DeluxeCommandGuard;

public final class TestGuard {
    static class MockPlayer implements Player {
        boolean op; Set<String> permissions = new HashSet<>(); String message;
        public boolean isOp() { return op; }
        public boolean hasPermission(String permission) { return permissions.contains(permission); }
        public boolean isPermissionSet(String permission) { return permissions.contains(permission); }
        public void sendMessage(String text) { message = text; }
    }
    static void check(boolean ok, String reason) { if (!ok) throw new AssertionError(reason); }
    static void blocks(DeluxeCommandGuard guard, MockPlayer p, String command, boolean expected) {
        PlayerCommandPreprocessEvent e = new PlayerCommandPreprocessEvent(p, command); guard.onCommand(e);
        check(e.isCancelled() == expected, command + " cancelled=" + e.isCancelled());
    }
    static void visible(DeluxeCommandGuard guard, MockPlayer p, boolean expected) {
        List<String> commands = new ArrayList<>(List.of("deluxemenus", "deluxemenu", "dm", "dmenu", "DeluxeMenus:DM", "essentials:dm", "menu", "custom_blocks", "donate"));
        guard.onSend(new PlayerCommandSendEvent(p, commands));
        for (String s : List.of("deluxemenus", "deluxemenu", "dm", "dmenu", "DeluxeMenus:DM")) check(commands.contains(s) == expected, "visibility " + s);
        for (String s : List.of("essentials:dm", "menu", "custom_blocks", "donate")) check(commands.contains(s), "unrelated command removed: " + s);
    }
    public static void main(String[] args) throws Exception {
        final boolean[] registered = {false};
        Bukkit.manager = (Listener listener, Plugin plugin) -> registered[0] = listener instanceof DeluxeCommandGuard;
        DeluxeCommandGuard.install(() -> java.util.logging.Logger.getLogger("TestGuard"));
        check(registered[0], "listener not registered");
        EventHandler pre = DeluxeCommandGuard.class.getMethod("onCommand", PlayerCommandPreprocessEvent.class).getAnnotation(EventHandler.class);
        check(pre != null && pre.priority() == EventPriority.HIGHEST && pre.ignoreCancelled(), "wrong event priority");
        DeluxeCommandGuard guard = new DeluxeCommandGuard();
        MockPlayer player = new MockPlayer(); visible(guard, player, false);
        for (String s : List.of("/dm open menu", "/DM", "/dmenu reload", "/deluxemenus", "/deluxemenu", "/DeluxeMenus:dm\topen menu", "/deluxemenus:deluxemenus list")) blocks(guard, player, s, true);
        for (String s : List.of("/menu", "/custom_blocks", "/dmhelp", "/essentials:dm user text", "/donate")) blocks(guard, player, s, false);
        player.op = true; visible(guard, player, true); blocks(guard, player, "/dm reload", false);
        player.op = false; player.permissions.add("deluxemenus.admin"); visible(guard, player, true); blocks(guard, player, "/deluxemenus reload", false);
        player.permissions.clear(); player.permissions.add("voidpe.deluxemenus.bypass"); visible(guard, player, true); blocks(guard, player, "/dm open", false);
        System.out.println("Guard: ordinary, op, admin, explicit bypass, aliases, namespaces and unrelated commands passed");
    }
}
