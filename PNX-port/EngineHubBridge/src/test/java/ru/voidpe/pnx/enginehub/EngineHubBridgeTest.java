package ru.voidpe.pnx.enginehub;

import com.sk89q.worldedit.math.BlockVector3;
import com.sk89q.worldguard.protection.flags.StateFlag;
import com.sk89q.worldguard.protection.flags.Flags;
import com.sk89q.worldguard.protection.flags.RegionGroup;
import com.sk89q.worldguard.domains.Association;
import java.util.UUID;
import com.sk89q.worldguard.protection.flags.registry.SimpleFlagRegistry;
import com.sk89q.worldguard.protection.managers.RegionManager;
import com.sk89q.worldguard.protection.managers.index.HashMapIndex;
import com.sk89q.worldguard.protection.managers.storage.MemoryRegionDatabase;
import com.sk89q.worldguard.protection.regions.ProtectedCuboidRegion;
import org.powernukkitx.level.Position;
import org.powernukkitx.math.Vector3;
import java.util.List;
import java.util.Map;

public final class EngineHubBridgeTest {
    public static void main(String[] args) throws Exception {
        check(PnxBlockCoordinates.toWorldEdit(new Vector3(-0.1, -64.0, 2.99)).equals(BlockVector3.at(-1, -64, 2)), "negative floor");
        check(PnxBlockCoordinates.toWorldEdit(new Vector3(0, 1, -1)).equals(BlockVector3.at(0, 1, -1)), "integer coordinates");
        expect(IllegalArgumentException.class, () -> PnxBlockCoordinates.toWorldEdit(new Vector3(Double.NaN, 0, 0)));
        expect(IllegalArgumentException.class, () -> PnxBlockCoordinates.toWorldEdit(new Vector3(Double.POSITIVE_INFINITY, 0, 0)));
        expect(IllegalArgumentException.class, () -> PnxBlockCoordinates.toWorldEdit(new Vector3(2147483648.0, 0, 0)));
        expect(IllegalArgumentException.class, () -> new PnxWorldKey(" ", 0));

        PnxWorldKey overworld = new PnxWorldKey("world", 0);
        PnxWorldKey nether = new PnxWorldKey("world", 1);
        RegionManager overworldManager = new RegionManager(new MemoryRegionDatabase(), new HashMapIndex.Factory(), new SimpleFlagRegistry());
        RegionManager netherManager = new RegionManager(new MemoryRegionDatabase(), new HashMapIndex.Factory(), new SimpleFlagRegistry());
        StateFlag flag = new StateFlag("test-pvp", false);
        ProtectedCuboidRegion area = new ProtectedCuboidRegion("spawn", BlockVector3.at(-10, -64, -10), BlockVector3.at(10, 80, 10));
        area.setFlag(flag, StateFlag.State.DENY);
        ProtectedCuboidRegion sub = new ProtectedCuboidRegion("arena", BlockVector3.at(0, 0, 0), BlockVector3.at(4, 70, 4));
        sub.setPriority(10);
        sub.setFlag(flag, StateFlag.State.ALLOW);
        overworldManager.addRegion(area);
        overworldManager.addRegion(sub);
        PnxRegionLookup adapter = new PnxRegionLookup(Map.of(overworld, overworldManager, nether, netherManager)::get);
        check(adapter.containsNamedRegion(overworld, new Vector3(-0.01, -64, 0), List.of("SPAWN")), "named region & negative boundary");
        check(!adapter.containsNamedRegion(overworld, new Vector3(-10.01, 0, 0), List.of("spawn")), "outside region");
        check(!adapter.containsNamedRegion(nether, new Vector3(0, 5, 0), List.of("spawn")), "dimension isolation");
        check(adapter.applicable(overworld, new Vector3(1, 1, 1)).size() == 2, "overlap");
        check(adapter.applicable(overworld, new Vector3(1, 1, 1)).queryState(null, flag) == StateFlag.State.ALLOW, "higher priority");
        check(adapter.applicable(overworld, new Vector3(-1, 1, -1)).queryState(null, flag) == StateFlag.State.DENY, "default area");
        expect(PnxRegionLookup.RegionUnavailableException.class, () -> adapter.applicable(new PnxWorldKey("missing", 0), new Vector3()));
        expect(PnxRegionLookup.RegionUnavailableException.class, () -> adapter.containsNamedRegion(new PnxWorldKey("missing", 0), new Vector3(), List.of()));
        expect(IllegalArgumentException.class, () -> adapter.applicable(new Position(0, 0, 0)));
        // Real WG membership and build flags with UUIDs, groups and parents.
        UUID ownerId = UUID.randomUUID(), memberId = UUID.randomUUID(), outsiderId = UUID.randomUUID();
        PnxRegionSubject owner = new PnxRegionSubject(ownerId, group -> false);
        PnxRegionSubject member = new PnxRegionSubject(memberId, group -> false);
        PnxRegionSubject outsider = new PnxRegionSubject(outsiderId, group -> false);
        PnxRegionSubject groupMember = new PnxRegionSubject(UUID.randomUUID(), group -> group.equals("builders"));
        ProtectedCuboidRegion parent = new ProtectedCuboidRegion("parent", BlockVector3.at(20,0,20), BlockVector3.at(40,70,40));
        parent.getOwners().addPlayer(ownerId); parent.getMembers().addPlayer(memberId); parent.getMembers().addGroup("builders");
        ProtectedCuboidRegion child = new ProtectedCuboidRegion("child", BlockVector3.at(22,0,22), BlockVector3.at(30,70,30));
        child.setPriority(20); child.setParent(parent);
        overworldManager.addRegion(parent); overworldManager.addRegion(child);
        check(owner.getAssociation(List.of(child)) == Association.OWNER, "inherited owner");
        check(member.getAssociation(List.of(child)) == Association.MEMBER, "inherited member");
        check(groupMember.getAssociation(List.of(child)) == Association.MEMBER, "inherited group");
        check(outsider.getAssociation(List.of(child)) == Association.NON_MEMBER, "outsider");
        check(owner.getAssociation(List.of()) == Association.NON_MEMBER, "empty regions");
        PnxProtectionQuery protection = new PnxProtectionQuery(adapter);
        Vector3 inside = new Vector3(24, 64, 24);
        check(protection.testBuild(overworld, inside, owner) == PnxProtectionQuery.Decision.ALLOW, "owner build");
        check(protection.testBuild(overworld, inside, member) == PnxProtectionQuery.Decision.ALLOW, "member build");
        check(protection.testBuild(overworld, inside, groupMember) == PnxProtectionQuery.Decision.ALLOW, "group build");
        check(protection.testBuild(overworld, inside, outsider) == PnxProtectionQuery.Decision.DENY, "outsider denied");
        child.setFlag(Flags.BLOCK_BREAK, StateFlag.State.ALLOW);
        check(protection.testBuild(overworld, inside, outsider, Flags.BLOCK_BREAK) == PnxProtectionQuery.Decision.ALLOW, "explicit block-break overrides build denial");
        child.setFlag(Flags.BLOCK_BREAK.getRegionGroupFlag(), RegionGroup.MEMBERS);
        check(protection.testBuild(overworld, inside, outsider, Flags.BLOCK_BREAK) == PnxProtectionQuery.Decision.DENY, "member-only flag");
        check(protection.testBuild(overworld, inside, member, Flags.BLOCK_BREAK) == PnxProtectionQuery.Decision.ALLOW, "member-only flag allows member");
        check(protection.testBuild(new PnxWorldKey("missing", 0), inside, owner) == PnxProtectionQuery.Decision.UNAVAILABLE, "unavailable manager fails closed");
        check(protection.testBuild(overworld, new Vector3(Double.NaN, 0, 0), owner) == PnxProtectionQuery.Decision.UNAVAILABLE, "invalid coordinates fail closed");
        check(protection.testBuild(overworld, inside, null) == PnxProtectionQuery.Decision.UNAVAILABLE, "missing identity fails closed");
        PnxRegionSubject brokenGroups = new PnxRegionSubject(UUID.randomUUID(), group -> { throw new IllegalStateException("group provider unavailable"); });
        check(protection.testBuild(overworld, inside, brokenGroups) == PnxProtectionQuery.Decision.UNAVAILABLE, "group errors fail closed");
        // VoidItems: exception region wins over the banned world, with no
        // permissive fallback when a configured region manager is unavailable.
        PnxVoidItemsRegionPolicy itemPolicy = new PnxVoidItemsRegionPolicy(adapter, List.of("world"), List.of("spawn"), List.of("arena"));
        check(itemPolicy.check(overworld, new Vector3(1, 1, 1)) == PnxVoidItemsRegionPolicy.Decision.ALLOW, "allowed exception region");
        check(itemPolicy.check(overworld, new Vector3(-1, 1, -1)) == PnxVoidItemsRegionPolicy.Decision.DENY, "banned world");
        check(itemPolicy.check(nether, new Vector3(1, 1, 1)) == PnxVoidItemsRegionPolicy.Decision.DENY, "no region exception in other dimension");
        check(itemPolicy.check(new PnxWorldKey("missing", 0), inside) == PnxVoidItemsRegionPolicy.Decision.UNAVAILABLE, "missing WG fails closed for items");
        PnxVoidItemsRegionPolicy regionOnly = new PnxVoidItemsRegionPolicy(adapter, List.of(), List.of("spawn"), List.of());
        check(regionOnly.check(overworld, new Vector3(0, 1, 0)) == PnxVoidItemsRegionPolicy.Decision.DENY, "banned region");
        check(regionOnly.check(overworld, new Vector3(100, 1, 100)) == PnxVoidItemsRegionPolicy.Decision.ALLOW, "outside banned region");
        check(regionOnly.check(new PnxWorldKey("missing", 0), inside) == PnxVoidItemsRegionPolicy.Decision.UNAVAILABLE, "missing WG banned regions fail closed");
        PnxVoidItemsRegionPolicy worldOnly = new PnxVoidItemsRegionPolicy(adapter, List.of("world"), List.of(), List.of());
        check(worldOnly.check(new PnxWorldKey("allowed", 0), inside) == PnxVoidItemsRegionPolicy.Decision.ALLOW, "no WG needed when no regions configured");
        check(worldOnly.check(overworld, new Vector3(Double.NaN, 1, 0)) == PnxVoidItemsRegionPolicy.Decision.UNAVAILABLE, "invalid point denied");
        System.out.println("EngineHubBridgeTest passed");
    }
    private static void check(boolean ok, String name) { if (!ok) throw new AssertionError(name); }
    private static void expect(Class<? extends Throwable> type, Runnable task) {
        try { task.run(); } catch (Throwable e) { if (type.isInstance(e)) return; throw new AssertionError(e); }
        throw new AssertionError("Expected " + type.getName());
    }
}
