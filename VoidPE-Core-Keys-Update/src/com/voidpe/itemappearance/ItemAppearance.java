package com.voidpe.itemappearance;

import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.EntityPickupItemEvent;
import org.bukkit.event.entity.ItemSpawnEvent;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/** Applies appearance tags on access, never edits a loot config or unrelated item. */
public final class ItemAppearance extends JavaPlugin implements Listener {
    private NamespacedKey coreKey;
    private NamespacedKey keyKey;
    private NamespacedKey talismanTypeKey;
    private NamespacedKey talismanIdKey;

    @Override public void onEnable() {
        coreKey = new NamespacedKey("lmenchanted", "upgrade_core");
        keyKey = new NamespacedKey("lmstash", "case_key");
        talismanTypeKey = new NamespacedKey("lmtalisman", "item_type");
        talismanIdKey = new NamespacedKey("lmtalisman", "talisman_id");
        getServer().getPluginManager().registerEvents(this, this);
        // Main thread, only inventories of online players and their open views.
        // Also catches GUIs which fill an inventory after it was opened.
        getServer().getScheduler().runTaskTimer(this, () -> {
            for (Player player : Bukkit.getOnlinePlayers()) scanPlayer(player);
        }, 1L, 10L);
    }

    private ItemStack update(ItemStack item) {
        if (item == null) return null;
        Material type = item.getType();
        if (type != Material.PLAYER_HEAD && type != Material.TRIPWIRE_HOOK && type != Material.TOTEM_OF_UNDYING) return null;
        if (!item.hasItemMeta()) return null;
        ItemMeta meta = item.getItemMeta();
        if (meta == null) return null;
        PersistentDataContainer pdc = meta.getPersistentDataContainer();
        Byte flag = type == Material.PLAYER_HEAD ? pdc.get(coreKey, PersistentDataType.BYTE) : null;
        String key = type == Material.TRIPWIRE_HOOK ? pdc.get(keyKey, PersistentDataType.STRING) : null;
        String itemType = type == Material.TOTEM_OF_UNDYING ? pdc.get(talismanTypeKey, PersistentDataType.STRING) : null;
        String talismanId = type == Material.TOTEM_OF_UNDYING ? pdc.get(talismanIdKey, PersistentDataType.STRING) : null;
        Integer current = meta.hasCustomModelData() ? Integer.valueOf(meta.getCustomModelData()) : null;
        int target = ModelDecision.target(type.name(), flag, key, itemType, talismanId, current);
        if (target == 0 || current != null) return null;
        ItemStack copy = item.clone();
        meta.setCustomModelData(Integer.valueOf(target));
        copy.setItemMeta(meta);
        return copy;
    }

    private void scan(Inventory inventory) {
        if (inventory == null) return;
        for (int slot = 0; slot < inventory.getSize(); slot++) {
            ItemStack replacement = update(inventory.getItem(slot));
            if (replacement != null) inventory.setItem(slot, replacement);
        }
    }

    private void scanPlayer(Player player) {
        if (!player.isOnline()) return;
        scan(player.getInventory());
        scan(player.getOpenInventory().getTopInventory());
        ItemStack cursor = update(player.getItemOnCursor());
        if (cursor != null) player.setItemOnCursor(cursor);
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onInventoryOpen(InventoryOpenEvent event) {
        // Other listeners may fill the GUI during open; inspect it next tick.
        if (event.getPlayer() instanceof Player) {
            Player player = (Player) event.getPlayer();
            getServer().getScheduler().runTask(this, () -> scanPlayer(player));
        }
    }
    @EventHandler(priority = EventPriority.MONITOR)
    public void onJoin(PlayerJoinEvent event) {
        Player player = event.getPlayer();
        getServer().getScheduler().runTask(this, () -> scanPlayer(player));
    }
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onItemSpawn(ItemSpawnEvent event) {
        Item entity = event.getEntity();
        getServer().getScheduler().runTask(this, () -> {
            if (!entity.isValid()) return;
            ItemStack replacement = update(entity.getItemStack());
            if (replacement != null) entity.setItemStack(replacement);
        });
    }
    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onPickup(EntityPickupItemEvent event) {
        Item entity = event.getItem();
        ItemStack replacement = update(entity.getItemStack());
        if (replacement != null) entity.setItemStack(replacement);
    }
}
