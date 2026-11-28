package ru.voidpe.pnx.gifts;

import org.powernukkitx.event.inventory.ItemStackRequestActionEvent;
import org.powernukkitx.inventory.fake.FakeInventory;
import org.powernukkitx.inventory.fake.FakeInventoryType;
import org.powernukkitx.inventory.request.ItemStackRequestContext;
import org.powernukkitx.item.Item;
import java.util.List;

/** Structural and rejection checks only; this is not a real client or a dupe test. */
public final class GiftMenuTest {
    public static void run() {
        check(GiftLootMenu.page(0,0)==0 && GiftLootMenu.page(4,46)==1 && GiftLootMenu.page(-1,500)==0,"pages");
        FakeInventory inv=new FakeInventory(FakeInventoryType.DOUBLE_CHEST,"Тест");
        check(inv.getSize()==54,"double chest size");
        Item item=Item.get("minecraft:diamond",0,3); item.setCustomName("награда");
        check(inv.setItem(0,item),"set menu icon");
        check(inv.getItem(0).equalsExact(item),"menu item snapshot");
        for (String id : List.of("minecraft:chest", "minecraft:arrow", "minecraft:book", "minecraft:red_stained_glass_pane", "minecraft:lime_stained_glass_pane", "minecraft:barrier"))
            check(!Item.get(id).isNull(),"menu icon exists: "+id);
        var context=new ItemStackRequestContext(null);
        var event=new ItemStackRequestActionEvent(null,null,context);
        check(GuardedGiftChest.rejectRequest(event),"fresh event");
        check(event.isCancelled() && event.getResponse()!=null && !event.getResponse().ok(),"reject request");
        var previouslyCancelled=new ItemStackRequestActionEvent(null,null,new ItemStackRequestContext(null));
        previouslyCancelled.setCancelled();
        check(!GuardedGiftChest.rejectRequest(previouslyCancelled) && !previouslyCancelled.getResponse().ok(),"respect earlier cancellation");
        var priorResponse=new ItemStackRequestActionEvent(null,null,new ItemStackRequestContext(null));
        priorResponse.setResponse(priorResponse.getContext().success(List.of()));
        check(!GuardedGiftChest.rejectRequest(priorResponse) && !priorResponse.getResponse().ok(),"overwrite success with error");
        System.out.println("Gift menu structural and request rejection tests passed");
    }
    private static void check(boolean b,String msg) { if(!b) throw new AssertionError(msg); }
}
