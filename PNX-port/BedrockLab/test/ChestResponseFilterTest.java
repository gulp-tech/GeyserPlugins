package ru.voidpe.bedrocklab;

import org.cloudburstmc.protocol.bedrock.data.inventory.ContainerEnumName;
import org.cloudburstmc.protocol.bedrock.data.inventory.FullContainerName;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.response.ItemStackNetResult;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.response.ItemStackResponseContainerInfo;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.response.ItemStackResponseInfo;
import org.cloudburstmc.protocol.bedrock.data.payload.inventory.net.ItemStackRequestId;
import org.cloudburstmc.protocol.bedrock.packet.ItemStackResponsePacket;
import java.util.List;

/** Pure packet transformation tests for both independent plugin implementations. */
public final class ChestResponseFilterTest {
    static ItemStackResponseInfo response(ItemStackNetResult result, int id, boolean withContainer) {
        var name=ContainerEnumName.CURSOR_CONTAINER;
        var containers=withContainer ? List.of(new ItemStackResponseContainerInfo(name,List.of(),new FullContainerName(name,null))) : List.<ItemStackResponseContainerInfo>of();
        return new ItemStackResponseInfo(result,new ItemStackRequestId(id),containers);
    }
    static void check(String name) throws Exception {
        var method=Class.forName(name).getDeclaredMethod("filter",ItemStackResponsePacket.class);
        method.setAccessible(true);
        var e1=response(ItemStackNetResult.ERROR,-1,false); var s1=response(ItemStackNetResult.SUCCESS,-1,false);
        var e2=response(ItemStackNetResult.ERROR,-2,false); var s2=response(ItemStackNetResult.SUCCESS,-2,false);
        var unrelated=response(ItemStackNetResult.SUCCESS,-3,false);
        var e4=response(ItemStackNetResult.ERROR,-4,false); var withData=response(ItemStackNetResult.SUCCESS,-4,true);
        var standalone=response(ItemStackNetResult.ERROR,-5,false);
        var p=new ItemStackResponsePacket();
        p.getResponses().addAll(List.of(e1,s1,e2,s2,unrelated,e4,withData,standalone));
        method.invoke(null,p);
        if (!p.getResponses().equals(List.of(e1,e2,unrelated,e4,withData,standalone))) throw new AssertionError(name+": "+p.getResponses());
        method.invoke(null,p);
        if (!p.getResponses().equals(List.of(e1,e2,unrelated,e4,withData,standalone))) throw new AssertionError("not idempotent");
        System.out.println("PASS "+name);
    }
    public static void main(String[] args) throws Exception {
        check("ru.voidpe.pnx.tops.ChestResponseFilter");
        check("ru.voidpe.pnx.gifts.ChestResponseFilter");
    }
}
