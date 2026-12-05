/* RaycastedAntiESP adaptation. SPDX-License-Identifier: AGPL-3.0-only. */
package ru.voidpe.antiesp;

import java.util.UUID;
import games.cubi.locatables.api.BlockSpatial;
import games.cubi.locatables.api.Locatable;
import games.cubi.raycastedantiesp.core.tracked.TrackedTileEntity;
import games.cubi.raycastedantiesp.core.view.BlockView;

/** Experimental workaround for an already tracked hidden block receiving a nearby update. */
public final class NearbyTileUpdate {
    private static final double MAX_DISTANCE_SQUARED = 64.0;
    private NearbyTileUpdate() {}
    public static TrackedTileEntity<?> allow(TrackedTileEntity<?> state, BlockView view,
            BlockSpatial location, Locatable eye, UUID world) {
        if (state != null && !state.visible() && view != null && location != null
                && eye != null && world != null && world.equals(eye.world())
                && location.distanceSquared(eye) <= MAX_DISTANCE_SQUARED) {
            view.recordOutboundTileEntityVisibility(state, true);
        }
        return state;
    }
}
