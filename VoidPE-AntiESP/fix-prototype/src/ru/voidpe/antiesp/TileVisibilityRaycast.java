/* RaycastedAntiESP adaptation. SPDX-License-Identifier: AGPL-3.0-only. */
package ru.voidpe.antiesp;

import games.cubi.locatables.api.BlockSpatial;
import games.cubi.locatables.api.Locatable;
import games.cubi.locatables.api.Spatial;
import games.cubi.raycastedantiesp.core.raycast.ParticleSpawner;
import games.cubi.raycastedantiesp.core.raycast.RaycastUtil;
import games.cubi.raycastedantiesp.core.view.BlockView;

/** Experimental tile-visibility fallback. Not yet integrated into a shipped JAR. */
public final class TileVisibilityRaycast {
    private TileVisibilityRaycast() {}

    public static boolean visible(int maxOccluding, int alwaysShowRadiusSquared, int raycastRadiusSquared,
                                  boolean debug, float yOffset, BlockView view, Locatable eye,
                                  Spatial target, ParticleSpawner particleSpawner) {
        if (RaycastUtil.raycastUnrolledAccumulated(maxOccluding, alwaysShowRadiusSquared,
                raycastRadiusSquared, debug, yOffset, view, eye, target, particleSpawner)) {
            return true;
        }
        // An exposed tile's centre may be occluded by the neighbouring floor,
        // while its top is still visible. Stay just inside the same block.
        return target instanceof BlockSpatial && RaycastUtil.raycastUnrolledAccumulated(
                maxOccluding, alwaysShowRadiusSquared, raycastRadiusSquared,
                debug, yOffset + 0.49f, view, eye, target, particleSpawner);
    }
}
