package ru.voidpe.pnx.gifts;

import org.cloudburstmc.protocol.bedrock.data.inventory.ContainerEnumName;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.request.ItemStackRequestSlotInfo;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.request.action.TakeAction;
import org.powernukkitx.Player;
import org.powernukkitx.event.inventory.ItemStackRequestActionEvent;
import org.powernukkitx.inventory.Inventory;
import org.powernukkitx.inventory.fake.FakeInventory;
import org.powernukkitx.inventory.fake.FakeInventoryType;
import org.powernukkitx.item.Item;
import org.powernukkitx.plugin.Plugin;
import java.util.Objects;

/**
 * A single-viewer virtual chest. All supported stack actions are rejected,
 * including actions affecting the player inventory, while this menu is open.
 * Only a validated TAKE to the cursor becomes a deferred read-only click.
 * Requires real Bedrock transaction and duplication testing before deployment.
 */
final class GuardedGiftChest extends FakeInventory {
    enum Source { MENU, PLAYER }
    interface ClickHandler { void click(GuardedGiftChest chest, Source source, int slot, Item snapshot); }
    private final Plugin plugin;
    private final Player owner;
    private final ClickHandler clicks;
    private boolean closed;
    private int generation;

    GuardedGiftChest(Plugin plugin, Player owner, ClickHandler clicks) {
        super(FakeInventoryType.DOUBLE_CHEST, "§8Подарки");
        this.plugin=Objects.requireNonNull(plugin); this.owner=Objects.requireNonNull(owner); this.clicks=Objects.requireNonNull(clicks);
        setOnCloseHandler(p -> { closed=true; generation++; });
    }
    boolean isOwner(Player player) { return owner==player; }
    void nextGeneration() { generation++; }
    boolean active() { return !closed && plugin.isEnabled() && owner.isOnline() && owner.hasPermission("voidgifts.admin") && owner.getTopWindow().orElse(null)==this; }

    static boolean rejectRequest(ItemStackRequestActionEvent event) {
        boolean previouslyBlocked=event.isCancelled() || event.getResponse()!=null;
        // PNX calls FakeInventory.handle after regular event listeners. Always
        // replace a response with an error, even if another listener set success.
        event.setCancelled(); event.setResponse(event.getContext().error());
        return !previouslyBlocked;
    }
    @Override public void handle(ItemStackRequestActionEvent event) {
        boolean canClick=rejectRequest(event);
        if (!canClick || event.getPlayer()!=owner || !active() || event.getContext().getCurrentActionIndex()!=0 || event.getContext().getItemStackRequest().getActions().length!=1 || !owner.getCursorInventory().getItem(0).isNull() || !(event.getAction() instanceof TakeAction action)) return;
        ItemStackRequestSlotInfo from=action.getSource(), to=action.getDestination();
        if (from==null || to==null || from.getFullContainerName()==null || to.getFullContainerName()==null) return;
        if (from.getFullContainerName().getDynamicID()!=null || to.getFullContainerName().getDynamicID()!=null || to.getFullContainerName().getContainerName()!=ContainerEnumName.CURSOR_CONTAINER || to.getSlot()!=0) return;
        ContainerEnumName sourceType=from.getFullContainerName().getContainerName();
        Source source;
        Inventory inv;
        if (sourceType==ContainerEnumName.LEVEL_ENTITY_CONTAINER) { source=Source.MENU; inv=this; }
        else if (sourceType==ContainerEnumName.INVENTORY_CONTAINER || sourceType==ContainerEnumName.HOTBAR_CONTAINER || sourceType==ContainerEnumName.COMBINED_HOTBAR_AND_INVENTORY_CONTAINER) { source=Source.PLAYER; inv=owner.getInventory(); }
        else return;
        int slot=inv.fromNetworkSlot(from.getSlot());
        if (slot<0 || slot>=inv.getSize()) return;
        Item item=inv.getItem(slot);
        if (item==null || item.isNull() || item.getNetId()==null || item.getNetId()<=0 || from.getStackNetworkId()!=item.getNetId() || action.getAmount()<1 || action.getAmount()>item.getCount()) return;
        Item snapshot=item.clone(); int expectedId=item.getNetId(), expectedGeneration=generation;
        plugin.getServer().getScheduler().scheduleTask(plugin, () -> {
            if (!active() || expectedGeneration!=generation || !owner.getCursorInventory().getItem(0).isNull()) return;
            Item current=inv.getItem(slot);
            if (current==null || current.getNetId()==null || current.getNetId()!=expectedId || !current.equalsExact(snapshot)) return;
            clicks.click(this,source,slot,snapshot.clone());
        });
    }
}
