package ru.voidpe.pnx.enchants;

import org.powernukkitx.Player;
import org.powernukkitx.command.Command;
import org.powernukkitx.command.CommandSender;
import org.powernukkitx.event.EventPriority;
import org.powernukkitx.event.Listener;
import org.powernukkitx.event.block.BlockBreakEvent;
import org.powernukkitx.item.Item;
import org.powernukkitx.item.enchantment.Enchantment;
import org.powernukkitx.plugin.PluginBase;
import org.powernukkitx.recipe.FurnaceRecipe;
import java.util.ArrayList;
import java.util.List;

/** PNX test-only subset. No drill, magnet, enchanting table or anvil. */
public final class VoidEnchants extends PluginBase implements Listener {
    private static final String TAG = "voidpe_pnx_autosmelt_v1";
    private boolean enabled;
    @Override public void onEnable() {
        saveDefaultConfig(); enabled = getConfig().getBoolean("experimental-enable", false);
        if (enabled) getServer().getPluginManager().registerEvent(BlockBreakEvent.class, this, EventPriority.HIGH,
            (l,e) -> ((VoidEnchants)l).breakBlock((BlockBreakEvent)e), this, true);
        getLogger().warning("EXPERIMENTAL VoidEnchants: autosmelt only=" + enabled + "; no migration, magnet, drill, anvil or protection integration. Do not install on a live server.");
    }
    private void breakBlock(BlockBreakEvent event) {
        Item tool = event.getItem();
        if (tool == null || tool.getNbt() == null || tool.getNbt().getInt(TAG) != 1 || tool.getEnchantment(Enchantment.ID_SILK_TOUCH) != null || event.getPlayer().isCreative()) return;
        List<Item> output = new ArrayList<>();
        for (Item drop : event.getDrops()) {
            if (drop == null || drop.isNull() || drop.getCount() <= 0 || drop.hasNbt()) { output.add(drop); continue; }
            Item input = drop.clone(); input.setCount(1);
            FurnaceRecipe recipe = getServer().getRecipeRegistry().findFurnaceRecipe(input);
            if (recipe == null || recipe.getResult() == null || recipe.getResult().isNull()) { output.add(drop); continue; }
            Item result = recipe.getResult().clone();
            long total = (long) result.getCount() * drop.getCount();
            int max = result.getMaxStackSize();
            // Refuse surprising or malformed recipes rather than lose/duplicate drops.
            if (max <= 0 || total <= 0 || total > 4096) { output.add(drop); continue; }
            while (total > 0) {
                int count = (int) Math.min(total, max);
                Item stack = result.clone(); stack.setCount(count); output.add(stack); total -= count;
            }
        }
        event.setDrops(output.toArray(Item.EMPTY_ARRAY));
    }
    @Override public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (!enabled) { sender.sendMessage("§eVoidEnchants: экспериментальный режим выключен."); return true; }
        if (!sender.hasPermission("voidenchants.admin")) { sender.sendMessage("§cНет прав."); return true; }
        if (!(sender instanceof Player p)) { sender.sendMessage("Команда только для игрока с инструментом в руке."); return true; }
        if (args.length != 2 || !args[0].equalsIgnoreCase("enchant") || !args[1].equalsIgnoreCase("autosmelt")) {
            sender.sendMessage("§7Использование: /vench enchant autosmelt"); return true;
        }
        Item tool = p.getItemInHand();
        if (tool == null || tool.isNull() || !(tool.isPickaxe() || tool.isShovel())) {
            sender.sendMessage("§cВозьмите кирку или лопату в руку."); return true;
        }
        tool = tool.clone(); var nbt = tool.getOrCreateNbt().copy(); nbt.putInt(TAG, 1); tool.setNbt(nbt);
        String loreLine = getConfig().getString("enchant-names.autosmelt", "&6Автоплавка").replace('&', '§');
        if (!loreLine.isBlank()) {
            List<String> lore = new ArrayList<>(java.util.Arrays.asList(tool.getLore()));
            if (!lore.contains(loreLine)) { lore.add(0, loreLine); tool.setLore(lore.toArray(String[]::new)); }
        }
        if (!p.getInventory().setItemInHand(tool)) { sender.sendMessage("§cИнструмент не изменён."); return true; }
        sender.sendMessage("§aАвтоплавка добавлена к инструменту (эксперимент).\n§eМетка PNX не совместима со старой Bukkit-меткой.");
        return true;
    }
}
