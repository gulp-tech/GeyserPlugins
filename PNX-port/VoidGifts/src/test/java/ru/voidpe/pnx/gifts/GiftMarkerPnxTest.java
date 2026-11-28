package ru.voidpe.pnx.gifts;

import org.powernukkitx.item.Item;
import org.powernukkitx.nbt.tag.CompoundTag;
import org.powernukkitx.utils.ItemHelper;
import java.nio.file.*;
import java.util.Comparator;

/** In-server item NBT round-trip; does not claim a real placement/client test. */
public final class GiftMarkerPnxTest {
    public static void run() throws Exception {
        Path dir=Files.createTempDirectory("gift-marker-pnx-");
        try {
            GiftMarker marker=GiftMarker.open(dir.resolve("key"),true);
            Item head=Item.get("minecraft:player_head",0,1);
            check(!head.isNull(),"player head is registered");
            head.setCustomBlockData(marker.make("present"));
            Item restored=ItemHelper.read(ItemHelper.write(head));
            check(marker.verify(restored.getCustomBlockData()).orElseThrow().equals("present"),"item NBT roundtrip");
            // BlockHead.place copies custom block data into the new skull's tag.
            CompoundTag skull=new CompoundTag();
            for(var entry:restored.getCustomBlockData().getEntrySet()) skull.put(entry.getKey(),entry.getValue().copy());
            check(marker.verify(skull).orElseThrow().equals("present"),"copied skull metadata");
            skull.putString("voidpe_gift_type","other");
            check(marker.verify(skull).isEmpty(),"modified skull metadata rejected");
        } finally { try(var walk=Files.walk(dir)) { for(Path p:walk.sorted(Comparator.reverseOrder()).toList()) Files.deleteIfExists(p); } }
    }
    private static void check(boolean value,String message) { if(!value) throw new AssertionError(message); }
}
