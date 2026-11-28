package ru.voidpe.pnx.gifts;
import org.powernukkitx.nbt.tag.CompoundTag;
import java.nio.file.*;
import java.util.Comparator;
public final class GiftMarkerTest {
    public static void main(String[] args) throws Exception {
        Path root=Files.createTempDirectory("gift-marker-");
        try {
            Path key=root.resolve("marker.key"); GiftMarker a=GiftMarker.open(key,true); CompoundTag original=a.make("present");
            check(a.verify(original).orElseThrow().equals("present"));
            check(GiftMarker.open(key,false).verify(original).orElseThrow().equals("present"));
            check(a.verify(new CompoundTag().putString("voidpe_gift_type","present")).isEmpty());
            check(a.verify(original.copy().putString("voidpe_gift_type","other")).isEmpty());
            check(a.verify(original.copy().putString("voidpe_gift_signature","00")).isEmpty());
            check(GiftMarker.open(root.resolve("different.key"),true).verify(original).isEmpty());
            try { GiftMarker.open(root.resolve("missing.key"),false); throw new AssertionError("missing key replaced"); } catch(java.io.IOException expected) {}
            check(!Files.exists(root.resolve("missing.key")));
            Files.write(key,new byte[]{1,2,3});
            try { GiftMarker.open(key,true); throw new AssertionError("invalid key accepted"); } catch(java.io.IOException expected) {}
            check(Files.size(key)==3);
            System.out.println("Gift marker authentication passed");
        } finally { try(var walk=Files.walk(root)) { for(Path p:walk.sorted(Comparator.reverseOrder()).toList()) Files.deleteIfExists(p); } }
    }
    private static void check(boolean b) { if(!b) throw new AssertionError(); }
}
