package ru.voidpe.pnx.enginehub;

import com.sk89q.worldguard.protection.ApplicableRegionSet;
import com.sk89q.worldguard.protection.association.RegionAssociable;
import com.sk89q.worldguard.protection.flags.Flags;
import com.sk89q.worldguard.protection.flags.StateFlag;
import org.powernukkitx.math.Vector3;
import java.util.Objects;

/**
 * Read-only fail-closed WG build query; not a PNX event listener or protection plugin.
 * Caller MUST deny the operation for both DENY and UNAVAILABLE. No bypass is applied.
 */
public final class PnxProtectionQuery {
    public enum Decision { ALLOW, DENY, UNAVAILABLE }
    private final PnxRegionLookup lookup;
    public PnxProtectionQuery(PnxRegionLookup lookup) { this.lookup = Objects.requireNonNull(lookup); }

    /** Mirrors WorldGuard RegionQuery.testBuild: the specific flag may override BUILD. */
    public Decision testBuild(PnxWorldKey world, Vector3 point, RegionAssociable subject, StateFlag... flags) {
        try {
            Objects.requireNonNull(subject, "subject");
            Objects.requireNonNull(flags, "flags");
            for (StateFlag flag : flags) Objects.requireNonNull(flag, "flag");
            ApplicableRegionSet regions = lookup.applicable(world, point);
            if (regions.isVirtual()) return Decision.UNAVAILABLE;
            StateFlag.State result = flags.length == 0 ? regions.queryState(subject, Flags.BUILD)
                : StateFlag.combine(StateFlag.denyToNone(regions.queryState(subject, Flags.BUILD)), regions.queryState(subject, flags));
            return result == StateFlag.State.ALLOW ? Decision.ALLOW : Decision.DENY;
        } catch (RuntimeException failure) {
            return Decision.UNAVAILABLE;
        }
    }
}
