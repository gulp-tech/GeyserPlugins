package ru.voidpe.pnx.gifts;

import org.powernukkitx.Player;
import org.powernukkitx.item.Item;
import org.powernukkitx.plugin.Plugin;
import java.io.IOException;
import java.util.*;
import java.util.function.Supplier;

/** Experimental opt-in inventory menu for editing the PNX loot store; not for production. */
public final class GiftLootMenu {
    private static final int PAGE_SIZE=45;
    private final Plugin plugin;
    private final GiftLootStore store;
    private final Supplier<List<String>> types;
    private enum View { TYPES, LOOT, CHANCE }

    public GiftLootMenu(Plugin plugin, GiftLootStore store, Supplier<List<String>> types) {
        this.plugin=Objects.requireNonNull(plugin); this.store=Objects.requireNonNull(store); this.types=Objects.requireNonNull(types);
    }
    public boolean open(Player player) {
        if (!player.hasPermission("voidgifts.admin")) { player.sendMessage("§cНет прав для настройки подарков."); return false; }
        if (player.getTopWindow().isPresent()) { player.sendMessage("§cСначала закройте открытое меню."); return false; }
        Session session=new Session(player);
        try { session.render(); }
        catch (IOException | RuntimeException e) { player.sendMessage("§cЛут недоступен: " + e.getMessage()); return false; }
        if (player.addWindow(session.chest)==-1) { player.sendMessage("§cНе удалось открыть меню подарков."); return false; }
        return true;
    }
    private final class Session {
        private final Player player;
        private final GuardedGiftChest chest;
        private View view=View.TYPES;
        private String type;
        private UUID rewardId;
        private int page;
        private final Map<Integer,String> typeSlots=new HashMap<>();
        private final Map<Integer,UUID> rewardSlots=new HashMap<>();
        Session(Player player) { this.player=player; this.chest=new GuardedGiftChest(plugin,player,this::click); }
        private List<String> availableTypes() { return List.copyOf(new LinkedHashSet<>(types.get())); }
        private void render() throws IOException {
            chest.nextGeneration(); chest.clearAll(); typeSlots.clear(); rewardSlots.clear();
            if (view==View.TYPES) renderTypes();
            else if (view==View.LOOT) renderLoot();
            else renderChance();
            if (chest.active()) chest.sendContents(player);
        }
        private void renderTypes() {
            List<String> all=availableTypes(); page=page(page,all.size()); int start=page*PAGE_SIZE;
            for (int i=start;i<Math.min(start+PAGE_SIZE,all.size());i++) {
                String value=all.get(i); int slot=i-start; typeSlots.put(slot,value);
                chest.setItem(slot,button("minecraft:chest","§f"+value,"§eНажмите для настройки лута"));
            }
            if(page>0) chest.setItem(45,button("minecraft:arrow","§eПредыдущая страница"));
            chest.setItem(49,button("minecraft:book","§eВыберите тип подарка"));
            if(start+PAGE_SIZE<all.size()) chest.setItem(53,button("minecraft:arrow","§eСледующая страница"));
        }
        private void renderLoot() throws IOException {
            if(!availableTypes().contains(type)) { view=View.TYPES; page=0; renderTypes(); return; }
            List<GiftLootStore.Reward> all=store.rewards(type); page=page(page,all.size()); int start=page*PAGE_SIZE;
            for(int i=start;i<Math.min(start+PAGE_SIZE,all.size());i++) {
                var reward=all.get(i); int slot=i-start; rewardSlots.put(slot,reward.id()); Item icon=reward.stored();
                List<String> lore=new ArrayList<>(Arrays.asList(icon.getLore())); lore.add("§8────────────");
                lore.add("§eШанс: §f"+format(reward.chance())); lore.add("§7Нажмите для настройки или удаления"); icon.setLore(lore.toArray(String[]::new));
                icon.autoAssignStackNetworkId(); chest.setItem(slot,icon);
            }
            chest.setItem(45,button("minecraft:arrow","§eНазад к подаркам"));
            if(page>0) chest.setItem(48,button("minecraft:arrow","§eПредыдущая страница"));
            chest.setItem(49,button("minecraft:book","§eДобавление предмета","§7Нажмите предмет в своём инвентаре.","§7Предмет будет скопирован с количеством."));
            if(start+PAGE_SIZE<all.size()) chest.setItem(50,button("minecraft:arrow","§eСледующая страница"));
        }
        private void renderChance() throws IOException {
            var found=store.rewards(type).stream().filter(r -> r.id().equals(rewardId)).findFirst();
            if(found.isEmpty()) { view=View.LOOT; renderLoot(); return; }
            Item icon=found.get().stored(); icon.autoAssignStackNetworkId(); chest.setItem(13,icon);
            chest.setItem(10,button("minecraft:red_stained_glass_pane","§c-10%")); chest.setItem(11,button("minecraft:red_stained_glass_pane","§c-1%"));
            chest.setItem(15,button("minecraft:lime_stained_glass_pane","§a+1%")); chest.setItem(16,button("minecraft:lime_stained_glass_pane","§a+10%"));
            chest.setItem(22,button("minecraft:barrier","§cУдалить награду")); chest.setItem(31,button("minecraft:arrow","§eНазад к луту"));
            chest.setItem(40,button("minecraft:book","§eШанс: §f"+format(found.get().chance())));
        }
        private void click(GuardedGiftChest current, GuardedGiftChest.Source source, int slot, Item item) {
            if(!current.active()) return;
            try {
                if(view!=View.TYPES && !availableTypes().contains(type)) {
                    view=View.TYPES; page=0; render(); return;
                }
                if(view==View.LOOT && source==GuardedGiftChest.Source.PLAYER) {
                    if(!availableTypes().contains(type)) { view=View.TYPES; page=0; render(); return; }
                    store.add(type,item); player.sendMessage("§aПредмет скопирован в лут с шансом 100%.");
                    page=page(Integer.MAX_VALUE,store.rewards(type).size()); render(); return;
                }
                if(source!=GuardedGiftChest.Source.MENU) return;
                if(view==View.TYPES) {
                    String selected=typeSlots.get(slot);
                    if(selected!=null && availableTypes().contains(selected)) { type=selected; page=0; view=View.LOOT; }
                    else if(slot==45 && page>0) page--;
                    else if(slot==53 && (long)(page+1)*PAGE_SIZE<availableTypes().size()) page++;
                    else return;
                } else if(view==View.LOOT) {
                    UUID selected=rewardSlots.get(slot);
                    if(selected!=null) { rewardId=selected; view=View.CHANCE; }
                    else if(slot==45) { view=View.TYPES; page=0; }
                    else if(slot==48 && page>0) page--;
                    else if(slot==50 && (long)(page+1)*PAGE_SIZE<store.rewards(type).size()) page++;
                    else return;
                } else {
                    if(slot==31) view=View.LOOT;
                    else if(slot==22) { if(!store.remove(type,rewardId)) player.sendMessage("§cНаграда уже удалена."); view=View.LOOT; }
                    else {
                        double delta=switch(slot) { case 10 -> -10; case 11 -> -1; case 15 -> 1; case 16 -> 10; default -> 0; };
                        if(delta==0) return;
                        var reward=store.rewards(type).stream().filter(r -> r.id().equals(rewardId)).findFirst();
                        if(reward.isEmpty()) view=View.LOOT;
                        else store.setChance(type,rewardId,reward.get().chance()+delta);
                    }
                }
                render();
            } catch(IOException | RuntimeException e) {
                player.sendMessage("§cОшибка меню или данных подарков; проверьте лог сервера.");
                plugin.getLogger().error("Ошибка меню подарков: "+e.getMessage());
                if (player.getTopWindow().orElse(null)==chest) player.removeWindow(chest);
            }
        }
    }
    static int page(int requested,int size) { return Math.max(0,Math.min(requested,Math.max(0,(size-1)/PAGE_SIZE))); }
    private static String format(double value) { return String.format(Locale.ROOT,value==Math.rint(value)?"%.0f%%":"%.1f%%",value); }
    private static Item button(String id,String name,String... lore) {
        Item item=Item.get(id); if(item.isNull()) throw new IllegalStateException("Предмет меню не найден: "+id);
        item.setCustomName(name); item.setLore(lore); item.autoAssignStackNetworkId(); return item;
    }
}
