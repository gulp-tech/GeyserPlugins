package ru.voidpe.pnx.enginehub;

import com.sk89q.worldguard.domains.Association;
import com.sk89q.worldguard.domains.DefaultDomain;
import com.sk89q.worldguard.protection.association.RegionAssociable;
import com.sk89q.worldguard.protection.regions.ProtectedRegion;
import java.util.*;
import java.util.function.Predicate;

/**
 * Partial membership adapter. UUID and explicitly supplied verified groups only.
 * No name fallback, player permissions, bypass or authentication is inferred.
 * The caller must obtain a stable authenticated PNX UUID and a trustworthy group
 * provider; do not use an offline test identity on a real protected server.
 */
public final class PnxRegionSubject implements RegionAssociable {
    private final UUID uuid;
    private final Predicate<String> memberOfGroup;

    public PnxRegionSubject(UUID uuid, Predicate<String> memberOfGroup) {
        this.uuid = Objects.requireNonNull(uuid, "uuid");
        this.memberOfGroup = Objects.requireNonNull(memberOfGroup, "memberOfGroup");
    }
    private boolean in(DefaultDomain domain) {
        if (domain.contains(uuid)) return true;
        for (String group : domain.getGroups()) if (memberOfGroup.test(group)) return true;
        return false;
    }
    @Override public Association getAssociation(List<ProtectedRegion> regions) {
        Objects.requireNonNull(regions, "regions");
        boolean member = false;
        for (ProtectedRegion region : regions) {
            // Treat a malformed parent cycle as an error rather than hang/open protection.
            Set<ProtectedRegion> seen = Collections.newSetFromMap(new IdentityHashMap<>());
            for (ProtectedRegion current = Objects.requireNonNull(region, "region"); current != null; current = current.getParent()) {
                if (!seen.add(current)) throw new IllegalStateException("Cyclic region inheritance");
                if (in(current.getOwners())) return Association.OWNER;
                if (in(current.getMembers())) member = true;
            }
        }
        return member ? Association.MEMBER : Association.NON_MEMBER;
    }
}
