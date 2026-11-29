package ru.voidpe.pnx.tops;

import org.cloudburstmc.protocol.bedrock.data.inventory.ContainerEnumName;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.request.action.TakeAction;
import org.powernukkitx.Player;
import org.powernukkitx.event.inventory.ItemStackRequestActionEvent;
import org.powernukkitx.inventory.fake.FakeInventory;
import org.powernukkitx.inventory.fake.FakeInventoryType;
import org.powernukkitx.item.Item;
import java.util.*;
import java.util.function.Function;

/** A read-only, single-viewer experimental chest. Never trusts a client-side icon. */
final class TopMenu {
    private final LMtops plugin;
    private final Function<String,List<Stats.Entry>> standings;
    private final Map<UUID,Chest> sessions=new HashMap<>();
    TopMenu(LMtops plugin,Function<String,List<Stats.Entry>> standings) { this.plugin=plugin; this.standings=standings; }
    void filterResponse(org.powernukkitx.event.server.PacketSendEvent event) {
        if (event.getPacket() instanceof org.cloudburstmc.protocol.bedrock.packet.ItemStackResponsePacket packet
            && event.getPlayer().getTopWindow().orElse(null) instanceof Chest chest
            && chest.owner==event.getPlayer()) ChestResponseFilter.filter(packet);
    }
    void open(Player player) {
        if (player.getTopWindow().isPresent()) { player.sendMessage("§cСначала закройте открытое меню."); return; }
        Chest chest=new Chest(player);
        try { chest.render(null); }
        catch (RuntimeException e) { plugin.getLogger().error("Top menu render failed: "+e.getMessage()); player.sendMessage("§cНе удалось открыть топ."); return; }
        if (player.addWindow(chest)==-1) { player.sendMessage("§cНе удалось открыть топ."); return; }
        sessions.put(player.getUniqueId(),chest);
    }
    void closeAll() {
        for (Chest chest : List.copyOf(sessions.values())) {
            if (chest.owner.getTopWindow().orElse(null)==chest) chest.owner.removeWindow(chest);
        }
        sessions.clear();
    }
    private static Item icon(String id,String title,String... lore) {
        Item item=Item.get(id); if (item.isNull()) throw new IllegalStateException("Unknown menu item "+id);
        item.setCustomName(title); item.setLore(lore); item.autoAssignStackNetworkId(); return item;
    }
    private final class Chest extends FakeInventory {
        private final Player owner;
        private String field;
        private int generation;
        private boolean closed;
        Chest(Player owner) {
            super(FakeInventoryType.DOUBLE_CHEST,"§6Топы сервера"); this.owner=owner;
            setOnCloseHandler(p -> { closed=true; generation++; sessions.remove(owner.getUniqueId(),this); });
        }
        boolean active() { return !closed && plugin.isEnabled() && owner.isOnline() && owner.hasPermission("lmtops.use") && owner.getTopWindow().orElse(null)==this; }
        void render(String next) {
            generation++; field=next; clearAll();
            if (field==null) {
                setItem(11,icon("minecraft:barrier","§7Баланс недоступен"));
                setItem(12,icon("minecraft:diamond_sword","§cТоп по убийствам","§7Нажмите для просмотра"));
                setItem(13,icon("minecraft:bone","§7Топ по смертям","§7Нажмите для просмотра"));
                setItem(14,icon("minecraft:barrier","§7Осколки недоступны"));
                setItem(15,icon("minecraft:diamond_pickaxe","§bТоп по блокам","§7Нажмите для просмотра"));
                setItem(16,icon("minecraft:clock","§6Топ по времени","§7Нажмите для просмотра"));
            } else {
                int[] slots={10,11,12,13,14,15,16,19,20,21};
                List<Stats.Entry> entries=standings.apply(field);
                for(int i=0;i<Math.min(entries.size(),slots.length);i++) {
                    var e=entries.get(i); String name=e.stats().name().isBlank()?e.id().toString():e.stats().name();
                    setItem(slots[i],icon("minecraft:paper","§e#"+(i+1)+" §f"+name,"§7Результат: §a"+e.stats().value(field)+(field.equals("playtime")?" сек.":"")));
                }
                setItem(49,icon("minecraft:barrier","§cНазад"));
            }
            if (active()) sendContents(owner);
        }
        @Override public void handle(ItemStackRequestActionEvent event) {
            boolean wasBlocked=event.isCancelled() || event.getResponse()!=null;
            event.setCancelled(); event.setResponse(event.getContext().error());
            if (wasBlocked || event.getPlayer()!=owner || !active() || event.getContext().getCurrentActionIndex()!=0
                || event.getContext().getItemStackRequest().getActions().length!=1 || !(event.getAction() instanceof TakeAction take)
                || owner.getCursorInventory().getItem(0).isNull()==false) return;
            var from=take.getSource(); var to=take.getDestination();
            if(from==null || to==null || from.getFullContainerName()==null || to.getFullContainerName()==null
                || from.getFullContainerName().getDynamicID()!=null || to.getFullContainerName().getDynamicID()!=null
                || from.getFullContainerName().getContainerName()!=ContainerEnumName.LEVEL_ENTITY_CONTAINER
                || to.getFullContainerName().getContainerName()!=ContainerEnumName.CURSOR_CONTAINER || to.getSlot()!=0) return;
            int slot=fromNetworkSlot(from.getSlot()); if(slot<0 || slot>=getSize()) return;
            Item current=getItem(slot);
            if(current==null || current.isNull() || current.getNetId()==null || current.getNetId()<=0
                || from.getStackNetworkId()!=current.getNetId() || take.getAmount()!=1 || current.getCount()!=1) return;
            Item snapshot=current.clone(); int expectedId=current.getNetId(), expectedGeneration=generation;
            plugin.getServer().getScheduler().scheduleTask(plugin,()->{
                if(!active() || generation!=expectedGeneration || !owner.getCursorInventory().getItem(0).isNull()) return;
                Item item=getItem(slot);
                if(item==null || item.getNetId()==null || item.getNetId()!=expectedId || !item.equalsExact(snapshot)) return;
                if(field!=null && slot==49) render(null);
                else if(field==null) {
                    String chosen=switch(slot) { case 12 -> "kills"; case 13 -> "deaths"; case 15 -> "blocks"; case 16 -> "playtime"; default -> null; };
                    if(chosen!=null) render(chosen);
                }
            });
        }
    }
}
