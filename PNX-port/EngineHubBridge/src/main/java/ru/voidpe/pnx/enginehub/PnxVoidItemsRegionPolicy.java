package ru.voidpe.pnx.enginehub;

import org.powernukkitx.math.Vector3;
import java.util.*;

/**
 * VoidItems location policy: allowlisted regions override banned worlds and
 * banned regions. A missing region manager never becomes an allow. This is
 * a library policy, not an event listener or an implementation of VoidItems.
 */
public final class PnxVoidItemsRegionPolicy {
    public enum Decision { ALLOW, DENY, UNAVAILABLE }
    private final PnxRegionLookup lookup;
    private final Set<String> bannedWorlds;
    private final List<String> bannedRegions, allowedRegions;

    public PnxVoidItemsRegionPolicy(PnxRegionLookup lookup, Collection<String> bannedWorlds,
                                    Collection<String> bannedRegions, Collection<String> allowedRegions) {
        this.lookup = Objects.requireNonNull(lookup);
        this.bannedWorlds = Set.copyOf(Objects.requireNonNull(bannedWorlds));
        this.bannedRegions = List.copyOf(Objects.requireNonNull(bannedRegions));
        this.allowedRegions = List.copyOf(Objects.requireNonNull(allowedRegions));
        if (this.bannedWorlds.stream().anyMatch(String::isBlank) || this.bannedRegions.stream().anyMatch(String::isBlank)
                || this.allowedRegions.stream().anyMatch(String::isBlank)) throw new IllegalArgumentException("Blank world or region name");
    }
    public Decision check(PnxWorldKey world, Vector3 point) {
        try {
            Objects.requireNonNull(world); PnxBlockCoordinates.toWorldEdit(point);
            // Require region lookup when any allow-region is configured: it can
            // override even a banned world, so unavailability is not equivalent to DENY.
            if (!allowedRegions.isEmpty() && lookup.containsNamedRegion(world, point, allowedRegions)) return Decision.ALLOW;
            if (bannedWorlds.contains(world.folderName())) return Decision.DENY;
            if (!bannedRegions.isEmpty() && lookup.containsNamedRegion(world, point, bannedRegions)) return Decision.DENY;
            return Decision.ALLOW;
        } catch (RuntimeException failure) {
            return Decision.UNAVAILABLE;
        }
    }
}
