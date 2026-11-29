package ru.voidpe.pnx.gifts;

import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.response.ItemStackNetResult;
import org.cloudburstmc.protocol.bedrock.data.inventory.itemstack.response.ItemStackResponseInfo;
import org.cloudburstmc.protocol.bedrock.packet.ItemStackResponsePacket;
import java.util.List;

/** Narrow compatibility workaround for the PNX error-then-empty-success bug.
 * Call only for this plugin's own open chest, never for ordinary inventories. */
final class ChestResponseFilter {
    private ChestResponseFilter() {}
    static void filter(ItemStackResponsePacket packet) {
        List<ItemStackResponseInfo> responses=packet.getResponses();
        for (int i=0;i+1<responses.size();i++) {
            var error=responses.get(i); var next=responses.get(i+1);
            if (error.getResult()==ItemStackNetResult.ERROR && error.getContainers().isEmpty()
                && next.getResult()==ItemStackNetResult.SUCCESS && next.getContainers().isEmpty()
                && error.getClientRequestId().equals(next.getClientRequestId())) responses.remove(i+1);
        }
    }
}
