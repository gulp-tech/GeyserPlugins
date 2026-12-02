package ru.musd348.prismec.menu;

import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryClickEvent;

/** Only Q/Control-Q on a locked upgrade slot selects PlayerPoints. */
public final class DropClick {
    private DropClick() {}
    public static boolean isExperienceClick(InventoryClickEvent event) {
        ClickType click = event.getClick();
        return click == ClickType.LEFT || click == ClickType.RIGHT;
    }
    public static boolean isDrop(InventoryClickEvent event) {
        ClickType click = event.getClick();
        return click == ClickType.DROP || click == ClickType.CONTROL_DROP;
    }
}
