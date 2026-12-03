// Tests the actual patched packet handler with real Boar/Geyser classes and deliberately
// uninitialized test objects. NOT a live server or full gameplay test.
import ac.boar.anticheat.compensated.CompensatedInventory;
import ac.boar.anticheat.packets.player.PlayerInventoryPackets;
import ac.boar.anticheat.player.BoarPlayer;
import ac.boar.protocol.api.CloudburstPacketEvent;
import org.cloudburstmc.protocol.bedrock.packet.MobEquipmentPacket;
import java.lang.reflect.Field;
import sun.misc.Unsafe;

public class HotbarBinaryTest {
    public static void main(String[] args) throws Exception {
        Field field = Unsafe.class.getDeclaredField("theUnsafe"); field.setAccessible(true);
        Unsafe unsafe = (Unsafe) field.get(null);
        for (boolean observing : new boolean[]{false, true}) {
            for (int slot : new int[]{0, -1, 9}) {
                // Unsafe prevents constructing the dozens of unrelated game/session objects.
                BoarPlayer player = (BoarPlayer) unsafe.allocateInstance(BoarPlayer.class);
                CompensatedInventory inventory = (CompensatedInventory) unsafe.allocateInstance(CompensatedInventory.class);
                Field f = BoarPlayer.class.getDeclaredField("compensatedInventory");
                unsafe.putObject(player, unsafe.objectFieldOffset(f), inventory);
                player.setDisableMitigations(observing);
                player.runtimeEntityId = 42;
                MobEquipmentPacket packet = new MobEquipmentPacket();
                packet.setRuntimeEntityId(42);
                packet.setContainerId(0);
                packet.setHotbarSlot(slot);
                CloudburstPacketEvent event = new CloudburstPacketEvent(player, packet);
                new PlayerInventoryPackets().onPacketReceived(event);
                boolean expected = slot != 0 && !observing;
                if (event.isCancelled() != expected || inventory.heldItemSlot != 0)
                    throw new AssertionError("observing=" + observing + " slot=" + slot + " cancelled=" + event.isCancelled());
            }
        }
        System.out.println("binary hotbar tests: six real-handler scenarios passed");
    }
}
