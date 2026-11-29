package ru.voidpe.pnx.tops;
import java.nio.file.*;
import java.util.*;
import java.io.IOException;
public final class StatsTest {
    static void check(boolean x) { if (!x) throw new AssertionError(); }
    public static void main(String[] args) throws Exception {
        UUID a=UUID.fromString("00000000-0000-0000-0000-000000000001"), b=UUID.fromString("00000000-0000-0000-0000-000000000002");
        Stats first=Stats.empty("Alpha").increment("kills",3).increment("playtime",5), second=Stats.empty("Beta").increment("kills",2);
        var data=Map.of(a,first,b,second);
        check(Stats.top(data,"kills",1).get(0).id().equals(a));
        check(Stats.add(Long.MAX_VALUE-1,10)==Long.MAX_VALUE);
        var file=Files.createTempDirectory("lmtops").resolve("playerdata-pnx.yml"); var store=new StatsStore(file);
        check(store.load().isEmpty()); store.save(data); check(store.load().equals(data));
        for (String bad:List.of("players: [broken\n", "players: wrong\n", "players: []\nother: x\n", "players: [{uuid: bad, name: a, kills: 0, deaths: 0, blocks: 0, playtime: 0}]\n", "players: [{uuid: 00000000-0000-0000-0000-000000000001, name: a, kills: -1, deaths: 0, blocks: 0, playtime: 0}]\n")) {
            Files.writeString(file,bad); try { store.load(); throw new AssertionError("accepted invalid data"); } catch(IOException expected) {}
            check(Files.readString(file).equals(bad));
        }
        System.out.println("StatsTest passed");
    }
}
